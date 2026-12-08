"""
app/services/voice_profile_service.py

Best-effort extraction of an eligibility profile (gender, age, state,
occupation, caste, BPL, income, disability) from a free-text sentence the
user spoke or typed (already transcribed by voice_service.py). This is deliberately a
plain rule-based parser, not an LLM call — the inputs are short first-person
sentences ("I am a 21 year old woman...") and a keyword/regex approach is
fast, has zero extra infra cost, and is easy to extend per language.

Feeds app/services/matching_service.py's UserProfile, which drives the
strict eligibility filter in POST /schemes/voice-search — a scheme is only
returned when every rule it has is satisfied by what the user said.
Keywords cover English, Hindi and Marathi for every field; gender and age
also cover the other 7 supported languages.

Hindi, Marathi and Gujarati transcripts are first passed through respell(),
which puts right the spellings the speech model produces for words the
rules look for ("लाक" -> "लाख", "बावन साल" -> "52 साल"). Measured with
scripts/eval_voice.py; numbers in reports/voice_eval.md.
"""

import logging
import re
import unicodedata
from functools import lru_cache

logger = logging.getLogger(__name__)

# Gender keyword lists, best-effort per supported language. Matched as
# whole-word/substring checks against the lowercased transcript. Female
# checked before male in parse_profile so a sentence mentioning both (e.g.
# "not a boy, a girl") — an edge case we don't try to resolve — picks the
# first list checked; not perfect, good enough for a free-text hint.
FEMALE_WORDS: dict[str, list[str]] = {
    "en": ["woman", "female", "girl", "daughter", "wife", "mother", "lady"],
    "hi": ["महिला", "औरत", "लड़की", "स्त्री", "बेटी", "पत्नी"],
    "mr": ["महिला", "स्त्री", "मुलगी", "बायको"],
    "ta": ["பெண்", "பெண்மணி", "மகள்"],
    "te": ["మహిళ", "స్త్రీ", "అమ్మాయి", "కూతురు"],
    "kn": ["ಮಹಿಳೆ", "ಹೆಣ್ಣು", "ಹುಡುಗಿ", "ಮಗಳು"],
    "ml": ["സ്ത്രീ", "പെൺകുട്ടി", "സ്ത്രീയാണ്", "മകൾ"],
    "bn": ["মহিলা", "নারী", "মেয়ে", "কন্যা"],
    "gu": ["મહિલા", "સ્ત્રી", "છોકરી", "દીકરી"],
    "pa": ["ਔਰਤ", "ਕੁੜੀ", "ਇਸਤਰੀ", "ਧੀ"],
}

MALE_WORDS: dict[str, list[str]] = {
    "en": ["man", "male", "boy", "son", "husband", "father"],
    "hi": ["पुरुष", "आदमी", "लड़का", "बेटा", "पति"],
    "mr": ["पुरुष", "माणूस", "मुलगा", "नवरा"],
    "ta": ["ஆண்", "ஆண்மகன்", "மகன்"],
    "te": ["పురుషుడు", "మగవాడు", "అబ్బాయి", "కొడుకు"],
    "kn": ["ಪುರುಷ", "ಗಂಡು", "ಹುಡುಗ", "ಮಗ"],
    "ml": ["പുരുഷൻ", "ആൺകുട്ടി", "മകൻ"],
    "bn": ["পুরুষ", "ছেলে", "পুত্র"],
    "gu": ["પુરુષ", "છોકરો", "દીકરો"],
    "pa": ["ਆਦਮੀ", "ਮੁੰਡਾ", "ਪੁਰਖ", "ਪੁੱਤਰ"],
}

# Age-unit words used near a number ("21 year old", "25 साल", "45 वर्षांचा").
# Kept broad on purpose — used only to disambiguate which number in the
# sentence is the age when more than one number is present.
AGE_UNIT_WORDS = [
    "year", "years", "yr",
    "साल", "वर्ष", "वर्षा", "वर्षांची", "वर्षांचा", "वर्षांचे",
    "वयस्सुள்ள", "வயது",
    "సంవత్సరాల", "వయస్సు",
    "ವರ್ಷದ", "ವಯಸ್ಸಿನ",
    "വയസ്സുള്ള", "വയസ്സ്",
    "বছর", "বয়সী",
    "વર્ષની", "વર્ષનો", "ઉંમર",
    "ਸਾਲ", "ਉਮਰ",
]

# English/Hindi/Marathi number words -> digits. Whisper often normalizes
# spoken numbers into digits already (e.g. "twenty one" -> "21"), but this
# covers the cases where it doesn't, for the 3 languages exercised in the
# required end-to-end proof (English, Hindi, + one more = Marathi).
_EN_ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_EN_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}


def _words_to_int_en(text: str) -> int | None:
    """Parses a run like 'twenty one' or 'forty-five' into 45. Returns None
    if the run doesn't look like an age-shaped number word sequence."""
    tokens = re.split(r"[\s-]+", text.lower().strip())
    tokens = [t for t in tokens if t]
    if not tokens:
        return None
    if len(tokens) == 1:
        if tokens[0] in _EN_ONES:
            return _EN_ONES[tokens[0]]
        if tokens[0] in _EN_TENS:
            return _EN_TENS[tokens[0]]
        return None
    if len(tokens) == 2 and tokens[0] in _EN_TENS and tokens[1] in _EN_ONES:
        return _EN_TENS[tokens[0]] + _EN_ONES[tokens[1]]
    return None


_EN_NUMBER_WORD_RE = re.compile(
    r"\b((?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)"
    r"(?:[\s-]+(?:one|two|three|four|five|six|seven|eight|nine))?"
    r"|(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen))\b",
    re.IGNORECASE,
)

