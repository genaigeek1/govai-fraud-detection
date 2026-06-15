"""
Network Features
Extracts graph-derived fraud signals from Spanner Graph
for use in the ML feature store.
"""

import logging

from google.cloud import spanner

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


NETWORK_FEATURES_QUERY = """
GRAPH FraudGraph
MATCH (p:Provider)
OPTIONAL MATCH (p)-[:REFERS_TO]->(referred:Provider)
OPTIONAL MATCH (p)-[:BILLS_FOR]->(b:Beneficiary)
OPTIONAL MATCH (p)-[:DEPOSITS_TO]->(acct:BankAccount)<-[:DEPOSITS_TO]-(other:Provider)
LET
    referral_out_degree = COUNT(DISTINCT referred.npi),
    patient_count = COUNT(DISTINCT b.entity_id),
    shared_account_providers = COUNT(DISTINCT other.npi)
RETURN
    p.npi AS provider_npi,
    referral_out_degree,
    patient_count,
    shared_account_providers,
    -- Referral loop flag: provider appears in a 3-node cycle
    EXISTS {
        MATCH (p)-[:REFERS_TO]->(p2:Provider)-[:REFERS_TO]->(p3:Provider)-[:REFERS_TO]->(p)
    } AS referral_loop_flag,
    -- Network size: total entities within 2 hops
    referral_out_degree + patient_count AS network_size,
    -- Shared bank account flag
    shared_account_providers > 0 AS shared_bank_account_flag
"""


class NetworkFeatureExtractor:
    """Extracts graph-based fraud features from Spanner Graph."""

    def __init__(self, project: str, instance: str = "fraud-graph", database: str = "fraud-network"):
        self.client = spanner.Client(project=project)
        self.instance = self.client.instance(instance)
        self.database = self.instance.database(database)

    def extract_features(self) -> list[dict]:
        """Run graph feature extraction query and return results."""
        logger.info("Extracting network features from Spanner Graph")

        results = []
        with self.database.snapshot() as snapshot:
            rows = snapshot.execute_sql(NETWORK_FEATURES_QUERY)
            for row in rows:
                results.append({
                    "provider_npi": row[0],
                    "referral_out_degree": row[1],
                    "patient_count": row[2],
                    "shared_account_providers": row[3],
                    "referral_loop_flag": row[4],
                    "network_size": row[5],
                    "shared_bank_account_flag": row[6],
                })

        logger.info("Extracted network features for %d providers", len(results))
        return results
