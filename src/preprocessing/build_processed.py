
from pathlib import Path

import duckdb
import pandas as pd


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "generated_v3"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

EXPECTED_ACCOUNTS = 1_000
EXPECTED_NORMAL_TX = 9_000
# Fraud transaction count is not fixed: it equals the sum of the random
# ring depths declared in fraud_cases.csv (generated_v3 uses depth in [3, 12]).
 
TRANSACTION_COLUMNS = [
    "tx_id",
    "src_id",
    "dst_id",
    "amount",
    "timestamp",
    "description",
]

PROCESSED_TABLES = ("accounts", "transactions", "fraud_cases")

PRIMARY_KEYS = {
    "accounts": "account_id",
    "transactions": "tx_id",
    "fraud_cases": "pattern_id",
}


# --------------------------------------------------
# Validation helpers
# --------------------------------------------------

def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate_unique(df: pd.DataFrame, column: str, name: str) -> None:
    duplicates = int(df[column].duplicated().sum())
    require(
        duplicates == 0,
        f"{name}: found {duplicates} duplicate values in {column}",
    )


def validate_references(
    transactions: pd.DataFrame,
    account_ids: set,
    name: str,
) -> None:
    invalid_src = int(
        (~transactions["src_id"].isin(account_ids)).sum()
    )
    invalid_dst = int(
        (~transactions["dst_id"].isin(account_ids)).sum()
    )

    require(
        invalid_src == 0 and invalid_dst == 0,
        f"{name}: invalid account references "
        f"(src={invalid_src}, dst={invalid_dst})",
    )


# --------------------------------------------------
# Read raw data
# --------------------------------------------------

def _read_transactions_csv(path):
    return pd.read_csv(
        path,
        usecols=TRANSACTION_COLUMNS,
        dtype={
            "tx_id": "string",
            "src_id": "string",
            "dst_id": "string",
        },
    )


def load_data(raw_dir=RAW_DIR):
    raw_dir = Path(raw_dir)
    accounts_path = raw_dir / "accounts" / "accounts_0_0.csv"
    normal_path = raw_dir / "transactions" / "transactions_0_0.csv"
    fraud_path = raw_dir / "fraud" / "transactions_fraud.csv"
    fraud_cases_path = raw_dir / "fraud" / "fraud_cases.csv"
    decoy_path = raw_dir / "transactions" / "transactions_decoy.csv"

    accounts = pd.read_csv(
        accounts_path,
        dtype={"account_id": "string"},
    )

    normal = _read_transactions_csv(normal_path)

    fraud = _read_transactions_csv(fraud_path)

    fraud_cases = pd.read_csv(fraud_cases_path)

    # Decoy legitimate high-value cycles exist only at hardness >= medium.
    # They are legitimate traffic (is_fraud=False) but keep their own
    # provenance so analyses can separate them from regular normals.
    decoy = (
        _read_transactions_csv(decoy_path)
        if decoy_path.exists()
        else None
    )

    return accounts, normal, fraud, fraud_cases, decoy


# --------------------------------------------------
# Process and validate
# --------------------------------------------------

