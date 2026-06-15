"""
XGBoost Fraud Classifier — Supervised Classification
Trained on historically confirmed fraud cases for high-precision detection.
"""

import logging
from pathlib import Path

import joblib
import pandas as pd
import xgboost as xgb
from google.cloud import bigquery
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split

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
    "agency_count",
    "referral_loop_flag",
    "network_size",
    "shared_bank_account_flag",
    "geographic_anomaly_flag",
]


def train_xgboost(project: str, dataset: str, output_dir: str = "models/"):
    """Train XGBoost fraud classifier on labeled data."""
    client = bigquery.Client(project=project)

    sql = f"""
    SELECT
        ff.*,
        CASE WHEN l.fraud_confirmed THEN 1 ELSE 0 END AS label
    FROM `{project}.{dataset}.fraud_features` ff
    LEFT JOIN `{project}.{dataset}.fraud_labels` l
        ON ff.provider_npi = l.provider_npi
    WHERE ff.billing_velocity_7d IS NOT NULL
    """

    logger.info("Loading labeled features from BigQuery")
    df = client.query(sql).to_dataframe()
    df = df.fillna(0)

    # Convert boolean columns to int
    bool_cols = ["referral_loop_flag", "shared_bank_account_flag", "geographic_anomaly_flag"]
    for col in bool_cols:
        if col in df.columns:
            df[col] = df[col].astype(int)

    X = df[FEATURE_COLUMNS]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    logger.info("Training XGBoost: %d train, %d test, fraud rate: %.2f%%",
                len(X_train), len(X_test), y.mean() * 100)

    model = xgb.XGBClassifier(
        n_estimators=300,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=len(y_train[y_train == 0]) / max(len(y_train[y_train == 1]), 1),
        eval_metric="aucpr",
        random_state=42,
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    # Evaluate
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    auc = roc_auc_score(y_test, y_prob)

    logger.info("ROC-AUC: %.4f", auc)
    logger.info("\n%s", classification_report(y_test, y_pred, target_names=["Normal", "Fraud"]))

    # Save
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    model.save_model(str(output_path / "xgboost_fraud.json"))
    logger.info("Model saved to %s", output_path)

    return model, auc
