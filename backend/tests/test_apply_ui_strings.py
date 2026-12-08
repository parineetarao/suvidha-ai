"""POST /schemes/ui-strings serves the app's own texts and nothing else."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import apply_ui
from app.main import app
from app.services import apply_ui_strings as ui
from app.services import lazy_translate

URL = "/api/v1/schemes/ui-strings"
FRONTEND_COPY = Path(__file__).resolve().parents[2] / "frontend" / "lib" / "apply" / "ui-strings.en.json"


@pytest.fixture()
def api(monkeypatch):
    monkeypatch.setattr(apply_ui, "_allow", lambda ip: True)       # no Redis needed
    monkeypatch.setattr(ui, "_prepared", lambda lang: {})          # the prepared files have their own test below
    return TestClient(app)


@pytest.fixture()
def llm(monkeypatch):
    prompts = []

    def fake(prompt, *args, **kwargs):
        prompts.append(prompt)
        return json.dumps({k: "ह " + v for k, v in json.loads(prompt[prompt.index("\n") + 1:]).items()})

    monkeypatch.setattr(lazy_translate, "chat_json", fake)
    monkeypatch.setattr(lazy_translate, "_TEXT_CACHE", {}, raising=False)
    return prompts


def test_registry_is_well_formed():
    reg = ui.registry()
    assert reg and all(k and len(k) <= ui.MAX_KEY_LENGTH and k == k.strip() for k in reg)
    assert len(reg) <= ui.MAX_KEYS
    text = " ".join(reg.values()).lower()
    # we prepare; we do not certify documents
    assert "verified" not in text and "genuine" not in text


def test_the_frontend_copy_is_the_same_file():
    if not FRONTEND_COPY.exists():
        pytest.skip("frontend not checked out")
    assert json.loads(FRONTEND_COPY.read_text(encoding="utf-8")) == ui.registry()


def test_english_needs_no_translation(api, llm):
    out = api.post(URL, json={"language": "en"}).json()
    assert out["language"] == "en" and out["strings"] == ui.registry() and llm == []


def test_only_registry_texts_are_translated(api, llm):
    key = next(iter(ui.registry()))
    out = api.post(URL, json={"language": "hi-IN", "keys": [key]})
    assert out.status_code == 200 and out.json()["strings"] == {key: "ह " + ui.registry()[key]}
    assert out.headers["cache-control"] == "public, max-age=3600"
    assert len(llm) == 1 and ui.registry()[key] in llm[0]


def test_a_text_may_be_asked_for_by_its_hash(api, llm):
    key, text = next(iter(ui.registry().items()))
    assert api.post(URL, json={"language": "hi", "keys": [ui.text_hash(text)]}).json()["strings"] == {key: "ह " + text}


@pytest.mark.parametrize("keys", [
    ["My name is Zubeida Qureshi and my Aadhaar is 2345 6789 0124"],     # free text is not a key
    ["consent.title", "translate this please"],
    ["x" * 65], [12345], [None], ["../../etc/passwd"],
])
def test_anything_else_is_refused_and_never_reaches_the_llm(api, llm, keys):
    r = api.post(URL, json={"language": "hi", "keys": keys})
    assert r.status_code == 422 and llm == []
    assert "Zubeida" not in r.text or isinstance(r.json()["detail"], list)      # pydantic echoes only type errors


def test_extra_fields_and_long_lists_are_refused(api, llm):
    key = next(iter(ui.registry()))
    assert api.post(URL, json={"language": "hi", "text": "translate me"}).status_code == 422
    assert api.post(URL, json={"language": "hi", "keys": [key] * (ui.MAX_KEYS + 1)}).status_code == 422
    assert api.post(URL, json={"language": "h" * 13}).status_code == 422
    assert llm == []


def test_unsupported_language_gets_english(api, llm):
    assert api.post(URL, json={"language": "fr"}).json()["language"] == "en" and llm == []


def test_llm_failure_gives_english(api):
    out = api.post(URL, json={"language": "ta"}).json()        # LLM_DISABLED=1 in tests
    assert out["language"] == "ta" and out["strings"] == ui.registry()


def test_rate_limit(monkeypatch):
    counts = {}

    class FakeRedis:
        def incr(self, key):
            counts[key] = counts.get(key, 0) + 1
            return counts[key]

        def expire(self, key, seconds):
            assert seconds == apply_ui.WINDOW_SECONDS

    monkeypatch.setattr(apply_ui.cache, "_redis", lambda: FakeRedis())
    monkeypatch.setattr(apply_ui, "LIMIT_PER_IP", 3)
    api = TestClient(app)
    codes = [api.post(URL, json={"language": "en", "keys": []}).status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]


def test_prepared_translations_are_used_first_and_follow_the_english(tmp_path, monkeypatch, llm):
    monkeypatch.setattr(ui, "_DIR", tmp_path)
    (tmp_path / "apply_ui_strings.json").write_text(json.dumps({"a.one": "One", "a.two": "Two"}), encoding="utf-8")
    (tmp_path / "apply_ui_strings.hi.json").write_text(json.dumps({
        "a.one": {"source": ui.text_hash("One"), "text": "एक"},
        "a.two": {"source": ui.text_hash("An older English text"), "text": "पुराना"},      # the English changed since
        "a.gone": {"source": "x", "text": "y"}}), encoding="utf-8")
    for cached in (ui.registry, ui.hash_allowlist, ui._prepared):
        cached.cache_clear()
    try:
        assert ui.strings_for("hi") == {"a.one": "एक", "a.two": "ह Two"}
        assert len(llm) == 1 and "One" not in json.loads(llm[0][llm[0].index("\n") + 1:]).values()
        assert ui.strings_for("hi", use_llm=False) == {"a.one": "एक", "a.two": "Two"}
    finally:
        for cached in (ui.registry, ui.hash_allowlist, ui._prepared):
            cached.cache_clear()