# Hindi/Marathi number words (1-100, shared across both languages in Devanagari)
_HI_MR_NUMBERS = {
    "अठारह": 18, "उन्नीस": 19, "बीस": 20, "इक्कीस": 21, "बाईस": 22,
    "तेईस": 23, "चौबीस": 24, "पच्चीस": 25, "छब्बीस": 26, "सत्ताईस": 27,
    "अठ्ठाईस": 28, "उनतीस": 29, "तीस": 30, "पैंतीस": 35, "चालीस": 40,
    "पैंतालीस": 45, "पचास": 50, "पचपन": 55, "साठ": 60, "सत्तर": 70,
    "अस्सी": 80, "नब्बे": 90,
}
_HI_MR_NUM_RE = re.compile("|".join(re.escape(k) for k in sorted(_HI_MR_NUMBERS, key=len, reverse=True)))


def _extract_age(text: str, skip_spans: list[tuple[int, int]] = ()) -> int | None:
    """Finds a plausible human age (1-119) in `text`. Prefers a number that
    sits next to an age-unit word (e.g. 'year old', 'साल'); falls back to
    the first plausible standalone number if no unit word is found."""
    lowered = text.lower()

    def _taken(span: tuple[int, int]) -> bool:
        # Numbers already claimed by the income parser ("50 thousand per
        # year") must never be re-read as an age.
        return any(s <= span[0] < e for s, e in skip_spans)

    # 1) digit + unit word nearby, e.g. "21 year old", "25 साल"
    for match in re.finditer(r"\b(\d{1,3})\b", text):
        if _taken(match.span()):
            continue
        start, end = match.span()
        window = lowered[max(0, start - 20):min(len(text), end + 25)]
        if any(unit.lower() in window for unit in AGE_UNIT_WORDS):
            value = int(match.group(1))
            if 1 <= value <= 119:
                return value

    # 2) English number words + unit word nearby, e.g. "twenty one years old"
    for match in _EN_NUMBER_WORD_RE.finditer(text):
        if _taken(match.span()):
            continue
        start, end = match.span()
        window = lowered[max(0, start - 5):min(len(text), end + 25)]
        if any(unit.lower() in window for unit in AGE_UNIT_WORDS if unit.isascii()):
            value = _words_to_int_en(match.group(1))
            if value is not None and 1 <= value <= 119:
                return value

    # 3) Hindi/Marathi number words + unit word nearby
    for match in _HI_MR_NUM_RE.finditer(text):
        if _taken(match.span()):
            continue
        start, end = match.span()
        window = text[max(0, start - 5):min(len(text), end + 15)]
        if any(unit in window for unit in AGE_UNIT_WORDS if not unit.isascii()):
            return _HI_MR_NUMBERS[match.group(0)]

    # 4) No unit word found anywhere — fall back to the first bare digit
    # number in a plausible age range, still requiring 2-3 digits so we
    # don't mistake "1" (as in "I have 1 child") for an age.
    for match in re.finditer(r"\b(\d{2,3})\b", text):
        if _taken(match.span()):
            continue
        value = int(match.group(1))
        if 1 <= value <= 119:
            return value

    return None


def _has_word(lowered: str, word: str) -> bool:
    """Latin-script keywords are matched as whole words, so "son" doesn't
    fire inside "person" or "man" inside "manager". Indic-script keywords
    stay plain substring checks — `\\b` is unreliable around combining
    vowel signs, and those words carry inflected suffixes anyway."""
    word = word.lower()
    if word.isascii():
        return re.search(rf"(?<![a-z]){re.escape(word)}(?![a-z])", lowered) is not None
    return word in lowered


TRANSGENDER_WORDS = ["transgender", "trans woman", "trans man", "third gender", "kinnar", "hijra", "eunuch",
                     "किन्नर", "ट्रांसजेंडर", "तृतीयपंथी", "तृतीय लिंग"]


def _extract_gender(text: str, language: str) -> str | None:
    # Tamil "ஆண்டு" (year) contains "ஆண்" (male)
    lowered = text.lower().replace("ஆண்டு", " ")
    # Checked first: "transgender woman" must not fall through to "woman".
    if any(_has_word(lowered, w) for w in TRANSGENDER_WORDS):
        return "transgender"
    female_words = FEMALE_WORDS.get(language, []) + (FEMALE_WORDS["en"] if language != "en" else [])
    male_words = MALE_WORDS.get(language, []) + (MALE_WORDS["en"] if language != "en" else [])

    for word in female_words:
        if _has_word(lowered, word):
            return "female"
    for word in male_words:
        if _has_word(lowered, word):
            return "male"
    return None


