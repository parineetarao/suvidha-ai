"""What happens when the LLM is slow, over quota, broken or switched off. No network: httpx is replaced."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.v1 import schemes as api
from app.db.session import get_db
from app.main import app
from app.models.scheme import Scheme
from app.schemas.scheme import SchemeMatch, SchemeSearchIn
from app.services import llm_client, scheme_catalog, search_cache
from app.services import query_understanding as qu
from app.services.llm_client import LLMError, chat_json
from app.services.match_spec import clean_tags, normalize_spec
from app.services.vocab import TAGS_VERSION

PROFILE = {"gender": "female", "is_widow": True, "has_request": True, "raw_language": "en"}


def reply(status, content="", **headers):
    return httpx.Response(status, json={"choices": [{"message": {"content": content}}]}, headers=headers)


@pytest.fixture()
def llm(monkeypatch, tmp_path):
    """Two providers that give the queued answers, a recorded clock, and an empty profile cache."""
    class Fake:
        answers, asked, slept, now = [], [], [], 1000.0
    fake = Fake()
    fake.answers, fake.asked, fake.slept = [], [], []

    def post(url, **kw):
        fake.asked.append(url)
        answer = fake.answers.pop(0) if fake.answers else reply(429)
        if isinstance(answer, Exception):
            raise answer
        return answer

    def sleep(seconds):
        fake.slept.append(seconds)
        fake.now += seconds
    monkeypatch.setenv("LLM_DISABLED", "0")
    monkeypatch.setattr(llm_client, "_chain", lambda: [("a", "http://a", "k", "m"), ("b", "http://b", "k", "m")])
    monkeypatch.setattr(llm_client.httpx, "post", post)
    monkeypatch.setattr(llm_client.time, "sleep", sleep)
    monkeypatch.setattr(llm_client.time, "monotonic", lambda: fake.now)
    monkeypatch.setattr(llm_client.random, "uniform", lambda a, b: 1.0)
    monkeypatch.setattr(llm_client, "_down_until", 0.0)
    monkeypatch.setattr(qu, "_CACHE_FILE", tmp_path / "profiles.json")
    monkeypatch.setattr(qu, "_PCACHE", {})
    return fake


# ---- the client ----
def test_second_provider_answers_without_waiting(llm):
    llm.answers = [reply(429), reply(200, "hi")]
    assert chat_json("x") == "hi" and llm.slept == []


def test_pauses_grow_exponentially(llm):
    with pytest.raises(LLMError) as exc:
        chat_json("x", attempts=4)
    assert llm.slept == [2, 4, 8] and exc.value.statuses == [429] * 8


def test_retry_after_is_respected(llm):
    llm.answers = [reply(429, **{"retry-after": "7"}), reply(503, **{"retry-after": "9"}), reply(200, "ok")]
    assert chat_json("x") == "ok" and llm.slept == [7]


def test_permanent_errors_are_not_retried(llm):
    llm.answers = [reply(401), reply(404)]
    with pytest.raises(LLMError):
        chat_json("x")
    assert len(llm.asked) == 2 and llm.slept == []


def test_only_the_provider_that_may_recover_is_retried(llm):
    llm.answers = [reply(401), httpx.ReadTimeout("slow"), reply(200, "ok")]
    assert chat_json("x") == "ok" and llm.asked == ["http://a", "http://b", "http://b"]


def test_deadline_stops_retries(llm):
    with pytest.raises(LLMError):
        chat_json("x", attempts=10, deadline=7)
    assert sum(llm.slept) < 7


def test_one_outage_costs_one_wait(llm):
    with pytest.raises(LLMError):
        chat_json("x", interactive=True)
    calls = len(llm.asked)
    with pytest.raises(LLMError):
        chat_json("y", interactive=True)
    assert len(llm.asked) == calls and llm_client.cooling_down()
    llm.now += llm_client.COOLDOWN + 1
    llm.answers = [reply(200, "back")]
    assert chat_json("y", interactive=True) == "back"


# ---- profile extraction ----
def test_an_answer_is_cached_and_reused(llm):
    llm.answers = [reply(200, json.dumps(PROFILE))]
    first = qu.extract_profile_from_query("I am a widow")
    assert first == qu.extract_profile_from_query("  i am a WIDOW ") and len(llm.asked) == 1
    assert first["source"] == "llm" and first["is_widow"] is True
    assert list(json.loads(qu._CACHE_FILE.read_text(encoding="utf-8"))) == [qu._cache_key("i am a widow")]


@pytest.mark.parametrize("answers", [
    [], [httpx.ConnectError("down")] * 6, [reply(500)] * 6, [reply(200, "sorry, I cannot")], [reply(200, "{}")], [reply(200, "{broken")],
])
def test_a_failed_call_falls_back_to_rules_and_is_not_cached(llm, answers):
    llm.answers = list(answers)
    p = qu.extract_profile_from_query("मी विधवा आहे")
    assert (p["source"], p["is_widow"], p["gender"]) == ("rules", True, "female")
    assert qu._PCACHE == {} and not qu._CACHE_FILE.exists() and qu.is_fallback("मी विधवा आहे")
    llm.now += 100
    llm.answers = [reply(200, json.dumps(PROFILE))]
    assert qu.extract_profile_from_query("मी विधवा आहे")["source"] == "llm" and not qu.is_fallback("मी विधवा आहे")


def test_greetings_and_numbers_spend_no_quota(llm):
    for q in ("hello", "my name is Rahul", "12345", ""):
        assert qu.extract_profile_from_query(q)["has_request"] is False and not qu.is_fallback(q)
    assert llm.asked == []


def test_disabled_ignores_the_llm_and_its_cache(llm, monkeypatch):
    qu._PCACHE[qu._cache_key("I am a farmer")] = {"occupation_group": "fisherman"}
    monkeypatch.setenv("LLM_DISABLED", "1")
    p = qu.extract_profile_from_query("I am a farmer")
    assert (p["source"], p["occupation_group"]) == ("rules", "farmer") and llm.asked == []
    assert not qu.is_fallback("I am a farmer")
    with pytest.raises(LLMError):
        chat_json("x")


# ---- search results ----
def test_results_of_a_fallback_are_not_cached(llm, monkeypatch):
    store = {}
    monkeypatch.setenv("SMART_SEARCH_CACHE", "1")
    monkeypatch.setattr(api.cache, "get_bytes", store.get)
    monkeypatch.setattr(api.cache, "set_bytes", lambda k, v, ttl: store.__setitem__(k, v))

    def search(body, db):
        qu.extract_profile_from_query(body.query)
        return [SchemeMatch(scheme_id="x", name="X", match_score=50, reasons=[])]
    monkeypatch.setattr(api, "_smart_search_uncached", search)
    body = SchemeSearchIn(query="I am a widow")
    assert api.smart_search_schemes(body, None) and store == {}
    llm.now += 100
    llm.answers = [reply(200, json.dumps(PROFILE))]
    assert api.smart_search_schemes(body, None) and len(store) == 1


def test_rule_only_results_have_their_own_cache_key(monkeypatch):
    keys = set()
    for value in ("0", "1"):
        monkeypatch.setenv("LLM_DISABLED", value)
        keys.add(search_cache.result_key({"query": "x"}))
    assert len(keys) == 2


@pytest.mark.parametrize("off", ["1", "0"])
def test_endpoints_work_without_the_llm(llm, db_session, monkeypatch, off):
    """Switched off, or every call answered with 429."""
    monkeypatch.setenv("LLM_DISABLED", off)
    for code, kw in (("widow", {"gender": "female", "flags_all": ["widow"]}), ("farm", {"occupations_any": ["farmer"]})):
        spec = {**normalize_spec(kw), **clean_tags({}), "tags_v": TAGS_VERSION}
        db_session.add(Scheme(scheme_code=code, name=f"{code} support", is_published=True, translations={},
                              eligibility_rules={"match_spec": spec}))
    db_session.commit()
    monkeypatch.setattr(scheme_catalog, "_cached", (None, ()))
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        client, q = TestClient(app), {"query": "मी विधवा आहे", "language": "mr"}
        assert [r["scheme_id"] for r in client.post("/api/v1/schemes/smart-search", json=q).json()] == ["widow"]
        body = client.post("/api/v1/schemes/understand", json=q).json()
        assert body["intent"] == "search" and body["profile"]["source"] == "rules"
        assert client.post("/api/v1/schemes/refine", json=q).json()["total"] == 1
        hello = client.post("/api/v1/schemes/understand", json={"query": "hello", "language": "en"}).json()
        assert hello["intent"] == "needs_details" and hello["message"]
    finally:
        app.dependency_overrides.clear()
        scheme_catalog._cached = (None, ())
    assert len(llm.asked) == (0 if off == "1" else 6)         # one round of attempts for the whole session
