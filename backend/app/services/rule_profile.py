"""
Reads a profile from a query with word lists only (rule_words): no LLM, no network, same result every time.

extract(query)         the whole profile; used when the LLM is switched off or fails
merge(profile, query)  checks an LLM profile against the words of the query: clear terms ("widow", "SC", a state) win,
                       and gender, religion or caste that could only come from a person's name is removed
request_text(query)    the query without greetings and "my name is ..."; empty means there is no request

Whose profile is it? The person who needs the scheme. "My father is old and needs a pension" describes the father;
"my father is a farmer and I need a scholarship" describes the speaker. See _beneficiary.
"""
import re
import unicodedata

from app.services import rule_words as W
from app.services.candidate_filter import canonical_state
from app.services.vocab import CONDITIONS as ALL_CONDITIONS
from app.services.vocab import MINORITY_RELIGIONS, mentions, topics_in

_L = r"\wऀ-ൿ"              # letters; \w alone leaves out Indic vowel signs
_NUKTA = dict.fromkeys((0x93c, 0x9bc, 0xa3c, 0xabc))
_CHILLU = (("ന്‍", "ൻ"), ("ര്‍", "ർ"), ("ല്‍", "ൽ"), ("ള്‍", "ൾ"), ("ണ്‍", "ൺ"))


def _clean(text):
    """One spelling for what people type in several ways."""
    t = (text or "").lower()
    for old, new in _CHILLU:
        t = t.replace(old, new)
    t = unicodedata.normalize("NFC", unicodedata.normalize("NFD", t).translate(_NUKTA))
    t = re.sub("[​-‍﻿]", "", t)
    t = t.replace("ँ", "ं").replace("ઁ", "ં").replace("’", "'").replace("।", ".").replace("॥", ".")
    t = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in t)
    t = re.sub(r"\bb\.ed\b", "bachelor-of-education", t)
    t = re.sub(r"\bph\.? ?d\b\.?", "phd", t)
    t = re.sub(r"(?<=\b[a-z])\.(?=[a-z])", "", t)          # b.tech, b.a, i.t.i
    return " ".join(t.split())


def _any(words):
    """Regex source for a word list. The caller makes sure it starts at the start of a word."""
    parts = []
    for w in sorted({_clean(w) for w in words.split(",")} - {""}, key=len, reverse=True):
        parts.append(re.escape(w[:-1]) if w.endswith("*") else re.escape(w) + rf"(?![{_L}])")
    return "(?:" + "|".join(parts) + ")"


def _words(words):
    return re.compile(rf"(?<![{_L}])" + _any(words))


FEMALE, MALE, TRANSGENDER, YOUNG, CHILD, SENIOR, WIDOW, DISABLED, BPL, STUDENT, PASSED, DOING, WANT, SPEAKER, DENIAL, \
    INCOME, MONTHLY = map(_words, (
        W.FEMALE, W.MALE, W.TRANSGENDER, W.YOUNG, W.CHILD, W.SENIOR, W.WIDOW, W.DISABLED, W.BPL, W.STUDENT, W.PASSED, W.DOING,
        W.WANT, W.SPEAKER, W.DENIAL, W.INCOME, W.MONTHLY))
CATEGORIES, RELIGIONS, CONDITIONS, TOPICS, BARE_TOPICS, ALONE_TOPICS, NEEDS, STATES, GRADES_IN_WORDS, GROUPS = (
    {k: _words(w) for k, w in lists.items()} for lists in (
        W.CATEGORIES, W.RELIGIONS, W.CONDITIONS, W.TOPICS, W.BARE_TOPICS, W.ALONE_TOPICS, W.NEEDS, W.STATES, W.GRADES_IN_WORDS, W.GROUPS))
OCCUPATIONS = {group: (label, _words(w)) for group, (label, w) in W.OCCUPATIONS.items()}
COURSES = [(_words(w), field, level) for w, field, level in W.COURSES]

HUSBAND_DIED = re.compile(rf"(?<![{_L}]){_any(W.HUSBAND)}.{{0,30}}(?<![{_L}]){_any(W.DIED)}")
HUSBAND = _words(W.HUSBAND)
IS_OLD = re.compile(r"\b(?:am|is|are)(?: \w+)? old\b|\bold (?:father|mother|parents?)\b")
BUILDING = re.compile(r"\bhouse|\bhome\b|\bghar\b|\bmakaa?n\b")

