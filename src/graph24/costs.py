"""Full-run cost projections using paired measurements or explicit planning assumptions."""

from .evaluation import matched_rows, total
from .provider import Settings
from .puzzles import POPULATION, is_solvable
from .workflows import CALL_LIMITS, Method


def estimate(settings: Settings, completed: list[dict]) -> dict:
    n = len(POPULATION)
    paired = matched_rows(completed, tuple(Method))
    measured_n = len(paired) // len(Method)
    observed = total(r["estimated_cost_usd"] for r in paired)
    empirical = {r["solvable"] for r in paired} == {False, True} and observed is not None
    planned_calls = {
        Method.DIRECT: 1,
        Method.REFLECTION: 2,
        Method.TOOL: 2,
        Method.ITERATIVE: 3,
        Method.SEARCH: 0,
    }
    planning_cost = settings.rates.cost(220, 0, min(60, settings.max_output_tokens))
    full = remaining = 0.0
    max_remaining_calls = 0
    solvable_n = sum(map(is_solvable, POPULATION))
    for method in Method:
        for label, stratum_n in ((True, solvable_n), (False, n - solvable_n)):
            remaining_cells = stratum_n - sum(
                r["method"] == method and r["solvable"] == label for r in completed
            )
            observed_cells = [r for r in paired if r["method"] == method and r["solvable"] == label]
            cost_per_cell = (
                sum(r["estimated_cost_usd"] for r in observed_cells) / len(observed_cells)
                if empirical
                else planned_calls[method] * planning_cost
            )
            full += stratum_n * cost_per_cell
            remaining += remaining_cells * cost_per_cell
            max_remaining_calls += remaining_cells * CALL_LIMITS[method]
    high = max_remaining_calls * settings.rates.cost(512, 0, settings.max_output_tokens)
    return {
        "model": settings.model,
        "population": n,
        "matched_puzzles_measured": measured_n,
        "basis": "observed means by method and solvability, weighted to the population"
        if empirical
        else "planning scenario",
        "observed_matched_cost_usd": observed if measured_n else None,
        "projected_full_usd": round(full, 6),
        "projected_additional_usd": round(remaining, 6),
        "remaining_calls_at_most": max_remaining_calls,
        "high_use_additional_usd": round(high, 6),
        "high_use_assumptions": f"All remaining calls use 512 uncached input and {settings.max_output_tokens} output tokens each. Actual charges depend on usage.",
        "planning_assumptions": "Each puzzle uses 1 direct, 2 reflection, 2 tool and 3 iterative calls. Each call uses 220 uncached input and up to 60 output tokens.",
        "price_source": settings.price_source,
    }
