"""
The smart-search decision, separate from HTTP and translation, so the endpoint, scripts/explain.py and
scripts/eval_search.py all run the same code.

decide() is pure: one scheme + one query context -> included or not, the gate that settled it, and a tier.
run_search() does the I/O around it (profile extraction, the scheme catalogue, semantic ranking).

Every published scheme is evaluated. Included ones are sorted by (tier, confidence, featured, semantic rank):
  1 built for you     every criterion on who the scheme is for is confirmed, and there is at least one
  2 likely relevant   it fits the user's life stage or the topic, or some criteria are confirmed and others unknown
  3 open to all       it restricts nobody; shown only when the user asked for its topic
Semantic closeness never admits a tagged scheme. For schemes without topic tags it stands in for the topic.
"""
import os
from collections import Counter
from dataclasses import dataclass, field

from app.services.candidate_filter import _states_in, scheme_state_scope
from app.services.event_gate import blocked_enrolment, blocked_event
from app.services.match_spec import (audience_fit, confidence, evaluate, has_audience, has_basis, has_facts,
                                     is_specific, normalize_profile)
from app.services.scheme_catalog import family_key, published_schemes
from app.services.vocab import (BUSINESS_WORDS, CHILD_WORDS, COMPOUND_TOPIC, DAUGHTER_WORDS, FEMALE_WORDS,
                                HOSTEL_NAMES, HOSTEL_WORDS, MALE_WORDS, NEED_TOPICS, SON_WORDS, STUDENT_WORDS,
                                STUDY_TOPICS, TARGETED_FLAGS, UTILITY_NEEDS, UTILITY_WORDS, WORKING_LIFE_TOPICS,
                                YOUNG_WORDS, asks_health_insurance, mentions, scheme_has_topic, topics_in)

# Gates, in the order they are applied
NAME_MATCH = "name_match"            # included: the user typed this scheme's name
NO_SPEC = "no_spec"
NO_BASIS = "no_basis"
LIFE_EVENT = "life_event"
ENROLMENT = "enrolment"
EXCLUDED = "excluded"
OFF_TOPIC = "off_topic"
TARGETED = "targeted"                # for a special class of people the query does not mention
AUDIENCE = "audience"
CORE_UNKNOWN = "core_unknown"
FAMILY = "family"                    # another version of a scheme that is already shown
INCLUDED = "included"

BUILT_FOR_YOU, LIKELY_RELEVANT, OPEN_TO_ALL = 1, 2, 3
TIER_NAMES = {BUILT_FOR_YOU: "built_for_you", LIKELY_RELEVANT: "likely_relevant", OPEN_TO_ALL: "open_to_all"}
VERSIONS_SHOWN = 2                   # of one scheme family, while the user's state is unknown


@dataclass(frozen=True)
class Settings:
    max_results: int = 200
    topical_k: int = 15     # an untagged scheme this close to the query counts as on topic

    @classmethod
    def from_env(cls):
        def env(name, default):
            return int(os.environ.get(name, str(default)))
        return cls(
            max_results=env("SMART_SEARCH_MAX", cls.max_results),
            topical_k=env("SMART_SEARCH_TOPICAL_K", cls.topical_k),
        )


@dataclass(frozen=True)
class QueryContext:
    """Everything decide() needs to know about the query."""
    query: str
    prof: dict
    facts: bool             # the user stated at least one personal fact
    topics: frozenset       # requested topics
    needs: frozenset        # requested household needs
    n_facts: int
    specific: bool          # see match_spec.is_specific: unknown core criteria are not tolerated
    n_ranked: int           # size of the semantic ranking
    settings: Settings

    @property
    def mode(self):
        return "specific" if self.specific else "vague"


@dataclass
class Decision:
    scheme: object
    included: bool
    gate: str
    reason: str
    ev: dict | None = None
    rank: int | None = None
    conf: int | None = None
    tier: int | None = None          # None for schemes left out or asked for by name
    featured: bool = False
    topic_hit: bool = False
    stage_hit: bool = False
    other_versions: int = 0          # versions for other states that are not shown because of this one

    @property
    def pinned(self):
        return self.gate == NAME_MATCH

    @property
    def sort_key(self):
        """Named schemes first, all equal, so a stable sort keeps them in name-match order."""
        return (0, 0, False, 0) if self.pinned else (self.tier, -self.conf, not self.featured, self.rank)


