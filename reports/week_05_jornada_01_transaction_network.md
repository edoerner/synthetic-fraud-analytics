# Week 5 — Jornada 1: Transaction Network Construction

**Date:** 2026-12-21 · **Notebook:** `notebooks/03_graph_analytics/01_transaction_network_analysis.ipynb`

## 1. Executive summary

The transaction network was built as a `networkx.MultiDiGraph` from the
processed layer (`data/processed/`): **1,000 account nodes** and
**9,310 directed, attributed, keyed edges** — one edge per transaction,
parallel edges preserved. All ten validation checks passed and the
notebook executes cleanly end-to-end.

## 2. Objectives

- Represent accounts as nodes and individual transactions as directed
  edges (`src_id -> dst_id`).
- Preserve every transaction with its attributes and `tx_id` traceability.
- Keep parallel transactions between the same account pair as separate
  edges.
- Validate the construction explicitly and describe the basic topology.
- Document leakage risks. Out of scope: centralities, communities,
  paths/cycles, Graph ML, predictive features.

## 3. Activities performed

1. Inspected existing notebook conventions (`find_project_root`,
   `PROCESSED_DIR`, English markdown narrative, `display()` summaries).
2. Added `networkx==3.7` to `requirements.txt` and installed it into
   `.venv` (previously absent).
3. Created and executed
   `notebooks/03_graph_analytics/01_transaction_network_analysis.ipynb`
   with ten sections: context, graph theory, NetworkX types, data
   inspection, design, construction, validation, basic description,
   limitations, conclusions.
4. Verified all validations pass and visualizations render.
5. Executed the existing test suite (`pytest -q`): no regressions.

## 4. Technical concepts covered

Graph `G = (V, E)`; directed vs. undirected graphs (why `A -> B` ≠
`B -> A` for money flow); weighted vs. unweighted; simple graphs vs.
multigraphs; degree / in-degree / out-degree; neighborhoods; the
distinction between a single transaction amount, the aggregated amount
between two accounts, and the transaction count per pair; NetworkX
`Graph` / `DiGraph` / `MultiGraph` / `MultiDiGraph` and keyed parallel
edges.

## 5. Design decisions (as approved)

| Element | Decision |
|---|---|
| Graph type | `nx.MultiDiGraph` |
| Node id | `account_id` (all 1,000 accounts, including any without transactions) |
| Node attributes | `balance`, `risk_score` only (`customer_name` redundant, `creation_date` constant) |
| Edge | one per transaction row; direction `src_id -> dst_id` |
| Edge key | `tx_id` |
| Edge attributes | `tx_id`, `amount`, `timestamp`, `description`, `is_fraud`, `source_type` |
| `fraud_cases` | auxiliary table only — not nodes/edges |
| `embedding` | excluded (raw-only, 768 dims; already dropped by processed layer) |

## 6. Dependencies added

| Package | Version | Notes |
|---|---|---|
| `networkx` | 3.7 | Added to `requirements.txt`; installed via `.venv/bin/pip install networkx`. No other dependencies changed. |

Environment otherwise unchanged; `pytest` suite still passes.

## 7. Files created / modified

- `requirements.txt` — added `networkx==3.7`.
- `notebooks/03_graph_analytics/01_transaction_network_analysis.ipynb` — **created** (executed in place; outputs present in the working file and will be stripped by the `nbstripout` clean filter on commit, per repo convention).
- `reports/week_05_jornada_01_transaction_network.md` — **created** (this file).

No source datasets or pipeline code were modified. No commits or pushes
were made.

## 8. Network characteristics (observed at execution)

| Metric | Value |
|---|---:|
| Nodes | 1,000 |
| Edges | 9,310 |
| Isolated nodes | 0 |
| Directed pairs `(src,dst)` | 9,249 |
| Pairs with parallel edges (>1 tx) | 61 (all exactly 2 tx) |
| Max transactions on one directed pair | 2 |
| Reciprocal unordered pairs (observed in prior inspection) | 40 |

Edge provenance: `normal` 9,000 · `fraud` 189 · `decoy` 121.

Degree summary (edge-counting semantics of `MultiDiGraph`):

| Metric | mean | std | min | 50% | max |
|---|---:|---:|---:|---:|---:|
| in_degree | 9.31 | 2.93 | 2 | 9 | 20 |
| out_degree | 9.31 | 3.01 | 1 | 9 | 19 |
| total_degree | 18.62 | 4.33 | 8 | 18 | 35 |
| distinct counterparties | 18.42 | 4.28 | 8 | 18 | 35 |

