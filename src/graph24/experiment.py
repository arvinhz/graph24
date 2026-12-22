"""Seeded, paired experiments with independent grading after each policy terminates."""

import hashlib
import platform
import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import asdict
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from random import Random
from time import perf_counter

from .evaluation import trial_record
from .journal import Journal
from .provider import Rates, Reply, Settings
from .puzzles import is_solvable, puzzle_id, sample
from .search import search
from .workflows import Method, build_graph, initial_state


def protocol(seed: int, settings: Settings | None) -> dict:
    modules = (
        "puzzles",
        "search",
        "verification",
        "provider",
        "workflows",
        "evaluation",
        "experiment",
    )
    source = hashlib.sha256()
    for name in modules:
        source.update(Path(__file__).with_name(name + ".py").read_bytes())
    return {
        "protocol_sha256": source.hexdigest(),
        "seed": seed,
        "population": 495,
        "methods": [m.value for m in Method] if settings else [Method.SEARCH.value],
        "settings": asdict(settings) if settings else None,
        "python": platform.python_version(),
        "packages": {name: version(name) for name in ("graph24", "langgraph", "openai")},
    }


def journal_path(directory: Path, live: bool) -> Path:
    return directory / ("study.sqlite3" if live else "reference.sqlite3")


def run(
    directory: Path,
    size: int,
    seed: int,
    settings: Settings | None,
    complete: Callable[[str], Reply] | None = None,
    progress: Callable[[str], None] | None = None,
) -> tuple[dict, list[dict]]:
    if (settings is None) != (complete is None):
        raise ValueError(
            "A model configuration and a completion function must be supplied together."
        )
    digits_list = sample(size, seed)
    methods = tuple(Method) if settings else (Method.SEARCH,)
    config = protocol(seed, settings)
    directory.mkdir(parents=True, exist_ok=True)
    path = journal_path(directory, settings is not None)
    started = datetime.now(UTC).isoformat()
    with closing(sqlite3.connect(path, timeout=120)) as db:
        store = Journal(db, config)
        finished = {(r["puzzle_id"], r["method"]) for r in store.rows()}
        replayed_latency = 0.0

        def ask(digits, method, index, prompt):
            nonlocal replayed_latency
            reply, replayed = store.ask(digits, method, index, prompt, complete)
            if replayed:
                replayed_latency += reply.latency_s
            return reply

        graphs = {m: build_graph(m, ask) for m in methods if m != Method.SEARCH}
        for block, digits in enumerate(digits_list, 1):
            pid = puzzle_id(digits)
            order = list(methods)
            Random(f"graph24:{seed}:{pid}").shuffle(order)
            pending = [method for method in order if (pid, method) not in finished]
            if not pending:
                continue
            label = is_solvable(digits)
            for method in pending:
                replayed_latency = 0.0
                start = perf_counter()
                if method == Method.SEARCH:
                    answer = search(digits)
                    elapsed = perf_counter() - start
                    replies = [Reply(answer, "completed", "local-search", 0, 0, 0, elapsed)]
                else:
                    state = graphs[method].invoke(initial_state(digits))
                    elapsed = perf_counter() - start + replayed_latency
                    replies = state["attempts"]
                record = trial_record(
                    digits,
                    method,
                    replies,
                    label,
                    elapsed,
                    settings.rates if settings else Rates(0, 0, 0),
                )
                if method == Method.SEARCH and not record["correct"]:
                    raise RuntimeError(
                        f"Reference search disagrees with independent grading on {pid}."
                    )
                store.save(record)
            if progress and (size <= 5 or block % 10 == 0 or block == size):
                progress(f"Completed paired block {block}/{size} (digits {pid}).")
        ids = {puzzle_id(d) for d in digits_list}
        records = [r for r in store.rows() if r["puzzle_id"] in ids]
    manifest = {
        **config,
        "size": size,
        "puzzle_order": [puzzle_id(d) for d in digits_list],
        "invocation_started_utc": started,
        "exported_utc": datetime.now(UTC).isoformat(),
        "platform": f"{platform.system()} {platform.machine()}",
        "completed_trials": len(records),
    }
    return manifest, records