def build_processed_data(
    accounts,
    normal,
    fraud,
    fraud_cases,
    decoy=None,
):
    require(
        len(accounts) == EXPECTED_ACCOUNTS,
        f"Expected {EXPECTED_ACCOUNTS} accounts, got {len(accounts)}",
    )

    require(
        len(normal) == EXPECTED_NORMAL_TX,
        f"Expected {EXPECTED_NORMAL_TX} normal transactions, got {len(normal)}",
    )

    transaction_frames = [("normal", normal), ("fraud", fraud)]
    if decoy is not None:
        transaction_frames.append(("decoy", decoy))

    expected_fraud_tx = int(fraud_cases["depth"].sum())
    require(
        len(fraud) == expected_fraud_tx,
        f"Expected {expected_fraud_tx} fraud transactions (sum of case "
        f"depths), got {len(fraud)}",
    )

    for name, df in transaction_frames:
        require(
            set(df.columns) == set(TRANSACTION_COLUMNS),
            f"Unexpected {name} transaction schema",
        )

    # Validate required fields
    required_account_columns = ["account_id"]
    required_transaction_columns = [
        "tx_id", "src_id", "dst_id", "amount", "timestamp"
    ]

    require(
        not accounts[required_account_columns].isna().any().any(),
        "Accounts contain null account IDs",
    )

    for name, df in transaction_frames:
        require(
            not df[required_transaction_columns].isna().any().any(),
            f"{name} transactions contain null required fields",
        )

    # Validate uniqueness
    validate_unique(accounts, "account_id", "Accounts")
    for name, df in transaction_frames:
        validate_unique(df, "tx_id", f"{name.capitalize()} transactions")

    # Validate no overlap between transaction sources
    all_tx_ids = [set(df["tx_id"]) for _, df in transaction_frames]
    for i in range(len(all_tx_ids)):
        for j in range(i + 1, len(all_tx_ids)):
            overlap = all_tx_ids[i] & all_tx_ids[j]
            require(
                len(overlap) == 0,
                f"Found {len(overlap)} overlapping transaction IDs "
                f"between {transaction_frames[i][0]} and "
                f"{transaction_frames[j][0]}",
            )

    # Validate account references
    account_ids = set(accounts["account_id"])

    for name, df in transaction_frames:
        validate_references(df, account_ids, f"{name.capitalize()} transactions")

    # Normalize types
    for _, df in transaction_frames:
        df["amount"] = pd.to_numeric(
            df["amount"],
            errors="raise",
        )

        df["timestamp"] = pd.to_datetime(
            df["timestamp"],
            errors="raise",
        )

    # Add labels and provenance
    labeled_frames = []
    for name, df in transaction_frames:
        df = df.copy()
        df["is_fraud"] = name == "fraud"
        df["source_type"] = name
        labeled_frames.append(df)

    # Consolidate
    transactions = pd.concat(
        labeled_frames,
        ignore_index=True,
    )

    transactions = transactions[
        TRANSACTION_COLUMNS + ["is_fraud", "source_type"]
    ]

    validate_unique(
        transactions,
        "tx_id",
        "Consolidated transactions",
    )

    expected_total = (
        EXPECTED_NORMAL_TX
        + expected_fraud_tx
        + (len(decoy) if decoy is not None else 0)
    )
    require(
        len(transactions) == expected_total,
        "Unexpected consolidated transaction count",
    )

    require(
        int(transactions["is_fraud"].sum()) == expected_fraud_tx,
        "Unexpected fraud label count",
    )

    return accounts, transactions, fraud_cases


# --------------------------------------------------
# Persist Parquet and DuckDB
# --------------------------------------------------

def persist_data(
    accounts,
    transactions,
    fraud_cases,
    output_dir=PROCESSED_DIR,
):
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    parquet_files = {
        "accounts": accounts,
        "transactions": transactions,
        "fraud_cases": fraud_cases,
    }

    for name, df in parquet_files.items():
        output_path = output_dir / f"{name}.parquet"

        df.to_parquet(
            output_path,
            index=False,
            engine="pyarrow",
        )

        print(f"Created: {output_path}")

    db_path = output_dir / "fraud_analytics.duckdb"

    with duckdb.connect(str(db_path)) as con:
        for name, df in parquet_files.items():
            registered_name = f"{name}_df"

            con.register(registered_name, df)

            con.execute(
                f"""
                CREATE OR REPLACE TABLE {name}
                AS SELECT * FROM {registered_name}
                """
            )

            con.unregister(registered_name)

        for name in parquet_files:
            count = con.execute(
                f"SELECT COUNT(*) FROM {name}"
            ).fetchone()[0]

            print(f"DuckDB table {name}: {count} records")

    print(f"DuckDB database: {db_path}")


# --------------------------------------------------
# Processed-output validation
# --------------------------------------------------

def processed_output_paths(output_dir=PROCESSED_DIR):
    output_dir = Path(output_dir)
    return {
        name: output_dir / f"{name}.parquet"
        for name in PROCESSED_TABLES
    }


def read_processed_parquet(output_dir=PROCESSED_DIR):
    return {
        name: pd.read_parquet(path)
        for name, path in processed_output_paths(output_dir).items()
    }


def read_processed_duckdb(output_dir=PROCESSED_DIR):
    output_dir = Path(output_dir)
    db_path = output_dir / "fraud_analytics.duckdb"
    frames = {}

    with duckdb.connect(str(db_path), read_only=True) as con:
        for name in PROCESSED_TABLES:
            frames[name] = con.execute(f"SELECT * FROM {name}").df()

    return frames


def _frames_match_for_comparison(parquet_df, duckdb_df, entity):
    key = PRIMARY_KEYS[entity]
    left = parquet_df.sort_values(key).reset_index(drop=True)
    right = duckdb_df.sort_values(key).reset_index(drop=True)

    try:
        pd.testing.assert_frame_equal(
            left,
            right,
            check_dtype=False,
        )
    except AssertionError as exc:
        return False, str(exc).splitlines()[0]

    return True, "contents match"


