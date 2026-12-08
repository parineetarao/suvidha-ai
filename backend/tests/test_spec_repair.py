"""scripts/audit_specs.py, scripts/repair_specs.py and tag_schemes --fill on made-up schemes: no database, no LLM."""
import copy
import csv
import json
from types import SimpleNamespace

import pytest

from app.services.match_spec import TAG_KEYS, normalize_spec
from app.services.vocab import TAGS_VERSION
from scripts import repair_specs
from scripts.audit_specs import audit, levels_in, write_csv
from scripts.repair_specs import repair
from scripts.tag_schemes import merge_tags


def scheme(name="Some Scheme", text="", description="", needs_review=True, code="x", **spec):
    tags = {k: None if k == "target_gender" else [] for k in TAG_KEYS}
    spec = {**normalize_spec({}), **tags, "topics": ["cash_assistance"], "tags_v": TAGS_VERSION, **spec}
    return SimpleNamespace(scheme_code=code, name=name, description=description, benefits="", eligibility_text=text,
                           eligibility_rules={"needs_review": needs_review, "match_spec": spec})


def filled(s):
    return {c["field"]: c["new"] for c in repair(s)}


def flagged(s):
    return {f.field: f.suggested for f in audit(s) if not f.certain}


@pytest.mark.parametrize("text, expected", [
    ("The applicant must belong to Scheduled Tribes, Scheduled Castes, Minorities, or Backward Classes.",
     {"categories_any": ["SC", "ST", "OBC", "Minority"]}),
    ("The applicant should be a resident of Goa. The applicant should be a woman.", {"gender": "female"}),
    ("1. The applicant should be a widow. 2. Income below 1 lakh.", {"flags_all": ["widow"]}),
    ("The applicant must be a person with disability.", {"flags_all": ["disabled"]}),
    ("The applicant should be a farmer.", {"occupations_any": ["farmer"]}),
    ("The applicant should be a student.", {"occupations_any": ["student"]}),
])
def test_a_plain_sentence_fills_an_empty_field(text, expected):
    assert filled(scheme(text=text)) == expected


@pytest.mark.parametrize("text", [
    "The applicant should be a widow or a destitute woman.",
    "The applicant should be from the Scheduled Caste category OR the applicant should be a farmer.",
    "Eligibility Specific to High Performing States The applicant must be a pregnant woman. The applicant must be a Scheduled Caste woman.",
    "For construction workers themselves. The construction worker should be a woman. For wives of workers: any.",
    "The applicant should not be a student.",
    "Preference will be given to SC, ST and women applicants.",
    "The applicant should be the owner of a female calf.",
    "The applicant must be a person residing in one of the tribal districts of Gujarat.",
    "The applicant should be studying in class 1 st to 12 th .",
])
def test_anything_less_plain_is_not_repaired(text):
    assert filled(scheme(text=text)) == {}


def test_a_restriction_stored_under_another_key_counts():
    text = "Applicants must belong to State Religious Minority Community."
    assert filled(scheme(text=text)) == {"categories_any": ["Minority"]}
    assert audit(scheme(text=text, special_groups=["minority_religion"])) == []
    assert audit(scheme(text="The applicant must belong to Scheduled Tribes.", categories_any=["PVTG"])) == []


def test_names_alone_only_raise_questions():
    assert flagged(scheme("Housing Aid for Girls", topics=["housing"])) == {"gender": "female"}
    assert flagged(scheme("Boys and Girls Hostels")) == {}
    assert flagged(scheme("ST Girl Child Incentive", gender="female", categories_any=["SC"])) == {"categories_any": ["ST"]}
    assert flagged(scheme("Loan for Women", gender="female", topics=["loan"])) == {}


def test_scholarships_and_levels():
    enrolled = "The applicant must have secured admission to a Ph.D. program."
    s = scheme("Overseas Scholarship", enrolled, levels=["doctoral"], topics=["scholarship"])
    assert filled(s) == {"occupations_any": ["student"]}
    s = scheme("Overseas Scholarship", enrolled + " Employed applicants apply through their employer.", levels=["doctoral"],
               topics=["scholarship"])
    assert filled(s) == {} and flagged(s) == {"occupations_any": ["student"]}
    s = scheme("Post-Matric Scholarship for Students", occupations_any=["student"], topics=["scholarship"])
    assert filled(s) == {"levels": ["higher_secondary", "diploma_iti", "undergraduate", "postgraduate", "doctoral"]}
    s = scheme("Pre-Matric Scholarship", occupations_any=["student"], topics=["scholarship"], levels=["doctoral"])
    assert filled(s) == {} and flagged(s) == {"levels": ["primary", "secondary"]}