# ── Occupation ──────────────────────────────────────────────────────────
# Canonical values match the strings used in schemes.eligibility_rules
# ["occupations"] (after matching_service.normalize_occupation), so a parsed
# occupation can be compared directly against a scheme's list. Occupations
# that no published scheme targets (driver, teacher, …) are still detected:
# knowing someone IS a driver lets the matcher rule out farmer-only schemes
# instead of treating the occupation as unknown.
OCCUPATION_WORDS: dict[str, list[str]] = {
    "farmer": ["farmer", "farming", "kisan", "cultivator", "agriculture", "agricultural labourer",
               "किसान", "खेती", "कृषक", "शेतकरी", "शेती"],
    "fisherman": ["fisherman", "fishermen", "fisher", "fisherwoman", "fish farmer", "fishing",
                  "मछुआरा", "मछुआरे", "मछली पालन", "मच्छीमार", "कोळी"],
    "student": ["student", "studying", "i study", "college", "school", "university",
                "छात्र", "छात्रा", "विद्यार्थी", "विद्यार्थिनी", "पढ़ता", "पढ़ती", "पढ़ाई", "शिकतो", "शिकते"],
    "business owner": ["business", "businessman", "businesswoman", "entrepreneur", "shopkeeper", "shop owner",
                       "self employed", "self-employed", "startup",
                       "व्यापार", "व्यापारी", "व्यवसाय", "दुकान", "उद्यमी", "धंदा", "उद्योजक"],
    # Bare "construction" is deliberately absent — "loan for house
    # construction" is a need, not an occupation.
    "construction worker": ["construction worker", "construction labourer", "construction labour", "mason",
                            "building worker",
                            "निर्माण मजदूर", "बांधकाम कामगार", "राजमिस्त्री"],
    "sanitation worker": ["sanitation worker", "sanitation", "safai karmachari", "safai karamchari", "sweeper",
                          "सफाई कर्मचारी", "सफाई कामगार", "सफाई"],
    "tailor": ["tailor", "tailoring", "stitching", "silai", "दर्जी", "सिलाई", "शिंपी", "शिवणकाम", "शिलाई",
               "સિલાઈ", "સીવણ", "દરજી"],
    "government employee": ["government employee", "govt employee", "government job", "government servant",
                            "सरकारी कर्मचारी", "सरकारी नौकरी", "शासकीय कर्मचारी"],
    "ex-serviceman": ["ex-serviceman", "ex serviceman", "ex-army", "retired army", "veteran", "retired soldier",
                      "पूर्व सैनिक", "माजी सैनिक"],
    "engineer": ["engineer", "इंजीनियर", "अभियंता"],
    "folk artist": ["folk artist", "folk singer", "folk dancer", "लोक कलाकार", "लोककलाकार"],
    # Detected-but-untargeted occupations (see note above).
    "driver": ["driver", "ड्राइवर", "चालक"],
    "teacher": ["teacher", "शिक्षक", "अध्यापक"],
    "labourer": ["labourer", "laborer", "daily wage", "mazdoor", "मजदूर", "मज़दूर", "कामगार"],
    "domestic worker": ["domestic worker", "maid", "घरेलू कामगार", "घरकाम"],
    "street vendor": ["street vendor", "hawker", "रेहड़ी", "फेरीवाला"],
    "homemaker": ["homemaker", "housewife", "गृहिणी"],
    "unemployed": ["unemployed", "jobless", "no job", "बेरोजगार", "बेरोज़गार"],
}


def _extract_occupations(text: str) -> list[str]:
    lowered = text.lower()
    found: list[str] = []
    for occupation, words in OCCUPATION_WORDS.items():
        if occupation == "farmer" and re.search(r"fish\s+farm", lowered):
            # "fish farmer" is a fisherman, not a land-cultivating farmer —
            # only count farmer if it also appears on its own elsewhere.
            if not any(_has_word(re.sub(r"fish\s+farm\w*", "", lowered), w) for w in words):
                continue
        if any(_has_word(lowered, w) for w in words):
            found.append(occupation)
    return found


# ── State / UT ──────────────────────────────────────────────────────────
# Canonical names match schemes.eligibility_rules["states"]. Devanagari
# aliases cover Hindi + Marathi transcripts.
STATE_NAMES: dict[str, list[str]] = {
    "Andhra Pradesh": ["andhra pradesh", "andhra", "आंध्र प्रदेश"],
    "Arunachal Pradesh": ["arunachal pradesh", "arunachal", "अरुणाचल"],
    "Assam": ["assam", "असम", "आसाम"],
    "Bihar": ["bihar", "बिहार"],
    "Chhattisgarh": ["chhattisgarh", "chattisgarh", "छत्तीसगढ़", "छत्तीसगड"],
    "Goa": ["goa", "गोवा"],
    "Gujarat": ["gujarat", "गुजरात"],
    "Haryana": ["haryana", "हरियाणा"],
    "Himachal Pradesh": ["himachal pradesh", "himachal", "हिमाचल"],
    "Jharkhand": ["jharkhand", "झारखंड"],
    "Karnataka": ["karnataka", "कर्नाटक"],
    "Kerala": ["kerala", "केरल", "केरळ"],
    "Madhya Pradesh": ["madhya pradesh", "मध्य प्रदेश", "मध्यप्रदेश"],
    "Maharashtra": ["maharashtra", "महाराष्ट्र"],
    "Manipur": ["manipur", "मणिपुर"],
    "Meghalaya": ["meghalaya", "मेघालय"],
    "Mizoram": ["mizoram", "मिजोरम"],
    "Nagaland": ["nagaland", "नागालैंड"],
    "Odisha": ["odisha", "orissa", "ओडिशा", "ओड़िशा"],
    "Punjab": ["punjab", "पंजाब"],
    "Rajasthan": ["rajasthan", "राजस्थान"],
    "Sikkim": ["sikkim", "सिक्किम"],
    "Tamil Nadu": ["tamil nadu", "tamilnadu", "तमिलनाडु", "तमिल नाडु"],
    "Telangana": ["telangana", "तेलंगाना"],
    "Tripura": ["tripura", "त्रिपुरा"],
    "Uttar Pradesh": ["uttar pradesh", "उत्तर प्रदेश"],
    "Uttarakhand": ["uttarakhand", "uttaranchal", "उत्तराखंड"],
    "West Bengal": ["west bengal", "bengal", "पश्चिम बंगाल", "बंगाल"],
    "Andaman and Nicobar Islands": ["andaman", "अंडमान"],
    "Chandigarh": ["chandigarh", "चंडीगढ़"],
    "Dadra and Nagar Haveli and Daman and Diu": ["dadra", "daman", "दमन"],
    "Delhi": ["delhi", "दिल्ली"],
    "Jammu and Kashmir": ["jammu", "kashmir", "जम्मू", "कश्मीर"],
    "Ladakh": ["ladakh", "लद्दाख"],
    "Lakshadweep": ["lakshadweep", "लक्षद्वीप"],
    "Puducherry": ["puducherry", "pondicherry", "पुडुचेरी", "पांडिचेरी"],
}


