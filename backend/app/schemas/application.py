"""
app/schemas/application.py

Pydantic request/response models for the application lifecycle and document
verification API. Owned by: Member 3 — Application lifecycle & Voice.
"""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.application import APPLICATION_STATUSES
from app.services.document_types import DOCUMENT_TYPES

# Pydantic-friendly literal built from the same source of truth as the model
# (see models/application.py) — so an invalid status in a request body fails
# validation with the exact seven allowed values listed automatically,
# before application_service.py's transition logic ever runs.
ApplicationStatus = Literal[
    "draft", "docs_pending", "letter_generated", "submitted", "under_review", "approved", "rejected"
]
assert set(ApplicationStatus.__args__) == set(APPLICATION_STATUSES)


# ---------------------------------------------------------------------------
# Output shapes
# ---------------------------------------------------------------------------

class ApplicationOut(BaseModel):
    """Response of POST/GET/PATCH /applications and list items in the GET
    /applications collection view."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    scheme_id: uuid.UUID
    status: ApplicationStatus
    reference_number: str | None = None
    notes: str | None = None
    created_at: datetime
    submitted_at: datetime | None = None


class StatusHistoryEntry(BaseModel):
    """One row of an application's audit trail. `changed_by` has no fixed
    type meaning here beyond "a UUID or nothing" — see the ForeignKey-less
    design note on ApplicationStatusHistory.changed_by in models/application.py."""

    model_config = ConfigDict(from_attributes=True)

    old_status: ApplicationStatus | None = None
    new_status: ApplicationStatus
    changed_at: datetime
    changed_by: uuid.UUID | None = None


class ApplicationDetail(ApplicationOut):
    """GET /applications/{id}. Adds the full status-change history on top of
    ApplicationOut's fields, so the frontend can render a timeline instead of
    just the current state — this is the one place status_history is ever
    sent to the client."""

    status_history: list[StatusHistoryEntry] = Field(default_factory=list)


class LetterOut(BaseModel):
    """Response of POST /applications/{id}/generate-letter. pdf_url is
    optional because letter_service.py always returns the rendered text
    (Jinja2 is synchronous and cheap); PDF rendering may be a slower/optional
    step depending on how that service is implemented, so callers must not
    assume a PDF always exists."""

    letter_text: str
    pdf_url: str | None = None


class VerificationResult(BaseModel):
    """Response of POST /documents/verify. Mirrors DocumentVerification
    exactly — deliberately so, since this schema is the server's only
    representation of a verification and must never grow a field the model
    itself doesn't have (no image, no raw identifier)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_type: str
    verification_status: str
    masked_identifier: str | None = None
    checked_at: datetime


# ---------------------------------------------------------------------------
# Input shapes
# ---------------------------------------------------------------------------

class ApplicationIn(BaseModel):
    """Body of POST /applications. Deliberately just scheme_id — user_id is
    never accepted from the client, only taken from the authenticated JWT
    (Member 1's get_current_user dependency) in the route handler. Trusting
    a client-supplied user_id here would let one account create applications
    on another citizen's behalf."""

    scheme_id: uuid.UUID


class ApplicationUpdate(BaseModel):
    """Body of PATCH /applications/{id}. Both fields optional, matching the
    exclude_unset PATCH convention used in schemas/user.py's UserUpdate — an
    omitted field means "leave unchanged." `status`, if present, is only
    validated here as one of the seven known values; whether old_status ->
    new_status is a *legal* transition is application_service.py's job, not
    this schema's."""

    status: ApplicationStatus | None = None
    notes: str | None = None


CheckName = Literal["readable", "type", "format", "checksum", "name", "date"]


class DocumentVerifyIn(BaseModel):
    """Body of POST /documents/verify: the outcome of the checks the browser
    ran on a document. There is deliberately no field for the image, the OCR
    text, a name or the full identifier number (see models/document.py), and
    unknown fields are rejected, so a client bug that tried to send one fails
    loudly instead of passing unnoticed.

    `format_valid` and `checksum_valid` are None when the document has no
    format or checksum to check. Neither means the document is genuine."""

    model_config = ConfigDict(extra="forbid")

    doc_type: str = Field(max_length=30)
    checks: dict[CheckName, bool] = Field(default_factory=dict)
    format_valid: bool | None = None
    checksum_valid: bool | None = None
    # At least one masking character, then exactly the last four.
    masked_id: str | None = Field(default=None, max_length=20, pattern=r"^[X•*\- ]+[A-Za-z0-9]{4}$")

    @field_validator("doc_type")
    @classmethod
    def known_type(cls, value: str) -> str:
        if value not in DOCUMENT_TYPES:
            raise ValueError("unknown document type")
        return value
