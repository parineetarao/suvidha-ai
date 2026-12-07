"""
The smart-search decision, separate from HTTP and translation, so the endpoint, scripts/explain.py and
scripts/eval_search.py all run the same code.

decide() is pure: one scheme + one query context -> included or not, and the gate that settled it.
run_search() does the I/O around it (profile extraction, DB, semantic ranking).
"""
import os
import re
from dataclasses import dataclass, field

from app.services.candidate_filter import scheme_state_scope
from app.services.event_gate import blocked_enrolment, blocked_event
from app.services.match_spec import (TOPIC_EXPANSION, confidence, evaluate, has_basis, has_facts,
                                     normalize_profile, stage_plausible)

MIN_CONFIDENCE = 15
_DISABILITY_WORDS = re.compile(r"disab|divyang|handicap|दिव्यांग|अपंग|विकलांग", re.I)

# Gates, in the order they are applied
NAME_MATCH = "name_match"            # included: the user typed this scheme's name
NO_SPEC = "no_spec"
NO_BASIS = "no_basis"
LIFE_EVENT = "life_event"
ENROLMENT = "enrolment"
EXCLUDED = "excluded"
OFF_TOPIC = "off_topic"
AUDIENCE = "audience"
CORE_UNKNOWN = "core_unknown"
NOT_RELEVANT = "not_relevant"
LOW_CONFIDENCE = "low_confidence"
INCLUDED = "included"


@dataclass(frozen=True)
class Settings:
    max_results: int = 200
    pool: int = 700
    topical_k: int = 15
    featured_bonus: int = 30
    state_penalty: int = 15
    specific_at: int = 4

    @classmethod
    def from_env(cls):
        def env(name, default):
            return int(os.environ.get(name, str(default)))
        return cls(
            max_results=env("SMART_SEARCH_MAX", cls.max_results),
            pool=env("SMART_SEARCH_POOL", cls.pool),
            topical_k=env("SMART_SEARCH_TOPICAL_K", cls.topical_k),
            featured_bonus=env("SMART_SEARCH_FEATURED_BONUS", cls.featured_bonus),
            state_penalty=env("SMART_SEARCH_STATE_PENALTY", cls.state_penalty),
            specific_at=env("SMART_SEARCH_SPECIFIC_FACTS", cls.specific_at),
        )


@dataclass(frozen=True)
class QueryContext:
    """Everything decide() needs to know about the query."""
    query: str
    prof: dict
    facts: bool             # the user stated at least one personal fact
    topics: frozenset       # requested topics after TOPIC_EXPANSION
    n_facts: int
    specific: bool          # enough facts that unknown core criteria are no longer tolerated
    n_ranked: int           # size of the semantic ranking
    settings: Settings


@dataclass
class Decision:
    scheme: object
    included: bool
    gate: str
    reason: str
    ev: dict | None = None
    rank: int | None = None
    conf: int | None = None
    key: int | None = None
    topic_hit: bool = False
    plausible: bool = False

    @property
    def pinned(self):
        return self.gate == NAME_MATCH


@dataclass
class SearchRun:
    profile: dict
    needs_details: bool
    ctx: QueryContext | None = None
    decisions: dict = field(default_factory=dict)    # scheme_code -> Decision
    ranked: list = field(default_factory=list)       # included decisions, best first, before the cut
    final: list = field(default_factory=list)        # what the API returns


def apply_query_hints(profile, query):
    """Facts read from the query text itself, on top of the LLM profile."""
    profile = dict(profile)
    if _DISABILITY_WORDS.search(query):
        profile["is_disabled"] = True
    return profile


def build_context(query, prof, n_ranked, settings):
    topics = set()
    for t in prof["topics"]:
        topics |= TOPIC_EXPANSION.get(t, {t})
    n_facts = sum([
        prof["age"] is not None or bool(prof["stage"]), bool(prof["gender"]), bool(prof["groups"]),
        bool(prof["state"]), prof["income"] is not None, bool(prof["categories"]),
        any(prof["flags"][k] is True for k in ("widow", "disabled", "bpl", "transgender")),
        bool(prof["field"] or prof["levels"]),
    ])
    return QueryContext(query=query, prof=prof, facts=has_facts(prof), topics=frozenset(topics), n_facts=n_facts,
                        specific=n_facts >= settings.specific_at, n_ranked=max(n_ranked, 1), settings=settings)


def _blank_ev():
    return {"excluded": False, "violations": [], "core_unknown": [], "sec_unknown": [],
            "core_sat": 0, "sec_sat": 0, "matched": [], "other": []}


def decide_named(scheme, ctx):
    """The user asked for this scheme by name: always shown, with any eligibility problem noted."""
    spec = (scheme.eligibility_rules or {}).get("match_spec")
    ev = evaluate(spec, ctx.prof, scheme_state_scope(scheme)) if spec else _blank_ev()
    return Decision(scheme, True, NAME_MATCH, "the query matches the scheme's name", ev=ev, rank=-1,
                    conf=60 if ev["excluded"] else 90, key=10**6)