def _extract_state(text: str) -> str | None:
    lowered = text.lower()
    # Longest alias first, so "west bengal" wins over "bengal" and
    # "uttar pradesh" can't be shadowed by a shorter name.
    aliases = sorted(
        ((alias, state) for state, names in STATE_NAMES.items() for alias in names),
        key=lambda pair: len(pair[0]),
        reverse=True,
    )
    for alias, state in aliases:
        if _has_word(lowered, alias):
            return state
    return None


# ── Social category (caste) + BPL ───────────────────────────────────────
# Values match schemes.eligibility_rules["categories"]: SC / ST / OBC /
# General for caste, and the separate "BPL" economic marker. Acronyms are
# matched case-sensitively so "B.Sc" or "1st" can't read as SC / ST.
CASTE_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("ST", re.compile(r"\bST\b|(?i:\bst\s+(?:category|caste|community)\b|scheduled\s+tribes?|\btribal\b|adivasi)"
                      r"|अनुसूचित जनजाति|अनुसूचित जमाती|आदिवासी|एसटी")),
    ("SC", re.compile(r"\bSC\b|(?i:\bsc\s+(?:category|caste|community)\b|scheduled\s+caste?s?|\bdalit\b)"
                      r"|अनुसूचित जाति|अनुसूचित जाती|दलित|एससी")),
    ("OBC", re.compile(r"\b(?:OBC|EBC)\b|(?i:\bobc\b|backward\s+class(?:es)?)"
                       r"|ओबीसी|पिछड़ा वर्ग|पिछड़ी जाति|इतर मागास")),
    ("General", re.compile(r"(?i:general\s+(?:category|caste)|open\s+category)"
                           r"|सामान्य वर्ग|सामान्य श्रेणी|खुला प्रवर्ग")),
]

BPL_PATTERN = re.compile(
    r"\bBPL\b|below\s+(the\s+)?poverty\s+line|antyodaya|बीपीएल|गरीबी रेखा|दारिद्र्य रेषा|अंत्योदय",
    re.IGNORECASE | re.UNICODE,
)


def _extract_caste(text: str) -> str | None:
    for caste, pattern in CASTE_PATTERNS:
        if pattern.search(text):
            return caste
    return None


def _extract_bpl(text: str) -> bool | None:
    if not BPL_PATTERN.search(text):
        return None
    return not _negated(text, BPL_PATTERN)


# ── Disability ──────────────────────────────────────────────────────────
DISABILITY_PATTERN = re.compile(
    r"disab|handicap|divyang|differently[\s-]abled|wheelchair|\bblind\b|\bdeaf\b"
    r"|दिव्यांग|विकलांग|अपंग|दृष्टिहीन",
    re.IGNORECASE | re.UNICODE,
)
_NEGATION = re.compile(r"\b(no|not|without|don'?t have|do not have)\b|नहीं|नाही", re.IGNORECASE | re.UNICODE)


def _negated(text: str, pattern: re.Pattern) -> bool:
    """True when the first hit of `pattern` has a negation just before it
    ("I am not disabled", "no disability", "विकलांग नहीं") or just after it
    for Hindi/Marathi word order."""
    match = pattern.search(text)
    before = text[max(0, match.start() - 15):match.start()]
    after = text[match.end():match.end() + 12]
    return bool(_NEGATION.search(before)) or bool(re.search(r"नहीं|नाही", after))


def _extract_disability(text: str) -> bool | None:
    if not DISABILITY_PATTERN.search(text):
        return None
    return not _negated(text, DISABILITY_PATTERN)


# ── Annual income ───────────────────────────────────────────────────────
_MULTIPLIERS = {
    "lakh": 100_000, "lakhs": 100_000, "lac": 100_000, "lacs": 100_000, "लाख": 100_000, "लाक": 100_000, "લાખ": 100_000,
    "thousand": 1_000, "k": 1_000, "hazar": 1_000, "hazaar": 1_000, "हज़ार": 1_000, "हजार": 1_000, "હજાર": 1_000,
    "crore": 10_000_000, "crores": 10_000_000, "करोड़": 10_000_000,
}
_SPOKEN_AMOUNTS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "डेढ़": 1.5, "ढाई": 2.5, "दीड": 1.5, "अडीच": 2.5,
}
_AMOUNT_RE = re.compile(
    r"(?P<cur>₹|rs\.?|inr|rupees?)?\s*"
    r"(?P<num>\d+(?:[.,]\d+)*|" + "|".join(re.escape(w) for w in _SPOKEN_AMOUNTS) + r")"
    r"\s*(?P<mult>" + "|".join(re.escape(m) for m in sorted(_MULTIPLIERS, key=len, reverse=True)) + r")?"
    r"(?![a-z])\s*(?P<cur2>rupees?|rs\.?|₹|रुप[^\s.,;!?]{0,5}|ર[ુૂ]પ[^\s.,;!?]{0,5})?",
    re.IGNORECASE | re.UNICODE,
)
INCOME_WORDS = ["income", "earn", "earning", "earnings", "salary", "kamai", "aay",
                "आय", "आमदनी", "कमाई", "कमाता", "कमाती", "वेतन", "तनख्वाह", "उत्पन्न", "पगार", "कमावतो", "कमावते"]
MONTHLY_WORDS = ["month", "monthly", "महीना", "महीने", "मासिक", "महिना", "महिन्याला", "महिन्याचे", "મહિને", "મહિના", "માસિક"]
YEARLY_WORDS = ["year", "annual", "सालाना", "वार्षिक", "साल", "वर्ष", "વાર્ષિક", "વર્ષ"]
_CLAUSE_BREAK = re.compile(r"[.,;!?।]| and | और | आणि | અને ")
NO_INCOME = re.compile(r"\b(no|zero)\s+income\b|कोई आय नहीं|आय नहीं|उत्पन्न नाही", re.IGNORECASE | re.UNICODE)


