"""
Fills empty match_spec fields that the scheme's own words settle (the "certain" findings of scripts/audit_specs.py).

  python -m scripts.repair_specs            # dry run: prints what would change
  python -m scripts.repair_specs --apply    # writes it, and appends every change to reports/spec_repairs.jsonl

Only null or empty fields are filled, on reviewed and unreviewed schemes alike; a value that is already there is never
replaced. Running it again changes nothing. No LLM.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.db.session import SessionLocal
from scripts.audit_specs import audit, published

LOG_PATH = Path(__file__).resolve().parents[1] / "reports" / "spec_repairs.jsonl"


def is_empty(value):
    return value is None or value == []


def repair(s):
    """Fills the scheme's spec in memory. Returns the changes: [{scheme_code, field, old, new, reason, reviewed}]."""
    rules = s.eligibility_rules or {}
    spec = rules.get("match_spec")
    changes = [f for f in audit(s) if f.certain and is_empty(spec.get(f.field)) and not is_empty(f.suggested)]
    if not changes:
        return []
    # new dicts: SQLAlchemy does not notice a change inside a JSONB value
    s.eligibility_rules = {**rules, "match_spec": {**spec, **{f.field: f.suggested for f in changes}}}
    return [{"scheme_code": f.scheme_code, "field": f.field, "old": f.current, "new": f.suggested, "reason": f.issue,
             "reviewed": rules.get("needs_review") is not True} for f in changes]


def run(db, apply=False, log_path=LOG_PATH):
    changes = [c for s in published(db) for c in repair(s)]
    for c in changes:
        print(f"{'filled' if apply else 'would fill'} {c['scheme_code']}: {c['field']} {json.dumps(c['old'])} -> "
              f"{json.dumps(c['new'])}{'  (reviewed scheme)' if c['reviewed'] else ''}\n    {c['reason']}")
    if not apply:
        db.rollback()
    elif changes:
        db.commit()
        at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(log_path, "a", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps({"at": at, **c}, ensure_ascii=False) + "\n" for c in changes)
    return changes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="write to the database")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    db = SessionLocal()
    try:
        n = len(run(db, args.apply))
    finally:
        db.close()
    print(f"{n} fields {'filled' if args.apply else 'to fill; nothing was written, use --apply'}")


if __name__ == "__main__":
    main()
