###############################################################################
# GovAI Fraud Detection — Core Infrastructure
# BigQuery, Vertex AI, Cloud DLP, IAM
###############################################################################

terraform {
  required_version = ">= 1.5"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# -----------------------------------------------------------------------------
# BigQuery — Fraud Analytics Dataset
# -----------------------------------------------------------------------------
resource "google_bigquery_dataset" "fraud" {
  dataset_id    = "fraud_analytics"
  friendly_name = "GovAI Fraud Analytics"
  description   = "Unified fraud detection: claims, entities, features, risk scores"
  location      = var.bq_location

  labels = {
    environment = var.environment
    team        = "fraud-analytics"
    sensitivity = "high"
  }
}

resource "google_bigquery_table" "medicaid_claims" {
  dataset_id          = google_bigquery_dataset.fraud.dataset_id
  table_id            = "medicaid_claims"
  deletion_protection = true

  time_partitioning {
    type  = "DAY"
    field = "claim_date"
  }

  clustering = ["agency_code", "provider_npi", "severity_flag"]

  schema = file("${path.module}/schemas/medicaid_claims.json")
}

resource "google_bigquery_table" "entity_master" {
  dataset_id          = google_bigquery_dataset.fraud.dataset_id
  table_id            = "entity_master"
  deletion_protection = true

  clustering = ["entity_type", "resolution_method"]

  schema = file("${path.module}/schemas/entity_master.json")
}

resource "google_bigquery_table" "risk_scores" {
  dataset_id          = google_bigquery_dataset.fraud.dataset_id
  table_id            = "risk_scores"
  deletion_protection = false

  time_partitioning {
    type  = "DAY"
    field = "scored_at"
  }

  schema = <<-EOF
  [
    {"name": "claim_id",        "type": "STRING",   "mode": "REQUIRED"},
    {"name": "entity_id",       "type": "STRING",   "mode": "REQUIRED"},
    {"name": "provider_npi",    "type": "STRING",   "mode": "NULLABLE"},
    {"name": "risk_score",      "type": "FLOAT64",  "mode": "REQUIRED", "description": "0.0 to 1.0 ensemble score"},
    {"name": "risk_tier",       "type": "STRING",   "mode": "REQUIRED", "description": "CRITICAL, HIGH, MEDIUM, LOW"},
    {"name": "top_factors",     "type": "STRING",   "mode": "REPEATED", "description": "SHAP top contributing features"},
    {"name": "model_version",   "type": "STRING",   "mode": "REQUIRED"},
    {"name": "scored_at",       "type": "TIMESTAMP","mode": "REQUIRED"},
    {"name": "graph_context",   "type": "STRING",   "mode": "NULLABLE", "description": "Spanner Graph relationship summary"},
    {"name": "recommendation",  "type": "STRING",   "mode": "NULLABLE"}
  ]
  EOF
}

resource "google_bigquery_table" "fraud_features" {
  dataset_id          = google_bigquery_dataset.fraud.dataset_id
  table_id            = "fraud_features"
  deletion_protection = false

  time_partitioning {
    type  = "DAY"
    field = "feature_date"
  }

  schema = <<-EOF
  [
    {"name": "entity_id",               "type": "STRING",   "mode": "REQUIRED"},
    {"name": "provider_npi",            "type": "STRING",   "mode": "NULLABLE"},
    {"name": "feature_date",            "type": "DATE",     "mode": "REQUIRED"},
    {"name": "billing_velocity_7d",     "type": "FLOAT64",  "mode": "NULLABLE"},
    {"name": "billing_velocity_30d",    "type": "FLOAT64",  "mode": "NULLABLE"},
    {"name": "peer_ratio",              "type": "FLOAT64",  "mode": "NULLABLE"},
    {"name": "upcoding_score",          "type": "FLOAT64",  "mode": "NULLABLE"},
    {"name": "after_hours_pct",         "type": "FLOAT64",  "mode": "NULLABLE"},
    {"name": "duplicate_claim_count",   "type": "INT64",    "mode": "NULLABLE"},
    {"name": "shared_address_count",    "type": "INT64",    "mode": "NULLABLE"},
    {"name": "referral_loop_flag",      "type": "BOOLEAN",  "mode": "NULLABLE"},
    {"name": "geographic_anomaly_flag", "type": "BOOLEAN",  "mode": "NULLABLE"},
    {"name": "identity_mismatch_score", "type": "FLOAT64",  "mode": "NULLABLE"},
    {"name": "agency_count",            "type": "INT64",    "mode": "NULLABLE"}
  ]
  EOF
}

# -----------------------------------------------------------------------------
# Cloud Storage — Model Artifacts & Raw Data
# -----------------------------------------------------------------------------
resource "google_storage_bucket" "fraud_artifacts" {
  name          = "${var.project_id}-fraud-analytics"
  location      = var.region
  force_destroy = false

  uniform_bucket_level_access = true

  versioning {
    enabled = true
  }

  labels = {
    environment = var.environment
    sensitivity = "high"
  }
}

# -----------------------------------------------------------------------------
# IAM — Fraud Analytics Service Accounts
# -----------------------------------------------------------------------------
resource "google_service_account" "fraud_pipeline" {
  account_id   = "fraud-analytics-pipeline"
  display_name = "Fraud Analytics Pipeline"
  description  = "Service account for claims ingestion, entity resolution, and ML scoring"
}

resource "google_project_iam_member" "pipeline_bq" {
  project = var.project_id
  role    = "roles/bigquery.dataEditor"
  member  = "serviceAccount:${google_service_account.fraud_pipeline.email}"
}

resource "google_project_iam_member" "pipeline_vertex" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.fraud_pipeline.email}"
}

resource "google_project_iam_member" "pipeline_dlp" {
  project = var.project_id
  role    = "roles/dlp.user"
  member  = "serviceAccount:${google_service_account.fraud_pipeline.email}"
}

resource "google_project_iam_member" "pipeline_spanner" {
  project = var.project_id
  role    = "roles/spanner.databaseUser"
  member  = "serviceAccount:${google_service_account.fraud_pipeline.email}"
}

resource "google_project_iam_member" "pipeline_storage" {
  project = var.project_id
  role    = "roles/storage.objectAdmin"
  member  = "serviceAccount:${google_service_account.fraud_pipeline.email}"
}
