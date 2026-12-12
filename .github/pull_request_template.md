## What changed?

<!-- Describe the change and why it belongs in this repository. -->

## Backend or simulator impact

- [ ] This does not add or change a simulator backend.
- [ ] This adds or changes a backend; name it here: `...`
- [ ] The backend works without paid cloud credentials.
- [ ] Supported versions and optional dependencies are documented.

## Verification

Commands run:

```text
python -m pytest
# Add benchmark/scaling commands when relevant.
```

Results:

<!-- Paste the relevant pass summary or attach benchmark JSON/CSV. -->

- [ ] The four Deutsch oracle answers are correct.
- [ ] Any benchmark claim includes the configuration and environment.
- [ ] Performance changes were compared with `benchmarks/baselines/v0.2.0.json`.

## Documentation and scope

- [ ] README or contributor documentation is updated when behavior or setup changes.
- [ ] No credentials, virtual environments, caches, or unrelated generated files are included.
- [ ] I have kept this pull request focused on one conceptual change.
