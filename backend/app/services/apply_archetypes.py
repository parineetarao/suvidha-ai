"""
What the application-preparation flow asks for one scheme, as data.

An archetype is a kind of scheme (farm, scholarship, pension, ...) with the questions its official form usually
asks. select_archetypes() picks at most two for a scheme from its match_spec, its document types and its name.
The answers stay in the browser: the server only describes the questions. Nothing here calls the LLM.

  PROFILE_FIELDS   the eligibility facts /readiness may receive (the kit's `needs`)
  ARCHETYPES       scheme-specific questions
  DOC_PREFILLS     which details a scanned document can suggest (field keys of the Task 7 registry)
"""
import re

from app.services.vocab import CATEGORIES, FIELDS, LEVELS, OCCUPATION_GROUPS

SENSITIVITIES = ("normal", "personal", "sensitive")
MAX_ARCHETYPES = 2
GENERIC = "generic"

_YES_NO = [("yes", "Yes"), ("no", "No")]


def _q(key, label, qtype, why, sensitivity="normal", options=(), can_skip=True):
    assert sensitivity in SENSITIVITIES and qtype in ("text", "number", "select", "date", "yesno")
    if qtype == "yesno":
        options = _YES_NO
    return {"key": key, "label_en": label, "type": qtype, "sensitivity": sensitivity, "why_en": why,
            "can_skip": can_skip, "options": [{"value": v, "label_en": lab} for v, lab in options]}


_LEVEL_LABELS = {"primary": "Class 1-8", "secondary": "Class 9-10", "higher_secondary": "Class 11-12",
                 "diploma_iti": "ITI / diploma", "undergraduate": "Graduation (UG)", "postgraduate": "Post-graduation (PG)",
                 "doctoral": "PhD / research"}

# ---- the eligibility facts (the only personal details that /readiness accepts) ----
PROFILE_FIELDS = {f["key"]: f for f in [
    _q("state", "State you live in", "select", "Many schemes are only for residents of one state.", can_skip=False),
    _q("age", "Age (years)", "number", "This scheme has an age limit.", "personal"),
    _q("gender", "Gender", "select", "This scheme is for applicants of one gender.", "personal",
       [("female", "Female"), ("male", "Male"), ("other", "Other")]),
    _q("annual_income", "Family income per year (Rs)", "number", "This scheme has an income limit.", "personal"),
    _q("category", "Social category", "select", "This scheme is reserved for some categories.", "sensitive",
       [(c, c) for c in CATEGORIES]),
    _q("is_widow", "Are you a widow?", "yesno", "This scheme is for widows.", "sensitive"),
    _q("is_bpl", "Do you hold a BPL (below poverty line) card?", "yesno", "This scheme is for BPL families.",
       "personal"),
    _q("disability_percentage", "Disability percentage on your certificate", "number",
       "This scheme needs a minimum disability percentage.", "sensitive"),
    _q("occupation_group", "Your main work", "select", "This scheme is for people in certain kinds of work.",
       "normal", [(o, o.replace("_", " ").capitalize()) for o in OCCUPATION_GROUPS]),
    _q("education_level", "Level you study at now", "select", "This scheme is for students at certain levels.",
       "normal", [(lv, _LEVEL_LABELS[lv]) for lv in LEVELS]),
    _q("field_of_study", "Field of study", "select", "This scheme is for certain courses.", "normal",
       [(f, f.capitalize()) for f in FIELDS]),
]}

# ---- scheme-specific questions ----
_RATION = [("aay", "Antyodaya (AAY)"), ("bpl", "BPL / Priority household"), ("apl", "APL / Non-priority"),
           ("none", "No ration card")]

