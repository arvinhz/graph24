"""Command-line entry points. Only pilot and explicitly approved full runs generate tokens."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

from .costs import estimate
from .experiment import journal_path, protocol, run
from .journal import read_progress
from .provider import ProviderError, ResponsesClient, Settings, environment
from .puzzles import DEFAULT_SEED, POPULATION
from .reporting import audit, publish, write_json


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(
        prog="graph24", description="Paired Game of 24 reasoning experiments"
    )
    commands = root.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("reference", "Run the exhaustive solver and independent oracle offline"),
        ("check", "Check model metadata access without generating tokens"),
        ("pilot", "Run all five methods on five seeded puzzles"),
        ("estimate", "Estimate the cost of the full paid study without calling OpenAI"),
        ("full", "Print the estimate and optionally run all 495 paired puzzles"),
    ):
        cmd = commands.add_parser(name, help=help_text)
        if name != "check":
            cmd.add_argument("--run-dir", type=Path, default=Path("runs/study"))
            cmd.add_argument("--seed", type=int, default=DEFAULT_SEED)
        if name != "reference":
            cmd.add_argument("--env-file", type=Path, default=Path(".env"))
        if name == "reference":
            cmd.add_argument("--size", type=int, default=len(POPULATION))
        if name == "full":
            cmd.add_argument(
                "--approve-full", action="store_true", help="Authorize the paid 495-puzzle run"
            )
    analyze = commands.add_parser(
        "analyze", help="Regenerate tables and figures from a completed report"
    )
    analyze.add_argument("directory", type=Path)
    return root


def execute(args) -> int:
    if args.command == "analyze":
        manifest = json.loads((args.directory / "manifest.json").read_text())
        rows = json.loads((args.directory / "trials.json").read_text())
        audit(manifest, rows)
        publish(args.directory, manifest, rows)
        print(f"Analysis saved to {args.directory}.")
        return 0
    settings = None
    complete = None
    if args.command != "reference":
        env = environment(args.env_file)
        settings = Settings.from_env(env)
        if args.command == "check":
            ResponsesClient(settings, env).check_access()
            print(f"OpenAI model access verified for {settings.model}.")
            return 0
        if args.command in ("estimate", "full"):
            rows = read_progress(journal_path(args.run_dir, True), protocol(args.seed, settings))
            projection = estimate(settings, rows)
            print(json.dumps(projection, indent=2), flush=True)
            if args.command == "estimate":
                return 0
            if not args.approve_full:
                print("Full run awaits approval. Pass --approve-full to authorize it.")
                return 2
        complete = ResponsesClient(settings, env).complete
    size = (
        args.size
        if args.command == "reference"
        else (5 if args.command == "pilot" else len(POPULATION))
    )
    manifest, rows = run(
        args.run_dir,
        size,
        args.seed,
        settings,
        complete,
        progress=lambda message: print(message, flush=True),
    )
    output = args.run_dir / args.command
    summary = publish(output, manifest, rows)
    if settings is not None:
        write_json(output / "estimate.json", estimate(settings, rows))
    for s in summary:
        cost = s["estimated_cost_usd"]
        cost_label = "unknown" if cost is None else f"${cost:.6f}"
        print(
            f"{s['method']:12} {s['final_correct']:3}/{s['n']} correct   {s['api_calls']:4} calls   {cost_label}"
        )
    print(f"Report saved to {output}.")
    return 0


def main(argv=None) -> int:
    try:
        return execute(parser().parse_args(argv))
    except (ProviderError, ValueError, OSError, sqlite3.Error) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print(
            "Interrupted. Completed responses are checkpointed in the run directory.",
            file=sys.stderr,
        )
        return 130


if __name__ == "__main__":
    sys.exit(main())
