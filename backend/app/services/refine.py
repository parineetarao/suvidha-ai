"""
Which missing facts would narrow the current results most. Counted from the criteria that evaluate() reported as
unknown for each result, so a suggestion is never about something no result depends on.
"""
from app.services.vocab import FLAG_LABELS

# fact -> (label shown to the user, the evaluate() labels it would answer). Order breaks ties.
FACTS = {
    "age": ("Your age", {"age", FLAG_LABELS["senior_citizen"]}),
    "state": ("The state you live in", {"state of residence"}),
    "category": ("Your caste category (SC, ST, OBC or General)", {"caste category"}),
    "income": ("Your family's yearly income", {"annual income"}),
    "occupation": ("Your work, or whether you are a student", {"occupation"}),
    "education_level": ("Your class or level of study", {"education level"}),
    "field_of_study": ("Your course or subject", {"field of study"}),
    "gender": ("Your gender", {"gender", FLAG_LABELS["transgender"]}),
    "bpl": ("Whether your family is below the poverty line (BPL)", {FLAG_LABELS["bpl"]}),
    "disability": ("Whether you have a disability", {FLAG_LABELS["disabled"]}),
    "widow": ("Whether you are a widow", {FLAG_LABELS["widow"]}),
}


def missing_facts(decisions, limit=3):
    """[(fact key, English label, number of results that depend on it)], most useful first."""
    counts = dict.fromkeys(FACTS, 0)
    for d in decisions:
        unknown = set(d.ev["core_unknown"] + d.ev["sec_unknown"])
        for key, (_, answers) in FACTS.items():
            counts[key] += bool(unknown & answers)
    best = sorted((k for k in FACTS if counts[k]), key=lambda k: -counts[k])     # stable: ties keep the order above
    return [(k, FACTS[k][0], counts[k]) for k in best[:limit]]