ARCHETYPES = {
    "farmer_land": ("Farm details", [
        _q("land_area_acres", "Land you cultivate (acres)", "number", "Benefits often depend on the size of the holding."),
        _q("land_ownership", "Land ownership", "select", "Owners, tenants and sharecroppers are treated differently.",
           options=[("owner", "Owner"), ("joint_owner", "Joint owner"), ("tenant", "Tenant"),
                    ("sharecropper", "Sharecropper")]),
        _q("survey_number", "Survey / Khasra / Gat number", "text", "The form asks for it exactly as on the land record.",
           "personal"),
        _q("livestock_count", "Number of cattle or other livestock", "number", "Some farm schemes ask about animals."),
        _q("irrigation_source", "Irrigation", "select", "Some schemes are only for irrigated or only for rain-fed land.",
           options=[("rainfed", "Rain-fed"), ("well", "Well / borewell"), ("canal", "Canal"),
                    ("drip", "Drip / sprinkler"), ("other", "Other")]),
    ]),
    "student_education": ("Student details", [
        _q("institution_name", "School or college name", "text", "The institution has to confirm your application."),
        _q("course_or_class", "Class or course", "text", "The amount depends on the class or course."),
        _q("study_year", "Year of study", "select", "Renewals and fresh applications are handled differently.",
           options=[("1", "1st year"), ("2", "2nd year"), ("3", "3rd year"), ("4", "4th year"), ("5", "5th year or later"),
                    ("school", "School (class 1-12)")]),
        _q("last_exam_percentage", "Marks in the last exam (%)", "number", "Many scholarships have a minimum percentage.",
           "personal"),
        _q("institution_type", "Type of institution", "select", "Some schemes cover only government or aided institutions.",
           options=[("government", "Government"), ("aided", "Government-aided"), ("private", "Private")]),
        _q("is_hosteller", "Do you stay in a hostel?", "yesno", "Hostellers and day scholars get different rates."),
    ]),
    "homemaker_woman": ("Household details", [
        _q("marital_status", "Marital status", "select", "Several schemes for women depend on it.", "personal",
           [("married", "Married"), ("unmarried", "Unmarried"), ("widowed", "Widowed"), ("divorced", "Divorced"),
            ("deserted", "Deserted / separated")]),
        _q("daughters_count", "Number of daughters", "number", "Schemes for girls limit the number of daughters covered.",
           "personal"),
        _q("family_income_source", "Main source of family income", "select", "The form asks how the family earns.",
           "personal", [("farming", "Farming"), ("daily_wage", "Daily wage"), ("salary", "Salary"),
                        ("business", "Small business"), ("pension", "Pension"), ("none", "No regular income")]),
        _q("ration_card_type", "Ration card type", "select", "It is the usual proof of the family's income level.",
           "personal", _RATION),
    ]),
    "maternity": ("Maternity details", [
        _q("delivery_or_birth_date", "Expected delivery date, or the child's date of birth", "date",
           "Instalments are tied to dates around the delivery.", "sensitive"),
        _q("pregnancy_registered", "Is the pregnancy registered at an Anganwadi or health centre?", "yesno",
           "Registration is normally the first condition.", "sensitive"),
        _q("child_order", "Which child is this?", "select", "Many maternity benefits cover only the first or second child.",
           "sensitive", [("1", "First"), ("2", "Second"), ("3", "Third or later")]),
        _q("institutional_delivery", "Delivery in a hospital or health centre?", "select",
           "Some benefits need an institutional delivery.", "sensitive",
           [("yes", "Yes"), ("no", "No"), ("not_yet", "Not delivered yet")]),
    ]),
    "widow_destitute": ("Widow / family details", [
        _q("spouse_death_year", "Year of spouse's death", "number", "It must match the death certificate.", "sensitive"),
        _q("dependents_count", "Number of dependent children", "number", "Some schemes pay more for dependent children.",
           "personal"),
        _q("not_remarried", "I have not remarried", "yesno", "These pensions stop on remarriage; the form asks you to declare it.",
           "sensitive"),
    ]),
    "senior_pension": ("Pension details", [
        _q("other_pension", "Do you already receive another government pension?", "yesno",
           "Most pensions cannot be combined; the form asks you to declare it.", "personal"),
    ]),
    "disability": ("Disability details", [
        _q("disability_type", "Type of disability", "select", "It must match your disability certificate.", "sensitive",
           [("locomotor", "Locomotor"), ("visual", "Visual"), ("hearing", "Hearing / speech"),
            ("intellectual", "Intellectual / developmental"), ("mental_illness", "Mental illness"),
            ("multiple", "Multiple"), ("other", "Other")]),
        _q("disability_percentage_cert", "Disability percentage on the certificate", "number",
           "Most schemes need 40% or more.", "sensitive"),
        _q("has_udid", "Do you have a UDID card?", "yesno", "Many portals now ask for the UDID number.", "sensitive"),
    ]),
    "worker_labour": ("Work details", [
        _q("worker_type", "Type of work", "select", "Welfare boards are organised by type of work.",
           options=[("construction", "Building / construction"), ("agricultural", "Farm labour"),
                    ("fishing", "Fishing"), ("domestic", "Domestic work"), ("artisan", "Artisan / craft"),
                    ("street_vendor", "Street vending"), ("transport", "Driver / transport"), ("other", "Other")]),
        _q("board_registered", "Are you registered with the labour welfare board or on e-Shram?", "yesno",
           "Most worker benefits need a live registration."),
        _q("days_worked_last_year", "Days worked in the last 12 months", "number",
           "Construction-worker boards need at least 90 days."),
    ]),
    "business_loan": ("Business details", [
        _q("business_type", "Type of business", "select", "Loan limits differ by activity.",
           options=[("manufacturing", "Manufacturing"), ("trading", "Trading / shop"), ("services", "Services"),
                    ("farm_allied", "Dairy, poultry or other farm-allied"), ("new", "Not started yet")]),
        _q("business_age_years", "Years the business has been running", "number",
           "New and existing units are assessed differently."),
        _q("loan_amount_needed", "Amount needed (Rs)", "number", "It decides the loan category.", "personal"),
        _q("has_existing_loans", "Do you have any loan running now?", "yesno", "Lenders ask about existing loans and defaults.",
           "personal"),
        _q("has_udyam", "Do you have Udyam registration?", "yesno", "Many business schemes need it."),
    ]),
    "housing": ("Housing details", [
        _q("current_house_type", "Your present house", "select", "Housing schemes are for families without a pucca house.",
           "personal", [("none", "No house"), ("kutcha", "Kutcha"), ("semi_pucca", "Semi-pucca"), ("pucca", "Pucca"),
                        ("rented", "Rented")]),
        _q("owns_land_for_house", "Do you own land to build on?", "yesno", "Construction support needs a plot in your name.",
           "personal"),
        _q("previous_housing_benefit", "Has your family received a government house before?", "yesno",
           "A family can normally benefit only once."),
    ]),
    "health_insurance": ("Family and cover details", [
        _q("family_size", "Number of family members", "number", "Health cover is usually per family.", "personal"),
        _q("ration_card_type", "Ration card type", "select", "It is the usual proof of the family's income level.",
           "personal", _RATION),
        _q("has_existing_cover", "Do you already have health insurance or a government health card?", "yesno",
           "Some schemes exclude families that are already covered.", "personal"),
    ]),
    "skill_employment": ("Education and work details", [
        _q("highest_education", "Highest education", "select", "Courses have a minimum qualification.",
           options=[("below_8", "Below class 8"), ("class_8", "Class 8"), ("class_10", "Class 10"),
                    ("class_12", "Class 12"), ("iti_diploma", "ITI / diploma"), ("graduate", "Graduate or above")]),
        _q("employment_status", "Are you working now?", "select", "Many schemes are only for the unemployed.",
           options=[("unemployed", "Not working"), ("self_employed", "Self-employed"), ("employed", "Employed"),
                    ("student", "Studying")]),
        _q("trade_or_sector", "Trade or sector you want", "text", "You choose a trade when you register."),
        _q("experience_years", "Years of work experience", "number", "Some courses recognise prior experience."),
    ]),
    GENERIC: ("Additional details", []),
}
GROUP_LABELS_EN = {name: label for name, (label, _) in ARCHETYPES.items()}

