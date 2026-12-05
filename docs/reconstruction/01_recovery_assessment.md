# 01 — Recovery assessment

Diagnostic performed on 2026-12-05 after the loss of the project files.

## Initial state found

- `~/Workspace/synthetic-fraud-analytics` existed but was **completely
  empty**: no files, no `.git` directory, no `.venv`, no `data/`.
- No git repository, remote, stash, or branch was recoverable — the entire
  working tree including version-control metadata had been deleted.
- The Jupyter kernel registration
  (`~/Library/Jupyter/kernels/synthetic-fraud-analytics/kernel.json`)
  survived and confirmed the original environment used
  `.venv/bin/python` inside the project with display name
  "Python (Synthetic Financial Fraud Analytics)".
- The reference clone `~/Workspace/reference-gen-fraud-graph` was also
  deleted.

## Recovery sources used

1. **Devin Desktop local file history**
   (`~/Library/Application Support/Devin/User/History/`) — contained
   timestamped snapshots of 10 project files, including multiple versions
   of each. The latest snapshot of each file was restored; earlier
   versions were preserved under `_versions/` during extraction for
   comparison.
2. **Re-clone of the reference generator** —
   `SantanderAI/gen-fraud-graph` cloned to
   `~/Workspace/reference-gen-fraud-graph`; HEAD is commit `8665b9e`,
   which is also tag `v0.1.0`, matching the documented version.
3. **Re-execution of the documented commands** — data generation and the
   preprocessing pipeline were re-run using the recovered scripts and the
  documented `generated_v1` configuration.

## Files recovered (latest snapshot restored)

| Path | Versions in history | Notes |
|---|---|---|
| `README.md` | 3 | Restored; documentation section extended |
| `docs/01_data_generation.md` | 3 | Run report for `generated_v1` |
| `docs/02_data_engineering.md` | 3 | Pipeline documentation |
| `src/preprocessing/build_processed.py` | 8 | Latest version restored verbatim |
| `tests/test_data_quality.py` | 2 | Latest version restored verbatim |
| `notebooks/00_setup/00_environment_validation.ipynb` | 6 | Restored |
| `notebooks/00_setup/01_data_generation.ipynb` | 4 | Restored |
| `notebooks/00_setup/01_data_inspection.ipynb` | 2 | Restored |
| `notebooks/00_setup/02_data_processing.ipynb` | 2 | Restored |
| `notebooks/00_setup/03_data_inspection.ipynb` | 3 | Restored (contains execution outputs) |

Earlier snapshots were diffed where useful; the latest versions were
consistent with the final documented state (e.g. `build_processed.py`
already derives the fraud-transaction expectation from
`sum(fraud_cases.depth)`).

## Files lost and reconstructed

| Path | Basis for reconstruction |
|---|---|
| `src/data_generation/generate_dataset.py` | Contract recovered from `notebooks/00_setup/01_data_generation.ipynb` (flags `--output`, `--force`, `--verify`; `Config` + `FraudGraphGenerator` API) and `docs/01_data_generation.md` |
| `tests/test_preprocessing.py` | Behavior described in `docs/02_data_engineering.md` §5/§8 and README |
| `requirements.txt` | Versions recorded in `docs/01_data_generation.md` §3; verified installable |
| `.gitignore`, `.python-version` | README layout section (`.python-version` = 3.12.13; data dirs git-ignored) |
| `LICENSE` | **Not verifiable** — MIT license created as a placeholder; original license unknown |
| `data/raw/generated_v1/*` | Regenerated with the documented command (see below) |
| `data/processed/*` | Rebuilt by running `build_processed.py` |
| Git history | **Not recoverable** — repository re-initialized on `main` |

## Data regeneration notes

The original `generated_v1` CSVs are unrecoverable (git-ignored,
regenerable). A new run was executed with the identical documented
configuration:

```bash
python src/data_generation/generate_dataset.py --verify
# equivalent to: gen-fraud-graph --scale 0.0001 --provider fake \
#   --output data/raw/generated_v1 --workers 1 --format csv --hardness low
```

Observed this run: 1,000 accounts, 9,000 normal transactions, 10 fraud
cases, **57** fraud transactions (`sum(depth)`; run-specific — 58 and 61
were observed previously). `verify_fraud_patterns` reported
"All fraud patterns verified successfully." This is expected behavior:
fraud ring depths and embeddings are unseeded in v0.1.0 (documented in
`docs/01_data_generation.md` §8.7).

## Elements that could not be verified

- Original git history, commit messages, and remote URL.
- Original `LICENSE` terms.
- Whether auxiliary files existed that never appeared in Devin history
  (e.g. `conftest.py`, `src/**/__init__.py`, CI configuration, extra
  scripts). None are referenced by the recovered files.
- Exact contents of `generated_v1` CSVs (regenerated; counts match the
  stable baseline, fraud-transaction count differs as documented).
- `data/features/` was empty/reserved; nothing to recover.

## Reconstruction decisions

- Restored files were copied verbatim; only `README.md` received a
  documentation-index update.
- `generate_dataset.py` and `test_preprocessing.py` were rewritten to the
  documented contracts, not invented functionality.
- Python 3.12.13 (via pyenv) was used for `.venv`, matching
  `.python-version` and the recorded environment.
- `gen-fraud-graph` was re-cloned outside the project at the documented
  path and installed editable, matching the original setup.
- No cloud services, no Week-3+ content, no ML models were introduced.

## Risks and limitations

- The new git repository has a single reconstruction commit; earlier
  history is permanently lost.
- `LICENSE` is a placeholder pending confirmation of the original terms.
- The regenerated dataset differs from the lost one in fraud topology,
  fraud-transaction count (57 vs 58/61), and embedding values — an
  inherent, documented property of the generator.
