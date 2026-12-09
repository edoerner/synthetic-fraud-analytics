# Synthetic Financial Fraud Analytics

Reproducible analytics project for studying financial fraud detection on
synthetic data generated with
[SantanderAI/gen-fraud-graph](https://github.com/SantanderAI/gen-fraud-graph).

Part of the **2026 Data Science Starter Kit — Fraud Analytics** program
(12 weeks). The data is synthetic: results must not be extrapolated to
real-world fraud rates or production performance.

## Repository layout

```text
synthetic-fraud-analytics/
├── data/
│   ├── raw/           # generated_v1/ (hardness=low), generated_v2/ (medium)
│   ├── processed/     # Parquet + DuckDB layer (git-ignored)
│   └── features/      # derived features (reserved)
├── notebooks/         # numbered by analytics stage (00_setup … 08_graph_ml)
├── src/               # preprocessing, features, analytics, models, …
├── tests/             # data-quality checks (pytest)
├── docs/              # technical documentation per stage
├── reports/           # result reports
├── requirements.txt
└── .python-version    # Python 3.12.13
```

## Environment

- Python 3.12.13 (see `.python-version`), virtualenv `.venv/` (git-ignored).
- Install dependencies:

  ```bash
  python -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

  `gen-fraud-graph` is pinned as an editable install from the reference
  repository (commit `8665b9e`). To regenerate it, clone
  `SantanderAI/gen-fraud-graph` and install with `pip install -e .`
  before applying `requirements.txt`.

- Jupyter kernel: `synthetic-fraud-analytics`.

## Data pipeline

1. **Generation** (Jornada 1) — see `docs/01_data_generation.md`.
   Equivalent wrapper script and interactive notebook:

   ```bash
   # CLI equivalent (documented original command)
   gen-fraud-graph \
     --scale 0.0001 --provider fake \
     --output data/raw/generated_v1 \
     --workers 1 --format csv --hardness low

   # Versioned wrapper (same defaults, extra safety checks)
   python src/data_generation/generate_dataset.py --verify
   ```

2. **Processing** (Jornada 2) — `docs/02_data_engineering.md`:

   ```bash
   python src/preprocessing/build_processed.py
   # or interactively: notebooks/00_setup/02_data_processing.ipynb
   ```

   `data/processed/` currently contains the layer built from
   `data/raw/generated_v2` (`--hardness medium`, with decoy cycles):

   ```bash
   python src/preprocessing/build_processed.py \
       --raw-dir data/raw/generated_v2 --output-dir data/processed
   ```

   Produces `data/processed/{accounts,transactions,fraud_cases}.parquet`
   and `data/processed/fraud_analytics.duckdb`.

3. **Generation / Processing / Inspection** —
   `notebooks/00_setup/01_data_generation.ipynb` (regenerate raw data),
   `notebooks/00_setup/02_data_processing.ipynb` (rebuild processed layer),
   `notebooks/00_setup/03_data_inspection.ipynb` (schema, quality checks,
   distributions, fraud-pattern evidence).

## Tests

```bash
pytest -q
```

The suite validates the `generated_v1` baseline: counts, schemas,
identifier uniqueness, referential integrity, amount sanity, fraud-case
consistency, and embedding dimensionality. `tests/test_preprocessing.py`
additionally builds the processed layer into temporary directories and
verifies Parquet/DuckDB consistency and determinism.

## Notebooks and Git

Notebooks are committed **without execution outputs**. `.gitattributes`
applies an `nbstripout` clean filter to `*.ipynb`, so re-running a
notebook does not dirty `git status`. After cloning, configure the filter
once (it is local Git config, not versioned):

```bash
git config filter.nbstripout.clean ".venv/bin/nbstripout"
git config filter.nbstripout.smudge "cat"
```

## Documentation

- `docs/data_generation.md` — generator architecture, configuration, output structure, reproducibility.
- `docs/01_data_generation.md` — generator setup, configuration, schemas, validation.
- `docs/02_data_engineering.md` — processing pipeline, quality checks, reproducibility.
- `docs/reconstruction/` — recovery assessment and reconstruction report for the Week 1–2 rebuild.
