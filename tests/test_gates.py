from qiskit import QuantumCircuit
from qiskit.quantum_info import Operator

from deutsch_interference.circuit import build_deutsch_circuit
from deutsch_interference.experiment import run_counts
from deutsch_interference.gates import PhaseKickbackGate


def test_phase_kickback_gate_has_semantic_identity():
    gate = PhaseKickbackGate()
    assert gate.name == "phase_kickback"
    assert gate.num_qubits == 2
    assert gate.definition is not None


def test_phase_kickback_gate_decomposes_to_cnot():
    expected = QuantumCircuit(2)
    expected.cx(0, 1)
    assert Operator(PhaseKickbackGate().definition).equiv(Operator(expected))


def test_balanced_oracles_contain_the_custom_gate():
    for oracle_name in ("balanced_identity", "balanced_not"):
        circuit = build_deutsch_circuit(oracle_name)
        names = [instruction.operation.name for instruction in circuit.data]
        assert names.count("phase_kickback") == 1


def test_custom_gate_preserves_deutsch_answers():
    assert run_counts("balanced_identity", shots=64) == {"1": 64}
    assert run_counts("balanced_not", shots=64) == {"1": 64}
