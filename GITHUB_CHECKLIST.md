# GitHub publishing checklist

## Before the first commit

- [ ] Replace `<YOUR-USERNAME>` in `README.md` with the GitHub username or remove the placeholder.
- [ ] Run `python -m pip install -e '.[dev]'`.
- [ ] Run `python -m pytest`.
- [ ] Run `python -m deutsch_interference --shots 1024 --output results`.
- [ ] Inspect `results/experiment.json`, `results/measurements.csv`, and `results/circuits.txt`.
- [ ] Decide whether generated `results/` should remain ignored or be committed as a dated result snapshot.
- [ ] Add a repository description: `A Qiskit demonstration of phase kickback and interference in Deutsch's algorithm.`

## First push

```bash
git init
git add .
git commit -m "Build Deutsch interference demonstration"
git branch -M main
git remote add origin https://github.com/<YOUR-USERNAME>/deutsch-interference-demo.git
git push -u origin main
```

## Suggested GitHub repository settings

- Enable Issues for questions and corrections.
- Keep the CI workflow enabled.
- Add the topics `qiskit`, `quantum-computing`, `deutschs-algorithm`, `education`, and `python`.
- Pin the README as the landing page.
- Add a short project description rather than claiming a general quantum speedup.
