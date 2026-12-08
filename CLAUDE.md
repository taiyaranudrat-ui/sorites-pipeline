# Sorites Pipeline: notes for Claude

Formalizes the Sorites paradox and evaluates it under four theories of
vagueness (classical, fuzzy/Łukasiewicz, supervaluation, epistemic).
Portfolio project: philosophy + math + data science, plus a Quarto paper.

## Working with the owner
- Math degree, Python beginner: simple, readable code; comments explain *why*.
- Build in small steps, each ending in a runnable, committable state.
- After each step, explain what was written and how to run it.
- Ask before big design changes.

## Git
- NO AI attribution in commits: no `Co-Authored-By: Claude` lines or similar.
- Small, focused commits with clear messages (e.g. "Add classical logic evaluator").

## Pipeline
config → generate → evaluate → compare → visualize → report, run by `python run_pipeline.py`.

## Conventions
- In `config/predicates.yaml`, `start` is the clearly-true end and `end` the clearly-false end
  (direction may go up or down).
- A chain (`src/generate.py`) is a DataFrame: `predicate, unit, step, value, admissible_cutoff`; step 0 is the base premise.
- `borderline: [lo, hi]` in the config marks where reasonable cutoffs lie (default: middle third).
- Every logic module in `src/logics/` exposes `THEORY` and `evaluate(chain) -> DataFrame`,
  plus `GIVES_UP`, `ESCAPE` and `summarize(results) -> str`, adding at least `truth` (0–1, NaN = truth-value gap),
  `settled` (plain, knowable verdict?) and `theory` columns. Register new ones in `LOGICS` in `run_pipeline.py`.

## Build order
1. Skeleton + classical ✅
2. Fuzzy + first chart ✅
3. Supervaluation + epistemic ✅
4. Compare + visualize ✅
5. Tests + GitHub Actions ✅
6. World Bank data for "poor" ✅
7. Quarto paper: tables/figures done ✅; the owner writes the prose (do not write paper text)

## Testing
`python -m pytest` from the repo root. Four types, selected with markers (see pytest.ini):
unit (unmarked), `property` (Hypothesis), `snapshot` (tests/snapshots/; refresh with
`UPDATE_SNAPSHOTS=1 python -m pytest -m snapshot` only after a deliberate change), `e2e`.
CI (`.github/workflows/pipeline.yml`) runs each type as its own step, then the pipeline and the paper.

## Real data
`python -m src.fetch_worldbank` downloads World Bank PIP headcounts (world, 2024, 2021 PPP) to
`data/world_poverty_2024.csv`. Run by hand only; the pipeline reads the saved file and stays offline
(it skips the stage if the file is missing).

## Paper
`paper/paper.qmd` (owner's text) includes `_setup.qmd` (loads results/*.csv, defines inline numbers)
and `_results.qmd` (all tables/figures with labels @tbl-… / @fig-…). Render: `cd paper && quarto render paper.qmd`.
Extra deps in `paper/requirements.txt`. CI renders it and uploads html + docx.

## Experiments
`python run_experiments.py` (config: `config/experiments.yaml`, code: `src/experiments.py`) writes to
`results/experiments/`: borderline width, step size, extra words, borderline "poor" over time
(needs `python -m src.fetch_worldbank years` → `data/world_poverty_by_year.csv`).

## A/B comparison
`python run_ab.py [A.yaml] [B.yaml]` (code: `src/ab.py`; defaults: predicates.yaml vs
`config/variants/strict.yaml`) runs every theory on both configs and writes to `results/ab/`.
