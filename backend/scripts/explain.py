"""
Why did (or didn't) smart search return a scheme? Runs the same code as the API; writes nothing to the database.

  python -m scripts.explain "I am a girl looking for internships" tnsfdcis ncessis
  python -m scripts.explain --lang hi "मैं एक किसान हूँ" pmkisan
  python -m scripts.explain "I am a girl"                  # no codes: only the gate summary
"""
import argparse
import json
import logging
import os
import sys
from collections import Counter

os.environ["SMART_SEARCH_CACHE"] = "0"  # always show what the current code returns

import app.db.base  # noqa: F401,E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.scheme import Scheme  # noqa: E402
from app.services.candidate_filter import scheme_state_scope  # noqa: E402
from app.services.embedding_service import embedding_service  # noqa: E402
from app.services.match_spec import normalize_profile  # noqa: E402
from app.services.query_understanding import has_cached_profile  # noqa: E402
from app.services.search_decision import run_search  # noqa: E402


def compact(d):
    """Drops empty values and turns sets into lists, so only what matters is printed."""
    out = {}
    for k, v in d.items():
        v = compact(v) if isinstance(v, dict) else sorted(v) if isinstance(v, (set, frozenset)) else v
        if v not in (None, "", [], {}):
            out[k] = v
    return out


def show(title, value):
    print(f"{title}: {json.dumps(value, ensure_ascii=False, default=str)}")


def explain_scheme(run, s):
    d = run.decisions[s.scheme_code]
    positions = {x.scheme.scheme_code: i for i, x in enumerate(run.ranked, 1)}
    rules = s.eligibility_rules or {}
    print(f"\n=== {s.scheme_code} | {s.name}")
    show("match_spec", compact(rules.get("match_spec") or {}))
    show("state scope", sorted(scheme_state_scope(s)) or "nationwide or unknown")
    show("evaluate", d.ev if d.ev is not None else "not reached: an earlier gate decided")
    print(f"semantic rank: {d.rank} of {run.ctx.n_ranked} | topic hit: {d.topic_hit} | plausible: {d.plausible} "
          f"| featured: {bool(rules.get('featured'))}")
    if d.included:
        pos = positions[s.scheme_code]
        cut = "" if pos <= len(run.final) else " - CUT by SMART_SEARCH_MAX, not returned"
        print(f"INCLUDED by gate '{d.gate}': {d.reason}\nposition {pos} of {len(run.ranked)}{cut} "
              f"(sort key {d.key}, confidence {d.conf})")
    else:
        print(f"LEFT OUT by gate '{d.gate}': {d.reason}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("codes", nargs="*")
    ap.add_argument("--lang", default="en")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    logging.disable(logging.INFO)

    embedding_service.load()
    db = SessionLocal()
    try:
        run = run_search(db, args.query, args.lang)
        if not has_cached_profile(args.query):
            print("WARNING: no profile could be extracted (LLM unavailable?); the results below use an empty one")
        show("profile", compact(run.profile))
        show("normalized", compact(normalize_profile(run.profile)))
        if run.needs_details:
            print("needs_details: nothing to search for in this message, so the API returns no schemes")
            return
        print(f"facts: {run.ctx.n_facts} | specific: {run.ctx.specific} | topics after expansion: "
              f"{sorted(run.ctx.topics)}")
        show("gates", dict(Counter(d.gate for d in run.decisions.values()).most_common()))
        print(f"returned: {len(run.final)}")
        for code in args.codes:
            if code in run.decisions:
                explain_scheme(run, run.decisions[code].scheme)
            else:
                known = db.query(Scheme.id).filter(Scheme.scheme_code == code).first()
                print(f"\n=== {code}: {'not published' if known else 'no such scheme_code'}")
    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    main()
