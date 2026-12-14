# Week 3 — Descriptive Analytics: Consolidated Report

**Project:** 2026 Data Science Starter Kit — Fraud Analytics
**Synthetic Financial Fraud Analytics**

> **Dataset note.** This report documents the analysis run on
> `generated_v2` (`hardness=medium`, 10 rings). The **canonical**
> dataset is now `generated_v3` — the E5 combination
> (`hardness=medium`, `num_fraud_rings=30`,
> `fraud_ring_depth_range=(3,12)`): 1,000 accounts / 9,000 normal /
> 189 fraud tx / 121 decoy tx / 30 fraud cases. See
> `reports/generated_v3_e5_combo_generation.json` and
> `notebooks/00_setup/03_data_inspection.ipynb` for current validation.

---

## 1. Objectives and scope

### Objectives

Week 3 (Descriptive Analytics) set out to build the first descriptive
profile of the processed synthetic datasets: volumes, variable types,
missing values, cardinalities, distributions, extreme values,
asymmetry, class comparisons, per-account activity metrics, segment
comparisons, and structural validation of the injected fraud patterns.

### Dataset

Processed layer in `data/processed/`, generated with
`SantanderAI/gen-fraud-graph` (`--scale 0.0001`, `--hardness medium`).
**Source verified**: `docs/02_data_engineering.md` §9.1 documents the
`generated_v2` (`--hardness medium`) → processed pipeline, and the
Parquet contents were checked empirically against
`data/raw/generated_v2` — all 82 fraud+decoy transactions match the raw
CSVs exactly on `tx_id`, endpoints and amounts, all 1,000 accounts
match on `account_id`/`balance`, and the 9,082-row total is only
reproducible from v2 (v1 lacks the decoy file and has only 54 fraud
transactions).

| Entity | File | Records |
|---|---|---:|
| Accounts | `accounts.parquet` | 1,000 |
| Transactions | `transactions.parquet` | 9,082 (9,000 normal + 58 fraud + 24 decoy) |
| Fraud cases | `fraud_cases.parquet` | 10 cycle patterns |

### Scope

All work is **descriptive**: counts, distributions, aggregations and
consistency checks. No hypothesis tests, no models, no causal claims,
no operational recommendations. The data are synthetic; nothing here is
evidence about real-world fraud behavior.

---

## 2. Inventory of analyses

| # | Notebook | Purpose | Result |
|---|---|---|---|
| 1 | `01_descriptive_statistics_eda.ipynb` | Full EDA: dtypes, missing values, descriptive stats, distributions, extremes, class comparisons | Baseline profile established; three amount regimes identified (normal ~10–500, jittered fraud/decoy ~7.5K–12.4K); residual generator leaks documented |
| 2 | `02_temporal_window_inspection.ipynb` | Feasibility inspection of temporal analysis | **Negative result**: `timestamp` has only 3 unique hour-mark values (10:00/12:00/13:00), perfectly collinear with `source_type`/`is_fraud`. All inter-event, seasonality and timing-contrast analyses are invalid |
| 3 | `03_account_activity_profile.ipynb` | Per-account activity metrics from `src_id`/`dst_id`/`amount` only | 1,000-row metric table (16 columns); all 12 consistency checks passed; transaction counts relatively homogeneous while transaction amounts are asymmetric, and counterparty repetition near zero |
| 4 | `04_account_segment_comparison.ipynb` | Descriptive comparison of activity metrics across fraud/decoy/normal segments | Segments built and validated (921/55/23/1); aggregate amount-related characteristics (totals sent/received) are similar between fraud and decoy accounts — this does not imply structural equivalence of their patterns |
| 5 | `05_fraud_pattern_consistency.ipynb` | Structural validation of `fraud_cases` vs. `transactions` | **Perfect consistency**: all 58 expected cycle edges match exactly one fraud transaction each; 12/12 global checks passed; 2 accounts shared between patterns (`ring_overlap`) |

---

## 3. Main findings

### General statistics

- Referential integrity is perfect: every `src_id`/`dst_id` resolves to
  an `account_id`; no self-loops; no missing values in key fields.
- `accounts.creation_date` is constant (`2023-01-01`) for all 1,000
  accounts; `customer_name` is a sequential index — neither carries
  analytical information.
- `fraud_cases.depth` always equals the parsed length of
  `involved_accounts`, and `start_acc_id` is always the first element.

### Temporal limitations

- `transactions.timestamp` is `datetime64[us]` in name only: 3 unique
  values on exact hour marks, zero sub-hour precision, 9,079 of 9,082
  values duplicated.
- The timestamps are **hardcoded literals** in the generator
  (`generator.py`, `typologies.py` of `gen-fraud-graph 0.1.0`), one per
  generation phase; `--hardness` does not affect them.
- Consequence: no chronology, no inter-event times, no seasonality,
  and any fraud-vs-legitimate "timing" contrast is circular.

### Per-account activity distribution

- Every account participates in 7–33 transactions (`n_tx_total`:
  median 18, mean 18.16); **zero accounts are inactive**.
- Sent and received activity are nearly symmetric per account (mean
  9.08 each direction).
- Counterparties almost never repeat: mean unique counterparties
  (18.08) ≈ mean transaction count (18.16); median top-counterparty
  share ≈ 0.11.
- Concentration at the count level is mild: top 10% of accounts hold
  14.3% of participations, top 50% hold 59.1% — close to uniform.
- The skew lives in **amounts**, not counts: `amount_total` ranges to
  ~47.7K vs. a ~4.6K median.

### Segment differences

- Segments: `normal_only` 921, `fraud_only` 55, `decoy_only` 23,
  `fraud_and_decoy` 1 (`acc_301`).
