"""Publication figures in vector PDF and 300 dpi PNG."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator, PercentFormatter

from .workflows import LABELS, Method

COLORS = dict(zip(Method, ("#436590", "#9F5319", "#19837A", "#824D80", "#424955"), strict=True))
MARKERS = dict(zip(Method, ("o", "s", "^", "D", "X"), strict=True))
FAILURE_COLORS = (
    "#4477AA",
    "#CC6677",
    "#228833",
    "#AA3377",
    "#BB9911",
    "#66AACC",
    "#555555",
    "#994411",
    "#882255",
)


def plot_results(directory: Path, manifest: dict, rows: list[dict], summary: list[dict]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    methods = [Method(s["method"]) for s in summary]
    model = manifest["settings"]["model"] if manifest["settings"] else "local reference"
    context = f"{manifest['size']} paired puzzles   ·   seed {manifest['seed']}   ·   {model}"
    style = {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.labelcolor": "#263544",
        "text.color": "#263544",
        "xtick.color": "#425264",
        "ytick.color": "#425264",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#B7C1C9",
        "pdf.fonttype": 42,
        "savefig.facecolor": "white",
        "axes.axisbelow": True,
    }

    def canvas(title):
        fig, ax = plt.subplots(figsize=(8.2, 4.6), layout="constrained")
        fig.suptitle(title, x=0.02, ha="left", fontsize=17, weight="bold")
        ax.set_title(context, loc="left", fontsize=9, color="#516173", pad=14)
        return fig, ax

    def save(fig, name):
        for suffix in ("pdf", "png"):
            fig.savefig(directory / f"{name}.{suffix}", dpi=300, bbox_inches="tight")
        plt.close(fig)

    with plt.rc_context(style):
        fig, ax = canvas("Final answer accuracy")
        for i, (m, s) in enumerate(zip(methods, summary, strict=True)):
            ax.barh(i, s["accuracy"], color=COLORS[m], height=0.53)
            ax.text(s["accuracy"] + 0.015, i, f"{s['final_correct']}/{s['n']}", va="center")
        ax.set(
            yticks=range(len(methods)),
            yticklabels=[LABELS[m] for m in methods],
            xlim=(0, 1.14),
            xlabel="Independently verified final answers",
        )
        ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
        ax.xaxis.set_major_formatter(PercentFormatter(1))
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=0.2)
        save(fig, "accuracy")

        for metric, name, title, xlabel in (
            (
                "estimated_cost_usd",
                "accuracy_cost",
                "Accuracy and API cost",
                "Estimated USD per 1,000 puzzles",
            ),
            (
                "mean_latency_s",
                "accuracy_latency",
                "Accuracy and execution latency",
                "Mean seconds per puzzle (log scale)",
            ),
        ):
            fig, ax = canvas(title)
            for m, s in zip(methods, summary, strict=True):
                x = s[metric]
                if x is None:
                    continue
                if name == "accuracy_cost":
                    x = x * 1000 / s["n"]
                ax.scatter(
                    x,
                    s["accuracy"],
                    s=85,
                    marker=MARKERS[m],
                    color=COLORS[m],
                    edgecolor="white",
                    linewidth=0.8,
                    label=LABELS[m],
                    zorder=3,
                )
            if name == "accuracy_latency":
                ax.set_xscale("log")
            else:
                ax.set_xlim(left=min(-0.002, -0.04 * ax.get_xlim()[1]))
            ax.set(
                xlabel=xlabel,
                ylabel="Final accuracy",
                ylim=(-0.05, 1.06),
                yticks=[0, 0.25, 0.5, 0.75, 1],
            )
            ax.yaxis.set_major_formatter(PercentFormatter(1))
            ax.grid(alpha=0.2)
            ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False)
            save(fig, name)

        fig, ax = canvas("Accuracy by submission")
        width = max(r["iterations"] for r in rows)
        for i, m in enumerate(methods):
            group = [r for r in rows if r["method"] == m]
            limit = max(r["iterations"] for r in group)
            for k in range(width):
                active = k < limit
                rate = sum(
                    r["attempts"][min(k, r["iterations"] - 1)]["correct"] for r in group
                ) / len(group)
                fill = plt.cm.Blues(0.12 + 0.78 * rate) if active else "#F0F1F2"
                ax.add_patch(
                    plt.Rectangle((k - 0.5, i - 0.5), 1, 1, facecolor=fill, ec="white", lw=2)
                )
                ax.text(
                    k,
                    i,
                    f"{rate:.0%}" if active else "—",
                    ha="center",
                    va="center",
                    color="white" if active and rate > 0.58 else "#263544",
                )
        ax.set(
            xlim=(-0.5, width - 0.5),
            ylim=(len(methods) - 0.5, -0.5),
            xticks=range(width),
            xticklabels=range(1, width + 1),
            yticks=range(len(methods)),
            yticklabels=[LABELS[m] for m in methods],
            xlabel="Submission number (finished puzzles retain their final answer)",
        )
        ax.tick_params(length=0, pad=6)
        save(fig, "iterations")

        fig, ax = canvas("Final failure categories")
        categories = sorted({k for s in summary for k in s["final_failures"]})
        left = [0] * len(methods)
        for i, category in enumerate(categories):
            counts = [s["final_failures"].get(category, 0) for s in summary]
            ax.barh(
                range(len(methods)),
                counts,
                left=left,
                height=0.53,
                label=category.replace("_", " "),
                color=FAILURE_COLORS[i % len(FAILURE_COLORS)],
            )
            left = [a + b for a, b in zip(left, counts, strict=True)]
        ax.set(
            yticks=range(len(methods)),
            yticklabels=[LABELS[m] for m in methods],
            xlim=(0, max(1, max(left) * 1.12)),
            xlabel="Number of puzzles",
        )
        ax.set_ylim(len(methods) - 0.5, -0.5)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(axis="x", alpha=0.2)
        if categories:
            ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False)
        else:
            ax.text(
                0.5,
                0.5,
                "Every final answer passed verification.",
                transform=ax.transAxes,
                ha="center",
            )
        save(fig, "failures")
