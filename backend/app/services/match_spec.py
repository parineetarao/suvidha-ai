"""
Deterministic eligibility matching. Each scheme has a structured match_spec (extracted by
scripts/extract_match_specs.py and scripts/tag_schemes.py, stored in eligibility_rules["match_spec"]).
At search time a profile is compared against it in plain code, so results are consistent and
language-independent.
"""
import re
from typing import NamedTuple

from app.services.candidate_filter import canonical_state
from app.services.vocab import (AGE_BANDS, CATEGORIES, CONDITION_LABELS, CONDITION_OF_GROUP, CONDITIONS, DEGREE_FIELDS,
                                FIELDS, FLAG_LABELS, FLAGS, GENDERS, GROUP_LABELS, GROUP_OF_CONDITION,
                                GROUP_OF_OCCUPATION, HOUSEHOLD_NEEDS, IMPLIED_LEVELS, LEVEL_AGES, LEVELS,
                                MINORITY_RELIGIONS, OCCUPATION_GROUPS, RELIGIONS, SPECIAL_GROUPS, STAGE_WINDOWS,
                                STRICT_GROUPS, TARGETED_FLAGS, TOPICS, age_band)

_OCC_KEYWORDS = [
    ("teacher_faculty", r"professor|lecturer|teacher|faculty|academic"),
    ("farmer", r"farm|kisan|agricultur|cultivat"),
    ("engineer_scientist", r"engineer|scientist|researcher"),
    ("health_worker", r"doctor|nurse|\basha\b|anganwadi|health"),
    ("construction_worker", r"construction|mason"),
    ("fisherman", r"fisher"),
    ("artisan_craftsperson", r"artisan|weaver|potter|craft|carpenter|blacksmith"),
    ("student", r"student|pupil"),
    ("unemployed", r"unemployed|jobless"),
    ("homemaker", r"homemaker|housewife"),
    ("entrepreneur", r"entrepreneur|business"),
    ("self_employed", r"self.?employed|shopkeeper|vendor|hawker"),
    ("ex_serviceman", r"ex.?serviceman|veteran|soldier|army"),
    ("government_employee", r"government employee|civil servant|clerk|officer"),
    ("unorganised_worker", r"labou?r|worker|driver|helper"),
]


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _int(v, lo=0, hi=10**9):
    if v is None or isinstance(v, bool):
        return None
    try:
        n = int(float(str(v).replace(",", "")))
    except (TypeError, ValueError):
        return None
    return n if lo <= n <= hi else None


def _known(values, allowed):
    """The strings of an LLM-written list (or single string) that are in the vocabulary."""
    values = [values] if isinstance(values, str) else values if isinstance(values, list) else []
    return list(dict.fromkeys(v.strip() for v in values if isinstance(v, str) and v.strip() in allowed))


