"""Each gate of the smart-search decision, on small hand-made schemes (no database, no LLM)."""
from types import SimpleNamespace as NS

import pytest

from app.services import search_decision as sd
from app.services.match_spec import normalize_profile, normalize_spec


def scheme(code="x", name="Some Scheme", spec=None, ministry="Ministry Of Education", text="", featured=False, tags=None):
    rules = {"featured": featured}
    if spec is not None:
        rules["match_spec"] = {**normalize_spec(spec), **({"tags_v": 1, **tags} if tags is not None else {})}
    return NS(scheme_code=code, name=name, ministry=ministry, eligibility_text=text, eligibility_rules=rules)


def ctx(query="I need help", n_ranked=100, settings=sd.Settings(), **profile):
    return sd.build_context(query, normalize_profile(sd.apply_query_hints(profile, query)), n_ranked, settings)


GIRL = {"gender": "female", "life_stage": "young"}
WOMEN = {"gender": "female"}


@pytest.mark.parametrize("s,c,rank,gate", [
    (scheme(), ctx(**GIRL), 0, sd.NO_SPEC),
    (scheme(spec={}), ctx(**GIRL), 0, sd.NO_BASIS),
    (scheme(name="Kanyadan Scheme", spec=WOMEN), ctx(**GIRL), 0, sd.LIFE_EVENT),
    (scheme(spec={"occupations_any": ["student"], "other_conditions": ["enrolled in a PhD"]}),
     ctx(occupation_group="teacher_faculty"), 0, sd.ENROLMENT),
    (scheme(spec={"gender": "male"}), ctx(**GIRL), 0, sd.EXCLUDED),
    (scheme(spec=WOMEN, tags={"topics": ["loan"]}), ctx(topics=["pension"], **GIRL), 0, sd.OFF_TOPIC),
    (scheme(spec=WOMEN), ctx(topics=["pension"], **GIRL), 15, sd.OFF_TOPIC),
    (scheme(spec={"income_max": 100000}), ctx(**GIRL), 0, sd.AUDIENCE),
    (scheme(spec={"gender": "female", "flags_all": ["widow", "bpl"]}), ctx(**GIRL), 0, sd.CORE_UNKNOWN),
    (scheme(spec=WOMEN), ctx(), 15, sd.NOT_RELEVANT),
    (scheme(spec=WOMEN), ctx(**GIRL), 0, sd.INCLUDED),
])
def test_gate(s, c, rank, gate):
    d = sd.decide(s, c, rank)
    assert (d.gate, d.included) == (gate, gate == sd.INCLUDED)
    assert d.reason


def test_low_confidence_gate_reports_the_score():
    s = scheme(spec={"occupations_any": ["student"], "other_conditions": ["a", "b", "c"]},
               tags={"topics": ["internship"], "levels": ["undergraduate"]})
    d = sd.decide(s, ctx(topics=["internship"], **GIRL), 50)
    assert d.gate == sd.LOW_CONFIDENCE
    assert d.conf < sd.MIN_CONFIDENCE


def test_specific_query_tolerates_no_unknown_core_criterion():
    s = scheme(spec={"gender": "female", "flags_all": ["bpl"]})
    assert sd.decide(s, ctx(gender="female"), 0).included
    d = sd.decide(s, ctx(gender="female", age=45, state="Bihar", is_widow=True), 0)
    assert d.gate == sd.CORE_UNKNOWN and "specific" in d.reason


def test_featured_bonus_and_state_penalty_change_only_the_sort_key():
    plain = sd.decide(scheme(spec=WOMEN), ctx(**GIRL), 0)
    featured = sd.decide(scheme(spec=WOMEN, featured=True), ctx(**GIRL), 0)
    assert (featured.key - plain.key, featured.conf) == (30, plain.conf)
    cfg = sd.Settings(state_penalty=15)
    no_penalty = sd.Settings(state_penalty=0)
    local = scheme(spec=WOMEN, ministry="Kerala")
    assert sd.decide(local, ctx(settings=no_penalty, **GIRL), 0).key - sd.decide(local, ctx(settings=cfg, **GIRL), 0).key == 15


def test_scheme_missing_from_the_ranking_counts_as_last():
    assert sd.decide(scheme(spec=WOMEN), ctx(n_ranked=7, **GIRL)).rank == 7


def test_named_scheme_is_shown_even_when_not_eligible():
    d = sd.decide_named(scheme(spec={"gender": "female"}), ctx(gender="male"))
    assert d.included and d.pinned and d.conf == 60 and d.ev["violations"]


def test_disability_word_in_the_query_becomes_a_fact():
    assert sd.apply_query_hints({}, "मैं विकलांग हूँ")["is_disabled"] is True
    assert "is_disabled" not in sd.apply_query_hints({}, "I am a farmer")