def _extract_income(text: str) -> tuple[int | None, list[tuple[int, int]]]:
    """Returns (annual income in ₹, spans of the text it consumed). An
    amount counts as income only if it carries a currency marker or a
    lakh/thousand multiplier, or sits right after an income word — so a
    bare "40" stays available for the age parser. Monthly amounts
    ("15000 per month") are annualised."""
    if NO_INCOME.search(text):
        return 0, []
    lowered = text.lower()
    for match in _AMOUNT_RE.finditer(text):
        num_text = match.group("num")
        if num_text.lower() in _SPOKEN_AMOUNTS and not match.group("mult"):
            continue  # "one" / "दो" on their own are not money
        before = lowered[max(0, match.start() - 30):match.start()]
        has_marker = bool(match.group("cur") or match.group("cur2") or match.group("mult"))
        near_income_word = any(_has_word(before, w) for w in INCOME_WORDS)
        if not (has_marker or near_income_word):
            continue
        try:
            value = _SPOKEN_AMOUNTS.get(num_text.lower()) or float(num_text.replace(",", ""))
        except ValueError:
            continue
        mult = match.group("mult")
        if mult:
            value *= _MULTIPLIERS[mult.lower()]
        if value < 100 and not mult:
            continue  # "income is in 2 parts" etc. — not a plausible amount
        # "8000 a month", and "महीने में 8 हज़ार" / "મહિને 8 હજાર" where the word comes first
        after = lowered[match.end():match.end() + 25]
        clause = _CLAUSE_BREAK.split(lowered[max(0, match.start() - 40):match.start()])[-1]
        if any(w in after for w in MONTHLY_WORDS) or (
                any(w in clause for w in MONTHLY_WORDS) and not any(w in clause + after for w in YEARLY_WORDS)):
            value *= 12
        return int(value), [match.span()]
    return None, []


# ── Spellings of the speech model ───────────────────────────────────────
# Whisper writes Hindi, Marathi and Gujarati the way they sound, so a word
# that was heard correctly often arrives misspelt: "लाक" for "लाख", "चात्र"
# for "छात्र", "महराष्ट्रा", "ખેડુત", "तमिल नाडु" in two words, "बावन साल"
# for "52 साल". respell() rewrites such words to the spelling the word lists
# know, before any rule reads the text. Text that is already spelt as the
# lists expect, and all Latin-script text, is left as it is.

_VIRAMA = "्"
_FOLD = {"ँ": "ं", "ी": "ि", "ू": "ु", "ई": "इ", "ऊ": "उ",
         "ख": "क", "घ": "ग", "छ": "च", "झ": "ज", "ठ": "ट", "ढ": "ड", "थ": "त", "ध": "द", "फ": "प", "भ": "ब",
         "ङ": "न", "ञ": "न", "श": "स", "ष": "स"}
_DROPPED = {"़", "\u200c", "\u200d"}


def _indic(ch: str) -> bool:
    return "\u0900" <= ch <= "\u097f" or "\u0a80" <= ch <= "\u0aff" or ch in "\u200c\u200d"


def _is_consonant(ch: str) -> bool:
    return "क" <= ch <= "ह"


def _fold(text: str) -> tuple[str, list[int]]:
    """`text` as it sounds, without spaces: long and short vowels, aspirated
    and plain consonants, श/ष/स, doubled consonants and the ways of writing
    a nasal are made one. Gujarati letters are
    moved onto the Devanagari ones. Also returns, for every letter kept,
    its position in `text`."""
    letters, places = [], []
    for at, ch in enumerate(unicodedata.normalize("NFC", text)):
        if "\u0a80" <= ch <= "\u0aff":
            ch = chr(ord(ch) - 0x180)
        if ch.isspace() or ch in _DROPPED:
            continue
        letters.append(_FOLD.get(ch, ch))
        places.append(at)
    out, where, k = [], [], 0
    while k < len(letters):
        ch = letters[k]
        if k + 2 < len(letters) and letters[k + 1] == _VIRAMA and _is_consonant(ch):
            if letters[k + 2] == ch:                       # च्च -> च
                k += 2
                continue
            if ch in "नमण" and _is_consonant(letters[k + 2]):  # कुटुम्ब -> कुटुंब
                out.append("ं")
                where.append(places[k])
                k += 2
                continue
        out.append(ch)
        where.append(places[k])
        k += 1
    return "".join(out), where


def _light(text: str) -> str:
    """Spelling differences that are not mistakes: spaces, nukta, joiners."""
    return "".join(ch for ch in unicodedata.normalize("NFC", text) if not ch.isspace() and ch not in _DROPPED)


def _script(text: str) -> str:
    return "gu" if "\u0a80" <= text[0] <= "\u0aff" else "deva"


def _number_words(words: str, first: int = 1) -> dict[str, int]:
    return {word: first + i for i, word in enumerate(words.split())}


