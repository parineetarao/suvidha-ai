"""Result selection: tiers, vague and specific mode, topics, scheme families, the catalogue and the endpoints."""
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.scheme import Scheme
from app.services import query_understanding, scheme_catalog
from app.services import search_decision as sd
from app.services.match_spec import is_specific, normalize_profile, normalize_spec
from app.services.refine import FACTS, missing_facts
from app.services.scheme_catalog import family_key, published_schemes
from app.services.vocab import topics_in

S = "/api/v1/schemes"


def rules(featured=False, topics=(), **spec):
    tags = {k: spec.pop(k) for k in ("levels", "fields", "special_groups", "household_needs") if k in spec}
    return {"featured": featured, "match_spec": {**normalize_spec(spec), **tags, "topics": list(topics), "tags_v": 2}}


def scheme(code="x", name=None, ministry="", text="", benefits="", **kw):
    return NS(scheme_code=code, name=name or code, ministry=ministry, eligibility_text=text, description="",
              benefits=benefits, eligibility_rules=rules(**kw))


def ctx(query="help", **profile):
    return sd.build_context(query, normalize_profile(sd.apply_query_hints(profile, query)), 100, sd.Settings())


def ranked(schemes, c):
    """schemes: best semantic match first."""
    found = [sd.decide(s, c, i) for i, s in enumerate(schemes)]
    return sd.limit_families(sorted((d for d in found if d.included), key=lambda d: d.sort_key), c.prof["state"])


def codes(decisions):
    return [d.scheme.scheme_code for d in decisions]


# ---- tiers and order ----

@pytest.mark.parametrize("s,c,tier", [
    (scheme(gender="female"), ctx("I am a woman", gender="female", life_stage="adult"), 1),
    (scheme(gender="female", flags_all=["bpl"]), ctx("I am a woman", gender="female"), 2),
    (scheme(occupations_any=["student"]), ctx("I am a boy"), 2),              # likely a student, not confirmed
    (scheme(occupations_any=["student"]), ctx("I study", is_student=True), 1),
    (scheme(gender="female", age_max=10), ctx("I am a girl"), 1),
    (scheme(gender="female", age_min=21), ctx("I am a girl"), 2),             # a girl may be 8
    (scheme(income_max=100000, topics=["housing"]), ctx("I need a house"), 2),
    (scheme(age_min=18, topics=["insurance"]), ctx("insurance"), 3),
])
def test_tier(s, c, tier):
    assert sd.decide(s, c, 0).tier == tier


def test_open_to_all_needs_a_topic():
    s = scheme(age_min=18, topics=["insurance"])
    assert not sd.decide(s, ctx("I am a man", gender="male", life_stage="adult"), 0).included
    assert not sd.decide(s, ctx("I need a loan", topics=["loan"]), 0).included


def test_order_is_tier_then_confidence_then_featured_then_semantic_rank():
    women = {"gender": "female", "topics": ["loan"]}
    schemes = [scheme("open", age_min=18, topics=["loan"]),
               scheme("poor", flags_all=["bpl"], topics=["loan"], featured=True),
               scheme("far_state", states=["Goa"], **women),
               scheme("near", **women), scheme("far", **women), scheme("star", featured=True, **women)]
    out = ranked(schemes, ctx("I am a woman and need a loan", gender="female", topics=["loan"]))
    assert codes(out) == ["star", "near", "far", "far_state", "poor", "open"]


def test_semantic_rank_never_removes_a_tagged_scheme_and_decides_for_an_untagged_one():
    c = ctx("I need a pension", topics=["pension"])
    assert sd.decide(scheme(flags_all=["bpl"], topics=["pension"]), c, 99).included
    untagged = scheme(flags_all=["bpl"])
    del untagged.eligibility_rules["match_spec"]["tags_v"]
    assert sd.decide(untagged, c, 3).included and sd.decide(untagged, c, 15).gate == sd.OFF_TOPIC


# ---- modes ----

