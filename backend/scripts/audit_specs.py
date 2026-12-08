"""
Cross-checks every published scheme's own words (name, description, eligibility text) against its match_spec.
Read-only: no LLM, no database writes.

  python -m scripts.audit_specs              # summary, and reports/spec_audit.csv for human review
  python -m scripts.audit_specs -v           # also print every finding
  python -m scripts.audit_specs --codes      # only the codes of the flagged schemes, for scripts/tag_schemes.py

A finding is one of two kinds:
  certain    the text settles an EMPTY field and nothing in it points elsewhere; scripts/repair_specs.py fills it
  ambiguous  a person has to decide; these are the rows of the CSV. "suggested" is what the keyword points to, not
             an answer, and is empty when the text does not even offer a candidate

Once a person has decided, the decision belongs in scripts/tag_fixes.py. Fields listed there are not flagged again.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import app.db.base  # noqa: F401
from app.db.session import SessionLocal
from app.models.scheme import Scheme
from app.services.match_spec import target_gender
from app.services.vocab import LEVELS, scheme_has_topic
from scripts.tag_fixes import FIXES

CSV_PATH = Path(__file__).resolve().parents[1] / "reports" / "spec_audit.csv"
CSV_COLUMNS = ("scheme_code", "name", "issue", "current", "suggested")


@dataclass(frozen=True)
class Finding:
    scheme_code: str
    name: str
    issue: str
    field: str              # match_spec key
    current: object
    suggested: object       # None = no candidate
    certain: bool = False


def _p(pattern):
    return re.compile(pattern, re.I)


# fact -> (match_spec key, value, how a text names it)
WHO = {
    "female": ("gender", "female", _p(r"\b(?:girls?|wom[ae]n|females?(?! cal)|mahila|ladki|kanya|beti|balika|lad(?:y|ies)|daughters?)\b")),
    "transgender": ("target_gender", "transgender", _p(r"\btrans ?genders?\b|\beunuchs?\b")),
    "widow": ("flags_all", "widow", _p(r"\bwidows?\b|\bvidh?wa\b")),
    "disabled": ("flags_all", "disabled", _p(r"\bdisab(?:led|ility|ilities)\b|\bdivyang(?:jan)?\b|\bhandicapped\b|\bpwds?\b"
                                             r"|\bdifferently.abled\b")),
    "SC": ("categories_any", "SC", _p(r"(?<![.\w])scs?\b(?!\.)|\bscheduled? castes?\b")),
    "ST": ("categories_any", "ST", _p(r"(?<!\d )(?<![.\w])sts?\b(?!\.)|\bscheduled? tribes?\b|\btribals?\b(?! (?:districts?|areas?|group))")),
    "OBC": ("categories_any", "OBC", _p(r"\bobcs?\b|\b(?:other )?backward class(?:es)?\b")),
    "Minority": ("categories_any", "Minority", _p(r"\b(?:religious )?minorit(?:y|ies)\b")),
    "student": ("occupations_any", "student", _p(r"\bstudents?\b")),
    "farmer": ("occupations_any", "farmer", _p(r"(?<!fish )\bfarmers?\b|\bkisan\b|\bkrishak\b")),
}
SCHOLARSHIP = _p(r"\bscholarships?\b|\bph\.? ?d\b")
FELLOWSHIP = _p(r"\bfellowships?\b")
SENIOR = _p(r"\bsenior citizens?\b|\bold.?age\b|\bvr[iu]ddha?(?:jan)?\b|\belderly\b")
TOPIC_WORDS = {
    "scholarship": r"scholarships?|fellowships?|chh?atr?avritt?i",
    "internship": r"internships?",
    "employment": r"jobs?|employment|ro[jz]gar",
    "loan": r"loans?",
    "pension": r"pensions?",
    "housing": r"housing|awa[as]s?|houses?",
    "insurance": r"insurance|bima",
}
IN_NAME = {t: _p(rf"\b(?:{w})\b") for t, w in TOPIC_WORDS.items()}
# not employment: nearly every scheme describes it as an aim
OFFERED = {t: _p(rf"\b(?:provid|offer|grant|disburs)\w*\b(?:(?!\bnot\b|\bin addition\b)[^.;]){{0,40}}?\b(?:{w})\b(?! (?:corporation|department|account))")
           for t, w in TOPIC_WORDS.items() if t != "employment"}

# What else has to be true before a plain sentence counts as the whole story
SENTENCES = re.compile(r"[\n\r;]+|(?<=[a-z)])\.\s+|(?<=[a-z)])\.$|(?:^|\s)\d+[.)]\s+")
DEMAND = _p(r"^(?:the |an? )?(?:applicants?|beneficiar(?:y|ies)|candidates?|students?|(?:\w+ )?workers?) (?:should|must|shall) "
            r"(?:be(?: from)?|belongs? to|come from) (.+)$")
FILLER = _p(r"\b(?:an?|the|of|or|and|any|from|to|either|state|person|individual|category|categories|community|communities|class"
            r"|caste|tribe|family|with|citizen|only|who|is|are)\b|[^\w]+")
# By convention (scripts/extract_match_specs.py) a choice between different groups is not a restriction in the spec
CHOICE = _p(r"\bor\b|\beither\b|\bwhether\b|\bincluding\b|\bsuch as\b|\bone of\b|\bnot\b|/")
# "students belonging to the SC/ST communities": who a description says the scheme is for
MEANT_FOR = _p(r"\b(?:students?|persons?|people|families|wom[ae]n|girls|youths?|candidates|members|entrepreneurs|farmers)"
               r" (?:belonging to|from|of) (?:the )?([^.;]{2,60})")
UPPER_AGE = _p(r"\b(?:age limit|maximum|up ?to|below|not (?:be )?(?:more than|exceed|above))\b")
LOWER_AGE = _p(r"\b(?:between|minimum|at ?least|above|over|attained|completed|and more|or more|older|less than)\b|\d (?:years )?to \d|\d ?[-–] ?\d")
SECTIONS = _p(r"\bspecific to\b|\bin case of\b|\bany (?:one )?of the following\b|\bfor (?:[\w/]+ ){0,3}(?:themselves|applicants|component)\b"
              r"|\ball categories\b|\b(?:also|too) (?:be )?eligible\b|\bgeneral category\b")
OR_BLOCK = re.compile(r"\bOR\b")        # capitals: alternatives between whole conditions
ENROLLED = _p(r"\bstudents?\b|\bstudying\b|\bpursuing\b|\benrol|\badmission\b|\bregistered for ph\.? ?d|ph\.? ?d\.? scholar")
IN_WORK = _p(r"\bemploy(?:ed|er|ees?)\b|\bin.service\b")

_ROMAN = {r: n for n, r in enumerate("i ii iii iv v vi vii viii ix x xi xii".split(), 1)}
_N = r"(\d{1,2}|[ivx]{1,4})(?: ?(?:st|nd|rd|th))?"
CLASSES = _p(rf"\b(?:class(?:es)?|std\.?|standards?) {_N}(?:(?: to | ?[-–] ?)(?:class )?{_N})?\b")
LEVEL_WORDS = [
    (_p(r"\bpre.?matric"), LEVELS[:2]),
    (_p(r"\bpost.?matric"), LEVELS[2:]),
    (_p(r"\bb\.? ?tech\b|\bunder.?graduate\b"), ["undergraduate"]),
    (_p(r"\bpost.?graduate\b|\bm\.? ?tech\b"), ["postgraduate"]),
    (_p(r"(?<!post.)\bph\.? ?d\b|(?<!post.)\bdoctoral\b"), ["doctoral"]),
    (_p(r"\biti\b|\bpolytechnic\b"), ["diploma_iti"]),
]


def levels_in(text):
    """Education levels a text names, such as "pre-matric", "Class 9 to 12" or "PhD", in the order of LEVELS."""
    found = {lv for words, levels in LEVEL_WORDS if words.search(text) for lv in levels}
    for m in CLASSES.finditer(text):
        lo, hi = (int(g) if g and g.isdigit() else _ROMAN.get((g or "").lower()) for g in m.groups())
        for n in range(lo or 1, (hi or lo or 0) + 1):
            # classes 6 to 8 sit between the two, and existing tags use both
            found |= {"primary"} if n <= 5 else {"primary", "secondary"} if n <= 8 else (
                {"secondary"} if n <= 10 else {"higher_secondary"} if n <= 12 else set())
    return [lv for lv in LEVELS if lv in found]


def facts_in(text):
    return [f for f, (_, _, words) in WHO.items() if words.search(text or "")]


def demands(text):
    """The "applicant must be ..." sentences: [(facts, closed, sentence)]. Closed = it says nothing but those facts."""
    out = []
    for sentence in SENTENCES.split(text or ""):
        sentence = " ".join(sentence.replace("﻿", " ").split()).rstrip(". ")
        m = DEMAND.match(sentence)
        facts = facts_in(m.group(1)) if m else []
        if facts:
            rest = m.group(1)
            for f in facts:
                rest = WHO[f][2].sub(" ", rest)
            closed = not FILLER.sub("", rest)
            if closed or not CHOICE.search(sentence):
                out.append((facts, closed, sentence))
    return out


def holds(spec, fact):
    key, value, _ = WHO[fact]
    if fact == "ST" and "PVTG" in (spec.get(key) or []):
        return True                                     # a narrower group of the same people
    if fact == "Minority" and "minority_religion" in (spec.get("special_groups") or []):
        return True                                     # the same restriction, and the matcher treats it more strictly
    if key in ("gender", "target_gender"):
        return target_gender(spec) == value
    return value in (spec.get(key) or [])


def has_alternatives(text):
    return bool(SECTIONS.search(text) or OR_BLOCK.search(text))


def _who(s, spec, add):
    name, text = s.name or "", s.eligibility_text or ""
    said = demands(text)
    split = has_alternatives(text)
    missing = {}                                        # key -> {fact: evidence}
    for fact in facts_in(name):
        if not holds(spec, fact) and not (fact == "female" and re.search(r"\bboys?\b", name, re.I)):
            missing.setdefault(WHO[fact][0], {})[fact] = f'name says "{WHO[fact][2].search(name).group(0)}"'
    for facts, _, sentence in said:
        for fact in facts:
            if not holds(spec, fact):
                missing.setdefault(WHO[fact][0], {})[fact] = f'text says "{sentence[:160]}"'
    for key, facts in missing.items():
        values = [WHO[f][1] for f in facts]
        single = key in ("gender", "target_gender")
        empty = not (target_gender(spec) if single else spec.get(key))
        # one sentence, about this and nothing else, that covers everything found missing
        in_key = [d for d in said if any(WHO[f][0] == key for f in d[0])]
        certain = (empty and not split and len(in_key) == 1 and in_key[0][1] and set(facts) == set(in_key[0][0]))
        if key == "occupations_any" and spec.get("special_groups"):
            certain = False                             # perhaps the worker applies for the child
        add("; ".join(dict.fromkeys(facts.values())) + (", but the spec has no such restriction" if empty else
            ", which is not what the spec holds"), key, values[0] if single else values, certain)

    if not spec.get("categories_any") and "categories_any" not in missing:
        for m in MEANT_FOR.finditer(s.description or ""):
            cats = [f for f in facts_in(m.group(1)) if WHO[f][0] == "categories_any"]
            if cats:
                add(f'description says "{" ".join(m.group(0).split())}", but the spec has no such restriction', "categories_any", cats)
                break

    # the other direction: a restriction nothing in the scheme's words supports
    words = " ".join(t or "" for t in (name, s.description, s.benefits, text))
    for fact in ("transgender", "widow", "disabled", "SC", "ST", "OBC", "Minority"):
        key, value, pattern = WHO[fact]
        if text and holds(spec, fact) and not pattern.search(words):
            add(f"the spec requires {value}, but the scheme never mentions it", key, None)
    if "student" in (spec.get("occupations_any") or []) and text and not (ENROLLED.search(words) or _p("school|college|scholar").search(words)):
        add("the spec requires student, but the scheme never mentions studying", "occupations_any", None)


def _age(s, spec, add):
    name = SENIOR.search(s.name or "")
    asked = SENIOR.search(" ".join(d for d in SENTENCES.split(s.eligibility_text or "") if DEMAND.match(d.strip())))
    if not (name or asked) or "senior_citizen" in (spec.get("flags_all") or []) or (spec.get("age_min") or 0) >= 55:
        return
    everything = f"{s.description or ''} {s.eligibility_text or ''}"
    ages = {int(a) for a in re.findall(r"\b(5[5-9]|6\d|70|75|80)(?= ?(?:years|yrs|and above|or above))", everything)}
    certain = bool(name and len(ages) == 1 and spec.get("age_min") is None and not has_alternatives(s.eligibility_text or ""))
    add(f'{"name" if name else "text"} says "{(name or asked).group(0)}", but the spec has no minimum age of 55 or more'
        + (f"; ages in the text: {sorted(ages)}" if len(ages) > 1 else ""), "age_min", ages.pop() if len(ages) == 1 else None, certain)


def _study(s, spec, add):
    name, text = s.name or "", s.eligibility_text or ""
    levels, occupations = spec.get("levels") or [], spec.get("occupations_any") or []
    word = SCHOLARSHIP.search(name) or FELLOWSHIP.search(name)
    if word and not occupations and not WHO["student"][2].search(name):
        certain = bool(levels and SCHOLARSHIP.search(name) and ENROLLED.search(text) and not IN_WORK.search(text)
                       and not spec.get("special_groups") and not has_alternatives(text))
        add(f'name says "{word.group(0)}", but the spec is not limited to students', "occupations_any", ["student"], certain)

    named = levels_in(name)
    if named and not levels:
        add("name gives the education level, but the spec has none", "levels", named, certain=True)
    elif named and not set(named) <= set(levels) and set(levels_in(text)) != set(levels):
        add("name and spec give different education levels", "levels", named)
    elif not levels and ("student" in occupations or "scholarship" in (spec.get("topics") or [])):
        found = levels_in(f"{s.description or ''} {text}")
        if found:
            add("a student scheme without levels, while its text names some (perhaps only as a past exam)", "levels", found)
    if FELLOWSHIP.search(name) and {"higher_secondary", "diploma_iti"} & set(levels):
        add("a fellowship tagged for school or ITI level", "levels", levels_in(f"{s.description or ''} {text}") or None)


def _topics(s, spec, add):
    tags = set(spec.get("topics") or [])
    in_name = [t for t, words in IN_NAME.items() if words.search(s.name or "")]
    if not tags:
        if not spec.get("household_needs"):
            # one topic word in the name settles it; "fellowship" may also mean a research grant
            add("no topic at all", "topics", in_name or None, len(in_name) == 1 and not FELLOWSHIP.search(s.name))
        return
    # scheme_has_topic: search already finds some topics through the name, so those are not a problem
    lost = [t for t in in_name if not scheme_has_topic(s, tags, t)]
    if lost:
        add("name gives a topic the spec lacks", "topics", lost)
    lost = [t for t, words in OFFERED.items()
            if t not in in_name and words.search(s.description or "") and not scheme_has_topic(s, tags, t)]
    if lost:
        add(f'description says "{" ".join(OFFERED[lost[0]].search(s.description).group(0).split())}", a topic the spec lacks',
            "topics", lost)


def _limits(s, spec, add):
    lo, hi = spec.get("age_min"), spec.get("age_max")
    if lo is not None and hi is not None and lo >= hi:
        add(f"the spec allows only age {lo}" if lo == hi else "minimum age above maximum age", "age_max", None)
    if lo and lo >= 18:
        about = [c for c in re.split(r"[.;\n]", s.eligibility_text or "") if re.search(rf"\b{lo}\b", c)]
        if about and all(UPPER_AGE.search(c) and not LOWER_AGE.search(c) for c in about):
            add(f'the spec has {lo} as minimum age, the text only as an upper limit: "{" ".join(about[0].split())[:160]}"', "age_min", None)


def audit(s):
    """Findings for one scheme. Fields settled by hand in tag_fixes.py are left alone."""
    spec = (s.eligibility_rules or {}).get("match_spec")
    if not isinstance(spec, dict):
        return [Finding(s.scheme_code, s.name, "no match_spec", "match_spec", None, None)]
    findings = []
    settled = FIXES.get(s.scheme_code, {})

    def add(issue, field, suggested, certain=False):
        if field not in settled and not (field == "gender" and "target_gender" in settled):
            findings.append(Finding(s.scheme_code, s.name, issue, field, spec.get(field), suggested, certain))

    for check in (_who, _age, _study, _topics, _limits):
        check(s, spec, add)
    # two certain answers for one field are not certain
    certain = Counter(f.field for f in findings)
    return [f if certain[f.field] == 1 or not f.certain else Finding(**{**f.__dict__, "certain": False}) for f in findings]


def published(db):
    return db.query(Scheme).filter(Scheme.is_published.is_(True)).order_by(Scheme.scheme_code).all()


def show(field, value):
    return "" if value is None and field is None else f"{field}={json.dumps(value, ensure_ascii=False)}"


def write_csv(findings, path=CSV_PATH):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:         # the BOM makes Excel read it as UTF-8
        out = csv.writer(f)
        out.writerow(CSV_COLUMNS)
        for x in findings:
            out.writerow([x.scheme_code, x.name, x.issue, show(x.field, x.current),
                          "" if x.suggested is None else show(x.field, x.suggested)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--codes", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    db = SessionLocal()
    try:
        schemes = published(db)
        findings = [f for s in schemes for f in audit(s)]
    finally:
        db.rollback()
        db.close()
    if args.codes:
        print(" ".join(dict.fromkeys(f.scheme_code for f in findings)))
        return
    ambiguous = [f for f in findings if not f.certain]
    if args.verbose:
        for f in sorted(findings, key=lambda f: (not f.certain, f.field, f.scheme_code)):
            print(f"{'CERTAIN  ' if f.certain else 'ambiguous'} {f.scheme_code} | {f.name[:70]}\n"
                  f"          {f.issue}\n          {show(f.field, f.current)} -> {show(f.field, f.suggested)}")
    write_csv(ambiguous)
    print(f"{len(schemes)} published schemes, {len({f.scheme_code for f in findings})} flagged: "
          f"{len(findings) - len(ambiguous)} certain repairs, {len(ambiguous)} questions for a person ({CSV_PATH.name})")
    for field, n in Counter(f.field for f in ambiguous).most_common():
        print(f"  {field:16} {n}")


if __name__ == "__main__":
    main()
