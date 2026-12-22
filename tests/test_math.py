import pytest

from graph24.puzzles import POPULATION, is_solvable, sample
from graph24.search import search
from graph24.verification import check_expression, grade


def test_population_and_stratified_prefix():
    assert len(set(POPULATION)) == len(POPULATION) == 495
    pilot = sample(5, 24)
    assert sum(map(is_solvable, pilot)) == 4
    assert pilot == sample(495, 24)[:5]
    assert set(sample(495, 17)) == set(POPULATION)
    assert pilot != sample(5, 17)


@pytest.mark.parametrize("n", [0, -1, 496])
def test_sample_limits(n):
    with pytest.raises(ValueError):
        sample(n)


@pytest.mark.parametrize(
    ("digits", "answer", "code"),
    [
        ((1, 2, 3, 4), "(1+3)*(2+4)", "valid"),
        ((3, 3, 8, 8), "8/(3-8/3)", "valid"),
        ((1, 2, 3, 4), "1+2+3+4", "wrong_value"),
        ((1, 2, 3, 4), "3*8", "wrong_digits"),
        ((1, 2, 3, 4), "12+3*4", "wrong_digits"),
        ((1, 1, 2, 3), "(3*2)/(1-1)", "division_by_zero"),
        ((1, 2, 3, 4), "2**3*4-1", "invalid_syntax"),
        ((1, 2, 3, 4), "4//2*3+1", "invalid_syntax"),
        ((1, 2, 3, 4), "(-1+2+3)*4", "invalid_syntax"),
        ((1, 2, 3, 4), "sum([1,2,3,4])", "invalid_syntax"),
        ((1, 2, 3, 4), "3.0*(4+2+1)", "invalid_syntax"),
        ((1, 2, 3, 4), "1*2*3*4 = 24", "invalid_syntax"),
        ((1, 2, 3, 4), "(1+2", "invalid_syntax"),
        ((1, 1, 1, 1), "IMPOSSIBLE", "no_solution_claim"),
        ((1, 2, 3, 4), "   ", "empty_answer"),
    ],
)
def test_verifier(digits, answer, code):
    assert check_expression(digits, answer).code == code


def test_grading_status_and_impossibility():
    assert grade((1, 1, 1, 1), "IMPOSSIBLE", "completed", False) is None
    assert grade((1, 2, 3, 4), "IMPOSSIBLE", "completed", True) == "false_impossible"
    assert grade((1, 2, 3, 4), "1*2*3*4", "incomplete", True) == "incomplete"


@pytest.mark.integration
def test_independent_agreement_on_entire_population():
    solvable = 0
    for digits in POPULATION:
        label = is_solvable(digits)
        answer = search(digits)
        assert (answer != "IMPOSSIBLE") == label
        assert grade(digits, answer, "completed", label) is None
        solvable += label
    assert solvable == 404
