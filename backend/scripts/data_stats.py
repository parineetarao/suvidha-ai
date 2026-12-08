"""
Read-only statistics about the structured scheme data that search depends on.

  python -m scripts.data_stats
"""
import re
import sys
from collections import Counter

import app.db.base  # noqa: F401
from app.db.session import SessionLocal
from app.models.scheme import Scheme
from app.services.match_spec import has_basis, target_gender
from app.services.vocab import (CONDITIONS, FIELDS, GENDERS, HOUSEHOLD_NEEDS, LEVELS, SPECIAL_GROUPS, TAGS_VERSION,
                                TOPICS)

PRESENCE = [
    ("gender", lambda m: m.get("gender")),
    ("age bounds", lambda m: m.get("age_min") is not None or m.get("age_max") is not None),
    ("states", lambda m: m.get("states")),
    ("categories_any", lambda m: m.get("categories_any")),
    ("flags_all", lambda m: m.get("flags_all")),
    ("occupations_any", lambda m: m.get("occupations_any")),
    ("other_conditions", lambda m: m.get("other_conditions")),
    ("income_max", lambda m: m.get("income_max")),
    ("institutional", lambda m: m.get("institutional")),
]
# word in the scheme name -> what its spec should then contain
NAME_RULES = [
    ("gender=female", r"\b(?:girl|wom[ae]n|mahila|ladki|kanya|beti)", lambda m: target_gender(m) == "female"),
    ("flag widow", r"\bwidow", lambda m: "widow" in (m.get("flags_all") or [])),
    ("flag senior_citizen or age_min>=55", r"\bsenior",
     lambda m: "senior_citizen" in (m.get("flags_all") or []) or (m.get("age_min") or 0) >= 55),
    ("flag disabled", r"\b(?:disab|divyang)", lambda m: "disabled" in (m.get("flags_all") or [])),
    ("occupation student", r"\bstudent", lambda m: "student" in (m.get("occupations_any") or [])),
    ("topic scholarship", r"\bscholarship", lambda m: "scholarship" in (m.get("topics") or [])),
    ("topic internship", r"\binternship", lambda m: "internship" in (m.get("topics") or [])),
]


def spec_of(s):
    return (s.eligibility_rules or {}).get("match_spec") or {}


def name_mismatches(schemes):
    """{expected fact: [schemes whose name implies it but whose spec lacks it]}"""
    return {label: [s for s in schemes if re.search(pat, s.name or "", re.I) and not ok(spec_of(s))]
            for label, pat, ok in NAME_RULES}


def print_counts(title, counter, vocab):
    print(f"\n{title}")
    for k in sorted(vocab, key=lambda k: -counter[k]):
        print(f"  {k:27} {counter[k]}")


def report(schemes):
    n = len(schemes)
    specs = [spec_of(s) for s in schemes]

    def line(label, count):
        print(f"{label:22} {count:4d}  {100 * count / max(n, 1):5.1f}%")

    print(f"published schemes: {n}")
    line("match_spec", sum(bool(m) for m in specs))
    line("usable eligibility", sum(has_basis(m) for m in specs))
    line(f"tags_v={TAGS_VERSION}", sum(m.get("tags_v") == TAGS_VERSION for m in specs))
    for label, has in PRESENCE:
        line(label, sum(bool(has(m)) for m in specs))
    line("no eligibility_text", sum(not (s.eligibility_text or "").strip() for s in schemes))
    print_counts("target gender", Counter(target_gender(m) for m in specs), GENDERS)
    for key, vocab in (("topics", TOPICS), ("levels", LEVELS), ("fields", FIELDS), ("special_groups", SPECIAL_GROUPS),
                       ("conditions", CONDITIONS), ("household_needs", HOUSEHOLD_NEEDS)):
        print_counts(key, Counter(v for m in specs for v in m.get(key) or []), vocab)
        print(f"  {'(none)':27} {sum(not m.get(key) for m in specs)}")

    conditions = Counter(" ".join(o.lower().split()).rstrip(".") for m in specs for o in m.get("other_conditions") or [])
    print(f"\n40 most frequent other_conditions ({len(conditions)} distinct)")
    for text, c in conditions.most_common(40):
        print(f"  {c:3d}  {text}")

    print("\nname suggests a fact the spec lacks")
    for label, rows in name_mismatches(schemes).items():
        print(f"  {label}: {len(rows)}")
        for s in rows:
            print(f"    {s.scheme_code:24} {s.name[:95]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    db = SessionLocal()
    try:
        report(db.query(Scheme).filter(Scheme.is_published.is_(True)).order_by(Scheme.scheme_code).all())
    finally:
        db.rollback()
        db.close()
