"""Portable audit artifacts and tabular exports. Only observed trials enter summaries."""

import csv
import json
from dataclasses import fields
from pathlib import Path
from tempfile import NamedTemporaryFile

from .evaluation import matched_rows, summarize, trial_record
from .provider import Rates, Reply
from .puzzles import POPULATION, is_solvable
from .report import render_report
from .workflows import Method


def audit(manifest: dict, rows: list[dict]) -> None:
    """Rebuild each grade and all metered totals from the archived submissions."""
    rates = Rates(**manifest["settings"]["rates"]) if manifest["settings"] else Rates(0, 0, 0)
    population = set(POPULATION)
    for row in rows:
        digits = tuple(row["digits"])
        if digits not in population or not row["attempts"]:
            raise ValueError("Invalid puzzle or empty trial in the archive.")
        replies = [Reply(**{f.name: a[f.name] for f in fields(Reply)}) for a in row["attempts"]]
        rebuilt = trial_record(
            digits, Method(row["method"]), replies, is_solvable(digits), row["latency_s"], rates
        )
        if rebuilt != row:
            raise ValueError(
                f"Archive disagrees with independent grading for {rebuilt['puzzle_id']} ({rebuilt['method']})."
            )


def write_json(path: Path, value) -> None:
    with NamedTemporaryFile(
        "w", dir=path.parent, suffix=".tmp", delete=False, encoding="utf-8"
    ) as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")
    Path(f.name).replace(path)


def write_csv(path: Path, rows: list[dict]) -> None:
    with NamedTemporaryFile(
        "w", newline="", dir=path.parent, suffix=".tmp", delete=False, encoding="utf-8"
    ) as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else [])
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in row.items()}
            )
    Path(f.name).replace(path)


def publish(directory: Path, manifest: dict, rows: list[dict]) -> list[dict]:
    from .figures import plot_results

    methods = tuple(Method(name) for name in manifest["methods"])
    paired = matched_rows(rows, methods)
    expected = {(p, m) for p in manifest["puzzle_order"] for m in methods}
    received = {(r["puzzle_id"], r["method"]) for r in rows}
    if (
        not paired
        or received != expected
        or len(rows) != len(expected)
        or len(rows) != len(methods) * manifest["size"]
    ):
        raise ValueError("A report requires every requested method on every selected puzzle.")
    directory.mkdir(parents=True, exist_ok=True)
    summary = summarize(paired)
    write_json(directory / "manifest.json", manifest)
    write_json(directory / "trials.json", paired)
    write_csv(
        directory / "trials.csv", [{k: v for k, v in r.items() if k != "attempts"} for r in paired]
    )
    write_csv(
        directory / "attempts.csv",
        [
            {"puzzle_id": r["puzzle_id"], "method": r["method"], **a}
            for r in paired
            for a in r["attempts"]
        ],
    )
    write_json(directory / "summary.json", summary)
    write_csv(directory / "summary.csv", summary)
    plot_results(directory / "figures", manifest, paired, summary)
    (directory / "report.md").write_text(render_report(manifest, summary), encoding="utf-8")
    return summary
