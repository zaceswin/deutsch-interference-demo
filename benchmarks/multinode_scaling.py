"""Benchmark larger Deutsch-Jozsa-style circuits across logical worker nodes.

Each worker is a separate Python process standing in for one logical node. This
makes the experiment reproducible on one machine and measures process-level
parallel scaling. It is not a network or MPI benchmark.
"""

from __future__ import annotations

import argparse
import csv
import json
import multiprocessing as mp
import os
import platform
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

DEFAULT_METHODS = ("statevector", "matrix_product_state", "stabilizer")
DEFAULT_INPUT_QUBITS = (2, 4, 6, 8, 10)


def build_scaling_circuit(input_qubits: int) -> QuantumCircuit:
    """Build a balanced, n-input-qubit interference circuit.

    The target is prepared in |->. A CNOT from the first input qubit is the
    balanced oracle. All input qubits then undergo interference Hadamards.
    """
    if input_qubits < 1:
        raise ValueError("input_qubits must be positive")
    target = input_qubits
    circuit = QuantumCircuit(input_qubits + 1, input_qubits)
    circuit.x(target)
    for qubit in range(input_qubits + 1):
        circuit.h(qubit)
    circuit.cx(0, target)
    for qubit in range(input_qubits):
        circuit.h(qubit)
    for qubit in range(input_qubits):
        circuit.measure(qubit, qubit)
    return circuit


def expected_bitstring(input_qubits: int) -> str:
    """Return Qiskit's displayed bit order for q0=1 and all other inputs 0."""
    return "0" * (input_qubits - 1) + "1"


def benchmark_task(task: tuple[str, int, int, int, int, int]) -> dict[str, Any]:
    """Run one backend/qubit/node task in a worker process."""
    method, input_qubits, shots, repetitions, warmups, node_slot = task
    simulator = AerSimulator(method=method)
    circuit = build_scaling_circuit(input_qubits)
    seed = 1000 + input_qubits + node_slot
    for _ in range(warmups):
        simulator.run(circuit, shots=shots, seed_simulator=seed).result()

    elapsed = []
    counts: dict[str, int] = {}
    for repetition in range(repetitions):
        started = time.perf_counter()
        result = simulator.run(
            circuit, shots=shots, seed_simulator=seed + repetition
        ).result()
        elapsed.append(time.perf_counter() - started)
        counts = {str(bit): int(count) for bit, count in result.get_counts().items()}

    expected = expected_bitstring(input_qubits)
    return {
        "backend": method,
        "input_qubits": input_qubits,
        "total_qubits": input_qubits + 1,
        "logical_node": node_slot,
        "worker_pid": os.getpid(),
        "shots": shots,
        "repetitions": repetitions,
        "mean_seconds": statistics.mean(elapsed),
        "median_seconds": statistics.median(elapsed),
        "max_seconds": max(elapsed),
        "counts": counts,
        "expected_bitstring": expected,
        "correct": counts == {expected: shots},
    }


def run_scaling(
    methods: tuple[str, ...] = DEFAULT_METHODS,
    input_qubits: tuple[int, ...] = DEFAULT_INPUT_QUBITS,
    *,
    nodes: int = 1,
    shots: int = 128,
    repetitions: int = 3,
    warmups: int = 1,
) -> dict[str, Any]:
    """Run tasks in a process pool representing the requested logical nodes."""
    if nodes < 1 or shots < 1 or repetitions < 1 or warmups < 0:
        raise ValueError("nodes, shots, and repetitions must be positive; warmups cannot be negative")
    tasks = [
        (method, qubits, shots, repetitions, warmups, index % nodes)
        for index, (method, qubits) in enumerate(
            (method, qubits) for method in methods for qubits in input_qubits
        )
    ]
    context = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=nodes, mp_context=context) as executor:
        rows = list(executor.map(benchmark_task, tasks))
    return {
        "metadata": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "nodes": nodes,
            "methods": list(methods),
            "input_qubits": list(input_qubits),
            "shots": shots,
            "repetitions": repetitions,
            "warmups": warmups,
            "process_based": True,
        },
        "rows": rows,
        "all_correct": all(row["correct"] for row in rows),
    }


def write_outputs(payload: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "scaling.json").write_text(json.dumps(payload, indent=2) + "\n")
    fields = [
        "backend", "input_qubits", "total_qubits", "logical_node", "worker_pid",
        "shots", "repetitions", "mean_seconds", "median_seconds", "max_seconds",
        "counts", "expected_bitstring", "correct",
    ]
    with (output_dir / "scaling.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in payload["rows"]:
            serializable = dict(row)
            serializable["counts"] = json.dumps(serializable["counts"], sort_keys=True)
            writer.writerow(serializable)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--methods", nargs="+", default=list(DEFAULT_METHODS))
    parser.add_argument("--input-qubits", nargs="+", type=int, default=list(DEFAULT_INPUT_QUBITS))
    parser.add_argument("--nodes", type=int, default=1)
    parser.add_argument("--shots", type=int, default=128)
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--output", type=Path, default=Path("scaling-results"))
    args = parser.parse_args()
    payload = run_scaling(
        tuple(args.methods), tuple(args.input_qubits), nodes=args.nodes,
        shots=args.shots, repetitions=args.repetitions, warmups=args.warmups,
    )
    write_outputs(payload, args.output)
    for method in args.methods:
        rows = [row for row in payload["rows"] if row["backend"] == method]
        if rows:
            largest = max(rows, key=lambda row: row["input_qubits"])
            print(f"{method}: {largest['input_qubits']} input qubits -> {largest['mean_seconds']:.6f}s")
    print(f"Wrote scaling results to {args.output}")
    if not payload["all_correct"]:
        raise SystemExit("Scaling benchmark correctness check failed")


if __name__ == "__main__":
    main()
