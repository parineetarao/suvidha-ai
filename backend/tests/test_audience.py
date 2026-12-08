"""Who sees which scheme, persona by persona, on hand-made schemes (no database, no LLM)."""
from types import SimpleNamespace as NS

import pytest

from app.services import search_decision as sd
from app.services import vocab
from app.services.llm_client import LLMError
from app.services.match_spec import audience_fit, clean_tags, evaluate, normalize_profile, normalize_spec
from scripts import tag_schemes

TAGS = ("topics", "levels", "fields", "special_groups", "conditions", "household_needs", "target_gender")


def spec(**kw):
    tags = {k: kw.pop(k) for k in TAGS if k in kw}
    return {**normalize_spec(kw), **clean_tags(tags), "tags_v": vocab.TAGS_VERSION}


SCHEMES = {
    "everyone": spec(other_conditions=["must be an Indian citizen"]),
    "adult_insurance": spec(age_min=18, age_max=50, other_conditions=["bank account"], topics=["insurance"]),
    "pension": spec(age_min=60, topics=["pension"]),
    "school": spec(occupations_any=["student"], levels=["primary", "secondary"], topics=["scholarship"]),
    "college": spec(occupations_any=["student"], levels=["undergraduate"], topics=["scholarship"]),
    "masters": spec(occupations_any=["student"], levels=["postgraduate"], topics=["scholarship"]),
    "phd": spec(levels=["doctoral"], topics=["scholarship"]),
    "girls_college": spec(gender="female", occupations_any=["student"], levels=["undergraduate"],
                          topics=["scholarship"]),
    "boys_school": spec(gender="male", occupations_any=["student"], levels=["secondary"]),
    "girl_child": spec(gender="female", age_max=10),
    "women": spec(gender="female", age_min=21, age_max=60),
    "trans": spec(target_gender="transgender"),
    "widow": spec(gender="female", flags_all=["widow"]),
    "disabled_student": spec(occupations_any=["student"], flags_all=["disabled"]),
    "sc_student": spec(occupations_any=["student"], categories_any=["SC"]),
    "st": spec(categories_any=["ST"]),
    "obc": spec(categories_any=["OBC"]),
    "minority": spec(categories_any=["Minority"], special_groups=["minority_religion"]),
    "soldier_ward": spec(occupations_any=["student"], special_groups=["ex_serviceman_family"]),
    "builder_ward": spec(occupations_any=["construction_worker"], special_groups=["construction_worker_family"]),
    "orphan": spec(age_max=18, special_groups=["orphan"]),
    "cancer": spec(special_groups=["cancer_patient"], conditions=["cancer"], topics=["health"]),
    "heart": spec(conditions=["heart_disease"], topics=["health"]),
    "hiv_pension": spec(special_groups=["hiv_positive"], conditions=["hiv"], topics=["pension"]),
    "journalist_loan": spec(special_groups=["journalist"], topics=["loan"]),
    "women_loan": spec(gender="female", topics=["loan"]),
    "lpg": spec(gender="female", flags_all=["bpl"], household_needs=["lpg"]),
    "labour_electricity": spec(special_groups=["labour_board_member"], household_needs=["electricity"]),
}


def shown(query, **profile):
    prof = normalize_profile(sd.apply_query_hints(profile, query))
    ctx = sd.build_context(query, prof, 100, sd.Settings())
    found = []
    for code, sp in SCHEMES.items():
        s = NS(scheme_code=code, name=code, ministry="", eligibility_text="", eligibility_rules={"match_spec": sp})
        d = sd.decide(s, ctx, 50)
        if d.included:
            found.append(d)
    return [d.scheme.scheme_code for d in sorted(found, key=lambda d: d.sort_key)]