# Verb endings and adjectives that agree with the speaker
SELF_FEMALE = re.compile(_clean(
    r"(?:रही|रहती|करती|चाहती|पढ़ती|सकती|कमाती) हू|(?:साल|वर्ष) की (?:\S+ ){0,4}हू|(?:^| )मी .*(?:राहते|शिकते|करते|कमावते)|वर्षांची"
    r"|(?:rahi|rehti|rahti|karti|chahti|padhti|sakti|kamati) (?:hu|hoon|hun)\b|(?:saal|sal) ki (?:\S+ ){0,4}(?:hu|hoon|hun)\b"
    r"|varshan?chi|વર્ષની|(?:ਰਹੀ|ਰਹਿੰਦੀ|ਕਰਦੀ|ਚਾਹੁੰਦੀ|ਪੜ੍ਹਦੀ) ਹਾਂ"))
SELF_MALE = re.compile(_clean(
    r"(?:रहा|रहता|करता|चाहता|पढ़ता|सकता|कमाता) हू|(?:साल|वर्ष) का (?:\S+ ){0,4}हू|(?:^| )मी .*(?:राहतो|शिकतो|करतो|कमावतो)|वर्षांचा"
    r"|(?:raha|rehta|rahta|karta|chahta|padhta|sakta|kamata) (?:hu|hoon|hun)\b|(?:saal|sal) ka (?:\S+ ){0,4}(?:hu|hoon|hun)\b"
    r"|varshan?cha|વર્ષનો|(?:ਰਿਹਾ|ਰਹਿੰਦਾ|ਕਰਦਾ|ਚਾਹੁੰਦਾ|ਪੜ੍ਹਦਾ) ਹਾਂ"))

# Special groups for which naming the group and belonging to it are the same thing in practice
SUBJECT_GROUPS = ("orphan", "ex_serviceman_family", "freedom_fighter_family", "acid_attack_survivor", "refugee", "single_mother", "single_woman",
                  "sanitation_worker_family", "beedi_worker_family", "journalist", "nomadic_tribe", "domestic_violence_survivor")

RELATIVES = [(g, s, re.compile(rf"(?<![{_L}]){_any(W.MY)} (?:[^ ]+ ){{0,4}}?(?P<who>{_any(w)})")) for g, s, w in W.RELATIVES]
ADDRESSED = [(g, s, re.compile(rf"^(?P<who>{_any(w)})")) for g, s, w in W.ADDRESSED]
FOR_AFTER = re.compile(r"(?:^ ?|(?<=.))(?:ke liye|के लिए|के लिये|साठी|sathi|க்காக|కోసం|ಗಾಗಿ|വേണ്ടി|জন্য|માટે|ਲਈ|ਵਾਸਤੇ)")
OWN_HUSBAND = re.compile(rf"(?<![{_L}]){_any(W.MY)} {_any(W.HUSBAND)}")
HE = re.compile(r"\b(?:he|him|his|himself)\b")
MAIN = re.compile(r"^main\b")              # Hindi for "I", but elsewhere in a sentence it may be English
BREAK = re.compile(rf"(?<!\d)[.,;!?]+|[.,;!?]+(?!\d)|(?<![{_L}]){_any(W.CONJUNCTIONS)}")
NOT_BEFORE = re.compile(r"(?:\bnot|\bno|\bnever|n't|\bdont|\bwithout|\bnor)\s+(?:(?:an?|any|the|from|in|have|belong|to)\s+){0,3}$")
NOT_AFTER = re.compile(r"^\s*" + _any(W.NOT_AFTER))

EN_ONES = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen".split())}
EN_TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
EN_NUMBER = re.compile(rf"\b(?:({'|'.join(EN_TENS)})(?:[ -]({'|'.join(list(EN_ONES)[1:10])})\b)?|({'|'.join(EN_ONES)}))\b")
GRADE = re.compile(rf"(?<![{_L}]){_any(W.GRADE)}[ :-]*(1[0-2]|[1-9])(?!\d)"
                   rf"|(?<!\d)(1[0-2]|[1-9])[ -]?(?:[{_L}]{{0,4}} )?{_any(W.GRADE)}|(?<!\d)(1[0-2]|[1-9])(?:वीं|वी)")