def normalize_profile(p):
    """Turns the LLM-extracted profile into facts the matcher can compare. None/empty = unknown."""
    p = p or {}
    cats_raw = [c for c in (p.get("categories") or []) if isinstance(c, str)]
    age = _num(p.get("age"))
    dp = _num(p.get("disability_percentage"))
    gender = "transgender" if p.get("gender") == "other" else p.get("gender")   # the API and the UI say "other"
    gender = gender if gender in GENDERS else None
    bpl = True if (p.get("is_bpl") is True or "BPL" in cats_raw) else p.get("is_bpl")
    groups = set()
    og = p.get("occupation_group")
    if og in OCCUPATION_GROUPS and og != "other":
        groups.add(og)
    occ = p.get("occupation")
    if gender is None and isinstance(occ, str) and re.search(r"housewife|house wife|गृहिणी", occ, re.I):
        gender = "female"      # the word itself implies it; the extractor sometimes leaves gender empty
    if gender is None and p.get("is_widow") is True:
        gender = "female"
    if not groups and isinstance(occ, str):
        for grp, pat in _OCC_KEYWORDS:
            if re.search(pat, occ, re.I):
                groups.add(grp)
                break
    if p.get("is_student") is True:
        groups.add("student")
    if p.get("is_farmer") is True:
        groups.add("farmer")
    not_groups = set()
    if p.get("is_student") is False:
        not_groups.add("student")
    if p.get("is_farmer") is False:
        not_groups.add("farmer")
    stage = p.get("life_stage") if p.get("life_stage") in AGE_BANDS else None
    if age is not None:
        stage = age_band(age)

    field = p.get("field_of_study") if p.get("field_of_study") in FIELDS else None
    level = p.get("education_level") if p.get("education_level") in LEVELS else None
    levels = set()
    if level:
        levels = {level}
    elif field in DEGREE_FIELDS:
        levels = {"diploma_iti", "undergraduate", "postgraduate", "doctoral"}
        if age is not None:
            if age < 21:
                levels.discard("postgraduate")
            if age < 24:
                levels.discard("doctoral")
    elif field == "vocational":
        levels = {"diploma_iti"}

    # What a child or young person most likely is, as long as they did not say otherwise
    implied_groups, implied_levels = set(), set()
    if stage in ("child", "young") and not groups - {"student"}:
        if not groups and "student" not in not_groups:
            implied_groups = {"student"}
        if not levels:
            implied_levels = (IMPLIED_LEVELS[stage] if age is None
                              else {lv for lv, (lo, hi) in LEVEL_AGES.items() if lo <= age <= hi})

    if p.get("wants_business") is True:
        implied_groups.add("entrepreneur")

    categories = {c for c in cats_raw if c in CATEGORIES}
    if "PVTG" in categories:
        categories.add("ST")                   # every PVTG is a scheduled tribe
    special = set(_known(p.get("special_groups"), SPECIAL_GROUPS))
    special |= {GROUP_OF_OCCUPATION[g] for g in groups if g in GROUP_OF_OCCUPATION}
    conditions = set(_known(p.get("conditions"), CONDITIONS))
    conditions |= {CONDITION_OF_GROUP[g] for g in special if g in CONDITION_OF_GROUP}
    special |= {GROUP_OF_CONDITION[c] for c in conditions if c in GROUP_OF_CONDITION}
    religion = p.get("religion") if p.get("religion") in RELIGIONS else None
    if religion in MINORITY_RELIGIONS or "Minority" in categories or "minority_religion" in special:
        categories.add("Minority")
        special.add("minority_religion")
    if p.get("is_widow") is True or "single_mother" in special:
        special.add("single_woman")

    return {
        "age": age,
        "stage": stage,
        "state": canonical_state(p.get("state")),
        "gender": gender,
        "income": _num(p.get("income_annual_inr")),
        "categories": categories,
        "religion": religion,
        "special_groups": special,
        "conditions": conditions,
        "flags": {
            "widow": p.get("is_widow") if isinstance(p.get("is_widow"), bool) else None,
            "disabled": True if ((dp and dp > 0) or p.get("is_disabled") is True) else None,
            "bpl": bpl if isinstance(bpl, bool) else None,
            "senior_citizen": (age >= 60) if age is not None else (True if stage == "senior" else None),
            "transgender": None if gender is None else gender == "transgender",
        },
        "groups": groups,
        "not_groups": not_groups,
        "implied_groups": implied_groups,
        "field": field,
        "levels": levels,
        "implied_levels": implied_levels,
        "topics": set(_known(p.get("topics"), TOPICS)),
        "household_needs": set(_known(p.get("household_needs"), HOUSEHOLD_NEEDS)),
    }


def has_facts(prof):
    """True if the user gave at least one personal fact (negations like 'not a farmer' don't count)."""
    return bool(
        prof["age"] is not None or prof["state"] or prof["gender"] or prof["income"] is not None
        or prof["categories"] or prof["groups"] or prof["stage"] or prof["field"] or prof["levels"]
        or prof["special_groups"] or prof["conditions"]
        or any(v is not None for v in prof["flags"].values())
    )


def has_audience(prof):
    """True if we can tell who the schemes are for or what they should be about. A place, an income or the
    extractor's guess "adult" alone fit almost every scheme, so they are not enough to search with."""
    return bool(
        prof["age"] is not None or prof["stage"] not in (None, "adult") or prof["gender"]
        or prof["groups"] or prof["implied_groups"] or prof["field"] or prof["levels"]
        or prof["categories"] or prof["special_groups"] or prof["conditions"]
        or any(v is True for v in prof["flags"].values())
        or prof["topics"] or prof["household_needs"]
    )


