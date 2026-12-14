"""
Processed-layer tests for the synthetic-fraud-analytics project.

These tests exercise ``src/preprocessing/build_processed.py`` end to end:
they run the pipeline into independent temporary output directories and
verify that the Parquet and DuckDB outputs are consistent and
deterministic.

Run from the repository root:
    pytest -q
"""

import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src" / "preprocessing"))

import build_processed  # noqa: E402


@pytest.fixture(scope="module")
def processed_outputs(tmp_path_factory):
    """Build the processed layer twice into separate temp directories."""
    run_a = tmp_path_factory.mktemp("processed_a")
    run_b = tmp_path_factory.mktemp("processed_b")

    build_processed.main(output_dir=run_a)
    build_processed.main(output_dir=run_b)

    return run_a, run_b


def test_processed_outputs_exist(processed_outputs):
    output_dir, _ = processed_outputs
    for name in build_processed.PROCESSED_TABLES:
        assert (output_dir / f"{name}.parquet").exists()
    assert (output_dir / "fraud_analytics.duckdb").exists()


def test_parquet_duckdb_consistency(processed_outputs):
    output_dir, _ = processed_outputs
    report = build_processed.validate_processed_outputs(output_dir)
    failed = report.loc[~report["passed"]]
    assert failed.empty, failed.to_string(index=False)


def test_processing_is_deterministic(processed_outputs):
    run_a, run_b = processed_outputs
    for name in build_processed.PROCESSED_TABLES:
        df_a = pd.read_parquet(run_a / f"{name}.parquet")
        df_b = pd.read_parquet(run_b / f"{name}.parquet")
        key = build_processed.PRIMARY_KEYS[name]
        pd.testing.assert_frame_equal(
            df_a.sort_values(key).reset_index(drop=True),
            df_b.sort_values(key).reset_index(drop=True),
        )


def test_transaction_labels(processed_outputs):
    output_dir, _ = processed_outputs
    transactions = pd.read_parquet(output_dir / "transactions.parquet")

    assert transactions["tx_id"].is_unique
    assert set(transactions["source_type"]) == {"normal", "fraud", "decoy"}
    assert bool(
        (transactions["is_fraud"] == (transactions["source_type"] == "fraud")).all()
    )
    assert int(transactions["is_fraud"].sum()) == len(
        pd.read_csv(
            PROJECT_ROOT
            / "data"
            / "raw"
            / "generated_v3"
            / "fraud"
            / "transactions_fraud.csv",
            usecols=["tx_id"],
        )
    )