_NUMBER_WORDS = {
    "deva": [_number_words(  # Hindi
        "एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
        "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस "
        "इकतालीस बयालीस तैंतालीस चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ "
        "इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी अस्सी "
        "इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"),
        _number_words(  # Marathi
        "एक दोन तीन चार पाच सहा सात आठ नऊ दहा अकरा बारा तेरा चौदा पंधरा सोळा सतरा अठरा एकोणीस वीस "
        "एकवीस बावीस तेवीस चोवीस पंचवीस सव्वीस सत्तावीस अठ्ठावीस एकोणतीस तीस एकतीस बत्तीस तेहतीस चौतीस पस्तीस छत्तीस सदतीस अडतीस एकोणचाळीस चाळीस "
        "एकेचाळीस बेचाळीस त्रेचाळीस चव्वेचाळीस पंचेचाळीस सेहेचाळीस सत्तेचाळीस अठ्ठेचाळीस एकोणपन्नास पन्नास एक्कावन्न बावन्न त्रेपन्न चोपन्न पंचावन्न छप्पन्न "
        "सत्तावन्न अठ्ठावन्न एकोणसाठ साठ एकसष्ट बासष्ट त्रेसष्ट चौसष्ट पासष्ट सहासष्ट सदुसष्ट अडुसष्ट एकोणसत्तर सत्तर एकाहत्तर बाहत्तर त्र्याहत्तर चौऱ्याहत्तर "
        "पंचाहत्तर शहात्तर सत्त्याहत्तर अठ्ठ्याहत्तर एकोणऐंशी ऐंशी एक्याऐंशी ब्याऐंशी त्र्याऐंशी चौऱ्याऐंशी पंच्याऐंशी शहाऐंशी सत्त्याऐंशी अठ्ठ्याऐंशी एकोणनव्वद नव्वद "
        "एक्याण्णव ब्याण्णव त्र्याण्णव चौऱ्याण्णव पंच्याण्णव शहाण्णव सत्त्याण्णव अठ्ठ्याण्णव नव्याण्णव")],
    "gu": [_number_words(
        "એક બે ત્રણ ચાર પાંચ છ સાત આઠ નવ દસ અગિયાર બાર તેર ચૌદ પંદર સોળ સત્તર અઢાર ઓગણીસ વીસ "
        "એકવીસ બાવીસ ત્રેવીસ ચોવીસ પચ્ચીસ છવ્વીસ સત્તાવીસ અઠ્ઠાવીસ ઓગણત્રીસ ત્રીસ એકત્રીસ બત્રીસ તેત્રીસ ચોત્રીસ પાંત્રીસ છત્રીસ સાડત્રીસ આડત્રીસ ઓગણચાલીસ ચાલીસ "
        "એકતાલીસ બેતાલીસ ત્રેતાલીસ ચુંમાલીસ પિસ્તાલીસ છેતાલીસ સુડતાલીસ અડતાલીસ ઓગણપચાસ પચાસ એકાવન બાવન ત્રેપન ચોપન પંચાવન છપ્પન સત્તાવન અઠ્ઠાવન ઓગણસાઠ સાઠ "
        "એકસઠ બાસઠ ત્રેસઠ ચોસઠ પાંસઠ છાસઠ સડસઠ અડસઠ ઓગણસિત્તેર સિત્તેર એકોતેર બોતેર તોતેર ચુમોતેર પંચોતેર છોતેર સિત્યોતેર ઇઠ્યોતેર ઓગણએંસી એંસી "
        "એક્યાસી બ્યાસી ત્યાસી ચોર્યાસી પંચાસી છ્યાસી સત્યાસી અઠ્યાસી નેવ્યાસી નેવું એકાણું બાણું ત્રાણું ચોરાણું પંચાણું છન્નું સત્તાણું અઠ્ઠાણું નવ્વાણું")],
}
# A number word is only read as a number in front of one of these: years
# (then only from 15 up, "एक साल से" is a duration, not an age) or money.
_YEAR_UNITS = {"deva": ["साल", "वर्ष", "बरस"], "gu": ["વર્ષ"]}
_MONEY_UNITS = {"deva": ["हजार", "लाख"], "gu": ["હજાર", "લાખ"]}
_MIN_AGE_IN_WORDS = 15


_SIGNS = set("ािुेैोौृॅॉंः्")                          # a slip here keeps the word recognisable
_ALIKE = {frozenset(pair) for pair in ("कग", "चज", "तद", "पब", "टड", "टत", "डद", "णन", "ळल")}


def _weight(a: str, b: str = "") -> int:
    """Cost of writing `a` for `b` (or of one extra letter): 1 for a vowel
    sign, a virama, a nasal dot or two consonants that sound alike, 2
    otherwise."""
    if a == b:
        return 0
    if not b:
        return 1 if a in _SIGNS else 2
    return 1 if (a in _SIGNS and b in _SIGNS) or frozenset((a, b)) in _ALIKE else 2


def _edit_distances(window: str, key: str) -> list[int]:
    """Weighted edit distance (see _weight) from `key` to every prefix of
    `window`."""
    row = [0]
    for w in window:
        row.append(row[-1] + _weight(w))
    for k in key:
        previous, row[0] = row[0], row[0] + _weight(k)
        for j, w in enumerate(window, 1):
            previous, row[j] = row[j], min(row[j] + _weight(k), row[j - 1] + _weight(w), previous + _weight(k, w))
    return row


@lru_cache(maxsize=1)
def _number_keys() -> dict[str, list[tuple[str, int, str]]]:
    """script -> [(folded word, number, word)], longest first."""
    keys = {}
    for script, tables in _NUMBER_WORDS.items():
        found = {(_fold(word)[0], number, word) for table in tables for word, number in table.items()}
        keys[script] = sorted(found, key=lambda k: -len(k[0]))
    return keys


