"""
Keys for cached smart-search results.

Every key carries a stamp of the search code, its vocabulary and its tuning variables, so a
logic change can never be hidden by results computed before it. SMART_SEARCH_CACHE=0 turns the
cache off completely (no reads, no writes); tests and the diagnostic scripts set it.

The stamp does not cover scheme data: after a script changes schemes, cached results can stay
for up to the cache TTL.
"""
import hashlib
import os
from pathlib import Path

from dotenv import load_dotenv

from app.core import cache
from app.services import llm_client
from app.services.vocab import TAGS_VERSION

load_dotenv()     # never overrides variables that are already set

SWITCH = "SMART_SEARCH_CACHE"
_APP = Path(__file__).resolve().parents[1]


def search_source_files():
    """All services rather than a hand-kept list, so a new search module cannot be forgotten."""
    return sorted((_APP / "services").glob("*.py")) + [
        _APP / "api" / "v1" / "schemes.py", _APP / "schemas" / "scheme.py", _APP / "models" / "scheme.py"]


def source_stamp(files):
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode() + b"\0" + f.read_bytes() + b"\0")
    return h.hexdigest()[:12]


# Taken once at import: it must describe the code this process runs, not later edits on disk.
CODE_STAMP = source_stamp(search_source_files())


def version_stamp():
    return f"{CODE_STAMP}:t{TAGS_VERSION}"


def enabled():
    return os.environ.get(SWITCH, "1").strip().lower() not in ("0", "false", "no", "off")


def result_key(payload):
    tuning = {k: v for k, v in os.environ.items() if k.startswith("SMART_SEARCH_") and k != SWITCH}
    return cache.make_key(f"smart_search:{version_stamp()}", {"body": payload, "tuning": tuning,
                                                                      "llm": not llm_client.disabled()})