def is_specific(prof):
    """The rule for specific mode. A query is specific when it says all of:
      1. where:   the state (most schemes belong to one),
      2. how old: the age, or the level of study, which fixes the age closely enough,
      3. who:     at least two independent facts out of gender, work or being a student, course, caste category,
                  income or BPL status, and a special status (widow, disability, illness, special group).
    Then what a scheme asks and the user left out is probably not true of them, so decide() accepts no unconfirmed
    core criterion. With less than that, silence means nothing, and the query is vague.
    One statement counts once: "widow" also gives the gender, "fisherman" also gives the fisher group."""
    widow = prof["flags"]["widow"] is True
    implied = {GROUP_OF_OCCUPATION.get(g) for g in prof["groups"]} | {"minority_religion"}
    if widow:
        implied.add("single_woman")
    who = [
        prof["gender"] and not widow,
        prof["groups"],
        prof["field"] or (prof["levels"] and prof["age"] is not None),     # without an age, the level stands for it
        prof["categories"],
        prof["income"] is not None or prof["flags"]["bpl"] is True,
        widow or prof["flags"]["disabled"] is True or prof["conditions"] or prof["special_groups"] - implied,
    ]
    return bool(prof["state"] and (prof["age"] is not None or prof["levels"]) and sum(map(bool, who)) >= 2)


def normalize_spec(raw):
    """Validates an LLM-extracted spec against the fixed vocabulary; drops anything else."""
    raw = raw if isinstance(raw, dict) else {}

    def lst(key, allowed=None):
        vals = raw.get(key) or []
        if isinstance(vals, str):
            vals = [vals]
        out = []
        for v in vals if isinstance(vals, list) else []:
            if isinstance(v, str):
                v = v.strip()
                if v and (allowed is None or v in allowed) and v not in out:
                    out.append(v)
        return out

    return {
        "v": 1,
        "institutional": raw.get("institutional") is True,
        "states": [canonical_state(s) for s in lst("states") if canonical_state(s)],
        "gender": raw.get("gender") if raw.get("gender") in ("male", "female") else None,
        "age_min": _int(raw.get("age_min"), 0, 120),
        "age_max": _int(raw.get("age_max"), 0, 120),
        "income_max": _int(raw.get("income_max"), 1, 10**9),
        "categories_any": lst("categories_any", CATEGORIES),
        "flags_all": lst("flags_all", FLAGS),
        "occupations_any": [o for o in lst("occupations_any", OCCUPATION_GROUPS) if o != "other"],
        "other_conditions": [o[:140] for o in lst("other_conditions")][:4],
    }


TAG_KEYS = ("topics", "levels", "fields", "special_groups", "conditions", "household_needs", "target_gender")


def clean_tags(raw):
    """Validates the tags produced by scripts/tag_schemes.py (all of TAG_KEYS)."""
    raw = raw if isinstance(raw, dict) else {}
    tags = {"topics": _known(raw.get("topics"), TOPICS)[:4], "levels": _known(raw.get("levels"), LEVELS),
            "fields": _known(raw.get("fields"), FIELDS)[:4],
            "special_groups": _known(raw.get("special_groups"), SPECIAL_GROUPS),
            "conditions": _known(raw.get("conditions"), CONDITIONS),
            "household_needs": _known(raw.get("household_needs"), HOUSEHOLD_NEEDS)}
    tags["target_gender"] = raw.get("target_gender") if raw.get("target_gender") in GENDERS else None
    return tags


def has_basis(spec):
    """True if we hold at least one real eligibility fact about this scheme."""
    if not isinstance(spec, dict):
        return False
    if spec.get("institutional"):
        return True
    for key in ("states", "categories_any", "flags_all", "occupations_any", "special_groups", "conditions"):
        if spec.get(key):
            return True
    for key in ("gender", "target_gender", "age_min", "age_max", "income_max"):
        if spec.get(key) is not None:
            return True
    return any(isinstance(o, str) and "not stated" not in o.lower()
               for o in (spec.get("other_conditions") or []))


_MAY_STUDY = {"student", "unemployed", "homemaker"}


class _Check(NamedTuple):
    """One restriction on who the scheme is for, compared with the profile."""
    met: bool | None            # None = the user did not say
    label: str                  # what we would need to know
    matched: str = ""
    violation: str = ""
    targets: tuple = ()         # special beneficiary classes (groups, conditions, flags) it is restricted to


