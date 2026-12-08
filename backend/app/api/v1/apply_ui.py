"""
POST /schemes/ui-strings   the fixed texts of the application-preparation pages in one language

Accepts only keys (or hashes of texts) from the app's own registry, so it cannot be used to translate
anything a user typed. Public, with a per-IP rate limit.
"""
import logging

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from redis.exceptions import RedisError

from app.core import cache
from app.core.exceptions import TooManyAttempts
from app.services import apply_ui_strings as ui
from app.services.scheme_lookup import base_language

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/schemes", tags=["scheme-kit"])

LIMIT_PER_IP = 60
WINDOW_SECONDS = 10 * 60


class UiStringsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    language: str = Field("en", max_length=12)
    keys: list[str] | None = Field(None, max_length=ui.MAX_KEYS)     # None = every text


def _allow(client_ip):
    """Fixed window per IP on the shared Redis. Fails open: a cache outage must not blank the pages."""
    try:
        r = cache._redis()
        key = f"rate_limit:ui_strings:{client_ip}"
        count = r.incr(key)
        if count == 1:
            r.expire(key, WINDOW_SECONDS)
        return count <= LIMIT_PER_IP
    except RedisError:
        logger.warning("Rate limiter unavailable; allowing /ui-strings request")
        return True


@router.post("/ui-strings")
def ui_strings(body: UiStringsIn, request: Request, response: Response):
    if not _allow(request.client.host if request.client else "unknown"):
        raise TooManyAttempts("Too many requests. Please wait a few minutes.")
    keys = None
    if body.keys is not None:
        keys = ui.resolve(body.keys)
        if keys is None:
            raise HTTPException(status_code=422, detail="Only the app's own texts can be requested.")
    lang = base_language(body.language)
    response.headers["Cache-Control"] = "public, max-age=3600"
    return {"language": lang, "version": ui.text_hash("".join(sorted(ui.registry().values()))),
            "strings": ui.strings_for(lang, keys)}
