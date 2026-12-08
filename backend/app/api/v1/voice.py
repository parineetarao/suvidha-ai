"""
app/api/v1/voice.py

POST /api/v1/voice/transcribe — multipart audio upload -> transcription (public, rate-limited).
POST /api/v1/voice/speak — text -> MP3 via tts_service (public, rate-limited).
Owned by: Member 3 — Application lifecycle & Voice.
"""

import logging
import time

from fastapi import APIRouter, File, Form, HTTPException, Request, Response, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from redis.exceptions import RedisError

from app.core import rate_limit
from app.schemas.voice import SUPPORTED_LANGUAGES, SpeakIn, TranscribeOut
from app.services import tts_service
from app.services.voice_service import voice_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice", tags=["voice"])

# Both routes are public on purpose: Simple and Full mode are offered without
# login, and the mic is their main way in. Abuse guard instead of auth: a
# per-IP rate limit and a size cap.
# Behind a reverse proxy (Caddy) the connecting address is the proxy's, so
# every user would share one limit. uvicorn replaces request.client with the
# address from X-Forwarded-For, but only when the connection comes from an
# address listed in FORWARDED_ALLOW_IPS (see .env.example). A header sent by
# anyone else is ignored, so a client cannot pick its own rate-limit key.
TRANSCRIBE_LIMIT_PER_IP = 40
TRANSCRIBE_WINDOW_SECONDS = 10 * 60
MAX_AUDIO_BYTES = 8 * 1024 * 1024  # a 60 s browser recording is well under 2 MB

SPEAK_LIMIT_PER_IP = 120
SPEAK_WINDOW_SECONDS = 10 * 60


async def _limit(request: Request, name: str, limit: int, window: int, message: str) -> None:
    client_ip = request.client.host if request.client else "unknown"
    try:
        await rate_limit.enforce_limit(f"{name}:{client_ip}", limit, window, message)
    except RedisError:
        logger.warning("Rate limiter unavailable; allowing /voice request", exc_info=True)


@router.post("/transcribe", response_model=TranscribeOut)
async def transcribe_audio(
    request: Request,
    file: UploadFile = File(...),
    lang: str = Form(...),
) -> TranscribeOut:
    if lang not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"lang must be one of {SUPPORTED_LANGUAGES}",
        )
    if not voice_service.is_ready:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Voice model is not loaded",
        )
    await _limit(
        request, "voice_transcribe", TRANSCRIBE_LIMIT_PER_IP, TRANSCRIBE_WINDOW_SECONDS,
        "Too many voice requests. Please wait a few minutes.",
    )

    request_start = time.perf_counter()
    audio_bytes = await file.read(MAX_AUDIO_BYTES + 1)
    if not audio_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty audio file")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Audio file is too large")

    try:
        # Decoding takes seconds of CPU: run it off the event loop so the
        # rest of the API keeps answering meanwhile.
        result = await run_in_threadpool(voice_service.transcribe, audio_bytes, lang)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    logger.info(
        "voice/transcribe request timing: bytes=%d total=%.3fs",
        len(audio_bytes), time.perf_counter() - request_start,
    )
    return TranscribeOut(**result)


@router.post("/speak")
async def speak(body: SpeakIn, request: Request) -> Response:
    """Server-side TTS (provider: see tts_service), added because the browser's own
    speechSynthesis only speaks languages that have a voice installed on the
    listener's OS — Tamil/Telugu/Kannada/Malayalam/Bengali/Gujarati/Punjabi
    go silently unspoken on a typical Windows Chrome install. This makes
    audio playback work the same for every listener regardless of what's
    installed on their machine."""
    await _limit(
        request, "voice_speak", SPEAK_LIMIT_PER_IP, SPEAK_WINDOW_SECONDS,
        "Too many speech requests. Please wait a few minutes.",
    )

    try:
        audio_bytes = await run_in_threadpool(tts_service.synthesize, body.text, body.lang)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except Exception as exc:  # the TTS provider's network/HTTP failures — not this server's fault
        logger.exception("TTS synthesis failed for lang=%s", body.lang)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="TTS provider request failed") from exc

    return Response(content=audio_bytes, media_type="audio/mpeg")
