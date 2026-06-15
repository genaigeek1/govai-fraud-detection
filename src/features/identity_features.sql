-- =============================================================================
-- Cross-Agency Identity Consistency Features
-- Signals derived from entity resolution across HHS, DMV, Labor, DPS
-- =============================================================================

-- Shared address clustering: multiple beneficiaries at same address
CREATE OR REPLACE TABLE `{project}.fraud_analytics.identity_features` AS
WITH address_clusters AS (
    SELECT
        address_hash,
        COUNT(DISTINCT entity_id) AS entities_at_address,
        ARRAY_AGG(DISTINCT agency_code) AS agencies_present
    FROM (
        SELECT entity_id, address_hash, 'HHS' AS agency_code
        FROM `{project}.fraud_analytics.entity_master`
        WHERE entity_type = 'BENEFICIARY' AND address_hash IS NOT NULL
    )
    GROUP BY address_hash
),
entity_agency_count AS (
    SELECT
        entity_id,
        COUNT(DISTINCT source_agencies) AS agency_count,
        source_record_count
    FROM `{project}.fraud_analytics.entity_master`,
    UNNEST(source_agencies) AS source_agencies
    GROUP BY entity_id, source_record_count
),
identity_mismatches AS (
    -- Detect cases where name/DOB from one agency doesn't match another
    SELECT
        e1.entity_id,
        CASE
            WHEN e1.name_hash != e2.name_hash AND e1.ssn_token = e2.ssn_token THEN 1.0
            WHEN e1.dob_token != e2.dob_token AND e1.ssn_token = e2.ssn_token THEN 0.8
            ELSE 0.0
        END AS identity_mismatch_score
    FROM `{project}.fraud_analytics.entity_master` e1
    JOIN `{project}.fraud_analytics.entity_master` e2
        ON e1.ssn_token = e2.ssn_token
        AND e1.entity_id != e2.entity_id
)
SELECT
    em.entity_id,
    COALESCE(ac.entities_at_address, 0) AS shared_address_count,
    COALESCE(eac.agency_count, 1) AS agency_count,
    COALESCE(im.identity_mismatch_score, 0.0) AS identity_mismatch_score,
    -- Synthetic identity flag: high address sharing + mismatches
    CASE
        WHEN ac.entities_at_address > 5 AND im.identity_mismatch_score > 0.5 THEN TRUE
        ELSE FALSE
    END AS synthetic_identity_flag
FROM `{project}.fraud_analytics.entity_master` em
LEFT JOIN address_clusters ac ON em.address_hash = ac.address_hash
LEFT JOIN entity_agency_count eac ON em.entity_id = eac.entity_id
LEFT JOIN identity_mismatches im ON em.entity_id = im.entity_id;
