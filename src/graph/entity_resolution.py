"""
Entity Resolution Engine
Links records across agencies (HHS, DMV, Labor, DPS, DYS) using
deterministic and probabilistic matching (Fellegi-Sunter model).
"""

import argparse
import logging
from dataclasses import dataclass
from enum import Enum

import pandas as pd
from google.cloud import bigquery

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


class MatchMethod(Enum):
    DETERMINISTIC = "DETERMINISTIC"
    PROBABILISTIC = "PROBABILISTIC"
    GRAPH = "GRAPH"


@dataclass
class MatchResult:
    entity_id: str
    source_records: list[str]
    method: MatchMethod
    confidence: float


DETERMINISTIC_SQL = """
-- Step 1: Exact SSN token match across agencies
INSERT INTO `{project}.{dataset}.entity_master`
(entity_id, entity_type, resolution_method, match_confidence,
 source_agencies, source_record_count, ssn_token, name_hash,
 dob_token, address_hash, npi, created_at, updated_at)
WITH cross_agency AS (
    SELECT
        ssn_token,
        ARRAY_AGG(DISTINCT agency_code) AS agencies,
        COUNT(*) AS record_count,
        ANY_VALUE(name_hash) AS name_hash,
        ANY_VALUE(dob_token) AS dob_token,
        ANY_VALUE(address_hash) AS address_hash,
        ANY_VALUE(npi) AS npi
    FROM (
        -- Union tokenized records from all agencies
        SELECT ssn_token, 'HHS' AS agency_code, name_hash, dob_token, address_hash, CAST(NULL AS STRING) AS npi
        FROM `{project}.{dataset}.hhs_tokenized`
        UNION ALL
        SELECT ssn_token, 'DMV' AS agency_code, name_hash, dob_token, address_hash, NULL AS npi
        FROM `{project}.{dataset}.dmv_tokenized`
        UNION ALL
        SELECT claimant_token AS ssn_token, 'LABOR' AS agency_code, NULL, NULL, NULL, NULL
        FROM `{project}.{dataset}.ui_claims`
    )
    WHERE ssn_token IS NOT NULL
    GROUP BY ssn_token
    HAVING COUNT(DISTINCT agency_code) > 1  -- Cross-agency match
)
SELECT
    GENERATE_UUID() AS entity_id,
    'BENEFICIARY' AS entity_type,
    'DETERMINISTIC' AS resolution_method,
    1.0 AS match_confidence,
    agencies AS source_agencies,
    record_count AS source_record_count,
    ssn_token, name_hash, dob_token, address_hash, npi,
    CURRENT_TIMESTAMP() AS created_at,
    CURRENT_TIMESTAMP() AS updated_at
FROM cross_agency
"""

PROBABILISTIC_SQL = """
-- Step 2: Fuzzy match on name + DOB + address for records without SSN match
-- Uses Fellegi-Sunter probabilistic record linkage model
WITH unmatched AS (
    SELECT *
    FROM `{project}.{dataset}.hhs_tokenized`
    WHERE ssn_token NOT IN (SELECT ssn_token FROM `{project}.{dataset}.entity_master` WHERE ssn_token IS NOT NULL)
),
candidates AS (
    SELECT
        a.name_hash AS name_a,
        b.name_hash AS name_b,
        a.dob_token AS dob_a,
        b.dob_token AS dob_b,
        a.address_hash AS addr_a,
        b.address_hash AS addr_b,
        -- Fellegi-Sunter weight calculation
        (CASE WHEN a.name_hash = b.name_hash THEN 3.0 ELSE -1.0 END) +
        (CASE WHEN a.dob_token = b.dob_token THEN 4.0 ELSE -2.0 END) +
        (CASE WHEN a.address_hash = b.address_hash THEN 2.0 ELSE -0.5 END) AS match_weight
    FROM unmatched a
    CROSS JOIN `{project}.{dataset}.dmv_tokenized` b
    WHERE a.name_hash = b.name_hash OR a.dob_token = b.dob_token
)
SELECT *
FROM candidates
WHERE match_weight >= 5.0  -- High-confidence threshold
"""


def run_entity_resolution(project: str, dataset: str):
    """Execute the full entity resolution pipeline."""
    client = bigquery.Client(project=project)

    # Step 1: Deterministic matching
    logger.info("Running deterministic entity resolution (exact SSN token match)...")
    job = client.query(DETERMINISTIC_SQL.format(project=project, dataset=dataset))
    result = job.result()
    logger.info("Deterministic matches: %d entities created", result.total_rows)

    # Step 2: Probabilistic matching
    logger.info("Running probabilistic entity resolution (Fellegi-Sunter)...")
    job = client.query(PROBABILISTIC_SQL.format(project=project, dataset=dataset))
    result = job.result()
    logger.info("Probabilistic candidates: %d pairs evaluated", result.total_rows)

    logger.info("Entity resolution complete")


def main():
    parser = argparse.ArgumentParser(description="Run cross-agency entity resolution")
    parser.add_argument("--project", required=True)
    parser.add_argument("--dataset", default="fraud_analytics")
    args = parser.parse_args()

    run_entity_resolution(args.project, args.dataset)


if __name__ == "__main__":
    main()
