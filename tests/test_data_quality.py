"""
Reusable data-quality checks for the synthetic-fraud-analytics project.

Run from the repository root:
    pytest -q

The expected row counts below describe the canonical generated_v3 dataset
(E5 combo: hardness=medium, num_fraud_rings=30, depth range (3, 12)).
They are version-specific baselines, not universal properties of the generator.
"""

from pathlib import Path
from typing import Dict, Optional

import pandas as pd


# Deterministic counts for the generated_v3 baseline. The fraud
# transaction count is intentionally absent: it equals the sum of the
# random ring depths in fraud_cases.csv and varies between runs.
EXPECTED_COUNTS_V3 = {
    "accounts": 1_000,
    "normal_transactions": 9_000,
    "fraud_cases": 30,
}

# Kept for backwards compatibility with notebooks written against v1/v2.
EXPECTED_COUNTS_V1 = EXPECTED_COUNTS_V3

ACCOUNT_COLUMNS = [
    "account_id",
    "customer_name",
    "balance",
    "risk_score",
    "creation_date",
]

TRANSACTION_COLUMNS = [
    "tx_id",
    "src_id",
    "dst_id",
    "amount",
    "timestamp",
    "description",
]

FRAUD_CASE_COLUMNS = [
    "pattern_id",
    "start_acc_id",
    "pattern_type",
    "depth",
    "involved_accounts",
]

EXPECTED_EMBEDDING_DIMENSIONS = 768


def resolve_raw_dir(project_root: Optional[Path] = None) -> Path:
    """Resolve the canonical generated_v3 raw-data directory."""
    root = Path(project_root) if project_root else Path.cwd()
    return root / "data" / "raw" / "generated_v3"


def load_raw_data(raw_dir: Optional[Path] = None) -> Dict[str, pd.DataFrame]:
    """
    Load the four raw datasets.

    Transaction embeddings are intentionally excluded from the loaded
    transaction DataFrames because they are not part of the processed
    transaction contract for Jornada 2.
    """
    raw_dir = Path(raw_dir) if raw_dir else resolve_raw_dir()

    paths = {
        "accounts": raw_dir / "accounts" / "accounts_0_0.csv",
        "normal_transactions": raw_dir / "transactions" / "transactions_0_0.csv",
        "fraud_transactions": raw_dir / "fraud" / "transactions_fraud.csv",
        "fraud_cases": raw_dir / "fraud" / "fraud_cases.csv",
        "decoy_transactions": raw_dir / "transactions" / "transactions_decoy.csv",
    }

    missing = [
        str(path)
        for name, path in paths.items()
        if not path.exists() and name != "decoy_transactions"
    ]
    if missing:
        raise FileNotFoundError(
            "Missing expected raw-data file(s):\n" + "\n".join(missing)
        )

    data = {
        "accounts": pd.read_csv(paths["accounts"]),
        "normal_transactions": pd.read_csv(
            paths["normal_transactions"], usecols=TRANSACTION_COLUMNS
        ),
        "fraud_transactions": pd.read_csv(
            paths["fraud_transactions"], usecols=TRANSACTION_COLUMNS
        ),
        "fraud_cases": pd.read_csv(paths["fraud_cases"]),
    }
    if paths["decoy_transactions"].exists():
        data["decoy_transactions"] = pd.read_csv(
            paths["decoy_transactions"], usecols=TRANSACTION_COLUMNS
        )
    return data


def _check_row_count(name: str, df: pd.DataFrame, expected: int) -> dict:
    actual = len(df)
    return {
        "check": f"{name}_row_count",
        "passed": actual == expected,
        "actual": actual,
        "expected": expected,
        "details": f"{name}: expected {expected}, found {actual}",
    }