@dataclass
class SearchRun:
    profile: dict
    needs_details: bool
    ctx: QueryContext | None = None
    decisions: dict = field(default_factory=dict)    # scheme_code -> Decision
    ranked: list = field(default_factory=list)       # included decisions, best first, before the cut
    final: list = field(default_factory=list)        # what the API returns

    def log_line(self):
        if self.needs_details:
            return "mode=needs_details returned=0"
        gates = Counter(d.gate for d in self.decisions.values())
        tiers = Counter(d.tier for d in self.final)
        gated = sum(gates[g] for g in (NO_SPEC, NO_BASIS, LIFE_EVENT, ENROLMENT, TARGETED, AUDIENCE, CORE_UNKNOWN))
        return (f"n_facts={self.ctx.n_facts} mode={self.ctx.mode} topics={sorted(self.ctx.topics | self.ctx.needs)} "
                f"named={gates[NAME_MATCH]} t1={tiers[1]} t2={tiers[2]} t3={tiers[3]} | excluded={gates[EXCLUDED]} "
                f"off_topic={gates[OFF_TOPIC]} gated={gated} other_versions={gates[FAMILY]} returned={len(self.final)}")


def apply_query_hints(profile, query):
    """Facts read from the query text itself, on top of the LLM profile."""
    profile = dict(profile)
    if profile.get("is_disabled") is None and mentions(query, "disabled"):
        profile["is_disabled"] = True
    if mentions(query, "transgender"):
        profile["gender"] = "other"
    elif not profile.get("gender") and bool(FEMALE_WORDS.search(query)) != bool(MALE_WORDS.search(query)):
        profile["gender"] = "female" if FEMALE_WORDS.search(query) else "male"
    elif not profile.get("gender") and not profile.get("occupation") and (
            bool(DAUGHTER_WORDS.search(query)) != bool(SON_WORDS.search(query))):
        profile["gender"] = "female" if DAUGHTER_WORDS.search(query) else "male"
    if not profile.get("life_stage") and profile.get("age") is None and not profile.get("occupation"):
        profile["life_stage"] = ("child" if CHILD_WORDS.search(query) else
                                 "young" if YOUNG_WORDS.search(query) else None)
    if BUSINESS_WORDS.search(query):
        profile["wants_business"] = True
    if asks_health_insurance(query):
        profile["topics"] = list(dict.fromkeys([*(profile.get("topics") or []), "health", "insurance"]))
    elif not profile.get("topics") and not profile.get("household_needs"):
        profile["topics"] = topics_in(query)
    needs = [n for n, words in UTILITY_WORDS.items() if words.search(query)]
    if needs:
        profile["household_needs"] = list(dict.fromkeys([*(profile.get("household_needs") or []), *needs]))
    return profile


def build_context(query, prof, n_ranked, settings):
    needs, asked = prof["household_needs"], set(prof["topics"])
    if needs & UTILITY_NEEDS:
        # "help with my electricity bill" is about electricity, not about any house or any cash benefit
        needs = needs & UTILITY_NEEDS
        asked -= {"cash_assistance", "housing"}
    asked |= {NEED_TOPICS[n] for n in needs if n in NEED_TOPICS}
    n_facts = sum([
        # "adult" is what the extractor makes of almost anyone, not something the user told us
        prof["age"] is not None or prof["stage"] not in (None, "adult"), bool(prof["gender"]), bool(prof["groups"]),
        bool(prof["state"]), prof["income"] is not None, bool(prof["categories"]),
        any(prof["flags"][k] is True for k in ("widow", "disabled", "bpl", "transgender"))
        or bool(prof["special_groups"] - {"minority_religion"} or prof["conditions"]),
        bool(prof["field"] or prof["levels"]),
    ])
    return QueryContext(query=query, prof=prof, facts=has_facts(prof), topics=frozenset(asked),
                        needs=frozenset(needs), n_facts=n_facts, specific=is_specific(prof), n_ranked=n_ranked, settings=settings)


def on_topic(scheme, tags, topics):
    if COMPOUND_TOPIC <= topics:
        if COMPOUND_TOPIC <= tags:
            return True
        topics = topics - COMPOUND_TOPIC
    return any(scheme_has_topic(scheme, tags, t) for t in topics)


def _hostel_for_others(scheme, spec, ctx):
    """A hostel or other lodging, while the user asks for a house and is not a student."""
    lodging = HOSTEL_NAMES.search(scheme.name or "") or "student" in (spec.get("occupations_any") or [])
    return bool(lodging and "student" not in ctx.prof["groups"] and not HOSTEL_WORDS.search(ctx.query)
                and not _in_target_class(spec, ctx.prof))