def _numbers_to_digits(text: str) -> str:
    """"बावन साल" -> "52 साल", "दोन लाक" -> "2 लाक", "પાંત્રી સવર્ષ" -> "35 વર્ષ".
    A misspelt word that could be two numbers ("साथ": सात or साठ) is left alone."""
    folded, places = _fold(text)
    changes = []
    for script in _YEAR_UNITS:
        units = [(u, True) for u in _YEAR_UNITS[script]] + [(u, False) for u in _MONEY_UNITS[script]]
        for unit, years in {(_fold(u)[0], y) for u, y in units}:
            for hit in re.finditer(re.escape(unit), folded):
                at = hit.start()
                if at == 0 or _script(text[places[at]]) != script:
                    continue
                found = []                                 # (not spelt exactly, cost, start, number)
                for end in [at] + ([at - 1] if folded[at - 1] == _VIRAMA else []):   # "एकोणीस्वर्षांचा"
                    for key, number, word in _number_keys()[script]:
                        for start in (end - len(key) - 1, end - len(key), end - len(key) + 1):
                            if start < 0 or start >= end or (places[start] and _indic(text[places[start] - 1])):
                                continue                   # a number starts where a word starts
                            heard = folded[start:end]
                            cost = 0 if heard == key else _edit_distances(heard, key)[-1] if heard[0] == key[0] else 9
                            if cost <= 1:
                                found.append((_light(text[places[start]:places[end]]) != word, cost, start, number))
                if not found:
                    continue
                best = min(found)
                if years and best[3] < _MIN_AGE_IN_WORDS:
                    continue
                if not best[0] or len({number for *_, number in found}) == 1:
                    changes.append((places[best[2]], places[at], f"{best[3]} "))
    for start, end, digits in sorted(set(changes), reverse=True):
        text = text[:start] + digits + text[end:]
    return text


# Words of rule_words whose misspellings are worth repairing. Read here,
# never changed: rule_profile reads the repaired text afterwards.
def _rule_word_lists() -> list[str]:
    from app.services import rule_words as W

    lists = [W.WIDOW, W.DISABLED, W.BPL, W.STUDENT, W.INCOME, W.MONTHLY, W.LAKH, W.THOUSAND, W.FEMALE, W.MALE]
    lists += list(W.STATES.values()) + [words for _, words in W.OCCUPATIONS.values()]
    lists += [W.CATEGORIES[c] for c in ("ST", "SC", "OBC", "General")]
    return [word.strip().rstrip("*") for words in lists for word in words.split(",")]


# Misspellings seen in transcripts of words too short to repair by rule
# (a five-letter word one slip away is often another real word: विवाह / विधवा,
# सकते / शिकते). Whole words only; the ending of the word is kept.
_HEARD_AS = {
    "": {"वीतवा": "विधवा", "वितवा": "विधवा", "વીતવા": "વિધવા", "વિતવા": "વિધવા", "महेला": "महिला", "મહેલા": "મહિલા",
         "ગુજ્રાત": "ગુજરાત", "મહારાષ્ર": "મહારાષ્ટ્ર"},
    "mr": {"रहतो": "राहतो", "रहते": "राहते"},      # Hindi "रहते" must stay as it is
}
_MIN_WORD = 5          # folded letters; shorter words are too easily another word


@lru_cache(maxsize=1)
def _vocabulary() -> dict[str, dict[str, list[tuple[str, str]]]]:
    """script -> first folded letter -> [(folded word, word)], for every
    Devanagari and Gujarati word the profile rules look for."""
    words = set(INCOME_WORDS) | set(MONTHLY_WORDS) | set(_MULTIPLIERS)
    words |= {w for group in (FEMALE_WORDS, MALE_WORDS) for lang in ("hi", "mr", "gu") for w in group[lang]}
    words |= {w for names in (*STATE_NAMES.values(), *OCCUPATION_WORDS.values()) for w in names}
    words |= {"अनुसूचित जनजाति", "अनुसूचित जमाती", "आदिवासी", "अनुसूचित जाति", "अनुसूचित जाती", "दलित", "ओबीसी", "पिछड़ा वर्ग",
              "इतर मागास", "सामान्य वर्ग", "खुला प्रवर्ग", "बीपीएल", "गरीबी रेखा", "दारिद्र्य रेषा", "अंत्योदय",
              "दिव्यांग", "विकलांग", "अपंग", "दृष्टिहीन", "विधवा"}
    try:
        words |= set(_rule_word_lists())
    except Exception:  # the lists above are enough to work with
        logger.exception("rule_words could not be read for respelling")
    vocabulary: dict[str, dict[str, list[tuple[str, str]]]] = {"deva": {}, "gu": {}}
    for word in words:
        word = unicodedata.normalize("NFC", word.strip())
        if not word or not ("\u0900" <= word[0] <= "\u097f" or "\u0a80" <= word[0] <= "\u0aff"):
            continue
        key = _fold(word)[0]
        if len(key) >= _MIN_WORD:
            vocabulary[_script(word)].setdefault(key[0], []).append((key, word))
    return vocabulary


_INDIC_WORD = re.compile("[\u0900-\u097f\u0a80-\u0aff\u200c\u200d]+")
_MAX_ENDING = 4        # letters a misspelt word may carry after its stem: "…ातील", "…માં"


def _allowed_distance(key: str) -> int:
    """In _weight units: only another spelling of the same sounds for a
    short word (स्तरीय is not स्त्री), one small slip from 7 letters, two
    small slips or one wrong consonant from 10."""
    return 0 if len(key) < 7 else 1 if len(key) < 10 else 2


