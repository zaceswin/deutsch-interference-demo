# Why Qubits Are Weird, in Code

[![CI](https://github.com/zaceswin/deutsch-interference-demo/actions/workflows/ci.yml/badge.svg)](https://github.com/zaceswin/deutsch-interference-demo/actions/workflows/ci.yml)

A small, reproducible Qiskit experiment showing why the phrase **“quantum computers try every answer at once”** is incomplete.

The demo implements **Deutsch’s algorithm** for all four Boolean functions of one input bit. It records the statevector before the final Hadamard gate, applies the interference step, and samples the final measurement 1,024 times.

## The claim this repository tests

Deutsch’s problem is to determine whether an unknown function \(f:\{0,1\}\rightarrow\{0,1\}\) is constant or balanced.

- A classical deterministic strategy needs two oracle calls in the worst case.
- Deutsch’s algorithm uses one oracle call.
- The speedup does not come from reading out two answers at once.
- The oracle writes information into **relative phase** through phase kickback.
- The final Hadamard gate makes the phases interfere so the input qubit measures `0` for constant functions and `1` for balanced functions.

The circuit is small enough to inspect line by line and the result is exact in an ideal simulator.

## Project flow

```text
research notes
    ↓
precise question: constant or balanced?
    ↓
four possible one-bit Boolean functions
    ↓
prepare |+⟩|−⟩
    ↓
apply one oracle call
    ↓
inspect relative phase before final H
    ↓
apply final H: interference converts phase to amplitude
    ↓
measure 1,024 shots
    ↓
assert the result and explain the limits of the analogy
```

## Repository layout

```text
.
├── .github/workflows/ci.yml       # Reproducible test workflow
├── .github/workflows/stale.yml    # Weekly inactive-item maintenance
├── .github/ISSUE_TEMPLATE/backend-proposal.md
├── .github/pull_request_template.md
├── CONTRIBUTING.md                 # Developer and backend contribution guide
├── .gitignore
├── LICENSE
├── README.md
├── benchmarks/
│   ├── benchmark_simulators.py    # Multi-backend local Aer benchmark
│   ├── multinode_scaling.py       # Process-based higher-qubit scaling run
│   ├── performance_budget.json    # CI runtime budgets
│   ├── plot_benchmark.py          # PNG chart generator
│   ├── trend_report.py            # Baseline-to-candidate trend report
│   └── baselines/v0.2.0.json     # Release v0.2.0 reference metrics
├── pyproject.toml
├── requirements-benchmark.txt    # Optional charting dependency
├── requirements.txt
├── src/deutsch_interference/
│   ├── __init__.py
│   ├── circuit.py                 # Circuit and oracle builders
│   ├── experiment.py              # Statevectors, sampling, JSON/CSV output
│   └── __main__.py                # `python -m deutsch_interference`
└── tests/
    ├── test_benchmark.py          # Backend benchmark checks
    └── test_deutsch.py            # Mathematical and sampling checks
```

## Quick start

Python 3.10 or newer is recommended.

```bash
git clone https://github.com/<YOUR-USERNAME>/deutsch-interference-demo.git
cd deutsch-interference-demo
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\\Scripts\\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest
```

Install the optional charting dependency when you want to generate the visual
report:

```bash
python -m pip install -r requirements-benchmark.txt
```

Run the full experiment:

```bash
python -m deutsch_interference --shots 1024 --output results
```

The command writes:

- `results/experiment.json` — machine-readable statevector and counts
- `results/measurements.csv` — one row per oracle
- `results/circuits.txt` — ASCII circuits

Print one circuit without writing files:

```bash
python -m deutsch_interference --oracle balanced_identity --show-circuit
```

Benchmark the same circuit across four local Aer simulator methods:

```bash
PYTHONPATH=src python benchmarks/benchmark_simulators.py \
  --shots 1024 --repetitions 5 --output benchmark-results
```

The benchmark performs a warm-up run, times repeated executions, checks that
every backend returns the expected Deutsch answer, and writes
`benchmark.json` plus `benchmark.csv`. It measures this two-qubit workload on
one machine. The numbers compare the configured methods in this experiment;
they do not predict performance on arbitrary circuits or quantum hardware.

The repository also contains `benchmarks/performance_budget.json`. CI passes
that file to the benchmark and fails if a backend's aggregate mean runtime
across the four oracle circuits exceeds its budget. The budget is deliberately
generous for this tiny circuit, so the check catches accidental slowdowns or
broken simulator configuration without pretending that CI timing is a precise
hardware measurement.

Generate the backend comparison chart from a benchmark report:

```bash
python benchmarks/plot_benchmark.py \
  benchmark-results/benchmark.json \
  benchmark-results/execution-time-by-backend.png
```

The chart uses the mean execution time per oracle and error bars spanning the
minimum and maximum observed oracle timings. The generated PNG and source data
are attached to the project [GitHub Releases](https://github.com/zaceswin/deutsch-interference-demo/releases).
The first bundle is published as [release v0.2.0](https://github.com/zaceswin/deutsch-interference-demo/releases/tag/v0.2.0).

## Multi-node scaling benchmark

`benchmarks/multinode_scaling.py` builds a Deutsch-Jozsa-style balanced circuit
with an adjustable number of input qubits. It runs each backend/qubit-size
task in a separate worker process. The `--nodes` option controls the number of
concurrent worker processes, so it provides a reproducible process-based proxy
for multi-node scheduling on one machine. It does not measure network latency,
MPI communication, or a distributed quantum simulator.

Run a two-worker scaling sweep:

```bash
python benchmarks/multinode_scaling.py \
  --nodes 2 \
  --methods statevector matrix_product_state stabilizer \
  --input-qubits 2 4 6 8 10 \
  --shots 128 --repetitions 3 \
  --output scaling-results
```

The output contains `scaling.json` and `scaling.csv`. Each row records the
input and total qubit counts, logical worker slot, operating-system process ID,
mean runtime, and correctness check. The default circuit measures the expected
balanced result, so a timing result is rejected if the simulator returns the
wrong bitstring.

## Comparing future optimization commits

The committed `benchmarks/baselines/v0.2.0.json` file records the backend
summary used for release `v0.2.0`. Generate a candidate benchmark with the same
settings, then compare one or more future commits:

```bash
python benchmarks/trend_report.py \
  --candidate optimization-a=benchmark-results/benchmark.json \
  --candidate optimization-b=/path/to/another/benchmark.json \
  --output trend-report.md \
  --json-output trend-report.json \
  --fail-on-regression
```

The Markdown and JSON reports show baseline time, candidate time, absolute
delta, and percentage improvement for each backend. A positive percentage means
the candidate is faster. `--fail-on-regression` exits nonzero when a candidate
is more than 5% slower by default; use `--max-regression-percent` to change the
threshold. Keep benchmark settings and environments comparable before treating
a trend as an optimization result.

Developer contribution rules are in [CONTRIBUTING.md](CONTRIBUTING.md), and
new backend pull requests start from the [pull request template](.github/pull_request_template.md).

## Repository governance

The CI workflow runs the trend report against the committed `v0.2.0` baseline
on Python 3.12. It fails when a backend is more than 25% slower than that
baseline and uploads the raw benchmark and trend reports as a CI artifact. The
larger threshold accounts for normal hosted-runner variation; the local trend
tool defaults to a stricter 5% threshold for controlled comparisons.

The repository runs a weekly stale-item workflow. It marks inactive issues and
pull requests after 30 days and closes them after a further 7 days. Security,
in-progress, and pinned discussions are exempt. Use the [backend proposal issue
template](.github/ISSUE_TEMPLATE/backend-proposal.md) before adding a new
simulator method.

Every CI matrix job explicitly runs `tests/test_gates.py`. It then runs the
full suite with `pytest-cov`, prints a terminal coverage summary, and uploads a
`coverage.xml` artifact. Pull requests therefore exercise the custom gate unit
tests and expose coverage changes before merge.

## Expected result

The four functions are:

| Oracle | Function | Type | Expected final bit |
|---|---|---|---:|
| `constant_zero` | \(f(x)=0\) | constant | `0` |
| `constant_one` | \(f(x)=1\) | constant | `0` |
| `balanced_identity` | \(f(x)=x\) | balanced | `1` |
| `balanced_not` | \(f(x)=1-x\) | balanced | `1` |

With an ideal simulator, every shot should produce the expected bit. The global sign introduced by `constant_one` is physically unobservable by itself. The sign difference that matters is the **relative phase between the input branches**.

## How to read the circuit

The two qubits are:

- `q[0]`: the input qubit, prepared in \(|+\rangle\)
- `q[1]`: the target qubit, prepared in \(|−\rangle\)

The oracle has the usual reversible form:

\[
U_f|x,y\rangle=|x,y\oplus f(x)\rangle.
\]

Because the target begins in \(|−\rangle=(|0\rangle-|1\rangle)/\sqrt{2}\), applying an `X` to it contributes a minus sign. The target value does not need to be read. The function value is kicked back as a phase on the input branch.

After the oracle, the input qubit is either proportional to:

\[
|0\rangle+|1\rangle \quad\text{(constant)},
\]

or:

\[
|0\rangle-|1\rangle \quad\text{(balanced)}.
\]

The final Hadamard maps those two phase patterns to `|0⟩` and `|1⟩`.

## Custom gate extension

The balanced oracles use `PhaseKickbackGate`, a semantic two-qubit Qiskit
`Gate` defined in `src/deutsch_interference/gates.py`. Its decomposition is a
CNOT with the input on qubit 0 and the target on qubit 1. The unitary is not a
new physical operation; the custom name records why the CNOT matters in this
experiment. With the target in `|−⟩`, the controlled-X operation transfers a
relative phase to the input branch.

The gate tests compare its decomposed unitary with a native CNOT, verify that
the balanced circuits contain the semantic operation, and run the full
measurement path. This keeps the educational label separate from the
mathematical behavior being tested.

## Mathematical theory: phase kickback and interference

The algorithm starts with two qubits in `|0⟩|1⟩`. Applying a Hadamard to both
creates

$$
|+\rangle|−\rangle
= \frac{1}{2}(|0\rangle+|1\rangle)(|0\rangle-|1\rangle).
$$

The oracle is a reversible implementation of the Boolean function:

$$
U_f|x,y\rangle = |x, y\oplus f(x)\rangle.
$$

The target state `|−⟩` is an eigenstate of the `X` gate:

$$
X|−\rangle = -|−\rangle.
$$

Therefore the oracle does not leave a readable copy of `f(x)` in the target.
Instead, its action on each input branch is

$$
U_f|x\rangle|−\rangle = (-1)^{f(x)}|x\rangle|−\rangle.
$$

After one oracle call, the input qubit is therefore

$$
\frac{1}{\sqrt{2}}
\left((-1)^{f(0)}|0\rangle + (-1)^{f(1)}|1\rangle\right).
$$

The final Hadamard converts these relative phases into measurement
probabilities. The amplitude of input result `0` is

$$
\frac{(-1)^{f(0)}+(-1)^{f(1)}}{2},
$$

and the amplitude of input result `1` is

$$
\frac{(-1)^{f(0)}-(-1)^{f(1)}}{2}.
$$

For a constant function, `f(0)=f(1)`, so the result-`1` amplitude is zero and
the circuit returns `0`. For a balanced function, `f(0)≠f(1)`, so the result-`0`
amplitude is zero and the circuit returns `1`. The two amplitudes cancel or
reinforce because of their relative sign.

The constant-one oracle adds a minus sign to both branches. That is a global
phase and cannot be measured on its own. The balanced oracles add opposite
signs to the two branches. That relative phase survives the final Hadamard,
which is why it changes the measured bit.

The query comparison is exact for the promise problem. A deterministic
classical algorithm may need two oracle calls to distinguish the two classes.
Deutsch's algorithm needs one. This is a query-complexity statement about the
black-box function, not a claim that all quantum computations are faster.

## What this does and does not prove

This is a proof-of-mechanism for one toy promise problem. It shows how interference can make a global property visible with one oracle query. It does not show that a quantum computer can read every branch of a large computation, solve every search problem instantly, or outperform classical computers for every task.

The result is also an **oracle-query** comparison. It counts calls to the black-box function, not all possible hardware operations or the cost of implementing the oracle.

## Research trail

- [Deutsch’s algorithm — IBM Quantum Learning](https://quantum.cloud.ibm.com/learning/courses/fundamentals-of-quantum-algorithms/quantum-query-algorithms/deutsch-algorithm)
- [The Deutsch–Jozsa algorithm — IBM Quantum Learning](https://quantum.cloud.ibm.com/learning/courses/fundamentals-of-quantum-algorithms/quantum-query-algorithms/deutsch-jozsa-algorithm)
- [Simulate with Qiskit Aer — IBM Quantum Documentation](https://quantum.cloud.ibm.com/docs/guides/simulate-with-qiskit-aer)
- [Speaking truth to parallelism — Scott Aaronson](https://scottaaronson.blog/?p=201)

## AI declaration

The original question, rough take, research correction, and prediction came from the project log. AI assistance was used to organize the repository, write implementation scaffolding, and check the explanation against the cited sources. The experiment is designed so the code and tests can independently challenge the prose.

## License

MIT. See [LICENSE](LICENSE).