- Median `amount_sent_total`: ~2.2K (normal) vs. ~12.0K (fraud) vs.
  ~12.2K (decoy) — fraud and decoy are statistically
  indistinguishable on this dimension **by generator design**.
- Median per-transaction amount differs only modestly (~255 vs.
  ~285–300): elevated totals come from a few injected high-value
  transactions.
- Counts, counterparty diversity and top-counterparty share overlap
  heavily across segments; net flows are balanced near zero
  everywhere, consistent with cycle topology.

### Structural coherence of patterns

- 10 patterns, all `cycle` type, depths 4–7; 56 unique accounts.
- Every expected edge (58 total, including closing edges) matches
  exactly one fraud transaction; every fraud transaction maps to
  exactly one expected edge. Bijection verified both directions.
- `acc_997` and `acc_700` each appear in two patterns — the
  `ring_overlap=0.25` of the `medium` hardness preset made visible.

---

## 4. Dataset limitations

1. **Discrete, label-collinear timestamps**: 3 hour-mark cohorts that
   encode `source_type`; no continuous observation window exists.
2. **No reliable transaction chronology**: rows have no intra-cohort
   ordering; `involved_accounts` sequence is generation order.
3. **Injected high amounts**: fraud and decoy amounts (~7.5K–12.4K) are
   an intentional generator property, so amount-based group
   differences are partially tautological.
4. **Uniform-random edge sampling**: near-constant per-account activity
   and near-zero counterparty repetition are properties of the
   sampling process, not emergent behavior.
5. **Synthetic patterns and shared cycles**: fraud accounts are 10
   injected rings, not a fraud population; rings overlap by design.
6. **Inferred `fraud_cases`↔`transactions` link**: no declared foreign
   key; the correspondence was verified by endpoint matching — exact
   here, but not schema-guaranteed.
7. **Constant `creation_date`, index-like `customer_name`, synthetic
   `risk_score`**: account attributes carry no usable signal.
8. **Small labeled populations**: 56 fraud-involved accounts, 24
   decoy accounts, 1 dual-segment account — segment statistics are not
   robust evidence.

---

## 5. Methodological learnings

- **Variable dtype ≠ information content.** A `datetime64` column can
  carry only 3 distinct cohort labels; feasibility checks must precede
  analysis design.
- **Aggregate metrics miss relational structure.** Per-account counts
  and amounts cannot see closed directed cycles; the fraud signature
  lives in the edge arrangement, which required the `fraud_cases`
  cross-check to surface.
- **Descriptive separation ≠ predictive capacity.** Fraud and decoy
  segments show similar aggregate amount-related characteristics —
  a margin manufactured by the generator that the decoys are
  explicitly designed to share.
  A margin that cannot distinguish fraud from its own hard negatives
  demonstrates nothing deployable.
- **Generator self-consistency ≠ detector validity.** Perfect
  `fraud_cases`↔`transactions` coherence proves the bookkeeping is
  correct; it says nothing about whether any method could *find* these
  patterns without labels.
- **Segmentation indicators must stay out of metric construction.**
  Keeping `is_fraud`/`source_type` strictly in the labeling step
  preserves interpretability of what was measured.

---

## 6. Open questions (for later stages, unanswered here)

- Can cycle/ring structure be detected from `src_id`/`dst_id` topology
  alone, without `fraud_cases` labels or amounts?
- Do the 24 decoy cycles share measurable structural traits with the
  10 fraud cycles (depth, overlap, counterparty reuse) that would make
  them confusable even for topology-based methods?
- Is `risk_score` correlated with the injected patterns, and does it
  encode anything the graph does not?
- How would results change under a different `--hardness` preset or
  scale, and which findings are robust to regeneration?
- Would a temporally-aware regeneration (patched generator) change any
  descriptive conclusion, or only enable new ones?

---

## 7. Project status

### Notebooks created this week

| Notebook | Status |
|---|---|
| `notebooks/01_descriptive/01_descriptive_statistics_eda.ipynb` | Validated baseline (Day 1) |
| `notebooks/01_descriptive/02_temporal_window_inspection.ipynb` | Executed; negative-result inspection |
| `notebooks/01_descriptive/03_account_activity_profile.ipynb` | Executed; all checks passed |
| `notebooks/01_descriptive/04_account_segment_comparison.ipynb` | Executed; all checks passed |
| `notebooks/01_descriptive/05_fraud_pattern_consistency.ipynb` | Executed; all checks passed |

### Validations performed

- Key uniqueness, referential integrity, no self-loops, no nulls.
- Metric aggregation reconciliation (sums match transaction totals
  exactly; participation = 2 × transactions).
- Segment mutual exclusivity, exhaustiveness, and exact match with
  `fraud_cases` account set.
- Edge-level bijection between `fraud_cases` patterns and fraud
  transactions (58/58 both directions, zero ambiguity).

### Files modified / created

- Created: `reports/week_03_descriptive_analytics.md` (this report).
- Notebooks 02–05 created and executed earlier in the week; notebook
  01 untouched as validated evidence.
- No data files modified; no dependencies added.

### Git state

All Week 3 notebooks and this report are currently **untracked**
(`git status` shows `??` entries). Notebooks 01–03 predate this report
cycle; committing and versioning decisions are pending user direction.

### Pending documentation / versioning

- Decide whether to commit the five notebooks and this report.
- Consider recording the generator's hardcoded-timestamp limitation in
  `docs/` if regeneration is ever planned.
- `figures/` remains empty; no exported chart artifacts were produced
  (all figures live inline in notebooks). `reports/` contains only this
  consolidated report.

---

*End of Week 3 report. All statements above are traceable to the five
referenced notebooks; observed results, interpretations and limitations
are labeled as such throughout.*
