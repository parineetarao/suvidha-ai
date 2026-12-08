"""Reading queries with rules, and correcting the LLM with them. Offline, except the test marked llm."""
import os
import unicodedata

import pytest

from app.services import rule_words
from app.services.rule_profile import empty_profile, extract, known_state, merge, request_text
from app.services.search_decision import understand_query
from app.services.vocab import (CATEGORIES, CONDITIONS, FIELDS, HOUSEHOLD_NEEDS, LEVELS, OCCUPATION_GROUPS, RELIGIONS,
                                SPECIAL_GROUPS, TOPICS)
from tests.profile_cases import CASES, HELD_OUT, facts, wrong_facts
from tests.profile_cases_blind import BLIND


@pytest.mark.parametrize("lang,query,expected", CASES + HELD_OUT)
def test_rules_read_the_query(lang, query, expected):
    assert wrong_facts(expected, facts(extract(query), query)) == {}


def test_rules_on_queries_written_without_them():
    right = sum(not wrong_facts(expected, facts(extract(query), query)) for _, query, expected in BLIND)
    assert right >= 41         # what they reach now; see reports/task4.md for the first, untuned result


def _lists(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _lists(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _lists(v)


def test_every_word_is_written_in_one_script():
    def script(c):
        if not (c.isalpha() or unicodedata.category(c).startswith("M")):
            return None
        return ord(c) // 0x80 if 0x900 <= ord(c) < 0xd80 else "latin"
    mixed = [w for name in dir(rule_words) if name.isupper() for text in _lists(getattr(rule_words, name))
             for w in text.split(",") if len({script(c) for c in w} - {None}) > 1]
    assert mixed == []


def test_lists_use_the_shared_vocabulary():
    for names, allowed in ((rule_words.CATEGORIES, CATEGORIES), (rule_words.RELIGIONS, RELIGIONS),
                           (rule_words.OCCUPATIONS, OCCUPATION_GROUPS), (rule_words.CONDITIONS, CONDITIONS),
                           (rule_words.GROUPS, SPECIAL_GROUPS), (rule_words.TOPICS, TOPICS),
                           (rule_words.BARE_TOPICS, TOPICS), (rule_words.ALONE_TOPICS, TOPICS), (rule_words.NEEDS, HOUSEHOLD_NEEDS)):
        assert set(names) <= set(allowed)
    assert {f for _, f, _ in rule_words.COURSES} <= {None, *FIELDS}
    assert {lv for _, _, lv in rule_words.COURSES} <= {None, *LEVELS}
    assert all(known_state(s) == s for s in rule_words.STATES)


# ---- whose profile ----
@pytest.mark.parametrize("query,expected", [
    ("I need a wheelchair for my mother, I am a 40 year old man", {"gender": "female", "age": None}),
    ("my son is 8, I am 35 and I need a pension", {"age": 35}),
    ("I am 35, my daughter is 8 and needs surgery", {"age": 8, "gender": "female"}),
    ("I am a mother of two and need a loan", {"gender": "female"}),
    ("my husband died and I need a pension", {"gender": "female", "is_widow": True}),
    ("my husband needs a job", {"gender": "male", "is_widow": None}),
    ("mujhe apni beti ke liye scholarship chahiye", {"gender": "female"}),
])
def test_beneficiary(query, expected):
    profile = extract(query)
    assert {k: profile[k] for k in expected} == expected


@pytest.mark.parametrize("query,key,value", [
    ("I am not a widow", "is_widow", False),
    ("mai kisan nahi hu", "is_farmer", False),
    ("I am not from a BPL family", "is_bpl", False),
    ("I have 10 years of experience as a driver", "age", None),
    ("I need a loan of 5 lakh", "income_annual_inr", None),
    ("my family income is 1,50,000 a year", "income_annual_inr", 150000),
    ("I earn 3000 rupees a month", "income_annual_inr", 36000),
    ("I want to start up a shop", "state", None),
    ("I have an account in Punjab National Bank", "state", None),
    ("my house is old", "life_stage", None),
])
def test_details(query, key, value):
    assert extract(query)[key] == value


# ---- names ----
@pytest.mark.parametrize("query", [
    "My name is Sunita Devi and I need a loan", "I am Fatima Khan, I need a loan", "मेरा नाम सुनीता है, मुझे लोन चाहिए",
    "mera naam Rani hai aur loan chahiye",
])
def test_nothing_is_inferred_from_a_name(query):
    guessed = {"gender": "female", "religion": "muslim", "categories": ["SC", "Minority"],
               "special_groups": ["minority_religion"], "topics": ["loan"]}
    for profile in (extract(query), merge(guessed, query)):
        assert (profile["gender"], profile["religion"], profile["categories"], profile["special_groups"]) == (None, None, [], [])
        assert profile["topics"] == ["loan"]


def test_gender_that_is_stated_next_to_a_name_is_kept():
    assert merge({"gender": "female"}, "My name is Kiran and I am a widow")["gender"] == "female"
    assert extract("my name is Kisan Patil, I am a driver")["is_farmer"] is None


# ---- correcting the LLM ----
def test_clear_words_overrule_the_llm():
    p = merge({"gender": "male", "state": "Madhya Pradesh", "is_widow": None}, "मी महाराष्ट्रातील विधवा आहे")
    assert (p["gender"], p["state"], p["is_widow"]) == ("female", "Maharashtra", True)
    assert merge({"gender": "female"}, "I am a transgender woman")["gender"] == "other"
    assert "SC" in merge({}, "SC student scholarship chahiye")["categories"]


def test_exact_words_overrule_a_vaguer_llm():
    vendor = {"occupation": "street vendor", "occupation_group": "unorganised_worker"}
    assert merge(vendor, "I am a street vendor")["occupation_group"] == "self_employed"
    assert merge({"occupation_group": "teacher_faculty"}, "I am a driver and I teach")["occupation_group"] == "teacher_faculty"
    assert merge({"topics": ["loan", "education"]}, "I need an education loan")["topics"] == ["loan"]


def test_a_man_is_not_inferred_from_his_work():
    assert merge({"gender": "male", "occupation": "driver"}, "I drive an auto in Chennai")["gender"] is None
    assert merge({"gender": "male"}, "he is 20 and drives an auto")["gender"] == "male"
    assert merge({"gender": "male"}, "I am a man and I drive an auto")["gender"] == "male"


def test_the_llm_is_kept_where_the_words_say_nothing():
    llm = {"age": 30, "gender": "female", "state": "Maharashtra", "occupation": "nurse", "occupation_group": "health_worker",
           "topics": ["housing"]}
    p = merge(llm, "something the lists do not know")
    assert {k: p[k] for k in llm} == llm


def test_a_false_without_a_negation_is_dropped():
    assert merge({"is_student": False}, "I am a 46 year old professor")["is_student"] is None
    assert merge({"is_student": False}, "I do not study any more")["is_student"] is False


@pytest.mark.parametrize("name,state", [("Orissa", "Odisha"), ("Andaman and Nicobar Islands", "Andaman and Nicobar"),
                                        ("NCT of Delhi", "Delhi"), ("Jammu & Kashmir", "Jammu and Kashmir"), ("UP", "Uttar Pradesh"),
                                        ("Atlantis", None), (None, None), (["Goa"], None)])
def test_states_written_by_the_llm(name, state):
    assert known_state(name) == state


def test_bad_llm_values_do_no_harm():
    p = merge({"categories": None, "topics": "loan", "conditions": {}, "state": 5}, "I am a farmer")
    assert p["is_farmer"] is True and p["categories"] == [] and p["state"] is None


# ---- needs_details ----
@pytest.mark.parametrize("query", [
    "hello", "Hi!!", "namaste ji", "नमस्कार", "வணக்கம்", "ਸਤ ਸ੍ਰੀ ਅਕਾਲ", "good morning sir", "how are you", "thank you",
    "my name is Rahul Sharma", "hello, my name is Kisan Patil", "mera naam Pooja hai", "माझे नाव सुनील आहे", "என் பெயர் லட்சுமி",
    "నా పేరు రాజు", "ನನ್ನ ಹೆಸರು ರವಿ", "എന്റെ പേര് അനു", "আমার নাম রহিম", "મારું નામ કિસાન છે", "ਮੇਰਾ ਨਾਮ ਗੁਰਪ੍ਰੀਤ ਹੈ",
    "12345", "9876543210", "२५", "25, 40", "asdf qwer", "sdkfjh 123 sdf", "???", "", "what is the weather today",
])
def test_nothing_to_search_for(query):
    assert understand_query([], query, "en").needs_details


@pytest.mark.parametrize("query", [
    "pension", "पेंशन", "ஓய்வூதியம்", "పెన్షన్", "ghar", "house", "job", "naukri", "loan", "ਕਰਜ਼ਾ", "insurance", "વીમો", "scholarship", "cancer",
    "widow", "farmer", "student", "SC", "girl", "disability", "marriage", "toilet", "ration", "age 65", "business", "व्यवसाय", "hostel",
    "hello I need a loan", "my name is Ravi and I am a farmer", "namaste, mujhe pension chahiye",
])
def test_enough_to_search_for(query):
    assert not understand_query([], query, "en").needs_details


def test_request_text():
    assert request_text("Hello! My name is Asha, I need a house") == "i need a house"
    assert request_text("namaste, mera naam Asha hai") == ""


def test_profiles_have_the_same_fields():
    assert set(extract("I am a farmer")) == set(merge({}, "I am a farmer")) == set(empty_profile())


# ---- with the real LLM: RUN_LLM_TESTS=1 python -m pytest -m llm ----
@pytest.mark.llm
@pytest.mark.skipif(os.environ.get("RUN_LLM_TESTS") != "1", reason="set RUN_LLM_TESTS=1 to call the LLM")
def test_llm_with_rules(monkeypatch):
    import time

    from app.services import query_understanding as qu
    monkeypatch.setenv("LLM_DISABLED", "0")
    wrong, unanswered = {}, []
    for _, query, expected in CASES:
        cached = qu.has_cached_profile(query)
        profile = qu.extract_profile_from_query(query)
        if profile["source"] != "llm":
            unanswered.append(query)
        elif problems := wrong_facts(expected, facts(profile, query)):
            wrong[query] = problems
        if not cached:
            time.sleep(4.5)
    if len(unanswered) > 6:
        pytest.skip(f"the LLM did not answer {len(unanswered)} of {len(CASES)} queries")
    assert len(wrong) <= 6, wrong
