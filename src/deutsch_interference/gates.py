"""Custom gates used to make the interference mechanism explicit."""

from __future__ import annotations

from qiskit import QuantumCircuit
from qiskit.circuit import Gate


class PhaseKickbackGate(Gate):
    """A semantic wrapper for the controlled-X phase-kickback operation.

    The gate is physically the same unitary as CNOT: qubit 0 is the input
    control and qubit 1 is the target. Naming it explicitly makes the role of
    the operation visible when reading Deutsch's circuit. When the target is
    prepared in |->, the controlled-X operation transfers a relative phase to
    the input branch. Simulation callers decompose this semantic gate before
    handing the circuit to a backend that does not register the custom name.
    """

    def __init__(self) -> None:
        super().__init__("phase_kickback", 2, [])

    def _define(self) -> None:
        decomposition = QuantumCircuit(2, name=self.name)
        decomposition.cx(0, 1)
        self.definition = decomposition
