"""A standalone Markdown report over the same measurements used for the figures."""

from .workflows import LABELS, Method


def table(headers: tuple[str, ...], rows: list[list[str]]) -> str:
    def row(cells):
        return "| " + " | ".join(cells) + " |"

    return "\n".join([row(headers), row(["---"] * len(headers)), *(row(cells) for cells in rows)])


def rate(value: float | None) -> str:
    return "—" if value is None else f"{value:.1%}"


def money(value: float | None) -> str:
    return "unknown" if value is None else f"${value:.6f}"


def render_report(manifest: dict, summary: list[dict]) -> str:
    n = manifest["size"]
    by_method = {s["method"]: s for s in summary}
    search = by_method[Method.SEARCH]
    fields = [
        f"# Game of 24 benchmark · {n} puzzles",
        f"The sample contains {search['solvable_n']} solvable and {search['unsolvable_n']} "
        f"impossible puzzles. Each method was evaluated on every puzzle with seed {manifest['seed']}.",
    ]
    if Method.DIRECT in by_method:
        direct = by_method[Method.DIRECT]
        iterative = by_method[Method.ITERATIVE]
        fields.append(
            f"Direct inference produced **{direct['final_correct']}/{n}** correct final answers. "
            f"The iterative graph produced **{iterative['final_correct']}/{n}**, a paired difference "
            f"of **{100 * iterative['accuracy_delta_vs_direct']:+.1f} percentage points**. "
            f"It answered {iterative['paired_wins_vs_direct']} puzzles correctly that direct inference "
            f"missed and missed {iterative['paired_losses_vs_direct']} that direct inference answered "
            f"correctly. The requested model was `{manifest['settings']['model']}`."
        )
    else:
        fields.append(
            f"Pair-reduction search agreed with independent grading on **{search['final_correct']}/{n}** puzzles."
        )

    fields += [
        "## Accuracy and revisions",
        table(
            (
                "Method",
                "First correct",
                "Final correct",
                "Final accuracy",
                "Recovered / retried misses",
                "Regressions",
                "Mean submissions",
            ),
            [
                [
                    LABELS[s["method"]],
                    f"{round(s['first_attempt_success_rate'] * n)}/{n}",
                    f"{s['final_correct']}/{n}",
                    rate(s["accuracy"]),
                    f"{s['retry_recoveries']}/{s['initial_misses_retried']}"
                    if s["initial_misses_retried"]
                    else "—",
                    str(s["first_to_final_regressions"]),
                    f"{s['avg_iterations']:.2f}",
                ]
                for s in summary
            ],
        ),
        "Recovery counts an initially incorrect submission that became a correct final answer. "
        "A regression is the reverse. Exhaustive search submits one result per puzzle.",
        "## Performance by solvability",
        table(
            (
                "Method",
                f"Solvable ({search['solvable_n']})",
                f"Impossible ({search['unsolvable_n']})",
                "Wins vs direct",
                "Losses vs direct",
                "Accuracy difference",
            ),
            [
                [
                    LABELS[s["method"]],
                    rate(s["solvable_accuracy"]),
                    rate(s["unsolvable_accuracy"]),
                    "—" if s["paired_wins_vs_direct"] is None else str(s["paired_wins_vs_direct"]),
                    "—"
                    if s["paired_losses_vs_direct"] is None
                    else str(s["paired_losses_vs_direct"]),
                    "—"
                    if s["accuracy_delta_vs_direct"] is None
                    else f"{100 * s['accuracy_delta_vs_direct']:+.1f} pp",
                ]
                for s in summary
            ],
        ),
        "## Resource use",
        table(
            (
                "Method",
                "API calls",
                "Input tokens",
                "Cached input",
                "Output tokens",
                "Estimated USD",
                "Mean latency (s)",
                "Median latency (s)",
            ),
            [
                [
                    LABELS[s["method"]],
                    str(s["api_calls"]),
                    *[
                        "unknown" if s[k] is None else f"{s[k]:,}"
                        for k in ("input_tokens", "cached_input_tokens", "output_tokens")
                    ],
                    money(s["estimated_cost_usd"]),
                    f"{s['mean_latency_s']:.4f}",
                    f"{s['median_latency_s']:.4f}",
                ]
                for s in summary
            ],
        ),
        "Token counts come from the Responses API. Cached inputs are included in total input tokens. "
        "Cost uses the recorded standard text prices. Latency measures policy execution including tool feedback.",
        "## Failure categories",
    ]
    categories = sorted({code for s in summary for code in s["final_failures"]})
    if categories:
        fields.append(
            table(
                ("Method", *(k.replace("_", " ").title() for k in categories)),
                [
                    [LABELS[s["method"]], *[str(s["final_failures"].get(k, 0)) for k in categories]]
                    for s in summary
                ],
            )
        )
    else:
        fields.append("Every final answer passed independent verification.")

    fields.append("## Figures")
    for name, title, caption in (
        (
            "accuracy",
            "Final accuracy",
            "Counts at the ends of bars show the numerator and denominator.",
        ),
        (
            "accuracy_cost",
            "Accuracy versus API cost",
            "The horizontal axis expresses observed token cost in USD per 1,000 puzzles.",
        ),
        (
            "accuracy_latency",
            "Accuracy versus latency",
            "The horizontal axis uses a logarithmic scale to include local search.",
        ),
        (
            "iterations",
            "Performance across iterations",
            "Each cell scores the latest answer available at that submission. A dash marks the end of a method’s observed submissions.",
        ),
        (
            "failures",
            "Failure distribution",
            "Each missed puzzle contributes one final failure category per method.",
        ),
    ):
        fields += [
            f"### {title}",
            f"![{title}](figures/{name}.png)",
            f"{caption} [Vector PDF](figures/{name}.pdf)",
        ]
    fields.append("## Data and interpretation")
    if n == manifest["population"]:
        fields.append("Each of the 495 unordered digit multisets receives equal weight.")
    else:
        fields.append(
            f"One changed final answer moves a method’s accuracy by {100 / n:.1f} percentage points on this sample."
        )
    if manifest["settings"]:
        fields.append(
            "Each policy ran once per puzzle. Repeated independent runs would be needed to "
            "quantify model variability. The iterative policy can certify a valid expression "
            "early and spends its full submission budget on impossible puzzles."
        )
    fields += [
        "The exports contain the configuration, individual submissions and measurements behind the tables. "
        "[Manifest](manifest.json) · [Summary CSV](summary.csv) · [Summary JSON](summary.json) · "
        "[Trial CSV](trials.csv) · [Trial and attempt JSON](trials.json) · [Attempt CSV](attempts.csv)",
    ]
    return "\n\n".join(fields) + "\n"
