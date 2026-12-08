"""GET /schemes/{code}/apply-kit (v2) and POST /schemes/{code}/readiness, on 20 schemes spanning every archetype."""
import json
import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.models.scheme import Scheme
from app.services import apply_archetypes as arch
from app.services import apply_kit, lazy_translate
from app.services.document_types import DOCUMENT_TYPES

S = "/api/v1/schemes"
FRONTEND_TYPES = Path(__file__).resolve().parents[2] / "frontend" / "lib" / "document-readiness" / "types.ts"
MH, GJ = "Maharashtra", "Gujarat"


def spec(**kw):
    return {"v": 1, "states": [MH], "other_conditions": ["Must hold a bank account linked with Aadhaar"], **kw}


# code, name, archetypes, match_spec, documents, a profile that fits, one change that rules the person out
SCHEMES = [
    ("t-farm", "Kisan Samman Nidhi", ["farmer_land"], spec(occupations_any=["farmer"], topics=["agriculture"]),
     ["Aadhaar Card", "Land record (7/12 extract)", "Bank passbook"], {"state": MH, "occupation_group": "farmer"}, {"state": GJ}),
    ("t-farm2", "Crop Insurance Sahay", ["farmer_land"], spec(topics=["agriculture"], income_max=200000),
     ["Aadhaar Card", "Khasra / land papers"], {"state": MH, "annual_income": 90000}, {"annual_income": 900000}),
    ("t-stud", "Post Matric Scholarship", ["student_education"],
     spec(occupations_any=["student"], topics=["scholarship"], levels=["undergraduate"], categories_any=["ST"]),
     ["Caste certificate", "Marksheet", "Bonafide certificate"],
     {"state": MH, "category": "ST", "occupation_group": "student", "education_level": "undergraduate"},
     {"category": "General"}),
    ("t-stud2", "Vidya Merit Award", ["student_education"], spec(topics=["education"], levels=["secondary"], age_max=18),
     ["Marksheet"], {"state": MH, "age": 15, "education_level": "secondary"}, {"age": 40}),
    ("t-woman", "Ladki Bahin Yojana", ["homemaker_woman"],
     spec(gender="female", topics=["cash_assistance"], age_min=21, age_max=65, income_max=250000),
     ["Aadhaar Card", "Ration card", "Income certificate", "Bank passbook"],
     {"state": MH, "age": 35, "gender": "female", "annual_income": 150000}, {"gender": "male"}),
    ("t-marry", "Kanya Vivah Sahay", ["homemaker_woman"], spec(gender="female", topics=["marriage"]),
     ["Marriage certificate"], {"state": MH, "gender": "female"}, {"gender": "male"}),
    ("t-mat", "Matru Vandana Yojana", ["maternity"], spec(gender="female", topics=["maternity"], age_min=19),
     ["Aadhaar Card", "Bank passbook"], {"state": MH, "gender": "female", "age": 26}, {"age": 16}),
    ("t-widow", "Widow Pension Scheme", ["widow_destitute"],
     spec(flags_all=["widow"], gender="female", topics=["pension"]),
     ["Death certificate of husband", "Aadhaar Card"], {"state": MH, "gender": "female", "is_widow": True}, {"is_widow": False}),
    ("t-dest", "Nirashrit Sahay", ["widow_destitute"], spec(special_groups=["destitute"], income_max=50000),
     ["Income certificate"], {"state": MH, "annual_income": 20000}, {"annual_income": 500000}),
    ("t-old", "Old Age Pension", ["senior_pension"], spec(age_min=60, topics=["pension"], flags_all=["bpl"]),
     ["Aadhaar Card", "Age proof", "Ration card"], {"state": MH, "age": 70, "is_bpl": True}, {"age": 30}),
    ("t-dis", "Divyang Pension", ["disability"], spec(flags_all=["disabled"]),
     ["Disability certificate", "Aadhaar Card"], {"state": MH, "disability_percentage": 60}, {"state": GJ}),
    ("t-dis2", "Scholarship for Students with Disabilities", ["student_education", "disability"],
     spec(flags_all=["disabled"], occupations_any=["student"], topics=["scholarship"]),
     ["UDID card", "Marksheet"], {"state": MH, "disability_percentage": 50, "occupation_group": "student"}, {"state": GJ}),
    ("t-work", "Shramik Kalyan Sahay", ["worker_labour"],
     spec(occupations_any=["construction_worker"], special_groups=["labour_board_member"]),
     ["e-Shram card", "Aadhaar Card"], {"state": MH, "occupation_group": "construction_worker"}, {"state": GJ}),
    ("t-fish", "Fishermen Relief", ["worker_labour"], spec(occupations_any=["fisherman"]),
     ["Aadhaar Card"], {"state": MH, "occupation_group": "fisherman"}, {"state": GJ}),
    ("t-loan", "Mudra Loan Yojana", ["business_loan"], spec(topics=["loan"], household_needs=["loan"], age_min=18),
     ["PAN card", "Udyam registration", "Bank statement"], {"state": MH, "age": 30}, {"age": 12}),
    ("t-house", "Awas Yojana", ["housing"], spec(topics=["housing"], household_needs=["housing"], flags_all=["bpl"]),
     ["Ration card", "Income certificate"], {"state": MH, "is_bpl": True}, {"is_bpl": False}),
    ("t-health", "Arogya Yojana", ["health_insurance"], spec(topics=["health", "insurance"], income_max=500000),
     ["Ration card", "Aadhaar Card"], {"state": MH, "annual_income": 100000}, {"annual_income": 5000000}),
    ("t-skill", "Kaushal Vikas Yojana", ["skill_employment"],
     spec(topics=["skill_training"], occupations_any=["unemployed"], age_min=18, age_max=35),
     ["Aadhaar Card", "Marksheet"], {"state": MH, "age": 22, "occupation_group": "unemployed"}, {"age": 50}),
    ("t-gen", "Tirth Darshan Yatra", ["generic"], spec(topics=["cash_assistance"], age_min=60),
     ["Aadhaar Card"], {"state": MH, "age": 65}, {"age": 30}),
    ("t-gen2", "Sports Award", ["generic"], spec(), ["Aadhaar Card"], {"state": MH}, {"state": GJ}),
]
IDS = [s[0] for s in SCHEMES]


