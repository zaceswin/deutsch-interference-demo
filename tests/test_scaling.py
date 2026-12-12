from benchmarks.multinode_scaling import build_scaling_circuit, expected_bitstring


def test_scaling_circuit_grows_by_one_target_qubit():
    circuit = build_scaling_circuit(4)
    assert circuit.num_qubits == 5
    assert circuit.num_clbits == 4
    assert expected_bitstring(4) == "0001"