def validate_processed_outputs(output_dir=PROCESSED_DIR):
    output_dir = Path(output_dir)
    db_path = output_dir / "fraud_analytics.duckdb"
    parquet_paths = processed_output_paths(output_dir)
    checks = []

    for name, path in parquet_paths.items():
        checks.append({
            "check": f"{name}_parquet_exists",
            "entity": name,
            "passed": path.exists(),
            "actual": "present" if path.exists() else "missing",
            "expected": "present",
            "details": str(path),
        })

    checks.append({
        "check": "duckdb_exists",
        "entity": "all",
        "passed": db_path.exists(),
        "actual": "present" if db_path.exists() else "missing",
        "expected": "present",
        "details": str(db_path),
    })

    if db_path.exists():
        with duckdb.connect(str(db_path), read_only=True) as con:
            duckdb_tables = {
                row[0]
                for row in con.execute(
                    "SELECT table_name FROM information_schema.tables"
                ).fetchall()
            }

        for name in PROCESSED_TABLES:
            checks.append({
                "check": f"{name}_duckdb_table_exists",
                "entity": name,
                "passed": name in duckdb_tables,
                "actual": "present" if name in duckdb_tables else "missing",
                "expected": "present",
                "details": str(db_path),
            })

    if not all(check["passed"] for check in checks):
        return pd.DataFrame(checks)

    parquet_frames = read_processed_parquet(output_dir)
    duckdb_frames = read_processed_duckdb(output_dir)

    for name in PROCESSED_TABLES:
        parquet_df = parquet_frames[name]
        duckdb_df = duckdb_frames[name]
        columns_match = list(parquet_df.columns) == list(duckdb_df.columns)

        checks.append({
            "check": f"{name}_row_count_match",
            "entity": name,
            "passed": len(parquet_df) == len(duckdb_df),
            "actual": len(parquet_df),
            "expected": len(duckdb_df),
            "details": "Parquet rows vs DuckDB rows",
        })
        checks.append({
            "check": f"{name}_columns_match",
            "entity": name,
            "passed": columns_match,
            "actual": ", ".join(parquet_df.columns),
            "expected": ", ".join(duckdb_df.columns),
            "details": "Parquet columns vs DuckDB columns",
        })

        if columns_match:
            contents_match, details = _frames_match_for_comparison(
                parquet_df,
                duckdb_df,
                name,
            )
        else:
            contents_match = False
            details = "column mismatch"

        checks.append({
            "check": f"{name}_content_match",
            "entity": name,
            "passed": contents_match,
            "actual": "match" if contents_match else "diff",
            "expected": "match",
            "details": details,
        })

    transactions = parquet_frames["transactions"]
    label_consistent = bool(
        (transactions["is_fraud"] == (transactions["source_type"] == "fraud")).all()
    )
    checks.append({
        "check": "transactions_label_consistency",
        "entity": "transactions",
        "passed": label_consistent,
        "actual": label_consistent,
        "expected": True,
        "details": "is_fraud must equal source_type == 'fraud'",
    })

    return pd.DataFrame(checks)


# --------------------------------------------------
# Main
# --------------------------------------------------

def main(raw_dir=RAW_DIR, output_dir=PROCESSED_DIR):
    print("Loading raw data...")

    accounts, normal, fraud, fraud_cases, decoy = load_data(raw_dir)

    print("Building processed datasets...")

    accounts, transactions, fraud_cases = build_processed_data(
        accounts,
        normal,
        fraud,
        fraud_cases,
        decoy=decoy,
    )

    print("Persisting outputs...")

    persist_data(
        accounts,
        transactions,
        fraud_cases,
        output_dir=output_dir,
    )

    print("\nPROCESSING COMPLETED")
    print(f"Accounts: {len(accounts)}")
    print(f"Transactions: {len(transactions)}")
    print(transactions["source_type"].value_counts().to_string())
    print(f"  Fraud: {transactions['is_fraud'].sum()}")
    print(f"Fraud cases: {len(fraud_cases)}")
    if decoy is not None:
        print(f"Decoy transactions: {len(decoy)}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Build the processed Parquet/DuckDB layer from raw CSVs."
    )
    parser.add_argument(
        "--raw-dir",
        default=str(RAW_DIR),
        help="Raw dataset directory (default: %(default)s).",
    )
    parser.add_argument(
        "--output-dir",
        default=str(PROCESSED_DIR),
        help="Processed output directory (default: %(default)s).",
    )
    args = parser.parse_args()
    main(raw_dir=args.raw_dir, output_dir=args.output_dir)
