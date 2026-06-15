"""
Isolation Forest — Unsupervised Anomaly Detection
Identifies outlier claims/providers without labeled fraud data.
"""

import logging
from pathlib import Path

import joblib
import pandas as pd
from google.cloud import bigquery
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

FEATURE_COLUMNS = [
    "billing_velocity_7d",
    "billing_velocity_30d",
    "peer_ratio",
    "upcoding_score",
    "after_hours_pct",
    "duplicate_claim_count",
    "shared_address_count",
    "identity_mismatch_score",
]


def train_isolation_forest(project: str, dataset: str, output_dir: str = "models/"):
    """Train Isolation Forest on fraud features."""
    client = bigquery.Client(project=project)

    sql = f"""
    SELECT {', '.join(FEATURE_COLUMNS)}
    FROM `{project}.{dataset}.fraud_features`
    WHERE billing_velocity_7d IS NOT NULL
    """

    logger.info("Loading features from BigQuery")
    df = client.query(sql).to_dataframe()
    df = df.fillna(0)

    logger.info("Training Isolation Forest on %d records, %d features", len(df), len(FEATURE_COLUMNS))

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[FEATURE_COLUMNS])

    model = IsolationForest(
        n_estimators=200,
        contamination=0.05,  # Expected fraud rate
        max_samples="auto",
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_scaled)

    # Anomaly scores (-1 = anomaly, 1 = normal)
    df["anomaly_label"] = model.predict(X_scaled)
    df["anomaly_score"] = -model.score_samples(X_scaled)  # Higher = more anomalous

    anomaly_count = (df["anomaly_label"] == -1).sum()
    logger.info("Anomalies detected: %d (%.1f%%)", anomaly_count, anomaly_count / len(df) * 100)

    # Save model artifacts
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, output_path / "isolation_forest.joblib")
    joblib.dump(scaler, output_path / "scaler.joblib")
    logger.info("Model saved to %s", output_path)

    return model, scaler, df
