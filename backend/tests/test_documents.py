"""POST /documents/verify, and the document type ids it shares with the frontend."""
import re
from pathlib import Path

import pytest
from sqlalchemy import select

from app.api.deps import get_current_user
from app.api.v1.scheme_kit import _DOC_TYPES, classify_doc
from app.main import app
from app.models.document import DocumentVerification
from app.models.user import User
from app.services.document_types import DOCUMENT_TYPES

FRONTEND_TYPES = Path(__file__).resolve().parents[2] / "frontend" / "lib" / "document-readiness" / "types.ts"
URL = "/api/v1/documents/verify"


@pytest.fixture()
def user_client(client, db_session):
    user = User(full_name="Test User", mobile_number="+919000000001")
    db_session.add(user)
    db_session.commit()
    app.dependency_overrides[get_current_user] = lambda: user
    return client


def body(**changes):
    return {"doc_type": "aadhaar", "checks": {"readable": True, "type": True}, "format_valid": True,
            "checksum_valid": True, "masked_id": "••••0124", **changes}


def test_frontend_has_the_same_type_ids():
    source = FRONTEND_TYPES.read_text(encoding="utf-8")
    block = re.search(r"DOCUMENT_TYPES = \[(.*?)\] as const", source, re.S).group(1)
    assert tuple(re.findall(r"'(\w+)'", block)) == DOCUMENT_TYPES


def test_every_classifier_id_is_a_known_type():
    assert {dtype for dtype, _ in _DOC_TYPES} <= set(DOCUMENT_TYPES)


@pytest.mark.parametrize("label, expected", [
    ("Aadhaar Card", "aadhaar"),
    ("Udyog Aadhaar or Udyam registration", "udyam_registration"),
    ("PAN card", "pan_card"),
    ("Birth Certificate", "birth_certificate"),
    ("Proof of date of birth", "age_proof"),
    ("Marksheet of last exam", "marksheet"),
    ("Bonafide certificate", "bonafide_letter"),
    ("College fee receipt", "education_certificate"),
    ("Passport size photograph", "passport_photo"),
    ("Passport", "passport"),
    ("MGNREGA job card", "job_card"),
    ("Driving License", "driving_licence"),
    ("Something else", "other"),
])
def test_classify_doc(label, expected):
    assert classify_doc(label) == expected


@pytest.mark.parametrize("changes, status", [
    ({}, "checksum_valid"),
    ({"doc_type": "pan_card", "checksum_valid": None}, "format_valid"),
    ({"doc_type": "income_certificate", "format_valid": None, "checksum_valid": None, "masked_id": None}, "checks_passed"),
    ({"checks": {"readable": True, "name": False}}, "needs_attention"),
    ({"checks": {"readable": True, "date": False}}, "needs_attention"),
    ({"checks": {"readable": True, "type": False}}, "failed"),
    ({"checksum_valid": False}, "failed"),
    ({"checks": {}, "format_valid": None, "checksum_valid": None}, "not_checked"),
])
def test_status_says_only_what_was_checked(user_client, db_session, changes, status):
    response = user_client.post(URL, json=body(**changes))
    assert response.status_code == 200, response.text
    assert response.json()["verification_status"] == status
    row = db_session.scalars(select(DocumentVerification)).one()
    assert (row.verification_status, row.masked_identifier) == (status, body(**changes)["masked_id"])


@pytest.mark.parametrize("doc_type", DOCUMENT_TYPES)
def test_accepts_every_type(user_client, doc_type):
    assert user_client.post(URL, json=body(doc_type=doc_type)).status_code == 200


@pytest.mark.parametrize("changes", [
    {"doc_type": "library_card"},
    {"masked_id": "234567890124"},
    {"masked_id": "ABCPP1234F"},
    {"masked_id": "0124"},
    {"masked_id": "•••• 90124"},
    {"checks": {"234567890124": True}},
    {"document_image": "data:image/png;base64,AAAA"},
    {"extracted_text": "Test User"},
    {"full_name": "Test User"},
])
def test_rejects_unknown_types_full_numbers_and_extra_fields(user_client, db_session, changes):
    assert user_client.post(URL, json=body(**changes)).status_code == 422
    assert db_session.scalars(select(DocumentVerification)).first() is None


def test_needs_login(client):
    assert client.post(URL, json=body()).status_code in (401, 403)


def test_table_has_no_place_for_images_text_or_full_numbers():
    assert set(DocumentVerification.__table__.columns.keys()) == {
        "id", "user_id", "document_type", "verification_status", "masked_identifier", "checked_at",
    }
