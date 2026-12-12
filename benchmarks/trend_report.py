"""Compare backend benchmark reports across optimization commits.

A candidate report should be generated with the same benchmark settings as the
baseline. The report is a performance signal, not a hardware-independent law.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_backend_summary(path: Path) -> dict[str, float]:
    """Read aggregate backend means from a benchmark report."""
    payload = json.loads(path.read_text())
    if "backend_summary" in payload:
        return {
            backend: float(summary["mean_seconds"])
            for backend, summary in payload["backend_summary"].items()
        }
    rows = payload.get("rows", [])
    grouped: dict[str, list[float]] = {}
    for row in rows:
        grouped.setdefault(str(row["backend"]), []).append(float(row["mean_seconds"]))
    return {backend: sum(values) / len(values) for backend, values in grouped.items()}


def compare_reports(
    baseline_path: Path, candidates: dict[str, Path]
) -> dict[str, Any]:
    """Return per-backend baseline, candidate, delta, and improvement values."""
    baseline = load_backend_summary(baseline_path)
    comparisons: dict[str, dict[str, dict[str, float | None]]] = {}
    for label, path in candidates.items():
        candidate = load_backend_summary(path)
        backend_rows: dict[str, dict[str, float | None]] = {}
        for backend in sorted(set(baseline) | set(candidate)):
            baseline_seconds = baseline.get(backend)
            candidate_seconds = candidate.get(backend)
            if baseline_seconds is None or candidate_seconds is None:
                backend_rows[backend] = {
                    "baseline_seconds": baseline_seconds,
                    "candidate_seconds": candidate_seconds,
                    "delta_seconds": None,
                    "improvement_percent": None,
                }
                continue
            delta = candidate_seconds - baseline_seconds
            backend_rows[backend] = {
                "baseline_seconds": baseline_seconds,
                "candidate_seconds": candidate_seconds,
                "delta_seconds": delta,
                "improvement_percent": (baseline_seconds - candidate_seconds)
                / baseline_seconds
                * 100,
            }
        comparisons[label] = backend_rows
    return {
        "baseline": str(baseline_path),
        "candidates": {label: str(path) for label, path in candidates.items()},
        "comparisons": comparisons,
    }


def find_regressions(
    report: dict[str, Any], max_regression_percent: float
) -> list[dict[str, float | str]]:
    """Find candidate/backend pairs slower than the allowed regression threshold."""
    regressions: list[dict[str, float | str]] = []
    for label, rows in report["comparisons"].items():
        for backend, values in rows.items():
            improvement = values["improvement_percent"]
            if improvement is not None and improvement < -max_regression_percent:
                regressions.append(
                    {
                        "candidate": label,
                        "backend": backend,
                        "regression_percent": -improvement,
                    }
                )
    return regressions


def render_markdown(report: dict[str, Any]) -> str:
    """Render a human-readable trend table."""
    lines = [
        "# Simulator performance trend",
        "",
        f"Baseline: `{report['baseline']}`",
        "",
        "Positive improvement means the candidate is faster than the baseline.",
        "",
        "| Candidate | Backend | Baseline (s) | Candidate (s) | Delta (s) | Improvement |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for label, rows in report["comparisons"].items():
        for backend, values in rows.items():
            if values["candidate_seconds"] is None or values["baseline_seconds"] is None:
                lines.append(f"| `{label}` | `{backend}` | missing | missing | — | — |")
                continue
            lines.append(
                f"| `{label}` | `{backend}` | {values['baseline_seconds']:.6f} | "
                f"{values['candidate_seconds']:.6f} | {values['delta_seconds']:+.6f} | "
                f"{values['improvement_percent']:+.2f}% |"
            )
    return "\n".join(lines) + "\n"


def parse_candidate(value: str) -> tuple[str, Path]:
    """Parse the CLI form `label=path/to/report.json`."""
    if "=" not in value:
        raise argparse.ArgumentTypeError("candidate must use label=path format")
    label, path = value.split("=", 1)
    if not label or not path:
        raise argparse.ArgumentTypeError("candidate label and path are required")
    return label, Path(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--baseline",
        type=Path,
        default=Path("benchmarks/baselines/v0.2.0.json"),
    )
    parser.add_argument(
        "--candidate",
        action="append",
        type=parse_candidate,
        required=True,
        help="label=path/to/benchmark.json; repeat for multiple commits",
    )
    parser.add_argument("--output", type=Path, default=Path("trend-report.md"))
    parser.add_argument("--json-output", type=Path, default=Path("trend-report.json"))
    parser.add_argument("--fail-on-regression", action="store_true")
    parser.add_argument("--max-regression-percent", type=float, default=5.0)
    args = parser.parse_args()

    candidates = dict(args.candidate)
    report = compare_reports(args.baseline, candidates)
    args.output.write_text(render_markdown(report))
    args.json_output.write_text(json.dumps(report, indent=2) + "\n")
    print(render_markdown(report))
    print(f"Wrote trend report to {args.output} and {args.json_output}")
    if args.fail_on_regression:
        regressions = find_regressions(report, args.max_regression_percent)
        if regressions:
            raise SystemExit(f"Performance regressions detected: {regressions}")


if __name__ == "__main__":
    main()
