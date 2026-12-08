"""
Tags corrected by reading the scheme's eligibility text, where the LLM got them wrong. scripts/tag_schemes.py
applies them on every run and after every LLM answer, so re-tagging cannot undo them.
"""
NO_GROUP = {"special_groups": []}

FIXES = {
    # open to people outside the tagged group, so the tag would hide the scheme from them
    "cmlby": NO_GROUP,                     # married women as well as widowed, divorced and abandoned ones
    "pm-daksh": NO_GROUP,                  # SC, OBC, EWS, nomadic tribes or sanitation workers
    "pmyasasvipmsobcebcdnts": NO_GROUP,    # OBC, EBC or nomadic tribes
    "mmsby": NO_GROUP,                     # ration card holders, farmers and traders too
    "ptwadwc": NO_GROUP,                   # widows or destitute women
    "famdpwog": NO_GROUP,                  # daughters of widows, or orphan girls
    "smile": {"special_groups": [], "target_gender": "transgender"},
    "smas": {"target_gender": None},       # for the couple
    # craftspeople, which is an occupation, not performing artists
    "hmp": NO_GROUP,
    "hrs-g": NO_GROUP,
    "nhdp-dba-saic": NO_GROUP,
    # missing or wrong group
    "kcvy": {"special_groups": ["sportsperson"]},
    "vssay": {"special_groups": ["labour_board_member"]},                        # registered unorganised workers
    "swasfwidc": {"special_groups": ["destitute", "domestic_violence_survivor"]},    # homeless women
    "eicca": {"conditions": ["developmental_disability"]},                       # autism
    "ksy": {"target_gender": "female"},                                          # money for daughters

    # ---- the fixes below also correct fields of scripts/extract_match_specs.py ----
    # a caste group named by the scheme but missing from its spec, so everyone else saw it
    "pmsfbcs": {"categories_any": ["OBC"]},
    "bcfsss": {"categories_any": ["OBC"]},
    "oecp-mea": {"categories_any": ["OBC"]},                   # most backward communities among OBC
    "pmsssebc": {"categories_any": ["OBC"]},                   # socially and educationally backward class
    "pashupalangbcdc": {"categories_any": ["OBC"]},            # the same
    "msygtkdc": {"categories_any": ["OBC"]},                   # Thakor and Koli
    "pmsp": {"categories_any": ["OBC"]},                       # BC, MBC and denotified communities
    "fatssfshsa": {"categories_any": ["SC"], "levels": ["postgraduate", "doctoral"]},    # Master's and PhD abroad
    "ppma": {"categories_any": ["Minority"]},                  # description: notified minority communities
    # wrong levels
    "mapvmy": {"categories_any": ["OBC"], "levels": ["higher_secondary"]},               # EBC who passed class 10
    "icar-pms-scstc": {"levels": ["undergraduate"]},           # admitted to an agriculture degree
    "post-dis": {"levels": ["higher_secondary", "diploma_iti", "undergraduate", "postgraduate"]},    # from class 11
    # The text guarantees the award to all eligible girls of 13 states and UTs; girls elsewhere compete for state
    # quotas (AICTE operating manual). It is not limited to those 13.
    "psgs-deg": {"states": []},
    "pm_ujjwala": {"topics": []},                              # cooking gas, tagged housing; the need "lpg" stays
    "pm-svanidhi": {"occupations_any": ["self_employed"]},     # street vendors; the spec named nobody

    # ---- wrong answers when the schemes flagged by scripts/audit_specs.py were tagged again (task 5) ----
    "nssfp": {"fields": []},                                   # solar sciences as well as engineering
    "pmbjp": {"fields": []},                                   # may employ a pharmacist instead of being one
    "scpsuk": {"levels": ["secondary", "higher_secondary", "undergraduate", "postgraduate"]},    # no PhD students
    # money for a daughter's or wife's event, but the father or husband can be the applicant
    "maddapp-i": {"target_gender": None},
    "mgs-tbocwwb": {"target_gender": None},
    "mbs-t": {"target_gender": None},
}
