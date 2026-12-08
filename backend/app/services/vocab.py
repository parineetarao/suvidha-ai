"""
The one vocabulary shared by the query side (query_understanding), the scheme side (scripts/tag_schemes,
scripts/extract_match_specs) and the matcher (match_spec). Data only: no database, no LLM.

A value missing here cannot be stored on a scheme or a profile. After adding a value that schemes can carry,
raise TAGS_VERSION and run scripts/tag_schemes.py; after adding one that profiles can carry, or changing
the extraction prompt, raise PROFILE_VERSION.
"""
import re

TAGS_VERSION = 2       # stored as match_spec["tags_v"]
PROFILE_VERSION = 3    # part of the profile_cache.json key

OCCUPATION_GROUPS = [
    "farmer", "agricultural_laborer", "student", "teacher_faculty", "engineer_scientist",
    "health_worker", "construction_worker", "unorganised_worker", "artisan_craftsperson",
    "fisherman", "ex_serviceman", "government_employee", "entrepreneur", "self_employed",
    "unemployed", "homemaker", "artist_performer", "other",
]
STRICT_GROUPS = {
    "farmer", "agricultural_laborer", "student", "teacher_faculty", "engineer_scientist",
    "health_worker", "construction_worker", "artisan_craftsperson", "fisherman",
    "ex_serviceman", "homemaker", "artist_performer",
}
CATEGORIES = ["SC", "ST", "OBC", "General", "PVTG", "Minority"]
FLAGS = ["widow", "disabled", "bpl", "senior_citizen", "transgender"]
FLAG_LABELS = {
    "widow": "widow status", "disabled": "disability", "bpl": "BPL status",
    "senior_citizen": "senior citizen status (age 60+)", "transgender": "gender identity",
}
# Flags that name a special beneficiary class. People who belong to one say so when they want its schemes;
# being poor or old is different, and is often left out.
TARGETED_FLAGS = {"widow", "disabled", "transgender"}
GENDERS = ["female", "male", "transgender"]
RELIGIONS = ["hindu", "muslim", "christian", "sikh", "buddhist", "jain", "parsi"]
MINORITY_RELIGIONS = {"muslim", "christian", "sikh", "buddhist", "jain", "parsi"}

# ---- what kind of help ----
TOPICS = ["scholarship", "internship", "employment", "skill_training", "loan", "pension", "housing",
          "health", "insurance", "education", "marriage", "maternity", "agriculture", "cash_assistance"]
TOPIC_EXPANSION = {     # what a query topic also covers
    "education": {"education", "scholarship"},
    "employment": {"employment", "skill_training", "internship"},
    "skill_training": {"skill_training", "internship"},
}
# The other direction, where the tag alone is too broad: most employment schemes are not internships, but an
# apprenticeship is. asked topic -> (tags that can hide it, what the scheme's name must say, what its text may say).
# Text is searched only for phrases that offer the thing; "repay your loan" also occurs in subsidies.
TOPIC_IN_TEXT = {
    "internship": ({"employment", "skill_training"}, r"\bintern(?:ship)?s?\b|\bapprentic", None),
    "employment": ({"loan"}, r"\bemployment\b|\bro[jz]gar\b", None),
    "loan": ({"employment"}, r"\bloans?\b", r"interest.free loan|\bloans? up ?to\b"),
    "health": ({"cash_assistance"}, r"\bmedical\b|\bhospital", None),
    "scholarship": ({"cash_assistance", "education"}, r"\bscholarships?\b|\bfellowships?\b", None),
}
# Asked for together, these mean one thing: "health insurance" is neither crop insurance nor a medical camp
COMPOUND_TOPIC = frozenset({"health", "insurance"})