AGE = [re.compile(p) for p in (
    rf"(?<![\d.,])(\d{{1,3}})[ -]?{_any(W.YEARS)}(?! ?(?:ago|of experience|experience|back|se\b|pehle|पहले|से))",
    rf"(?<![{_L}]){_any(W.AGE_IS)}[^\d.,]{{0,12}}(\d{{1,3}})(?![\d%])",
    r"(?:\bam|\bi'm|\bis|\bturned) (\d{1,3})(?= *(?:$|[.,;!?]|and\b))",
    r"(?<!\d)(\d{1,3}) k[ia] (?:hu|hoon|hun|hai|ho ga)",
    r"(?:^|, ?)(\d{2})(?= ?(?:,|$))",
)]
SMALL_AMOUNTS = dict(sorted(((_clean(w), n) for w, n in W.SMALL_AMOUNTS.items()), key=lambda x: -len(x[0])))
AMOUNT = re.compile(rf"(?<![{_L}])(\d[\d,]*(?:\.\d+)?|{'|'.join(SMALL_AMOUNTS)}) ?(?:(?P<lakh>{_any(W.LAKH)})|(?P<thousand>{_any(W.THOUSAND)}))?")
PERCENT = re.compile(rf"(?<!\d)(\d{{1,3}}) ?(?:%|{_any(W.PERCENT.split(',', 1)[1])})")

# Capitals only: "start up" is not a state. In Latin-letter Hindi also "up se", "mp ka".
STATE_LETTERS = re.compile(rf"\b({'|'.join(W.STATE_LETTERS)})\b")
STATE_LETTERS_HINDI = re.compile(r"\b(up|mp) (?:se|ka|ki|ke|me|mein)\b")
NOT_A_PLACE = re.compile(r"^(?: \w+)? (?:university|bank)\b")

GREETING = re.compile(rf"^{_any(W.GREETINGS)}[\s.,!?;:-]*")
NAME = re.compile(rf"(?<![{_L}]){_any(W.NAME_IS)}(?: (?!{_any(W.AFTER_NAME)})[^\s.,;!?\d]+){{0,4}}(?: {_any(W.NAME_ENDS)})?")
# "I am Sunita". It only makes merge() distrust facts that no word of the query supports, so a false hit does no harm.
I_AM_NAME = re.compile(r"\b(?:I am|I'm|[Mm]ain?|This is) [A-Z][a-z]+|(?:मैं|मी) \S+ (?:हूँ|हूं|बोल|आहे)")


def empty_profile():
    """A profile in which nothing is known."""
    return {
        "age": None, "occupation": None, "occupation_group": None, "life_stage": None, "has_request": None, "state": None,
        "gender": None, "income_annual_inr": None, "categories": [], "religion": None, "special_groups": [],
        "conditions": [], "household_needs": [], "topics": [], "education_level": None, "field_of_study": None,
        "disability_percentage": None, "is_disabled": None, "is_student": None, "is_farmer": None, "is_widow": None,
        "is_bpl": None, "has_land": None, "family_size": None, "raw_language": "en",
    }


def request_text(query):
    """The cleaned query without greetings and the person's name; "" if no letters are left."""
    t = _clean(query)
    while True:
        shorter = GREETING.sub("", NAME.sub(" ", t).strip(" .,!?;:-"))
        if shorter == t:
            return t if any(c.isalpha() for c in t) else ""
        t = shorter


def _request(query):
    """request_text with English number words as digits."""
    return EN_NUMBER.sub(lambda m: str(EN_ONES[m[3]] if m[3] else EN_TENS[m[1]] + EN_ONES.get(m[2], 0)), request_text(query))


def _stated(words, text):
    """True if the text states one of the words, False if it only denies it, None if it is not there."""
    result = None
    for m in words.finditer(text):
        if not (NOT_BEFORE.search(text[:m.start()]) or NOT_AFTER.search(text[m.end():])):
            return True
        result = False
    return result