@pytest.mark.parametrize("specific,profile", [
    (True, {"age": 20, "state": "Maharashtra", "gender": "female", "is_student": True}),
    (True, {"education_level": "secondary", "state": "Bihar", "is_student": True, "categories": ["SC"]}),
    (True, {"age": 45, "state": "Bihar", "is_widow": True, "is_bpl": True}),
    (False, {"age": 20, "gender": "female", "is_student": True, "field_of_study": "engineering"}),    # no state
    (False, {"state": "Bihar", "gender": "female", "categories": ["SC"], "is_bpl": True}),            # no age
    (False, {"age": 45, "state": "Bihar", "is_widow": True}),                  # widow gives the gender: one fact
    (False, {"age": 45, "state": "Goa", "occupation_group": "fisherman"}),     # and so does the fisher group
    (False, {"education_level": "diploma_iti", "state": "Bihar", "is_student": True}),    # the level stands for the age
    (False, {"age": 30, "state": "Bihar", "religion": "muslim"}),
])
def test_mode(specific, profile):
    assert is_specific(normalize_profile(profile)) is specific


def test_more_details_shorten_the_list():
    schemes = [scheme("girls", gender="female", occupations_any=["student"]),
               scheme("sc", categories_any=["SC"], occupations_any=["student"]),
               scheme("kerala", ministry="Kerala", occupations_any=["student"])]
    girl = {"gender": "female", "is_student": True}
    assert set(codes(ranked(schemes, ctx(**girl)))) == {"girls", "sc", "kerala"}
    assert codes(ranked(schemes, ctx(**girl, age=20, state="Maharashtra"))) == ["girls"]


# ---- topics ----

@pytest.mark.parametrize("topic,s,hit", [
    ("internship", scheme(name="Apprenticeship Promotion", occupations_any=["student"], topics=["skill_training"]), True),
    ("internship", scheme(name="Rural Jobs", occupations_any=["unemployed"], topics=["employment"]), False),
    ("employment", scheme(name="Summer Internship", occupations_any=["student"], topics=["internship"]), True),
    ("loan", scheme(flags_all=["bpl"], topics=["employment"], benefits="half is an interest-free loan"), True),
    ("loan", scheme(flags_all=["bpl"], topics=["employment"], benefits="paid into your loan account"), False),
])
def test_topic_expansion_in_both_directions(topic, s, hit):
    assert sd.decide(s, ctx(topics=[topic]), 50).included is hit


def test_health_insurance_is_one_topic():
    c = ctx("I need health insurance", topics=["insurance"])
    both, crop, camp = (scheme(flags_all=["bpl"], topics=t) for t in (["health", "insurance"], ["insurance"], ["health"]))
    assert [sd.decide(s, c, 0).included for s in (both, crop, camp)] == [True, False, False]


def test_a_house_is_not_a_hostel():
    s = scheme(name="Boys Hostel", occupations_any=["student"], topics=["housing"])
    assert not sd.decide(s, ctx("I need a house", topics=["housing"]), 0).included
    assert sd.decide(s, ctx("I need a hostel", topics=["housing"]), 0).included
    assert sd.decide(s, ctx("I study and need a house", topics=["housing"], is_student=True), 0).included


@pytest.mark.parametrize("topic,queries", [
    ("scholarship", "scholarship|छात्रवृत्ति चाहिए|शिष्यवृत्ती हवी|கல்வி உதவித்தொகை|స్కాలర్\u200cషిప్|ವಿದ್ಯಾರ್ಥಿವೇತನ|സ്കോളർഷിപ്പ്|বৃত্তি|શિષ્યવૃત્તિ|ਸਕਾਲਰਸ਼ਿਪ"),
    ("internship", "internships|इंटर्नशिप|இன்டர்ன்ஷிப்|ఇంటర్న్\u200cషిప్|ಇಂಟರ್ನ್\u200cಶಿಪ್|ഇന്റേൺഷിപ്പ്|ইন্টার্নশিপ|ઇન્ટર્નશિપ|ਇੰਟਰਨਸ਼ਿਪ"),
    ("employment", "I need a job|नौकरी चाहिए|नोकरी हवी|வேலை வேண்டும்|ఉద్యోగం కావాలి|ಕೆಲಸ ಬೇಕು|ജോലി വേണം|চাকরি চাই|નોકરી જોઈએ|ਨੌਕਰੀ ਚਾਹੀਦੀ"),
    ("loan", "loan|लोन|कर्ज हवे|கடன்|రుణం|ಸಾಲ ಬೇಕು|വായ്പ|ঋণ|લોન|ਕਰਜ਼ਾ"),
    ("pension", "pension|पेंशन|पेन्शन|ஓய்வூதியம்|పెన్షన్|ಪಿಂಚಣಿ|പെൻഷൻ|পেনশন|પેન્શન|ਪੈਨਸ਼ਨ"),
    ("housing", "I need a house|घर चाहिए|घर हवे|வீடு வேண்டும்|ఇల్లు కావాలి|ಮನೆ ಬೇಕು|വീട് വേണം|বাড়ি চাই|ઘર જોઈએ|ਘਰ ਚਾਹੀਦਾ"),
    ("insurance", "insurance|बीमा|विमा|காப்பீடு|బీమా|ವಿಮೆ|ഇൻഷുറൻസ്|বীমা|વીમો|ਬੀਮਾ"),
])
def test_topic_words_in_every_language(topic, queries):
    for q in queries.split("|"):
        assert topics_in(q) == [topic], q