def target_gender(spec):
    if "transgender" in (spec.get("flags_all") or []):
        return "transgender"
    return spec.get("gender") or spec.get("target_gender")


def _demographic_checks(spec, prof):
    """gender, category, flags, special groups and conditions: every restriction except work, study and age."""
    gender = target_gender(spec)
    if gender in ("male", "female"):
        # A transgender person may hold documents in either gender, so this stays open; audience_fit decides.
        met = prof["gender"] == gender if prof["gender"] in ("male", "female") else None
        yield _Check(met, "gender", f"gender ({gender})", f"only for {gender} applicants")

    cats = spec.get("categories_any") or []
    if cats:
        common = prof["categories"] & set(cats)
        met = bool(common) if prof["categories"] else None
        if met is None and prof["religion"] and set(cats) == {"Minority"}:
            met = False                        # they named a religion that is not a minority
        yield _Check(met, "caste category", "category (" + "/".join(sorted(common)) + ")",
                     "restricted to " + "/".join(cats))

    flags = list(spec.get("flags_all") or [])
    if gender == "transgender" and "transgender" not in flags:
        flags.append("transgender")
    for flag in flags:
        label = FLAG_LABELS[flag]
        yield _Check(prof["flags"].get(flag), label, label, f"requires {label}",
                     (flag,) if flag in TARGETED_FLAGS else ())

    # Any one of the listed groups is enough. Not being in one is never certain, so it is unknown, not a violation.
    groups = [g for g in spec.get("special_groups") or [] if not (g == "minority_religion" and "Minority" in cats)]
    occupations = spec.get("occupations_any") or []
    if not groups and all(o in GROUP_OF_OCCUPATION for o in occupations):
        groups = [GROUP_OF_OCCUPATION[o] for o in occupations]       # only for fishermen = only for that group
    if groups:
        common = [g for g in groups if g in prof["special_groups"]]
        yield _Check(True if common else None, " or ".join(GROUP_LABELS[g] for g in groups),
                     ", ".join(GROUP_LABELS[g] for g in common), targets=tuple(groups))
    conditions = spec.get("conditions") or []
    if conditions and not any(g in CONDITION_OF_GROUP for g in groups):      # else the groups already say it
        common = [c for c in conditions if c in prof["conditions"]]
        yield _Check(True if common else None, " or ".join(CONDITION_LABELS[c] for c in conditions),
                     ", ".join(CONDITION_LABELS[c] for c in common), targets=tuple(conditions))