def collect_data_quality_checks(
    data: Dict[str, pd.DataFrame],
    expected_counts: Optional[dict] = None,
) -> pd.DataFrame:
    """
    Return a tabular report of data-quality checks.

    If expected_counts is omitted, count checks are not applied. Pass
    EXPECTED_COUNTS_V1 to validate the specific generated_v1 baseline.
    """
    checks = []

    required_columns = {
        "accounts": ACCOUNT_COLUMNS,
        "normal_transactions": TRANSACTION_COLUMNS,
        "fraud_transactions": TRANSACTION_COLUMNS,
        "fraud_cases": FRAUD_CASE_COLUMNS,
    }
    if "decoy_transactions" in data:
        required_columns["decoy_transactions"] = TRANSACTION_COLUMNS

    for name, columns in required_columns.items():
        df = data[name]
        missing = sorted(set(columns) - set(df.columns))
        checks.append({
            "check": f"{name}_required_columns",
            "passed": len(missing) == 0,
            "actual": ", ".join(df.columns),
            "expected": ", ".join(columns),
            "details": "Missing columns: " + (", ".join(missing) if missing else "none"),
        })

    if expected_counts:
        for name, expected in expected_counts.items():
            checks.append(_check_row_count(name, data[name], expected))

    accounts = data["accounts"]
    normal = data["normal_transactions"]
    fraud = data["fraud_transactions"]
    cases = data["fraud_cases"]

    # Fraud transactions must match the declared ring depths: each case of
    # depth d contributes exactly d edges, so the total is sum(depth).
    expected_fraud_tx = int(cases["depth"].sum())
    checks.append({
        "check": "fraud_transactions_match_case_depths",
        "passed": len(fraud) == expected_fraud_tx,
        "actual": len(fraud),
        "expected": expected_fraud_tx,
        "details": "Fraud transaction rows vs sum(fraud_cases.depth)",
    })

    transaction_dfs = {
        name: data[name]
        for name in ("normal_transactions", "fraud_transactions", "decoy_transactions")
        if name in data
    }

    checks.extend([
        {
            "check": "accounts_account_id_unique",
            "passed": accounts["account_id"].is_unique,
            "actual": int(accounts["account_id"].duplicated().sum()),
            "expected": 0,
            "details": "Duplicate account_id values",
        },
    ])
    for name, df in transaction_dfs.items():
        checks.append({
            "check": f"{name}_tx_id_unique",
            "passed": df["tx_id"].is_unique,
            "actual": int(df["tx_id"].duplicated().sum()),
            "expected": 0,
            "details": f"Duplicate tx_id values in {name}",
        })

    tx_id_sets = [set(df["tx_id"]) for df in transaction_dfs.values()]
    for i in range(len(tx_id_sets)):
        for j in range(i + 1, len(tx_id_sets)):
            checks.append({
                "check": f"transaction_tx_id_disjoint_{i}_{j}",
                "passed": tx_id_sets[i].isdisjoint(tx_id_sets[j]),
                "actual": len(tx_id_sets[i] & tx_id_sets[j]),
                "expected": 0,
                "details": "Overlapping transaction IDs across source files",
            })

    checks.append({
        "check": "fraud_case_pattern_id_unique",
        "passed": cases["pattern_id"].is_unique,
        "actual": int(cases["pattern_id"].duplicated().sum()),
        "expected": 0,
        "details": "Duplicate pattern_id values",
    })

    account_ids = set(accounts["account_id"].dropna())
    transaction_account_ids = set()
    for df in transaction_dfs.values():
        transaction_account_ids |= set(df["src_id"].dropna())
        transaction_account_ids |= set(df["dst_id"].dropna())
    invalid_transaction_refs = transaction_account_ids - account_ids

    checks.append({
        "check": "transaction_account_references_valid",
        "passed": len(invalid_transaction_refs) == 0,
        "actual": len(invalid_transaction_refs),
        "expected": 0,
        "details": "Distinct src_id/dst_id values not found in accounts",
    })

    invalid_case_starts = set(cases["start_acc_id"].dropna()) - account_ids
    checks.append({
        "check": "fraud_case_start_account_references_valid",
        "passed": len(invalid_case_starts) == 0,
        "actual": len(invalid_case_starts),
        "expected": 0,
        "details": "start_acc_id values not found in accounts",
    })

    involved_lists = (
        cases["involved_accounts"]
        .fillna("")
        .astype(str)
        .str.split("|")
    )
    involved_ids = {
        account_id
        for account_list in involved_lists
        for account_id in account_list
        if account_id
    }
    invalid_involved_refs = involved_ids - account_ids
    involved_depth_matches = cases["depth"] == involved_lists.str.len()
    involved_unique_flags = involved_lists.apply(
        lambda accounts_in_case: len(accounts_in_case) == len(set(accounts_in_case))
    )

    checks.extend([
        {
            "check": "fraud_case_involved_accounts_reference_valid",
            "passed": len(invalid_involved_refs) == 0,
            "actual": len(invalid_involved_refs),
            "expected": 0,
            "details": "Distinct involved_accounts values not found in accounts",
        },
        {
            "check": "fraud_case_depth_matches_involved_accounts",
            "passed": bool(involved_depth_matches.all()),
            "actual": int((~involved_depth_matches).sum()),
            "expected": 0,
            "details": "Cases where depth differs from involved_accounts count",
        },
        {
            "check": "fraud_case_involved_accounts_unique",
            "passed": bool(involved_unique_flags.all()),
            "actual": int((~involved_unique_flags).sum()),
            "expected": 0,
            "details": "Cases with repeated accounts in involved_accounts",
        },
    ])

    critical_fields = {
        "accounts": ["account_id", "balance", "risk_score"],
        "fraud_cases": FRAUD_CASE_COLUMNS,
    }
    for name in transaction_dfs:
        critical_fields[name] = TRANSACTION_COLUMNS
    for name, columns in critical_fields.items():
        null_count = int(data[name][columns].isna().sum().sum())
        checks.append({
            "check": f"{name}_critical_fields_not_null",
            "passed": null_count == 0,
            "actual": null_count,
            "expected": 0,
            "details": f"Null values across critical fields: {columns}",
        })

    for name in transaction_dfs:
        amount = pd.to_numeric(data[name]["amount"], errors="coerce")
        invalid_amounts = int((amount.isna() | (amount <= 0)).sum())
        checks.append({
            "check": f"{name}_amounts_positive_numeric",
            "passed": invalid_amounts == 0,
            "actual": invalid_amounts,
            "expected": 0,
            "details": "Amounts that are non-numeric, null, zero, or negative",
        })

        timestamps = pd.to_datetime(data[name]["timestamp"], errors="coerce")
        invalid_timestamps = int(timestamps.isna().sum())
        checks.append({
            "check": f"{name}_timestamps_parseable",
            "passed": invalid_timestamps == 0,
            "actual": invalid_timestamps,
            "expected": 0,
            "details": "Timestamps that are null or cannot be parsed",
        })

    return pd.DataFrame(checks)


