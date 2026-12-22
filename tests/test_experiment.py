import csv
import json
from collections import Counter

import pytest

from graph24.cli import main
from graph24.costs import estimate
from graph24.evaluation import matched_rows, summarize, trial_record
from graph24.experiment import journal_path, protocol, run
from graph24.journal import read_progress
from graph24.provider import ProviderError, Rates, Reply, Settings
from graph24.reporting import publish
from graph24.workflows import Method


def response(answer, *, metered=True):
    return Reply(
        answer,
        "completed",
        "offline-fixture",
        16 if metered else None,
        0 if metered else None,
        8 if metered else None,
        0.001,
    )


def test_recovery_regression_and_unknown_cost():
    digits = (1, 2, 3, 4)
    rates = Rates(1, 0.25, 4)
    failed = response("IMPOSSIBLE")
    correct = response("1*2*3*4")
    direct = trial_record(digits, Method.DIRECT, [failed], True, 0.05, rates)
    recovered = trial_record(digits, Method.TOOL, [failed, correct], True, 0.1, rates)
    regression = trial_record(
        digits, Method.REFLECTION, [correct, response("", metered=False)], True, 0.1, rates
    )
    summary = {s["method"]: s for s in summarize([direct, recovered, regression])}
    assert summary["tool"]["retry_recovery_rate"] == 1
    assert summary["tool"]["accuracy_delta_vs_direct"] == 1
    assert summary["reflection"]["first_to_final_regressions"] == 1
    assert summary["reflection"]["final_failures"] == {"empty_answer": 1}
    assert summary["reflection"]["estimated_cost_usd"] is None
    assert summary["direct"]["retry_recovery_rate"] is None
    assert recovered["input_tokens"] == 32
    assert matched_rows([direct, recovered], tuple(Method)) == []


@pytest.mark.integration
def test_interruption_resume_protocol_and_exports(tmp_path):
    settings = Settings()
    count = 0
    interrupt = True

    def complete(prompt):
        nonlocal count, interrupt
        if interrupt and count == 3:
            interrupt = False
            raise ProviderError("Offline interruption fixture")
        count += 1
        return response("IMPOSSIBLE")

    with pytest.raises(ProviderError):
        run(tmp_path, 5, 24, settings, complete)
    manifest, rows = run(tmp_path, 5, 24, settings, complete)
    assert count == 45  # Every iterative policy consumes its four-call budget.
    assert Counter(r["method"] for r in rows) == {m: 5 for m in Method}
    assert len({r["puzzle_id"] for r in rows}) == 5
    assert read_progress(journal_path(tmp_path, True), protocol(24, settings)) == rows
    _, repeated = run(tmp_path, 5, 24, settings, complete)
    assert rows == repeated and count == 45
    with pytest.raises(ValueError, match="configuration"):
        run(tmp_path, 5, 42, settings, complete)
    with pytest.raises(ValueError, match="configurations"):
        read_progress(journal_path(tmp_path, True), protocol(42, settings))
    quote = estimate(settings, rows)
    assert quote["matched_puzzles_measured"] == 5
    assert quote["remaining_calls_at_most"] == 490 * 9
    assert quote["projected_full_usd"] == pytest.approx(
        settings.rates.cost(16, 0, 8) * 9 * 495, abs=1e-6
    )
    out = tmp_path / "pilot"
    publish(out, manifest, rows)
    for name in ("accuracy", "accuracy_cost", "accuracy_latency", "iterations", "failures"):
        assert (out / "figures" / f"{name}.png").read_bytes().startswith(b"\x89PNG")
        assert (out / "figures" / f"{name}.pdf").read_bytes().startswith(b"%PDF")
    assert len(json.loads((out / "trials.json").read_text())) == 25
    with (out / "attempts.csv").open() as f:
        assert len(list(csv.DictReader(f))) == 50
    assert main(["analyze", str(out)]) == 0
    assert "Vector PDF" in (out / "report.md").read_text()
    rows[0]["correct"] = not rows[0]["correct"]
    (out / "trials.json").write_text(json.dumps(rows))
    assert main(["analyze", str(out)]) == 1


def test_estimate_and_full_approval_generate_no_traffic(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["estimate"]) == 0
    quote = json.loads(capsys.readouterr().out)
    assert quote["remaining_calls_at_most"] == 4455
    assert quote["observed_matched_cost_usd"] is None and quote["basis"] == "planning scenario"
    assert main(["full"]) == 2
    assert "approval" in capsys.readouterr().out
    assert not (tmp_path / "runs").exists()


def test_cost_projection_weights_solvability_and_subtracts_completed_cells():
    settings = Settings()
    rows = []
    for pid, solvable in (("1234", True), ("1111", False)):
        for method in Method:
            cost = 0 if method == Method.SEARCH else (0.0001 if solvable else 0.0004)
            rows.append(
                {
                    "puzzle_id": pid,
                    "method": method,
                    "solvable": solvable,
                    "estimated_cost_usd": cost,
                }
            )
    # A partially finished block has already paid for its direct call.
    rows.append(
        {
            "puzzle_id": "9999",
            "method": Method.DIRECT,
            "solvable": False,
            "estimated_cost_usd": 0.0004,
        }
    )
    projection = estimate(settings, rows)
    full = 4 * (404 * 0.0001 + 91 * 0.0004)
    assert projection["matched_puzzles_measured"] == 2
    assert projection["projected_full_usd"] == pytest.approx(full)
    assert projection["projected_additional_usd"] == pytest.approx(full - 0.0024)
