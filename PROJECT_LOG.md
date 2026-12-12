# Project log

## Stage 1 — rough take

The first prediction was that a small Qiskit script could show superposition and that the right paths would reinforce while wrong paths cancelled. Deutsch’s algorithm seemed like the right minimal example.

## Stage 2 — research correction

The phrase “right paths versus wrong paths” was too loose. Deutsch’s algorithm does not search a list and then delete wrong answers. It encodes the function’s global property in the relative phase of the input qubit. The target qubit begins in `|−⟩`, so an oracle `X` operation causes phase kickback. The final Hadamard converts that phase difference into a measurable bit.

The prediction that measurement destroys access to the full superposition survived. The explanation of what interferes changed from answer paths to amplitudes with different relative phases.

## Stage 3 — build

The repository contains four oracle builders, a circuit builder, statevector capture before and after the final Hadamard, a 1,024-shot Aer experiment, serialized output, tests, and CI.

The key acceptance criteria are:

1. Every possible one-bit Boolean oracle is represented.
2. Constant oracles produce final input bit `0`.
3. Balanced oracles produce final input bit `1`.
4. The experiment uses one oracle section and one final interference gate.
5. The README states the query-complexity limit and does not claim that quantum computers read every branch.

## Stage 4 — outcome template

Run:

```bash
python -m pytest
python -m deutsch_interference --shots 1024 --output results
```

Record the observed counts here after running the experiment. In an ideal simulator, all 1,024 shots should be the expected bit for each oracle. A noisy backend would produce a distribution instead, which would make the experiment a hardware-noise study rather than the ideal mechanism test.
