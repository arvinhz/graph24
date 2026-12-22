"""Grade submitted expressions with a closed arithmetic grammar and exact rationals."""

import ast
import operator
import re
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

from .puzzles import TARGET, Puzzle

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
MAX_ANSWER_CHARS = 192


@dataclass(frozen=True)
class Check:
    code: str
    feedback: str


def check_expression(digits: Puzzle, answer: str) -> Check:
    """This tool cannot query the solvability oracle, even for an impossibility claim."""
    answer = answer.strip()
    if not answer:
        return Check("empty_answer", "No answer was submitted.")
    if answer == "IMPOSSIBLE":
        return Check(
            "no_solution_claim", "The verifier checks expressions. This claim is unverified."
        )
    if len(answer) > MAX_ANSWER_CHARS or not re.fullmatch(r"[0-9+*/() \t\r\n-]+", answer):
        return Check("invalid_syntax", "Submit a single arithmetic expression or IMPOSSIBLE.")
    try:
        root = ast.parse(answer, mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return Check("invalid_syntax", "The expression could not be parsed.")

    leaves: list[int] = []
    for node in ast.walk(root):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            leaves.append(node.value)
        elif not (isinstance(node, ast.BinOp) or type(node) in OPERATORS):
            return Check("invalid_syntax", "Only binary +, -, *, / and parentheses are allowed.")
    if Counter(leaves) != Counter(digits):
        return Check("wrong_digits", "Use each of the four supplied digits exactly once.")

    def value(node: ast.expr) -> Fraction:
        if isinstance(node, ast.Constant):
            return Fraction(node.value)
        assert isinstance(node, ast.BinOp)
        return OPERATORS[type(node.op)](value(node.left), value(node.right))

    try:
        result = value(root)
    except ZeroDivisionError:
        return Check("division_by_zero", "One intermediate denominator is zero.")
    if result == TARGET:
        return Check("valid", "The expression uses the supplied digits and equals 24.")
    return Check("wrong_value", f"The expression equals {result}. The target is 24.")


def grade(digits: Puzzle, answer: str, status: str, solvable: bool) -> str | None:
    """Return the final failure category, or None for an independently verified answer."""
    if status != "completed":
        return status
    result = check_expression(digits, answer)
    if result.code == "no_solution_claim":
        return "false_impossible" if solvable else None
    if result.code == "valid":
        if not solvable:
            raise RuntimeError("A valid witness contradicts the subset-DP label.")
        return None
    return result.code