@pytest.mark.parametrize("query,profile,include,exclude", [
    # ---- life stages; "everyone" and "adult_insurance" are open to all, so they need a topic ----
    ("I am a girl", {}, "school college girls_college girl_child",
     "everyone phd boys_school trans widow disabled_student soldier_ward orphan pension"),
    ("I am a boy", {}, "school college boys_school",
     "everyone phd girls_college girl_child women trans pension adult_insurance"),
    ("my kid", {}, "school", "college masters phd adult_insurance pension"),
    ("I am 12", {"age": 12}, "school", "college masters phd adult_insurance"),
    ("I am 19", {"age": 19}, "college", "school masters phd pension"),
    ("I am 22", {"age": 22}, "college masters", "school phd"),
    ("I am 40", {"age": 40}, "", "everyone adult_insurance pension school college phd girl_child"),
    ("I am 70", {"age": 70}, "pension", "everyone adult_insurance college phd widow"),
    # ---- gender ----
    ("I am a man", {"gender": "male", "life_stage": "adult"}, "", "adult_insurance everyone women widow trans lpg"),
    ("I am a transgender person", {}, "trans", "everyone women girl_child girls_college widow boys_school"),
    ("I am a transgender student", {"is_student": True}, "trans college school", "girls_college boys_school"),
    # ---- categories ----
    ("I am an SC student", {"categories": ["SC"], "is_student": True}, "sc_student college", "st obc minority"),
    ("I am from a scheduled tribe", {"categories": ["ST"]}, "st", "sc_student obc minority"),
    ("I am from a PVTG", {"categories": ["PVTG"]}, "st", "sc_student obc"),
    ("I am OBC", {"categories": ["OBC"]}, "obc", "sc_student st minority"),
    ("I am Muslim", {"religion": "muslim"}, "minority", "sc_student st obc"),
    ("I am Hindu and 30", {"religion": "hindu", "age": 30}, "", "minority"),
    # ---- special groups ----
    ("I am a student", {"is_student": True}, "college", "soldier_ward disabled_student trans"),
    ("My father is an ex-serviceman", {"is_student": True, "special_groups": ["ex_serviceman_family"]},
     "soldier_ward college", "builder_ward"),
    ("I study, my father is a construction worker",
     {"is_student": True, "special_groups": ["construction_worker_family"]}, "builder_ward", "soldier_ward"),
    ("I am an orphan aged 10", {"age": 10, "special_groups": ["orphan"]}, "orphan school", "soldier_ward"),
    ("I am a widow", {"gender": "female", "is_widow": True}, "widow", "cancer trans"),
    ("I am disabled and I study", {"is_student": True}, "disabled_student", "soldier_ward"),
    ("I am not disabled, I study", {"is_student": True}, "college", "disabled_student"),
    # ---- illness ----
    ("I have cancer", {"conditions": ["cancer"], "topics": ["health"]}, "cancer", "heart hiv_pension"),
    ("I am HIV positive", {"special_groups": ["hiv_positive"], "topics": ["health"]}, "hiv_pension", "cancer heart"),
    ("I need help with treatment", {"topics": ["health"]}, "", "cancer heart hiv_pension"),
    # ---- needs ----
    ("I need a loan", {"topics": ["loan"]}, "", "journalist_loan"),
    ("I am a journalist and need a loan", {"topics": ["loan"]}, "journalist_loan", "lpg"),
    ("I am a woman and need a gas connection", {"gender": "female", "topics": ["cash_assistance"]}, "lpg",
     "women women_loan widow"),
    ("help with my electricity bill", {}, "labour_electricity", "lpg everyone"),
])
def test_persona(query, profile, include, exclude):
    codes = shown(query, **profile)
    assert set(include.split()) <= set(codes), codes
    assert not set(exclude.split()) & set(codes), codes


def test_life_stage_decides_the_order_of_a_vague_query():
    girl, boy = shown("I am a girl"), shown("I am a boy")
    assert girl.index("girls_college") < girl.index("women") and girl.index("girl_child") < girl.index("women")
    assert "women" not in boy


def test_student_without_an_age_fits_youth_schemes():
    apprentice = spec(age_min=14, age_max=35)
    student = {"life_stage": "adult", "is_student": True}
    assert audience_fit(apprentice, normalize_profile({**student, "education_level": "diploma_iti"})).stage_fit
    assert not audience_fit(apprentice, normalize_profile({**student, "education_level": "primary"})).stage_fit


def test_guessed_adult_stage_does_not_make_a_query_specific():
    def facts(**p):
        return sd.build_context("", normalize_profile(p), 100, sd.Settings()).n_facts
    widow = {"gender": "female", "state": "Bihar", "is_widow": True}
    assert facts(**widow, life_stage="adult") == facts(**widow) == 3
    assert facts(**widow, age=45) == 4


