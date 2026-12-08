"""
app/services/tts_service.py

Server-side text-to-speech, added because the browser's built-in Web Speech
API (`window.speechSynthesis`) only speaks languages that have a voice
installed on the CLIENT's OS/browser. On a typical Windows machine that is
Hindi/English at best; Gujarati, Marathi and others produce no audio and no
error. Generating the audio here means every listener hears the same audio.

The speech itself comes from a provider (`TTSProvider`). The only one today
is gTTS, which calls an unofficial Google Translate endpoint: free, needs
outbound internet, no SLA, and Google can block or change it without notice.
To swap it, write another class with the same `synthesize` method and assign
it to `provider` below; nothing else in the app knows which provider is used.
Replacement options: README.md, "Spoken output provider".

Audio is cached in Redis so that every worker process and every restart
shares it, and the provider is called once per distinct sentence.
"""

from io import BytesIO
from typing import Protocol

from gtts import gTTS

from app.core import cache
from app.schemas.voice import SUPPORTED_LANGUAGES

# The same bot lines are spoken again and again; a day is long enough to make
# repeats free and short enough that Redis does not fill with one-off text.
CACHE_TTL_SECONDS = 24 * 60 * 60
# Longer text is rarely repeated and its audio is large (about 4 KB per
# second of speech), so it is synthesized every time and not stored.
MAX_CACHED_TEXT_CHARS = 500


class TTSProvider(Protocol):
    """Turns text into audio. `name` is part of the cache key, so audio from
    one provider is never served after switching to another."""

    name: str

    def synthesize(self, text: str, lang: str) -> bytes:
        """MP3 bytes for `text` spoken in `lang` (one of SUPPORTED_LANGUAGES).
        Raises on a network or provider failure; the route answers 502."""
        ...


class GTTSProvider:
    name = "gtts"

    def synthesize(self, text: str, lang: str) -> bytes:
        buf = BytesIO()
        gTTS(text=text, lang=lang).write_to_fp(buf)
        return buf.getvalue()


provider: TTSProvider = GTTSProvider()


def synthesize(text: str, lang: str) -> bytes:
    """Returns MP3 audio bytes for `text` spoken in `lang`. Raises ValueError
    for an unsupported language or empty text, and lets the provider's own
    exception (usually a network/HTTP error) through; the route layer maps
    that to a 502. Works without Redis: the cache then just misses."""
    if lang not in SUPPORTED_LANGUAGES:
        raise ValueError(f"Unsupported language '{lang}'. Must be one of {sorted(SUPPORTED_LANGUAGES)}.")
    if not text.strip():
        raise ValueError("text must not be empty.")
    if len(text) > MAX_CACHED_TEXT_CHARS:
        return provider.synthesize(text, lang)

    key = cache.make_key("tts", {"provider": provider.name, "lang": lang, "text": text})
    audio = cache.get_bytes(key)
    if audio is None:
        audio = provider.synthesize(text, lang)
        cache.set_bytes(key, audio, CACHE_TTL_SECONDS)
    return audio
