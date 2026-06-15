"""
Unemployment Insurance Claims Loader
Ingests UI claims data for cross-program fraud detection
(synthetic identity fraud, claimant verification).
"""

import argparse
import logging
from datetime import datetime, timezone

import pandas as pd
from google.cloud import bigquery

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def load_ui_claims(project: str, dataset: str, source_path: str):
    """Load unemployment insurance claims into BigQuery."""
    bq_client = bigquery.Client(project=project)
    table_ref = f"{project}.{dataset}.ui_claims"

    logger.info("Loading UI claims from %s", source_path)
    df = pd.read_csv(source_path, parse_dates=["claim_date"])

    # Pseudo-tokenize PII
    df["claimant_token"] = df.get("claimant_ssn", df.get("claimant_id", "")).apply(
        lambda x: f"TOK-{hash(str(x)) % 10**10:010d}" if pd.notna(x) else None
    )

    df["agency_code"] = "LABOR"
    df["ingested_at"] = datetime.now(timezone.utc).isoformat()

    job_config = bigquery.LoadJobConfig(
        write_disposition="WRITE_APPEND",
        autodetect=True,
    )

    job = bq_client.load_table_from_dataframe(df, table_ref, job_config=job_config)
    job.result()

    logger.info("Loaded %d UI claims → %s", len(df), table_ref)


def main():
    parser = argparse.ArgumentParser(description="Load UI claims")
    parser.add_argument("--project", required=True)
    parser.add_argument("--dataset", default="fraud_analytics")
    parser.add_argument("--source", default="data/sample/sample_ui_claims.csv")
    args = parser.parse_args()

    load_ui_claims(args.project, args.dataset, args.source)


if __name__ == "__main__":
    main()