def test_wanting_a_business_implies_an_entrepreneur():
    sp = spec(occupations_any=["entrepreneur"], topics=["loan"])
    s = NS(scheme_code="m", name="m", ministry="", eligibility_text="", eligibility_rules={"match_spec": sp})
    facts = {"age": 30, "gender": "male", "state": "Bihar", "religion": "muslim", "topics": ["loan"]}

    def decide(query):
        prof = normalize_profile(sd.apply_query_hints(facts, query))
        return sd.decide(s, sd.build_context(query, prof, 100, sd.Settings()), 50)
    assert decide("I want to start my own business").included
    assert decide("I need a loan for my daughter's wedding").gate == sd.CORE_UNKNOWN


def test_working_person_does_not_see_student_schemes():
    vendor = normalize_profile({"occupation_group": "unorganised_worker"})
    assert evaluate(spec(levels=["undergraduate"], topics=["loan"]), vendor)["excluded"]
    assert not evaluate(spec(levels=["undergraduate"]), normalize_profile({"occupation_group": "unemployed"}))["excluded"]
    scientist = normalize_profile({"occupation_group": "engineer_scientist"})
    assert not evaluate(spec(levels=["doctoral"], occupations_any=["engineer_scientist"]), scientist)["excluded"]


def test_widow_implies_female():
    assert normalize_profile({"is_widow": True})["gender"] == "female"


def test_transgender_schemes_come_first():
    assert shown("I am a transgender person")[0] == "trans"


def test_unmentioned_group_is_unknown_and_targeted():
    ev = evaluate(SCHEMES["soldier_ward"], normalize_profile({"is_student": True}))
    assert ev["targeted_unknown"] and ev["targets"] == ["ex_serviceman_family"] and not ev["excluded"]
    assert ev["core_unknown"] == [vocab.GROUP_LABELS["ex_serviceman_family"]]


def test_poverty_is_not_a_targeted_class():
    ev = evaluate(spec(flags_all=["bpl"]), normalize_profile({"gender": "female"}))
    assert ev["core_unknown"] == ["BPL status"] and not ev["targeted_unknown"]


def test_same_fact_is_counted_once():
    sp = spec(occupations_any=["fisherman"], special_groups=["fisher_family"])
    assert evaluate(sp, normalize_profile({"occupation_group": "fisherman"}))["core_sat"] == 1
    assert len(evaluate(sp, normalize_profile({}))["core_unknown"]) == 1
    sp = SCHEMES["cancer"]
    assert evaluate(sp, normalize_profile({"conditions": ["cancer"]}))["core_sat"] == 1


@pytest.mark.parametrize("age,band", [(0, "child"), (14, "child"), (14.5, "young"), (15, "young"), (25, "young"),
                                      (26, "adult"), (59, "adult"), (60, "senior"), (130, "senior")])
def test_age_bands(age, band):
    assert normalize_profile({"age": age})["stage"] == band


def test_stated_study_overrides_the_implied_level():
    prof = normalize_profile({"age": 24, "education_level": "doctoral", "is_student": True})
    assert not prof["implied_levels"] and not evaluate(SCHEMES["phd"], prof)["excluded"]


def test_working_young_person_is_not_assumed_to_study():
    prof = normalize_profile({"age": 22, "occupation_group": "farmer"})
    assert not prof["implied_groups"] and not prof["implied_levels"]
    assert not normalize_profile({"age": 17, "is_student": False})["implied_groups"]


def test_audience_fit_values():
    girl = normalize_profile({"gender": "female", "life_stage": "young"})
    assert audience_fit(SCHEMES["girls_college"], girl) == (True, True, False)
    assert audience_fit(SCHEMES["sc_student"], girl) == (None, True, False)
    assert audience_fit(SCHEMES["boys_school"], girl).demographic_fit is False
    assert audience_fit(SCHEMES["everyone"], girl) == (True, False, True)


def test_unknown_vocabulary_is_dropped():
    prof = normalize_profile({"special_groups": ["orphan", "wizard"], "conditions": "cancer", "household_needs": None,
                              "religion": "jedi"})
    assert prof["special_groups"] == {"orphan", "cancer_patient"} and prof["conditions"] == {"cancer"}
    assert prof["household_needs"] == set() and prof["religion"] is None
    tags = clean_tags({"special_groups": ["orphan", "farmer"], "target_gender": "everyone", "conditions": [None, "hiv"]})
    assert tags["special_groups"] == ["orphan"] and tags["target_gender"] is None and tags["conditions"] == ["hiv"]