@pytest.mark.parametrize("query", ["I am a pensioner", "मैं बीमार हूँ", "मैं बेरोजगार हूँ", "I have a job", "I am a housewife",
                                   "I need a toilet in my house"])
def test_describing_yourself_is_not_asking_for_a_topic(query):
    assert topics_in(query) == []


def test_the_extractor_wins_over_topic_words():
    assert sd.apply_query_hints({"topics": ["education"]}, "I repaid my loan, now I need school fees")["topics"] == ["education"]


# ---- families ----

def test_family_key_ignores_states_years_and_filler():
    assert (family_key("Indira Gandhi National Widow Pension Scheme (Maharashtra)")
            == family_key("Indira Gandhi National Widow Pension Scheme-Madhya Pradesh")
            == family_key("The Indira Gandhi National Widow Pension Yojana 2023-24"))
    assert family_key("Widow Pension Scheme") != family_key("Old Age Pension Scheme")
    assert family_key("Delhi 2024") == "delhi 2024"      # nothing left: the name itself


FAMILY = [scheme("kl", "Old Age Pension - Kerala", "Kerala", flags_all=["senior_citizen"]),
          scheme("ga", "Old Age Pension - Goa", "Goa", flags_all=["senior_citizen"]),
          scheme("br", "Old Age Pension - Bihar", "Bihar", flags_all=["senior_citizen"], featured=True),
          scheme("nat", "Old Age Pension", income_max=100000, flags_all=["senior_citizen"]),
          scheme("other", "Elder Care", flags_all=["senior_citizen"])]


def test_unknown_state_shows_two_versions_national_and_featured_first():
    out = ranked(FAMILY, ctx("I am old", life_stage="senior"))
    assert set(codes(out)) == {"br", "nat", "other"}
    assert [d.other_versions for d in out if d.scheme.scheme_code != "other"] == [2, 0]
    assert next(d for d in out if d.scheme.scheme_code == "other").other_versions == 0


def test_known_state_shows_its_own_and_the_national_version():
    out = ranked(FAMILY, ctx("I am old", life_stage="senior", state="Goa"))
    assert set(codes(out)) == {"ga", "nat", "other"} and not any(d.other_versions for d in out)


def test_version_of_another_state_known_only_from_its_name():
    unscoped = scheme("pb", "Old Age Pension (Punjab)", flags_all=["senior_citizen"])
    assert "pb" not in codes(ranked([*FAMILY, unscoped], ctx("I am old", life_stage="senior", state="Goa")))


def test_a_version_asked_for_by_name_is_never_dropped():
    c = ctx("kerala elders", life_stage="senior")
    found = [sd.decide_named(FAMILY[0], c)] + [sd.decide(s, c, 1) for s in FAMILY[1:]]
    out = sd.limit_families(sorted(found, key=lambda d: d.sort_key), None)
    assert codes(out)[0] == "kl" and len([d for d in out if d.scheme.scheme_code != "other"]) == 2


# ---- missing facts ----

def test_missing_facts_are_ranked_by_the_results_that_depend_on_them():
    def d(core=(), sec=()):
        return NS(ev={"core_unknown": list(core), "sec_unknown": list(sec)})
    found = [d(["caste category"], ["state of residence"]), d(sec=["state of residence", "annual income"]),
             d(["orphan status"], ["state of residence", "age"])]
    assert [(k, n) for k, _, n in missing_facts(found)] == [("state", 3), ("age", 1), ("category", 1)]
    assert missing_facts([d(["orphan status"])]) == []


def test_every_fact_answers_labels_that_evaluate_uses():
    everything = normalize_spec({"gender": "female", "age_min": 18, "income_max": 1, "categories_any": ["SC"],
                                 "occupations_any": ["farmer"], "states": ["Goa"],
                                 "flags_all": ["widow", "disabled", "bpl", "senior_citizen", "transgender"]})
    unknown = set()
    for spec in (everything, {**everything, "flags_all": []}):
        ev = sd.evaluate({**spec, "levels": ["primary"], "fields": ["law"]}, normalize_profile({}))
        unknown |= set(ev["core_unknown"] + ev["sec_unknown"])
    assert unknown == {label for _, labels in FACTS.values() for label in labels}


