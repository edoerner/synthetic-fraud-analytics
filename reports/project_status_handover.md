# Project Status Handover — 2026 Data Science Starter Kit: Fraud Analytics

**Audit date:** 2026-12-14
**Scope:** `~/Workspace/synthetic-fraud-analytics` + generator reference `~/Workspace/reference-gen-fraud-graph`
**Mode:** read-only audit. No data, code, or configuration was modified; no datasets were regenerated; no commits were made.

---

## 1. Executive Summary

- The project has completed **data generation, data engineering, descriptive analytics, and one diagnostic (association) analysis**, all now aligned to a single canonical dataset.
- The **canonical reference dataset is `data/raw/generated_v3`** — the "E5 combo" configuration (`hardness=medium`, `num_fraud_rings=30`, `fraud_ring_depth_range=(3,12)`), with full provenance recorded in `reports/generated_v3_e5_combo_generation.json`.
- The processed layer (`data/processed/`: 3 Parquet files + 1 DuckDB) is built from `generated_v3` and contains **9,310 consolidated transactions** (9,000 normal / 189 fraud / 121 decoy), 1,000 accounts, and 30 fraud cases.
- **Feature engineering and machine learning have not started.** `data/features/`, `src/features/`, `src/models/`, and all notebooks from `03_graph_analytics` onward are empty.
- **Three structural leakages persist in `generated_v3` and were re-verified on the new data**: class-perfect `timestamp` (3 values), class-perfect `description` (disjoint catalogs), and disjoint `amount` bands (normal ≤ ~500 vs fraud/decoy ~7.5K–12.4K). Fraud and decoy remain mutually indistinguishable by amount (AUC ≈ 0.51).
- The real signal is **graph topology** (30 injected directed cycles, depth 3–12, with ring overlap). This is the intended focus of the next stages.

---

## 2. Current Repository State

### 2.1 Git and environment

| Item | Value |
|---|---|
| Repo | `~/Workspace/synthetic-fraud-analytics`, branch `main` |
| HEAD | `8f4bbd1` — "Homologate pipeline to generated_v3 (E5 combo) as canonical dataset" |
| Working tree | Clean (`git status` empty at audit time) |
| Python | 3.12.13 (`.python-version`), venv `.venv/` |
| Generator | `gen-fraud-graph 0.1.0`, editable install from `~/Workspace/reference-gen-fraud-graph` @ commit `8665b9e` (tag `v0.1.0`, describe: `v0.1.0-6-g8665b9e`) |
| Key deps | numpy 2.5.5, pandas 3.1.1, tqdm 4.70.1, pyarrow, duckdb (see `requirements.txt`) |
| scipy/statsmodels | **Not installed** — statistical tests are hand-implemented in numpy/pandas |
| Notebooks | Committed with outputs present locally; `.gitattributes` applies `nbstripout` clean filter |

### 2.2 Directory map

```
data/raw/generated_v1/   # historical: hardness=low, no decoys
data/raw/generated_v2/   # historical: hardness=medium, 10 rings, depth (4,7)
data/raw/generated_v3/   # CANONICAL: E5 combo
data/processed/          # accounts/transactions/fraud_cases.parquet + fraud_analytics.duckdb
notebooks/00_setup/      # 01 generation provenance, 02 processing, 03 inspection
notebooks/01_descriptive/# 01 EDA, 02 temporal, 03 activity profile, 04 segments, 05 pattern consistency
notebooks/02_diagnostic/ # 01 correlation & association (executed on v3)
notebooks/03_graph_analytics … 08_graph_ml/   # ALL EMPTY
src/data_generation/generate_dataset.py        # generation wrapper
src/preprocessing/build_processed.py           # processing pipeline
tests/test_data_quality.py, test_preprocessing.py
reports/                                        # experiment plan, audit, scorecards, week reports
docs/                                           # generation + data-engineering docs
figures/, data/features/, src/{features,models,analytics,monitoring,optimization}/  # all empty
```

---

## 3. Reference Dataset

### 3.1 Identification — unambiguous

`data/raw/generated_v3` is the canonical dataset. Evidence:

