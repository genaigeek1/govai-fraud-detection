"""
DMV Identity Record Loader
Ingests DMV identity/licensing data with PII tokenization
for cross-agency entity resolution.
"""

import argparse
import logging
from datetime import datetime, timezone

import pandas as pd
from google.cloud import bigquery

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def load_dmv_records(project: str, dataset: str, source_path: str):
    """Load DMV identity records into BigQuery."""
    bq_client = bigquery.Client(project=project)
    table_ref = f"{project}.{dataset}.dmv_identity_records"

    logger.info("Loading DMV records from %s", source_path)
    df = pd.read_csv(source_path)

    # Pseudo-tokenize PII for sample data
    df["ssn_token"] = df.get("ssn", df.get("id", "")).apply(
        lambda x: f"TOK-{hash(str(x)) % 10**10:010d}" if pd.notna(x) else None
    )
    df["dob_token"] = df.get("dob", "").apply(
        lambda x: f"DOB-{hash(str(x)) % 10**8:08d}" if pd.notna(x) else None
    )
    df["name_hash"] = df.get("full_name", "").apply(
        lambda x: f"NAME-{hash(str(x).upper().strip()) % 10**10:010d}" if pd.notna(x) else None
    )
    df["address_hash"] = df.get("address", "").apply(
        lambda x: f"ADDR-{hash(str(x).upper().strip()) % 10**10:010d}" if pd.notna(x) else None
    )

    df["agency_code"] = "DMV"
    df["ingested_at"] = datetime.now(timezone.utc).isoformat()

    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_APPEND",
        autodetect=True,
    )

    job = bq_client.load_table_from_dataframe(df, table_ref, job_config=job_config)
    job.result()

    logger.info("Loaded %d DMV records → %s", len(df), table_ref)


def main():
    parser = argparse.ArgumentParser(description="Load DMV identity records")
    parser.add_argument("--project", required=True)
    parser.add_argument("--dataset", default="fraud_analytics")
    parser.add_argument("--source", default="data/sample/sample_dmv.csv")
    args = parser.parse_args()

    load_dmv_records(args.project, args.dataset, args.source)


if __name__ == "__main__":
    main()
