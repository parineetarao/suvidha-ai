"""POST /schemes/voice-search answers with smart-search's results, and with the strict match when there are none."""

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import schemes as schemes_api
from app.db.session import get_db
from app.main import app
from app.models.scheme import Scheme
from app.schemas.scheme import MatchReason, SchemeMatch

URL = "/api/v1/schemes/voice-search"


@pytest.fixture()
def api(db_session):
    """No `with`: skips the startup hook, so the ML models are not loaded."""
    db_session.add(Scheme(scheme_code="kcc", name="Kisan Credit Card", is_published=True,
                          eligibility_rules={"occupations": ["farmer"]}))
    db_session.commit()
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)
    app.dependency_overrides.clear()


def _search(api):
    response = api.post(URL, json={"text": "I am a farmer", "language": "en", "limit": 1})
    assert response.status_code == 200
    return response.json()


def test_smart_search_results_are_answered_up_to_the_limit_with_the_explanation_only(api, monkeypatch):
    found = [SchemeMatch(scheme_id=code, name=code, match_score=80, reasons=[
        MatchReason(factor="status", matched="eligible", weight=0),
        MatchReason(factor="llm_eligibility", matched="Matches your details: farmer.", weight=80),
    ]) for code in ("a", "b")]
    monkeypatch.setattr(schemes_api, "smart_search_schemes", lambda body, db: found)
    out = _search(api)
    assert [r["scheme_id"] for r in out["results"]] == ["a"]
    assert [r["factor"] for r in out["results"][0]["reasons"]] == ["llm_eligibility"]
    assert out["parsed_profile"]["occupations"] == ["farmer"]


def test_no_smart_search_results_falls_back_to_the_strict_match(api, monkeypatch):
    monkeypatch.setattr(schemes_api, "smart_search_schemes", lambda body, db: [])
    assert [r["scheme_id"] for r in _search(api)["results"]] == ["kcc"]


def test_a_smart_search_failure_falls_back_to_the_strict_match(api, monkeypatch):
    def fail(body, db):
        raise RuntimeError("LLM down")

    monkeypatch.setattr(schemes_api, "smart_search_schemes", fail)
    assert [r["scheme_id"] for r in _search(api)["results"]] == ["kcc"]