def evaluate(spec, prof, scope=frozenset()):
    """Compares one scheme spec with one normalized profile.
    targeted_unknown: the scheme is restricted to a special class (listed in targets) the user did not mention.
    scope: states the scheme is limited to (from ministry/reviewed rules); overrides spec states."""
    ev = {"excluded": False, "violations": [], "core_unknown": [], "sec_unknown": [],
          "core_sat": 0, "sec_sat": 0, "matched": [], "targeted_unknown": False, "targets": [],
          "group_labels": [],       # the core_unknown entries that are special groups or conditions
          "other": list(spec.get("other_conditions") or [])}

    def violate(msg):
        ev["excluded"] = True
        ev["violations"].append(msg)

    if spec.get("institutional"):
        violate("for institutions, not individuals")
        return ev

    # ---- core: who the scheme is FOR. Unknown here lowers confidence a lot. ----
    wanted = set(spec.get("occupations_any") or [])
    own = prof["groups"] & wanted
    family_met = family_unknown = False         # an occupation restriction the special group already answers
    for c in _demographic_checks(spec, prof):
        family = {o for o in wanted if GROUP_OF_OCCUPATION.get(o) in c.targets}
        if c.met:
            family = {o for o in family if GROUP_OF_OCCUPATION[o] in prof["special_groups"]}
            family_met = family_met or bool(family)
            if not (own and family):            # a fisherman matching a fisher scheme is one match, not two
                ev["core_sat"] += 1
                ev["matched"].append(c.matched)
        elif c.met is False:
            violate(c.violation)
        else:
            ev["core_unknown"].append(c.label)
            if c.targets:
                ev["targeted_unknown"] = True
                ev["targets"] += c.targets
                if not set(c.targets) <= TARGETED_FLAGS:
                    ev["group_labels"].append(c.label)
                family_unknown = family_unknown or bool(family)

    if wanted:
        label = "/".join(sorted(wanted)).replace("_", " ")
        if own:
            ev["core_sat"] += 1
            ev["matched"].append("occupation (" + "/".join(sorted(own)).replace("_", " ") + ")")
        elif family_met:
            pass
        elif (prof["groups"] and wanted <= STRICT_GROUPS) or (not prof["groups"] and wanted <= prof["not_groups"]):
            violate(f"for {label} only")
        elif wanted & prof["implied_groups"]:
            ev["sec_unknown"].append("occupation")      # likely true for this life stage, still to be confirmed
        elif not family_unknown:
            ev["core_unknown"].append("occupation")

    # ---- study field and education level: a strong match when they fit, a hard no when they conflict ----
    sfields = spec.get("fields") or []
    if sfields:
        if prof.get("field"):
            if prof["field"] in sfields:
                ev["core_sat"] += 1
                ev["matched"].append(f"field of study ({prof['field']})")
            else:
                violate("only for " + "/".join(sfields) + " courses")
        else:
            ev["sec_unknown"].append("field of study")

    slevels = spec.get("levels") or []
    if slevels:
        if prof.get("levels"):
            if prof["levels"] & set(slevels):
                ev["core_sat"] += 1
                ev["matched"].append("education level")
            else:
                violate("only for " + "/".join(slevels).replace("_", " ") + " students")
        elif prof["groups"] - _MAY_STUDY and not own:
            violate("only for students")        # someone who described a working life and no studies
        elif prof["implied_levels"] and not prof["implied_levels"] & set(slevels):
            violate("only for " + "/".join(slevels).replace("_", " ") + " students")
        else:
            ev["sec_unknown"].append("education level")

    # ---- age: a life-stage bound (children / seniors) defines the audience, so it counts as core ----
    lo, hi = spec.get("age_min"), spec.get("age_max")
    if lo is not None or hi is not None:
        narrow = (hi is not None and hi < 25) or (lo is not None and lo >= 50)
        bucket = STAGE_WINDOWS.get(prof.get("stage"))
        if prof["age"] is not None:
            if lo is not None and prof["age"] < lo:
                violate(f"minimum age {lo}")
            elif hi is not None and prof["age"] > hi:
                violate(f"maximum age {hi}")
            else:
                ev["core_sat" if narrow else "sec_sat"] += 1
                ev["matched"].append("age range" if narrow else "age")
        elif bucket and ((hi is not None and bucket[0] > hi) or (lo is not None and bucket[1] < lo)):
            violate("age range does not fit your life stage")
        elif bucket and (lo is None or bucket[0] >= lo) and (hi is None or bucket[1] <= hi):
            ev["core_sat" if narrow else "sec_sat"] += 1
            ev["matched"].append("age range" if narrow else "age group")
        elif prof.get("stage") == "senior" and hi is None and lo is not None and 60 < lo <= 70:
            ev["core_sat"] += 1
            ev["matched"].append("age range")
            ev["other"].append(f"minimum age {lo}")      # a senior may still be under the 65+ cut-off
        else:
            # For someone who said "girl" or "boy", a scheme for the young probably fits and one for adults may not.
            if prof.get("stage") in ("child", "young"):
                narrow = not (hi is not None and hi < 25) and lo is not None and lo >= 18
            ev["core_unknown" if narrow else "sec_unknown"].append("age")

    # ---- secondary: limits. Unknown here lowers confidence a little. ----
    states = set(scope) if scope else set(spec.get("states") or [])
    if states:
        if prof["state"]:
            if prof["state"] in states:
                ev["sec_sat"] += 1
                ev["matched"].append(f"state ({prof['state']})")
            else:
                violate("limited to " + "/".join(sorted(states)))
        else:
            ev["sec_unknown"].append("state of residence")

    inc = spec.get("income_max")
    if inc:
        if prof["income"] is None:
            ev["sec_unknown"].append("annual income")
        elif prof["income"] > inc:
            violate(f"income limit {inc}")
        else:
            ev["sec_sat"] += 1
            ev["matched"].append("income")
    return ev


# Conditions that nearly everyone meets or can arrange, so they do not narrow the audience
_FORMALITY = re.compile(r"citizen|indian national|national of india|resident|bank account|post office ac|auto-debit"
                        r"|aadhaar|legal guardian", re.I)