@pytest.fixture()
def api(db_session):
    for code, name, _, match_spec, docs, _, _ in SCHEMES:
        db_session.add(Scheme(
            scheme_code=code, name=name, is_published=True, eligibility_rules={"match_spec": match_spec},
            documents_required=docs, application_process="Step 1: Open the portal. Step 2: Fill the form. Step 3: Upload documents.",
            rejection_risks=[{"risk": "Name differs between documents", "fix": "Correct it at the Aadhaar centre"}],
            application_url="https://example.gov.in/apply", source_url="https://www.myscheme.gov.in/schemes/x"))
    db_session.commit()
    app.dependency_overrides[get_db] = lambda: db_session
    yield TestClient(app)          # no `with`: the ML models are not needed here
    app.dependency_overrides.clear()


def kit_of(api, code, lang="en"):
    r = api.get(f"{S}/{code}/apply-kit", params={"lang": lang})
    assert r.status_code == 200, r.text
    return r.json()


def complete(kit, profile):
    return {"profile": profile, "documents": {d["key"]: 95 for d in kit["documents"]},
            "answered": [q["key"] for q in kit["scheme_questions"]],
            "confirmations": {x["key"]: True for x in kit["declarations"]}}


def test_the_cases_span_every_archetype():
    assert len(SCHEMES) == 20
    assert {a for s in SCHEMES for a in s[2]} == set(arch.ARCHETYPES)


