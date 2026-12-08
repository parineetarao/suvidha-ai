"""
Runs tests/eval_cases.py through the same function as POST /schemes/smart-search, on the real database.

  python -m scripts.eval_search                    # exits 1 if any case fails
  python -m scripts.eval_search --only widow       # cases whose persona or query contains the text
  python -m scripts.eval_search --json out.json    # also save the results

Only profile extraction uses the network, and only for queries missing from profile_cache.json. Translation
of result texts is switched off: no case checks it, and it would spend LLM quota and write to the database.
A case the LLM could not read is reported as NO PROFILE and counts as a failure, because it says nothing about
the LLM path. LLM_DISABLED=1 measures the rule-based path instead.
"""
import argparse
import json
import logging
import os
import sys
import time
from collections import Counter

os.environ["SMART_SEARCH_CACHE"] = "0"  # always measure the current code
os.environ.setdefault("HF_HUB_OFFLINE", "1")  # use the downloaded embedding model, without asking the hub

import app.db.base  # noqa: F401,E402
from app.api.v1.schemes import smart_search_schemes  # noqa: E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.scheme import Scheme  # noqa: E402
from app.schemas.scheme import SchemeSearchIn  # noqa: E402
from app.services import lazy_translate  # noqa: E402
from app.services.embedding_service import embedding_service  # noqa: E402
from app.services.match_spec import is_specific, normalize_profile  # noqa: E402
from app.services.query_understanding import be_patient, extract_profile_from_query, has_cached_profile, is_fallback  # noqa: E402
from app.services.search_decision import apply_query_hints  # noqa: E402
from tests.eval_cases import CASES  # noqa: E402


def any_of(entry):
    return (entry,) if isinstance(entry, str) else tuple(entry)


def mode_of(query):
    return "specific" if is_specific(normalize_profile(apply_query_hints(extract_profile_from_query(query), query))) else "vague"


def check(case, codes, names, mode=None):
    """Problems found in one result list (codes and English names, in order). Empty = pass."""
    problems = []
    if case.mode and mode and mode != case.mode:
        problems.append(f"treated as {mode}, expected {case.mode}")
    if case.first and (not codes or codes[0] != case.first):
        problems.append(f"first result is {codes[0] if codes else 'nothing'}, expected {case.first}")
    for entry in case.must_include:
        if not set(any_of(entry)) & set(codes):
            problems.append("missing " + " or ".join(any_of(entry)))
    for code in case.must_exclude:
        if code in codes:
            problems.append(f"unwanted {code} at position {codes.index(code) + 1}")
    for text in case.name_must_include:
        if not any(text.lower() in n.lower() for n in names):
            problems.append(f"no result name contains '{text}'")
    if len(codes) < case.min_results:
        problems.append(f"{len(codes)} results, expected at least {case.min_results}")
    if case.max_results is not None and len(codes) > case.max_results:
        problems.append(f"{len(codes)} results, expected at most {case.max_results}")
    return problems


def case_codes(case):
    return {c for e in case.must_include for c in any_of(e)} | set(case.must_exclude) | ({case.first} - {None})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--json")
    ap.add_argument("--pause", type=float, default=5.0, help="seconds to wait after each LLM call")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    logging.disable(logging.ERROR)
    be_patient()
    lazy_translate.translate_texts = lambda texts, lang: list(texts)
    lazy_translate.ensure_translated = lambda *a, **k: None

    cases = [c for c in CASES if not args.only or args.only.lower() in f"{c.persona} {c.query}".lower()]
    embedding_service.load()
    if not embedding_service.is_ready:
        print("WARNING: embedding model not available; ranking uses TF-IDF only")
    db = SessionLocal()
    rows = []
    try:
        name_of = dict(db.query(Scheme.scheme_code, Scheme.name).filter(Scheme.is_published.is_(True)).all())
        unknown = sorted({code for c in cases for code in case_codes(c)} - set(name_of))
        if unknown:
            sys.exit(f"eval_cases.py names schemes that are not published: {', '.join(unknown)}")
        for case in cases:
            cached = has_cached_profile(case.query)
            res = smart_search_schemes(SchemeSearchIn(query=case.query, language=case.language), db)
            codes = [r.scheme_id for r in res]
            if not is_fallback(case.query):
                problems = check(case, codes, [name_of[c] for c in codes], mode_of(case.query))
                status = "FAIL" if problems else "PASS"
            else:
                problems, status = ["profile extraction failed (LLM unavailable)"], "NO PROFILE"
            rows.append({"status": status, "persona": case.persona, "query": case.query, "language": case.language,
                         "mode": case.mode, "review": case.needs_human_review, "count": len(codes), "problems": problems,
                         "codes": codes})
            print(f"{status:10} {len(codes):3d} results  [{case.persona}] {case.query}"
                  + ("  (needs human review)" if case.needs_human_review else ""), flush=True)
            for p in problems:
                print(f"{'':12}- {p}")
            if not cached and has_cached_profile(case.query):
                time.sleep(args.pause)
    finally:
        db.rollback()
        db.close()
    totals = Counter(r["status"] for r in rows)
    print(f"\n{totals['PASS']} of {len(rows)} passed, {totals['FAIL']} failed, {totals['NO PROFILE']} without a profile")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
    sys.exit(0 if rows and totals["PASS"] == len(rows) else 1)


if __name__ == "__main__":
    main()