# What a school or college student who names no topic is and is not looking for. Cash assistance can be either.
STUDY_TOPICS = {"education", "scholarship", "internship", "skill_training"}
WORKING_LIFE_TOPICS = {"agriculture", "loan", "housing", "pension", "employment", "insurance"}
STUDENT_WORDS = re.compile(r"\bstudents?\b|\bscholars?\b|\bstud(?:y|ies)\b|chh?at(?:t?ra|ar)", re.I)
# A bed in a hostel is tagged housing, but it is not what "I need a house" asks for
HOSTEL_NAMES = re.compile(r"hostel|residential|chh?atrawas|shelter|\bhomes? for\b", re.I)
HOSTEL_WORDS = re.compile(r"hostel|accommodation|shelter|\brooms?\b|\bstay\b|छात्रावास|हॉस्टल|वसतिगृह|விடுதி|హాస్టల్|వసతి|ಹಾಸ್ಟೆಲ್"
                          r"|ಹಾಸ್ಟೇಲ್|ഹോസ്റ്റൽ|হোস্টেল|ছাত্রাবাস|હોસ્ટેલ|છાત્રાલય|ਹੋਸਟਲ", re.I)


def scheme_has_topic(scheme, tags, topic):
    """tags: the scheme's stored topics."""
    if tags & TOPIC_EXPANSION.get(topic, {topic}):
        return True
    hiding, in_name, in_text = TOPIC_IN_TEXT.get(topic, (set(), None, None))
    if not tags & hiding:
        return False
    text = f"{getattr(scheme, 'description', None) or ''} {getattr(scheme, 'benefits', None) or ''}"
    return bool(re.search(in_name, scheme.name or "", re.I) or (in_text and re.search(in_text, text, re.I)))


HOUSEHOLD_NEEDS = ["housing", "lpg", "electricity", "water_sanitation", "ration_food", "cash_transfer", "loan",
                   "insurance"]
NEED_TOPICS = {"housing": "housing", "cash_transfer": "cash_assistance", "loan": "loan", "insurance": "insurance"}
# Needs no topic covers. They are narrow enough that asking for one is reason to show a scheme providing it.
UTILITY_NEEDS = {"lpg", "electricity", "water_sanitation", "ration_food"}

# ---- education ----
LEVELS = ["primary", "secondary", "higher_secondary", "diploma_iti", "undergraduate", "postgraduate", "doctoral"]
FIELDS = ["engineering", "medical", "law", "management", "agriculture", "science", "arts", "teaching",
          "sports", "vocational"]
DEGREE_FIELDS = {"engineering", "medical", "law", "management", "science", "arts", "teaching", "agriculture"}
# Ages at which a level is plausible, for people up to 25 who did not say what they study
LEVEL_AGES = {"primary": (3, 14), "secondary": (11, 18), "higher_secondary": (14, 21), "diploma_iti": (14, 25),
              "undergraduate": (16, 25), "postgraduate": (21, 25)}

# ---- life stage ----
AGE_BANDS = {"child": (0, 14), "young": (15, 25), "adult": (26, 59), "senior": (60, 120)}
# What a word like "girl" or "woman" says about age when no number is given. Wider than AGE_BANDS on purpose:
# a "girl" may be 8, a "woman" may be 20.
STAGE_WINDOWS = {"child": (0, 17), "young": (0, 25), "adult": (18, 64), "senior": (60, 120)}
IMPLIED_LEVELS = {"child": {"primary", "secondary"}, "young": set(LEVELS) - {"doctoral"}}


def age_band(age):
    return next((b for b, (_, hi) in AGE_BANDS.items() if age <= hi), "senior")


# ---- special beneficiary groups: name -> (label shown to users, how a query mentions it) ----
# The patterns only decide whether a query MENTIONS the group or its subject; membership comes from the profile.
def _p(pattern):
    return re.compile(pattern, re.I)