@pytest.mark.parametrize("case", SCHEMES, ids=IDS)
def test_kit(api, case):
    code, name, archetypes, match_spec, docs, good, _ = case
    kit = kit_of(api, code)
    assert kit["kit_version"] == 2 and kit["scheme_code"] == code and kit["name"] == name
    assert kit["archetypes"] == archetypes
    expected = [q["key"] for q in arch.questions_for(archetypes)]
    assert [q["key"] for q in kit["scheme_questions"]] == expected
    for q in kit["profile_fields"] + kit["scheme_questions"]:
        assert q["label"] and q["why"] and q["sensitivity"] in arch.SENSITIVITIES
    assert set(kit["groups"]) == {q["group"] for q in kit["scheme_questions"]}
    # the profile step asks for the eligibility facts of this scheme and nothing else
    assert [f["key"] for f in kit["profile_fields"]] == kit["needs"]
    assert set(good) <= set(kit["needs"]) and "state" in kit["needs"]
    assert next(f for f in kit["profile_fields"] if f["key"] == "state")["options"]
    assert [d["label_en"] for d in kit["documents"]] == docs
    for d in kit["documents"]:
        assert d["doc_type"] in DOCUMENT_TYPES and d["prefills"] == arch.DOC_PREFILLS.get(d["doc_type"], [])
    assert [x["label_en"] for x in kit["declarations"]] == match_spec["other_conditions"]
    assert len(kit["steps"]) == 3 and kit["rejection_risks"][0]["fix"]
    assert kit["portal"]["host"] == "example.gov.in" and kit["portal"]["is_government_domain"] is True
    assert kit["portal_form"] is None
    sent = [p["field"] for p in kit["privacy"]["sent"]]
    assert sent == ["scheme_code", "language"] + kit["needs"] and kit["privacy"]["stored_on_server"] is False
    assert len(kit["privacy"]["never_sent"]) == len(arch.NEVER_SENT_EN)


@pytest.mark.parametrize("case", SCHEMES, ids=IDS)
def test_a_complete_profile_scores_high_and_a_not_eligible_one_low(api, case):
    code, _, _, _, _, good, change = case
    kit = kit_of(api, code)
    done = api.post(f"{S}/{code}/readiness", json=complete(kit, good)).json()
    assert done["score"] >= 80 and done["level"] == "ready" and done["status"] == "likely_match", done
    assert done["issues"] == [] and done["eligibility"]["violation_count"] == 0

    out = api.post(f"{S}/{code}/readiness", json=complete(kit, {**good, **change})).json()
    assert out["score"] <= 30 and out["level"] == "not_eligible" and out["status"] == "not_eligible", out
    first = out["issues"][0]
    assert first["kind"] == "eligibility" and first["text"].startswith("You may not be eligible") and first["fix"]

    nothing = api.post(f"{S}/{code}/readiness", json={}).json()
    assert nothing["score"] < 50 and nothing["level"] == "not_ready" and nothing["status"] == "check_eligibility"
    kinds = {i["kind"] for i in nothing["issues"]}
    assert "document" in kinds and "declaration" in kinds and all(i["fix"] for i in nothing["issues"])


def test_an_unclear_scan_and_a_skipped_answer_are_named(api):
    kit = kit_of(api, "t-farm")
    body = complete(kit, {"state": MH})
    body["documents"][kit["documents"][0]["key"]] = 40
    body["answered"] = body["answered"][1:]
    out = api.post(f"{S}/t-farm/readiness", json=body).json()
    assert [(i["kind"], i["key"]) for i in out["issues"]] == [
        ("profile", None), ("document", kit["documents"][0]["key"]), ("question", kit["scheme_questions"][0]["key"])]
    assert 50 <= out["score"] < 100 and out["status"] == "check_eligibility"


def test_prefer_not_to_say_is_accepted(api):
    out = api.post(f"{S}/t-woman/readiness", json={"profile": {"state": MH, "age": None, "gender": None}})
    assert out.status_code == 200 and out.json()["status"] == "check_eligibility"


# ---- privacy ----
SECRET_NAME, SECRET_ID = "Zubeida Qureshi", "234567890124"