class AudienceFit(NamedTuple):
    demographic_fit: bool | None    # every gender/category/flag/group/condition restriction: met, unknown or not met
    stage_fit: bool                 # aimed at the user's life stage, even if they gave no further detail
    open_to_all: bool               # no restriction on who can apply, beyond adult age, state and formalities


def _stage_fit(spec, prof):
    stage, age = prof["stage"], prof["age"]
    lo, hi = spec.get("age_min"), spec.get("age_max")
    occ, levels = spec.get("occupations_any") or [], set(spec.get("levels") or [])
    if stage is None or (age is not None and ((lo is not None and age < lo) or (hi is not None and age > hi))):
        return False
    college = age is None and bool(prof["levels"]) and not prof["levels"] & {"primary", "secondary"}
    if stage == "adult" and age is None and "student" in prof["groups"]:
        stage = "young"                 # "I am a BA student" is usually extracted as an adult
    if stage in ("child", "young"):
        likely = prof["levels"] or prof["implied_levels"]
        if "student" in occ or (levels and not occ):
            student = "student" in prof["groups"] | prof["implied_groups"]
            return student and (not levels or not likely or bool(levels & likely))
        youth_limit = 35 if college or (age is not None and age >= 18) else 25      # a "boy" may be 10
        return hi is not None and hi <= youth_limit
    if stage == "senior":
        return "senior_citizen" in (spec.get("flags_all") or []) or (lo is not None and lo >= 55)
    return lo is not None and 18 <= lo < 50 and not levels and (not occ or bool(set(occ) & prof["groups"]))


def audience_fit(spec, prof):
    """Is this scheme meant for someone like this user? Covers what they implied, not only what they stated."""
    checks = list(_demographic_checks(spec, prof))
    gender = target_gender(spec)
    if any(c.met is False for c in checks) or (prof["gender"] == "transgender" and gender in ("male", "female")):
        demographic = False
    else:
        demographic = None if any(c.met is None for c in checks) else True
    lo, hi = spec.get("age_min"), spec.get("age_max")
    restricted = (checks or spec.get("institutional") or spec.get("occupations_any") or spec.get("levels")
                  or spec.get("fields") or spec.get("income_max")
                  or (hi is not None and hi < 25) or (lo is not None and lo >= 50)
                  or any(not _FORMALITY.search(o) for o in spec.get("other_conditions") or []))
    return AudienceFit(demographic, _stage_fit(spec, prof), not restricted)


MIN_SHOWN = 10      # a result that passed every gate is never presented as "0%"


def confidence(ev, stage_hit=False):
    """MIN_SHOWN-100, from confirmed and unconfirmed facts only; closeness to the query's wording is a later
    tie-breaker. stage_hit: the scheme is aimed at the user's life stage, which is evidence but not a confirmed fact."""
    s = 40 + (10 if stage_hit else 0)
    s += 15 * min(ev["core_sat"], 2) + 5 * min(ev["sec_sat"], 3)
    s -= (22 * min(len(ev["core_unknown"]), 2) + 5 * min(len(ev["sec_unknown"]), 3)
          + 3 * min(len(ev["other"]), 3))
    if ev["other"]:
        s = min(s, 92)         # unverified extra conditions: never present as certain
    return max(MIN_SHOWN, min(100, s))


def status_of(ev):
    if ev["core_unknown"] or ev["sec_unknown"] or ev["other"]:
        return "check_eligibility"
    return "likely_match" if (ev["core_sat"] + ev["sec_sat"]) > 0 else "check_eligibility"


def explain_parts(ev):
    """(what matched, what is still needed) as short phrases, so each can be translated separately."""
    matched = list(dict.fromkeys(ev["matched"]))
    unknown = list(dict.fromkeys(ev["core_unknown"] + ev["sec_unknown"]))
    return matched, unknown


def explain_en(ev):
    parts = []
    matched, unknown = explain_parts(ev)
    if matched:
        parts.append("Matches your details: " + ", ".join(matched) + ".")
    if unknown:
        parts.append("To confirm eligibility we need: " + ", ".join(unknown) + ".")
    if ev["other"]:
        parts.append("Also check: " + "; ".join(ev["other"]) + ".")
    return " ".join(parts) or "No eligibility details are available; please check the official scheme page."