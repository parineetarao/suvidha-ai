"""Cached smart-search results must never outlive the logic that produced them."""
import pytest

from app.api.v1 import schemes as api
from app.schemas.scheme import SchemeMatch, SchemeSearchIn
from app.services import search_cache

BODY = SchemeSearchIn(query="I am a farmer")


@pytest.fixture()
def calls(monkeypatch):
    """In-memory store instead of Redis, and a counter instead of the real search."""
    store, seen = {}, []
    monkeypatch.setattr(api.cache, "get_bytes", store.get)
    monkeypatch.setattr(api.cache, "set_bytes", lambda k, v, ttl: store.__setitem__(k, v))

    def search(body, db):
        seen.append(body.query)
        return [SchemeMatch(scheme_id="x", name="X", match_score=50, reasons=[])]

    monkeypatch.setattr(api, "_smart_search_uncached", search)
    return seen, store


def test_cache_is_off_by_default_in_tests():
    assert not search_cache.enabled()


def test_repeat_query_is_served_from_cache(calls, monkeypatch):
    monkeypatch.setenv("SMART_SEARCH_CACHE", "1")
    first = api.smart_search_schemes(BODY, None)
    assert api.smart_search_schemes(BODY, None) == first
    assert len(calls[0]) == 1


def test_switch_bypasses_reads_and_writes(calls, monkeypatch):
    monkeypatch.setenv("SMART_SEARCH_CACHE", "1")
    api.smart_search_schemes(BODY, None)
    before = dict(calls[1])
    monkeypatch.setenv("SMART_SEARCH_CACHE", "0")
    api.smart_search_schemes(BODY, None)
    api.smart_search_schemes(SchemeSearchIn(query="I am a widow"), None)
    assert len(calls[0]) == 3
    assert calls[1] == before


def test_code_change_misses_old_results(calls, monkeypatch):
    monkeypatch.setenv("SMART_SEARCH_CACHE", "1")
    api.smart_search_schemes(BODY, None)
    monkeypatch.setattr(search_cache, "CODE_STAMP", "changed")
    api.smart_search_schemes(BODY, None)
    assert len(calls[0]) == 2


def test_version_stamp_changes_the_key(monkeypatch):
    keys = {search_cache.result_key(BODY.model_dump())}
    monkeypatch.setattr(search_cache, "TAGS_VERSION", 999)
    keys.add(search_cache.result_key(BODY.model_dump()))
    monkeypatch.setattr(search_cache, "CODE_STAMP", "changed")
    keys.add(search_cache.result_key(BODY.model_dump()))
    assert len(keys) == 3


def test_key_depends_on_query_and_language():
    bodies = [BODY, SchemeSearchIn(query="I am a widow"), SchemeSearchIn(query=BODY.query, language="hi")]
    assert len({search_cache.result_key(b.model_dump()) for b in bodies}) == 3


def test_tuning_change_misses_old_results(monkeypatch):
    old = search_cache.result_key(BODY.model_dump())
    monkeypatch.setenv("SMART_SEARCH_FEATURED_BONUS", "77")
    assert search_cache.result_key(BODY.model_dump()) != old


def test_stamp_follows_file_content(tmp_path):
    f = tmp_path / "vocab.py"
    f.write_text("TOPICS = ['loan']")
    old = search_cache.source_stamp([f])
    assert search_cache.source_stamp([f]) == old
    f.write_text("TOPICS = ['loan', 'pension']")
    assert search_cache.source_stamp([f]) != old


def test_stamp_covers_matcher_and_extractor():
    names = {f.name for f in search_cache.search_source_files()}
    assert {"match_spec.py", "query_understanding.py", "event_gate.py", "schemes.py"} <= names
