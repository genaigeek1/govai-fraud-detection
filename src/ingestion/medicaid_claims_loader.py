"""
Medicaid Claims Loader
Ingests Medicaid claims into BigQuery with Cloud DLP tokenization
for PII fields (SSN, DOB, names).
"""

import argparse
import logging
from datetime import datetime, timezone

import pandas as pd
from google.cloud import bigquery, dlp_v2

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


class PIITokenizer:
    """Tokenizes PII fields using Cloud DLP deterministic encryption."""

    def __init__(self, project: str, key_name: str = "projects/{project}/locations/us/keyRings/fraud/cryptoKeys/pii"):
        self.dlp_client = dlp_v2.DlpServiceClient()
        self.project = project
        self.key_name = key_name.format(project=project)

    def tokenize(self, value: str) -> str:
        """Deterministic encryption of a PII value."""
        if not value or pd.isna(value):
            return None

        crypto_key = dlp_v2.CryptoKey(
            kms_wrapped=dlp_v2.KmsWrappedCryptoKey(
                wrapped_key=b"",  # Configured via KMS
                crypto_key_name=self.key_name,
            )
        )

        deidentify_config = dlp_v2.DeidentifyConfig(
            info_type_transformations=dlp_v2.InfoTypeTransformations(
                transformations=[
                    dlp_v2.InfoTypeTransformations.InfoTypeTransformation(
                        primitive_transformation=dlp_v2.PrimitiveTransformation(
                            crypto_deterministic_config=dlp_v2.CryptoDeterministicConfig(
                                crypto_key=crypto_key,
                            )
                        )
                    )
                ]
            )
        )

        item = dlp_v2.ContentItem(value=str(value))
        response = self.dlp_client.deidentify_content(
            request={
                "parent": f"projects/{self.project}/locations/us",
                "deidentify_config": deidentify_config,
                "item": item,
            }
        )
        return response.item.value


def load_claims(project: str, dataset: str, source_path: str, tokenize_pii: bool = True):
    """Load Medicaid claims from CSV into BigQuery with optional PII tokenization."""
    bq_client = bigquery.Client(project=project)
    table_ref = f"{project}.{dataset}.medicaid_claims"

    logger.info("Loading claims from %s", source_path)
    df = pd.read_csv(source_path, parse_dates=["claim_date"])

    if tokenize_pii:
        tokenizer = PIITokenizer(project)
        logger.info("Tokenizing PII fields...")
        df["beneficiary_token"] = df["beneficiary_ssn"].apply(tokenizer.tokenize)
        df["beneficiary_dob_token"] = df["beneficiary_dob"].apply(tokenizer.tokenize)
        df = df.drop(columns=["beneficiary_ssn", "beneficiary_dob", "beneficiary_name"], errors="ignore")
    else:
        # For sample/synthetic data, use hash-based pseudo-tokenization
        df["beneficiary_token"] = df.get("beneficiary_ssn", df.get("beneficiary_id", "")).apply(
            lambda x: f"TOK-{hash(str(x)) % 10**10:010d}" if pd.notna(x) else None
        )
        df["beneficiary_dob_token"] = df.get("beneficiary_dob", "").apply(
            lambda x: f"DOB-{hash(str(x)) % 10**8:08d}" if pd.notna(x) else None
        )

    # Add metadata
    df["ingested_at"] = datetime.now(timezone.utc).isoformat()
    df["agency_code"] = df.get("agency_code", "HHS")
    df["severity_flag"] = "NORMAL"

    # Handle array fields
    for col in ["diagnosis_codes", "procedure_codes"]:
        if col in df.columns and df[col].dtype == object:
            df[col] = df[col].apply(
                lambda x: x.split("|") if isinstance(x, str) else []
            )

    job_config = bigquery.LoadJobConfig(
        schema=[
            bigquery.SchemaField("claim_id", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("agency_code", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("claim_date", "DATE", mode="REQUIRED"),
            bigquery.SchemaField("claim_amount", "FLOAT64", mode="REQUIRED"),
            bigquery.SchemaField("provider_npi", "STRING"),
            bigquery.SchemaField("beneficiary_token", "STRING", mode="REQUIRED"),
            bigquery.SchemaField("beneficiary_dob_token", "STRING"),
            bigquery.SchemaField("diagnosis_codes", "STRING", mode="REPEATED"),
            bigquery.SchemaField("procedure_codes", "STRING", mode="REPEATED"),
            bigquery.SchemaField("severity_flag", "STRING"),
            bigquery.SchemaField("ingested_at", "TIMESTAMP", mode="REQUIRED"),
        ],
        write_disposition="WRITE_APPEND",
        time_partitioning=bigquery.TimePartitioning(field="claim_date"),
    )

    job = bq_client.load_table_from_dataframe(df, table_ref, job_config=job_config)
    job.result()

    logger.info("Loaded %d claims → %s", len(df), table_ref)
    return len(df)


def main():
    parser = argparse.ArgumentParser(description="Load Medicaid claims into BigQuery")
    parser.add_argument("--project", required=True)
    parser.add_argument("--dataset", default="fraud_analytics")
    parser.add_argument("--source", default="data/sample/sample_claims.csv")
    parser.add_argument("--no-tokenize", action="store_true", help="Skip DLP tokenization (for synthetic data)")
    args = parser.parse_args()

    load_claims(args.project, args.dataset, args.source, tokenize_pii=not args.no_tokenize)


if __name__ == "__main__":
    main()
