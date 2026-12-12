"""Plot mean execution time by simulator backend from a benchmark JSON report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def plot_benchmark(input_path: Path, output_path: Path) -> None:
    """Create a readable bar chart with min/max timing whiskers."""
    payload = json.loads(input_path.read_text())
    rows = payload["backend_summary"]
    backends = sorted(rows)
    means = [rows[backend]["mean_seconds"] for backend in backends]
    lower = [max(0.0, mean - min(row["min_seconds"] for row in payload["rows"] if row["backend"] == backend)) for backend, mean in zip(backends, means)]
    upper = [max(row["max_seconds"] for row in payload["rows"] if row["backend"] == backend) - mean for backend, mean in zip(backends, means)]

    figure, axis = plt.subplots(figsize=(10, 6), constrained_layout=True)
    bars = axis.bar(backends, means, yerr=[lower, upper], capsize=5, color="#386cb0", alpha=0.9)
    axis.set_title("Deutsch circuit execution time by Aer simulator backend")
    axis.set_xlabel("Simulator method")
    axis.set_ylabel("Mean execution time per oracle (seconds)")
    axis.grid(axis="y", linestyle="--", alpha=0.35)
    axis.set_axisbelow(True)
    axis.tick_params(axis="x", rotation=20)
    for bar, value in zip(bars, means):
        axis.annotate(
            f"{value:.4f}s",
            xy=(bar.get_x() + bar.get_width() / 2, bar.get_height()),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    figure.savefig(output_path, dpi=160)
    plt.close(figure)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    plot_benchmark(args.input, args.output)
    print(f"Wrote chart to {args.output}")


if __name__ == "__main__":
    main()
