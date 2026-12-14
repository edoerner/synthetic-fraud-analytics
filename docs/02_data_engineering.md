# 02 — Data Engineering

## 1. Objective

Build a first reproducible data-processing layer over the synthetic
financial fraud dataset generated with the Santander AI Fraud Graph
Generator.

The goal of this stage is to transform the original CSV files into three
processed analytical entities, applying quality checks and persisting
the results in Parquet and DuckDB.

## 2. Data architecture

A three-layer architecture is used:

```text
data/
├── raw/
│   └── generated_v3/          # canonical (E5 combo); v1/v2 kept as historical
│       ├── accounts/
│       ├── transactions/      # incl. transactions_decoy.csv
│       └── fraud/
├── processed/
│   ├── accounts.parquet
│   ├── transactions.parquet
│   ├── fraud_cases.parquet
│   └── fraud_analytics.duckdb
└── features/
```

- **Raw:** keeps the original files unmodified.
- **Processed:** contains the consolidated, validated, and persisted
  entities.
- **Features:** is reserved for future derived analytical variables.

## 3. Data sources

The canonical dataset is `generated_v3` (E5 combo). Its CSV files:

| File | Records |
|---|---:|
| `accounts/accounts_0_0.csv` | 1,000 |
| `transactions/transactions_0_0.csv` | 9,000 |
| `transactions/transactions_decoy.csv` | legitimate decoy cycles (121 in the current build) |
| `fraud/transactions_fraud.csv` | `sum(depth)`; 189 en la corrida actual |
| `fraud/fraud_cases.csv` | 30 |

The fraud transaction count is not fixed: each fraud case of depth `d`
contributes `d` transaction rows, so the expected total is
`sum(fraud_cases.depth)`. With `fraud_ring_depth_range=(3,12)` and 30
rings, the current `generated_v3` build produced 189 fraudulent
transactions; earlier versions produced different counts (58–61).

The normal and fraudulent transaction files share the same basic
structure:

- `tx_id`
- `src_id`
- `dst_id`
- `amount`
- `timestamp`
- `description`
- `embedding`

The `embedding` field was excluded from the first processed layer. The
generator's embeddings are not considered meaningful analytical
variables for this stage.

## 4. Processed entities

### 4.1 Accounts

Contains account information:

- `account_id`
- `customer_name`
- `balance`
- `risk_score`
- `creation_date`

Result: 1,000 records and 1,000 unique identifiers.

### 4.2 Transactions

Normal, decoy and fraudulent transactions were consolidated into a
single entity.

Schema:

| Field | Logical type | Description |
|---|---|---|
| `tx_id` | STRING | Transaction identifier |
| `src_id` | STRING | Source account |
| `dst_id` | STRING | Destination account |
| `amount` | DOUBLE | Amount |
| `timestamp` | TIMESTAMP | Date and time |
| `description` | STRING | Description |
| `is_fraud` | BOOLEAN | Fraud label |
| `source_type` | STRING | Record provenance |

Labeling rules:

- Normal transactions: `is_fraud = False`, `source_type = normal`.
- Fraudulent transactions: `is_fraud = True`, `source_type = fraud`.
- Decoy transactions (legitimate high-value cycles, `hardness >= medium`):
  `is_fraud = False`, `source_type = decoy`.

Result: 9,000 normal + `sum(depth)` fraudulent + decoy transactions.
The current `generated_v3` build produced 9,310 consolidated records
(9,000 normal + 189 fraud + 121 decoy).

### 4.3 Fraud Cases

Kept as an independent entity, with 30 records corresponding to the
generated fraud patterns (`generated_v3`).

It is not incorporated directly into the transactions table because it
represents cases or patterns, not individual transactional events.

## 5. Processing pipeline

Processing was implemented in:

`src/preprocessing/build_processed.py`

The flow comprises:

1. Reading the raw CSV files with pandas (including the optional
   `transactions_decoy.csv`).
2. Volume and schema validation.
3. Required-field validation.
4. Duplicate identifier check.
5. Overlap check between transaction sources (normal/fraud/decoy).
6. Validation of references between accounts and transactions.
7. Data type normalization.
8. Addition of fraud labels and provenance.
9. Transaction consolidation.
10. Persistence of the three entities in Parquet and DuckDB.

`build_processed.py` also exposes reusable output readers and
`validate_processed_outputs()`, which compares Parquet and DuckDB row by
row after sorting by each entity's primary key. The processing notebook
and `tests/test_preprocessing.py` use this helper so the same validation
logic is not duplicated.

## 6. Quality checks

The implemented and executed checks confirmed:

| Check | Result |
|---|---:|
| Accounts | 1,000 |
| Unique account identifiers | 1,000 |
| Transactions | 9,000 + `sum(depth)` + decoys |
| Unique transaction identifiers | 9,000 + `sum(depth)` + decoys |
| Fraud cases | 30 |
| Unique pattern identifiers | 30 |
| Null critical fields | 0 |
| Non-positive amounts | 0 |
| Invalid account references | 0 |
| Overlapping identifiers between transaction sources | 0 |
| Fraud-case `involved_accounts` references | valid |
| Fraud-case `depth` vs involved accounts | consistent |
| Repeated accounts inside a fraud case | 0 |

Null checks were run on the critical fields of each entity. The
`fraud_cases` integrity checks parse `involved_accounts` and are part of
`tests/test_data_quality.py`, which validates the canonical
`generated_v3` dataset (see `EXPECTED_COUNTS_V3`).

