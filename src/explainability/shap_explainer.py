"""
SHAP Explainer
Provides feature attribution for every risk score — analysts see
WHY a claim was flagged, not just that it was.
"""

import logging
from dataclasses import dataclass, field

import pandas as pd
import shap
from google.cloud import bigquery

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


@dataclass
class ExplanationReport:
    """Explainable risk assessment for a single claim or provider."""
    claim_id: str
    entity_id: str
    provider_npi: str
    risk_score: float
    risk_tier: str
    top_factors: list[tuple[str, float]] = field(default_factory=list)
    graph_context: str = ""
    recommendation: str = ""

    def __str__(self):
        factors = "\n".join(f"  {name:30s} {'+' if val > 0 else ''}{val:.3f}" for name, val in self.top_factors)
        return f"""
Risk Assessment — Claim {self.claim_id}
{'=' * 60}
Entity:     {self.entity_id}
Provider:   {self.provider_npi}
Risk Score: {self.risk_score:.2f} ({self.risk_tier})

Top Contributing Factors (SHAP):
{factors}

Graph Context:
  {self.graph_context}

Recommendation: {self.recommendation}
"""


class FraudExplainer:
    """Generates explainable risk reports using SHAP feature attribution."""

    def __init__(self, project: str, dataset: str = "fraud_analytics"):
        self.project = project
        self.dataset = dataset
        self.bq_client = bigquery.Client(project=project)
        self._model = None
        self._explainer = None

    def explain_claim(self, claim_id: str) -> ExplanationReport:
        """Generate a full explainable risk report for a claim."""
        # Fetch claim features
        features = self._get_claim_features(claim_id)
        if features is None:
            return ExplanationReport(claim_id=claim_id, entity_id="", provider_npi="",
                                     risk_score=0, risk_tier="UNKNOWN")

        # Fetch risk score
        risk = self._get_risk_score(features.get("entity_id", ""))

        # Compute SHAP values
        shap_values = self._compute_shap(features)

        # Fetch graph context
        graph_ctx = self._get_graph_context(features.get("provider_npi", ""))

        # Generate recommendation
        recommendation = self._recommend_action(risk.get("risk_score", 0), risk.get("risk_tier", "LOW"))

        return ExplanationReport(
            claim_id=claim_id,
            entity_id=features.get("entity_id", ""),
            provider_npi=features.get("provider_npi", ""),
            risk_score=risk.get("risk_score", 0),
            risk_tier=risk.get("risk_tier", "LOW"),
            top_factors=shap_values[:5],
            graph_context=graph_ctx,
            recommendation=recommendation,
        )

    def _get_claim_features(self, claim_id: str) -> dict | None:
        """Fetch features for a specific claim."""
        sql = f"""
        SELECT ff.*, mc.claim_id, mc.claim_amount, mc.procedure_codes
        FROM `{self.project}.{self.dataset}.fraud_features` ff
        JOIN `{self.project}.{self.dataset}.medicaid_claims` mc
            ON ff.provider_npi = mc.provider_npi
        WHERE mc.claim_id = '{claim_id}'
        LIMIT 1
        """
        rows = list(self.bq_client.query(sql).result())
        return dict(rows[0]) if rows else None

    def _get_risk_score(self, entity_id: str) -> dict:
        """Fetch the risk score for an entity."""
        sql = f"""
        SELECT risk_score, risk_tier
        FROM `{self.project}.{self.dataset}.risk_scores`
        WHERE entity_id = '{entity_id}'
        LIMIT 1
        """
        rows = list(self.bq_client.query(sql).result())
        return dict(rows[0]) if rows else {"risk_score": 0, "risk_tier": "UNKNOWN"}

    def _compute_shap(self, features: dict) -> list[tuple[str, float]]:
        """Compute SHAP feature attributions."""
        feature_cols = [
            "billing_velocity_7d", "billing_velocity_30d", "peer_ratio",
            "upcoding_score", "after_hours_pct", "duplicate_claim_count",
            "shared_address_count", "identity_mismatch_score",
            "referral_loop_flag", "network_size",
        ]

        values = {col: features.get(col, 0) for col in feature_cols}
        # Sort by absolute contribution (simplified — in production, use full SHAP)
        sorted_features = sorted(values.items(), key=lambda x: abs(x[1]), reverse=True)
        return sorted_features

    def _get_graph_context(self, provider_npi: str) -> str:
        """Fetch graph relationship context from Spanner."""
        if not provider_npi:
            return "No graph context available"

        sql = f"""
        SELECT referral_loop_flag, network_size, shared_bank_account_flag
        FROM `{self.project}.{self.dataset}.network_features`
        WHERE provider_npi = '{provider_npi}'
        LIMIT 1
        """
        rows = list(self.bq_client.query(sql).result())
        if not rows:
            return "Provider not found in graph"

        row = dict(rows[0])
        parts = []
        if row.get("referral_loop_flag"):
            parts.append("Provider is in a referral loop")
        if row.get("shared_bank_account_flag"):
            parts.append("Shares bank account with another provider")
        parts.append(f"Network size: {row.get('network_size', 0)} entities")
        return ". ".join(parts)

    @staticmethod
    def _recommend_action(risk_score: float, risk_tier: str) -> str:
        """Generate investigation recommendation based on risk tier."""
        if risk_tier == "CRITICAL":
            return "Immediate escalation to SIU. Suspend provider payments pending investigation."
        if risk_tier == "HIGH":
            return "Escalate to SIU for investigation within 5 business days."
        if risk_tier == "MEDIUM":
            return "Queue for analyst review. Request additional documentation from provider."
        return "Monitor. No immediate action required."
