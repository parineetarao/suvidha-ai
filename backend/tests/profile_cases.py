"""
Queries with the facts search should read from them, used by tests/test_rule_profile.py and scripts/eval_profiles.py.

CASES: the rule-based path must get all of these right; tests run them offline.
HELD_OUT: written before the rules and never used to change them, so they show what to expect from new queries.
Both are strict: a fact that is not listed must not be found (see `facts` for the names).
either(...): the sentence leaves room for more than one reading. `stage` is compared only where it is listed.
"""
from app.services.match_spec import normalize_profile
from app.services.search_decision import apply_query_hints
from app.services.vocab import GROUP_OF_CONDITION, GROUP_OF_OCCUPATION, NEED_TOPICS, UTILITY_NEEDS


class OneOf(tuple):
    """Any of these values is right."""


def either(*values):
    return OneOf(frozenset(v) if isinstance(v, set) else v for v in values)


NOTHING = frozenset()
MAYBE_MALE, MAYBE_FEMALE = either(None, "male"), either(None, "female")
MAYBE_HEALTH = either(NOTHING, {"health"})
DEGREE = either(NOTHING, {"undergraduate"})           # "engineering" without the name of the degree


def facts(profile, query):
    """What search uses of a profile, without the facts that follow from others."""
    p = normalize_profile(apply_query_hints(profile, query))
    implied = {GROUP_OF_OCCUPATION.get(g) for g in p["groups"]} | {GROUP_OF_CONDITION.get(c) for c in p["conditions"]}
    implied |= {"minority_religion"} | ({"single_woman"} if p["flags"]["widow"] else set())
    return {
        "age": p["age"], "gender": p["gender"], "state": p["state"], "income": p["income"],
        "categories": frozenset(p["categories"] - ({"Minority"} if p["religion"] else set())),
        "religion": p["religion"], "groups": frozenset(p["groups"]), "field": p["field"],
        "level": frozenset([profile["education_level"]] if profile.get("education_level") else []),
        "widow": p["flags"]["widow"] is True, "bpl": p["flags"]["bpl"] is True, "disabled": p["flags"]["disabled"] is True,
        "conditions": frozenset(p["conditions"]), "special": frozenset(p["special_groups"] - implied),
        "topics": frozenset(p["topics"] | {NEED_TOPICS[n] for n in p["household_needs"] if n in NEED_TOPICS}),
        "needs": frozenset(p["household_needs"] & UTILITY_NEEDS), "stage": p["stage"],
    }


EMPTY = {"age": None, "gender": None, "state": None, "income": None, "categories": NOTHING, "religion": None,
         "groups": NOTHING, "field": None, "level": NOTHING, "widow": False, "bpl": False, "disabled": False,
         "conditions": NOTHING, "special": NOTHING, "topics": NOTHING, "needs": NOTHING}


def wrong_facts(expected, found):
    """{fact: (expected, found)} for every fact that is missing, wrong or invented."""
    out = {}
    for key, want in {**EMPTY, **expected}.items():
        allowed = want if isinstance(want, OneOf) else (frozenset(want) if isinstance(want, set) else want,)
        if found[key] not in allowed:
            out[key] = (want, found[key])
    return out


def widow(**kw):
    return dict(widow=True, gender="female", **kw)


