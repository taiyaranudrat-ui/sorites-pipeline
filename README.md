# Sorites Pipeline

A data pipeline that formalizes the **Sorites paradox** (the paradox of the heap)
and evaluates it under four theories of vagueness.

> 10,000 grains of sand is a heap. If *n* grains is a heap, so is *n − 1*.
> Therefore 0 grains is a heap.

Every step is valid modus ponens and the premises look true, yet the conclusion is absurd.

## Quick start

```bash
pip install -r requirements.txt
python run_pipeline.py
```

Results are written to `results/`.

## Tests

```bash
python -m pytest
```

| Type | Run only these | What they check |
|---|---|---|
| unit | `pytest -m "not property and not e2e and not snapshot"` | hand-picked examples for each module |
| property-based | `pytest -m property` | Hypothesis generates hundreds of random chains; every theory's defining claim must hold on all of them |
| snapshot | `pytest -m snapshot` | key results match `tests/snapshots/`; refresh after a deliberate change with `UPDATE_SNAPSHOTS=1 python -m pytest -m snapshot` |
| end-to-end | `pytest -m e2e` | the whole pipeline runs and writes every output |

## Pipeline

```
config  →  generate  →  evaluate  →  compare  →  visualize  →  report
```

| Stage | File | Status |
|---|---|---|
| config | `config/predicates.yaml` | ✅ |
| generate | `src/generate.py` | ✅ |
| classical logic | `src/logics/classical.py` | ✅ |
| fuzzy logic | `src/logics/fuzzy.py` | ✅ |
| supervaluation | `src/logics/supervaluation.py` | ✅ |
| epistemicism | `src/logics/epistemic.py` | ✅ |
| compare | `src/compare.py` → `results/summary.csv` | ✅ |
| visualize | `src/visualize.py` → `results/*.png` | ✅ |
| tests + CI | `tests/`, `.github/workflows/pipeline.yml` | ✅ |
| World Bank data | `src/fetch_worldbank.py`, `src/realdata.py` | ✅ |
| paper | `paper/paper.qmd` (Quarto) | in progress |

## Results

![The Sorites chain under four theories](results/theories_side_by_side.png)

![Where the vagueness goes](results/unsettled_heatmap.png)

## Experiments

```bash
python run_experiments.py
```

Reruns the theories under other assumptions (set in `config/experiments.yaml`) and writes to
`results/experiments/`:

1. **Borderline width**: shrink or stretch each borderline zone (×0.25 to ×4).
2. **Step size**: slice chains more or less finely. Fuzzy's tolerance premise gets "truer"
   as steps shrink, yet its conclusion is 0 every time.
3. **Extra words**: bald, old, rich.
4. **Borderline "poor" over time**: World Bank, 1981–2024 (`python -m src.fetch_worldbank years`).

![Borderline width](results/experiments/borderline_width.png)

![Borderline poor over time](results/experiments/poor_over_time.png)

## A/B comparison

Compare any two configs side by side:

```bash
python run_ab.py                                     # predicates.yaml vs config/variants/strict.yaml
python run_ab.py config/predicates.yaml my_b.yaml    # any two configs
```

It lists what differs between the configs, then shows each theory's results under A and B
(unsettled share, epistemicism's hidden cutoff, and World Bank people per zone for "poor").
Output goes to `results/ab/`; the main results are untouched. The example B narrows every
borderline zone, e.g. "poor" ends at the World Bank's $4.20 line instead of $8.30.

![A vs B](results/ab/ab_unsettled.png)

## Paper

The paper lives in `paper/`. `paper.qmd` is the text; `_results.qmd` holds every
table and figure, built from `results/` at render time. To render it:

```bash
pip install -r paper/requirements.txt
cd paper && quarto render paper.qmd
```

### Real data: who is "poor"?

World Bank Poverty and Inequality Platform, world, 2024 (2021 PPP dollars).
The data is saved in `data/`; to refresh it, run `python -m src.fetch_worldbank`.

![World income distribution with the borderline zone](results/poor_distribution.png)

![Each theory's verdict in billions of people](results/poor_verdicts_by_theory.png)
