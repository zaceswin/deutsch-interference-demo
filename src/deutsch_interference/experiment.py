"""Run and serialize the Deutsch interference experiment."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator

from . import ORACLE_NAMES
from .circuit import EXPECTED_BITS, build_deutsch_circuit


def complex_json(value: complex) -> dict[str, float]:
    return {"real": float(value.real), "imag": float(value.imag)}


def statevector_payload(oracle_name: str) -> dict[str, Any]:
    """Capture the state immediately before the final H and after it."""
    before = build_deutsch_circuit(oracle_name, measure=False).decompose(
        gates_to_decompose=["phase_kickback"]
    )
    after = before.copy()
    # The final H is the last non-barrier operation in the circuit. Remove it
    # by rebuilding the pre-interference circuit from the instructions.
    after.data = [instruction for instruction in after.data if instruction.operation.name != "h" or instruction.qubits[0]._index != 0]
    before_state = Statevector.from_instruction(after)
    after_state = Statevector.from_instruction(before)
    return {
        "before_final_h": [complex_json(amplitude) for amplitude in before_state.data],
        "after_final_h": [complex_json(amplitude) for amplitude in after_state.data],
    }


def run_counts(oracle_name: str, shots: int) -> dict[str, int]:
    simulator = AerSimulator()
    circuit = build_deutsch_circuit(oracle_name, measure=True).decompose(
        gates_to_decompose=["phase_kickback"]
    )
    result = simulator.run(circuit, shots=shots, seed_simulator=7).result()
    raw = result.get_counts()
    return {str(bit): int(count) for bit, count in sorted(raw.items())}


def run_experiment(shots: int = 1024) -> dict[str, Any]:
    if shots < 1:
        raise ValueError("shots must be at least 1")
    records = []
    for name in ORACLE_NAMES:
        counts = run_counts(name, shots)
        records.append(
            {
                "oracle": name,
                "classification": "constant" if EXPECTED_BITS[name] == "0" else "balanced",
                "expected_bit": EXPECTED_BITS[name],
                "counts": counts,
                "statevectors": statevector_payload(name),
                "passed": counts.get(EXPECTED_BITS[name], 0) == shots,
            }
        )
    return {"shots": shots, "records": records}


def write_outputs(payload: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "experiment.json").write_text(json.dumps(payload, indent=2) + "\n")
    with (output_dir / "measurements.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["oracle", "classification", "expected_bit", "counts", "passed"])
        writer.writeheader()
        for record in payload["records"]:
            row = {key: record[key] for key in writer.fieldnames}
            row["counts"] = json.dumps(row["counts"], sort_keys=True)
            writer.writerow(row)
    circuit_text = []
    for name in ORACLE_NAMES:
        circuit_text.append(f"{name}\n{build_deutsch_circuit(name, measure=True).draw(output="text")}\n")
    (output_dir / "circuits.txt").write_text("\n".join(circuit_text))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shots", type=int, default=1024)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--oracle", choices=ORACLE_NAMES, default=None)
    parser.add_argument("--show-circuit", action="store_true")
    args = parser.parse_args()

    if args.show_circuit:
        names = [args.oracle] if args.oracle else list(ORACLE_NAMES)
        for name in names:
            print(f"\n{name}\n{build_deutsch_circuit(name, measure=True).draw(output='text')}")
        return

    payload = run_experiment(args.shots)
    for record in payload["records"]:
        print(f"{record['oracle']}: {record['counts']} (expected {record['expected_bit']})")
    if args.output:
        write_outputs(payload, args.output)
        print(f"Wrote outputs to {args.output}")


if __name__ == "__main__":
    main()
