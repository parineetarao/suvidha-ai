import pytest

from app.services.intent import needs_details_pure
from app.services.match_spec import has_audience, normalize_profile
from app.services.search_decision import apply_query_hints


def audience(query, **profile):
    return has_audience(normalize_profile(apply_query_hints(profile, query)))


@pytest.mark.parametrize("query,profile,known", [
    ("I live in Bihar", {"state": "Bihar"}, False),
    ("I live in Bihar", {"state": "Bihar", "life_stage": "adult"}, False),       # "adult" is only the extractor's guess
    ("my income is 1 lakh", {"income_annual_inr": 100000}, False),
    ("I am not a farmer", {"is_farmer": False}, False),
    ("I am 40", {"age": 40}, True),
    ("I am a boy", {}, True),
    ("I am a nurse", {"occupation_group": "health_worker"}, True),
    ("I am an orphan", {"special_groups": ["orphan"]}, True),
    ("I am SC", {"categories": ["SC"]}, True),
    ("need a gas connection", {}, True),
])
def test_audience(query, profile, known):
    assert audience(query, **profile) is known
    assert needs_details_pure(query, known, False) is not known


def test_name_sentence_needs_details_even_if_gender_was_guessed():
    assert needs_details_pure("my name is Rahul Sharma", True, False)


def test_greeting_and_empty_need_details():
    assert needs_details_pure("hello", False, False)
    assert needs_details_pure("   ", False, False)


def test_hindi_and_marathi_names_need_details():
    assert needs_details_pure("मेरा नाम राहुल है", False, False)
    assert needs_details_pure("माझे नाव सुनील आहे", False, False)


def test_name_with_a_real_request_proceeds():
    assert not needs_details_pure("my name is Sunita and I am a widow", True, False)
    assert not needs_details_pure("my name is Rahul, I am 60 years old", True, False)


def test_plain_situations_and_keywords_proceed():
    assert not needs_details_pure("I am a 40 year old teacher", True, False)
    assert not needs_details_pure("pension", audience("pension"), False)     # known without the LLM
    assert not needs_details_pure("hindu widow from Pune", True, False)


def test_name_that_contains_a_word_is_still_a_name():
    assert needs_details_pure("my name is Harold", False, False)


def test_gibberish_needs_details_but_scheme_names_never_do():
    assert needs_details_pure("asdf qwer", False, False)
    assert not needs_details_pure("hello ladki bahin yojana", False, True)
