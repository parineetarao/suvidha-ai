"""
Prints how the application-preparation archetypes are spread over the published schemes.
    python -m scripts.archetype_stats            the table
    python -m scripts.archetype_stats --generic  also lists the schemes that fell back to "generic"
"""
import collections
import sys

import app.db.base  # noqa: F401
from sqlalchemy import select

from app.api.v1.scheme_kit import classify_doc
from app.db.session import SessionLocal
from app.models.scheme import Scheme
from app.services.apply_archetypes import ARCHETYPES, GENERIC, select_archetypes


def distribution(schemes):
    first, anywhere, generic = collections.Counter(), collections.Counter(), []
    for s in schemes:
        spec = (s.eligibility_rules or {}).get("match_spec") or {}
        picked = select_archetypes(spec, [classify_doc(str(d)) for d in s.documents_required or []], s.name)
        first[picked[0]] += 1
        anywhere.update(picked)
        if picked == [GENERIC]:
            generic.append(s)
    return first, anywhere, generic


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with SessionLocal() as db:
        rows = db.scalars(select(Scheme).where(Scheme.is_published.is_(True)).order_by(Scheme.scheme_code)).all()
        first, anywhere, generic = distribution(rows)
        total = len(rows)
        print(f"{total} published schemes\n")
        print(f"| {'Archetype':18} | First | Any | Share (first) |")
        print("|---|---|---|---|")
        for a in sorted(ARCHETYPES, key=lambda a: -first[a]):
            print(f"| {a:18} | {first[a]:5d} | {anywhere[a]:3d} | {100 * first[a] / total:5.1f}% |")
        print(f"\ngeneric: {len(generic)} of {total} = {100 * len(generic) / total:.1f}%")
        if "--generic" in sys.argv:
            for s in generic:
                spec = (s.eligibility_rules or {}).get("match_spec") or {}
                print(f"  {s.scheme_code:22} {s.name[:70]:70} topics={spec.get('topics')} occ={spec.get('occupations_any')}")