CASES = [
    # ---- English ----
    ("en", "my father is old and needs a pension", dict(gender="male", stage="senior", topics={"pension"})),
    ("en", "transgender person looking for livelihood",
     dict(gender="transgender", topics=either({"employment"}, {"employment", "skill_training"}))),
    ("en", "I am a 20 year old engineering girl student from Maharashtra",
     dict(age=20, gender="female", groups={"student"}, field="engineering", level=DEGREE, state="Maharashtra")),
    ("en", "I am a widow from UP with two sons", widow(state="Uttar Pradesh")),
    ("en", "I study in class 8 and my father is a farmer", dict(groups={"student"}, level={"secondary"})),
    ("en", "My name is Rahul, I need a loan", dict(topics={"loan"})),
    ("en", "I am not a student, I am looking for a job",
     dict(topics={"employment"}, groups=either(NOTHING, {"unemployed"}))),
    ("en", "My mother is 70 and we live in Orissa", dict(age=70, gender="female", state="Odisha")),
    ("en", "Muslim woman, 32, wants to start a business in Gujarat",
     dict(religion="muslim", gender="female", age=32, state="Gujarat", groups=either(NOTHING, {"entrepreneur"}),
          topics=either(NOTHING, {"loan"}, {"employment"}, {"loan", "employment"}))),
    ("en", "We are a BPL family and need an LPG connection",
     dict(bpl=True, needs={"lpg"}, topics=either(NOTHING, {"cash_assistance"}))),
    ("en", "I am blind and live in Kerala", dict(disabled=True, state="Kerala")),
    ("en", "pension", dict(topics={"pension"})),
    # ---- Hindi and Marathi in Latin letters ----
    ("hi-Latn", "mai ek ladki hu", dict(gender="female", stage="young")),
    ("hi-Latn", "ek 19 saal ka ladka engineering padh raha hai",
     dict(age=19, gender="male", groups={"student"}, field="engineering", level=DEGREE)),
    ("hi-Latn", "SC student scholarship chahiye", dict(categories={"SC"}, groups={"student"}, topics={"scholarship"})),
    ("hi-Latn", "mujhe ghar chahiye", dict(topics={"housing"})),
    ("hi-Latn", "cancer ka ilaj", dict(conditions={"cancer"}, topics={"health"})),
    ("hi-Latn", "main bihar ka kisan hu", dict(groups={"farmer"}, state="Bihar", gender=MAYBE_MALE)),
    ("hi-Latn", "meri maa vidhwa hai aur unko pension chahiye", widow(topics={"pension"})),
    ("mr-Latn", "mi vidhva aahe", widow()),
    ("mr-Latn", "mala gharkul pahije", dict(topics={"housing"})),
    ("hi-Latn", "mai berojgar hu naukri chahiye", dict(groups={"unemployed"}, topics={"employment"})),
    ("hi-Latn", "mere papa ko kidney ki bimari hai",
     dict(gender="male", conditions={"kidney_disease"}, topics=MAYBE_HEALTH)),
    ("mr-Latn", "mi shetkari aahe, maharashtrat rahto", dict(groups={"farmer"}, state="Maharashtra", gender=MAYBE_MALE)),
    # ---- Hindi ----
    ("hi", "मैं एक लड़की हूँ", dict(gender="female", stage="young")),
    ("hi", "मेरे पिता बूढ़े हैं और उन्हें पेंशन चाहिए", dict(gender="male", stage="senior", topics={"pension"})),
    ("hi", "मैं ओबीसी का छात्र हूँ, कक्षा 10 में पढ़ता हूँ",
     dict(categories={"OBC"}, groups={"student"}, level={"secondary"}, gender="male")),
    ("hi", "मेरी बेटी 8 साल की है", dict(age=8, gender="female")),
    ("hi", "मेरा नाम सुनीता है और मुझे लोन चाहिए", dict(topics={"loan"})),
    ("hi", "मैं विकलांग हूँ और राजस्थान में रहता हूँ", dict(disabled=True, state="Rajasthan", gender="male")),
    ("hi", "हम गरीबी रेखा से नीचे हैं, राशन कार्ड चाहिए", dict(bpl=True, needs={"ration_food"})),
    ("hi", "मैं गर्भवती हूँ", dict(gender="female", topics=either(NOTHING, {"maternity"}))),
    # ---- Marathi ----
    ("mr", "मी विधवा आहे", widow()),
    ("mr", "माझे वडील शेतकरी आहेत आणि मला शिष्यवृत्ती हवी आहे",
     dict(topics={"scholarship"}, groups=either(NOTHING, {"student"}))),
    ("mr", "मी २१ वर्षांची मुलगी आहे, पुण्यात राहते", dict(age=21, gender="female", state=either(None, "Maharashtra"))),
    ("mr", "मला पेन्शन पाहिजे", dict(topics={"pension"})),
    ("mr", "मी आदिवासी शेतकरी आहे", dict(categories={"ST"}, groups={"farmer"})),
    ("mr", "माझा मुलगा १२ वर्षांचा आहे आणि सातवीत शिकतो",
     dict(age=12, gender="male", groups={"student"}, level={"secondary"})),
    # ---- Tamil ----
    ("ta", "நான் ஒரு விதவை", widow()),
    ("ta", "எனக்கு வீடு வேண்டும்", dict(topics={"housing"})),
    ("ta", "என் அப்பா ஒரு விவசாயி, எனக்கு கல்வி உதவித்தொகை வேண்டும்",
     dict(topics={"scholarship"}, groups=either(NOTHING, {"student"}))),
    ("ta", "நான் 20 வயது பெண், தமிழ்நாட்டில் வசிக்கிறேன்", dict(age=20, gender="female", state="Tamil Nadu")),
    # ---- Telugu ----
    ("te", "నేను రైతును", dict(groups={"farmer"})),
    ("te", "నాకు పెన్షన్ కావాలి", dict(topics={"pension"})),
    ("te", "నేను ఎస్సీ విద్యార్థిని", dict(categories={"SC"}, groups={"student"}, gender=MAYBE_FEMALE)),
    ("te", "మా అమ్మకు 65 సంవత్సరాలు, తెలంగాణలో ఉంటాం", dict(age=65, gender="female", state="Telangana")),
    # ---- Kannada ----
    ("kn", "ನಾನು ರೈತ", dict(groups={"farmer"}, gender=MAYBE_MALE)),
    ("kn", "ನನಗೆ ಸಾಲ ಬೇಕು", dict(topics={"loan"})),
    ("kn", "ನಾನು ಕರ್ನಾಟಕದ ವಿಧವೆ", widow(state="Karnataka")),
    # ---- Malayalam ----
    ("ml", "ഞാൻ ഒരു വിദ്യാർത്ഥിയാണ്, എനിക്ക് സ്കോളർഷിപ്പ് വേണം", dict(groups={"student"}, topics={"scholarship"})),
    ("ml", "എന്റെ അമ്മ വിധവയാണ്", widow()),
    ("ml", "ഞാൻ കേരളത്തിലെ മത്സ്യത്തൊഴിലാളിയാണ്", dict(groups={"fisherman"}, state="Kerala")),
    # ---- Bengali ----
    ("bn", "আমি একজন বিধবা", widow()),
    ("bn", "আমার বাবার বয়স ৭০, পেনশন দরকার", dict(age=70, gender="male", topics={"pension"})),
    ("bn", "আমি পশ্চিমবঙ্গের ছাত্রী", dict(gender="female", groups={"student"}, state="West Bengal")),
    ("bn", "আমার ক্যান্সার হয়েছে", dict(conditions={"cancer"}, topics=MAYBE_HEALTH)),
    # ---- Gujarati, Punjabi ----
    ("gu", "હું ખેડૂત છું", dict(groups={"farmer"})),
    ("gu", "હું 45 વર્ષની વિધવા છું", widow(age=45)),
    ("pa", "ਮੈਂ ਇੱਕ ਕੁੜੀ ਹਾਂ", dict(gender="female", stage="young")),
    ("pa", "ਮੈਂ ਪੰਜਾਬ ਦਾ ਕਿਸਾਨ ਹਾਂ", dict(groups={"farmer"}, state="Punjab", gender=MAYBE_MALE)),
]