@pytest.mark.parametrize("body", [
    {"profile": {"state": MH, "full_name": SECRET_NAME}},
    {"profile": {"state": MH, "aadhaar": SECRET_ID}},
    {"profile": {"state": MH, "category": "SC"}},                # a real field, but this scheme does not need it
    {"answers": {"land_area_acres": "2"}},
    {"profile": {"state": MH}, "name": SECRET_NAME},
    {"documents": {"doc0": 90, "aadhaar_number": 100}},
    {"answered": ["land_area_acres", SECRET_NAME]},
    {"confirmations": {SECRET_NAME: True}},
    {"profile": {"state": SECRET_NAME}},
    {"profile": {"age": "35 years"}},
    {"profile": {"age": 500}},
    {"profile": {"occupation_group": "farmer " + SECRET_NAME}},
    {"profile": {"state": True}},
    {"documents": {"doc0": SECRET_ID}},
])
def test_readiness_refuses_anything_it_does_not_need(api, body, caplog):
    caplog.set_level(logging.DEBUG)
    r = api.post(f"{S}/t-farm/readiness", json=body)
    assert r.status_code == 422, r.text
    # the body is in neither the logs nor, for the values we check ourselves, the answer
    assert SECRET_NAME not in caplog.text and SECRET_ID not in caplog.text
    if isinstance(r.json()["detail"], dict):
        assert SECRET_NAME not in r.text and SECRET_ID not in r.text


def test_readiness_logs_nothing_from_the_body(api, caplog):
    caplog.set_level(logging.DEBUG)
    kit = kit_of(api, "t-woman")
    caplog.clear()
    body = complete(kit, {"state": MH, "age": 37, "gender": "female", "annual_income": 123457})
    assert api.post(f"{S}/t-woman/readiness", json=body).status_code == 200
    for value in ("123457", "37", MH, "female"):
        assert not re.search(rf"\b{value}\b", caplog.text), value


def test_no_value_from_the_user_reaches_a_translation(api, monkeypatch):
    prompts = []

    def fake_llm(prompt, *args, **kwargs):
        prompts.append(prompt)
        payload = json.loads(prompt[prompt.index("\n") + 1:])
        return json.dumps({k: "अनुवाद " + k for k in payload})

    monkeypatch.setattr(lazy_translate, "chat_json", fake_llm)
    kit = kit_of(api, "t-woman", "hi")
    assert kit["documents"][0]["label"].startswith("अनुवाद") and kit["documents"][0]["label_en"] == "Aadhaar Card"
    prompts.clear()
    profile = {"state": MH, "age": 37, "gender": "male", "annual_income": 987654}
    out = api.post(f"{S}/t-woman/readiness", json={"profile": profile, "language": "hi"}).json()
    assert out["level"] == "not_eligible" and out["issues"][0]["text"].startswith("अनुवाद")
    sent = "\n".join(prompts)
    assert sent and "987654" not in sent and MH not in sent and not re.search(r"\b37\b", sent)


def test_translation_failure_leaves_english(api):
    kit = kit_of(api, "t-farm", "ta")           # the LLM is off in tests
    assert kit["language"] == "ta" and kit["scheme_questions"][0]["label"] == kit["scheme_questions"][0]["label_en"]


# ---- portals ----
@pytest.mark.parametrize("url", ["https://pmkisan.gov.in.apply-now.com/register", "http://pmkisan.gov.in",
                                 "https://bit.ly/pmkisan", "https://ladlibahinstorage.s3.ap-south-1.amazonaws.com/x.pdf"])
def test_kit_offers_no_portal_link_for_a_non_government_host(api, db_session, url):
    s = db_session.query(Scheme).filter_by(scheme_code="t-farm").one()
    s.application_url, s.source_url = url, url
    db_session.commit()
    portal = kit_of(api, "t-farm")["portal"]
    assert portal["url"] is None and portal["host"] is None and portal["is_government_domain"] is False
    assert portal["source_url"] is None and portal["myscheme_url"] == apply_kit.MYSCHEME_HOME


def portal_file(folder, code, **changes):
    data = {"portal_name": "PM-KISAN", "portal_url": "https://pmkisan.gov.in/", "verified_on": "2026-12-08",
            "steps": ["Open New Farmer Registration"], "fields": [{"official_label": "Farmer Name", "maps_to": "full_name"}],
            "upload_specs": [], **changes}
    (folder / f"{code}.json").write_text(json.dumps(data), encoding="utf-8")