# ---- who it is about ----
def _relative(clause):
    """((gender, life stage), match) of the first relative in a clause, or (None, None)."""
    for patterns in (RELATIVES, ADDRESSED):
        hits = [(m.start("who"), -len(m["who"]), i, (g, s), m) for i, (g, s, p) in enumerate(patterns) if (m := p.search(clause))]
        if hits:
            return min(hits, key=lambda h: h[:3])[3:]
    return None, None


def _beneficiary(text):
    """(relative, own_text, relatives_mentioned) for the person who needs the scheme. relative: (gender, life stage), or
    None for the speaker. own_text: the clauses about that person.

    Each clause belongs to the speaker ("I"), to a relative ("my father"), or to whoever the clause before was about.
    The person who needs the scheme is, in this order: the relative something is asked "for"; whoever the first request
    belongs to; the speaker, if any clause is about them; the relative."""
    clauses, current, asking, meant = {}, None, None, None
    for clause in (c.strip() for c in BREAK.split(text) if c.strip()):
        relative, m = _relative(clause)
        speaker = SPEAKER.search(clause) or MAIN.search(clause)
        # "my husband died", "my husband beats me": the clause is about the speaker
        about_speaker = HUSBAND_DIED.search(clause) or (HUSBAND.search(clause) and (GROUPS["single_woman"].search(clause)
                                                        or GROUPS["domestic_violence_survivor"].search(clause)))
        if relative and not about_speaker:
            rest = clause[m.end():]
            owns = rest.startswith("'s")                       # "for my daughter's wedding": the speaker asks
            if not owns and (clause[:m.start()].endswith("for ") or FOR_AFTER.search(rest[:12])):
                current = meant = meant or relative
            elif owns or (speaker and speaker.start() < m.start()):
                current = "speaker"
            else:
                current = relative
        elif relative or speaker:
            current = "speaker"
        who = current or "speaker"
        clauses.setdefault(who, []).append(clause)
        if not asking and (WANT.search(clause) or any(w.search(clause) for w in TOPICS.values())):
            asking = who
    relatives = [who for who in clauses if who != "speaker"]
    who = meant or asking or ("speaker" if "speaker" in clauses or not relatives else relatives[0])
    return None if who == "speaker" else who, " , ".join(clauses.get(who, [])), bool(relatives)


def _gender(relative, own):
    if TRANSGENDER.search(own):
        return "other"
    if relative and relative[0]:
        return relative[0]
    if not relative and OWN_HUSBAND.search(own):
        return "female"
    for female, male in ((FEMALE, MALE),) + (() if relative else ((SELF_FEMALE, SELF_MALE),)):
        f, m = bool(female.search(own)), bool(male.search(own))
        if f or m:
            return None if f and m else "female" if f else "male"
    return None


# ---- places, numbers, study ----
def _states_in(text):
    found = set()
    hits = sorted(((m.start(), m.end(), s) for s, words in STATES.items() for m in words.finditer(text)),
                  key=lambda h: h[0] - h[1])
    taken = []
    for start, end, state in hits:                             # longest first: "west bengal" before "bengal"
        if not any(a < end and start < b for a, b in taken) and not NOT_A_PLACE.search(text[end:]):
            taken.append((start, end))
            found.add(state)
    return found


def _state(query):
    """The state the query names, if it is exactly one."""
    text = NAME.sub(" ", _clean(query))
    found = _states_in(text)
    if query != query.upper():
        found |= {W.STATE_LETTERS[s] for s in STATE_LETTERS.findall(query)}
    found |= {W.STATE_LETTERS[s.upper()] for s in STATE_LETTERS_HINDI.findall(text)}
    return found.pop() if len(found) == 1 else None


def known_state(name):
    """The name used by the matcher for what an LLM may write, such as "Orissa" or "Andaman and Nicobar Islands"."""
    if not isinstance(name, str):
        return None
    found = _states_in(_clean(name))
    return canonical_state(name) or W.STATE_LETTERS.get(name.strip()) or (found.pop() if len(found) == 1 else None)


def _age(text):
    return next((int(m[1]) for pattern in AGE for m in pattern.finditer(text) if 1 <= int(m[1]) <= 110), None)