All values match the prior inspection (9,249 pairs, 61 parallel pairs,
max 2, no self-loops, no orphans, no duplicates).

## 9. Validation results

All ten checks **passed** (each required item maps to exactly one
check; the per-edge audit in checks 4–6 iterates all 9,310 edges
against their source rows):

| # | Check | Result |
|---|---|---|
| 1 | Node count == unique accounts | 1,000 vs 1,000 |
| 2 | Edge count == transaction rows | 9,310 vs 9,310 |
| 3 | All `src_id`/`dst_id` are graph nodes | missing src: 0, dst: 0 |
| 4 | Edge direction matches `src_id -> dst_id` | all 9,310 verified |
| 5 | Every edge keyed by `tx_id` | 9,310 unique keys |
| 6 | Edge attributes match source records | all verified |
| 7 | Parallel pairs preserved | 61 vs 61 |
| 8 | No silent deduplication | 9,310 edges = 9,310 unique `tx_id` |
| 9 | Isolated nodes reported | 0 |
| 10 | Reproducible rebuild | identical signature: nodes, edges, keys **and attributes** |

## 10. Main descriptive statistics

- Transactions per directed pair: 9,188 pairs with 1 tx, 61 with 2.
- Every account appears as both source and destination (from inspection;
  consistent with zero isolated nodes and min in/out-degree >= 1).
- `timestamp` has exactly 3 distinct values, one per `source_type`.

## 11. Visualizations generated

1. Degree distributions (in / out / total) — histograms over all
   accounts.
2. Transactions-per-directed-pair bar chart.
3. Ego network (radius 1) of `acc_260`, the max-degree node (degree 35;
   20 nodes / 20 edges) — explicitly labeled as an illustrative
   subgraph, not the full network.

## 12. Problems found and solutions

- `networkx` was not installed → added `networkx==3.7` to
  `requirements.txt` and installed in `.venv` only.
- Notebook iteration bugs fixed during development (not data issues):
  `set_index("tx_id")` dropped the `tx_id` column needed for attribute
  comparison → `drop=False`; parallel-pair counting iterated
  `graph.edges()` which yields one entry per edge key → deduplicated
  with `set(graph.edges())`.
- Post-QA corrections: the reproducibility signature was extended to
  include edge attribute values, and the src/dst referential checks were
  merged so the emitted table contains exactly the ten declared checks.

## 13. Risks and limitations

- Synthetic data at small scale; no real-world extrapolation.
- `timestamp` is degenerate (3 values, perfectly correlated with
  `source_type`) — descriptive attribute only, never a feature.
- `description` uses source-specific vocabularies (label proxy);
  `is_fraud`/`source_type` are labels; `risk_score` needs temporal
  justification; `fraud_cases` is post-hoc and tx→case attribution is
  unresolved; embeddings excluded by design.
- Degree counts edges, not distinct counterparties.

## 14. Execution time

Notebook kernel execution ≈ **1.4 s** end-to-end (kernel timestamps
23:14:58.99 → 23:15:00.42 UTC), plus interpreter/kernel startup.
`pytest -q` completed in seconds with no regressions.

## 15. Objective compliance

All jornada-1 requirements met: graph built per approved design,
validated, documented; scope restrictions respected (no centrality,
communities, paths, cycles, Graph ML, features or models implemented).

## 16. Technical context for Jornada 2

- The graph object is reproducible via `build_transaction_graph(accounts,
  transactions)`; edge keys are `tx_id` and attributes are directly
  comparable to `transactions.parquet` rows.
- `graph.in_degree`/`out_degree`/`degree` are edge-counting; use
  `len(set(G[u]) | set(G.pred[u]))` for distinct counterparties.
- The reproducibility check compares a full edge signature including
  attribute values; `build_transaction_graph(accounts, transactions)` is
  deterministic and safe to rebuild per session.
- `fraud_cases.parquet` remains available for case-level analysis; the
  30 fraud patterns are `cycle` type — relevant when cycle/path
  algorithms arrive.
- `networkx==3.7` is now a declared dependency; keep it pinned.
- For larger visualizations or exports, `data/processed/` remains the
  canonical input; the graph itself is rebuilt in-memory per session.
