"""Voice input: POST /voice/transcribe and the profile read from a spoken sentence."""

import io
import wave

import pytest

from app.api.v1 import voice as voice_api
from app.core import rate_limit
from app.core.exceptions import TooManyAttempts
from app.services.voice_profile_service import parse_profile
from app.services.voice_service import voice_service


def _wav(seconds: float, sample: int = 0) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(16000)
        out.writeframes(sample.to_bytes(2, "little", signed=True) * int(16000 * seconds))
    return buffer.getvalue()


def _post(client, audio: bytes, lang: str = "en"):
    return client.post("/api/v1/voice/transcribe", files={"file": ("recording.webm", audio, "audio/webm")}, data={"lang": lang})


@pytest.fixture()
def voice_client(client, monkeypatch):
    """A client whose requests are not counted against the real per-IP limit in Redis."""
    if not voice_service.is_ready:
        pytest.skip("speech model not loaded")

    async def allow(*args):
        return None

    monkeypatch.setattr(rate_limit, "enforce_limit", allow)
    return client


def test_guest_can_transcribe_and_silence_is_empty_text(voice_client):
    response = _post(voice_client, _wav(3))  # no Authorization header
    assert response.status_code == 200
    assert response.json() == {"text": "", "language": "en", "duration": 3.0, "confidence": 0.0}


def test_unreadable_audio_gets_a_message_without_server_paths(voice_client):
    response = _post(voice_client, b"this is not audio")
    assert response.status_code == 422
    assert response.json()["detail"] == "Could not read the audio. Please record again."


def test_too_long_audio_is_refused(voice_client):
    response = _post(voice_client, _wav(91))
    assert response.status_code == 422
    assert "too long" in response.json()["detail"]


def test_too_large_upload_is_refused(voice_client, monkeypatch):
    monkeypatch.setattr(voice_api, "MAX_AUDIO_BYTES", 1000)
    assert _post(voice_client, _wav(1)).status_code == 413


def test_rate_limit_answers_429(voice_client, monkeypatch):
    async def refuse(key, limit, window, message):
        raise TooManyAttempts(message)

    monkeypatch.setattr(rate_limit, "enforce_limit", refuse)
    assert _post(voice_client, _wav(1)).status_code == 429


def test_empty_upload_and_unknown_language(voice_client):
    assert _post(voice_client, b"").status_code == 400
    assert _post(voice_client, _wav(1), lang="xx").status_code == 422


PROFILE = {"age": 45, "occupations": ["farmer"], "annual_income": 200000}


@pytest.mark.parametrize("language, sentence, state", [
    ("en", "I am a 45 year old farmer from Maharashtra and my yearly income is 2 lakh rupees", "Maharashtra"),
    ("hi", "मैं महाराष्ट्र का 45 साल का किसान हूँ और मेरी सालाना आय 2 लाख रुपये है", "Maharashtra"),
    ("mr", "मी महाराष्ट्रातील 45 वर्षांचा शेतकरी आहे आणि माझे वार्षिक उत्पन्न 2 लाख रुपये आहे", "Maharashtra"),
    ("gu", "હું ગુજરાતનો 45 વર્ષનો ખેડૂત છું અને મારી વાર્ષિક આવક 2 લાખ રૂપિયા છે", "Gujarat"),
])
def test_farmer_sentence_is_understood(language, sentence, state):
    parsed = parse_profile(sentence, language)
    assert {key: parsed[key] for key in PROFILE} == PROFILE
    assert parsed["state"] == state
    assert parsed["gender"] in (None, "male")  # never "female" for these sentences


@pytest.mark.parametrize("language, sentence", [
    ("hi", "मैं गुजरात की 30 साल की महिला हूँ, मैं अनुसूचित जाति से हूँ"),
    ("mr", "मी गुजरातची 30 वर्षांची महिला आहे, मी अनुसूचित जातीची आहे"),
    ("gu", "હું ગુજરાતની 30 વર્ષની મહિલા છું, હું અનુસૂચિત જાતિની છું"),
])
def test_woman_sentence_is_understood(language, sentence):
    parsed = parse_profile(sentence, language)
    assert (parsed["gender"], parsed["age"], parsed["state"], parsed["caste"]) == ("female", 30, "Gujarat", "SC")


def test_tamil_word_for_year_is_not_read_as_male():
    assert parse_profile("என் ஆண்டு வருமானம் குறைவு", "ta")["gender"] is None


# --- The per-IP limit behind a reverse proxy -------------------------------

PROXY = "172.18.0.1"  # the address Caddy connects from


