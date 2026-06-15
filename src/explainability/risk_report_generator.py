"""
Risk Report Generator
Uses Gemini to produce investigation-ready narratives from
structured fraud signals and graph context.
"""

import logging

from google.cloud import bigquery
from vertexai.generative_models import GenerativeModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

INVESTIGATION_PROMPT = """You are a fraud investigator writing a case narrative for a
state Medicaid Fraud Control Unit (MFCU) or Special Investigations Unit (SIU).

Based on the structured fraud signals below, write a clear, factual investigation
summary that an analyst can use to initiate a case. Use specific numbers from the data.

Format:
1. SUBJECT SUMMARY — Who is being investigated (provider/beneficiary/ring)
2. ANOMALY SUMMARY — What was detected and why it's suspicious
3. EVIDENCE POINTS — Specific data points supporting the case
4. GRAPH RELATIONSHIPS — Network connections that suggest coordination
5. RECOMMENDED NEXT STEPS — Specific investigative actions

Be factual and precise. Do not speculate beyond what the data supports.
Reference specific claim IDs, NPIs, and amounts where available.
"""


class RiskReportGenerator:
    """Generates AI investigation narratives from fraud signals."""

    def __init__(self, project: str, model_name: str = "gemini-2.5-flash"):
        self.project = project
        self.bq_client = bigquery.Client(project=project)
        self.model = GenerativeModel(model_name)

    def generate_report(self, entity_id: str) -> str:
        """Generate an investigation narrative for a flagged entity."""
        # Gather evidence
        risk_data = self._fetch_risk_data(entity_id)
        claims_data = self._fetch_claims_summary(entity_id)
        graph_data = self._fetch_graph_context(entity_id)

        context = f"""
RISK SCORE DATA:
{risk_data}

CLAIMS SUMMARY:
{claims_data}

GRAPH RELATIONSHIPS:
{graph_data}
"""

        response = self.model.generate_content(INVESTIGATION_PROMPT + "\n\n" + context)
        return response.text

    def _fetch_risk_data(self, entity_id: str) -> str:
        sql = f"""
        SELECT * FROM `{self.project}.fraud_analytics.risk_scores`
        WHERE entity_id = '{entity_id}'
        """
        rows = list(self.bq_client.query(sql).result())
        return str([dict(r) for r in rows]) if rows else "No risk data"

    def _fetch_claims_summary(self, entity_id: str) -> str:
        sql = f"""
        SELECT
            provider_npi,
            COUNT(*) AS claim_count,
            SUM(claim_amount) AS total_billed,
            MIN(claim_date) AS first_claim,
            MAX(claim_date) AS last_claim,
            ARRAY_AGG(DISTINCT procedure_codes IGNORE NULLS LIMIT 10) AS top_procedures
        FROM `{self.project}.fraud_analytics.medicaid_claims` mc
        JOIN `{self.project}.fraud_analytics.entity_master` em
            ON mc.beneficiary_token = em.ssn_token
        WHERE em.entity_id = '{entity_id}'
        GROUP BY provider_npi
        """
        rows = list(self.bq_client.query(sql).result())
        return str([dict(r) for r in rows]) if rows else "No claims data"

    def _fetch_graph_context(self, entity_id: str) -> str:
        sql = f"""
        SELECT * FROM `{self.project}.fraud_analytics.network_features`
        WHERE entity_id = '{entity_id}' OR provider_npi IN (
            SELECT npi FROM `{self.project}.fraud_analytics.entity_master`
            WHERE entity_id = '{entity_id}'
        )
        """
        rows = list(self.bq_client.query(sql).result())
        return str([dict(r) for r in rows]) if rows else "No graph data"