_GROUPS = {
    "orphan": ("orphan status", r"\borphan|lost (?:both |my |his |her |their )*parents|अनाथ"),
    "ex_serviceman_family": ("ex-serviceman or defence family status",
                             r"ex.?service|\bveteran|\bsoldier|\barmy\b|\bnavy\b|air force|\bdefence|\bmartyr|war widow"
                             r"|सैनिक|फौजी"),
    "freedom_fighter_family": ("freedom fighter family status", r"freedom fighter|स्वतंत्रता सेनानी|स्वातंत्र्य ?सैनिक"),
    "hiv_positive": ("HIV status", r"\bhiv\b|\baids\b|sero.?positive|एचआईवी|एड्स"),
    "cancer_patient": ("cancer diagnosis", r"\bcancer|\btumou?r|chemotherapy|कैंसर|कर्करोग|कॅन्सर"),
    "dialysis_patient": ("kidney disease or dialysis", r"dialysis|\bkidney|\brenal|डायलिसिस|किडनी|गुर्दे"),
    "tb_patient": ("tuberculosis diagnosis", r"\btb\b|tubercul|टीबी|क्षयरोग"),
    "mental_illness": ("mental illness", r"mental(?:ly)? (?:ill|health|disorder)|schizophren|psychiatr|मानसिक|मनोरुग्ण"),
    "acid_attack_survivor": ("acid attack survivor status", r"\bacid|एसिड|तेजाब"),
    "trafficking_survivor": ("trafficking survivor status", r"traffick|sex work|तस्करी"),
    "domestic_violence_survivor": ("violence survivor status",
                                   r"domestic violence|\babus(?:e|ed|ive)\b|beats me|घरेलू हिंसा|कौटुंबिक हिंसा"),
    "refugee": ("refugee or displaced person status", r"refugee|\bdisplaced|शरणार्थी|निर्वासित"),
    "minority_religion": ("minority community", r"\bminorit|\bmuslim|\bchristian|\bsikh|\bbuddhist|\bjain\b|\bparsi"
                                                r"|अल्पसंख्य|मुस्लिम|मुसलमान|ईसाई|सिख|बौद्ध|जैन|पारसी"),
    "single_woman": ("single woman status", r"single wom[ae]n|unmarried|never married|\bdivorc|\bdesert(?:ed|ion)"
                                            r"|separated|abandoned|अविवाहित|तलाक|घटस्फोट|परित्यक्त"),
    "single_mother": ("single parent status", r"single (?:mother|mom|mum|parent)|एकल माता|एकल माँ"),
    "destitute": ("destitute status", r"destitut|homeless|\bbegg(?:ar|ing)|no one to (?:look|support)|निराश्रित|बेघर|बेसहारा"),
    "sanitation_worker_family": ("sanitation worker family status",
                                 r"sanitation worker|scaveng|\bsafai|\bsweeper|sewer|सफाई कर्म|सफाई काम"),
    "construction_worker_family": ("registered construction worker status",
                                   r"construction|\bmason\b|building worker|निर्माण (?:श्रमिक|मजदूर)|बांधकाम"),
    "beedi_worker_family": ("beedi, mine or cine worker status", r"\bb(?:ee|i)di\b|mine worker|\bminer\b|cine worker|बीड़ी|विडी"),
    "journalist": ("journalist status", r"journalis|\breporter|news ?paper|पत्रकार"),
    "artist": ("artist status", r"\bartiste?s?\b|musician|\bsinger|\bdancer|\bactor\b|theatre|painter|\bwriter|\bauthor\b"
                                r"|कलाकार|कलावंत|गायक"),
    "sportsperson": ("sportsperson status", r"\bsports?|athlet|\bplayers?\b|wrestl|medal|खिलाड़ी|खेळाडू|खेलकूद"),
    # Added because they are frequent in other_conditions (scripts/data_stats.py)
    "fisher_family": ("fishing licence or fisher family status", r"\bfish|मछुआर|मच्छीमार|मछली"),
    "labour_board_member": ("labour welfare board registration",
                            r"labou?r (?:welfare|card|board)|welfare board|e.?shram|registered (?:worker|labou?r)"
                            r"|factory|श्रमिक कार्ड|लेबर कार्ड"),
    "transport_worker_family": ("transport worker status", r"transport worker|\bdriver|auto.?rickshaw|\btaxi|ड्राइवर|चालक"),
    "government_employee_family": ("government employee status",
                                   r"government (?:employee|servant|job|staff)|govt\.? (?:employee|servant|staff)"
                                   r"|सरकारी कर्मचारी"),
    "nomadic_tribe": ("nomadic or denotified tribe status", r"\bvj.?nt\b|\bdnt\b|\bsbc\b|nomadic|denotified|भटक|विमुक्त|घुमंतू"),
    "brahmin_community": ("Brahmin community", r"brahmin|ब्राह्मण"),
    "ex_convict_family": ("ex-prisoner family status", r"convict|prison|\bjail|कैदी|जेल"),
    "crime_victim": ("crime victim status", r"victim of|\bcrime\b|\brape|पीड़ित"),
}
SPECIAL_GROUPS = list(_GROUPS)
GROUP_LABELS = {g: label for g, (label, _) in _GROUPS.items()}

