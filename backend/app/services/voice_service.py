"""
app/services/voice_service.py

Wraps faster-whisper for multilingual speech-to-text. Owned by: Member 3 —
Application lifecycle & Voice.

CRITICAL: the model must be loaded ONCE, at FastAPI startup (same pattern as
Member 2's embedding_service.py), and reused for every request. Loading it
per-request would make every call slow (model load is multi-second) and
would eventually exhaust server RAM.

Ephemeral processing: uploaded audio is decoded in memory and never written
to disk or the DB. This mirrors the ephemeral-handling rule in
api/v1/documents.py (raw Aadhaar images never touch the server); here it's
raw audio instead of a raw document image.
"""

import io
import logging
import math
import os
import time
from threading import Lock

import numpy as np
from faster_whisper import WhisperModel
from faster_whisper.audio import decode_audio

from app.config import settings
from app.schemas.voice import SUPPORTED_LANGUAGES

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
MAX_AUDIO_SECONDS = 90
# Loudest half second of the clip, as RMS on a -1..1 scale. A quiet room is
# around 0.001-0.003 and speech 0.02 or more. Whisper invents words for
# silence ("You", "Thank you"), so a clip below this is never sent to it.
SILENCE_RMS = 0.004
# A segment Whisper itself marks as "probably not speech" is dropped.
NO_SPEECH_PROB = 0.6
# Decoding speed. Measured with scripts/eval_voice.py; numbers in reports/voice_eval.md.
BEAM_SIZE = 5
# faster-whisper uses 4 threads unless told otherwise; 8 is about a third
# faster for the large model and leaves cores for the rest of the API.
CPU_THREADS = min(os.cpu_count() or 4, 8)

# A short sentence in the language's own script, given to Whisper as context.
# Without it the smaller models write Hindi, Marathi and Gujarati in Latin or
# in the wrong Indic script.
SCRIPT_HINTS = {
    "hi": "नमस्ते, मुझे सरकारी योजना के बारे में जानकारी चाहिए।",
    "mr": "नमस्कार, मला सरकारी योजनेबद्दल माहिती हवी आहे.",
    "gu": "નમસ્તે, મારે સરકારી યોજના વિશે માહિતી જોઈએ છે.",
}


class VoiceService:
    """Thin wrapper around a faster-whisper WhisperModel.

    Usage:
        voice_service.load()                                   # once, at app startup
        result = voice_service.transcribe(audio_bytes, "hi")    # -> dict
    """

    def __init__(self, model_size: str | None = None, beam_size: int | None = None, cpu_threads: int | None = None):
        self.model_size = model_size or settings.voice_model_size
        self.beam_size = beam_size or BEAM_SIZE
        self.cpu_threads = cpu_threads or CPU_THREADS
        self._model: WhisperModel | None = None
        self._lock = Lock()
        # One decode at a time: each already uses every CPU core, so running
        # two together only makes both slower.
        self._decode_lock = Lock()

    @property
    def is_ready(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        """Loads the model into memory. Called once, from main.py's FastAPI
        lifespan handler, on app startup. Safe to call more than once — later
        calls are a no-op once the model is already loaded."""
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:  # re-check inside the lock
                return
            try:
                logger.info("Loading faster-whisper model (%s) ...", self.model_size)
                # int8 compute type keeps CPU inference fast with a small
                # accuracy tradeoff — appropriate for our no-GPU deploy target.
                self._model = WhisperModel(self.model_size, device="cpu", compute_type="int8", cpu_threads=self.cpu_threads)
                logger.info("faster-whisper model loaded.")
            except Exception:
                # Don't crash the whole app if the model fails to download/load
                # (no internet on first boot, disk full, etc) — same graceful
                # degradation pattern as embedding_service.py. Routes check
                # is_ready and return 503 rather than crashing.
                logger.exception("Failed to load faster-whisper model — voice transcription will be disabled.")
                self._model = None

    def transcribe(self, audio_bytes: bytes, language: str) -> dict:
        """Transcribes raw audio bytes (webm/mp4/mp3/wav) into text. `language`
        must be one of the supported codes — passed explicitly to Whisper
        rather than relying on auto-detection, which is unreliable on the
        short (5-10s) clips this app expects.

        Raises ValueError, with a message that is safe to show a client, for
        an unsupported language, audio that cannot be decoded and audio that
        is too long. Silence returns empty text with confidence 0."""
        if not self.is_ready:
            raise RuntimeError("Voice model is not loaded. Call load() at startup, or check is_ready first.")
        if language not in SUPPORTED_LANGUAGES:
            raise ValueError(f"Unsupported language '{language}'. Must be one of {sorted(SUPPORTED_LANGUAGES)}.")

        try:
            audio = decode_audio(io.BytesIO(audio_bytes), sampling_rate=SAMPLE_RATE)
        except Exception as exc:  # PyAV raises many types; none of their messages are for clients
            logger.info("voice_service: undecodable audio (%s, %d bytes)", type(exc).__name__, len(audio_bytes))
            raise ValueError("Could not read the audio. Please record again.") from None
        duration = round(len(audio) / SAMPLE_RATE, 2)
        if duration > MAX_AUDIO_SECONDS:
            raise ValueError(f"Audio is too long. Please keep it under {MAX_AUDIO_SECONDS} seconds.")
        empty = {"text": "", "language": language, "duration": duration, "confidence": 0.0}
        if duration < 0.3 or _loudest_rms(audio) < SILENCE_RMS:
            return empty

        # vad_filter=False (faster-whisper's own default) is explicit here
        # on purpose: it is pinned so nobody enables it assuming it's a safe
        # default without re-checking against short, pause-heavy citizen
        # speech first. Silence is handled by the loudness check above.
        decode_start = time.perf_counter()
        with self._decode_lock:
            segments, _info = self._model.transcribe(
                audio,
                language=language,
                beam_size=self.beam_size,
                vad_filter=False,
                initial_prompt=SCRIPT_HINTS.get(language),
                condition_on_previous_text=False,  # stops one bad segment from looping into the next
            )
            segments = [s for s in segments if s.no_speech_prob < NO_SPEECH_PROB]  # a lazy generator until here
        decode_elapsed = time.perf_counter() - decode_start

        text = " ".join(segment.text.strip() for segment in segments).strip()
        if not text:
            return empty

        # avg_logprob is a log-probability (negative, closer to 0 = more
        # confident). exp() maps it into a rough 0-1 range for the UI —
        # not a calibrated probability, just a "how sure was the model" signal.
        avg_logprob = sum(s.avg_logprob for s in segments) / len(segments)
        confidence = round(math.exp(avg_logprob), 4)

        logger.info(
            "voice_service.transcribe timing: audio_bytes=%d whisper_decode=%.3fs "
            "audio_duration=%.2fs realtime_factor=%.2fx lang=%s model=%s",
            len(audio_bytes), decode_elapsed, duration, decode_elapsed / duration, language, self.model_size,
        )
        return {"text": text, "language": language, "duration": duration, "confidence": confidence}


def _loudest_rms(audio: np.ndarray) -> float:
    """RMS of the loudest half second of the clip."""
    window = SAMPLE_RATE // 2
    if len(audio) <= window:
        return float(np.sqrt(np.mean(np.square(audio)))) if len(audio) else 0.0
    usable = len(audio) - len(audio) % window
    energy = np.mean(np.square(audio[:usable]).reshape(-1, window), axis=1)
    return float(np.sqrt(energy.max()))


# Module-level singleton — import this instance everywhere it's needed so the
# whole app shares one loaded model instead of every importer accidentally
# creating its own copy.
voice_service = VoiceService()
