"""Archetypes of the application-preparation flow: which one a scheme gets, and what each one asks."""
import pytest

from app.services import apply_archetypes as arch
from app.services.apply_kit import is_government_domain, portal_info

# (expected first archetype, synthetic match_spec, document types, name)
CASES = [
    ("farmer_land", {"occupations_any": ["farmer"], "topics": ["agriculture"]}, ["land_record"], "Kisan Samman"),
    ("student_education", {"occupations_any": ["student"], "topics": ["scholarship"], "levels": ["undergraduate"]},
     ["marksheet"], "Post Matric Scholarship"),
    ("homemaker_woman", {"gender": "female", "topics": ["cash_assistance"]}, [], "Ladki Bahin Yojana"),
    ("maternity", {"gender": "female", "topics": ["maternity"]}, [], "Matru Vandana Yojana"),
    ("widow_destitute", {"flags_all": ["widow"], "topics": ["pension"]}, ["death_certificate"], "Widow Pension"),
    ("senior_pension", {"age_min": 60, "topics": ["pension"]}, [], "Old Age Pension"),
    ("disability", {"flags_all": ["disabled"]}, ["disability_certificate"], "Divyang Pension"),
    ("worker_labour", {"occupations_any": ["construction_worker"]}, ["eshram_card"], "Shramik Sahay"),
    ("business_loan", {"topics": ["loan"], "household_needs": ["loan"]}, ["udyam_registration"], "Mudra Yojana"),
    ("housing", {"topics": ["housing"], "household_needs": ["housing"]}, [], "Awas Yojana"),
    ("health_insurance", {"topics": ["health", "insurance"]}, [], "Arogya Yojana"),
    ("skill_employment", {"topics": ["skill_training"], "occupations_any": ["unemployed"]}, [], "Kaushal Vikas"),
    ("generic", {"topics": ["cash_assistance"]}, ["aadhaar"], "Tirth Darshan Yatra"),
]


@pytest.mark.parametrize("expected,spec,docs,name", CASES, ids=[c[0] for c in CASES])
def test_each_archetype_is_selected_from_its_signals(expected, spec, docs, name):
    assert arch.select_archetypes(spec, docs, name)[0] == expected


def test_every_archetype_has_a_case():
    assert {c[0] for c in CASES} == set(arch.ARCHETYPES)


def test_at_most_two_archetypes_and_no_repeats():
    everything = {"occupations_any": ["farmer", "student", "construction_worker", "entrepreneur", "unemployed"],
                  "flags_all": ["widow", "disabled", "senior_citizen"], "gender": "female", "age_min": 60,
                  "topics": ["agriculture", "scholarship", "loan", "health", "pension", "housing", "maternity"]}
    picked = arch.select_archetypes(everything, list(arch.DOC_PREFILLS), "Kisan scholarship loan awas arogya")
    assert len(picked) == arch.MAX_ARCHETYPES == 2 and len(set(picked)) == 2 and arch.GENERIC not in picked


def test_a_weak_second_signal_adds_no_second_archetype():
    assert arch.select_archetypes({"occupations_any": ["farmer"], "topics": ["agriculture", "loan"]},
                                  ["land_record"], "Kisan Yojana") == ["farmer_land"]


@pytest.mark.parametrize("spec", [None, {}, {"topics": []}, {"occupations_any": ["astronaut"]}])
def test_nothing_known_falls_back_to_generic(spec):
    assert arch.select_archetypes(spec, [], "") == ["generic"]


def test_an_unknown_archetype_is_treated_as_generic():
    assert arch.questions_for(["no_such_archetype"]) == []
    assert arch.questions_for(["no_such_archetype", "senior_pension"])[0]["key"] == "other_pension"


def test_selection_is_stable():
    spec = {"topics": ["loan", "housing"], "household_needs": ["loan", "housing"]}
    assert arch.select_archetypes(spec, [], "x") == arch.select_archetypes(dict(spec), [], "x")


