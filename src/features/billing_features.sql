-- =============================================================================
-- Provider Billing Features
-- Fraud signals derived from claims billing patterns
-- =============================================================================

-- Billing velocity: claims per provider per day vs peer benchmark
CREATE OR REPLACE TABLE `{project}.fraud_analytics.billing_velocity_features` AS
WITH daily_volume AS (
    SELECT
        provider_npi,
        provider_specialty,
        claim_date,
        COUNT(*) AS daily_claims,
        SUM(claim_amount) AS daily_billed,
        COUNT(DISTINCT beneficiary_token) AS unique_patients
    FROM `{project}.fraud_analytics.medicaid_claims`
    WHERE claim_date BETWEEN '{start_date}' AND '{end_date}'
    GROUP BY provider_npi, provider_specialty, claim_date
),
peer_benchmarks AS (
    SELECT
        provider_specialty,
        PERCENTILE_CONT(daily_claims, 0.5) OVER (PARTITION BY provider_specialty) AS median_daily_claims,
        PERCENTILE_CONT(daily_claims, 0.95) OVER (PARTITION BY provider_specialty) AS p95_daily_claims,
        PERCENTILE_CONT(daily_billed, 0.5) OVER (PARTITION BY provider_specialty) AS median_daily_billed,
        PERCENTILE_CONT(daily_billed, 0.95) OVER (PARTITION BY provider_specialty) AS p95_daily_billed
    FROM daily_volume
),
rolling AS (
    SELECT
        dv.*,
        AVG(daily_claims) OVER (
            PARTITION BY dv.provider_npi ORDER BY claim_date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) AS avg_claims_7d,
        AVG(daily_claims) OVER (
            PARTITION BY dv.provider_npi ORDER BY claim_date ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
        ) AS avg_claims_30d,
        pb.median_daily_claims,
        pb.p95_daily_claims
    FROM daily_volume dv
    LEFT JOIN peer_benchmarks pb ON dv.provider_specialty = pb.provider_specialty
)
SELECT
    provider_npi,
    claim_date AS feature_date,
    daily_claims,
    avg_claims_7d AS billing_velocity_7d,
    avg_claims_30d AS billing_velocity_30d,
    -- Peer ratio: how many times above median
    SAFE_DIVIDE(avg_claims_7d, median_daily_claims) AS peer_ratio,
    -- Flag if consistently above P95
    CASE WHEN avg_claims_7d > p95_daily_claims THEN TRUE ELSE FALSE END AS velocity_anomaly_flag
FROM rolling;


-- Upcoding detection: E&M code distribution vs specialty norm
CREATE OR REPLACE TABLE `{project}.fraud_analytics.upcoding_features` AS
WITH em_distribution AS (
    SELECT
        provider_npi,
        provider_specialty,
        CASE
            WHEN pc IN ('99211', '99201') THEN 'Level_1'
            WHEN pc IN ('99212', '99202') THEN 'Level_2'
            WHEN pc IN ('99213', '99203') THEN 'Level_3'
            WHEN pc IN ('99214', '99204') THEN 'Level_4'
            WHEN pc IN ('99215', '99205') THEN 'Level_5'
        END AS em_level,
        COUNT(*) AS code_count
    FROM `{project}.fraud_analytics.medicaid_claims`,
    UNNEST(procedure_codes) AS pc
    WHERE pc IN ('99211','99212','99213','99214','99215','99201','99202','99203','99204','99205')
    GROUP BY provider_npi, provider_specialty, em_level
),
provider_totals AS (
    SELECT provider_npi, SUM(code_count) AS total_em FROM em_distribution GROUP BY provider_npi
),
specialty_norms AS (
    SELECT
        provider_specialty,
        em_level,
        AVG(SAFE_DIVIDE(code_count, total_em)) AS norm_pct
    FROM em_distribution
    JOIN provider_totals USING (provider_npi)
    GROUP BY provider_specialty, em_level
)
SELECT
    ed.provider_npi,
    ed.provider_specialty,
    -- Upcoding score: excess proportion in Level 4+5 vs specialty norm
    SUM(CASE WHEN ed.em_level IN ('Level_4', 'Level_5')
        THEN SAFE_DIVIDE(ed.code_count, pt.total_em) - COALESCE(sn.norm_pct, 0)
        ELSE 0
    END) AS upcoding_score
FROM em_distribution ed
JOIN provider_totals pt ON ed.provider_npi = pt.provider_npi
LEFT JOIN specialty_norms sn ON ed.provider_specialty = sn.provider_specialty AND ed.em_level = sn.em_level
GROUP BY ed.provider_npi, ed.provider_specialty;