def _limit_key_for(monkeypatch, peer: str, forwarded_for: str | None) -> str:
    """The rate-limit key of one POST /voice/speak that arrives from `peer`,
    with uvicorn's proxy handling set up as FORWARDED_ALLOW_IPS=172.18.0.1."""
    from fastapi.testclient import TestClient
    from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

    from app.main import app
    from app.services import tts_service

    keys = []

    async def record(key, *args):
        keys.append(key)

    monkeypatch.setattr(rate_limit, "enforce_limit", record)
    monkeypatch.setattr(tts_service, "synthesize", lambda text, lang: b"mp3")
    behind_proxy = ProxyHeadersMiddleware(app, trusted_hosts=PROXY)

    async def from_peer(scope, receive, send):  # the test client cannot choose its own address
        await behind_proxy({**scope, "client": (peer, 50000)}, receive, send)

    proxied = TestClient(from_peer)
    headers = {"X-Forwarded-For": forwarded_for} if forwarded_for else {}
    assert proxied.post("/api/v1/voice/speak", json={"text": "hello", "lang": "en"}, headers=headers).status_code == 200
    return keys[0]


def test_users_behind_the_proxy_are_limited_separately(monkeypatch):
    assert _limit_key_for(monkeypatch, PROXY, "203.0.113.7") == "voice_speak:203.0.113.7"
    assert _limit_key_for(monkeypatch, PROXY, "203.0.113.8") == "voice_speak:203.0.113.8"


def test_address_a_client_put_in_the_header_itself_is_not_used(monkeypatch):
    # The proxy appends the address it saw; only that last one counts.
    assert _limit_key_for(monkeypatch, PROXY, "1.2.3.4, 203.0.113.7") == "voice_speak:203.0.113.7"


def test_forwarded_header_from_an_untrusted_address_is_ignored(monkeypatch):
    assert _limit_key_for(monkeypatch, "198.51.100.9", "1.2.3.4") == "voice_speak:198.51.100.9"
    assert _limit_key_for(monkeypatch, "198.51.100.9", None) == "voice_speak:198.51.100.9"


# --- Spoken output: provider boundary and Redis cache ----------------------

class _CountingProvider:
    name = "test-provider"

    def __init__(self):
        self.calls = 0

    def synthesize(self, text: str, lang: str) -> bytes:
        self.calls += 1
        return f"audio:{lang}:{text}".encode()


@pytest.fixture()
def tts(monkeypatch):
    from app.core import cache
    from app.services import tts_service

    counting = _CountingProvider()
    monkeypatch.setattr(tts_service, "provider", counting)
    yield tts_service, counting
    try:
        for key in cache._redis().scan_iter("cache:tts:*"):
            if cache._redis().get(key).startswith(b"audio:"):
                cache._redis().delete(key)
    except Exception:
        pass  # Redis was switched off by the test


def test_speech_is_synthesized_once_and_then_served_from_redis(tts):
    from app.core import cache

    tts_service, counting = tts
    try:
        cache._redis().ping()
    except Exception:
        pytest.skip("Redis not reachable")
    text = f"cache test {id(counting)}"
    assert tts_service.synthesize(text, "hi") == tts_service.synthesize(text, "hi") == f"audio:hi:{text}".encode()
    assert counting.calls == 1
    tts_service.synthesize(text, "gu")  # another language is another entry
    assert counting.calls == 2
    key = cache.make_key("tts", {"provider": "test-provider", "lang": "hi", "text": text})
    assert 0 < cache._redis().ttl(key) <= tts_service.CACHE_TTL_SECONDS


def test_speech_works_when_redis_is_down(tts, monkeypatch):
    from redis import Redis

    from app.core import cache

    tts_service, counting = tts
    monkeypatch.setattr(cache, "_client", Redis.from_url("redis://127.0.0.1:1/0", socket_connect_timeout=0.2))
    assert tts_service.synthesize("no redis", "mr") == b"audio:mr:no redis"
    assert tts_service.synthesize("no redis", "mr") == b"audio:mr:no redis"
    assert counting.calls == 2


def test_long_text_is_not_stored(tts):
    tts_service, counting = tts
    text = "a" * (tts_service.MAX_CACHED_TEXT_CHARS + 1)
    tts_service.synthesize(text, "en")
    tts_service.synthesize(text, "en")
    assert counting.calls == 2


def test_speak_rejects_bad_input_and_reports_provider_failure(client, monkeypatch):
    from app.services import tts_service

    async def allow(*args):
        return None

    class Failing:
        name = "failing"

        def synthesize(self, text, lang):
            raise ConnectionError("provider down")

    monkeypatch.setattr(rate_limit, "enforce_limit", allow)
    assert client.post("/api/v1/voice/speak", json={"text": "hello", "lang": "xx"}).status_code == 422
    monkeypatch.setattr(tts_service, "provider", Failing())
    response = client.post("/api/v1/voice/speak", json={"text": f"fail {id(allow)}", "lang": "en"})
    assert response.status_code == 502
    assert response.json()["detail"] == "TTS provider request failed"