def test_a_curated_portal_form_is_served(api, tmp_path, monkeypatch):
    monkeypatch.setattr(apply_kit, "PORTAL_FORMS_DIR", tmp_path)
    portal_file(tmp_path, "t-farm")
    form = kit_of(api, "t-farm")["portal_form"]
    assert form["host"] == "pmkisan.gov.in" and form["fields"] == [{"official_label": "Farmer Name", "maps_to": "full_name"}]


@pytest.mark.parametrize("changes", [{"portal_url": "https://pmkisan.gov.in.evil.com/"}, {"portal_url": "http://pmkisan.gov.in/"},
                                     {"verified_on": ""}, {"portal_url": None}])
def test_a_portal_form_that_is_not_a_verified_government_page_is_ignored(api, tmp_path, monkeypatch, changes):
    monkeypatch.setattr(apply_kit, "PORTAL_FORMS_DIR", tmp_path)
    portal_file(tmp_path, "t-farm", **changes)
    assert kit_of(api, "t-farm")["portal_form"] is None


def test_a_broken_portal_file_and_an_odd_code_are_ignored(tmp_path, monkeypatch):
    monkeypatch.setattr(apply_kit, "PORTAL_FORMS_DIR", tmp_path)
    (tmp_path / "t-farm.json").write_text("{not json", encoding="utf-8")
    assert apply_kit.load_portal_form("t-farm") is None and apply_kit.load_portal_form("../t-farm") is None


def test_committed_portal_forms_are_valid():
    for path in apply_kit.PORTAL_FORMS_DIR.glob("*.json"):
        form = apply_kit.load_portal_form(path.stem)
        assert form is not None, path.name
        raw = json.loads(path.read_text(encoding="utf-8"))
        assert raw.get("sources"), f"{path.name}: every entry names the official pages it was copied from"


# ---- shared ids ----
def test_prefill_keys_exist_in_the_frontend():
    assert set(arch.DOC_PREFILLS) <= set(DOCUMENT_TYPES)
    if not FRONTEND_TYPES.exists():
        pytest.skip("frontend not checked out")
    source = FRONTEND_TYPES.read_text(encoding="utf-8")
    union = source[source.index("export type FieldKey ="):source.index("/** A suggestion read from a document")]
    field_keys = set(re.findall(r"'([a-z_]+)'", union))
    assert {k for keys in arch.DOC_PREFILLS.values() for k in keys} <= field_keys


def test_unknown_scheme_is_404(api):
    assert api.get(f"{S}/nope/apply-kit").status_code == 404
    assert api.post(f"{S}/nope/readiness", json={}).status_code == 404


# ---- CSC by place, for people who do not share their location ----
def test_csc_in_area(api, db_session):
    from app.models.csc import CSC
    db_session.add_all([
        CSC(name="Kendra A", address="Hill Road, Bandra West, Mumbai, Maharashtra 400050", latitude=19.05, longitude=72.83),
        CSC(name="Kendra B", address="FC Road, Pune, Maharashtra 411004", latitude=18.52, longitude=73.84),
        CSC(name="Kendra C", address="Ring Road, Surat, Gujarat 395002", latitude=21.17, longitude=72.83),
        CSC(name="Closed", address="Old Road, Mumbai, Maharashtra", latitude=19.0, longitude=72.8, is_active=False)])
    db_session.commit()
    url = "/api/v1/csc/in-area"
    assert [c["name"] for c in api.get(url, params={"state": "Maharashtra"}).json()] == ["Kendra A", "Kendra B"]
    one = api.get(url, params={"state": "maharashtra", "district": "mumbai"}).json()
    assert [c["name"] for c in one] == ["Kendra A"] and one[0]["distance_km"] is None
    assert api.get(url, params={"state": "%"}).status_code == 422                 # too short to be a state
    assert api.get(url, params={"state": "%%%", "district": "_"}).json() == []    # wildcards are plain text
    assert api.get(url).status_code == 422