- `README.md` declares it canonical ("E5 combo").
- `reports/generated_v3_e5_combo_generation.json` records full provenance (`"renamed_from": "generated_v3_e5_combo"`).
- `tests/test_data_quality.py` uses `EXPECTED_COUNTS_V3` and resolves `data/raw/generated_v3`.
- `src/preprocessing/build_processed.py` defaults to `generated_v3`; `data/processed/` was rebuilt from it on 2026-12-14.
- All analysis notebooks (00_setup, 01_descriptive, 02_diagnostic) were re-executed/updated against v3.

Note on history: `reports/dataset_comparison/selection_recommendation.txt` recommended `generated_v3_e3` (30 rings, depth 4–7) **before** the final v3 run. The final `generated_v3` combines E3 (30 rings) + E4 (depth 3–12) at `hardness=medium` — the "E5 combo" — and supersedes that recommendation.

### 3.2 Generation parameters (documented in provenance JSON)

| Parameter | Value |
|---|---|
| Generator | `gen-fraud-graph 0.1.0` @ `8665b9ec44deca10a2e2b7739982be7d00be5834` |
| Created (UTC) | 2026-12-14T20:00:36Z (files dated Dec 14 17:00 local) |
| Seed | `20261214` — set via `random.seed`/`np.random.seed` in the parent process; **the generator has no seed parameter** (rings/decoys/fake embeddings are non-deterministic across runs) |
| `scale_factor` | 0.0001 → 1,000 accounts, 9,000 normal tx |
| `hardness` | `medium` → `amount_jitter=0.25`, `ring_overlap=0.25`, `decoy_ratio=0.5` |
| `num_fraud_rings` | 30 (explicit) |
| `fraud_ring_depth_range` | (3, 12) — also applies to decoy cycles |
| `embedding_provider` / `dim` | `fake` / 768 (pure noise) |
| `workers` / `batches` | 1 / 1 (single shard per phase) |
| `output_format` | csv, uncompressed |
| Generation method | Python API (`Config` + `FraudGraphGenerator.run()`); the wrapper did not yet expose depth range at generation time — it does now (`--depth-min/--depth-max`) |

### 3.3 Observed contents (verified on disk during this audit)

| Item | Value |
|---|---:|
| Accounts | 1,000 (`accounts/accounts_0_0.csv`) |
| Normal transactions | 9,000 (`transactions/transactions_0_0.csv`, ~134 MB) |
| Fraud transactions | 189 (`fraud/transactions_fraud.csv`) |
| Decoy transactions | 121 (`transactions/transactions_decoy.csv`) |
| Fraud cases | 30 (`fraud/fraud_cases.csv`) |
| Consolidated transactions | 9,310 |
| Fraud prevalence | 189 / 9,310 ≈ 2.03% of consolidated tx |
| Fraud depth | min 3, max 12, mean 6.3, std 3.25; `sum(depth)` = 189 = fraud tx count |
| Unique accounts in fraud patterns | 180; **8 accounts belong to >1 pattern** (ring overlap) |
| Pattern type | all `cycle` |

Raw files: `accounts/accounts_0_0.csv`, `transactions/transactions_0_0.csv`, `transactions/transactions_decoy.csv`, `fraud/transactions_fraud.csv`, `fraud/fraud_cases.csv`. Transaction schema: `tx_id, src_id, dst_id, amount, timestamp, description, embedding` (768-dim pipe-separated fake vectors). Account schema: `account_id, customer_name, balance, risk_score, creation_date`. Fraud-case schema: `pattern_id, start_acc_id, pattern_type, depth, involved_accounts` (`|`-separated).

### 3.4 Compatibility with pipeline

Fully compatible: `build_processed.py` reads exactly these files, `workers=1`/`batches=1` guarantees the single-shard naming it expects, and counts match `EXPECTED_COUNTS_V3`. E2-scale experiments remain incompatible (hardcoded 1,000/9,000 expectations).

---

## 4. Data Engineering Results

### 4.1 Pipeline structure