HELD_OUT = [
    ("en", "My grandmother is 75 and lives alone in Assam",
     dict(age=75, gender="female", state="Assam", special=either(NOTHING, {"destitute"}, {"single_woman"}))),
    ("en", "I'm a Dalit woman from Tamilnadu doing my masters",
     dict(categories={"SC"}, gender="female", state="Tamil Nadu", groups={"student"}, level={"postgraduate"})),
    ("en", "looking for a hostel, I'm in 11th standard",
     dict(groups=either(NOTHING, {"student"}), level={"higher_secondary"},
          topics=either(NOTHING, {"housing"}, {"education"}, {"housing", "education"}))),
    ("en", "my wife is pregnant", dict(gender="female", topics=either(NOTHING, {"maternity"}))),
    ("hi-Latn", "main ek garib aurat hu UP se", dict(gender="female", state="Uttar Pradesh", bpl=either(False, True))),
    ("hi-Latn", "meri behan college me padhti hai, usko laptop chahiye",
     dict(gender="female", groups={"student"}, level=DEGREE, topics=either(NOTHING, {"education"}))),
    ("hi-Latn", "papa ka accident ho gaya, ilaj ke paise nahi hai",
     dict(gender=MAYBE_MALE, topics=either({"health"}, {"health", "cash_assistance"}))),
    ("mr-Latn", "mi 30 varshacha berojgar tarun aahe", dict(age=30, gender="male", groups={"unemployed"})),
    ("mr-Latn", "mala vyavsayasathi karj hava", dict(topics={"loan"}, groups=either(NOTHING, {"entrepreneur"}))),
    ("hi", "मैं दलित हूँ और मुझे अपना घर बनाना है", dict(categories={"SC"}, topics={"housing"})),
    ("hi", "मेरे पति का देहांत हो गया है", widow()),
    ("hi", "मैं मुसलमान छात्र हूँ, बारहवीं में पढ़ता हूँ",
     dict(religion="muslim", groups={"student"}, gender="male", level={"higher_secondary"})),
    ("hi", "दादाजी 80 साल के हैं", dict(age=80, gender="male")),
    ("mr", "मी अपंग आहे, मला नोकरी हवी",
     dict(disabled=True, topics={"employment"}, groups=either(NOTHING, {"unemployed"}))),
    ("mr", "आम्ही दारिद्र्यरेषेखालील कुटुंब आहोत", dict(bpl=True)),
    ("ta", "நான் ஒரு மாற்றுத்திறனாளி", dict(disabled=True)),
    ("ta", "எனக்கு வேலை இல்லை", dict(groups={"unemployed"}, topics=either(NOTHING, {"employment"}))),
    ("ta", "என் மகளுக்கு 10 வயது", dict(age=10, gender="female")),
    ("te", "నేను ఇంజనీరింగ్ చదువుతున్నాను", dict(groups={"student"}, field="engineering", level=DEGREE)),
    ("te", "మాకు ఇల్లు లేదు", dict(topics=either(NOTHING, {"housing"}), special=either(NOTHING, {"destitute"}))),
    ("kn", "ನನ್ನ ತಂದೆಗೆ 68 ವರ್ಷ", dict(age=68, gender="male")),
    ("kn", "ನಾನು ವಿದ್ಯಾರ್ಥಿನಿ", dict(gender="female", groups={"student"})),
    ("ml", "എനിക്ക് വീട് വേണം", dict(topics={"housing"})),
    ("ml", "ഞാൻ തൊഴിൽരഹിതനാണ്", dict(groups={"unemployed"}, gender=MAYBE_MALE)),
    ("bn", "আমি প্রতিবন্ধী", dict(disabled=True)),
    ("bn", "আমার মেয়ে ক্লাস ফাইভে পড়ে", dict(gender="female", groups={"student"}, level={"primary"})),
    ("gu", "મારે નોકરી જોઈએ છે, હું સ્નાતક છું",
     dict(topics={"employment"}, level=DEGREE, groups=either(NOTHING, {"unemployed"}))),
    ("gu", "હું અનુસૂચિત જાતિનો વિદ્યાર્થી છું", dict(categories={"SC"}, groups={"student"}, gender=MAYBE_MALE)),
    ("pa", "ਮੇਰੀ ਮਾਂ ਵਿਧਵਾ ਹੈ", widow()),
    ("pa", "ਮੈਨੂੰ ਕਰਜ਼ਾ ਚਾਹੀਦਾ ਹੈ", dict(topics={"loan"})),
]