# ---- database and endpoints ----

@pytest.fixture()
def api(db_session, monkeypatch):
    """Four schemes, and a profile given by the test instead of the LLM."""
    def add(code, name, ministry=None, **kw):
        db_session.add(Scheme(scheme_code=code, name=name, ministry=ministry, is_published=True, translations={},
                              eligibility_rules=rules(**kw)))
    for state in ("Goa", "Kerala", "Bihar"):
        add(state.lower(), f"Girl Support - {state}", state, gender="female")
    add("sc", "SC Girls Grant", gender="female", categories_any=["SC"])
    db_session.commit()
    monkeypatch.setattr(scheme_catalog, "_cached", (None, ()))
    profile = {}
    monkeypatch.setattr(query_understanding, "extract_profile_from_query", lambda q: dict(profile))
    app.dependency_overrides[get_db] = lambda: db_session
    yield NS(client=TestClient(app), profile=profile, db=db_session, add=add)
    app.dependency_overrides.clear()


def test_catalogue_is_reused_until_the_data_changes(api):
    first = published_schemes(api.db)
    assert published_schemes(api.db) is first and len(first) == 4
    api.add("new", "New Scheme", gender="female")
    api.db.commit()
    assert "new" in {s.scheme_code for s in published_schemes(api.db)}


def test_smart_search_exposes_tier_and_other_versions(api):
    out = api.client.post(f"{S}/smart-search", json={"query": "I am a girl"}).json()
    reasons = {r["scheme_id"]: {x["factor"]: x["matched"] for x in r["reasons"]} for r in out}
    assert len(out) == 3 and reasons["sc"]["tier"] == "likely_relevant"
    assert [r["tier"] for r in reasons.values()] == ["built_for_you", "built_for_you", "likely_relevant"]
    assert "1 more" in reasons[out[0]["scheme_id"]]["other_state_versions"]
    assert "other_state_versions" not in reasons[out[1]["scheme_id"]]


def test_translated_names_are_stored_although_results_are_copies(api, monkeypatch):
    from app.services import lazy_translate
    monkeypatch.setattr(lazy_translate, "translate_texts", lambda texts, lang: list(texts))
    monkeypatch.setattr(lazy_translate, "chat_json", lambda *a, **k: '{"sc": {"name": "अनुदान"}}')
    out = api.client.post(f"{S}/smart-search", json={"query": "I am a girl", "language": "hi"}).json()
    assert "अनुदान" in [r["name"] for r in out]
    api.db.expire_all()
    assert api.db.query(Scheme).filter_by(scheme_code="sc").one().translations["hi"]["name"] == "अनुदान"


def test_refine_counts_and_translates(api, monkeypatch):
    from app.services import lazy_translate
    monkeypatch.setattr(lazy_translate, "translate_texts", lambda texts, lang: [f"{lang}:{t}" for t in texts])
    monkeypatch.setattr(lazy_translate, "ensure_translated", lambda *a, **k: None)
    body = api.client.post(f"{S}/refine", json={"query": "I am a girl", "language": "hi"}).json()
    assert (body["mode"], body["total"]) == ("vague", 3)
    assert [(f["key"], f["schemes"]) for f in body["facts"]] == [("state", 2), ("category", 1)]
    assert body["hint"].startswith("hi:") and all(f["label"].startswith("hi:") for f in body["facts"])


def test_a_place_alone_needs_details_everywhere(api):
    api.profile.update(state="Goa", has_request=True)
    q = {"query": "I live in Goa"}
    assert api.client.post(f"{S}/smart-search", json=q).json() == []
    assert api.client.post(f"{S}/understand", json=q).json()["intent"] == "needs_details"
    assert api.client.post(f"{S}/refine", json=q).json() == {"mode": "needs_details", "total": 0, "hint": None, "facts": []}


def test_understand_answers_a_real_query(api):
    api.profile.update(state="Goa", age=20)
    body = api.client.post(f"{S}/understand", json={"query": "I am a 20 year old girl from Goa"}).json()
    assert body["intent"] == "search" and {"key": "state", "value": "Goa"} in body["chips"]
