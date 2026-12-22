"""Independent post-run grading and paired, problem-level statistics."""

from collections import Counter
from dataclasses import asdict
from statistics import mean, median

from .provider import Rates, Reply
from .puzzles import Puzzle, puzzle_id
from .verification import grade
from .workflows import Method


def total(values) -> int | float | None:
    values = list(values)
    return None if any(v is None for v in values) else sum(values)


def trial_record(
    digits: Puzzle,
    method: Method,
    replies: list[Reply],
    solvable: bool,
    elapsed: float,
    rates: Rates,
) -> dict:
    attempts = []
    for index, reply in enumerate(replies, 1):
        failure = grade(digits, reply.answer, reply.status, solvable)
        metered = None not in (reply.input_tokens, reply.cached_input_tokens, reply.output_tokens)
        cost = (
            rates.cost(reply.input_tokens, reply.cached_input_tokens, reply.output_tokens)
            if metered
            else None
        )
        attempts.append(
            {
                "iteration": index,
                **asdict(reply),
                "correct": failure is None,
                "failure_category": failure,
                "estimated_cost_usd": cost,
            }
        )
    final = attempts[-1]
    return {
        "puzzle_id": puzzle_id(digits),
        "digits": list(digits),
        "method": method.value,
        "solvable": solvable,
        "answer": final["answer"],
        "correct": final["correct"],
        "first_correct": attempts[0]["correct"],
        "iterations": len(attempts),
        "api_calls": 0 if method == Method.SEARCH else len(attempts),
        "latency_s": elapsed,
        "failure_category": final["failure_category"],
        **{
            k: total(a[k] for a in attempts)
            for k in (
                "input_tokens",
                "cached_input_tokens",
                "output_tokens",
                "estimated_cost_usd",
            )
        },
        "attempts": attempts,
    }


def matched_rows(rows: list[dict], methods: tuple[Method, ...]) -> list[dict]:
    arms = {method: {r["puzzle_id"] for r in rows if r["method"] == method} for method in methods}
    common = set.intersection(*arms.values())
    return [r for r in rows if r["puzzle_id"] in common and r["method"] in arms]


def summarize(rows: list[dict]) -> list[dict]:
    """Caller supplies matched blocks. All rates are fractions in [0, 1]."""
    summaries = []
    direct = {r["puzzle_id"]: r["correct"] for r in rows if r["method"] == Method.DIRECT}
    for method in Method:
        group = [r for r in rows if r["method"] == method]
        if not group:
            continue
        n = len(group)
        first_misses = [r for r in group if not r["first_correct"]]
        retried_misses = [r for r in first_misses if r["iterations"] > 1]
        recovered = sum(r["correct"] for r in retried_misses)
        losses = sum(r["first_correct"] and not r["correct"] for r in group)
        solvable = [r for r in group if r["solvable"]]
        impossible = [r for r in group if not r["solvable"]]
        paired = all(r["puzzle_id"] in direct for r in group)
        wins = sum(r["correct"] and not direct[r["puzzle_id"]] for r in group) if paired else None
        harms = sum(not r["correct"] and direct[r["puzzle_id"]] for r in group) if paired else None
        summaries.append(
            {
                "method": method.value,
                "n": n,
                "final_correct": sum(r["correct"] for r in group),
                "accuracy": mean(r["correct"] for r in group),
                "first_attempt_success_rate": mean(r["first_correct"] for r in group),
                "initial_misses_retried": len(retried_misses),
                "retry_recoveries": recovered,
                "retry_recovery_rate": recovered / len(retried_misses) if retried_misses else None,
                "first_to_final_regressions": losses,
                "solvable_n": len(solvable),
                "solvable_accuracy": mean(r["correct"] for r in solvable) if solvable else None,
                "unsolvable_n": len(impossible),
                "unsolvable_accuracy": mean(r["correct"] for r in impossible)
                if impossible
                else None,
                "avg_iterations": mean(r["iterations"] for r in group),
                "mean_latency_s": mean(r["latency_s"] for r in group),
                "median_latency_s": median(r["latency_s"] for r in group),
                "api_calls": sum(r["api_calls"] for r in group),
                **{
                    k: total(r[k] for r in group)
                    for k in (
                        "input_tokens",
                        "cached_input_tokens",
                        "output_tokens",
                        "estimated_cost_usd",
                    )
                },
                "paired_wins_vs_direct": wins,
                "paired_losses_vs_direct": harms,
                "accuracy_delta_vs_direct": (wins - harms) / n if paired else None,
                "final_failures": dict(
                    sorted(
                        Counter(r["failure_category"] for r in group if not r["correct"]).items()
                    )
                ),
            }
        )
    return summaries
