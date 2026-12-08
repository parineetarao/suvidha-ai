"""
Expected smart-search behaviour on the real scheme data; run by scripts/eval_search.py (not by pytest,
because it needs the real database).

Expectations come from each scheme's eligibility_text, never from what search currently returns:
  must_include  schemes whose stated criteria the user meets, or does not contradict
  must_exclude  schemes whose stated criteria the user contradicts, or that need a special status they never mentioned
An entry of must_include can be a tuple: any one of those codes is enough.
name_must_include: text that must appear in at least one returned (English) scheme name.
mode: "vague" or "specific", how the query must be classified (match_spec.is_specific). None = not checked.
needs_human_review: the text leaves room for doubt; `why` says what to decide.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    persona: str
    query: str
    language: str = "en"
    first: str | None = None
    must_include: tuple = ()
    must_exclude: tuple = ()
    name_must_include: tuple = ()
    min_results: int = 0
    max_results: int | None = None
    mode: str | None = None
    needs_human_review: bool = False
    why: str = ""


def vague(persona, query, language="en", **kw):
    return Case(persona, query, language, mode="vague", **kw)


def specific(persona, query, language="en", **kw):
    return Case(persona, query, language, mode="specific", **kw)


CASES = [
    # ---- seed cases ----
    Case("name search", "ladki bahin yojana", first="mmlby"),
    Case("name search", "atal pension yojana", first="apy"),
    Case("farmer", "I am a farmer", must_include=("pmkisan", "pmfby")),
    Case("widow", "I am a 65 year old widow from Maharashtra, my family is below poverty line",
         must_include=("ignwpsm", "igoapsm")),
    Case("girl", "I am a girl", must_include=("sukanya_samriddhi",), must_exclude=("ignwpsm", "igoapsm", "pmkisan")),
    Case("student", "I am a 20 year old engineering girl student",
         must_include=("psgs-deg",), must_exclude=("spis", "rtfwesw-sw")),
    Case("girl", "I am a girl looking for internships", must_include=("tnsfdcis", "ncessis")),
    Case("worker", "I am a 46 year old professor in Maharashtra",
         must_exclude=("igoapsm", "ignwpsm", "vphdseitftphdc")),
    Case("no request", "my name is Rahul Sharma", max_results=0),
    Case("no request", "नमस्ते", "hi", max_results=0),

    # ---- girls, boys, men ----
    Case("girl", "I am a girl looking for scholarships",
         must_include=("psgs-deg", ("csss-cus", "nmmss")), must_exclude=("btlpdfp",), min_results=5,
         why="btlpdfp needs a PhD and a career break"),
    Case("boy", "I am a boy studying in class 8", must_include=("nmmss",),
         must_exclude=("sukanya_samriddhi", "psgs-deg", "mmlby", "spis", "rtfwesw-sw", "mapvmy"),
         why="nmmss: selection test after class 7 marks; mapvmy needs class 10 passed"),
    Case("boy", "I am a 19 year old boy studying BTech", must_include=(("csss-cus", "pmvs"),),
         must_exclude=("psgs-deg", "spis", "rtfwesw-sw")),
    Case("man", "I am a 30 year old unemployed man from Maharashtra", must_include=("cmegp",),
         must_exclude=("mmlby", "ignwpsm", "pm_ujjwala")),
    Case("man", "I am a 35 year old man living in a village in Bihar and I need work", must_include=("mgnrega",),
         must_exclude=("mmlby",), why="mgnrega: adult in a rural area"),

    # ---- transgender ----
    Case("transgender", "I am a transgender person", must_include=("cmhtp-crwtp-smile", "smile"),
         must_exclude=("mmlby", "ignwpsm")),
    Case("transgender", "I am a 25 year old transgender person from Rajasthan and I want to start a business",
         must_include=("tuk-sept",), must_exclude=("aes", "tps", "sts"), why="aes, tps and sts are for other states"),
    Case("transgender", "I am a 30 year old transgender woman from Maharashtra", must_include=("cmhtp-crwtp-smile",),
         needs_human_review=True, why="decide whether women-only schemes such as mmlby should also be shown"),

    # ---- SC / ST / OBC / minority ----
    Case("SC", "I am an SC student in class 12", must_include=("fcssos",),
         must_exclude=("post-st", "csspremsobcsi", "manf", "icar-pms-scstc", "pmsscpecp", "rtfwesw-sw"),
         why="icar-pms-scstc needs admission to an agriculture degree; pmsscpecp is for children of sanitation workers"),
    Case("SC", "I am a 25 year old SC youth looking for skill training", must_include=("pm-daksh",)),
    Case("ST", "I belong to a scheduled tribe and I am studying BA", must_include=("post-st",),
         must_exclude=("fcssos", "csspremsobcsi", "icar-pms-scstc", "rtfwesw-sw", "bse-g"),
         why="icar-pms-scstc is for agriculture degrees; bse-g is for the Brahmin community"),
    Case("ST", "I belong to a particularly vulnerable tribal group and I need a house", must_include=("pm-janman",)),
    Case("OBC", "I am an OBC student in class 9 in a government school, my family income is 2 lakh",
         must_include=("pmyasasvipmsobcebcdnts", "csspremsobcsi"), must_exclude=("post-st", "csss-cus")),
    Case("minority", "I am a Muslim student doing a PhD", must_include=("manf",),
         must_exclude=("nmmss", "post-st", "tuk-chterts", "spmsd"),
         why="tuk-chterts is for transgender, spmsd for disabled students"),
    Case("minority", "I am a 30 year old Muslim man from Bihar and I want to start my own business",
         must_include=("mauyb",), must_exclude=("tlsgmfdc",), why="tlsgmfdc is for Gujarat"),

    # ---- students by level and course ----
    Case("student", "I am a BSc physics student", must_include=("inspire-she",),
         must_exclude=("psgs-deg", "itiscbic", "rtfwesw-sw", "sts", "post-dis"),
         why="sts is for transgender, post-dis for disabled students"),
    Case("student", "I am an LLB student looking for an internship", must_include=("itiscbic", "cvcis"),
         must_exclude=("ncessis",)),
    Case("student", "I am an MBA student looking for an internship", must_include=("cvcis",),
         must_exclude=("ncessis", "itiscbic")),
    Case("student", "I am an MBBS student and I need an education loan", must_include=(("pmvs", "pm-uspycsiss"),),
         must_exclude=("rtfwesw-sw", "sts", "spmsd", "sfsa"), why="sfsa is for school girls who topped class 10"),
    Case("student", "I am a 28 year old PhD scholar in sociology", must_include=("doctoral-fellowship",),
         must_exclude=("nmmss", "itiscbic", "vphdseitftphdc", "rsds", "pmsscpecp"),
         why="vphdseitftphdc is for electronics and IT; rsds for disabled scholars; pmsscpecp as above"),
    Case("student", "I am an ST student doing BSc agriculture", must_include=("icar-pms-scstc", "post-st")),
    Case("student", "I am an ITI student from Maharashtra", must_include=(("naps", "vtvscsgit"),),
         needs_human_review=True, why="vtvscsgit needs VJNT/SBC; decide whether naps alone is the right answer"),

    # ---- medical conditions ----
    Case("medical", "I have cancer and my family is below poverty line", must_include=("hmcpf", "ayushman_bharat"),
         must_exclude=("haps", "spis", "mbhuy", "pknsjbf", "cmfccs", "cmhtp-crwtp-smile"),
         why="heart disease in children, journalists, Arunachal government staff, transgender persons"),
    Case("medical", "I am HIV positive and I live in Puducherry", must_include=("haps",), must_exclude=("spis",)),
    Case("medical", "My father needs surgery, we live in Delhi and our family income is 2 lakh",
         must_include=("dak",), why="dak: any illness, income up to 3 lakh"),
    Case("medical", "My 8 year old son has heart disease, we are a BPL family in Madhya Pradesh",
         must_include=("mbhuy",), must_exclude=("igoapsm",), why="the beneficiary is the child, not the speaker"),
    Case("medical", "I have a rare disease and live in Haryana, my family income is 2 lakh", must_include=("fapsrd",)),
    Case("maternity", "I am 5 months pregnant", must_include=("pmsma", "jsy1"), must_exclude=("ignwpsm",)),

    # ---- household needs ----
    Case("household", "I am a woman from a BPL family and I need a gas connection", must_include=("pm_ujjwala",),
         must_exclude=("ignwpsm", "hmcpf", "fae-c"), why="widows, cancer patients, ex-convicts"),
    Case("household", "We live in a kutcha house in a village, we are below poverty line and need a house",
         must_include=("pmay_rural",), must_exclude=("apun-ghar", "v-vhcs", "faishl"),
         why="Assam government staff, fish farmers, war widows and war disabled"),
    Case("household", "I am SC from Maharashtra, I own land and need a house, my income is 90000 a year",
         must_include=("rassnb",), must_exclude=("cofhft",), why="cofhft is for Tamil Nadu"),
    Case("household", "I need help paying my electricity bill in Madhya Pradesh", must_include=("sbbs",),
         needs_human_review=True, why="sbbs is only for registered labourers; decide whether to show it to everyone"),

    # ---- farmers, workers, business ----
    Case("farmer", "I am a 30 year old small farmer with 1 acre of land in Maharashtra",
         must_include=("pmkisan", "namo-shetkari-mahasanman-nidhi-yojana", "pmkmdy")),
    Case("farmer", "मैं एक किसान हूँ", "hi", must_include=("pmkisan", "pmfby", "kcc")),
    Case("fisherman", "I am a fisherman from Goa", must_include=("sib", ("fapllf", "fapcnfclt26ffiw")),
         must_exclude=("dvrsf",), why="dvrsf is for Gujarat"),
    Case("worker", "I am a construction worker from Haryana", must_include=("gpt-hbocwwb",),
         must_exclude=("nsatsy", "adacw"), why="nsatsy is for Rajasthan, adacw for Delhi"),
    Case("worker", "I am a street vendor and I need a loan", must_include=("pm-svanidhi",),
         must_exclude=("fsl", "spebj", "gbs"), why="study abroad, journalists, sanitation workers"),
    Case("worker", "I am a 40 year old carpenter", must_include=("pmv",)),
    Case("business", "I am a woman and I need a loan to start a business", must_include=("pm_mudra", "sui")),
    Case("artist", "I am a 62 year old folk artist and I earn 3000 rupees a month", must_include=("sfava",)),

    # ---- widows, homemakers ----
    Case("widow", "I am a widow from Maharashtra", must_include=("ignwpsm", "mmlby"),
         must_exclude=("ignwpsmp", "wspsl"), why="BPL status is unknown, so ignwpsm should be shown as 'check'"),
    Case("widow", "मी ४५ वर्षांची विधवा आहे, महाराष्ट्रात राहते आणि आमचे कुटुंब दारिद्र्यरेषेखाली आहे", "mr",
         must_include=("ignwpsm", "mmlby"), must_exclude=("igoapsm",)),
    Case("homemaker", "मी महाराष्ट्रातील गृहिणी आहे", "mr", must_include=("mmlby",), must_exclude=("igoapsm",),
         why="the Marathi word is feminine"),
    Case("student", "मैं इंजीनियरिंग की छात्रा हूँ", "hi", must_include=("psgs-deg",), must_exclude=("spis",),
         why="the Hindi word means female student"),

    # ---- disability ----
    Case("disability", "I am a 35 year old from Punjab with 80% disability", must_include=("igndpsp",),
         must_exclude=("faaadp",), why="faaadp is for Maharashtra"),
    Case("disability", "I am a class 10 student with 60% disability, family income 1.5 lakh",
         must_include=("pre-dis",), must_exclude=("sak-dip", "post-dis"), why="post-dis starts at class 11"),
    Case("disability", "I am a diploma engineering student with 50% disability", must_include=("sak-dip", "post-dis"),
         must_exclude=("pre-dis",)),
    Case("disability", "मैं विकलांग हूँ", "hi", must_include=("nhis",), needs_human_review=True,
         why="nhis covers only National Trust Act disabilities; decide whether to show it when the type is unknown"),

    # ---- seniors ----
    Case("senior", "I am a 70 year old man from Maharashtra, below poverty line", must_include=("igoapsm",),
         must_exclude=("ignwpsm", "mmlby", "apy", "igoapsl")),
    Case("senior", "मैं 68 साल का हूँ, सिक्किम में रहता हूँ और हमारा परिवार गरीबी रेखा से नीचे है", "hi",
         must_include=("ignoaps-sikkim",), must_exclude=("igoapsm",)),

    # ==== vague: every relevant scheme, whatever the state ====
    vague("boy", "I am a boy", must_include=("nmmss", "csss-cus"), min_results=20,
          must_exclude=("sukanya_samriddhi", "psgs-deg", "mmlby", "pmkisan", "lvsh")),
    vague("woman", "I am a woman", must_include=("mmlby", "cmlby", "lbs-wb", "subhadra"),
          must_exclude=("ignwpsm", "igoapsm", "malmtc", "pmkisan")),
    vague("SC", "I am an SC student", must_include=("fcssos", "pmsscstb", "rosch"), min_results=20,
          must_exclude=("post-st", "csspremsobcsi", "mapvmy", "pmsfbcs", "csssscspscc", "lvsh"),
          why="mapvmy and pmsfbcs are for backward classes; csssscspscc is a cattle shed, lvsh a business loan"),
    vague("household", "I need a house", must_include=("pmay_rural", "bay", "rassnb", "pduayebc"),
          must_exclude=("ombgh", "hfsaed", "gwwh", "v-vhcs", "pm_ujjwala"), why="three hostels, fish farmers, cooking gas"),
    vague("business", "I need a loan", must_include=("pm_mudra", "sui", "kcc"), must_exclude=("nmmss", "pmkisan")),
    vague("medical", "I need health insurance", must_include=("ayushman_bharat", "cmchis-tn", "cmhisn"),
          must_exclude=("pmfby", "lisulm", "pmsma"), why="crop and livestock insurance, pregnancy check-ups"),
    vague("student", "I am looking for an internship", must_include=("tnsfdcis", "ncessis", "cvcis", "itiscbic", "naps"),
          must_exclude=("nmmss", "mgnrega", "cmegp"), max_results=12, why="naps is an apprenticeship"),
    vague("senior", "I need a pension", must_include=("apy", "igoapsm", "ignoaps-sikkim"), must_exclude=("nmmss", "mmlby")),
    vague("senior", "I am a senior citizen", must_include=("igoapsm", "ignoaps-sikkim"),
          must_exclude=("nmmss", "apy", "sukanya_samriddhi", "cmegp"), why="apy is for ages 18 to 40"),
    vague("widow", "I am a widow", must_include=("ignwpsm", "ignwpsmp", "cmenspy"), must_exclude=("malmtc", "nmmss", "fawwdf")),
    vague("disability", "I am a person with disability", must_include=("igndpsp", "sbstspddsy"),
          must_exclude=("sts", "ignwpsm", "lvsh")),
    vague("unemployed", "I am an unemployed youth", must_include=("uyegp", "cmegp"), must_exclude=("pmkisan", "igoapsm")),
    vague("ST", "I am a tribal farmer", must_include=("pmkisan", "ihdptaf"), must_exclude=("csssscspscc", "apdccsifdsgc"),
          why="SC only and general category only"),
    vague("worker", "I am a street vendor", must_include=("pm-svanidhi",), must_exclude=("pmkisan", "nmmss", "pmsma")),
    vague("senior", "मुझे पेंशन चाहिए", "hi", must_include=("apy", "igoapsm"), must_exclude=("nmmss", "pm_mudra")),
    vague("student", "எனக்கு கல்வி உதவித்தொகை வேண்டும்", "ta", must_include=("csss-cus", "nmmss"), min_results=20,
          must_exclude=("pm_mudra", "pmkisan", "apy"), why="Tamil: I need a scholarship"),
    vague("student", "నాకు ఇంటర్న్‌షిప్ కావాలి", "te", must_include=("tnsfdcis", "cvcis", "naps"),
          must_exclude=("nmmss", "mgnrega"), why="Telugu: I need an internship"),
    vague("household", "আমার একটি বাড়ি দরকার", "bn", must_include=("pmay_rural", "bay"), must_exclude=("ombgh", "nmmss"),
          why="Bengali: I need a house"),
    vague("business", "મારે લોન જોઈએ છે", "gu", must_include=("pm_mudra", "sui"), must_exclude=("nmmss", "pmkisan"),
          why="Gujarati: I need a loan"),
    vague("no request", "I live in Maharashtra", max_results=0, why="a place alone does not say who or what for"),

    # ==== specific: a short list, core criteria confirmed, no other state ====
    specific("student", "I am a 20 year old engineering girl student from Maharashtra",
             must_include=("psgs-deg", "csss-cus", "pm-uspycsiss"), max_results=15,
             must_exclude=("ndd", "mmlby", "remkcy", "spmsd", "mabcstss"), why="mmlby starts at 21; ndd is for women farmers"),
    specific("student", "I am a 19 year old SC boy studying BA in Madhya Pradesh, my family income is 1 lakh",
             must_include=("rosch", "csss-cus"), must_exclude=("ssocsc", "fufs", "pmsscstb", "pmatcs", "stgca"), max_results=20,
             why="class 1-5, class 1-8, Bihar, disabled students, girls"),
    specific("woman", "I am a 30 year old woman from Odisha and our family income is 1 lakh a year",
             must_include=("subhadra",), must_exclude=("mmlby", "lbs-wb", "cmlby"), max_results=15),
    specific("homemaker", "I am a 35 year old married housewife from Madhya Pradesh",
             must_include=("cmlby",), must_exclude=("mmlby", "kspy", "ignwpsmp"), max_results=15),
    specific("woman", "I am a 40 year old woman from West Bengal, my income is 60000 a year",
             must_include=("lbs-wb", "aywb"), must_exclude=("subhadra", "mmlby"), max_results=15),
    specific("SC", "I am a 25 year old unemployed SC man from Haryana",
             must_include=("lvsh",), must_exclude=("wcbpls", "fapsrd", "csssscspscc", "aapd"), max_results=15),
    specific("farmer", "I am a 62 year old man, a small farmer from Rajasthan",
             must_include=("slesvkspy", "pmkisan"), must_exclude=("igoapsm", "aby", "bvby"), max_results=20),
    specific("transgender", "I am a 30 year old transgender person from Rajasthan and my income is 1 lakh a year",
             must_include=("tuk-sept", "tuk-tpt"), must_exclude=("sts", "aes", "tps"), max_results=15),
    specific("widow", "I am a 45 year old widow from Madhya Pradesh, we are below poverty line",
             must_include=("ignwpsmp", "cmlby"), must_exclude=("ignwpsm", "cmenspy"), max_results=15),
    specific("disability", "I am a 30 year old man from Haryana with 60% disability and I want to start a small business",
             must_include=("sbstspddsy",), must_exclude=("scsfr", "fansgdcs", "lvsh"), max_results=15),
    specific("SC", "I am a 16 year old SC girl in class 11 in Madhya Pradesh",
             must_include=("stgca", "rosch"), must_exclude=("ssocsc", "kspy", "grsscgs", "csssscspscc"), max_results=20),
    specific("boy", "I am a 12 year old boy studying in class 7 in a government school in Madhya Pradesh",
             must_include=("fufs",), must_exclude=("ssocsc", "kspy", "dspy", "rosch"), max_results=15),
    specific("unemployed", "I am a 28 year old unemployed man from Tamil Nadu and I want to start a business",
             must_include=("uyegp",), must_exclude=("cmegp", "aspie"), max_results=15, why="aspie is for tribal people"),
    specific("worker", "I am a 35 year old male construction worker from Delhi",
             must_include=("pbcw",), must_exclude=("gpt-hbocwwb", "nsatsy"), max_results=15),
    specific("ST", "I am a 40 year old tribal farmer from Gujarat",
             must_include=("ihdptaf", "pmkisan"), must_exclude=("csssscspscc", "apdccsifdsgc", "ahtn"), max_results=40),
    specific("girl", "My daughter is 8 years old, we live in Uttar Pradesh and our family income is 1 lakh",
             must_include=("sukanya_samriddhi", "ksy"), must_exclude=("cmgcpsii", "lpy", "bsy-pudu", "mgs"), max_results=15),
    specific("boy", "I am a 17 year old boy in class 12 from Rajasthan",
             must_include=("rpkpcy",), must_exclude=("aby", "osh", "sfsa", "csss-cus"), max_results=15,
             why="girls only, ST only, girls only; csss-cus starts after class 12"),
    specific("minority", "I am a 32 year old Muslim woman from Gujarat and I need a loan",
             must_include=("tlsgmfdc",), must_exclude=("mauyb", "msygtkdc", "elgbcdc"), max_results=15),
    specific("SC", "मैं 22 साल की अनुसूचित जाति की छात्रा हूँ, बिहार में रहती हूँ और बीए कर रही हूँ", "hi",
             must_include=("pmsscstb",), must_exclude=("jscpmss", "grsscgs", "bcebcgrhs"), max_results=20),
    specific("woman", "मी २५ वर्षांची महिला आहे, महाराष्ट्रात राहते आणि माझे वार्षिक उत्पन्न १ लाख आहे", "mr",
             must_include=("mmlby",), must_exclude=("cmlby", "lbs-wb", "ignwpsm"), max_results=15),
]
