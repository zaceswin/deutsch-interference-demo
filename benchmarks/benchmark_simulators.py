"""Benchmark Deutsch's circuit across local Qiskit Aer simulator methods.

This measures simulator execution time only. It is not a hardware benchmark and
it does not claim that one backend is universally faster for larger circuits.
"""

from __future__ import annotations

import argparse
import csv
import json
import platform
import statistics
import time
from pathlib import Path
from typing import Any

from qiskit_aer import AerSimulator

from deutsch_interference import ORACLE_NAMES
from deutsch_interference.circuit import EXPECTED_BITS, build_deutsch_circuit

DEFAULT_METHODS = (
    "statevector",
    "density_matrix",
    "stabilizer",
    "matrix_product_state",
)


def available_methods() -> tuple[str, ...]:
    """Return simulator methods exposed by the installed Aer build."""
    return tuple(AerSimulator().available_methods())


def benchmark_method(
    method: str,
    *,
    shots: int,
    repetitions: int,
    warmups: int,
    seed: int,
) -> list[dict[str, Any]]:
    """Time each oracle on one Aer method and return one row per oracle."""
    simulator = AerSimulator(method=method)
    rows: list[dict[str, Any]] = []

    for oracle_name in ORACLE_NAMES:
        circuit = build_deutsch_circuit(oracle_name, measure=True).decompose(
            gates_to_decompose=["phase_kickback"]
        )
        for _ in range(warmups):
            simulator.run(circuit, shots=shots, seed_simulator=seed).result()

        elapsed_seconds: list[float] = []
        last_counts: dict[str, int] = {}
        for repetition in range(repetitions):
            started = time.perf_counter()
            result = simulator.run(
                circuit,
                shots=shots,
                seed_simulator=seed + repetition,
            ).result()
            elapsed_seconds.append(time.perf_counter() - started)
            last_counts = {str(bit): int(count) for bit, count in result.get_counts().items()}

        expected = EXPECTED_BITS[oracle_name]
        rows.append(
            {
                "backend": method,
                "oracle": oracle_name,
                "shots": shots,
                "repetitions": repetitions,
                "warmups": warmups,
                "mean_seconds": statistics.mean(elapsed_seconds),
                "median_seconds": statistics.median(elapsed_seconds),
                "min_seconds": min(elapsed_seconds),
                "max_seconds": max(elapsed_seconds),
                "counts": last_counts,
                "expected_bit": expected,
                "correct": last_counts == {expected: shots},
            }
        )
    return rows


def run_benchmark(
    methods: tuple[str, ...] = DEFAULT_METHODS,
    *,
    shots: int = 1024,
    repetitions: int = 5,
    warmups: int = 1,
    seed: int = 7,
) -> dict[str, Any]:
    """Run the benchmark, skipping methods unavailable in the current Aer build."""
    if shots < 1 or repetitions < 1 or warmups < 0:
        raise ValueError("shots and repetitions must be positive; warmups cannot be negative")

    installed = set(available_methods())
    rows: list[dict[str, Any]] = []
    skipped: dict[str, str] = {}
    for method in methods:
        if method not in installed:
            skipped[method] = "not exposed by this qiskit-aer installation"
            continue
        rows.extend(
            benchmark_method(
                method,
                shots=shots,
                repetitions=repetitions,
                warmups=warmups,
                seed=seed,
            )
        )

    return {
        "metadata": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "qiskit_aer_methods": sorted(installed),
            "shots": shots,
            "repetitions": repetitions,
            "warmups": warmups,
            "seed": seed,
        },
        "rows": rows,
        "skipped_methods": skipped,
        "all_correct": all(row["correct"] for row in rows),
        "backend_summary": summarize_backends(rows),
    }


def summarize_backends(rows: list[dict[str, Any]]) -> dict[str, dict[str, float]]:
    """Aggregate mean execution time across the four oracle circuits."""
    summary: dict[str, dict[str, float]] = {}
    for backend in sorted({row["backend"] for row in rows}):
        backend_rows = [row for row in rows if row["backend"] == backend]
        summary[backend] = {
            "mean_seconds": statistics.mean(row["mean_seconds"] for row in backend_rows),
            "max_seconds": max(row["max_seconds"] for row in backend_rows),
        }
    return summary


def load_performance_budget(path: Path) -> dict[str, float]:
    """Load backend mean-runtime budgets in seconds from a JSON object."""
    raw = json.loads(path.read_text())
    return {str(backend): float(seconds) for backend, seconds in raw.items()}


def find_regressions(
    payload: dict[str, Any], budget: dict[str, float]
) -> dict[str, dict[str, float]]:
    """Return backends whose aggregate mean exceeds the checked-in budget."""
    regressions = {}
    for backend, limit in budget.items():
        summary = payload["backend_summary"].get(backend)
        if summary and summary["mean_seconds"] > limit:
            regressions[backend] = {
                "mean_seconds": summary["mean_seconds"],
                "budget_seconds": limit,
            }
    return regressions


def write_outputs(payload: dict[str, Any], output_dir: Path) -> None:
    """Write a complete JSON report and a flat CSV table."""
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "benchmark.json").write_text(json.dumps(payload, indent=2) + "\n")
    fieldnames = [
        "backend", "oracle", "shots", "repetitions", "warmups",
        "mean_seconds", "median_seconds", "min_seconds", "max_seconds",
        "counts", "expected_bit", "correct",
    ]
    with (output_dir / "benchmark.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in payload["rows"]:
            serializable = dict(row)
            serializable["counts"] = json.dumps(serializable["counts"], sort_keys=True)
            writer.writerow(serializable)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--methods", nargs="+", default=list(DEFAULT_METHODS))
    parser.add_argument("--shots", type=int, default=1024)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--output", type=Path, default=Path("benchmark-results"))
    parser.add_argument(
        "--performance-budget",
        type=Path,
        default=None,
        help="JSON map of backend names to maximum aggregate mean seconds",
    )
    args = parser.parse_args()

    payload = run_benchmark(
        tuple(args.methods),
        shots=args.shots,
        repetitions=args.repetitions,
        warmups=args.warmups,
        seed=args.seed,
    )
    write_outputs(payload, args.output)
    for backend in args.methods:
        backend_rows = [row for row in payload["rows"] if row["backend"] == backend]
        if backend_rows:
            mean = statistics.mean(row["mean_seconds"] for row in backend_rows)
            print(f"{backend}: mean oracle execution time {mean:.6f}s")
        else:
            print(f"{backend}: skipped")
    print(f"Wrote benchmark results to {args.output}")
    if not payload["all_correct"]:
        raise SystemExit("Benchmark correctness check failed")
    if args.performance_budget:
        budget = load_performance_budget(args.performance_budget)
        regressions = find_regressions(payload, budget)
        for backend, summary in payload["backend_summary"].items():
            limit = budget.get(backend, float("nan"))
            print(
                f"{backend}: mean={summary['mean_seconds']:.6f}s "
                f"budget={limit:.6f}s"
            )
        if regressions:
            raise SystemExit(f"Performance regression detected: {regressions}")


if __name__ == "__main__":
    main()
