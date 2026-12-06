from app.services.match_spec import (confidence, evaluate, explain_en, has_basis, normalize_profile,
                                     normalize_spec, status_of)


def spec(**kw):
    base = {"institutional": False, "states": [], "gender": None, "age_min": None, "age_max": None,
            "income_max": None, "categories_any": [], "flags_all": [], "occupations_any": [],
            "other_conditions": []}
    base.update(kw)
    return base


PROF = normalize_profile({"age": 46, "occupation": "professor", "state": "Maharashtra", "is_student": False})


def test_age_violation_excludes():
    assert evaluate(spec(age_min=60), PROF)["excluded"]


def test_engineer_only_excludes_professor():
    assert evaluate(spec(occupations_any=["engineer_scientist"]), PROF)["excluded"]


def test_student_only_excludes_non_student():
    assert evaluate(spec(occupations_any=["student"]), PROF)["excluded"]


def test_other_state_excludes():
    assert evaluate(spec(), PROF, {"Madhya Pradesh"})["excluded"]


def test_institutional_excludes():
    assert evaluate(spec(institutional=True), PROF)["excluded"]


def test_income_over_limit_excludes():
    p = normalize_profile({"income_annual_inr": 500000})
    assert evaluate(spec(income_max=100000), p)["excluded"]


def test_unknown_target_group_scores_low():
    for flag in ("widow", "disabled"):
        ev = evaluate(spec(flags_all=[flag]), PROF)
        assert not ev["excluded"] and ev["core_unknown"] and ev["core_sat"] == 0
        assert confidence(ev, 0.4) < 40


def test_faculty_scheme_matches_but_needs_checking():
    ev = evaluate(spec(occupations_any=["teacher_faculty"], other_conditions=["NAAC accredited institution"]), PROF)
    assert not ev["excluded"] and ev["core_sat"] == 1
    assert status_of(ev) == "check_eligibility" and confidence(ev, 0.5) >= 40


def test_verified_state_and_age_is_likely_match():
    ev = evaluate(spec(age_min=40), PROF, {"Maharashtra"})
    assert not ev["excluded"] and status_of(ev) == "likely_match"


def test_girl_student_sees_caste_scheme_as_check():
    p = normalize_profile({"gender": "female", "is_student": True, "occupation": "student"})
    ev = evaluate(spec(gender="female", categories_any=["SC"], occupations_any=["student"]), p, {"Madhya Pradesh"})
    assert not ev["excluded"] and "caste category" in ev["core_unknown"] and ev["core_sat"] == 2
    assert confidence(ev, 0.6) >= 40


def test_transgender_user_matches_transgender_scheme():
    p = normalize_profile({"gender": "other"})
    ev = evaluate(spec(flags_all=["transgender"]), p)
    assert ev["core_sat"] == 1 and status_of(ev) == "likely_match"


def test_normalize_spec_drops_unknown_vocabulary():
    s = normalize_spec({"flags_all": ["widow", "banana"], "gender": "alien", "age_max": "abc",
                        "states": ["maharashtra", "Narnia"]})
    assert s["flags_all"] == ["widow"] and s["gender"] is None
    assert s["age_max"] is None and s["states"] == ["Maharashtra"]


def test_explanation_lists_missing_details():
    ev = evaluate(spec(age_min=60), normalize_profile({}), {"Bihar"})
    assert "age" in explain_en(ev) and "state of residence" in explain_en(ev)


def test_empty_spec_has_no_basis():
    assert not has_basis(spec())
    assert not has_basis(spec(other_conditions=["eligibility not stated"]))
    assert not has_basis(None)


def test_real_conditions_count_as_basis():
    assert has_basis(spec(gender="female"))
    assert has_basis(spec(other_conditions=["enrolled in Class 11"]))


def test_verified_extra_conditions_stay_below_certain():
    p = normalize_profile({"gender": "female", "is_widow": True, "state": "Maharashtra", "age": 65})
    ev = evaluate(spec(gender="female", flags_all=["widow"], age_min=60, other_conditions=["x"]), p, {"Maharashtra"})
    assert not ev["excluded"] and status_of(ev) == "check_eligibility"
    assert 60 <= confidence(ev, 1.0) <= 92


def test_housewife_excluded_from_child_scheme():
    p = normalize_profile({"occupation": "housewife", "life_stage": "adult"})
    assert evaluate(spec(gender="female", age_max=10), p)["excluded"]


def test_senior_not_excluded_from_pension_but_excluded_from_child_scheme():
    p = normalize_profile({"life_stage": "senior"})
    assert not evaluate(spec(age_min=60), p)["excluded"]
    assert evaluate(spec(age_max=10), p)["excluded"]


