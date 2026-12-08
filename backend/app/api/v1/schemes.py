"""
app/api/v1/schemes.py

The FastAPI HTTP layer for scheme discovery. Every function here is thin
on purpose: parse the request, call a service, shape the result into a
Pydantic response model, and return it.

SYNC NOTE:
Uses a synchronous SQLAlchemy Session from app.db.session.get_db.
Regular def endpoints are run in FastAPI's threadpool automatically.

REMAINING GAP:
get_current_user_profile is a stub returning HTTP 501 until the real
authentication dependency is wired up.
"""

import logging

import numpy as np
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import TypeAdapter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import cache
from app.db.session import SessionLocal, get_db
from app.models.scheme import Scheme
from app.schemas.scheme import (
    MatchReason as MatchReasonOut,
    MissingFact,
    PaginatedSchemes,
    ParsedVoiceProfile,
    SchemeComparison,
    SchemeCompareIn,
    SchemeDetail,
    SchemeMatch,
    SchemeMatchIn,
    SchemeOut,
    SchemeRefineOut,
    SchemeSearchIn,
    VoiceSchemeSearchIn,
    VoiceSchemeSearchOut,
)
from app.services import search_cache
from app.services.embedding_service import embedding_service
from app.services.matching_service import (
    UserProfile,
    get_matches,
    match_schemes as strict_match,
)
from app.services.scheme_lookup import base_language, find_published_scheme
from app.services.search_service import hybrid_search
from app.services.voice_profile_service import parse_profile

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/schemes", tags=["schemes"])


def get_current_user_profile() -> UserProfile:
    raise HTTPException(
        status_code=501,
        detail=(
            "Auth not wired up yet — POST /schemes/match needs Member 1's "
            "auth dependency to supply a real user profile."
        ),
    )


def _to_scheme_out(scheme: Scheme, lang: str) -> SchemeOut:
    return SchemeOut(
        id=scheme.id,
        scheme_code=scheme.scheme_code,
        name=scheme.localized("name", lang),
        ministry=scheme.ministry,
        category=scheme.category,
        is_published=scheme.is_published,
    )


def _to_scheme_detail(scheme: Scheme, lang: str) -> SchemeDetail:
    return SchemeDetail(
        id=scheme.id,
        scheme_code=scheme.scheme_code,
        name=scheme.localized("name", lang),
        ministry=scheme.ministry,
        category=scheme.category,
        is_published=scheme.is_published,
        description=scheme.localized("description", lang),
        benefits=scheme.localized("benefits", lang),
        eligibility_rules=scheme.eligibility_rules or {},
        documents_required=scheme.documents_required or [],
        application_modes=scheme.application_modes or [],
        application_url=scheme.application_url,
        source_url=scheme.source_url,
        last_verified_at=scheme.last_verified_at,
        warning=scheme.localized("warning", lang),
        rejection_risks=scheme.rejection_risks or [],
        available_languages=list((scheme.translations or {}).keys()),
    )


def _to_scheme_match(result, lang: str) -> SchemeMatch:
    """
    Accept either a matching_service.MatchResult or a search_service
    result dictionary. Both carry a scheme and score information.
    """
    scheme = result["scheme"] if isinstance(result, dict) else result.scheme

    if isinstance(result, dict):
        score = round(result["score"] * 100)
        reasons = [
            MatchReasonOut(
                factor="semantic_query",
                matched="relevant to your query",
                weight=round(result["semantic"] * 100),
            )
        ]
        warnings = [scheme.warning] if scheme.warning else []
    else:
        score = result.match_score
        reasons = [
            MatchReasonOut(
                factor=reason.factor,
                matched=reason.matched,
                weight=reason.weight,
            )
            for reason in result.reasons
        ]
        warnings = result.warnings

    return SchemeMatch(
        scheme_id=scheme.scheme_code,
        name=scheme.localized("name", lang),
        match_score=score,
        reasons=reasons,
        warnings=warnings,
    )


