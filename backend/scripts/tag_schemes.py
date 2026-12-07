"""
Adds topic / education-level / field-of-study tags to each published scheme's match_spec.
  python -m scripts.tag_schemes                 # untagged schemes only
  python -m scripts.tag_schemes --redo          # everything
  python -m scripts.tag_schemes --show mmlby post-st
"""
import argparse
import json
import logging
import time

from dotenv import load_dotenv

load_dotenv()

import app.db.base  # noqa: F401,E402
from app.db.session import SessionLocal  # noqa: E402
from app.models.scheme import Scheme  # noqa: E402
from app.services.llm_client import LLMError, chat_json, parse_json  # noqa: E402
from app.services.match_spec import FIELDS, LEVELS, TAGS_VERSION, TOPICS, clean_tags  # noqa: E402

logger = logging.getLogger(__name__)

INSTR = f"""You label Indian government schemes. Use ONLY the information given for each scheme. Never guess.
For each scheme return:
- topics: the 1 to 3 main kinds of help it gives, chosen ONLY from {TOPICS}.
- levels: ONLY if the scheme is limited to students at certain education levels. List EVERY level it covers, chosen from {LEVELS}. Guide: "pre-matric" covers primary and secondary; "class 9 to 12" covers secondary and higher_secondary; "post-matric" covers higher_secondary, diploma_iti, undergraduate, postgraduate and doctoral; "graduate/degree students" covers undergraduate; "M.Phil or PhD" covers doctoral. Use [] if the scheme is not about education, or is open to all levels.
- fields: ONLY if the scheme is limited to particular courses, chosen from {FIELDS}. Use [] if it is open to any course."""


def block(s):
    return (f"[{s.scheme_code}] {(s.name or '')[:100]}\n"
            f"Description: {(s.description or '')[:250]}\n"
            f"Benefits: {(s.benefits or '')[:200]}\n"
            f"Eligibility: {(s.eligibility_text or '')[:450] or '(not stated)'}")


def build_prompt(chunk):
    return (INSTR + "\n\nSCHEMES:\n" + "\n\n".join(block(s) for s in chunk)
            + '\n\nReturn JSON only, scheme_code copied exactly: '
            '{"tags": {"<scheme_code>": {"topics": [], "levels": [], "fields": []}}}')


def run(limit, batch, sleep, redo):
    db = SessionLocal()
    try:
        schemes = (db.query(Scheme).filter(Scheme.is_published.is_(True))
                   .order_by(Scheme.scheme_code).all())
        todo = []
        for s in schemes:
            spec = (s.eligibility_rules or {}).get("match_spec")
            if isinstance(spec, dict) and (redo or not spec.get("tags_v")):
                todo.append(s)
        todo = todo[:limit]
        logger.info("%d schemes to tag (%d published)", len(todo), len(schemes))
        done = failed = 0
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            try:
                parsed = parse_json(chat_json(build_prompt(chunk), timeout=90))
            except (LLMError, ValueError) as exc:
                logger.warning("batch %d failed: %s", i // batch + 1, exc)
                failed += len(chunk)
                time.sleep(sleep)
                continue
            tags = parsed.get("tags") if isinstance(parsed.get("tags"), dict) else {}
            for s in chunk:
                raw = tags.get(s.scheme_code)
                if not isinstance(raw, dict):
                    failed += 1
                    continue
                rules = dict(s.eligibility_rules or {})
                spec = dict(rules["match_spec"])
                spec.update(clean_tags(raw))
                spec["tags_v"] = TAGS_VERSION
                rules["match_spec"] = spec
                s.eligibility_rules = rules
                done += 1
            db.commit()
            logger.info("progress: %d tagged, %d failed, of %d", done, failed, len(todo))
            time.sleep(sleep)
        logger.info("Finished: %d tagged, %d failed. Re-run to retry failures.", done, failed)
    finally:
        db.close()


def show(codes):
    db = SessionLocal()
    try:
        for s in db.query(Scheme).filter(Scheme.scheme_code.in_(codes)).all():
            spec = (s.eligibility_rules or {}).get("match_spec") or {}
            print(s.scheme_code, "|", (s.name or "")[:50], "|",
                  json.dumps({k: spec.get(k) for k in ("topics", "levels", "fields")}))
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=2000)
    ap.add_argument("--batch", type=int, default=6)
    ap.add_argument("--sleep", type=float, default=3.0)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--show", nargs="+")
    a = ap.parse_args()
    show(a.show) if a.show else run(a.limit, a.batch, a.sleep, a.redo)