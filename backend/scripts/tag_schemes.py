"""
Adds tags (what the scheme gives and which special groups it is restricted to) to each published scheme's match_spec.
  python -m scripts.tag_schemes                 # schemes without current tags; safe to stop and run again
  python -m scripts.tag_schemes --redo          # everything, replacing topics, levels and fields too
  python -m scripts.tag_schemes --recheck       # ask again where the text names a group but none was tagged
  python -m scripts.tag_schemes --codes ksy     # only these schemes
  python -m scripts.tag_schemes --fill --codes ksy    # the same, but only fill empty tags, never replace one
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
from app.services.match_spec import TAG_KEYS, clean_tags  # noqa: E402
from app.services.vocab import (CONDITIONS, FIELDS, GENDERS, HOUSEHOLD_NEEDS, LEVELS, SPECIAL_GROUPS,  # noqa: E402
                                TAGS_VERSION, TOPICS, named_in)
from scripts.tag_fixes import FIXES  # noqa: E402

logger = logging.getLogger(__name__)

INSTR = f"""You label Indian government schemes. Use ONLY the information given for each scheme. Never guess.
For each scheme return:
- topics: the 1 to 3 main kinds of help it gives, chosen ONLY from {TOPICS}.
- levels: ONLY if the scheme is limited to students at certain education levels. List EVERY level it covers, chosen from {LEVELS}. Guide: "pre-matric" covers primary and secondary; "class 9 to 12" covers secondary and higher_secondary; "post-matric" covers higher_secondary, diploma_iti, undergraduate, postgraduate and doctoral; "graduate/degree students" covers undergraduate; "M.Phil or PhD" covers doctoral. Use [] if the scheme is not about education, or is open to all levels.
- fields: ONLY if the scheme is limited to particular courses, chosen from {FIELDS}. Use [] if it is open to any course.
- special_groups: RESTRICTING groups only, chosen from {SPECIAL_GROUPS}. List a group only if EVERY applicant must belong to one of the listed groups. Use [] if people outside these groups can also apply (for example "SC, OBC or sanitation workers", "elderly, widows or destitute women"), if the group only gets priority, a relaxation or extra money, or if it is merely an example or an exclusion. Guide: a name ending in _family covers the worker or soldier and their spouse, widow, children or dependants; construction_worker_family is for schemes of a building and other construction workers welfare board; labour_board_member is for other registered workers (state labour welfare board, unorganised workers board); fisher_family is for people who must be fishers or hold a fishing licence or boat; nomadic_tribe covers VJNT, DNT and SBC; domestic_violence_survivor covers women facing violence or cruelty; single_woman covers schemes only for unmarried, divorced, deserted or widowed women; orphan covers children who lost one or both parents; artist covers writers, musicians and performers. Being poor, a farmer, a student, SC/ST/OBC, a widow or disabled is not a special group.
- conditions: ONLY if the scheme is limited to people with these illnesses (or their children), chosen from {CONDITIONS}. Use [] for general health schemes.
- household_needs: what the scheme gives a household, chosen from {HOUSEHOLD_NEEDS}. cash_transfer means regular or one-time money paid to the household; water_sanitation covers tap water and toilets; ration_food covers food grain, salt and meals. Use [] if none fits.
- target_gender: one of {GENDERS} ONLY if every beneficiary must be of that gender (a scheme that pays for daughters is female); otherwise null."""


def untagged_groups(s):
    """Groups and conditions the scheme's own words name, if it has no such tag. Often a mere mention."""
    spec = (s.eligibility_rules or {}).get("match_spec") or {}
    if spec.get("special_groups") or spec.get("conditions"):
        return []
    return named_in(" ; ".join([s.name or "", *(spec.get("other_conditions") or [])]))


def block(s, hint=False):
    named = untagged_groups(s) if hint else []
    return (f"[{s.scheme_code}] {(s.name or '')[:100]}\n"
            f"Description: {(s.description or '')[:250]}\n"
            f"Benefits: {(s.benefits or '')[:200]}\n"
            f"Eligibility: {(s.eligibility_text or '')[:900] or '(not stated)'}"
            + (f"\nThe text may name these; decide for each whether it RESTRICTS who can apply: {named}" if named else ""))


def build_prompt(chunk, hint=False):
    return (INSTR + "\n\nSCHEMES:\n" + "\n\n".join(block(s, hint) for s in chunk)
            + '\n\nReturn JSON only, scheme_code copied exactly: '
            '{"tags": {"<scheme_code>": {"topics": [], "levels": [], "fields": [], '
            '"special_groups": [], "conditions": [], "household_needs": [], "target_gender": null}}}')


def is_current(spec):
    return (spec.get("tags_v") or 0) >= TAGS_VERSION


