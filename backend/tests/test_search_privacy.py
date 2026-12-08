"""What the search path keeps and logs about a person's words (see reports/privacy.md)."""
import json
import logging
import subprocess
from pathlib import Path

import httpx
import pytest

from app.core import cache
from app.services import llm_client
from app.services import query_understanding as qu

BACKEND = Path(__file__).resolve().parents[1]
QUERY = "I am Zubeida Qureshi, a widow from Latur, Aadhaar 2345 6789 0124"
PROFILE = {"has_request": True, "is_widow": True, "gender": "female", "state": "Maharashtra"}


@pytest.fixture()
def profiles(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_DISABLED", "0")
    monkeypatch.delenv("PROFILE_CACHE_TTL_SECONDS", raising=False)
    monkeypatch.setattr(qu, "_CACHE_FILE", tmp_path / "profiles.json")
    monkeypatch.setattr(qu, "_PCACHE", None)
    asked = []
    monkeypatch.setattr(qu, "chat_json", lambda prompt, *a, **k: asked.append(prompt) or json.dumps(PROFILE))
    return asked


def test_the_profile_cache_holds_no_query_text(profiles):
    assert qu.extract_profile_from_query(QUERY)["source"] == "llm"
    assert qu.extract_profile_from_query(QUERY.upper())["is_widow"] is True and len(profiles) == 1
    stored = qu._CACHE_FILE.read_text(encoding="utf-8")
    for piece in ("Zubeida", "Qureshi", "Latur", "2345", "widow from"):
        assert piece.lower() not in stored.lower()
    (key,) = json.loads(stored)
    assert qu._HASHED_KEY.fullmatch(key) and key == qu._cache_key(QUERY)


def test_a_cached_profile_expires(profiles, monkeypatch):
    now = [1_000_000.0]
    monkeypatch.setattr(qu.time, "time", lambda: now[0])
    qu.extract_profile_from_query(QUERY)
    now[0] += 86_399
    assert qu.has_cached_profile(QUERY)
    now[0] += 2
    assert not qu.has_cached_profile(QUERY) and qu.cached_profile(QUERY) is None
    qu.extract_profile_from_query(QUERY)                      # asked again, and the old entry is replaced
    assert len(profiles) == 2 and len(json.loads(qu._CACHE_FILE.read_text(encoding="utf-8"))) == 1


def test_the_ttl_can_be_changed(profiles, monkeypatch):
    monkeypatch.setenv("PROFILE_CACHE_TTL_SECONDS", "0")
    qu.extract_profile_from_query(QUERY)
    assert not qu.has_cached_profile(QUERY)


def test_entries_keyed_by_query_text_are_rekeyed_on_load(profiles):
    old_key = f"v{qu.PROFILE_VERSION}|" + " ".join(QUERY.lower().split())
    qu._CACHE_FILE.write_text(json.dumps({old_key: PROFILE, "v1|junk": "not a profile"}), encoding="utf-8")
    assert qu.extract_profile_from_query(QUERY)["source"] == "llm" and profiles == []      # the answer was kept
    stored = qu._CACHE_FILE.read_text(encoding="utf-8")
    assert "zubeida" not in stored.lower() and list(json.loads(stored)) == [qu._cache_key(QUERY)]


def test_the_returned_profile_has_no_bookkeeping(profiles):
    assert "_at" not in qu.extract_profile_from_query(QUERY)
    assert "_at" not in qu.cached_profile(QUERY)


def test_llm_disabled_sends_nothing(profiles, monkeypatch):
    monkeypatch.setenv("LLM_DISABLED", "1")
    assert qu.extract_profile_from_query(QUERY)["source"] == "rules"
    assert profiles == [] and not qu._CACHE_FILE.exists()


def test_result_cache_keys_are_hashes():
    key = cache.make_key("smart_search:x", {"body": {"query": QUERY}})
    assert "Zubeida" not in key and len(key.rsplit(":", 1)[1]) == 64


def test_a_provider_error_body_is_not_logged(monkeypatch, caplog):
    monkeypatch.setattr(llm_client.httpx, "post",
                        lambda *a, **k: httpx.Response(400, text=f"bad prompt: {QUERY}"))
    with caplog.at_level(logging.DEBUG):
        assert llm_client._ask("groq", "http://x", "k", "m", QUERY, 1)[0] == 400
    assert "Zubeida" not in caplog.text and "400" in caplog.text


def test_the_caches_are_not_in_git():
    for name in ("profile_cache.json",):
        ignored = subprocess.run(["git", "check-ignore", "-q", name], cwd=BACKEND)
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", name], cwd=BACKEND, capture_output=True)
        assert ignored.returncode == 0 and tracked.returncode != 0, name
