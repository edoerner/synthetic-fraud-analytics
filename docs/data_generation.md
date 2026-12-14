# Data generation

This document describes the synthetic data generator used by the project.
The canonical dataset is `generated_v3` (E5 combo); `generated_v1` and
`generated_v2` are kept as historical references. For the generation
record, see `reports/generated_v3_e5_combo_generation.json`; for the
`generated_v1` run details, see `docs/01_data_generation.md`.

## Generator

- **Repository:** <https://github.com/SantanderAI/gen-fraud-graph>
- **Version:** `0.1.0` (tag `v0.1.0`)
- **Commit:** `8665b9e` — *feat: add evaluation harness and hardness knob
  for detector benchmarking*
- **License:** Apache-2.0 (see the reference repository)
- **Local copy:** `~/Workspace/reference-gen-fraud-graph`, kept outside this
  repository and installed as an editable package
  (`pip install -e ../reference-gen-fraud-graph`).

The local copy is a shallow clone (`--depth 1`) pinned at the commit above.
It is intentionally separate from the project repository.

## Architecture

The generator produces financial graphs in three phases:

1. **Accounts** — synthetic account records with customer names, balances,
   risk scores, and creation dates.
2. **Transactions** — normal transaction edges between accounts, each with
   amount, timestamp, description, and a text-serialized embedding vector.
3. **Fraud rings** — injected fraud patterns (cycles) whose edges are
   exported separately, plus a `fraud_cases.csv` describing each pattern.

Entity types: **accounts** and **transactions** (edges). Relations:
`src_id`/`dst_id` references to `account_id`; fraud cases reference sets of
accounts via `involved_accounts`.

## Fraud patterns

The canonical `generated_v3` dataset uses `hardness=medium` with 30 fraud
rings and `fraud_ring_depth_range=(3,12)` (the range also applies to decoy
cycles). At `hardness=low` (the historical `generated_v1` configuration)
fraud was injected as non-overlapping cycles ("rings") of depth 4–7. A
case of depth `d` contributes exactly `d` fraudulent transaction edges,
so the fraud transaction count always equals `sum(fraud_cases.depth)` and
varies between runs.

The `hardness` knob (`low` / `medium` / `high`) controls how easy the fraud
is to separate by trivial heuristics (amount sentinels, description lists,
timestamps, ring overlap, decoy legitimate cycles). See
`docs/01_data_generation.md` §8 for the leakage risks at `low`.

## Configuration

The project wraps the generator in
`src/data_generation/generate_dataset.py`. Its flags map one-to-one to the
official CLI. Defaults reproduce the historical `generated_v1` baseline;
the canonical `generated_v3` run overrides `--hardness medium`,
`--fraud-rings 30`, `--depth-min 3`, `--depth-max 12`:

| Parameter | Default (`generated_v1`) | Description |
|---|---|---|
| `--scale` | `0.0001` | Scale factor; `1.0` ≈ 10M accounts / 90M transactions |
| `--provider` | `fake` | Embedding provider (`fake` = random vectors) |
| `--output` | `data/raw/generated_v1` | Output directory |
| `--workers` | `1` | Parallel worker processes |
| `--batches` | `1` | File chunks per worker |
| `--format` | `csv` | `csv` or `neptune` |
| `--fraud-rings` | auto | Number of fraud rings (`max(10, 1000*scale)` by default) |
| `--hardness` | `low` | Difficulty preset |
| `--depth-min` / `--depth-max` | preset (4–7) | Fraud/decoy ring depth range |
| `--force` | off | Allow overwriting a non-empty output directory |
| `--verify` | off | Run `verify_fraud_patterns` after generation |

Derived values at `scale=0.0001`: 1,000 accounts, 9,000 normal
transactions, 768-dim embeddings; rings = `num_fraud_rings` (10 auto, 30
for `generated_v3`).

## Execution

From the repository root, with the virtual environment activated:

```bash
# Canonical generated_v3 (E5 combo)
python src/data_generation/generate_dataset.py \
  --scale 0.0001 --hardness medium \
  --fraud-rings 30 --depth-min 3 --depth-max 12 \
  --output data/raw/generated_v3 --force --verify
```

Equivalent official CLI shape (documented historical command for
`generated_v1`):

```bash
gen-fraud-graph \
  --scale 0.0001 --provider fake \
  --output data/raw/generated_v1 \
  --workers 1 --format csv --hardness low
```

## Output structure

```text
data/raw/generated_v3/
├── accounts/accounts_0_0.csv          # 1,000 rows
├── transactions/transactions_0_0.csv  # 9,000 rows (~128 MB, embeddings as text)
├── transactions/transactions_decoy.csv# legitimate decoy cycles (medium+)
└── fraud/
    ├── transactions_fraud.csv         # sum(depth) rows, run-specific
    └── fraud_cases.csv                # 30 rows
```

Transaction columns: `tx_id`, `src_id`, `dst_id`, `amount`, `timestamp`,
`description`, `embedding` (components separated by `|`).

Account columns: `account_id`, `customer_name`, `balance`, `risk_score`,
`creation_date`.

Fraud-case columns: `pattern_id`, `start_acc_id`, `pattern_type`, `depth`,
`involved_accounts` (pipe-separated).

## Reproducibility and limitations

- There is **no seed parameter** in v0.1.0. Accounts and normal
  transactions are seeded per worker/batch and reproduce byte-identically;
  fraud rings and `fake` embeddings are unseeded and differ between runs.
- The fraud transaction count is therefore run-specific (58, 57, 61 and
  189 have been observed across versions); it always equals `sum(depth)`
  in `fraud_cases.csv`.
- `fake` embeddings are random vectors with no semantics; they are
  excluded from the processed layer.
- `transactions_0_0.csv` is ~128 MB because embeddings are serialized as
  text; it is git-ignored and regenerated, never committed.
