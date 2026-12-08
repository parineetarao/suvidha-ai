"""The measuring tools themselves: a wrong checker would make every later number meaningless."""
from types import SimpleNamespace as NS

import pytest

from app.models.scheme import SUPPORTED_LANGUAGES
from scripts.data_stats import name_mismatches
from scripts.eval_search import any_of, check
from tests.eval_cases import CASES, Case


@pytest.mark.parametrize("kw,ok,bad", [
    ({"first": "a"}, ["a", "b"], ["b", "a"]),
    ({"first": "a"}, ["a"], []),
    ({"must_include": ("a", "b")}, ["b", "a"], ["a"]),
    ({"must_include": (("a", "b"),)}, ["b"], ["c"]),
    ({"must_exclude": ("a",)}, ["b"], ["b", "a"]),
    ({"name_must_include": ("PENSION",)}, ["widow pension"], ["loan"]),
    ({"min_results": 2}, ["a", "b"], ["a"]),
    ({"max_results": 0}, [], ["a"]),
])
def test_check(kw, ok, bad):
    case = Case("p", "q", **kw)
    assert check(case, ok, ok) == []
    assert len(check(case, bad, bad)) == 1


def test_cases_are_well_formed():
    assert len({(c.query, c.language) for c in CASES}) == len(CASES)
    for c in CASES:
        assert c.language in SUPPORTED_LANGUAGES
        assert c.first or c.must_include or c.must_exclude or c.max_results is not None
        for field in (c.must_include, c.must_exclude, c.name_must_include):
            assert isinstance(field, tuple), c.query      # ("x") instead of ("x",) would be read letter by letter
        assert not {x for e in c.must_include for x in any_of(e)} & set(c.must_exclude), c.query
        assert c.why or not c.needs_human_review, c.query
    for mode in ("vague", "specific"):
        assert sum(c.mode == mode for c in CASES) >= 20


def test_check_compares_the_mode_only_when_the_case_names_one():
    assert check(Case("p", "q", mode="vague"), [], [], "specific") and not check(Case("p", "q"), [], [], "specific")


def test_name_mismatch_matches_word_starts_only():
    def s(name, **spec):
        return NS(name=name, eligibility_rules={"match_spec": spec})
    missing, fine, unrelated = s("Kanya Yojana"), s("Mahila Loan", gender="female"), s("Diabetic Care")
    assert name_mismatches([missing, fine, unrelated])["gender=female"] == [missing]
