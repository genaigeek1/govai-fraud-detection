###############################################################################
# Spanner Graph — Fraud Network Entity Graph
###############################################################################

resource "google_spanner_instance" "fraud_graph" {
  name         = "fraud-graph"
  config       = "regional-${var.region}"
  display_name = "Fraud Graph Analytics"
  num_nodes    = var.environment == "prod" ? 3 : 1

  labels = {
    environment = var.environment
  }
}

resource "google_spanner_database" "fraud_network" {
  instance = google_spanner_instance.fraud_graph.name
  name     = "fraud-network"

  database_dialect = "GOOGLE_STANDARD_SQL"

  deletion_protection = var.environment == "prod"

  # Graph schema is applied via src/graph/spanner_graph_schema.sql
  # after Terraform provisioning
}