## 7. Persistence

The results are stored in:

**Parquet**
- `data/processed/accounts.parquet`
- `data/processed/transactions.parquet`
- `data/processed/fraud_cases.parquet`

**DuckDB**
- `data/processed/fraud_analytics.duckdb`

It was verified that the three DuckDB tables match the row counts and
full contents of their respective Parquet files. `validate_processed_outputs()`
performs this comparison row by row after sorting by primary key.

| Entity | DuckDB | Parquet |
|---|---:|---:|
| `accounts` | 1,000 | 1,000 |
| `transactions` | 9,000 + `sum(depth)` + decoys | 9,000 + `sum(depth)` + decoys |
| `fraud_cases` | 30 | 30 |

In the current `generated_v3` build, the transaction count is 9,310
(9,000 normal + 189 fraud + 121 decoy).

## 8. Reproducibility

Reproducibility is covered by `tests/test_preprocessing.py`. The test
suite runs `build_processed.main()` twice into independent temporary
directories and compares the resulting Parquet and DuckDB contents with
`pandas.testing.assert_frame_equal`.

`validate_processed_outputs()` is also used to verify that, for each
processed entity, the Parquet file and DuckDB table have the same rows,
columns, and values after sorting by primary key.

This demonstrates that the pipeline produces deterministic results for
the input files and the configuration used in the test.

The verification does not demonstrate independence from library
versions nor reproducibility across future generator versions.

## 9. Execution

From the repository root, with the virtual environment activated:

```bash
python src/preprocessing/build_processed.py
```

The script uses the files in `data/raw/generated_v3/` (the canonical
dataset; override with `--raw-dir` for `generated_v1`/`generated_v2`
historical references) and generates the results in `data/processed/`.

**Caution:** execution replaces the existing Parquet files and DuckDB
tables. For independent tests, use an alternative output directory.

### 9.1 generated_v3 (E5 combo, hardness=medium)

`data/processed/` currently holds the layer built from
`data/raw/generated_v3` — the E5 combination of the two best experiment
settings: `hardness=medium`, `num_fraud_rings=30`,
`fraud_ring_depth_range=(3,12)` (depth range also applies to decoy
cycles). The CLI accepts `--raw-dir` and `--output-dir`:

```bash
python src/preprocessing/build_processed.py \
    --raw-dir data/raw/generated_v3 \
    --output-dir data/processed
```

Differences vs `generated_v1` (historical, `hardness=low`):

- Fraud amounts are jittered around the 9,999 sentinel (±25%), so the
  sentinel no longer appears literally.
- `transactions/transactions_decoy.csv` exists: legitimate
  high-value cycles injected as hard negatives. `build_processed.py`
  includes it, labeling those rows `is_fraud = False` and
  `source_type = "decoy"` so they remain distinguishable from regular
  normal traffic.
- Fraud rings may overlap (`ring_overlap=0.25`) and ring depth varies
  per case (3–12), so `fraud_cases` has 30 rows with heterogeneous
  `depth`.
- The consolidated `transactions` row count is therefore
  `9,000 + sum(fraud_cases.depth) + n_decoys` (9,310 in the current
  v3 build: 189 fraud + 121 decoy).
- All validations (uniqueness, referential integrity, Parquet↔DuckDB
  consistency, `is_fraud == (source_type == "fraud")`) apply unchanged.

## 10. Technical decisions

- A separation between raw and processed data is maintained.
- Pandas is used for the initial transformation.
- DuckDB provides local analytical storage and querying.
- Parquet is used as the columnar persistence format.
- Normal and fraudulent transactions are consolidated into a single
  entity.
- Fraud cases are kept separate.
- Embeddings are excluded from this first layer.
- `involved_accounts` remains serialized in `fraud_cases.parquet`; it is
  validated but not expanded into a separate entity.
- Identifiers are kept as strings to avoid unwanted numeric
  conversions.

## 11. Limitations

- The data is synthetic and does not necessarily represent the behavior
  of real financial transactions.
- Quality and reproducibility results correspond to the inspected
  dataset version.
- The predictive utility of the available fields has not yet been
  evaluated.
- The `features` layer is not yet developed.
- Raw quality checks live in `tests/test_data_quality.py`; processed-layer
  checks live in `tests/test_preprocessing.py`. Both are tied to the
  `generated_v3` baseline (`EXPECTED_COUNTS_V3`) and may need review
  after regeneration.
- Parquet and DuckDB writing is not implemented as a joint atomic
  operation.
- Reproducibility across different dependency versions has not been
  verified.
- The fraud transaction count is not fixed: ring depths are random, so
  `transactions_fraud.csv` holds `sum(fraud_cases.depth)` rows per run
  (58 in the original run; other counts observed after regeneration).
  `build_processed.py` derives the expected count from `fraud_cases.csv`
  instead of hardcoding it.

## 12. Day outcome

Day 2 made it possible to build and validate a first reproducible
processing layer.

Three processed entities are available, quality checks were executed,
persistence in Parquet and DuckDB is in place, and a reconstruction test
from the original files passed.

**Status: completed**, subject to incorporating this document into the
repository and verifying its correspondence with the final version of
the code.

## 13. Next stage

**Day 3 — Descriptive Analytics**

The next goal will be to characterize transactions, accounts, and fraud
patterns through descriptive statistics, exploratory analysis, and data
visualization.
