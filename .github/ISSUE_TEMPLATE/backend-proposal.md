---
name: New quantum backend proposal
about: Propose a simulator backend or execution method for the benchmark
labels: backend, enhancement
assignees: ''
---

## Backend name

<!-- Give the exact Qiskit Aer method or compatible simulator name. -->

## Motivation

<!-- What does this backend add to the Deutsch interference project? -->

## Availability and dependencies

- Supported Qiskit version range:
- Supported Python version range:
- Optional package or installation command:
- Requires cloud credentials or paid service: yes/no

## Correctness plan

- [ ] Executes all four one-bit oracles.
- [ ] Constant functions return `0`.
- [ ] Balanced functions return `1`.
- [ ] Uses the existing measurement convention and seeded execution.

## Benchmark plan

- Expected qubit range:
- Shots and repetitions:
- Memory or hardware constraints:
- Baseline/trend report to compare:

## Additional context

<!-- Add links to documentation, papers, or prototype code. -->