def test_life_stage_age_unknown_counts_as_core_unknown():
    ev = evaluate(spec(age_max=10), normalize_profile({}))
    assert ev["core_unknown"] == ["age"] and not ev["excluded"]

def test_senior_life_stage_satisfies_age_min_60():
    ev = evaluate(spec(age_min=60), normalize_profile({"life_stage": "senior"}))
    assert ev["core_sat"] == 1 and not ev["core_unknown"] and not ev["excluded"]


def test_adult_life_stage_is_unknown_for_age_min_60():
    ev = evaluate(spec(age_min=60), normalize_profile({"life_stage": "adult"}))
    assert ev["core_unknown"] == ["age"] and not ev["excluded"]

def test_silence_is_not_a_negative():
    p = normalize_profile({"age": 65, "life_stage": "senior", "state": "Maharashtra",
                           "is_bpl": None, "is_widow": None})
    ev = evaluate(spec(states=["Maharashtra"], age_min=65, flags_all=["bpl"]), p, {"Maharashtra"})
    assert not ev["excluded"] and ev["core_unknown"] == ["BPL status"]


def test_explicit_denial_still_excludes():
    p = normalize_profile({"is_bpl": False})
    assert evaluate(spec(flags_all=["bpl"]), p)["excluded"]

def test_is_disabled_flag_counts_as_disabled():
    ev = evaluate(spec(flags_all=["disabled"]), normalize_profile({"is_disabled": True}))
    assert ev["core_sat"] == 1 and not ev["core_unknown"]


def test_senior_stage_pension_scheme_is_labelled_age_range():
    ev = evaluate(spec(age_min=60), normalize_profile({"life_stage": "senior"}))
    assert "age range" in ev["matched"]

def test_senior_life_stage_satisfies_senior_citizen_flag():
    ev = evaluate(spec(flags_all=["senior_citizen"]), normalize_profile({"life_stage": "senior"}))
    assert ev["core_sat"] == 1 and not ev["core_unknown"]

def test_senior_stage_fits_pension_age_65_with_a_note():
    ev = evaluate(spec(age_min=65), normalize_profile({"life_stage": "senior"}))
    assert ev["core_sat"] == 1 and not ev["core_unknown"] and "minimum age 65" in ev["other"]

from app.services.match_spec import explain_parts, has_facts, stage_plausible


def test_girl_is_not_excluded_from_child_scheme_but_age_is_asked():
    p = normalize_profile({"gender": "female", "life_stage": "young"})
    ev = evaluate(spec(gender="female", age_max=10), p)
    assert not ev["excluded"] and ev["core_sat"] == 1 and ev["core_unknown"] == ["age"]


def test_girl_is_excluded_from_pension_age():
    p = normalize_profile({"gender": "female", "life_stage": "young"})
    assert evaluate(spec(age_min=60), p)["excluded"]


def test_young_stage_makes_student_schemes_plausible():
    p = normalize_profile({"gender": "female", "life_stage": "young"})
    assert stage_plausible(spec(occupations_any=["student"]), p)
    assert not stage_plausible(spec(age_max=40), p)
    assert not stage_plausible(spec(occupations_any=["student"]), normalize_profile({"life_stage": "adult"}))


def test_specific_student_profile_filters_by_level_and_field():
    p = normalize_profile({"age": 20, "gender": "female", "occupation_group": "student", "field_of_study": "engineering"})
    assert evaluate(spec(levels=["secondary"]), p)["excluded"]
    assert evaluate(spec(levels=["postgraduate", "doctoral"]), p)["excluded"]
    assert evaluate(spec(fields=["agriculture"]), p)["excluded"]
    ev = evaluate(spec(levels=["undergraduate", "postgraduate"], fields=["engineering", "science"]), p)
    assert not ev["excluded"] and ev["core_sat"] == 2


def test_unknown_field_is_a_small_unknown_not_a_core_one():
    ev = evaluate(spec(fields=["engineering"]), normalize_profile({"gender": "female"}))
    assert not ev["excluded"] and ev["sec_unknown"] == ["field of study"] and not ev["core_unknown"]


def test_field_alone_counts_as_a_fact():
    assert has_facts(normalize_profile({"field_of_study": "law"}))


def test_explain_parts_lists_matched_and_missing():
    ev = evaluate(spec(gender="female", age_max=10), normalize_profile({"gender": "female", "life_stage": "young"}))
    m, u = explain_parts(ev)
    assert m == ["gender (female)"] and u == ["age"]