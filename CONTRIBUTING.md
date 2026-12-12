# Contributing

Thank you for improving the Deutsch interference demonstration. Contributions should make the experiment easier to reproduce, easier to inspect, or more honest about what its measurements show.

## Development setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,benchmark]'
python -m pytest
```

Run the standard benchmark before changing simulator code:

```bash
python benchmarks/benchmark_simulators.py \
  --shots 1024 --repetitions 5 --warmups 1 \
  --performance-budget benchmarks/performance_budget.json \
  --output benchmark-results
```

## Adding a simulator backend

A backend means a Qiskit Aer simulator method or a compatible local simulator that can execute the measured Deutsch circuit. Start by opening an issue or pull request that states the backend name, supported Qiskit versions, expected memory requirements, and why it adds value.

Add the backend to `DEFAULT_METHODS` only when it is available in the supported dependency range. If availability depends on an optional installation, keep it opt-in and document the installation command. Do not make CI depend on paid cloud credentials or a user's IBM Quantum account.

The backend must satisfy these invariants:

1. It executes all four one-bit oracles.
2. It returns `0` for `constant_zero` and `constant_one`.
3. It returns `1` for `balanced_identity` and `balanced_not`.
4. It preserves the benchmark output schema, including `backend`, `mean_seconds`, `counts`, and `correct`.
5. It does not silently change the circuit, shot count, seed handling, or measurement convention.

Add a focused test to `tests/test_benchmark.py` or a new test module. Use a small shot count for correctness tests. Keep timing assertions in the benchmark budget rather than asserting exact nanosecond-level values in unit tests.

## Updating performance baselines

The committed `benchmarks/baselines/v0.2.0.json` is the reference for trend reports. Generate a candidate report with the same benchmark settings, then compare it:

```bash
python benchmarks/trend_report.py \
  --candidate my-optimization=benchmark-results/benchmark.json \
  --output trend-report.md \
  --json-output trend-report.json \
  --fail-on-regression
```

Benchmark times depend on CPU, operating system, Python, Qiskit, and Aer versions. Treat a small change as a signal to investigate, not as proof of a universal speedup. Include the raw report and environment metadata in the pull request when performance is part of the claim.

## Pull requests

Keep one conceptual change per pull request. The pull request description should explain the motivation, list the files changed, show the test command and result, and state whether the benchmark configuration changed. Use the repository pull-request template.

Before requesting review, run:

```bash
python -m pytest
python benchmarks/benchmark_simulators.py --shots 128 --repetitions 3 --warmups 1 --performance-budget benchmarks/performance_budget.json --output /tmp/deutsch-benchmark
python benchmarks/multinode_scaling.py --nodes 2 --methods statevector stabilizer --input-qubits 2 4 --shots 16 --repetitions 1 --warmups 0 --output /tmp/deutsch-scaling
```

Do not commit virtual environments, caches, or large generated benchmark directories. Release assets belong in GitHub Releases.

## Style

Use clear Python type hints and docstrings. Prefer small deterministic functions. Explain mathematical or simulator assumptions in the README when a change affects the interpretation of the experiment.