def decide(scheme, ctx, rank=None):
    """rank: position in the semantic ranking (0 = closest), None if the scheme is not in it."""
    prof, cfg = ctx.prof, ctx.settings
    rank = ctx.n_ranked if rank is None else rank
    rules = scheme.eligibility_rules or {}
    spec = rules.get("match_spec")

    def out(gate, reason, **kw):
        return Decision(scheme, False, gate, reason, rank=rank, **kw)

    if not spec:
        return out(NO_SPEC, "the scheme has no match_spec")
    if not has_basis(spec):
        return out(NO_BASIS, "the match_spec holds no eligibility fact to compare")
    if blocked_event(scheme.name, spec, ctx.query):
        return out(LIFE_EVENT, "built around a life event the query does not mention")
    if blocked_enrolment(scheme.name, spec, scheme.eligibility_text, prof):
        return out(ENROLMENT, "requires being enrolled in a course, but the user described a working life")
    scope = scheme_state_scope(scheme)
    ev = evaluate(spec, prof, scope)
    if ev["excluded"]:
        return out(EXCLUDED, "; ".join(ev["violations"]), ev=ev)

    topic_hit = False
    if ctx.topics:
        if spec.get("tags_v"):
            topic_hit = bool(set(spec.get("topics") or []) & ctx.topics)
            if not topic_hit:
                return out(OFF_TOPIC, f"scheme topics {spec.get('topics') or []} do not include any of "
                                      f"{sorted(ctx.topics)}", ev=ev)
        elif rank >= cfg.topical_k:        # scheme not tagged yet: fall back to semantic closeness
            return out(OFF_TOPIC, f"untagged scheme at semantic rank {rank}, limit {cfg.topical_k}", ev=ev)

    sat = ev["core_sat"]
    plausible = False
    if ctx.facts:
        plausible = stage_plausible(spec, prof)
        if not (sat >= 1 or plausible or topic_hit):
            return out(AUDIENCE, "no core criterion confirmed, not plausible for the life stage, no topic match",
                       ev=ev)
        if ctx.specific:
            allowed = 0                    # specific query: core criteria must be confirmed
        else:
            allowed = sat + (1 if plausible else 0) + (1 if topic_hit else 0)
        if len(ev["core_unknown"]) > allowed:
            return out(CORE_UNKNOWN, f"unknown core criteria {ev['core_unknown']}; {allowed} allowed"
                       + (f" because the query is specific ({ctx.n_facts} facts)" if ctx.specific else ""),
                       ev=ev, topic_hit=topic_hit, plausible=plausible)
    elif not ctx.topics and rank >= cfg.topical_k:
        return out(NOT_RELEVANT, f"no facts and no topic in the query; semantic rank {rank}, limit {cfg.topical_k}",
                   ev=ev)

    conf = confidence(ev, 1 - rank / ctx.n_ranked)
    if conf < MIN_CONFIDENCE:
        return out(LOW_CONFIDENCE, f"confidence {conf} is below {MIN_CONFIDENCE}: unknown core {ev['core_unknown']}, "
                   f"unknown secondary {ev['sec_unknown']}, {len(ev['other'])} other conditions",
                   ev=ev, conf=conf, topic_hit=topic_hit, plausible=plausible)
    key = 100 * sat + (40 if topic_hit else 0) + conf
    if rules.get("featured"):
        key += cfg.featured_bonus
    if scope and not prof["state"]:
        key -= cfg.state_penalty
    return Decision(scheme, True, INCLUDED, f"passed every gate with confidence {conf}", ev=ev, rank=rank,
                    conf=conf, key=key, topic_hit=topic_hit, plausible=plausible)


def run_search(db, query, language):
    import app.db.base  # noqa: F401
    from app.models.scheme import Scheme
    from app.services.intent import query_needs_details
    from app.services.name_match import find_name_matches
    from app.services.query_understanding import extract_profile_from_query
    from app.services.search_service import hybrid_search

    settings = Settings.from_env()
    profile = apply_query_hints(extract_profile_from_query(query), query)
    if query_needs_details(db, query, language, profile):
        return SearchRun(profile=profile, needs_details=True)

    schemes = db.query(Scheme).filter(Scheme.is_published.is_(True)).all()
    by_code = {s.scheme_code: s for s in schemes}
    raw = hybrid_search(db, query=query, language=language, limit=settings.pool) or []
    rank_of = {r["scheme"].scheme_code: i for i, r in enumerate(raw)}
    ctx = build_context(query, normalize_profile(profile), len(raw), settings)

    # Named schemes first: the sort below is stable, so they keep name-match order.
    decisions = {c: decide_named(by_code[c], ctx) for c in find_name_matches(schemes, query, language) if c in by_code}
    for s in schemes:
        if s.scheme_code not in decisions:
            decisions[s.scheme_code] = decide(s, ctx, rank_of.get(s.scheme_code))
    ranked = sorted((d for d in decisions.values() if d.included), key=lambda d: (-d.key, d.rank))
    return SearchRun(profile=profile, needs_details=False, ctx=ctx, decisions=decisions, ranked=ranked,
                     final=ranked[:settings.max_results])