# ---- medical conditions ----
_CONDITIONS = {
    "hiv": _GROUPS["hiv_positive"],
    "cancer": _GROUPS["cancer_patient"],
    "kidney_disease": _GROUPS["dialysis_patient"],
    "tuberculosis": _GROUPS["tb_patient"],
    "mental_illness": _GROUPS["mental_illness"],
    "heart_disease": ("heart disease", r"\bheart|cardiac|हृदय|दिल की बीमारी"),
    "rare_disease": ("rare disease", r"rare (?:disease|disorder|illness)|दुर्लभ|दुर्मिळ"),
    "leprosy": ("leprosy", r"lepro|कुष्ठ"),
    "blood_disorder": ("blood disorder", r"thalass|sickle|h(?:a)?emophil|थैलेसीमिया|सिकल"),
    "developmental_disability": ("autism, cerebral palsy or similar condition",
                                 r"autis|cerebral palsy|down.?s? syndrome|intellectual disab|ऑटिज्म|स्वमग्न"),
}
CONDITIONS = list(_CONDITIONS)
CONDITION_LABELS = {c: label for c, (label, _) in _CONDITIONS.items()}
CONDITION_OF_GROUP = {"hiv_positive": "hiv", "cancer_patient": "cancer", "dialysis_patient": "kidney_disease",
                      "tb_patient": "tuberculosis", "mental_illness": "mental_illness"}
GROUP_OF_CONDITION = {c: g for g, c in CONDITION_OF_GROUP.items()}

# The same people seen as an occupation and as a group; the group also covers their families.
GROUP_OF_OCCUPATION = {"ex_serviceman": "ex_serviceman_family", "construction_worker": "construction_worker_family",
                       "artist_performer": "artist", "fisherman": "fisher_family",
                       "government_employee": "government_employee_family"}

_MENTIONS = {
    **{k: _p(pattern) for k, (_, pattern) in {**_GROUPS, **_CONDITIONS}.items()},
    "widow": _p(r"\bwidow|husband (?:died|passed|is dead|expired)|विधवा"),
    "disabled": _p(r"disab|divyang|handicap|\bblind\b|\bdeaf\b|wheelchair|दिव्यांग|अपंग|विकलांग"),
    "transgender": _p(r"trans ?gender|\btrans (?:wo)?man\b|hijra|kinnar|third gender|\beunuch|किन्नर|हिजड़ा|ट्रांसजेंडर"
                      r"|तृतीयपंथी"),
}
_NEGATED = re.compile(r"(?:\bnot|\bno|\bnever|n't|\bdont|\bwithout)\s+(?:(?:have|an?|any|the|from|in)\s+){0,2}$", re.I)

UTILITY_WORDS = {
    "lpg": _p(r"\blpg\b|\bgas (?:connection|cylinder|stove)|cooking gas|गैस (?:कनेक्शन|सिलेंडर)|गॅस"),
    "electricity": _p(r"electric|\bbijli\b|power bill|बिजली|वीज ?बिल"),
    "water_sanitation": _p(r"\btoilet|latrine|drinking water|tap water|water (?:connection|supply)|शौचालय|पेयजल|नल कनेक्शन"),
    "ration_food": _p(r"\bration\b|food ?grain|राशन|रेशन"),
}


