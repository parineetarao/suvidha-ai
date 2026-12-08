"""POST /schemes/voice-search: names in the selected language, without waiting for the LLM."""

import json

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import schemes as schemes_api
from app.db.session import get_db
from app.main import app
from app.models.scheme import Scheme
from app.services import lazy_translate

URL = "/api/v1/schemes/voice-search"


@pytest.fixture()
def api(db_session, monkeypatch):
    """No `with`: skips the startup hook, so the ML models are not loaded."""
    monkeypatch.setattr(schemes_api, "_names_requested", set())
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def refreshes(monkeypatch):
    """Records the name refreshes scheduled for after the response instead of running them."""
    calls = []
    monkeypatch.setattr(schemes_api, "_refresh_names", lambda codes, lang: calls.append((sorted(codes), lang)))
    return calls


@pytest.fixture()
def schemes(db_session):
    """Two schemes for farmers: one with a Gujarati name, one whose stored 'Gujarati' name is the English one."""
    rows = [
        Scheme(scheme_code="kcc", name="Kisan Credit Card", is_published=True, eligibility_rules={"occupations": ["farmer"]},
               translations={"gu": {"name": "કિસાન ક્રેડિટ કાર્ડ"}, "hi": {"name": "किसान क्रेडिट कार्ड"}}),
        Scheme(scheme_code="ky", name="Krishi Yantra", is_published=True, eligibility_rules={"occupations": ["farmer"]},
               translations={"gu": {"name": "Krishi Yantra", "description": "વર્ણન"}, "hi": {"name": "कृषि यंत्र"}}),
    ]
    db_session.add_all(rows)
    db_session.commit()
    return rows


def _search(api, language):
    response = api.post(URL, json={"text": "I am a farmer", "language": language, "limit": 10})
    assert response.status_code == 200
    return {r["scheme_id"]: r["name"] for r in response.json()["results"]}


@pytest.mark.parametrize("name, english", [
    ("Krishi Yantra", True), ("PM Street Vendor’s AtmaNirbhar Nidhi (PM SVANidhi) – 2", True), ("", True), (None, True),
    ("કૃષિ યંત્ર", False), ("कृषी यंत्र", False), ("PM કિસાન", False),
])
def test_in_english(name, english):
    assert schemes_api._in_english(name) is english


def test_names_stored_in_the_language_are_returned_and_nothing_is_scheduled(api, schemes, refreshes):
    assert _search(api, "hi") == {"kcc": "किसान क्रेडिट कार्ड", "ky": "कृषि यंत्र"}
    assert refreshes == []


def test_a_name_stored_in_english_is_answered_at_once_and_refreshed_after_the_response(api, schemes, refreshes):
    assert _search(api, "gu") == {"kcc": "કિસાન ક્રેડિટ કાર્ડ", "ky": "Krishi Yantra"}
    assert refreshes == [(["ky"], "gu")]


def test_the_same_name_is_not_requested_twice(api, schemes, refreshes):
    _search(api, "gu")
    _search(api, "gu")
    assert refreshes == [(["ky"], "gu")]


def test_english_search_schedules_nothing(api, schemes, refreshes):
    assert _search(api, "en") == {"kcc": "Kisan Credit Card", "ky": "Krishi Yantra"}
    assert refreshes == []


def test_the_response_does_not_wait_for_the_llm(api, schemes, monkeypatch):
    """When smart-search returns nothing, the LLM is only reached from the task that runs after the response."""
    monkeypatch.setattr(schemes_api, "smart_search_schemes", lambda body, db: [])
    monkeypatch.setattr(schemes_api, "_refresh_names", lambda codes, lang: None)
    monkeypatch.setattr(lazy_translate, "chat_json", lambda *a, **k: pytest.fail("LLM called while answering"))
    assert _search(api, "gu")["ky"] == "Krishi Yantra"


def test_refresh_stores_the_translated_name_and_keeps_the_other_fields(db_session, schemes, monkeypatch):
    prompts = []

    def reply(prompt, **kwargs):
        prompts.append(prompt)
        return json.dumps({"ky": {"name": "કૃષિ યંત્ર"}}, ensure_ascii=False)

    monkeypatch.setattr(lazy_translate, "chat_json", reply)
    schemes_api._refresh_names_in(db_session, ["kcc", "ky"], "gu")

    assert len(prompts) == 1
    assert '"ky"' in prompts[0] and '"kcc"' not in prompts[0]   # only the name stored in English is sent
    assert "Gujarati script" in prompts[0]
    db_session.expire_all()
    ky = db_session.query(Scheme).filter_by(scheme_code="ky").one()
    assert ky.translations["gu"] == {"name": "કૃષિ યંત્ર", "description": "વર્ણન"}
    assert ky.translations["hi"] == {"name": "कृषि यंत्र"}


def test_refresh_keeps_the_stored_name_when_the_llm_fails_and_allows_a_later_try(db_session, schemes, monkeypatch):
    monkeypatch.setattr(schemes_api, "_names_requested", {("ky", "gu")})
    schemes_api._refresh_names_in(db_session, ["ky"], "gu")   # LLM_DISABLED=1 in tests: every call fails

    db_session.expire_all()
    ky = db_session.query(Scheme).filter_by(scheme_code="ky").one()
    assert ky.translations["gu"] == {"name": "Krishi Yantra", "description": "વર્ણન"}
    assert ("ky", "gu") not in schemes_api._names_requested
