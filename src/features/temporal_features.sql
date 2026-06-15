-- =============================================================================
-- Temporal Anomaly Features
-- Time-pattern signals: after-hours billing, weekend spikes, geographic impossibility
-- =============================================================================

CREATE OR REPLACE TABLE `{project}.fraud_analytics.temporal_features` AS
WITH claim_times AS (
    SELECT
        provider_npi,
        beneficiary_token,
        claim_id,
        claim_date,
        claim_amount,
        place_of_service,
        beneficiary_zip,
        provider_zip,
        -- After-hours flag (assuming 8am-6pm as standard)
        CASE
            WHEN EXTRACT(HOUR FROM TIMESTAMP(claim_date)) < 8
              OR EXTRACT(HOUR FROM TIMESTAMP(claim_date)) > 18
            THEN TRUE
            ELSE FALSE
        END AS after_hours,
        -- Weekend flag
        CASE
            WHEN EXTRACT(DAYOFWEEK FROM claim_date) IN (1, 7) THEN TRUE
            ELSE FALSE
        END AS weekend_claim
    FROM `{project}.fraud_analytics.medicaid_claims`
),
provider_temporal AS (
    SELECT
        provider_npi,
        -- After-hours billing percentage
        SAFE_DIVIDE(
            COUNTIF(after_hours),
            COUNT(*)
        ) AS after_hours_pct,
        -- Weekend billing percentage
        SAFE_DIVIDE(
            COUNTIF(weekend_claim),
            COUNT(*)
        ) AS weekend_pct,
        COUNT(*) AS total_claims
    FROM claim_times
    GROUP BY provider_npi
),
-- Geographic impossibility: same beneficiary billed by providers in
-- different ZIP codes on the same day
geographic_anomalies AS (
    SELECT
        beneficiary_token,
        claim_date,
        COUNT(DISTINCT provider_zip) AS provider_zips_same_day,
        CASE
            WHEN COUNT(DISTINCT provider_zip) > 2 THEN TRUE
            ELSE FALSE
        END AS geographic_anomaly_flag
    FROM claim_times
    WHERE provider_zip IS NOT NULL
    GROUP BY beneficiary_token, claim_date
    HAVING COUNT(DISTINCT provider_zip) > 1
),
-- Duplicate claim detection: same provider-patient-date-procedure
duplicate_claims AS (
    SELECT
        provider_npi,
        beneficiary_token,
        claim_date,
        pc,
        COUNT(*) AS duplicate_count
    FROM `{project}.fraud_analytics.medicaid_claims`,
    UNNEST(procedure_codes) AS pc
    GROUP BY provider_npi, beneficiary_token, claim_date, pc
    HAVING COUNT(*) > 1
)
SELECT
    pt.provider_npi,
    pt.after_hours_pct,
    pt.weekend_pct,
    COALESCE(ga_count.anomaly_count, 0) AS geographic_anomaly_count,
    COALESCE(dc_count.duplicate_claim_count, 0) AS duplicate_claim_count
FROM provider_temporal pt
LEFT JOIN (
    SELECT provider_npi, COUNT(*) AS anomaly_count
    FROM claim_times ct
    JOIN geographic_anomalies ga ON ct.beneficiary_token = ga.beneficiary_token AND ct.claim_date = ga.claim_date
    GROUP BY provider_npi
) ga_count ON pt.provider_npi = ga_count.provider_npi
LEFT JOIN (
    SELECT provider_npi, SUM(duplicate_count - 1) AS duplicate_claim_count
    FROM duplicate_claims
    GROUP BY provider_npi
) dc_count ON pt.provider_npi = dc_count.provider_npi;