def named_in(text):
    """Special groups and conditions whose words appear in a text, such as a scheme's own wording."""
    return [t for t in dict.fromkeys(SPECIAL_GROUPS + CONDITIONS) if _MENTIONS[t].search(text or "")]


def mentions(query, target):
    """True if the query names this group, condition or targeted flag (or its subject) without denying it."""
    q = query or ""
    return any(not _NEGATED.search(q[:m.start()]) for m in _MENTIONS[target].finditer(q))


# Words whose grammar or meaning fixes gender or life stage; they back up the extractor, never overrule it.
FEMALE_WORDS = _p(r"\bgirl\b|\bhouse ?wife\b|छात्रा|गृहिणी|विद्यार्थिनी|लड़की|मुलगी|महिला")
MALE_WORDS = _p(r"\bboy\b|लड़का|मुलगा")
# "My daughter is 8": the help is for the child. Used only when the speaker says nothing about their own work.
DAUGHTER_WORDS = _p(r"\bmy (?:\w+[ -]){0,4}daughter\b|मेरी (?:\S+ ){0,3}बेटी|माझी (?:\S+ ){0,3}मुलगी")
SON_WORDS = _p(r"\bmy (?:\w+[ -]){0,4}son\b|मेरा (?:\S+ ){0,3}बेटा|माझा (?:\S+ ){0,3}मुलगा")
CHILD_WORDS = _p(r"\bkids?\b|\btoddler|\binfant|\bsmall child|बच्चा|बच्ची|बालक")
BUSINESS_WORDS = _p(r"(?:start|open|set ?up|begin|run|expand)\w* (?:\w+ ){0,3}(?:business|shop|enterprise|start.?up)"
                    r"|self.?employ|व्यवसाय|व्यापार|धंदा|कारोबार")
YOUNG_WORDS = _p(r"\bgirl\b|\bboy\b|\bteen(?:ager)?\b|लड़की|लड़का|मुलगी|मुलगा")


