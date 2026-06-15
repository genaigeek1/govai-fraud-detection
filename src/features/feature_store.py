"""
Feature Store Integration
Combines billing, identity, temporal, and graph features into a unified
feature vector for ML training and online serving via Vertex AI Feature Store.
"""

import logging

from google.cloud import bigquery

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

MERGE_FEATURES_SQL = """
CREATE OR REPLACE TABLE `{project}.fraud_analytics.fraud_features` AS
SELECT
    COALESCE(bf.provider_npi, tf.provider_npi) AS provider_npi,
    em.entity_id,
    bf.feature_date,
    -- Billing features
    bf.billing_velocity_7d,
    bf.billing_velocity_30d,
    bf.peer_ratio,
    uc.upcoding_score,
    -- Temporal features
    tf.after_hours_pct,
    tf.duplicate_claim_count,
    -- Identity features
    idf.shared_address_count,
    idf.identity_mismatch_score,
    idf.agency_count,
    -- Graph features
    nf.referral_loop_flag,
    nf.network_size,
    nf.shared_bank_account_flag,
    -- Geographic
    tf.geographic_anomaly_count > 0 AS geographic_anomaly_flag
FROM `{project}.fraud_analytics.billing_velocity_features` bf
LEFT JOIN `{project}.fraud_analytics.upcoding_features` uc
    ON bf.provider_npi = uc.provider_npi
LEFT JOIN `{project}.fraud_analytics.temporal_features` tf
    ON bf.provider_npi = tf.provider_npi
LEFT JOIN `{project}.fraud_analytics.entity_master` em
    ON bf.provider_npi = em.npi
LEFT JOIN `{project}.fraud_analytics.identity_features` idf
    ON em.entity_id = idf.entity_id
LEFT JOIN `{project}.fraud_analytics.network_features` nf
    ON bf.provider_npi = nf.provider_npi
"""


def merge_features(project: str):
    """Merge all feature tables into unified fraud_features table."""
    client = bigquery.Client(project=project)
    sql = MERGE_FEATURES_SQL.format(project=project)

    logger.info("Merging features into fraud_features table")
    job = client.query(sql)
    job.result()
    logger.info("Feature merge complete")
