"""
Ensemble Risk Scorer
Combines Isolation Forest, XGBoost, Autoencoder, and Graph signals
into a single weighted risk score per claim/provider.
"""

import argparse
import logging
from datetime import datetime, timezone

import pandas as pd
from google.cloud import bigquery

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# Ensemble weights (tuned on validation set)
MODEL_WEIGHTS = {
    "isolation_forest": 0.20,
    "xgboost": 0.40,
    "autoencoder": 0.15,
    "graph_network": 0.25,
}


ENSEMBLE_SQL = """
CREATE OR REPLACE TABLE `{project}.{dataset}.risk_scores` AS
WITH iso_scores AS (
    SELECT entity_id, provider_npi, anomaly_score AS iso_score
    FROM `{project}.{dataset}.isolation_forest_scores`
),
xgb_scores AS (
    SELECT entity_id, provider_npi, fraud_probability AS xgb_score
    FROM `{project}.{dataset}.xgboost_scores`
),
ae_scores AS (
    SELECT entity_id, provider_npi, reconstruction_error AS ae_score
    FROM `{project}.{dataset}.autoencoder_scores`
),
graph_scores AS (
    SELECT
        entity_id,
        provider_npi,
        -- Composite graph risk from network features
        (CAST(referral_loop_flag AS FLOAT64) * 0.4
         + LEAST(SAFE_DIVIDE(network_size, 100.0), 1.0) * 0.3
         + CAST(shared_bank_account_flag AS FLOAT64) * 0.3
        ) AS graph_score
    FROM `{project}.{dataset}.network_features`
),
ensemble AS (
    SELECT
        COALESCE(i.entity_id, x.entity_id, a.entity_id, g.entity_id) AS entity_id,
        COALESCE(i.provider_npi, x.provider_npi, a.provider_npi, g.provider_npi) AS provider_npi,
        COALESCE(i.iso_score, 0) AS iso_score,
        COALESCE(x.xgb_score, 0) AS xgb_score,
        COALESCE(a.ae_score, 0) AS ae_score,
        COALESCE(g.graph_score, 0) AS graph_score,
        -- Weighted ensemble
        (COALESCE(i.iso_score, 0) * {w_iso}
         + COALESCE(x.xgb_score, 0) * {w_xgb}
         + COALESCE(a.ae_score, 0) * {w_ae}
         + COALESCE(g.graph_score, 0) * {w_graph}
        ) AS risk_score
    FROM iso_scores i
    FULL OUTER JOIN xgb_scores x ON i.entity_id = x.entity_id
    FULL OUTER JOIN ae_scores a ON i.entity_id = a.entity_id
    FULL OUTER JOIN graph_scores g ON i.entity_id = g.entity_id
)
SELECT
    entity_id,
    provider_npi,
    risk_score,
    CASE
        WHEN risk_score >= 0.90 THEN 'CRITICAL'
        WHEN risk_score >= 0.75 THEN 'HIGH'
        WHEN risk_score >= 0.50 THEN 'MEDIUM'
        ELSE 'LOW'
    END AS risk_tier,
    -- Top contributing model
    CASE GREATEST(iso_score * {w_iso}, xgb_score * {w_xgb}, ae_score * {w_ae}, graph_score * {w_graph})
        WHEN iso_score * {w_iso} THEN 'isolation_forest'
        WHEN xgb_score * {w_xgb} THEN 'xgboost'
        WHEN ae_score * {w_ae} THEN 'autoencoder'
        ELSE 'graph_network'
    END AS primary_signal,
    '{model_version}' AS model_version,
    CURRENT_TIMESTAMP() AS scored_at
FROM ensemble
ORDER BY risk_score DESC
"""


def run_ensemble_scoring(project: str, dataset: str, model_version: str = "v1.0"):
    """Run the ensemble scoring pipeline."""
    client = bigquery.Client(project=project)

    sql = ENSEMBLE_SQL.format(
        project=project,
        dataset=dataset,
        w_iso=MODEL_WEIGHTS["isolation_forest"],
        w_xgb=MODEL_WEIGHTS["xgboost"],
        w_ae=MODEL_WEIGHTS["autoencoder"],
        w_graph=MODEL_WEIGHTS["graph_network"],
        model_version=model_version,
    )

    logger.info("Running ensemble risk scoring (version: %s)", model_version)
    job = client.query(sql)
    job.result()

    # Report summary
    summary_sql = f"""
    SELECT
        risk_tier,
        COUNT(*) AS count,
        AVG(risk_score) AS avg_score
    FROM `{project}.{dataset}.risk_scores`
    GROUP BY risk_tier
    ORDER BY avg_score DESC
    """
    summary = client.query(summary_sql).to_dataframe()
    logger.info("Risk tier distribution:\n%s", summary.to_string(index=False))


def main():
    parser = argparse.ArgumentParser(description="Run ensemble fraud risk scoring")
    parser.add_argument("--project", required=True)
    parser.add_argument("--dataset", default="fraud_analytics")
    parser.add_argument("--output-table", default="risk_scores")
    parser.add_argument("--model-version", default="v1.0")
    args = parser.parse_args()

    run_ensemble_scoring(args.project, args.dataset, args.model_version)


if __name__ == "__main__":
    main()