@router.get("", response_model=PaginatedSchemes)
def list_schemes(
    category: str | None = None,
    state: str | None = None,
    is_published: bool = True,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    stmt = select(Scheme).where(Scheme.is_published == is_published)

    if category:
        stmt = stmt.where(Scheme.category == category)

    if state:
        # State filtering is not implemented here yet.
        # States are stored in eligibility_rules; central schemes
        # should also be considered applicable across states.
        pass

    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.scalar(count_stmt) or 0

    stmt = stmt.offset((page - 1) * limit).limit(limit)
    schemes = db.scalars(stmt).all()

    return PaginatedSchemes(
        items=[_to_scheme_out(scheme, "en") for scheme in schemes],
        total=total,
        page=page,
        limit=limit,
    )


# Restored (removed in 2b600c6): frontend/lib/api.ts getScheme() calls this
# from both Full mode (scheme detail panel) and Simple mode. Looks up by
# scheme_code, not the UUID.
@router.get("/{scheme_id}", response_model=SchemeDetail)
def get_scheme(scheme_id: str, lang: str = "en", db: Session = Depends(get_db)):
    """scheme_id: a scheme_code or a UUID. lang: "hi" or a locale such as "hi-IN"."""
    scheme = find_published_scheme(db, scheme_id)
    if scheme is None:
        raise HTTPException(status_code=404, detail=f"Scheme '{scheme_id}' not found")
    return _to_scheme_detail(scheme, base_language(lang))


@router.post("/search", response_model=list[SchemeMatch])
def search_schemes(body: SchemeSearchIn, db: Session = Depends(get_db)):
    """Public search without personalized eligibility filtering."""
    results = hybrid_search(
        db,
        query=body.query,
        language=body.language,
        limit=body.limit,
    )
    return [_to_scheme_match(result, body.language) for result in results]


# (scheme_code, language) pairs whose name has been sent for translation by this process.
_names_requested: set[tuple[str, str]] = set()


def _in_english(name: str | None) -> bool:
    """True when a name stored for another language is missing or still the English one (no letter outside ASCII)."""
    return not any(ord(ch) > 127 and ch.isalpha() for ch in name or "")


def _refresh_names_in(db: Session, codes: list[str], lang: str) -> None:
    """Has ensure_translated redo the names of `codes` that are stored in English, and saves what comes back."""
    from app.services.lazy_translate import ensure_translated

    before = {}
    for scheme in db.scalars(select(Scheme).where(Scheme.scheme_code.in_(codes))).all():
        stored = dict(scheme.translations or {})
        entry = dict(stored.get(lang) or {})
        if _in_english(entry.get("name")):
            before[scheme] = scheme.translations
            entry.pop("name", None)          # ensure_translated only fills a name that is not there
            scheme.translations = {**stored, lang: entry}
    ensure_translated(db, list(before), lang)
    for scheme, translations in before.items():
        if not ((scheme.translations or {}).get(lang) or {}).get("name"):
            scheme.translations = translations   # no answer this time: keep the stored name and ask again later
            _names_requested.discard((scheme.scheme_code, lang))
    db.commit()


def _refresh_names(codes: list[str], lang: str) -> None:
    """Runs after the response has been sent, with a session of its own. Never raises."""
    db = SessionLocal()
    try:
        _refresh_names_in(db, codes, lang)
    except Exception:
        db.rollback()
        _names_requested.difference_update((code, lang) for code in codes)
        logger.exception("could not refresh scheme names for %s", lang)
    finally:
        db.close()


@router.post("/voice-search", response_model=VoiceSchemeSearchOut)
def voice_search_schemes(
    body: VoiceSchemeSearchIn,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Public voice/text search. Parses the user's profile, then matches
    published schemes against the parsed eligibility information.

    Names come from the stored translations. A result whose name for
    body.language is still in English is answered as it is, so the first
    answer is not held up by the LLM, and is translated after the response;
    later searches show it in the language.
    """
    parsed = parse_profile(body.text, body.language)

    profile = UserProfile(
        gender=parsed["gender"],
        age=parsed["age"],
        state_code=parsed["state"],
        occupations=parsed["occupations"],
        category=parsed["caste"],
        bpl=parsed["bpl"],
        annual_income_inr=parsed["annual_income"],
        disability_status=parsed["disability"],
    )

    stmt = select(Scheme).where(Scheme.is_published.is_(True))
    all_schemes = list(db.scalars(stmt).all())

    query_embedding = None
    if embedding_service.is_ready:
        query_embedding = np.array(embedding_service.encode(body.text))

    outcome = strict_match(
        all_schemes,
        profile,
        query_embedding,
        limit=body.limit,
    )

    # The schemes smart-search (Full mode) returns for the same text and language. If it fails or
    # returns nothing, the strict-match results above are answered as before.
    smart: list[SchemeMatch] = []
    try:
        smart = smart_search_schemes(
            SchemeSearchIn(query=body.text, language=body.language, limit=body.limit), db
        )[: body.limit]
    except Exception:
        db.rollback()
        logger.exception("voice-search: smart-search failed, using the strict match")
    if smart:
        return VoiceSchemeSearchOut(
            parsed_profile=ParsedVoiceProfile(**parsed),
            # the cards in Simple mode show the explanation sentence, not smart-search's status and tier codes
            results=[
                m.model_copy(update={"reasons": [r for r in m.reasons if r.factor == "llm_eligibility"]})
                for m in smart
            ],
            missing_fields=outcome.missing_fields,
        )

    from app.services.lazy_translate import LANG_NAMES

    if body.language in LANG_NAMES:
        stale = [
            result.scheme.scheme_code
            for result in outcome.results
            if _in_english(((result.scheme.translations or {}).get(body.language) or {}).get("name"))
            and (result.scheme.scheme_code, body.language) not in _names_requested
        ]
        if stale:
            _names_requested.update((code, body.language) for code in stale)
            background_tasks.add_task(_refresh_names, stale, body.language)

    return VoiceSchemeSearchOut(
        parsed_profile=ParsedVoiceProfile(**parsed),
        results=[
            _to_scheme_match(result, body.language)
            for result in outcome.results
        ],
        missing_fields=outcome.missing_fields,
    )


@router.post("/match", response_model=list[SchemeMatch])
def match_schemes(
    body: SchemeMatchIn,
    db: Session = Depends(get_db),
    profile: UserProfile = Depends(get_current_user_profile),
):
    """Authenticated, personalized matching with eligibility reasons."""
    results = get_matches(
        db,
        profile=profile,
        query=body.query,
        language=body.language,
    )
    return [_to_scheme_match(result, body.language) for result in results]


@router.post("/compare", response_model=SchemeComparison)
def compare_schemes(
    body: SchemeCompareIn,
    db: Session = Depends(get_db),
):
    stmt = select(Scheme).where(
        Scheme.scheme_code.in_(body.scheme_ids)
    )
    schemes = db.scalars(stmt).all()

    if len(schemes) != len(body.scheme_ids):
        found = {scheme.scheme_code for scheme in schemes}
        missing = set(body.scheme_ids) - found
        raise HTTPException(
            status_code=404,
            detail=f"Scheme(s) not found: {', '.join(missing)}",
        )

    return SchemeComparison(
        schemes=[
            _to_scheme_detail(scheme, body.language)
            for scheme in schemes
        ]
    )

SMART_SEARCH_CACHE_TTL = 600  # seconds
_smart_search_results = TypeAdapter(list[SchemeMatch])


@router.post("/smart-search", response_model=list[SchemeMatch])
def smart_search_schemes(body: SchemeSearchIn, db: Session = Depends(get_db)):
    """Redis-cached wrapper. The home page alone fires 6 fixed searches per
    visit, and each uncached search holds a DB connection for seconds (LLM +
    translation), which exhausted the connection pool. A cache hit returns
    before the session touches the DB, so it uses no connection. Results
    depend only on the request body, never on the user. Keys carry a code
    stamp and SMART_SEARCH_CACHE=0 bypasses the cache (see search_cache)."""
    from app.services import llm_client
    from app.services.query_understanding import is_fallback

    if not search_cache.enabled():
        return _smart_search_uncached(body, db)
    key = search_cache.result_key(body.model_dump())
    hit = cache.get_bytes(key)
    if hit is not None:
        return _smart_search_results.validate_json(hit)
    results = _smart_search_uncached(body, db)
    # Don't pin what a passing LLM failure produced: an empty answer, a rules-only profile or untranslated text
    if results and not is_fallback(body.query) and not llm_client.cooling_down():
        cache.set_bytes(key, _smart_search_results.dump_json(results), SMART_SEARCH_CACHE_TTL)
    return results


def _versions_note(n):
    return f"Other states have their own version of this scheme ({n} more). Add your state to see yours."


def _smart_search_uncached(body: SchemeSearchIn, db: Session) -> list[SchemeMatch]:
    from app.services.lazy_translate import ensure_translated, translate_texts
    from app.services.match_spec import explain_parts, status_of
    from app.services.search_decision import TIER_NAMES, run_search

    run = run_search(db, body.query, body.language)
    logging.getLogger("smart_search").info("smart-search '%s': %s", body.query[:60], run.log_line())
    if run.needs_details:
        return []
    final = run.final

    # Result text is assembled from short phrases that are translated once and cached
    frame_m, frame_u = "Matches your details:", "To confirm eligibility we need:"
    frame_p = "This matches the scheme name you searched for."
    frame_n = "Open the scheme to see its full eligibility."
    uniq = [frame_m, frame_u, frame_p, frame_n]
    comps = []
    for e in final:
        m, u = explain_parts(e.ev)
        extra = list(e.ev["violations"]) if (e.pinned and e.ev["excluded"]) else []
        comps.append((m, u, extra))
        uniq += m + u + extra + ([_versions_note(e.other_versions)] if e.other_versions else [])
    uniq = list(dict.fromkeys(uniq))
    names = {e.scheme.scheme_code: e.scheme.localized("name", body.language) for e in final}
    if body.language != "en":
        tr = dict(zip(uniq, translate_texts(uniq, body.language)))
        untranslated = [e.scheme.scheme_code for e in final
                        if not (e.scheme.translations.get(body.language) or {}).get("name")]
        if untranslated:      # the results are read-only copies; translations are stored on the real rows
            rows = db.scalars(select(Scheme).where(Scheme.scheme_code.in_(untranslated))).all()
            ensure_translated(db, rows, body.language)
            names.update({s.scheme_code: s.localized("name", body.language) for s in rows})
    else:
        tr = {x: x for x in uniq}

    results = []
    for e, (m, u, extra) in zip(final, comps):
        s, ev = e.scheme, e.ev
        parts = []
        if e.pinned:
            parts.append(tr[frame_p])
            if extra:
                parts.append(" ".join(tr[x] + "." for x in extra))
        if m:
            parts.append(f"{tr[frame_m]} " + ", ".join(tr[x] for x in m) + ".")
        if u:
            parts.append(f"{tr[frame_u]} " + ", ".join(tr[x] for x in u) + ".")
        text = " ".join(parts) or tr[frame_n]
        status = "check_eligibility" if ev["excluded"] else status_of(ev)
        reasons = [
            MatchReasonOut(factor="status", matched=status, weight=0),
            MatchReasonOut(factor="llm_eligibility", matched=text, weight=e.conf),
        ]
        if u:
            reasons.append(MatchReasonOut(factor="missing_information",
                                          matched=", ".join(tr[x] for x in u), weight=0))
        if e.tier:
            reasons.append(MatchReasonOut(factor="tier", matched=TIER_NAMES[e.tier], weight=0))
        if e.other_versions:
            reasons.append(MatchReasonOut(factor="other_state_versions",
                                          matched=tr[_versions_note(e.other_versions)], weight=0))
        results.append(SchemeMatch(
            scheme_id=s.scheme_code,
            name=names[s.scheme_code],
            match_score=e.conf,
            reasons=reasons,
            warnings=[s.warning] if s.warning else [],
        ))
    return results


@router.post("/refine", response_model=SchemeRefineOut)
def refine_search(body: SchemeSearchIn, db: Session = Depends(get_db)):
    """The missing facts that most of the query's current results depend on, so the UI can ask for them."""
    from app.services.lazy_translate import translate_texts
    from app.services.refine import missing_facts
    from app.services.search_decision import run_search

    run = run_search(db, body.query, body.language)
    if run.needs_details:         # nothing to narrow yet; /understand has the message for this case
        return SchemeRefineOut(mode="needs_details", total=0)
    facts = missing_facts(run.final)
    if not facts:
        return SchemeRefineOut(mode=run.ctx.mode, total=len(run.final))
    hint, *labels = translate_texts(["To narrow these results, tell us:", *(label for _, label, _ in facts)],
                                    body.language)
    return SchemeRefineOut(mode=run.ctx.mode, total=len(run.final), hint=hint, facts=[
        MissingFact(key=key, label=label, schemes=n) for (key, _, n), label in zip(facts, labels)])
