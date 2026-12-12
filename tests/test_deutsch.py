from deutsch_interference import ORACLE_NAMES
from deutsch_interference.circuit import EXPECTED_BITS, build_deutsch_circuit
from deutsch_interference.experiment import run_counts, run_experiment


def test_all_four_oracles_are_present():
    assert set(ORACLE_NAMES) == {
        "constant_zero",
        "constant_one",
        "balanced_identity",
        "balanced_not",
    }


def test_each_circuit_contains_one_oracle_section_and_final_measurement():
    for name in ORACLE_NAMES:
        circuit = build_deutsch_circuit(name, measure=True)
        assert circuit.num_qubits == 2
        assert circuit.num_clbits == 1
        assert sum(item.operation.name == "measure" for item in circuit.data) == 1


def test_ideal_simulator_returns_the_algorithmic_answer():
    for name in ORACLE_NAMES:
        counts = run_counts(name, shots=128)
        assert counts == {EXPECTED_BITS[name]: 128}


def test_experiment_marks_every_record_as_passing():
    payload = run_experiment(shots=32)
    assert len(payload["records"]) == 4
    assert all(record["passed"] for record in payload["records"])