- **Generation wrapper** `src/data_generation/generate_dataset.py`: delegates to `gen_fraud_graph.Config`/`FraudGraphGenerator`; flags `--scale --provider --output --workers --batches --format --fraud-rings --hardness --depth-min --depth-max --force --verify`. Refuses to overwrite non-empty output dirs without `--force`; `--verify` runs `verify_fraud_patterns`.
- **Processing** `src/preprocessing/build_processed.py`: reads raw CSVs → volume/schema/required-field checks → duplicate `tx_id` check → cross-source ID overlap check → referential integrity vs accounts → type normalization → adds `is_fraud`/`source_type` → consolidates transactions → writes Parquet + DuckDB. Exposes `validate_processed_outputs()` (row-by-row Parquet↔DuckDB comparison).
- **Processed schema** (`transactions`): `tx_id STRING, src_id STRING, dst_id STRING, amount DOUBLE, timestamp TIMESTAMP, description STRING, is_fraud BOOLEAN, source_type STRING` where `source_type ∈ {normal, fraud, decoy}`; `is_fraud` is True only for `source_type=fraud`.
- **Entities**: `accounts` (1,000), `transactions` (9,310), `fraud_cases` (30, kept separate; `involved_accounts` stays serialized, validated but not expanded).
- **Embeddings excluded** from the processed layer (fake provider = noise).
- **Formats**: Parquet (columnar) + DuckDB (`fraud_analytics.duckdb`), verified consistent.

### 4.2 Quality checks implemented

`tests/test_data_quality.py` (raw layer): counts vs `EXPECTED_COUNTS_V3`, required columns, `account_id`/`tx_id`/`pattern_id` uniqueness, disjoint tx IDs across normal/fraud/decoy, `fraud_tx == sum(depth)`, referential integrity (transactions, `start_acc_id`, `involved_accounts`), depth↔involved_accounts consistency, no repeated accounts within a case, no nulls in critical fields, positive numeric amounts, parseable timestamps, embedding dimensionality = 768.

`tests/test_preprocessing.py`: builds the processed layer twice into temp dirs and asserts deterministic Parquet/DuckDB equality; `validate_processed_outputs()` cross-checks Parquet vs DuckDB.

### 4.3 Artifacts

- `data/processed/{accounts,transactions,fraud_cases}.parquet`, `data/processed/fraud_analytics.duckdb` (rebuilt 2026-12-14 from v3; verified this audit: 1,000 / 9,310 / 30 rows; `sum(depth)`=189; timestamp cohorts 10:00→9,000 normal, 12:00→189 fraud, 13:00→121 decoy).
- Docs: `docs/02_data_engineering.md` (§9.1 documents the v3 build), `docs/01_data_generation.md`, `docs/data_generation.md`.

### 4.4 Known limitations of the DE stage

- `build_processed.py` still hardcodes expected 1,000 accounts / 9,000 normal tx and reads only `*_0_0.csv` shards — incompatible with `scale_factor ≥ 0.001` or `workers > 1`.
- Parquet and DuckDB writes are not atomic.
- Reproducibility verified only within the same dependency versions.

---

## 5. Exploratory and Statistical Analysis

All notebooks below were **re-executed on `generated_v3`** (markdown/results updated; the consolidated Week-3 *report* still quotes v2 figures — treat report numbers as historical where noted).

### 5.1 `notebooks/00_setup/`

- `01_data_generation.ipynb` — provenance/verification of `generated_v3` (Config equivalent, counts).
- `02_data_processing.ipynb` — rebuilds processed layer.
- `03_data_inspection.ipynb` — schema, quality checks, distributions, fraud-pattern evidence on v3.

### 5.2 `notebooks/01_descriptive/` (v3 results)