def test_questions_are_well_formed():
    for name, (label, questions) in arch.ARCHETYPES.items():
        assert label and (questions or name == arch.GENERIC)
        keys = [q["key"] for q in questions]
        assert len(keys) == len(set(keys)), name
        for q in questions:
            assert q["sensitivity"] in arch.SENSITIVITIES and q["why_en"] and q["label_en"]
            assert bool(q["options"]) == (q["type"] in ("select", "yesno")), q["key"]
            # we prepare, we do not judge documents
            assert not any(w in f"{q['label_en']} {q['why_en']}".lower() for w in ("verified", "genuine"))
            assert q["key"] not in arch.PROFILE_FIELDS       # an eligibility fact is asked once, in the profile step


def test_two_archetypes_do_not_repeat_a_question():
    keys = [q["key"] for q in arch.questions_for(["homemaker_woman", "health_insurance"])]
    assert keys.count("ration_card_type") == 1


def test_questions_are_copies():
    arch.questions_for(["housing"])[0]["options"].append({"value": "x"})
    assert {"value": "x"} not in arch.ARCHETYPES["housing"][1][0]["options"]


# ---- official portals ----
@pytest.mark.parametrize("host", ["pmkisan.gov.in", "www.pmkisan.gov.in", "pmayg.nic.in", "scholarships.gov.in",
                                  "PMKISAN.GOV.IN", "usa.gov", "mudra.org.in", "www.mudra.org.in"])
def test_government_hosts(host):
    assert is_government_domain(host)


@pytest.mark.parametrize("host", [
    "", None, "gov.in.evil.com", "pmkisan.gov.in.apply-now.com", "pmkisan-gov.in", "pmkisangov.in", "gov.in.",
    ".gov.in", "example.com", "mudra.org.in.evil.com", "evilmudra.org.in", "xn--pmkisn-xqa.gov.in", "127.0.0.1",
    "user@pmkisan.gov.in", "pmkisan.gov.in:8443", "pmkisan.gov.in/x", "ladlibahinstorage.s3.ap-south-1.amazonaws.com",
    "pmkisan.gov.in evil.com", "pmkisan..gov.in", "рmkisan.gov.in",       # the last one starts with a Cyrillic letter
])
def test_other_hosts_are_not_government(host):
    assert not is_government_domain(host)


@pytest.mark.parametrize("url", [
    "http://pmkisan.gov.in", "https://pmkisan.gov.in.evil.com/apply", "https://evil.com/?next=pmkisan.gov.in",
    "https://pmkisan.gov.in@evil.com/", "https://user:pw@pmkisan.gov.in/", "javascript:alert(1)", "//pmkisan.gov.in",
    "https://pmkisan.gov.in:8443/", "ftp://pmkisan.gov.in", "", None, "not a url",
    "https://ladlibahinstorage.s3.ap-south-1.amazonaws.com/site-pdf/x.pdf",
])
def test_portal_info_offers_no_link_for_a_non_government_url(url):
    info = portal_info(url, None)
    assert info["url"] is None and info["host"] is None and info["is_government_domain"] is False
    assert info["myscheme_url"].startswith("https://www.myscheme.gov.in/")


def test_portal_info_for_a_government_url():
    info = portal_info(" https://pmkisan.gov.in/RegistrationFormNew.aspx ", "https://www.myscheme.gov.in/schemes/pm-kisan")
    assert info == {"url": "https://pmkisan.gov.in/RegistrationFormNew.aspx", "host": "pmkisan.gov.in",
                    "is_government_domain": True, "is_document": False,
                    "source_url": "https://www.myscheme.gov.in/schemes/pm-kisan",
                    "myscheme_url": "https://www.myscheme.gov.in/schemes/pm-kisan"}
    assert portal_info("https://wcd.nic.in/files/guide.pdf", "https://evil.com/x")["is_document"] is True
    assert portal_info("https://wcd.nic.in/files/guide.pdf", "https://evil.com/x")["source_url"] is None
