"""Finds one scheme from whatever identifier a URL carries; shared by every /schemes/{code} route."""
import uuid

from sqlalchemy import func, select

import app.db.base  # noqa: F401  (import before the model; avoids the circular import)
from app.models.scheme import SUPPORTED_LANGUAGES, Scheme


def base_language(value):
    """"hi-IN" / "hi_IN" / "HI" -> "hi"; anything unsupported -> "en"."""
    v = (value or "en").split("-")[0].split("_")[0].strip().lower()
    return v if v in SUPPORTED_LANGUAGES else "en"


def find_published_scheme(db, code):
    """By scheme_code (exact, then case-insensitive), then by UUID. None if not found."""
    base = select(Scheme).where(Scheme.is_published.is_(True))
    s = db.scalars(base.where(Scheme.scheme_code == code)).first()
    if s is None:
        s = db.scalars(base.where(func.lower(Scheme.scheme_code) == code.lower())).first()
    if s is None:
        try:
            s = db.scalars(base.where(Scheme.id == uuid.UUID(code))).first()
        except ValueError:
            s = None
    return s
