# 02 — Reconstruction report

Date: 2026-12-05. Scope: restore the project to the end-of-Week-2 state
(data generation + Data Engineering) after total file loss.

## 1. State recovered

**Recovered verbatim** (from Devin Desktop local file history, latest
snapshots):

- `README.md`
- `docs/01_data_generation.md`, `docs/02_data_engineering.md`
- `src/preprocessing/build_processed.py`
- `tests/test_data_quality.py`
- All five `notebooks/00_setup/*.ipynb` (with their saved outputs)

**Reconstructed** (from documented contracts, then executed and verified):

- `src/data_generation/generate_dataset.py`
- `tests/test_preprocessing.py`
- `requirements.txt`, `.python-version`, `.gitignore`, `LICENSE`
- `docs/data_generation.md`
- `data/raw/generated_v1/` (regenerated), `data/processed/` (rebuilt)
- Git repository (re-initialized; prior history unrecoverable)

**Differences vs. original:** fraud transaction count is 57 this run
(run-specific by design); git history is a single commit; `LICENSE` is a
placeholder (original terms unknown).

## 2. Generator

- Version `0.1.0`, commit `8665b9e` (tag `v0.1.0`), verified via
  `git log` in `~/Workspace/reference-gen-fraud-graph` and
  `gen-fraud-graph --version` → `0.1.0`.
- Installed editable; wrapper `src/data_generation/generate_dataset.py`
  delegates to `Config` + `FraudGraphGenerator`, same path as the CLI.
- Parameters (defaults = `generated_v1` baseline): scale `0.0001`,
  provider `fake`, workers `1`, batches `1`, format `csv`, hardness `low`,
  fraud rings auto (10), embedding dim 768.
- Files generated: `accounts/accounts_0_0.csv` (1,000),
  `transactions/transactions_0_0.csv` (9,000, ~128 MB),
  `fraud/transactions_fraud.csv` (57), `fraud/fraud_cases.csv` (10).
- `--verify` ran `verify_fraud_patterns`: all patterns verified.

## 3. Data Engineering

- `src/preprocessing/build_processed.py` (recovered verbatim) reads the
  four CSVs, validates volumes/schemas/uniqueness/referential integrity,
  normalizes types, adds `is_fraud`/`source_type`, drops `embedding`,
  consolidates transactions, and persists:
  - `data/processed/accounts.parquet` — 1,000 rows
  - `data/processed/transactions.parquet` — 9,057 rows (9,000 normal + 57 fraud)
  - `data/processed/fraud_cases.parquet` — 10 rows
  - `data/processed/fraud_analytics.duckdb` — tables `accounts`,
    `transactions`, `fraud_cases`
- `validate_processed_outputs()` confirms Parquet ↔ DuckDB row/column/content
  equality (exercised by tests).
- SQL verified manually, e.g.:

  ```sql
  SELECT source_type, COUNT(*), SUM(amount)
  FROM transactions GROUP BY 1;
  -- fraud: 57 rows; normal: 9,000 rows
  ```

## 4. Data quality

`pytest -q` → **10 passed** (4.6 s):

- `test_data_quality.py`: 6 tests — row counts, required columns, all
  structural/relational/quality checks, ID uniqueness/disjointness,
  referential integrity, positive amounts, 768-dim embeddings.
- `test_preprocessing.py` (reconstructed): 4 tests — outputs exist,
  Parquet/DuckDB consistency, deterministic rebuild, label consistency.

No check failures. Known warnings/observations are documented in
`docs/01_data_generation.md` §8 (low-hardness leakage, unseeded fraud
randomness) — they are properties of the dataset, not defects.

## 5. Environment

- Python 3.12.13 (pyenv), `.venv/` recreated at the original path —
  the existing Jupyter kernel registration works unchanged.
- `requirements.txt` pins the recorded versions: numpy 2.5.5,
  pandas 3.1.1, tqdm 4.70.1, duckdb 2.0.1, pyarrow 26.0.1, pytest 9.2.0,
  ipykernel 7.4.0, jupyterlab 4.6.7. `gen-fraud-graph` is an editable
  install from `~/Workspace/reference-gen-fraud-graph` (commit `8665b9e`).
- `pip check`: no broken requirements.

## 6. Git

- Previous history: **unrecoverable** (no `.git` remained anywhere).
- New repo initialized on `main`; single commit `19275f8` containing
  code, docs, notebooks, tests — no datasets (`git check-ignore`
  confirms `data/raw` and `data/processed` are excluded).
- Remote: none configured; no push performed.

## 7. Limitations

- Original commit history, remote URL, and `LICENSE` terms unknown.
- `generate_dataset.py` / `test_preprocessing.py` are faithful
  reconstructions, not recovered originals — behavior matches the
  documented contracts and passes all tests.
- Regenerated data differs from the lost run in fraud topology and
  embedding values (documented generator behavior).
- Files that never appeared in Devin history cannot be ruled out, but
  nothing recovered references missing modules.

## 8. Roadmap status

- **Week 1 (setup + generation):** complete — environment reproducible,
  `generated_v1` regenerated and verified.
- **Week 2 (Data Engineering):** complete — processed Parquet + DuckDB
  layer rebuilt, quality tests green.
- **Pending for Week 3:** descriptive analytics (`notebooks/01_descriptive/`
  is scaffolded and empty, as intended).

## 9. Execution instructions

```bash
cd ~/Workspace/synthetic-fraud-analytics

# 1. Environment (first time only)
PYENV_VERSION=3.12.13 python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ~/Workspace/reference-gen-fraud-graph   # gen-fraud-graph 0.1.0 @ 8665b9e
pip install -r requirements.txt

# 2. Generate data (regenerates data/raw/generated_v1 in place with --force)
python src/data_generation/generate_dataset.py --force --verify
# or the documented CLI equivalent:
# gen-fraud-graph --scale 0.0001 --provider fake \
#   --output data/raw/generated_v1 --workers 1 --format csv --hardness low

# 3. Build processed layer
python src/preprocessing/build_processed.py

# 4. Validate
pytest -q

# 5. Query
python - <<'EOF'
import duckdb
con = duckdb.connect("data/processed/fraud_analytics.duckdb", read_only=True)
print(con.execute("SELECT source_type, COUNT(*) FROM transactions GROUP BY 1").fetchall())
EOF

# 6. Notebooks (optional): jupyter lab → notebooks/00_setup/
```