- **01 EDA** — baseline profile on v3; three amount regimes confirmed; fraud signal denser than v2 but still sparse.
- **02 Temporal inspection** — negative result reconfirmed: `timestamp` has exactly 3 unique values (hour marks), perfectly collinear with class; all temporal analyses invalid.
- **03 Account activity profile** — per-account metrics; activity counts remain near-homogeneous (uniform random edge sampling); skew lives in amounts.
- **04 Account segment comparison (v3)** — segments: `normal_only` 744, `fraud_only` 153, `decoy_only` 76, `fraud_and_decoy` 27 (overlap much larger than v2's single dual account, due to 30 rings + overlap). Key findings: median `amount_total` ~5.0K normal vs ~5.3K fraud / ~5.7K decoy (close; separation only in upper tail, Q3 ~8.2K vs ~19.4K/~23.3K); per-transaction typical amounts indistinguishable across segments (~264–295); counterparty structure shows no segment separation; net flows balanced.
- **05 Fraud pattern consistency (v3)** — perfect bijection: all expected cycle edges (incl. closing edges) match exactly one fraud tx; 189 edges ↔ 189 fraud tx ↔ `sum(depth)`; no declared FK — correspondence inferred by endpoint matching.

### 5.3 `notebooks/02_diagnostic/01_correlation_association.ipynb` (executed on v3)

Hand-implemented statistics (no scipy): Pearson, Spearman, permutation p-values (B=5,000), bootstrap IC95 (B=2,000), point-biserial, Mann-Whitney U, Cramér's V with χ² via incomplete gamma, Kruskal-Wallis. v3 results (§8 of notebook):

- **Account level**: `risk_score` and `balance` are clean negative controls (IC95 include 0). `amount_mean × fraud_involved` r=0.74 / ρ=0.60 — real but **mechanical/circular** (account mean inherits its fraud tx amounts). Volume/connectivity associations weak but significant: `n_unique_counterparties_total` r=0.190 [0.128, 0.255], `n_tx_sent` r=0.123, `n_tx_received` r=0.158, `n_patterns × n_tx_sent` r=0.137. `share_top_counterparty_out` weakly negative (r=−0.090). Kruskal-Wallis: `amount_mean` H=574 p≈0 (trivial), counterparties H=52.1 p≈0, `n_tx_sent` H=28.6 p≈0; balance/risk_score/top-share n.s.
- **Transaction level**: `amount` separates injected classes from normal **perfectly** (normal [10.07, 499.95]; fraud [7,514, 12,442]; decoy [7,525, 12,401]; AUC=1.000 vs normal) but **fraud vs decoy indistinguishable** (AUC=0.513, p=0.69).
- **Leakage**: `timestamp × source_type` Cramér's V = 1.000; `description × source_type` V = 1.000 (26 descriptions, each exclusive to one class).
- **Intra-pattern dependence**: std of `amount` within pattern ≈ 91.3% of pooled → amounts not homogeneous per pattern; dependence is structural (cycles), not amount-based. Sensitivity excluding shared accounts: |Δr| ≤ 0.001.

### 5.4 Historical results (v2, superseded but documented)

`reports/week_03_descriptive_analytics.md` and `reports/week_04_jornada_01_association_analysis.md` document the same analyses on `generated_v2` (10 rings, depth 4–7): segments 921/55/23/1; amount_mean×fraud r=0.81; AUC fraud-vs-normal 1.0, fraud-vs-decoy 0.464; same V=1 leakages. Useful only as a baseline for comparing dataset variants.

---

## 6. Dataset Quality and Leakage Assessment (v3, re-verified)

| Check | Status on `generated_v3` |
|---|---|
| Referential integrity | Pass — all `src_id`/`dst_id`/`involved_accounts` resolve; verified by tests + notebooks |
| Identifier uniqueness | Pass — `account_id`, `tx_id` unique; tx IDs disjoint across the three sources |
| Nulls / dtypes | Pass — 0 nulls in critical fields; timestamps parseable |
| Class consistency | Pass — `is_fraud == (source_type == "fraud")`; decoys labeled `is_fraud=False` |
| Pattern validation | Pass — `fraud_tx == sum(depth)` = 189; edge↔tx bijection exact |
| Depth distribution | 30 cases, depth 3–12 (mean 6.3) — heterogeneous as designed |
| Graph diversity / overlap | 180 unique involved accounts; 8 accounts in >1 pattern (`ring_overlap=0.25`); 27 accounts shared between fraud and decoy segments |
| Class balance | Fraud 2.03% of consolidated tx; decoys 121 (hard negatives, ~64% of fraud count) |
| Pipeline compatibility | Full (see §3.4) |

**Leakage sources — all confirmed still present in v3:**

1. **Timestamps**: exactly 3 values — `2024-01-01T10:00` (normal), `12:00` (fraud), `13:00` (decoy). Hardcoded in generator (`generator.py:199`, `typologies.py:180,272`). Not configurable. → `timestamp` and any time-derived feature are class labels in disguise.
2. **Descriptions**: 3 disjoint catalogs (10 normal / 8 fraud / 8 decoy = 26 unique); intersection empty. Hardcoded module constants. → `description` is a perfect class label.
3. **Amounts**: normal ~U(10,500); fraud/decoy jittered around sentinel 9,999 (±25% at medium) → bands [~7.5K, ~12.4K], disjoint from normal. AUC=1.0 vs normal; fraud vs decoy AUC≈0.51.
4. **Account-level circularity**: any per-account aggregate of `amount`/tx-count inherits the injected edges — associations with `fraud_involved` are partly mechanical.
5. **Structural**: decoy accounts use consecutive IDs (`acc_{start+d}` per `typologies.py`); fraud rings sit on uniformly random accounts unrelated to prior activity; normal graph is Erdős-like homogeneous.
6. **Within-pattern dependence**: the 189 fraud tx are only 30 independent cycles — effective sample size ~30 for pattern-level inference; pooled p-values are optimistic.

**What is clean**: `balance`, `risk_score`, `customer_name`, `creation_date` carry no class signal (verified negative controls). The graph topology itself (`src_id`/`dst_id` edge arrangement) is the only non-leaky discriminative channel.

---

## 7. Feature Engineering Status

**Not implemented.** Evidence:

- `data/features/` empty; `src/features/` empty; no feature notebooks.
- Per-account activity metrics exist **only as duplicated notebook code** (~80 lines ×3: NB 03, 04, and diagnostic NB 01) — explicitly flagged as a refactor candidate requiring user decision.
- No persisted feature store, no feature-selection strategy, no train/validation split design.

De facto features computed ad hoc in notebooks: per-account tx counts (sent/received/total), amount stats (sum/mean/median/min/max, log10 total), unique counterparties, top-counterparty share, net flow, `n_patterns`; plus segment flags derived from labels (must stay out of predictors).

## 8. Machine Learning Status

**Not started.** `notebooks/04_predictive/` through `08_graph_ml/` are empty; `src/models/` empty; no model, metric, or experiment results exist. The generator ships an `evaluate.py` harness upstream but it has not been used here.

---

## 9. Technical Decisions and Lessons Learned

- **Canonical dataset = `generated_v3` E5 combo**: combines the two best experiment settings (E3: 30 rings; E4: depth 3–12) at `hardness=medium`. `generated_v1`/`generated_v2` retained as historical references; `generated_v3_e1..e4` experiment dirs were superseded/renamed.
- **Dataset selection cannot remove leakages**: timestamp/description/amount separations are hardcoded in `gen-fraud-graph 0.1.0`; only post-processing or generator modification could fix them (out of scope; generator must not be modified).
- **Decoys are the intended hard negatives**: they share the fraud amount band and cycle topology; any useful model must separate fraud from decoy, not just from normal.
- **Validation must be group-aware**: pattern members share edges; random row splits leak. Future ML needs splitting by pattern/account groups (no temporal split possible — timestamps are degenerate).
- **Labels define segments, never features**: `is_fraud`/`source_type` used only for segmentation/diagnostics.
- **No scipy**: all inferential statistics hand-rolled; reproducible via fixed `RNG` seed (20261214) in notebooks.
- **Generator has no seed**: fraud rings/decoys/fake embeddings vary run to run; counts like 189 fraud tx are run-specific (`sum(depth)`); tests encode only deterministic counts.
- **Architecture conventions**: raw → processed → features layering; Parquet+DuckDB dual persistence; tests validate raw quality and processing determinism; notebooks committed stripped via `nbstripout`.

## 10. Known Limitations and Open Issues

1. `timestamp`, `description`, `amount` are perfect/semi-perfect class proxies — any model using them measures the generator, not fraud. Decision needed: exclude them, or keep with explicit leakage documentation.
2. Fraud-vs-decoy separation is essentially impossible on tabular features (AUC≈0.51 on amount; decoys mimic cycle structure) — evaluation must report fraud-vs-decoy metrics, not just fraud-vs-rest.
3. Effective fraud sample = 30 cycles / 180 accounts — small; avoid over-interpreting account-level associations.
4. Decoy accounts have consecutive IDs — trivially detectable by ID range; document if used.
5. `build_processed.py` scale/shard assumptions block larger-scale datasets.
6. Activity-metric code duplicated across 3 notebooks — extraction to `src/features/` pending user decision.
7. `reports/week_03_descriptive_analytics.md` still reports v2 numbers (notebooks themselves are on v3) — consolidated report not yet re-issued for v3.
8. `reports/synthetic_data_generator_parameter_audit.md` was untracked at plan time; current `git status` is clean, so it has since been committed.
9. `involved_accounts`↔transactions link is inferred (endpoint matching), not schema-enforced.
10. `figures/` empty; no exported chart artifacts.

## 11. Recommended Next Steps

Ordered by dependency and project goals:

1. **Graph analytics stage (`notebooks/03_graph_analytics/`)** — the declared fraud signature is cycle topology; this is the natural next jornada. Build the directed graph from `transactions`, detect/characterize cycles, and quantify how separable fraud cycles are from decoy cycles and from random normal subgraphs. Reuse `fraud_cases` only for validation, never as a feature.
2. **Decide the feature contract** — which columns are admissible (`src_id/dst_id/amount?`, account attrs) given the confirmed leakages; persist chosen features under `data/features/` and extract the duplicated activity-metric code into `src/features/`.
3. **Feature engineering + grouped validation design** — define pattern/account-group splits before any model; specify fraud-vs-decoy as an explicit evaluation slice.
4. **Predictive stage (`04_predictive/`)** — baseline models (logistic/GBM on clean features; cycle/topology features; optionally the generator's `evaluate.py` harness), reported with prevalence-aware metrics and fraud-vs-decoy breakdown.
5. **Housekeeping (optional, user decision)**: re-issue the Week-3 consolidated report with v3 numbers; commit/push pending work; populate `figures/` if chart export is wanted.

Do **not** repeat: dataset comparison (done, `reports/dataset_comparison/`), generator parameter audit (done), generation experiments E1–E5 (done — v3 selected), DE pipeline (done, tested).

## 12. Artifact Index

| Path | Content |
|---|---|
| `README.md` | Repo overview, canonical dataset declaration, pipeline commands |
| `data/raw/generated_v3/` | Canonical raw dataset (E5 combo) |
| `reports/generated_v3_e5_combo_generation.json` | v3 provenance: config, seed, verification |
| `reports/generated_v3_experiment_plan.md` | E1–E4 experimental design (historical context) |
| `reports/synthetic_data_generator_parameter_audit.md` | Generator parameter audit; documents hardcoded leakages |
| `reports/dataset_comparison/` | Scorecard + recommendation across v1/v2/e1–e4 |
| `reports/week_03_descriptive_analytics.md` | Week-3 consolidated report (**v2 figures**; notebooks now on v3) |
| `reports/week_04_jornada_01_association_analysis.md` | Week-4 report (**v2 figures**; notebook §8 has v3 synthesis) |
| `docs/01_data_generation.md`, `docs/data_generation.md` | Generator architecture/config (v1 baseline + v3 note) |
| `docs/02_data_engineering.md` | Processing pipeline, schemas, quality checks (§9.1 = v3) |
| `docs/reconstruction/` | Week 1–2 recovery assessment/report |
| `src/data_generation/generate_dataset.py` | Generation wrapper (supports depth range, force, verify) |
| `src/preprocessing/build_processed.py` | Raw→processed pipeline + `validate_processed_outputs()` |
| `tests/test_data_quality.py` | Raw-layer checks, `EXPECTED_COUNTS_V3` |
| `tests/test_preprocessing.py` | Processing determinism/consistency tests |
| `notebooks/00_setup/{01,02,03}_*.ipynb` | Generation provenance, processing, inspection (v3) |
| `notebooks/01_descriptive/01–05_*.ipynb` | EDA, temporal, activity, segments, pattern consistency (v3) |
| `notebooks/02_diagnostic/01_correlation_association.ipynb` | Association analysis with §8 v3 synthesis |
| `notebooks/03_graph_analytics/` … `08_graph_ml/` | Empty — future stages |
| `~/Workspace/reference-gen-fraud-graph` | Generator source @ `8665b9e` (v0.1.0), read-only reference |

---

*End of handover report. All quantitative claims above are either (a) verified directly against `data/raw/generated_v3` and `data/processed/` during this audit, (b) taken from executed notebook outputs/reports marked as v3, or (c) explicitly labeled historical (v2) or code-level (generator source). Nothing was regenerated or modified.*