def _in_target_class(spec, prof):
    """The scheme is for a special class of people and the user belongs to it."""
    return bool(set(spec.get("special_groups") or []) & prof["special_groups"]
                or set(spec.get("conditions") or []) & prof["conditions"]
                or any(prof["flags"][f] is True for f in TARGETED_FLAGS & set(spec.get("flags_all") or []))
                or (spec.get("target_gender") == "transgender" and prof["gender"] == "transgender"))


def _for_working_life(scheme, spec, fit, prof):
    """A shop loan or a cattle shed, while the user is a student (or a girl or boy) who named no topic.
    Someone who says they are 18 or older and not that they study may well want these."""
    pupil = prof["groups"] == {"student"} or (
        not prof["groups"] and "student" in prof["implied_groups"] and (prof["age"] is None or prof["age"] < 18))
    topics = set(spec.get("topics") or []) - {"cash_assistance"}
    for_students = ("student" in (spec.get("occupations_any") or []) or spec.get("levels")
                    or (fit.stage_fit and prof["stage"] != "adult") or topics & STUDY_TOPICS
                    or STUDENT_WORDS.search(scheme.name or ""))
    return bool(pupil and topics and topics <= WORKING_LIFE_TOPICS and not for_students
                and not _in_target_class(spec, prof))


def _blank_ev():
    return {"excluded": False, "violations": [], "core_unknown": [], "sec_unknown": [],
            "core_sat": 0, "sec_sat": 0, "matched": [], "other": [], "targeted_unknown": False, "targets": []}


def decide_named(scheme, ctx):
    """The user asked for this scheme by name: always shown, with any eligibility problem noted."""
    spec = (scheme.eligibility_rules or {}).get("match_spec")
    ev = evaluate(spec, ctx.prof, scheme_state_scope(scheme)) if spec else _blank_ev()
    return Decision(scheme, True, NAME_MATCH, "the query matches the scheme's name", ev=ev, rank=-1,
                    conf=60 if ev["excluded"] else 90)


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

    need_hit = ctx.needs & set(spec.get("household_needs") or [])
    topic_hit = bool(need_hit)
    for_condition = bool(prof["conditions"] & set(spec.get("conditions") or []))   # always relevant to the patient
    if "housing" in ctx.topics and _hostel_for_others(scheme, spec, ctx):
        return out(OFF_TOPIC, "lodging for students or other groups, not a house", ev=ev)
    if (ctx.topics or ctx.needs) and not topic_hit and not for_condition:
        if spec.get("tags_v"):
            topic_hit = on_topic(scheme, set(spec.get("topics") or []), ctx.topics)
            if not topic_hit:
                return out(OFF_TOPIC, f"scheme topics {spec.get('topics') or []} and needs "
                                      f"{spec.get('household_needs') or []} do not include any of "
                                      f"{sorted(ctx.topics | ctx.needs)}", ev=ev)
        elif rank >= cfg.topical_k:        # scheme not tagged yet: fall back to semantic closeness
            return out(OFF_TOPIC, f"untagged scheme at semantic rank {rank}, limit {cfg.topical_k}", ev=ev)
        else:
            topic_hit = True

    mentioned = False
    if ev["targeted_unknown"]:
        # A broad topic such as "loan" says nothing about the class; a utility such as "electricity" is the subject.
        mentioned = any(mentions(ctx.query, t) for t in ev["targets"]) or bool(need_hit & UTILITY_NEEDS)
        if not mentioned:
            return out(TARGETED, f"only for {ev['targets']}, which the query does not mention", ev=ev,
                       topic_hit=topic_hit)

    sat = ev["core_sat"]
    fit = audience_fit(spec, prof)
    # Being an adult says too little to count as evidence, but "ITI student" is also extracted as an adult
    studying = prof["age"] is None and "student" in prof["groups"]
    stage_hit = fit.stage_fit and (prof["stage"] != "adult" or studying)
    if fit.demographic_fit is False:
        return out(AUDIENCE, "meant for another gender", ev=ev, topic_hit=topic_hit, stage_hit=stage_hit)
    if not (ctx.topics or ctx.needs) and _for_working_life(scheme, spec, fit, prof):
        return out(AUDIENCE, "for people in working life, and the user is a student", ev=ev)
    # An adult scheme with further conditions fits an adult who told us nothing else
    adult_fit = fit.stage_fit and not fit.open_to_all and not (prof["groups"] or prof["categories"] or ctx.topics)
    if not (sat or stage_hit or topic_hit or mentioned or for_condition or adult_fit):
        return out(AUDIENCE, "open to all, but not about anything the user asked for" if fit.open_to_all else
                   "no core criterion confirmed, not aimed at the life stage, no topic match", ev=ev)
    if ctx.specific:
        allowed = 0
    elif ctx.facts:
        allowed = sat + stage_hit + topic_hit + mentioned
    else:
        allowed = len(ev["core_unknown"])      # only a topic: any kind of person may be asking
    if len(ev["core_unknown"]) > allowed:
        return out(CORE_UNKNOWN, f"unknown core criteria {ev['core_unknown']}; {allowed} allowed in {ctx.mode} mode",
                   ev=ev, topic_hit=topic_hit, stage_hit=stage_hit)

    if sat and not ev["core_unknown"]:
        tier = BUILT_FOR_YOU
    elif fit.open_to_all:
        tier = OPEN_TO_ALL
    else:
        tier = LIKELY_RELEVANT
    conf = confidence(ev, stage_hit)
    return Decision(scheme, True, INCLUDED, f"passed every gate: {TIER_NAMES[tier]}, confidence {conf}", ev=ev,
                    rank=rank, conf=conf, tier=tier, featured=bool(rules.get("featured")), topic_hit=topic_hit,
                    stage_hit=stage_hit)