def _income(text):
    """Yearly income in rupees. Only amounts in the same clause as a word for income: "a loan of 5 lakh" is not one."""
    for clause in re.split(r"(?<!\d)[.,;]+|[.,;]+(?!\d)", text):
        if not INCOME.search(clause):
            continue
        for m in AMOUNT.finditer(clause):
            number = SMALL_AMOUNTS.get(m[1]) or float(m[1].replace(",", ""))
            if m["lakh"] or m["thousand"]:
                number *= 100_000 if m["lakh"] else 1_000
            elif number < 500:
                continue                                       # an age or a count
            return int(number * (12 if MONTHLY.search(clause) else 1))
    return None


def _study(text):
    """(level, field, whether the person is in that class or course now)"""
    level = field = None
    now = False
    m = GRADE.search(text)
    grade = int(next(filter(None, m.groups()))) if m else next((g for g, w in GRADES_IN_WORDS.items() if w.search(text)), None)
    if grade:
        level, now = "primary" if grade <= 5 else "secondary" if grade <= 10 else "higher_secondary", True
    for words, course_field, course_level in COURSES:
        if words.search(text):
            field, level, now = field or course_field, level or course_level, now or bool(DOING.search(text))
    return level, field, now and not PASSED.search(text)


# ---- what they ask for ----
def _topics(text, query):
    asked = {t for t, w in TOPICS.items() if w.search(text)} | set(topics_in(query))
    if WANT.search(text) or len(text.split()) <= 2:
        asked |= {t for t, w in BARE_TOPICS.items() if w.search(text)}
    asked |= {t for t, w in ALONE_TOPICS.items() if w.fullmatch(text)}
    if len(asked) > 1:
        asked.discard("education")                             # கல்வி உதவித்தொகை ("education aid") is a scholarship
    return sorted(asked)


def _language(text):
    for first, lang in ((0x980, "bn"), (0xa00, "pa"), (0xa80, "gu"), (0xb80, "ta"), (0xc00, "te"), (0xc80, "kn"), (0xd00, "ml")):
        if any(first <= ord(c) < first + 0x80 for c in text):
            return lang
    if re.search("[ऀ-ॿ]", text):
        return "mr" if re.search("आहे|मला|माझ|पाहिजे|आम्ही|(?:^| )मी |हवी|हवे|ळ", text) else "hi"
    if re.search(r"\b(?:aahe|ahe|mala|pahije|maz?jh?[aeiy]+)\b", text):
        return "mr"
    return "hi" if re.search(r"\b(?:hai|hu|hoon|chahiye|mujhe|mer[aei]|ka|ki|ke)\b", text) else "en"


def extract(query):
    """The profile that the words of the query support, with the same fields as the LLM's. None and [] = not stated."""
    query = query or ""
    p = empty_profile()
    p["raw_language"] = _language(_clean(query))
    text = _request(query)
    if not text:
        return {**p, "has_request": False}
    relative, own, _ = _beneficiary(text)

    # true of the whole household, whoever the clause is about
    p["state"] = _state(query)
    p["is_bpl"] = _stated(BPL, text)
    p["income_annual_inr"] = _income(text)
    p["categories"] = [c for c, words in CATEGORIES.items() if _stated(words, text)]
    religions = [r for r, words in RELIGIONS.items() if _stated(words, text)]
    p["religion"] = religions[0] if len(religions) == 1 else None
    if p["religion"] in MINORITY_RELIGIONS and "Minority" not in p["categories"]:
        p["categories"].append("Minority")

    # true of the person who needs the scheme
    p["is_widow"] = True if not relative and HUSBAND_DIED.search(text) else _stated(WIDOW, own)
    p["gender"] = "female" if p["is_widow"] else _gender(relative, own)
    p["age"] = _age(own)
    p["is_disabled"] = _stated(DISABLED, own)
    if p["is_disabled"] and (m := PERCENT.search(own)):
        p["disability_percentage"] = int(m[1])
    p["education_level"], p["field_of_study"], in_course = _study(own)
    p["is_student"] = in_course or _stated(STUDENT, own)
    for group, (label, words) in OCCUPATIONS.items():
        if _stated(words, own):
            p["occupation"], p["occupation_group"] = label, group
            break
    farmer = _stated(OCCUPATIONS["farmer"][1], own)
    p["is_farmer"] = farmer if farmer is False or p["occupation_group"] == "farmer" else None
    if p["is_student"] and not p["occupation_group"]:
        p["occupation"] = p["occupation_group"] = "student"
    p["conditions"] = [c for c in ALL_CONDITIONS       # the rarer ones have English and Hindi words only
                       if (_stated(CONDITIONS[c], own) if c in CONDITIONS else mentions(query, c))]
    p["special_groups"] = [g for g in SUBJECT_GROUPS if mentions(query, g) or (g in GROUPS and GROUPS[g].search(text))]
    if p["age"] is None:
        stage = relative[1] if relative else None
        if stage is None and (_stated(SENIOR, own) or (IS_OLD.search(own) and not BUILDING.search(own))):
            stage = "senior"
        at_school = p["education_level"] in ("primary", "secondary", "higher_secondary") and p["is_student"]
        adult = (FEMALE.search(own) or MALE.search(own) or p["occupation_group"] not in (None, "student")
                 or p["education_level"] or p["field_of_study"])
        p["life_stage"] = stage or ("child" if CHILD.search(own) else "young" if YOUNG.search(own) or at_school
                                    else "adult" if adult else None)

    p["topics"] = _topics(text, query)
    p["household_needs"] = [n for n, words in NEEDS.items() if words.search(text)]
    p["has_request"] = any(v not in (None, [], False) for k, v in p.items() if k != "raw_language")
    return p