# ---- selection ----
# (archetype, points) for each signal; a name match alone is enough, a broad topic alone is not.
_OCCUPATIONS = {
    "farmer": ("farmer_land", 3), "agricultural_laborer": ("worker_labour", 2), "student": ("student_education", 3),
    "construction_worker": ("worker_labour", 3), "unorganised_worker": ("worker_labour", 3),
    "fisherman": ("worker_labour", 3), "artisan_craftsperson": ("worker_labour", 2),
    "entrepreneur": ("business_loan", 3), "self_employed": ("business_loan", 2), "unemployed": ("skill_employment", 3),
    "artist_performer": ("worker_labour", 2),
}
_FLAGS = {"widow": ("widow_destitute", 4), "disabled": ("disability", 4), "senior_citizen": ("senior_pension", 4)}
_TOPICS = {
    "agriculture": ("farmer_land", 3), "scholarship": ("student_education", 3), "education": ("student_education", 2),
    "internship": ("skill_employment", 2), "loan": ("business_loan", 3), "employment": ("skill_employment", 2),
    "skill_training": ("skill_employment", 3), "health": ("health_insurance", 3), "insurance": ("health_insurance", 2),
    "pension": ("senior_pension", 3), "housing": ("housing", 3), "maternity": ("maternity", 4),
    "marriage": ("homemaker_woman", 3),
}
_GROUPS = {
    "construction_worker_family": ("worker_labour", 3), "labour_board_member": ("worker_labour", 3),
    "fisher_family": ("worker_labour", 3), "sanitation_worker_family": ("worker_labour", 2),
    "transport_worker_family": ("worker_labour", 2), "destitute": ("widow_destitute", 3),
    "single_woman": ("widow_destitute", 3), "orphan": ("widow_destitute", 2),
    "domestic_violence_survivor": ("homemaker_woman", 3), "artist": ("worker_labour", 2),
}
_NEEDS = {"loan": ("business_loan", 2), "housing": ("housing", 3), "ration_food": ("homemaker_woman", 2),
          "water_sanitation": ("housing", 2), "electricity": ("housing", 2), "lpg": ("homemaker_woman", 2),
          "cash_transfer": ("homemaker_woman", 0)}
