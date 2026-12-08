"""
The published schemes, held in memory so that a search can evaluate all of them without reloading them.

The copy is stamped with (number of published schemes, latest updated_at). The stamp is read from the database on
every call, one cheap query, and a changed stamp reloads the copy. Publishing, unpublishing and every edit made
through SQLAlchemy change it; an UPDATE typed by hand in SQL must also set updated_at.

The entries are plain objects, not ORM rows: they are shared between requests and must never be written to.
"""
import re
import threading
from dataclasses import dataclass, fields

from sqlalchemy import func, select

import app.db.base  # noqa: F401  (import before the model; avoids the circular import)
from app.models.scheme import Scheme
from app.services.candidate_filter import STATES_UTS


@dataclass(frozen=True, eq=False)
class CatalogScheme:
    """The columns that search and result rendering use, under the same names as on the model."""
    scheme_code: str
    name: str
    description: str | None
    benefits: str | None
    ministry: str | None
    eligibility_text: str | None
    eligibility_rules: dict
    translations: dict
    warning: str | None
    embedding: object

    localized = Scheme.localized


_COLUMNS = [getattr(Scheme, f.name) for f in fields(CatalogScheme)]
_lock = threading.Lock()
_cached = (None, ())     # (stamp, schemes), replaced as one value so readers never see half an update


def data_stamp(db):
    return tuple(db.execute(select(func.count(), func.max(Scheme.updated_at))
                            .where(Scheme.is_published.is_(True))).one())


def published_schemes(db):
    """Every published scheme, in a stable order."""
    global _cached
    stamp = data_stamp(db)
    held, schemes = _cached
    if held == stamp:
        return schemes
    with _lock:
        held, schemes = _cached
        if held != stamp:
            rows = db.execute(select(*_COLUMNS).where(Scheme.is_published.is_(True)).order_by(Scheme.scheme_code))
            schemes = tuple(CatalogScheme(*row) for row in rows)
            _cached = (stamp, schemes)
    return schemes


_STATE = re.compile(r"\b(?:" + "|".join(re.escape(s) for s in sorted(STATES_UTS, key=len, reverse=True)) + r")\b", re.I)
_YEAR = re.compile(r"\b(?:19|20)\d\d(?:\s*[-–/]\s*\d{2,4})?\b")
_FILLER = {"the", "of", "for", "in", "and", "to", "a", "scheme", "yojana", "yojna", "state", "government", "govt"}


def family_key(name):
    """Equal for the state and yearly versions of one scheme: its name without states, years and filler words."""
    text = _YEAR.sub(" ", _STATE.sub(" ", name or "")).lower()
    words = [w for w in re.findall(r"\w+", text) if w not in _FILLER]
    return " ".join(words) or (name or "").lower()