# ---- checking the LLM ----
_DECISIVE = ("is_widow", "is_bpl", "is_disabled", "religion")        # the words win, whatever the LLM said
_FILL = ("age", "gender", "income_annual_inr", "disability_percentage", "conditions", "special_groups")
_FILL_IF_ONE_PERSON = ("life_stage", "education_level", "field_of_study", "is_student", "is_farmer")


def merge(profile, query):
    """An LLM profile, corrected by the words of the query."""
    query = query or ""
    p, rules, text = {**empty_profile(), **(profile or {})}, extract(query), _request(query)
    relatives = _beneficiary(text)[2]
    for key in ("categories", "special_groups", "conditions", "topics", "household_needs"):
        p[key] = list(p[key]) if isinstance(p[key], list) else []

    if NAME.search(_clean(query)) or I_AM_NAME.search(query):
        # Without a word that supports them, these could only have been guessed from the name
        p["gender"], p["religion"] = rules["gender"], rules["religion"]
        p["categories"] = [c for c in p["categories"] if c in rules["categories"] or c == "BPL"]
        if "Minority" not in rules["categories"]:
            p["special_groups"] = [g for g in p["special_groups"] if g != "minority_religion"]
    if not DENIAL.search(text):
        for key in ("is_bpl", "is_widow", "is_farmer", "is_student", "is_disabled"):
            if p[key] is False:
                p[key] = None                # a "false" with no negation in the query is an invented fact

    for key in _DECISIVE:
        if rules[key] is not None:
            p[key] = rules[key]
    if rules["is_bpl"] is False:
        p["categories"] = [c for c in p["categories"] if c != "BPL"]
    p["categories"] = list(dict.fromkeys(p["categories"] + rules["categories"]))
    p["state"] = rules["state"] or known_state(p["state"])
    if rules["gender"] and (rules["gender"] == "other" or rules["is_widow"] or not relatives):
        p["gender"] = rules["gender"]
    elif p["gender"] == "male" and not relatives and not HE.search(text):
        # LLMs take drivers, builders and farmers for men. A wrong "male" hides every scheme for women, while an
        # unknown gender hides nothing.
        p["gender"] = None
    for key in _FILL + (() if relatives else _FILL_IF_ONE_PERSON):
        if p[key] in (None, []):
            p[key] = rules[key]
    if not relatives and rules["occupation_group"]:
        if not p["occupation"] and not p["occupation_group"]:
            p["occupation"], p["occupation_group"] = rules["occupation"], rules["occupation_group"]
        elif p["occupation_group"] in ("unorganised_worker", "other"):
            p["occupation_group"] = rules["occupation_group"]      # "street vendor" says more than the LLM's catch-all
    if not p["topics"] and not p["household_needs"]:
        p["topics"], p["household_needs"] = rules["topics"], rules["household_needs"]
    elif "loan" in p["topics"] and "loan" in rules["topics"]:
        p["topics"] = [t for t in p["topics"] if t != "education"]     # an education loan is a loan, not any school scheme
    return p
