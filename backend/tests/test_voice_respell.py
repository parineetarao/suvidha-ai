"""The spelling repair in voice_profile_service: transcripts as the speech model wrote them (reports/voice_eval.md)."""

import pytest

from app.services.voice_profile_service import parse_profile, respell
from scripts.voice_sentences import SENTENCES


@pytest.mark.parametrize("language, sentence", [(lang, s) for lang, group in SENTENCES.items() for s in group])
def test_a_correctly_spelt_sentence_is_not_changed(language, sentence):
    assert respell(sentence, language) == sentence


@pytest.mark.parametrize("word", [
    "शिक्षा", "शिक्षण", "स्ट्रीट", "स्तरीय", "विवाह", "विदेश", "बीमारी", "सकते", "मालिक", "किमान", "केवल", "गृहनिर्माण",
    "पुरस्कार", "दादा", "खाता", "મહિનો", "બીમારી", "શિક્ષણ", "અભ્યાસક્રમો", "બિયારણ",
])
def test_a_real_word_near_a_known_word_is_not_changed(word):
    assert respell(word, "gu" if "઀" <= word[0] <= "૿" else "hi") == word


@pytest.mark.parametrize("language, heard, expected", [
    # sound-alike spellings and one small slip
    ("hi", "मैं महराष्ट्रा का 45 साल का किसान हूँ और मेरी सालाना आए 2 लाक रुप्य है।",
     {"state": "Maharashtra", "age": 45, "occupations": ["farmer"], "annual_income": 200000}),
    ("hi", "मैं बिहार का 19 साल का चात्र हूँ और मुझे कॉलेज के लिए चात्रवृत्ती चाहिए।", {"age": 19, "occupations": ["student"]}),
    ("hi", "हमारे परिवार के पास BPL कार्ड है, हम करनाटक में रहते हैं और हमारी सालाना आए 50,000 रुप्य है।",
     {"bpl": True, "state": "Karnataka", "annual_income": 50000, "age": None}),
    ("gu", "હું મહારાષ્ટ્રનો 45 વર્ષનો ખેડુત છું", {"state": "Maharashtra", "age": 45, "occupations": ["farmer"]}),
    # one word written as two, or two as one
    ("hi", "मैं तमिलनाडू की 40 साल की महिला हूँ, मैं सिलाई का काम करती हूँ और मैं अनुसूचित जन जाती से हूँ।",
     {"state": "Tamil Nadu", "age": 40, "gender": "female", "caste": "ST", "occupations": ["tailor"]}),
    ("mr", "मी ओबी सी प्रवर गाती लाहे, माझे वए 28 वर्षे आहे अणि मी बेरोजगार आहे.", {"caste": "OBC", "age": 28}),
    ("mr", "आमच्या कुटुम्बाकडे BPL कारड आहे, आमी करनाट कात रहतो", {"bpl": True, "state": "Karnataka"}),
    ("mr", "मी गुजरातची 30 वर्षांची महिला आहे और मी अनुसुची जातीची आहे.", {"state": "Gujarat", "caste": "SC", "gender": "female"}),
    # numbers written as words
    ("hi", "मैं विधवा हूँ, मेरी उम्र बावन साल है और मैं राजस्थान में रहती हूँ।", {"age": 52, "state": "Rajasthan", "gender": "female"}),
    ("mr", "मी बिहारचा एकोणी स्वर्षांचा विद्द्यार्थी आहे", {"age": 19, "state": "Bihar", "occupations": ["student"]}),
    ("mr", "मी शेतकरी आहे और माजे वार्षिक उत्पन्न दोन लाक रुपए आहे.", {"annual_income": 200000, "occupations": ["farmer"]}),
    ("gu", "હોં મહારાષ્રનો પીસ્તા લીસ વર્ષનો ખેડુત છું", {"age": 45, "state": "Maharashtra", "occupations": ["farmer"]}),
    ("gu", "હું દીવ્યાંગ છું મારી ઉમર પાંત્રી સવર્ષ છે", {"age": 35, "disability": True}),
    ("gu", "હોં વીતવા છું, મારી ઉંમર બાવણ વર્ષ છે", {"age": 52, "gender": "female"}),
])
def test_a_misspelt_transcript_is_read_like_the_sentence(language, heard, expected):
    parsed = parse_profile(heard, language)
    assert {key: parsed[key] for key in expected} == expected


def test_a_word_that_could_be_two_numbers_is_not_read_as_an_age():
    # "साथ" (with) is one slip from both सात (7) and साठ (60)
    assert parse_profile("मैं केरल का साथ साल का मछुआरा हूँ", "hi")["age"] is None
    assert parse_profile("मैं अपने परिवार के साथ साल भर काम करता हूँ", "hi")["age"] is None


def test_a_small_number_of_years_is_a_duration_not_an_age():
    assert respell("मैं एक साल से बेरोजगार हूँ", "hi") == "मैं एक साल से बेरोजगार हूँ"
    assert parse_profile("मैं दो साल से बेरोजगार हूँ", "hi")["age"] is None


def test_hindi_verbs_are_not_made_marathi():
    assert respell("हम कर्नाटक में रहते हैं", "hi") == "हम कर्नाटक में रहते हैं"
    assert respell("मी उत्तर प्रदेशात रहतो", "mr") == "मी उत्तर प्रदेशात राहतो"


@pytest.mark.parametrize("language, sentence, income", [
    ("en", "I am a fisherman from Kerala and I earn 8,000 rupees a month", 96000),
    ("hi", "मैं महीने में 8 हज़ार रुपये कमाता हूँ", 96000),
    ("mr", "मी महिन्याला 8 हजार रुपये कमावतो", 96000),
    ("gu", "હું મહિને 8 હજાર રૂપિયા કમાઉં છું", 96000),
    ("hi", "हमारी सालाना आय 50 हज़ार रुपये है", 50000),
    ("gu", "અમારી વાર્ષિક આવક 50 હજાર રૂપિયા છે", 50000),
])
def test_income_by_the_month_and_by_the_year(language, sentence, income):
    parsed = parse_profile(sentence, language)
    assert (parsed["annual_income"], parsed["age"]) == (income, None)


def test_english_transcript_slips():
    assert parse_profile("I am a 30-year-old woman from Gujarat and I belong to a scheduled cast.", "en")["caste"] == "SC"
    parsed = parse_profile("My family has a BPL card, we live in Karnataka and our yearly income is Rs. 50,000.", "en")
    assert (parsed["annual_income"], parsed["age"]) == (50000, None)


@pytest.mark.parametrize("language, sentence", [
    ("mr", SENTENCES["mr"][9]),
    ("gu", SENTENCES["gu"][9]),
    ("mr", "मी तामिलनाडूची 40 वर्षनची महिला आहे, मी शिवन काम करते और मी अनुसुचित जमातीची आहे."),   # as the speech model wrote it
    ("gu", "હું દરજી છું"),
])
def test_tailor_in_marathi_and_gujarati(language, sentence):
    assert parse_profile(sentence, language)["occupations"] == ["tailor"]