_DOCS = {
    "land_record": ("farmer_land", 2), "marksheet": ("student_education", 2), "bonafide_letter": ("student_education", 2),
    "education_certificate": ("student_education", 1), "disability_certificate": ("disability", 3),
    "death_certificate": ("widow_destitute", 2), "eshram_card": ("worker_labour", 2), "job_card": ("worker_labour", 2),
    "udyam_registration": ("business_loan", 3), "marriage_certificate": ("homemaker_woman", 2),
}
_NAMES = [(a, re.compile(p, re.I)) for a, p in [
    ("farmer_land", r"kisan|krishi|farmer|\bfarm\b|crop|irrigation|horticult|livestock|dairy|animal husbandry|agricultur|seed|tractor"),
    ("student_education", r"scholar|student|fellowship|shiksha|vidya|coaching|matric|tuition|\bschool\b|education"),
    ("maternity", r"matru|matri|maternity|pregnan|janani|delivery|prasuti"),
    ("widow_destitute", r"widow|vidhwa|vidhva|destitute|nirashrit|deserted|orphan"),
    ("senior_pension", r"old age|vridha|vruddh|senior citizen|elderly|vayo|aged"),
    ("disability", r"disab|divyang|handicap|\bblind\b|\bdeaf\b"),
    ("worker_labour", r"labou?r|worker|shramik|mazdoor|bocw|fisher|weaver|artisan"),
    ("business_loan", r"mudra|\bloan\b|enterprise|start-?up|udyam|self[- ]employ|entrepreneur|margin money|credit"),
    ("housing", r"awas|housing|gharkul|\bhouse\b|toilet|shelter"),
    ("health_insurance", r"arogya|health|medical|insurance|bima|treatment|hospital|ayushman"),
    ("skill_employment", r"skill|kaushal|training|rojgar|rozgar|employment|apprentice|unemploy"),
    ("homemaker_woman", r"mahila|ladli|ladki|bahin|behna|women|woman|\bgirl|kanya|beti|marriage|vivah|shaadi"),
]]
# Order used to break a tie: the narrower kind of scheme first.
_ORDER = ["maternity", "widow_destitute", "disability", "senior_pension", "student_education", "farmer_land",
          "worker_labour", "housing", "business_loan", "health_insurance", "skill_employment", "homemaker_woman"]
_THRESHOLD = 3


