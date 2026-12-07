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
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import TypeAdapter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core import cache
from app.db.session import get_db
from app.models.scheme import Scheme
from app.schemas.scheme import (
    MatchReason as MatchReasonOut,
    PaginatedSchemes,
    ParsedVoiceProfile,
    SchemeComparison,
    SchemeCompareIn,
    SchemeDetail,
    SchemeMatch,
    SchemeMatchIn,
    SchemeOut,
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


@router.post("/voice-search", response_model=VoiceSchemeSearchOut)
def voice_search_schemes(
    body: VoiceSchemeSearchIn,
    db: Session = Depends(get_db),
):
    """
    Public voice/text search. Parses the user's profile, then matches
    published schemes against the parsed eligibility information.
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
    if not search_cache.enabled():
        return _smart_search_uncached(body, db)
    key = search_cache.result_key(body.model_dump())
    hit = cache.get_bytes(key)
    if hit is not None:
        return _smart_search_results.validate_json(hit)
    results = _smart_search_uncached(body, db)
    if results:  # don't pin an empty answer that may come from a transient LLM failure
        cache.set_bytes(key, _smart_search_results.dump_json(results), SMART_SEARCH_CACHE_TTL)
    return results


def _smart_search_uncached(body: SchemeSearchIn, db: Session) -> list[SchemeMatch]:
    import logging
    import os
    import re

    from app.services.candidate_filter import scheme_state_scope
    from app.services.event_gate import blocked_enrolment, blocked_event
    from app.services.intent import query_needs_details
    from app.services.lazy_translate import ensure_translated, translate_texts
    from app.services.match_spec import (TOPIC_EXPANSION, confidence, evaluate, explain_parts, has_basis,
                                         has_facts, normalize_profile, stage_plausible, status_of)
    from app.services.name_match import find_name_matches
    from app.services.query_understanding import extract_profile_from_query

    log = logging.getLogger("smart_search")
    max_results = int(os.environ.get("SMART_SEARCH_MAX", "200"))
    pool = int(os.environ.get("SMART_SEARCH_POOL", "700"))
    topical_k = int(os.environ.get("SMART_SEARCH_TOPICAL_K", "15"))
    featured_bonus = int(os.environ.get("SMART_SEARCH_FEATURED_BONUS", "30"))
    state_penalty = int(os.environ.get("SMART_SEARCH_STATE_PENALTY", "15"))
    specific_at = int(os.environ.get("SMART_SEARCH_SPECIFIC_FACTS", "4"))

    profile = dict(extract_profile_from_query(body.query))
    if re.search(r"disab|divyang|handicap|दिव्यांग|अपंग|विकलांग", body.query, re.I):
        profile["is_disabled"] = True
    if query_needs_details(db, body.query, body.language, profile):
        return []
    prof = normalize_profile(profile)
    facts = has_facts(prof)
    q_topics = set()
    for t in prof["topics"]:
        q_topics |= TOPIC_EXPANSION.get(t, {t})
    n_facts = sum([
        prof["age"] is not None or bool(prof["stage"]), bool(prof["gender"]), bool(prof["groups"]),
        bool(prof["state"]), prof["income"] is not None, bool(prof["categories"]),
        any(prof["flags"][k] is True for k in ("widow", "disabled", "bpl", "transgender")),
        bool(prof["field"] or prof["levels"]),
    ])
    specific = n_facts >= specific_at

    schemes = db.query(Scheme).filter(Scheme.is_published.is_(True)).all()
    by_code = {s.scheme_code: s for s in schemes}
    raw = hybrid_search(db, query=body.query, language=body.language, limit=pool) or []
    rank_of = {r["scheme"].scheme_code: i for i, r in enumerate(raw)}
    n_raw = max(len(raw), 1)

    name_rows = db.query(Scheme.scheme_code, Scheme.name, Scheme.translations).filter(Scheme.is_published.is_(True)).all()
    pinned_codes = find_name_matches(name_rows, body.query, body.language)

    blank_ev = {"excluded": False, "violations": [], "core_unknown": [], "sec_unknown": [],
                "core_sat": 0, "sec_sat": 0, "matched": [], "other": []}
    entries = []
    for code in pinned_codes:
        s = by_code.get(code)
        if not s:
            continue
        spec = (s.eligibility_rules or {}).get("match_spec")
        ev = evaluate(spec, prof, scheme_state_scope(s)) if spec else dict(blank_ev)
        entries.append({"key": 10**6, "conf": 60 if ev["excluded"] else 90, "rank": -1,
                        "s": s, "ev": ev, "pinned": True})

    seen_excl = seen_topic = seen_gate = 0
    for s in schemes:
        code = s.scheme_code
        if code in pinned_codes:
            continue
        rules = s.eligibility_rules or {}
        spec = rules.get("match_spec")
        if not spec or not has_basis(spec):
            continue
        if blocked_event(s.name, spec, body.query) or blocked_enrolment(s.name, spec, s.eligibility_text, prof):
            continue
        scope = scheme_state_scope(s)
        ev = evaluate(spec, prof, scope)
        if ev["excluded"]:
            seen_excl += 1
            continue
        rank = rank_of.get(code, n_raw)

        topic_hit = False
        if q_topics:
            if spec.get("tags_v"):
                topic_hit = bool(set(spec.get("topics") or []) & q_topics)
                if not topic_hit:
                    seen_topic += 1
                    continue
            elif rank >= topical_k:        # scheme not tagged yet: fall back to semantic closeness
                seen_topic += 1
                continue

        sat = ev["core_sat"]
        if facts:
            plausible = stage_plausible(spec, prof)
            if not (sat >= 1 or plausible or topic_hit):
                seen_gate += 1
                continue
            if specific:
                ok = not ev["core_unknown"]            # specific query: core criteria must be confirmed
            else:
                ok = len(ev["core_unknown"]) <= sat + (1 if plausible else 0) + (1 if topic_hit else 0)
            if not ok:
                seen_gate += 1
                continue
        elif not q_topics and rank >= topical_k:
            seen_gate += 1
            continue

        conf = confidence(ev, 1 - rank / n_raw)
        if conf < 15:
            continue
        key = 100 * sat + (40 if topic_hit else 0) + conf
        if rules.get("featured"):
            key += featured_bonus
        if scope and not prof["state"]:
            key -= state_penalty
        entries.append({"key": key, "conf": conf, "rank": rank, "s": s, "ev": ev, "pinned": False})

    entries.sort(key=lambda e: (-e["key"], e["rank"]))
    final = entries[:max_results]
    log.info("smart-search '%s': facts=%d specific=%s topics=%s profile=%s | %d excluded, %d off-topic, "
             "%d gated out, %d returned", body.query[:60], n_facts, specific, sorted(q_topics),
             {k: v for k, v in profile.items() if v not in (None, [], "")},
             seen_excl, seen_topic, seen_gate, len(final))

    # Result text is assembled from short phrases that are translated once and cached
    frame_m, frame_u = "Matches your details:", "To confirm eligibility we need:"
    frame_p = "This matches the scheme name you searched for."
    frame_n = "Open the scheme to see its full eligibility."
    uniq = [frame_m, frame_u, frame_p, frame_n]
    comps = []
    for e in final:
        m, u = explain_parts(e["ev"])
        extra = list(e["ev"]["violations"]) if (e["pinned"] and e["ev"]["excluded"]) else []
        comps.append((m, u, extra))
        uniq += m + u + extra
    uniq = list(dict.fromkeys(uniq))
    if body.language != "en":
        tr = dict(zip(uniq, translate_texts(uniq, body.language)))
        ensure_translated(db, [e["s"] for e in final], body.language)
    else:
        tr = {x: x for x in uniq}

    results = []
    for e, (m, u, extra) in zip(final, comps):
        s, ev = e["s"], e["ev"]
        parts = []
        if e["pinned"]:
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
            MatchReasonOut(factor="llm_eligibility", matched=text, weight=e["conf"]),
        ]
        if u:
            reasons.append(MatchReasonOut(factor="missing_information",
                                          matched=", ".join(tr[x] for x in u), weight=0))
        results.append(SchemeMatch(
            scheme_id=s.scheme_code,
            name=s.localized("name", body.language),
            match_score=e["conf"],
            reasons=reasons,
            warnings=[s.warning] if s.warning else [],
        ))
    return results