# ---- topic words in all ten languages ----
# They back up the extractor: used only when it returned no topic. Words that also describe a person ("I have a job",
# "my house") count only together with a word for wanting one.
_TOPIC_WORDS = {
    "scholarship": r"\bscholarships?\b|\bfellowships?\b|छात्रवृत्ति|छात्रवृति|वजीफा|स्कॉलरशिप|शिष्यवृत्ती"
                   r"|கல்வி உதவித்தொகை|ஸ்காலர்ஷிப்|స్కాలర్షిప్|ఉపకార వేతన|ವಿದ್ಯಾರ್ಥಿ ?ವೇತನ|സ്കോളർഷിപ്പ്"
                   r"|বৃত্তি|স্কলারশিপ|શિષ્યવૃત્તિ|સ્કોલરશિપ|ਵਜ਼ੀਫ਼ਾ|ਵਜ਼ੀਫਾ|ਸਕਾਲਰਸ਼ਿਪ",
    "internship": r"\binternships?\b|\bapprentic|इंटर्नशिप|इंटर्नशीप|इन्टर्नशिप|இன்டர்ன்ஷிப்|ఇంటర్న్షిప్|ಇಂಟರ್ನ್ಶಿಪ್"
                  r"|ഇന്റേൺഷിപ്പ്|ইন্টার্নশিপ|ઇન્ટર્નશિપ|ਇੰਟਰਨਸ਼ਿਪ",
    "employment": r"\b(?:need|want|looking for|find|get)\b (?:\w+ ){0,2}(?:job|work|employment)\b|^\s*(?:jobs?|employment)\s*$"
                  r"|नौकरी (?:चाहि|ढूंढ|ढूँढ|की तलाश)|नोकरी (?:हवी|पाहिजे|शोध)|வேலை (?:வேண்டும்|தேடு)"
                  r"|ఉద్యోగం (?:కావాలి|వెతుకు)|(?:ಉದ್ಯೋಗ|ಕೆಲಸ) ?ಬೇಕು|ജോലി വേണം|চাকরি (?:চাই|দরকার|খুঁজ)"
                  r"|નોકરી (?:જોઈએ|શોધ)|ਨੌਕਰੀ (?:ਚਾਹੀਦੀ|ਲੱਭ)",
    "skill_training": r"\bskill (?:training|development)|\bvocational training|कौशल|प्रशिक्षण|திறன் பயிற்சி|నైపుణ్య"
                      r"|ಕೌಶಲ್ಯ|നൈപുണ്യ|দক্ষতা|કૌશલ્ય|ਹੁਨਰ",
    "loan": r"\bloans?\b|ऋण|लोन|कर्ज|கடன்|రుణ|లోన్|ಸಾಲ(?!ು)|വായ്പ|লোন|ঋণ|લોન|ਕਰਜ਼|ਲੋਨ",
    "pension": r"\bpensions?\b|पेंशन|पेन्शन|निवृत्तीवेतन|ஓய்வூதிய|பென்ஷன்|పెన్షన్|పింఛ|ಪಿಂಚಣಿ|പെൻഷൻ|পেনশন|પેન્શન|ਪੈਨਸ਼ਨ",
    "housing": r"\bhousing\b|\b(?:need|want|build|buy)\b (?:\w+ ){0,2}(?:house|home)\b|(?:घर|मकान|आवास) (?:चाहि|बना)|आवास योजना"
               r"|घर (?:हवे|हवं|पाहिजे|बांध)|घरकुल|வீடு (?:வேண்டும்|கட்ட)|ఇల్లు (?:కావాలి|కట్ట)|ಮನೆ (?:ಬೇಕು|ಕಟ್ಟ)"
               r"|വീട് (?:വേണം|നിർമ)|(?:বাড়ি|ঘর) (?:চাই|দরকার|বানা|তৈরি)|(?:ઘર|મકાન) (?:જોઈએ|બનાવ)|ਘਰ (?:ਚਾਹੀਦਾ|ਬਣਾ)",
    # the lookaheads keep out बीमार (ill), विमान and বিমান (aeroplane)
    "insurance": r"\binsurance\b|बीमा(?!र)|विमा(?!न)|காப்பீ|బీమా|ವಿಮೆ|ഇൻഷുറൻസ്|বীমা|বিমা(?!ন)|વીમ[ાો]|ਬੀਮਾ(?!ਰ)",
    "health": r"\bmedical (?:help|treatment|expenses)|\bsurgery\b|इलाज|சிகிச்சை|చికిత్స|ಚಿಕಿತ್ಸೆ|ചികിത്സ|চিকিৎসা|સારવાર|ਇਲਾਜ",
}
_TOPIC_WORDS = {t: _p(p) for t, p in _TOPIC_WORDS.items()}
_HEALTH_INSURANCE = _p(r"\b(?:health|medical) insurance|स्वास्थ्य बीमा|आरोग्य वि|மருத்துவக்? காப்பீ|சுகாதாரக்? காப்பீ|ఆరోగ్య బీమా"
                       r"|ಆರೋಗ್ಯ ವಿಮೆ|ആരോഗ്യ ഇൻഷുറൻസ്|স্বাস্থ্য ব[িী]মা|આરોગ્ય વીમ|ਸਿਹਤ ਬੀਮਾ")


def topics_in(query):
    """Topics the query names outright, in any supported language."""
    q = re.sub("[\u200c\u200d]", "", query or "")       # joiners are typed inconsistently
    return [t for t, words in _TOPIC_WORDS.items() if words.search(q)]


def asks_health_insurance(query):
    return bool(_HEALTH_INSURANCE.search(query or ""))
