"""Build the four one-bit Deutsch oracles and their circuit."""

from __future__ import annotations

from collections.abc import Callable

from qiskit import QuantumCircuit

from . import ORACLE_NAMES
from .gates import PhaseKickbackGate


def oracle_constant_zero(circuit: QuantumCircuit) -> None:
    """Implement f(x) = 0: do nothing to the target."""


def oracle_constant_one(circuit: QuantumCircuit) -> None:
    """Implement f(x) = 1: flip the target for every input."""
    circuit.x(1)


def oracle_balanced_identity(circuit: QuantumCircuit) -> None:
    """Implement f(x) = x."""
    circuit.append(PhaseKickbackGate(), [0, 1])


def oracle_balanced_not(circuit: QuantumCircuit) -> None:
    """Implement f(x) = 1 - x."""
    circuit.x(1)
    circuit.append(PhaseKickbackGate(), [0, 1])


ORACLES: dict[str, Callable[[QuantumCircuit], None]] = {
    "constant_zero": oracle_constant_zero,
    "constant_one": oracle_constant_one,
    "balanced_identity": oracle_balanced_identity,
    "balanced_not": oracle_balanced_not,
}

EXPECTED_BITS = {
    "constant_zero": "0",
    "constant_one": "0",
    "balanced_identity": "1",
    "balanced_not": "1",
}


def build_deutsch_circuit(oracle_name: str, *, measure: bool = False) -> QuantumCircuit:
    """Return Deutsch's circuit for one named oracle.

    Qubit 0 is the input and qubit 1 is the target. The optional classical bit
    stores only the input measurement, which is the algorithm's answer.
    """
    if oracle_name not in ORACLES:
        raise ValueError(f"Unknown oracle {oracle_name!r}; choose from {ORACLE_NAMES}")

    circuit = QuantumCircuit(2, 1 if measure else 0, name=f"Deutsch: {oracle_name}")
    circuit.x(1)
    circuit.h(0)
    circuit.h(1)
    circuit.barrier(label="prepare |+>|->")
    ORACLES[oracle_name](circuit)
    circuit.barrier(label="oracle")
    circuit.h(0)
    circuit.barrier(label="interference")
    if measure:
        circuit.measure(0, 0)
    return circuit
