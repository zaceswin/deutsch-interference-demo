from benchmarks.benchmark_simulators import DEFAULT_METHODS, available_methods, run_benchmark


def test_default_methods_are_exposed_or_can_be_skipped():
    installed = set(available_methods())
    assert installed
    assert set(DEFAULT_METHODS).issubset(installed)


def test_small_benchmark_preserves_deutsch_answers():
    payload = run_benchmark(
        ("statevector", "stabilizer"),
        shots=16,
        repetitions=1,
        warmups=0,
    )
    assert payload["all_correct"]
    assert len(payload["rows"]) == 8