def archetype_scores(spec, doc_types=(), name=""):
    """{archetype: points}. Pure: the same inputs always give the same answer."""
    spec = spec or {}
    scores = dict.fromkeys(_ORDER, 0)

    def add(hit):
        if hit:
            scores[hit[0]] += hit[1]

    for o in spec.get("occupations_any") or []:
        add(_OCCUPATIONS.get(o))
    for f in spec.get("flags_all") or []:
        add(_FLAGS.get(f))
    for t in spec.get("topics") or []:
        add(_TOPICS.get(t))
    for g in spec.get("special_groups") or []:
        add(_GROUPS.get(g))
    for n in spec.get("household_needs") or []:
        add(_NEEDS.get(n))
    for d in set(doc_types or ()):
        add(_DOCS.get(d))
    if spec.get("levels"):
        scores["student_education"] += 2
    if spec.get("conditions"):
        scores["health_insurance"] += 3
    for a, pat in _NAMES:
        if pat.search(name or ""):
            scores[a] += 3
    if (spec.get("gender") or spec.get("target_gender")) == "female":
        scores["homemaker_woman"] += 2
        if "cash_assistance" in (spec.get("topics") or []):
            scores["homemaker_woman"] += 1
    age_min = spec.get("age_min")
    if isinstance(age_min, (int, float)) and age_min >= 55:
        scores["senior_pension"] += 2          # with a pension topic or name; a pilgrimage for the over-60s is not a pension
    return scores


def select_archetypes(spec, doc_types=(), name=""):
    """At most two archetypes, strongest first; ["generic"] when nothing reaches the threshold."""
    scores = archetype_scores(spec, doc_types, name)
    ranked = sorted((a for a in _ORDER if scores[a] >= _THRESHOLD), key=lambda a: (-scores[a], _ORDER.index(a)))
    if not ranked:
        return [GENERIC]
    picked = ranked[:1]
    # a second one only if it is nearly as strong: a weak second archetype adds questions nobody will be asked
    if len(ranked) > 1 and scores[ranked[1]] >= max(_THRESHOLD + 1, scores[ranked[0]] - 2):
        picked.append(ranked[1])
    return picked[:MAX_ARCHETYPES]


def questions_for(archetypes):
    """The questions of the given archetypes, without repeats. An unknown archetype counts as generic."""
    seen, out = set(), []
    for a in archetypes:
        group = a if a in ARCHETYPES else GENERIC
        for q in ARCHETYPES[group][1]:
            if q["key"] not in seen:
                seen.add(q["key"])
                out.append({**q, "group": group, "options": [dict(o) for o in q["options"]]})
    return out


# ---- documents ----
# Details a scan of each document type can suggest. Keys are FieldKey in frontend/lib/document-readiness/types.ts.
_PERSON = ["full_name", "date_of_birth", "gender"]
DOC_PREFILLS = {
    "aadhaar": _PERSON + ["state", "pincode", "father_or_spouse_name"],
    "pan_card": ["full_name", "date_of_birth", "father_or_spouse_name"],
    "voter_id": ["full_name", "gender", "father_or_spouse_name"],
    "driving_licence": _PERSON,
    "passport": _PERSON,
    "bank_passbook": ["account_holder_name", "ifsc", "bank_name", "branch"],
    "income_certificate": ["full_name", "annual_income", "state"],
    "caste_certificate": ["full_name", "category", "state"],
    "domicile_certificate": ["full_name", "state"],
    "ration_card": ["full_name", "state", "pincode"],
    "land_record": ["survey_number", "land_area", "land_owner_name", "state"],
    "disability_certificate": ["full_name", "disability_percentage"],
    "birth_certificate": ["full_name", "date_of_birth"],
    "marksheet": ["full_name", "date_of_birth"],
    "bonafide_letter": ["full_name", "date_of_birth"],
    "eshram_card": _PERSON + ["father_or_spouse_name"],
    "job_card": ["full_name", "father_or_spouse_name", "state", "category"],
    "udyam_registration": ["state", "pincode"],
}

# ---- privacy metadata ----
NEVER_SENT_EN = [
    "Photos or scans of your documents",
    "Text read from your documents",
    "Full Aadhaar, PAN, bank account or other ID numbers",
    "Your name, date of birth, address or phone number",
    "Your answers to the scheme questions",
]