def merge_tags(spec, raw, redo=False, fix=None, fill=False):
    """The spec with validated tags and the reviewed corrections (fix) on top. Topics, levels and fields from an earlier
    version are kept unless redo. With fill, every tag that has a value is kept."""
    tags = clean_tags(raw)
    if fill:
        tags = {k: spec.get(k) or v for k, v in tags.items()}
    elif spec.get("tags_v") and not redo:
        tags.update({k: spec[k] for k in ("topics", "levels", "fields") if k in spec})
    return {**spec, **tags, **(fix or {}), "tags_v": TAGS_VERSION}


def store(s, spec):
    s.eligibility_rules = {**(s.eligibility_rules or {}), "match_spec": spec}


def apply_fixes(schemes):
    """Brings already tagged schemes in line with tag_fixes.py. Returns how many changed."""
    changed = 0
    for s in schemes:
        spec, fix = (s.eligibility_rules or {}).get("match_spec") or {}, FIXES.get(s.scheme_code)
        if fix and is_current(spec) and any(spec.get(k) != v for k, v in fix.items()):
            store(s, {**spec, **fix})
            changed += 1
    return changed


def ask(chunk, hint=False, attempts=6, wait=15.0, sleep=time.sleep):
    """{scheme_code: raw tags} for one batch. Waits longer after each rate limit, overload or unreadable reply."""
    for n in range(1, attempts + 1):
        try:
            reply = parse_json(chat_json(build_prompt(chunk, hint), timeout=120))
            tags = reply.get("tags", reply)        # the model sometimes leaves out the outer "tags"
            if isinstance(tags, dict) and any(s.scheme_code in tags for s in chunk):
                return tags
            problem = "reply has no tags for these schemes"
        except LLMError as exc:
            if not any(st in (-1, 0, 429) or st >= 500 for st in exc.statuses):
                raise                              # e.g. a bad key: waiting cannot help
            problem = exc
        except ValueError as exc:
            problem = exc
        if n < attempts:
            pause = min(wait * 2 ** (n - 1), 240)
            logger.warning("attempt %d failed (%s); waiting %.0fs", n, problem, pause)
            sleep(pause)
    raise LLMError(f"gave up after {attempts} attempts: {problem}")


def run(limit, batch, sleep, redo=False, recheck=False, codes=(), fill=False):
    """Commits after every batch, so a stopped run continues where it ended."""
    db = SessionLocal()
    try:
        schemes = (db.query(Scheme).filter(Scheme.is_published.is_(True))
                   .order_by(Scheme.scheme_code).all())
        logger.info("%d schemes corrected from tag_fixes.py", apply_fixes(schemes))
        db.commit()
        todo = []
        for s in schemes:
            spec = (s.eligibility_rules or {}).get("match_spec")
            if not isinstance(spec, dict):
                continue
            if codes:
                wanted = s.scheme_code in codes
            elif recheck:
                wanted = bool(untagged_groups(s))
            else:
                wanted = redo or not is_current(spec)
            if wanted:
                todo.append(s)
        todo = todo[:limit]
        logger.info("%d schemes to tag (%d published)", len(todo), len(schemes))
        done = failed = failed_in_a_row = 0
        for i in range(0, len(todo), batch):
            chunk = todo[i:i + batch]
            try:
                tags = ask(chunk, hint=recheck)
                failed_in_a_row = 0
            except LLMError as exc:
                logger.warning("batch %d failed: %s", i // batch + 1, exc)
                failed += len(chunk)
                failed_in_a_row += 1
                if failed_in_a_row == 3:
                    logger.error("3 batches in a row failed (daily quota?): stopping. Re-run to continue.")
                    break
                continue
            for s in chunk:
                raw = tags.get(s.scheme_code)
                if not isinstance(raw, dict):
                    failed += 1
                    continue
                store(s, merge_tags(s.eligibility_rules["match_spec"], raw, redo, FIXES.get(s.scheme_code), fill))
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
                  json.dumps({k: spec.get(k) for k in TAG_KEYS}))
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=2000)
    ap.add_argument("--batch", type=int, default=6)
    ap.add_argument("--sleep", type=float, default=5.0)
    ap.add_argument("--redo", action="store_true")
    ap.add_argument("--recheck", action="store_true")
    ap.add_argument("--codes", nargs="+", default=())
    ap.add_argument("--fill", action="store_true")
    ap.add_argument("--show", nargs="+")
    a = ap.parse_args()
    if a.fill and a.redo:
        ap.error("--fill keeps existing tags and --redo replaces them: choose one")
    show(a.show) if a.show else run(a.limit, a.batch, a.sleep, a.redo, a.recheck, a.codes, a.fill)