def test_vocabulary_is_consistent():
    assert set(vocab.CONDITION_OF_GROUP) <= set(vocab.SPECIAL_GROUPS)
    assert set(vocab.CONDITION_OF_GROUP.values()) <= set(vocab.CONDITIONS)
    assert set(vocab.GROUP_OF_OCCUPATION) <= set(vocab.OCCUPATION_GROUPS)
    assert set(vocab.GROUP_OF_OCCUPATION.values()) <= set(vocab.SPECIAL_GROUPS)
    assert set(vocab.LEVEL_AGES) | {"doctoral"} == set(vocab.LEVELS)
    assert set(vocab.NEED_TOPICS) | vocab.UTILITY_NEEDS == set(vocab.HOUSEHOLD_NEEDS)
    for target in [*vocab.SPECIAL_GROUPS, *vocab.CONDITIONS, *vocab.TARGETED_FLAGS]:
        assert not vocab.mentions("I need help", target)


# ---- scripts/tag_schemes.py ----

def test_upgrade_keeps_older_tags_unless_redo():
    old = {"gender": None, "topics": ["loan"], "levels": [], "fields": [], "tags_v": 1}
    raw = {"topics": ["health"], "special_groups": ["journalist"]}
    new = tag_schemes.merge_tags(old, raw)
    assert new["topics"] == ["loan"] and new["special_groups"] == ["journalist"] and tag_schemes.is_current(new)
    assert tag_schemes.merge_tags(old, raw, redo=True)["topics"] == ["health"]
    assert not tag_schemes.is_current(old)


def test_tagger_waits_longer_after_each_rate_limit(monkeypatch):
    replies = [LLMError("busy", [429]), LLMError("busy", [503]), '{"tags": {"a": {}}}']

    def chat(prompt, timeout):
        r = replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(tag_schemes, "chat_json", chat)
    waits = []
    chunk = [NS(scheme_code="a", name="A", description="", benefits="", eligibility_text="")]
    assert tag_schemes.ask(chunk, sleep=waits.append) == {"a": {}}
    assert waits == [15, 30]
    replies.append('{"a": {"topics": ["loan"]}}')           # no outer "tags"
    assert tag_schemes.ask(chunk, sleep=waits.append) == {"a": {"topics": ["loan"]}}


def test_tagger_does_not_retry_a_bad_key(monkeypatch):
    def chat(prompt, timeout):
        raise LLMError("denied", [401])
    monkeypatch.setattr(tag_schemes, "chat_json", chat)
    with pytest.raises(LLMError):
        tag_schemes.ask([], sleep=lambda s: pytest.fail("waited"))


def test_recheck_picks_schemes_that_name_a_group_without_a_tag():
    def s(name, **tags):
        return NS(scheme_code="a", name=name, description="", benefits="", eligibility_text="",
                  eligibility_rules={"match_spec": spec(**tags)})
    missed = s("Retired Sportsperson Pension")
    assert tag_schemes.untagged_groups(missed) == ["sportsperson"]
    assert "sportsperson'" in tag_schemes.block(missed, hint=True) and "RESTRICTS" not in tag_schemes.block(missed)
    assert not tag_schemes.untagged_groups(s("Retired Sportsperson Pension", special_groups=["sportsperson"]))
    assert not tag_schemes.untagged_groups(s("Old Age Pension"))


def test_fishermen_only_counts_as_a_special_group_without_a_tag():
    ev = evaluate(spec(occupations_any=["fisherman"]), normalize_profile({"is_bpl": True}))
    assert ev["targeted_unknown"] and ev["targets"] == ["fisher_family"] and len(ev["core_unknown"]) == 1
    assert not evaluate(spec(occupations_any=["farmer"]), normalize_profile({"is_bpl": True}))["targeted_unknown"]


def test_reviewed_fixes_win_over_the_llm_and_use_the_vocabulary():
    for code, fix in tag_schemes.FIXES.items():
        cleaned = {**normalize_spec(fix), **clean_tags(fix)}
        assert all(cleaned[k] == v for k, v in fix.items()), code
    old = spec(special_groups=["artist"])
    assert tag_schemes.merge_tags(old, {"special_groups": ["artist"]}, fix={"special_groups": []})["special_groups"] == []
    s = NS(scheme_code="kcvy", eligibility_rules={"featured": True, "match_spec": spec()})
    assert tag_schemes.apply_fixes([s]) == 1 and tag_schemes.apply_fixes([s]) == 0
    assert s.eligibility_rules["match_spec"]["special_groups"] == ["sportsperson"] and s.eligibility_rules["featured"]
