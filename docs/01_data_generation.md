# Initial synthetic dataset generation

> **Dataset versions.** This document records the original `generated_v1`
> run (`hardness=low`). The **canonical** dataset for the project is now
> `generated_v3` — the E5 combination (`hardness=medium`,
> `num_fraud_rings=30`, `fraud_ring_depth_range=(3,12)`), documented in
> `reports/generated_v3_e5_combo_generation.json` and
> `reports/generated_v3_experiment_plan.md`. `generated_v2` is also kept
> as a historical reference. Sections below describe the v1 baseline;
> where counts differ for v3, the canonical values are
> 1,000 accounts / 9,000 normal / 30 fraud cases / 189 fraud tx /
> 121 decoy tx (9,310 consolidated transactions).

## 1. Purpose

This document records the generation and validation of the first
synthetic dataset for the **Synthetic Financial Fraud Analytics**
project. The goal of this first run was to verify that the reference
generator works, obtain local data for the next analytical stages, and
leave a trace of the configuration used.

The data is synthetic. It does not represent real transactions nor does
it constitute evidence about fraud patterns, rates, or behaviors in a
financial institution.

## 2. Generation source

-   **Reference repository:**
    [SantanderAI/gen-fraud-graph](https://github.com/SantanderAI/gen-fraud-graph)
-   **Local copy used:** `~/Workspace/reference-gen-fraud-graph`
-   **Package version:** `gen-fraud-graph 0.1.0`
-   **Commit observed in the local copy:** `8665b9e`
    (`feat: add evaluation harness and hardness knob for detector benchmarking`)
-   **Installation mode:** editable install from the local repository.
-   **Output format used:** CSV.

The reference repository copy was kept separate from the main project
repository. The copy was obtained via a shallow clone (`--depth 1`), so
the observed commit does not necessarily represent the full history of
the reference project.

## 3. Environment and dependencies

Generation ran on macOS Apple Silicon, inside the main repository's
virtual environment.

  Component                Version / configuration
  ------------------------- -------------------------
  Python                    3.12.13
  gen-fraud-graph           0.1.0
  NumPy                     2.5.5
  pandas                    3.1.1
  tqdm                      4.70.1
  Embedding provider        `fake`
  Embedding dimension       768
  Format                    `csv`

The installation was verified with the package CLI
(`gen-fraud-graph --version` and `gen-fraud-graph --help`). `pip check`
was also run, which returned `No broken requirements found.`

The `fake` provider avoids depending on external models for this first
generation. Its vectors are random and must not be interpreted as
semantic representations of text.

## 4. Generation configuration

Command executed from the main repository root:

``` bash
gen-fraud-graph \
  --scale 0.0001 \
  --provider fake \
  --output data/raw/generated_v1 \
  --workers 1 \
  --format csv \
  --hardness low
```

Parameters used:

  ------------------------------------------------------------------------
  Parameter                                    Value Description
  --------------------- ---------------------------- ---------------------
  `--scale`                                 `0.0001` Generation scale.

  `--provider`                                `fake` Random embedding
                                                     generation.

  `--output`                 `data/raw/generated_v1` Output directory
                                                     relative to the
                                                     project root.

  `--workers`                                    `1` Single worker
                                                     process.

  `--format`                                   `csv` CSV export; the
                                                     Neptune format was
                                                     not used.

  `--hardness`                                 `low` Low difficulty
                                                     configuration.
  ------------------------------------------------------------------------

With this scale, the configuration derived by the generator sets 1,000
accounts and 9,000 normal transactions. The generator reported 10 fraud
rings and 58 injected fraudulent transactions.

**Versioned wrapper:** the same configuration is available through
`src/data_generation/generate_dataset.py`, which calls the
`gen_fraud_graph` Python API (`Config` + `FraudGraphGenerator`) — the same
code path used by the CLI — and adds an output-directory safety check plus
an optional `--verify` step running `verify_fraud_patterns`:

``` bash
python src/data_generation/generate_dataset.py --verify
```

The interactive counterpart is
`notebooks/00_setup/01_data_generation.ipynb`, which regenerates the
dataset into `data/raw/generated_v1_repro/` and compares counts against
the reference run.

## 5. Generated files and schemas

The observed structure was:

``` text
data/raw/generated_v1/
├── accounts/
│   └── accounts_0_0.csv
├── transactions/
│   └── transactions_0_0.csv
└── fraud/
    ├── transactions_fraud.csv
    └── fraud_cases.csv
```

### 5.1 Accounts --- `accounts/accounts_0_0.csv`

**Observed records:** 1,000

Columns:

  Field              Description
  -----------------  ----------------------------------------------
  `account_id`       Account identifier.
  `customer_name`    Synthetic customer name.
  `balance`          Balance generated for the account.
  `risk_score`       Generated risk score.
  `creation_date`    Creation date assigned by the generator.

### 5.2 Normal transactions --- `transactions/transactions_0_0.csv`

**Observed records:** 9,000

Columns:

  -----------------------------------------------------------------------
  Field                               Description
  ----------------------------------- -----------------------------------
  `tx_id`                             Transaction identifier.

  `src_id`                            Source account.

  `dst_id`                            Destination account.

  `amount`                            Transaction amount.

  `timestamp`                         Transaction timestamp.

  `description`                       Synthetic description.

  `embedding`                         Vector serialized as text, with
                                      components separated by `\|`.
  -----------------------------------------------------------------------

### 5.3 Fraudulent transactions --- `fraud/transactions_fraud.csv`

**Observed records:** 58

The file uses the same seven columns as the normal transactions file:
`tx_id`, `src_id`, `dst_id`, `amount`, `timestamp`, `description`, and
`embedding`.

The generator exports fraudulent transactions separately. For supervised
analysis it will be necessary to explicitly build a label and combine
normal and fraudulent records into a working table, preserving the
provenance of each record.

### 5.4 Fraud cases --- `fraud/fraud_cases.csv`

**Observed records:** 10

Columns:

  -----------------------------------------------------------------------
  Field                               Description
  ----------------------------------- -----------------------------------
  `pattern_id`                        Pattern or case identifier.

  `start_acc_id`                      Starting account of the cycle.

  `pattern_type`                      Pattern type; `cycle` was observed
                                      in this run.

  `depth`                             Cycle depth.

  `involved_accounts`                 Involved accounts, serialized and
                                      separated by `\|`.
  -----------------------------------------------------------------------

## 6. Observed results

  Element                                             Result
  -------------------------------------------------- -----------
  Accounts                                                  1,000
  Normal transactions                                       9,000
  Fraudulent transactions                                      58
  Fraud cases/rings                                            10
  Total transactions when combining both files              9,058
  Combined unique transaction identifiers                   9,058
  Dimension of each embedding                                  768

Approximate sizes observed on disk:

  Directory          Observed size
  ----------------- ------------------
  `accounts/`                    48 KB
  `transactions/`               128 MB
  `fraud/`                      848 KB

The sizes are observations from this run and may vary depending on the
file system and serialization. In particular, the `embedding` column,
stored as text in CSV, contributes significantly to the size of the
transactions file.

The fraud transaction count is run-specific because ring depths are
random. This run produced 58 fraudulent transactions; later inspections
of `generated_v1` observed 61 (9,061 consolidated transactions after
adding labels in the processed layer).

## 7. Validation performed

### 7.1 Generator verifier

`verify_fraud_patterns` from the package was run over the cases file and
the transactions directory. The observed result was:

``` text
Loading fraud transaction edges...
Verifying fraud cases...
All fraud patterns verified successfully.
Result: True
```

This check confirms that the edges expected for the cycles described in
the cases appear in the fraudulent transactions file.

**Scope:** the official verifier is not a comprehensive data-quality
validation. In particular, it does not by itself check global identifier
uniqueness, integrity of all references, amount ranges, duplicates, or
statistical realism.

### 7.2 Additional checks

Custom checks were also run over the generated files. All passed:

-   1,000 unique account identifiers.
-   9,000 normal transaction rows and 58 fraudulent transaction rows.
-   9,058 unique transaction identifiers when combining both files.
-   All referenced source and destination accounts exist in the
    accounts file.
-   Main fields are non-empty.
-   Numeric, positive amounts.
-   Embeddings with exactly 768 dimensions.
-   Cases with `pattern_type = cycle`.
-   Declared depth matches the number of involved accounts.
-   No repeated accounts within the same case.
-   All accounts referenced by the cases exist.

Result reported by the check run:

``` text
All additional checks passed.
```

These checks verify structural consistency and some basic rules; they
do not prove that the data reproduces real-world fraud distributions or
mechanisms.

## 8. Known limitations and analytical risks

The initial configuration uses `hardness=low`. It is appropriate for
verifying the installation, the generation flow, and the file structure,
but it presents artificial signals that can make classification
trivial.

1.  **Amount separation:** at low difficulty, fraudulent transactions
    use the sentinel amount `9999`, while normal transactions are
    generated between `10` and `500`. A model could identify fraud using
    the amount alone.
2.  **Description separation:** fraudulent and normal descriptions come
    from distinct lists. The text can act as an indirect label.
3.  **Temporal separation:** normal transactions use the fixed timestamp
    `2024-01-01T10:00:00` and fraudulent ones `2024-01-01T12:00:00`.
    The hour can leak the class.
4.  **Cycle topology:** at low difficulty, rings are generated without
    overlap and cycles are explicit structural patterns. Detection may
    be easier than in real financial networks.
5.  **Random embeddings:** the `fake` provider generates random
    768-dimensional vectors. They contain no reliable semantics and must
    not be used as evidence of linguistic representation capability or
    as a meaningful predictive feature.
6.  **Fixed dates:** account creation dates and transaction timestamps
    are fixed by design in this implementation. This limits temporal
    and longitudinal behavior analyses.
7.  **Randomness and reproducibility:** the configuration and command
    document how generation was run, but do not guarantee identical
    record-by-record reproduction. Verified against the 0.1.0 source:
    accounts and normal transactions are seeded per worker/batch
    (`random.seed(start_id)` / `random.seed(start_tx_id)`), so
    `accounts_0_0.csv` reproduces byte-identically across runs. Fraud
    rings (`typologies.py`) and `fake` embeddings (`np.random.rand`,
    unseeded) do **not** — `fraud_cases.csv`, `transactions_fraud.csv`,
    and the `embedding` column differ between runs. There is no seed
    parameter in version 0.1.0. A reproduction run on 2026-11-27 confirmed
    this: accounts identical, the other files different, with identical
    record counts.
8.  **Synthetic data:** results from models trained on this data only
    allow evaluating behavior within this synthetic environment. They
    must not be extrapolated to fraud rates, production performance, or
    real customer patterns.

### Implications for the next stages

-   Treat `generated_v1` as a reference dataset for validating the
    pipeline, not as a definitive realistic benchmark.
-   Review possible information-leakage variables before training
    models.
-   Do not use `embedding` as a semantic feature in the first
    iteration.
-   Keep an explicit label when consolidating normal and fraudulent
    transactions.
-   Document any configuration change as a new dataset version, without
    silently overwriting `generated_v1`.
-   Add additional quality checks and distribution analyses in the Data
    Engineering and Analytics stages.

## 9. Status and reproducibility

-   **Status:** initial generation completed and structural validations
    reported as passed.
-   **Identifier of this run:** `generated_v1` (historical; canonical is
    `generated_v3`).
-   **Command:** recorded in section 4.
-   **Data:** stored locally in `data/raw/generated_v1/`.

### 9.1 Canonical dataset: `generated_v3` (E5 combo)

`generated_v3` was produced in a single run combining the two best
experiment settings: E3 (`num_fraud_rings=30`) and E4
(`fraud_ring_depth_range=(3,12)`), at `hardness=medium` and
`scale=0.0001`. Because the wrapper did not expose the depth range at
generation time, it was produced via the Python API; the wrapper now
supports `--depth-min`/`--depth-max`. Reproduction command:

``` bash
python src/data_generation/generate_dataset.py \
  --scale 0.0001 --hardness medium \
  --fraud-rings 30 --depth-min 3 --depth-max 12 \
  --output data/raw/generated_v3 --force --verify
```

Observed counts: 1,000 accounts, 9,000 normal transactions, 30 fraud
cases (depth 3–12, `sum(depth)` = 189 fraud transactions), 121 decoy
transactions. The full record — including seed handling and
verification — is in
`reports/generated_v3_e5_combo_generation.json`.

The generated datasets must remain outside version control through the
repository's `.gitignore` rules. The code, configuration, and
documentation needed to regenerate them are versioned, not the bulky
CSV files.

Before closing the documentation in Git, verify from the repository
root:

``` bash
git status --short
git check-ignore data/raw/generated_v1/transactions/transactions_0_0.csv
```

The second command must return the CSV path if the exclusion rule is
working. Verifying the Git status and confirming that the generated
files are not being tracked are pending steps until those commands are
run in the repository.

## 10. References

-   Source repository: https://github.com/SantanderAI/gen-fraud-graph
-   README and code of the local version `0.1.0`.
-   Configuration and results observed during Day 1 of the **Synthetic
    Financial Fraud Analytics** project.