def _respell_words(text: str, language: str) -> str:
    vocabulary = _vocabulary()
    heard_as = {**_HEARD_AS[""], **_HEARD_AS.get(language, {})}
    text = _INDIC_WORD.sub(lambda m: next((right + m[0][len(wrong):] for wrong, right in heard_as.items()
                                           if m[0].startswith(wrong) and len(m[0]) - len(wrong) <= _MAX_ENDING), m[0]), text)
    tokens = [(m.start(), m.end()) for m in _INDIC_WORD.finditer(text)]
    out, last, i = [], 0, 0
    while i < len(tokens):
        script = _script(text[tokens[i][0]])
        best = None                                         # (rank, tokens used, replacement)
        correct = False
        for n in (1, 2, 3):
            if i + n > len(tokens) or (n > 1 and text[tokens[i + n - 2][1]:tokens[i + n - 1][0]].strip()):
                break                                       # only words with nothing but spaces between them
            window = text[tokens[i][0]:tokens[i + n - 1][1]]
            folded, places = _fold(window)
            if not folded:
                break
            before_last = len(_fold(text[tokens[i][0]:tokens[i + n - 1][0]])[0])
            first = _fold(text[tokens[i][0]:tokens[i][1]])[0]
            light = _light(window)
            for key, word in vocabulary[script].get(folded[0], ()):
                if light.startswith(_light(word)):
                    if len(word.split()) == n or n == 1:
                        correct = True                      # already spelt as the lists expect
                        continue
                elif len(folded) < len(key) - 2:
                    continue
                distances = _edit_distances(folded, key)
                end = min(range(len(distances)), key=lambda j: (distances[j], abs(j - len(key))))
                distance = distances[end]
                if distance > _allowed_distance(key) or end <= before_last:
                    continue                                # too far, or the last word of the window is not needed
                if distance and n < len(word.split()):
                    continue                                # અભ્યાસક્રમ (a course) is not અભ્યાસ કર (to study)
                if n > 1 and min(_edit_distances(key, first)) > (len(first) > 3):
                    continue                                # "मी मध्य…": the first word is a word of its own
                if len(folded) - end > (_MAX_ENDING if distance else 6):
                    continue
                ending = window[places[end]:] if end < len(folded) else ""
                rank = (2 * distance - len(key), distance, n)   # the most letters accounted for
                if best is None or rank < best[0]:
                    best = (rank, n, word + _light(ending))
            if correct:
                break
        if best and not correct:
            out.append(text[last:tokens[i][0]] + best[2])
            last = tokens[i + best[1] - 1][1]
            i += best[1]
        else:
            i += 1
    return "".join(out) + text[last:]


@lru_cache(maxsize=256)
def respell(text: str, language: str = "") -> str:
    """The transcript with the speech model's spellings of known words put
    right. Never raises: on any error the text is returned as it came."""
    if not text or not any(_indic(ch) for ch in text):
        return text
    try:
        return _respell_words(_numbers_to_digits(unicodedata.normalize("NFC", text)), language)
    except Exception:
        logger.exception("respell failed; reading the transcript as it is")
        return text


# rule_profile's occupation groups -> the canonical occupations above.
_RULE_OCCUPATIONS = {
    "farmer": "farmer", "fisherman": "fisherman", "student": "student", "construction_worker": "construction worker",
    "entrepreneur": "business owner", "teacher_faculty": "teacher", "engineer_scientist": "engineer",
    "ex_serviceman": "ex-serviceman", "government_employee": "government employee", "homemaker": "homemaker",
    "unemployed": "unemployed", "unorganised_worker": "labourer", "agricultural_laborer": "labourer",
    "self_employed": "street vendor",
}


def _fill_from_rules(text: str, parsed: dict, income_spans: list[tuple[int, int]] = ()) -> None:
    """Fills the fields the keyword lists above left empty from
    rule_profile.extract, the word rules behind smart-search, which know all
    10 languages (the lists above know English, Hindi and Marathi). It only
    fills gaps and never overrides a value found above."""
    try:
        from app.services import rule_profile

        rules = rule_profile.extract(text)
    except Exception:  # an optional second opinion must never break the search
        logger.exception("rule_profile.extract failed; keeping the keyword profile")
        return
    if parsed["gender"] is None and rules.get("gender") in ("male", "female"):
        parsed["gender"] = rules["gender"]
    if parsed["age"] is None and isinstance(rules.get("age"), int) and 1 <= rules["age"] <= 119:
        # not the "50" of an income of "Rs. 50,000"
        places = [m.start() for m in re.finditer(rf"(?<![\d.,]){rules['age']}(?!\d)", text)]
        if not places or any(not any(s <= at < e for s, e in income_spans) for at in places):
            parsed["age"] = rules["age"]
    if parsed["state"] is None and rules.get("state") in STATE_NAMES:
        parsed["state"] = rules["state"]
    if parsed["annual_income"] is None and isinstance(rules.get("income_annual_inr"), int):
        parsed["annual_income"] = rules["income_annual_inr"]
    if parsed["bpl"] is None and rules.get("is_bpl") is not None:
        parsed["bpl"] = rules["is_bpl"]
    if parsed["disability"] is None and rules.get("is_disabled") is not None:
        parsed["disability"] = rules["is_disabled"]
    if parsed["caste"] is None:
        castes = [c for c in rules.get("categories") or [] if c in ("SC", "ST", "OBC", "General")]
        if len(castes) == 1:
            parsed["caste"] = castes[0]
    if not parsed["occupations"]:
        occupation = _RULE_OCCUPATIONS.get(rules.get("occupation_group") or "")
        if occupation:
            parsed["occupations"] = [occupation]


def parse_profile(text: str, language: str = "en") -> dict:
    """Extracts every eligibility-relevant fact a short first-person
    sentence can carry. Every field is None (or [] for occupations) when not
    confidently detected — callers must treat that as 'unknown', never as a
    guessed value."""
    text = respell(text or "", language)
    income, income_spans = _extract_income(text)
    parsed = {
        "gender": _extract_gender(text, language),
        "age": _extract_age(text, skip_spans=income_spans),
        "state": _extract_state(text),
        "occupations": _extract_occupations(text),
        "caste": _extract_caste(text),
        "bpl": _extract_bpl(text),
        "annual_income": income,
        "disability": _extract_disability(text),
    }
    _fill_from_rules(text, parsed, income_spans)
    return parsed
