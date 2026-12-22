"""Reference policy: exhaustively reduce pairs, carrying an expression witness."""

from fractions import Fraction
from itertools import combinations

from .puzzles import TARGET, Puzzle

Term = tuple[Fraction, str]


def search(digits: Puzzle) -> str:
    def visit(terms: list[Term]) -> str | None:
        if len(terms) == 1:
            value, expression = terms[0]
            return expression if value == TARGET else None
        for i, j in combinations(range(len(terms)), 2):
            a, x = terms[i]
            b, y = terms[j]
            rest = [term for k, term in enumerate(terms) if k not in (i, j)]
            options = [
                (a + b, f"({x}+{y})"),
                (a * b, f"({x}*{y})"),
                (a - b, f"({x}-{y})"),
                (b - a, f"({y}-{x})"),
            ]
            if b:
                options.append((a / b, f"({x}/{y})"))
            if a:
                options.append((b / a, f"({y}/{x})"))
            for option in options:
                solution = visit([*rest, option])
                if solution is not None:
                    return solution
        return None

    return visit([(Fraction(d), str(d)) for d in digits]) or "IMPOSSIBLE"