def assert_data_quality(
    data: Dict[str, pd.DataFrame],
    expected_counts: Optional[dict] = None,
) -> pd.DataFrame:
    """Run all checks and raise AssertionError if any check fails."""
    report = collect_data_quality_checks(data, expected_counts=expected_counts)
    failed = report.loc[~report["passed"]]
    if not failed.empty:
        details = failed[["check", "details", "actual", "expected"]].to_string(index=False)
        raise AssertionError("Data-quality validation failed:\n" + details)
    return report


# Pytest tests: execute with `pytest -q` from the repository root.

def _load_project_data():
    return load_raw_data(resolve_raw_dir())


def test_generated_v3_record_counts():
    data = _load_project_data()
    for name, expected in EXPECTED_COUNTS_V3.items():
        assert len(data[name]) == expected, (
            f"{name}: expected {expected}, found {len(data[name])}"
        )


def test_required_columns_and_data_quality():
    data = _load_project_data()
    report = collect_data_quality_checks(data, expected_counts=EXPECTED_COUNTS_V3)
    failed = report.loc[~report["passed"]]
    assert failed.empty, failed.to_string(index=False)


def test_transaction_ids_are_unique_and_disjoint():
    data = _load_project_data()
    tx_frames = {
        name: data[name]
        for name in ("normal_transactions", "fraud_transactions", "decoy_transactions")
        if name in data
    }
    for name, df in tx_frames.items():
        assert df["tx_id"].is_unique, f"{name} has duplicate tx_id"
    id_sets = [set(df["tx_id"]) for df in tx_frames.values()]
    for i in range(len(id_sets)):
        for j in range(i + 1, len(id_sets)):
            assert id_sets[i].isdisjoint(id_sets[j])


def test_all_transaction_accounts_exist():
    data = _load_project_data()
    account_ids = set(data["accounts"]["account_id"])
    referenced_ids = set()
    for name in ("normal_transactions", "fraud_transactions", "decoy_transactions"):
        if name in data:
            referenced_ids |= set(data[name]["src_id"])
            referenced_ids |= set(data[name]["dst_id"])
    assert referenced_ids.issubset(account_ids)


def test_transaction_amounts_are_positive():
    data = _load_project_data()
    for name in ("normal_transactions", "fraud_transactions", "decoy_transactions"):
        if name not in data:
            continue
        amounts = pd.to_numeric(data[name]["amount"], errors="coerce")
        assert amounts.notna().all(), f"{name} contains non-numeric amounts"
        assert (amounts > 0).all(), f"{name} contains non-positive amounts"


def test_transaction_embeddings_have_expected_dimensions():
    raw_dir = resolve_raw_dir()
    paths = {
        "normal_transactions": raw_dir / "transactions" / "transactions_0_0.csv",
        "fraud_transactions": raw_dir / "fraud" / "transactions_fraud.csv",
    }

    for name, path in paths.items():
        df = pd.read_csv(path, usecols=["tx_id", "embedding"])
        assert df["embedding"].notna().all(), f"{name} contains null embeddings"

        dimensions = df["embedding"].astype(str).str.count(r"\|") + 1
        assert dimensions.eq(EXPECTED_EMBEDDING_DIMENSIONS).all(), (
            f"{name} embeddings must have {EXPECTED_EMBEDDING_DIMENSIONS} "
            f"components; found {sorted(dimensions.unique())}"
        )
