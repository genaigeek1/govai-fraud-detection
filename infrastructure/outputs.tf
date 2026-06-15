output "bigquery_dataset" {
  description = "BigQuery dataset for fraud analytics"
  value       = google_bigquery_dataset.fraud.dataset_id
}

output "spanner_instance" {
  description = "Spanner Graph instance name"
  value       = google_spanner_instance.fraud_graph.name
}

output "spanner_database" {
  description = "Spanner Graph database name"
  value       = google_spanner_database.fraud_network.name
}

output "storage_bucket" {
  description = "GCS bucket for model artifacts"
  value       = google_storage_bucket.fraud_artifacts.url
}

output "service_account_email" {
  description = "Pipeline service account"
  value       = google_service_account.fraud_pipeline.email
}
