"""
Measures how well queries are understood: rules alone, the LLM alone, and the LLM corrected by the rules (what search
uses while the LLM works). The expected facts are in tests/profile_cases.py and tests/profile_cases_blind.py.

  python -m scripts.eval_profiles --rules-only        # offline
  python -m scripts.eval_profiles                     # LLM calls only for queries missing from profile_cache.json
  python -m scripts.eval_profiles --set blind -v      # show every mistake
"""
import argparse
import json
import sys
import time
from collections import Counter

from app.services import query_understanding as qu
from app.services.rule_profile import extract, merge, request_text
from tests.profile_cases import CASES, EMPTY, HELD_OUT, OneOf, facts, wrong_facts
from tests.profile_cases_blind import BLIND

SETS = {"cases": CASES, "held_out": HELD_OUT, "blind": BLIND}


def llm_profile(query, pause):
    """The stored LLM answer, asking for it first if needed. None if the LLM could not be reached."""
    if not request_text(query):
        return qu.rule_profile.empty_profile()
    if not qu.has_cached_profile(query):
        qu.extract_profile_from_query(query)
        time.sleep(pause)
    return qu._load_cache().get(qu._cache_key(query))


def count_facts(expected, wrong):
    """(facts stated beyond doubt, how many of them were found, facts found that are wrong or were never stated)"""
    stated = [k for k, v in expected.items() if not isinstance(v, OneOf) and k != "stage"]
    return len(stated), sum(k not in wrong for k in stated), sum(bool(found) and k in EMPTY for k, (_, found) in wrong.items())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules-only", action="store_true")
    ap.add_argument("--set", choices=SETS, action="append")
    ap.add_argument("--pause", type=float, default=4.5, help="seconds to wait after each LLM call")
    ap.add_argument("--json")
    ap.add_argument("-v", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    qu.be_patient()
    rows = []
    for name in args.set or SETS:
        right, by_lang, facts_wrong, counts, total, skipped = Counter(), {}, {}, {}, 0, 0
        for lang, query, expected in SETS[name]:
            profiles = {"rules": extract(query)}
            if not args.rules_only:
                raw = llm_profile(query, args.pause)
                if raw is None:
                    skipped += 1
                    print(f"NO LLM ANSWER: {query}")
                    continue
                profiles |= {"llm": raw, "llm+rules": merge(raw, query)}
            total += 1
            by_lang.setdefault(lang, Counter())["n"] += 1
            for way, profile in profiles.items():
                wrong = wrong_facts(expected, facts(profile, query))
                right[way] += not wrong
                counts[way] = [a + b for a, b in zip(counts.get(way, (0, 0, 0)), count_facts(expected, wrong))]
                by_lang[lang][way] += not wrong
                facts_wrong.setdefault(way, Counter()).update(wrong.keys())
                rows.append({"set": name, "lang": lang, "query": query, "way": way,
                             "wrong": {k: [str(x) for x in v] for k, v in wrong.items()}})
                if wrong and args.v:
                    print(f"  {way:10} [{lang}] {query}: "
                          + "; ".join(f"{k}: expected {e}, found {f}" for k, (e, f) in wrong.items()))
        print(f"\n{name}: {total} queries" + (f", {skipped} without an LLM answer" if skipped else ""))
        for way in right:
            print(f"  {way:10} {right[way]:3} completely right | "
                  + " ".join(f"{lang} {c[way]}/{c['n']}" for lang, c in by_lang.items()))
            stated, found, false = counts[way]
            print(f"  {'':10} {found} of {stated} stated facts found, {false} false facts")
            print(f"  {'':10} wrong facts: {dict(facts_wrong[way].most_common())}")
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
