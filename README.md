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
│   ├── raw/           # generated_v3/ (canonical, E5 combo), generated_v1/, generated_v2/ (historical)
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
   The canonical dataset is `data/raw/generated_v3` (E5 combo:
   `hardness=medium`, `num_fraud_rings=30`, `fraud_ring_depth_range=(3,12)`;
   provenance in `reports/generated_v3_e5_combo_generation.json`).
   Equivalent wrapper script (defaults reproduce the historical
   `generated_v1` baseline; override flags for v3):

   ```bash
   # Canonical generated_v3 configuration
   python src/data_generation/generate_dataset.py \
     --scale 0.0001 --hardness medium \
     --fraud-rings 30 --depth-min 3 --depth-max 12 \
     --output data/raw/generated_v3 --force --verify
   ```

2. **Processing** (Jornada 2) — `docs/02_data_engineering.md`:

   ```bash
   python src/preprocessing/build_processed.py
   # or interactively: notebooks/00_setup/02_data_processing.ipynb
   ```

   `data/processed/` currently contains the layer built from
   `data/raw/generated_v3` (E5 combo, with decoy cycles):

   ```bash
   python src/preprocessing/build_processed.py \
       --raw-dir data/raw/generated_v3 --output-dir data/processed
   ```

   Produces `data/processed/{accounts,transactions,fraud_cases}.parquet`
   and `data/processed/fraud_analytics.duckdb`.

3. **Generation / Processing / Inspection** —
   `notebooks/00_setup/01_data_generation.ipynb` (provenance and baseline
   verification of `generated_v3`),
   `notebooks/00_setup/02_data_processing.ipynb` (rebuild processed layer),
   `notebooks/00_setup/03_data_inspection.ipynb` (schema, quality checks,
   distributions, fraud-pattern evidence).

## Tests

```bash
pytest -q
```

The suite validates the `generated_v3` baseline (`EXPECTED_COUNTS_V3`):
counts, schemas, identifier uniqueness across normal/fraud/decoy sources,
referential integrity, `fraud_transactions == sum(depth)`, amount sanity,
and embedding dimensionality. `tests/test_preprocessing.py`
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
