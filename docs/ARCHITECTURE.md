# Architecture Deep-Dive

## System Overview

GovAI Fraud Detection is a **four-layer architecture** designed for SLED fraud analytics:

```
┌──────────────────────────────────────────────────────────────────────┐
│                    RISK & INVESTIGATION                              │
│   SHAP Explainability │ Gemini Case Narratives │ Looker Dashboards  │
├──────────────────────────────────────────────────────────────────────┤
│                      AI/ML LAYER                                     │
│   Isolation Forest │ XGBoost │ Autoencoder │ Graph Neural Network   │
├──────────────────────────────────────────────────────────────────────┤
│                   GRAPH + FEATURES                                   │
│   Entity Resolution │ Spanner Graph │ Feature Store │ Fraud Signals │
├──────────────────────────────────────────────────────────────────────┤
│                 DATA FOUNDATION (BigQuery)                            │
│   HHS Claims │ DMV Identity │ Labor/UI │ DPS │ DYS                  │
├──────────────────────────────────────────────────────────────────────┤
│                    INGESTION + GOVERNANCE                            │
│   PII Tokenization (Cloud DLP) │ Schema Validation │ Audit Trail    │
└──────────────────────────────────────────────────────────────────────┘
```

## Why This Architecture

### Problem: Cross-Agency Fraud Blindness

Traditional fraud detection operates within a single agency's data silo:
- HHS catches billing anomalies but misses identity fraud
- DMV catches document fraud but doesn't see claims patterns
- Labor catches claimant fraud but misses provider collusion

Fraud rings operate **across** agencies. A synthetic identity created at DMV
becomes a beneficiary at HHS and a claimant at Labor. You cannot catch this
from inside any single silo.

### Solution: One Governed Data Foundation + Entity Resolution

This architecture:
1. **Brings all agency data into BigQuery** with consistent PII tokenization
2. **Resolves entities across agencies** without sharing raw PII
3. **Builds a property graph** (Spanner Graph) of all relationships
4. **Runs multi-model ML** on unified features
5. **Explains every score** with SHAP + graph context

## Data Flow

```
Agency CSVs/APIs → Cloud DLP (PII tokenization) → BigQuery Raw Zone
    → Schema validation → Curated Zone
    → Entity resolution (deterministic + probabilistic) → Master Zone
    → Feature engineering → Feature Zone
    → ML models (Isolation Forest + XGBoost + Autoencoder)
    → Spanner Graph (entity relationships + collusion queries)
    → Ensemble risk scoring
    → SHAP explainability + Gemini case narratives
    → Looker dashboards + case management
```

## Security & Compliance

- **PII never leaves tokenized form** — Cloud DLP deterministic encryption
- **Agency data isolation** — BigQuery row-level security per agency
- **FedRAMP-authorized** GCP services throughout
- **Audit trail** — immutable raw zone preserves original data
- **HIPAA-aligned** — Medicaid claims handled per BAA requirements
- **Explainability** — every risk score has SHAP attribution (legal defensibility)
