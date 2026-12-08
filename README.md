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

Results are written to `results/`. Run the tests with:

```bash
python -m pytest
```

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
| paper | `paper/` | planned |

## Results

![The Sorites chain under four theories](results/theories_side_by_side.png)

![Where the vagueness goes](results/unsettled_heatmap.png)

### Real data: who is "poor"?

World Bank Poverty and Inequality Platform, world, 2024 (2021 PPP dollars).
The data is saved in `data/`; to refresh it, run `python -m src.fetch_worldbank`.

![World income distribution with the borderline zone](results/poor_distribution.png)

![Each theory's verdict in billions of people](results/poor_verdicts_by_theory.png)