@pytest.mark.parametrize("text, levels", [
    ("Class 9 to 12", ["secondary", "higher_secondary"]), ("Classes IX-X", ["secondary"]), ("Class 11th", ["higher_secondary"]),
    ("Std 3", ["primary"]), ("class 1 st to 7 th", ["primary", "secondary"]), ("B.Tech", ["undergraduate"]), ("PhD", ["doctoral"]),
    ("Post-Doctoral Fellowship", []), ("middle class families", []), ("Top Class Scholarship", []),
])
def test_levels_in(text, levels):
    assert levels_in(text) == levels


def test_old_age():
    text = "The applicant should be 60 years or above."
    assert filled(scheme("Old Age Pension", text, topics=["pension"])) == {"age_min": 60}
    assert filled(scheme("Old Age Pension", text, topics=["pension"], age_min=60)) == {}
    two = scheme("Old Age Pension", "Women above 55 years and men above 58 years.", topics=["pension"])
    assert filled(two) == {} and flagged(two) == {"age_min": None}


def test_an_upper_age_limit_stored_as_the_minimum():
    assert "age_min" in flagged(scheme(text="The age limit to apply is 21 years for undergraduate courses.", age_min=21))
    assert "age_min" not in flagged(scheme(text="The age should be between 21 to 35 years.", age_min=21))


def test_topics():
    assert filled(scheme("Widow Support Pension", topics=[], flags_all=["widow"])) == {"topics": ["pension"]}
    assert filled(scheme("Singing Competition", topics=[])) == {}
    assert flagged(scheme("Singing Competition", topics=[])) == {"topics": None}
    assert flagged(scheme("Gas Connection", topics=[], household_needs=["lpg"])) == {}


@pytest.mark.parametrize("needs_review", [True, False])
def test_existing_values_are_never_replaced(needs_review):
    s = scheme("Scholarship for ST Girls, Class 11", "The applicant must belong to Scheduled Tribes. The applicant should be a farmer.",
               needs_review=needs_review, gender="male", categories_any=["SC"], occupations_any=["student"], levels=["primary"],
               topics=["loan"], flags_all=["bpl"])
    before = copy.deepcopy(s.eligibility_rules)
    assert repair(s) == [] and s.eligibility_rules == before


def test_decisions_in_tag_fixes_stand():
    assert audit(scheme("Aid for Daughters", code="famdpwog", special_groups=[])) != []
    assert flagged(scheme("Transgender Support", code="smile", target_gender=None)) == {}


class Session:
    commits = rollbacks = 0

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def test_run_is_dry_by_default_then_logs_and_is_idempotent(monkeypatch, tmp_path):
    def rows():
        return [scheme(text="The applicant should be a widow.", needs_review=False)]

    log, db = tmp_path / "log.jsonl", Session()
    monkeypatch.setattr(repair_specs, "published", lambda db: rows())
    assert len(repair_specs.run(db, log_path=log)) == 1
    assert (db.commits, db.rollbacks, log.exists()) == (0, 1, False)

    stored = rows()
    monkeypatch.setattr(repair_specs, "published", lambda db: stored)
    repair_specs.run(db, apply=True, log_path=log)
    entry = json.loads(log.read_text(encoding="utf-8"))
    assert db.commits == 1 and entry["old"] == [] and entry["new"] == ["widow"] and entry["reviewed"] is True
    assert repair_specs.run(db, apply=True, log_path=log) == []
    assert db.commits == 1 and len(log.read_text(encoding="utf-8").splitlines()) == 1


def test_csv(tmp_path):
    write_csv(audit(scheme("Housing Aid for Girls", topics=["housing"])), tmp_path / "a.csv")
    rows = list(csv.reader(open(tmp_path / "a.csv", encoding="utf-8-sig")))
    assert rows[0] == ["scheme_code", "name", "issue", "current", "suggested"]
    assert rows[1][0] == "x" and rows[1][3:] == ["gender=null", 'gender="female"']


def test_retagging_with_fill_keeps_every_existing_value():
    spec = {"topics": [], "levels": ["doctoral"], "target_gender": None, "special_groups": ["artist"], "tags_v": TAGS_VERSION}
    raw = {"topics": ["loan"], "levels": ["primary"], "target_gender": "female", "special_groups": []}
    new = merge_tags(spec, raw, fill=True)
    assert new["topics"] == ["loan"] and new["target_gender"] == "female"
    assert new["levels"] == ["doctoral"] and new["special_groups"] == ["artist"]
    assert merge_tags(spec, raw, fill=True, fix={"topics": []})["topics"] == []