def limit_families(ranked, state):
    """Keeps one scheme's state and yearly versions from filling the list. ranked: included decisions, best first.
    State unknown: at most VERSIONS_SHOWN per family, national and featured versions first; the first one shown
    carries the number left out. State known: evaluate() has already removed schemes scoped to other states, so
    only versions whose name alone says they belong elsewhere are left to drop."""
    families = {}
    for d in ranked:
        families.setdefault(family_key(d.scheme.name), []).append(d)
    for family in families.values():
        if len(family) < 2:
            continue
        free = [d for d in family if not d.pinned]          # a version asked for by name always stays
        if state:
            drop = [d for d in free if (named := _states_in(d.scheme.name)) and state not in named]
        else:
            free.sort(key=lambda d: (bool(scheme_state_scope(d.scheme)), not d.featured))    # stable: then by position
            drop = free[max(0, VERSIONS_SHOWN - (len(family) - len(free))):]
        for d in drop:
            d.included, d.gate, d.reason = False, FAMILY, f"another version of '{family[0].scheme.name}' is shown"
        shown = [d for d in family if d.included]
        if shown and not state:
            shown[0].other_versions = len(drop)
    return [d for d in ranked if d.included]


@dataclass(frozen=True)
class Understanding:
    profile: dict
    named: list             # codes of schemes the query names
    needs_details: bool


def understand_query(schemes, query, language):
    """What the query says, shared by search, /understand and /refine so they cannot disagree."""
    from app.services.intent import needs_details_pure
    from app.services.name_match import find_name_matches
    from app.services.query_understanding import extract_profile_from_query

    profile = apply_query_hints(extract_profile_from_query(query), query)
    named = find_name_matches(schemes, query, language)
    return Understanding(profile, named, needs_details_pure(query, has_audience(normalize_profile(profile)), bool(named)))


def run_search(db, query, language):
    from app.services.search_service import rank_schemes

    settings = Settings.from_env()
    schemes = published_schemes(db)
    u = understand_query(schemes, query, language)
    if u.needs_details:
        return SearchRun(profile=u.profile, needs_details=True)

    rank_of = {r["scheme"].scheme_code: i for i, r in enumerate(rank_schemes(schemes, query))}
    ctx = build_context(query, normalize_profile(u.profile), len(schemes), settings)
    by_code = {s.scheme_code: s for s in schemes}
    decisions = {c: decide_named(by_code[c], ctx) for c in u.named}
    for s in schemes:
        if s.scheme_code not in decisions:
            decisions[s.scheme_code] = decide(s, ctx, rank_of[s.scheme_code])
    ranked = sorted((d for d in decisions.values() if d.included), key=lambda d: d.sort_key)
    ranked = limit_families(ranked, ctx.prof["state"])
    return SearchRun(profile=u.profile, needs_details=False, ctx=ctx, decisions=decisions, ranked=ranked,
                     final=ranked[:settings.max_results])
