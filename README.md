<p align="center">
  <img src="docs/images/banner.svg" alt="GovAI Fraud Detection" width="100%"/>
</p>

<h1 align="center">GovAI Fraud Detection</h1>

<p align="center">
  <strong>Unified AI + Data Reference Architecture for SLED Fraud, Waste &amp; Abuse Analytics</strong>
</p>

<p align="center">
  <a href="#architecture"><img src="https://img.shields.io/badge/Platform-Google_Cloud-4285F4?logo=google-cloud&logoColor=white" alt="Google Cloud"/></a>
  <a href="#entity-resolution"><img src="https://img.shields.io/badge/Graph-Spanner_Graph-7B1FA2?logo=google-cloud&logoColor=white" alt="Spanner Graph"/></a>
  <a href="#anomaly-detection"><img src="https://img.shields.io/badge/ML-Vertex_AI-F9AB00?logo=google-cloud&logoColor=white" alt="Vertex AI"/></a>
  <a href="#explainable-risk-scoring"><img src="https://img.shields.io/badge/AI-Gemini_2.5-8E75B2?logo=google&logoColor=white" alt="Gemini"/></a>
  <a href="#"><img src="https://img.shields.io/badge/License-Apache_2.0-green.svg" alt="License"/></a>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> •
  <a href="#architecture">Architecture</a> •
  <a href="#notebooks">Notebooks</a> •
  <a href="#deployment">Deploy</a> •
  <a href="#proven-engagements">Production Use</a>
</p>

---

## The Problem

State-administered programs carry the largest fraud and improper-payment exposure in government. In **FY2025**, federal programs reported roughly **$186B in improper payments** — Medicaid and Medicare alone accounted for ~$94B, and unemployment insurance ran a **~14.9% improper-payment rate**.

Because Medicaid, UI, SNAP, and other high-exposure programs are administered by the states, the strongest fraud-analytics demand sits in a clear set of SLED agencies:

| Agency | Fraud Domain | Exposure |
|--------|-------------|----------|
| **State HHS / Medicaid** | Provider billing, eligibility, benefits fraud (FWA) | Highest — reinforced by federal revalidation mandates |
| **State Labor / UI** | Claimant and synthetic-identity fraud | High — ongoing pandemic-era recovery |
| **DMV / Motor Vehicles** | Identity and document fraud | Root of most downstream benefits fraud |
| **State Education & DOT** | Grant, financial-aid, and procurement integrity | Emerging, lower-volume |
| **DPS / Public Safety** | Document integrity, identity verification | Cross-agency enabler |
| **DYS / Youth Services** | Citizen-services extension of benefits architecture | Growing |

> **The core challenge:** Each agency stores claims, eligibility, payment, and identity data in silos. Fraud rings operate *across* agencies. You can't catch cross-program collusion from inside a single silo.

---

## The Solution

**GovAI Fraud Detection** is a unified AI + data reference architecture that collapses siloed claims, eligibility, payment, and identity data into **one governed data foundation**, then layers AI/ML on top:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        GOVAI FRAUD DETECTION                                │
│                                                                             │
│   Claims + Eligibility + Payments + Identity                                │
│           ↓                                                                 │
│   Governed Data Foundation (BigQuery)                                       │
│           ↓                                                                 │
│   Entity Resolution → Anomaly Detection → Network/Graph Analytics           │
│           ↓                                                                 │
│   Explainable Risk Scoring → Analyst Investigation → Case Management        │
│                                                                             │
│   One reusable architecture across agencies.                                │
│   Repeatable and commercially scalable.                                     │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Architecture

```mermaid
graph TB
    subgraph SOURCES["🏛️ Agency Data Sources"]
        HHS[("HHS / Medicaid<br/>Claims · Eligibility<br/>Provider enrollment")]
        DMV[("DMV<br/>Identity · Licensing<br/>Document records")]
        DPS[("DPS<br/>Identity verification<br/>Background checks")]
        LABOR[("Labor / UI<br/>Claimant records<br/>Wage data")]
        DYS[("DYS<br/>Youth services<br/>Benefits records")]
    end

    subgraph FOUNDATION["🏗️ Governed Data Foundation — BigQuery"]
        RAW["Raw Zone<br/>Agency-partitioned ingestion"]
        CLEAN["Curated Zone<br/>Standardized schemas<br/>PII tokenization"]
        MASTER["Master Entity Store<br/>Cross-agency golden records"]
        FEATURE["Feature Store<br/>Fraud signal features"]
    end

    subgraph AIML["🤖 AI/ML Layer — Vertex AI"]
        ER["Entity Resolution<br/>Record linkage across agencies"]
        ANOMALY["Anomaly Detection<br/>Unsupervised + supervised models"]
        GRAPH["Network/Graph Analytics<br/>Spanner Graph collusion rings"]
        NLP["Document Intelligence<br/>Gemini claims/form analysis"]
    end

    subgraph RISK["🎯 Risk & Investigation"]
        SCORE["Explainable Risk Scoring<br/>SHAP + feature attribution"]
        CASE["Case Management<br/>Analyst investigation queue"]
        REPORT["Compliance Reporting<br/>Federal audit evidence"]
        DASH["Executive Dashboards<br/>Looker real-time metrics"]
    end

    HHS & DMV & DPS & LABOR & DYS --> RAW
    RAW --> CLEAN
    CLEAN --> MASTER
    MASTER --> FEATURE
    FEATURE --> ER & ANOMALY & GRAPH & NLP
    ER --> SCORE
    ANOMALY --> SCORE
    GRAPH --> SCORE
    NLP --> SCORE
    SCORE --> CASE & REPORT & DASH

    style SOURCES fill:#E8F0FE,stroke:#4285F4
    style FOUNDATION fill:#E6F4EA,stroke:#34A853
    style AIML fill:#F3E8FD,stroke:#8E75B2
    style RISK fill:#FCE8E6,stroke:#EA4335
```

---

## How It Works

### 1. Governed Data Foundation

All agency data lands in BigQuery with consistent governance — PII tokenization, access controls, and lineage tracking. The data zones enforce quality gates:

```mermaid
graph LR
    subgraph ZONES["BigQuery Data Zones"]
        RAW["🔴 Raw Zone<br/>As-received from agency<br/>Immutable audit trail"]
        CURATED["🟡 Curated Zone<br/>Standardized schemas<br/>PII tokenized (DLP API)"]
        MASTER["🟢 Master Zone<br/>Entity-resolved records<br/>Cross-agency golden view"]
        FEATURES["🔵 Feature Zone<br/>ML-ready signals<br/>Temporal aggregations"]
    end

    RAW -->|"Validation<br/>Schema conformance"| CURATED
    CURATED -->|"Entity resolution<br/>Deduplication"| MASTER
    MASTER -->|"Feature engineering<br/>Signal extraction"| FEATURES

    style RAW fill:#FFEBEE,stroke:#D32F2F
    style CURATED fill:#FFF8E1,stroke:#F9A825
    style MASTER fill:#E8F5E9,stroke:#388E3C
    style FEATURES fill:#E3F2FD,stroke:#1976D2
```

```sql
-- PII tokenization using Cloud DLP before analytics
SELECT
    DLP_DETERMINISTIC_ENCRYPT(
        ssn, 'projects/p/locations/us/keyRings/fraud/cryptoKeys/pii'
    ) AS ssn_token,
    DLP_DETERMINISTIC_ENCRYPT(
        dob, 'projects/p/locations/us/keyRings/fraud/cryptoKeys/pii'
    ) AS dob_token,
    agency_code,
    claim_id,
    claim_amount,
    claim_date,
    provider_npi,
    diagnosis_codes,
    procedure_codes
FROM `project.fraud.raw_medicaid_claims`
```

### 2. Entity Resolution — Linking Records Across Agencies

The same person files Medicaid claims through HHS, holds a driver's license at DMV, and collects UI benefits through Labor. Entity resolution links these records **without sharing raw PII across agencies**:

```mermaid
sequenceDiagram
    participant HHS as 🏥 HHS/Medicaid
    participant DMV as 🚗 DMV
    participant UI as 💼 Labor/UI
    participant ER as 🔗 Entity Resolution
    participant Master as 📋 Master Entity

    HHS->>ER: Tokenized SSN + Name + DOB hash
    DMV->>ER: Tokenized SSN + DL# + Address hash
    UI->>ER: Tokenized SSN + Name + Employer hash
    ER->>ER: Probabilistic matching<br/>(Fellegi-Sunter model)
    ER->>Master: Golden entity record<br/>entity_id = E-00472891
    Note over Master: One person, one view,<br/>all agency touchpoints<br/>linked without sharing raw PII
```

| Method | When Used | Precision |
|--------|-----------|-----------|
| **Deterministic** | Exact SSN token match | Highest — direct link |
| **Probabilistic (Fellegi-Sunter)** | Name/DOB/Address fuzzy match | High — handles typos, maiden names |
| **Graph-based** | Shared addresses, phones, providers | Catches synthetic identities |

### 3. Anomaly Detection — Vertex AI

Multi-model ensemble trained on historical fraud patterns:

```mermaid
graph LR
    subgraph MODELS["Vertex AI Model Registry"]
        ISO["Isolation Forest<br/>Unsupervised outliers"]
        XGB["XGBoost<br/>Supervised fraud classifier"]
        AE["Autoencoder<br/>Claims pattern anomalies"]
        GNN["Graph Neural Network<br/>Collusion ring detection"]
    end

    subgraph SIGNALS["Fraud Signals"]
        S1["Billing velocity spikes"]
        S2["Provider-patient clustering"]
        S3["Duplicate claim patterns"]
        S4["Identity inconsistencies"]
        S5["Geographic impossibility"]
        S6["After-hours billing"]
    end

    S1 & S2 & S3 & S4 & S5 & S6 --> ISO & XGB & AE & GNN

    subgraph ENSEMBLE["Risk Score"]
        FINAL["Weighted Ensemble<br/>0.0 — 1.0 risk score"]
    end

    ISO & XGB & AE & GNN --> FINAL

    style MODELS fill:#F3E8FD,stroke:#8E75B2
    style SIGNALS fill:#FFF3E0,stroke:#FF6F00
    style ENSEMBLE fill:#FCE8E6,stroke:#EA4335
```

**Key fraud signals detected:**

| Signal | Description | Example |
|--------|-------------|---------|
| **Billing velocity** | Provider billing rate exceeds peer benchmarks | Physician bills 200+ patients/day |
| **Upcoding** | Systematic selection of higher-paying procedure codes | E&M code distribution shifted right vs. specialty norm |
| **Geographic impossibility** | Claims from physically impossible locations/times | Patient seen in two cities same day |
| **Identity clustering** | Multiple identities sharing addresses, phones, or bank accounts | 15 UI claimants at one residential address |
| **Provider-patient collusion** | Tight, unusual referral networks | Closed loop of 3 providers referring only to each other |
| **Phantom billing** | Services billed for deceased or ineligible beneficiaries | Claims filed after eligibility termination |

### 4. Network/Graph Analytics — Spanner Graph

Fraud rings operate as **networks**. Spanner Graph exposes collusion by modeling entities and relationships:

```mermaid
graph TD
    subgraph RING["Collusion Ring — Detected by Spanner Graph"]
        P1(("Provider A<br/>NPI: 1234"))
        P2(("Provider B<br/>NPI: 5678"))
        P3(("Provider C<br/>NPI: 9012"))
        B1(("Beneficiary X"))
        B2(("Beneficiary Y"))
        B3(("Beneficiary Z"))
        ADDR(("Shared Address<br/>123 Main St"))
        ACCT(("Shared Bank<br/>Account"))
    end

    P1 -->|"refers"| P2
    P2 -->|"refers"| P3
    P3 -->|"refers"| P1
    P1 -->|"bills for"| B1
    P2 -->|"bills for"| B2
    P3 -->|"bills for"| B3
    B1 & B2 & B3 -->|"lives at"| ADDR
    P1 & P2 -->|"deposits to"| ACCT

    style P1 fill:#FFCDD2,stroke:#D32F2F
    style P2 fill:#FFCDD2,stroke:#D32F2F
    style P3 fill:#FFCDD2,stroke:#D32F2F
    style ADDR fill:#FFF9C4,stroke:#F9A825
    style ACCT fill:#FFF9C4,stroke:#F9A825
    style B1 fill:#E3F2FD,stroke:#1976D2
    style B2 fill:#E3F2FD,stroke:#1976D2
    style B3 fill:#E3F2FD,stroke:#1976D2
```

```sql
-- Spanner Graph: Find collusion rings via shared addresses and referral loops
GRAPH FraudGraph
MATCH
    (p1:Provider)-[:REFERS_TO]->(p2:Provider)-[:REFERS_TO]->(p3:Provider)-[:REFERS_TO]->(p1),
    (p1)-[:BILLS_FOR]->(b1:Beneficiary)-[:LIVES_AT]->(addr:Address),
    (p2)-[:BILLS_FOR]->(b2:Beneficiary)-[:LIVES_AT]->(addr),
    (p3)-[:BILLS_FOR]->(b3:Beneficiary)-[:LIVES_AT]->(addr)
RETURN
    p1.npi AS provider_1,
    p2.npi AS provider_2,
    p3.npi AS provider_3,
    addr.address AS shared_address,
    COUNT(DISTINCT b1.entity_id) + COUNT(DISTINCT b2.entity_id) + COUNT(DISTINCT b3.entity_id) AS beneficiary_count,
    SUM(p1.total_billed) + SUM(p2.total_billed) + SUM(p3.total_billed) AS ring_total_billed
ORDER BY ring_total_billed DESC
```

### 5. Explainable Risk Scoring

Every risk score comes with **feature attribution** — analysts see *why* a claim was flagged, not just that it was:

```
┌─────────────────────────────────────────────────────────────┐
│  CLAIM #MC-2024-00847291          RISK SCORE: 0.94 (HIGH)  │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  Provider: Wellness Medical Group (NPI: 1234567890)         │
│  Beneficiary: Entity E-00472891                             │
│  Amount: $14,320    Procedure: 99215 (E&M Level 4)         │
│                                                             │
│  TOP CONTRIBUTING FACTORS (SHAP):                           │
│  ████████████████████░░  billing_velocity      +0.31        │
│  ███████████████░░░░░░░  provider_peer_ratio   +0.24        │
│  ██████████████░░░░░░░░  shared_address_count  +0.22        │
│  ████████░░░░░░░░░░░░░░  referral_loop_flag    +0.11        │
│  ██████░░░░░░░░░░░░░░░░  after_hours_pct       +0.06        │
│                                                             │
│  GRAPH CONTEXT:                                             │
│  → Provider is in a 3-node referral loop                    │
│  → 12 beneficiaries share 2 addresses                       │
│  → Bank account shared with Provider B (NPI: 5678901234)    │
│                                                             │
│  RECOMMENDED ACTION: Escalate to SIU for investigation      │
└─────────────────────────────────────────────────────────────┘
```

---

## Adoption Approach: Design Thinking + No-Code Prototyping

Adoption was **engineered, not assumed**. The architecture was paired with:

- **20+ design-thinking workshops** with state-agency CIOs and CTOs focused on citizen engagement
- **No-code AI prototypes** that let public-health analysts and DMV teams experiment directly — in governed, self-service environments
- Putting the people closest to the mission in control of building and testing their own models

> *Putting the people closest to the mission in control of building and testing their own models de-risks rollout and builds the trust that turns a pilot into a funded program.*

---

## Proven Engagements

This architecture has been adopted by **8+ SLED agencies** across the Midwest, driving **$25M in annual bookings**:

<table>
<tr>
<td width="50%" valign="top">

### 🏥 State HHS / Medicaid
- Provider billing fraud, eligibility verification
- FWA detection reinforced by federal provider-revalidation mandates
- Improper-payment recovery and prevention

</td>
<td width="50%" valign="top">

### 🚗 DMV / Motor Vehicles
- Identity and document fraud detection
- The root of most downstream benefits fraud
- Synthetic identity detection via graph analytics

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🛡️ DPS / Public Safety
- Document integrity and identity verification
- Cross-agency identity federation
- Background check anomaly detection

</td>
<td width="50%" valign="top">

### 👥 DYS / Youth Services
- Citizen-services extension of the same reference architecture
- Benefits eligibility verification
- Cross-program fraud detection

</td>
</tr>
</table>

> **One reusable architecture across agencies** is what made it both repeatable and commercially scalable.

---

## Repository Structure

```
govai-fraud-detection/
│
├── README.md
├── LICENSE
│
├── src/
│   ├── ingestion/
│   │   ├── medicaid_claims_loader.py     # Medicaid claims ingestion + PII tokenization
│   │   ├── dmv_identity_loader.py        # DMV identity record ingestion
│   │   └── ui_claims_loader.py           # Unemployment insurance claims
│   │
│   ├── features/
│   │   ├── billing_features.sql          # Provider billing velocity, upcoding signals
│   │   ├── identity_features.sql         # Cross-agency identity consistency signals
│   │   ├── temporal_features.sql         # Time-pattern anomaly features
│   │   └── feature_store.py             # Vertex AI Feature Store integration
│   │
│   ├── models/
│   │   ├── isolation_forest.py           # Unsupervised anomaly detection
│   │   ├── xgboost_classifier.py         # Supervised fraud classification
│   │   ├── autoencoder.py                # Claims pattern anomaly detection
│   │   └── ensemble_scorer.py            # Weighted ensemble risk scoring
│   │
│   ├── graph/
│   │   ├── entity_resolution.py          # Fellegi-Sunter probabilistic matching
│   │   ├── spanner_graph_schema.sql      # Spanner Graph DDL for fraud network
│   │   ├── collusion_ring_queries.sql    # Graph traversal for ring detection
│   │   └── network_features.py           # Graph-derived fraud signals
│   │
│   └── explainability/
│       ├── shap_explainer.py             # SHAP feature attribution
│       ├── risk_report_generator.py      # Gemini AI investigation summaries
│       └── prompts/
│           └── investigation_summary.txt # Prompt template for case narratives
│
├── notebooks/
│   ├── 01_claims_eda.ipynb               # Medicaid claims exploratory analysis
│   ├── 02_entity_resolution.ipynb        # Cross-agency record linkage walkthrough
│   ├── 03_anomaly_detection.ipynb        # Fraud signal detection demo
│   ├── 04_graph_analytics.ipynb          # Spanner Graph collusion ring detection
│   └── 05_explainable_scoring.ipynb      # SHAP explainability walkthrough
│
├── infrastructure/
│   ├── main.tf                           # BigQuery, Spanner, Vertex AI, IAM
│   ├── variables.tf                      # Configurable project/region variables
│   ├── outputs.tf                        # Resource endpoints
│   ├── spanner.tf                        # Spanner Graph instance + database
│   └── schemas/
│       ├── medicaid_claims.json          # BigQuery schema for claims
│       └── entity_master.json            # BigQuery schema for resolved entities
│
├── config/
│   ├── fraud_signals.yaml                # Fraud signal definitions and thresholds
│   ├── model_registry.yaml               # Model versions and ensemble weights
│   └── agency_sources.yaml               # Agency data source registry
│
├── data/
│   └── sample/
│       ├── sample_claims.csv             # Synthetic Medicaid claims (no real PII)
│       └── sample_entities.csv           # Synthetic entity resolution output
│
└── docs/
    ├── images/
    │   └── banner.svg
    ├── ARCHITECTURE.md                   # Detailed architecture deep-dive
    └── DATA_GOVERNANCE.md                # PII handling, tokenization, compliance
```

---

## Quick Start

### Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | >= 3.10 | Core runtime |
| Google Cloud SDK | latest | `gcloud` CLI authentication |
| Terraform | >= 1.5 | Infrastructure provisioning |

### 1. Clone & Setup

```bash
git clone https://github.com/genaigeek1/govai-fraud-detection.git
cd govai-fraud-detection

python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Provision Infrastructure

```bash
cd infrastructure
cp terraform.tfvars.example terraform.tfvars
# Edit with your GCP project ID

terraform init && terraform apply
```

### 3. Ingest Sample Data

```bash
# Load synthetic Medicaid claims into BigQuery
python src/ingestion/medicaid_claims_loader.py \
    --project your-project-id \
    --dataset fraud_analytics

# Run entity resolution across agencies
python src/graph/entity_resolution.py \
    --project your-project-id \
    --dataset fraud_analytics
```

### 4. Run Fraud Detection

```bash
# Open notebooks for interactive walkthrough
jupyter lab notebooks/

# Or run end-to-end scoring pipeline
python src/models/ensemble_scorer.py \
    --project your-project-id \
    --dataset fraud_analytics \
    --output-table risk_scores
```

### 5. Investigate a Flagged Claim

```python
from src.explainability.shap_explainer import FraudExplainer

explainer = FraudExplainer(project="your-project-id")
report = explainer.explain_claim("MC-2024-00847291")

print(report.risk_score)       # 0.94
print(report.top_factors)      # ['billing_velocity', 'provider_peer_ratio', ...]
print(report.graph_context)    # '3-node referral loop, 12 beneficiaries at 2 addresses'
print(report.recommendation)   # 'Escalate to SIU for investigation'
```

---

## Tech Stack

| Layer | Technology | Role |
|-------|-----------|------|
| **Data Foundation** | BigQuery | Claims warehouse, feature store, ML training |
| **Graph Database** | Spanner Graph | Entity relationships, collusion ring detection |
| **ML Platform** | Vertex AI | Model training, serving, feature store |
| **AI** | Gemini 2.5 | Investigation summaries, document intelligence |
| **PII Protection** | Cloud DLP | Deterministic tokenization, de-identification |
| **Infrastructure** | Terraform | Reproducible GCP resource provisioning |
| **Visualization** | Looker | Executive dashboards, case management |
| **Explainability** | SHAP | Feature attribution for every risk score |

---

## Key Concepts

<details>
<summary><strong>Fraud, Waste & Abuse (FWA)</strong></summary>

- **Fraud**: Intentional deception for unauthorized benefit (billing for services not rendered)
- **Waste**: Overutilization of services without intent to deceive (unnecessary procedures)
- **Abuse**: Practices inconsistent with accepted standards (upcoding, unbundling)

Federal and state programs are required to implement FWA programs under CMS regulations. This architecture provides the AI layer that makes detection scalable.

</details>

<details>
<summary><strong>Entity Resolution</strong></summary>

The process of determining when two records refer to the same real-world entity. In fraud detection, this is critical because the same person may appear with slight variations across HHS, DMV, Labor, and DYS systems. Probabilistic matching (Fellegi-Sunter) handles typos, maiden names, and data entry errors. Graph-based matching catches synthetic identities that share fabricated attributes.

</details>

<details>
<summary><strong>Explainable AI (XAI)</strong></summary>

Every risk score must be explainable for legal defensibility and analyst trust. SHAP (SHapley Additive exPlanations) decomposes each prediction into feature contributions, answering "why was this claim flagged?" — not just "it was flagged." This is a regulatory requirement for government fraud programs.

</details>

<details>
<summary><strong>Spanner Graph</strong></summary>

Google Cloud Spanner Graph provides a property graph layer on top of Spanner's distributed relational database. For fraud detection, it models entities (providers, beneficiaries, addresses, accounts) and relationships (bills_for, lives_at, refers_to) — enabling graph traversal queries that expose collusion rings invisible to tabular analysis.

</details>

---

## References

- [U.S. GAO — Improper Payments FY2025](https://www.gao.gov/) — $186B in federal improper payments
- [CMS Program Integrity](https://www.cms.gov/medicare-medicaid-coordination/fraud-prevention) — Federal FWA requirements
- [Google Cloud Spanner Graph](https://cloud.google.com/spanner/docs/graph/overview) — Property graph on Spanner
- [Vertex AI Feature Store](https://cloud.google.com/vertex-ai/docs/featurestore) — Managed feature serving
- [Cloud DLP](https://cloud.google.com/security/products/dlp) — Data loss prevention and tokenization
- [SHAP — SHapley Additive exPlanations](https://shap.readthedocs.io/) — Model explainability

---

## License

Apache 2.0 — see [LICENSE](LICENSE) for details.

---

<p align="center">
  <strong>One reusable architecture. Eight agencies. Fraud doesn't stay in silos — neither should detection.</strong><br/>
  <sub>Data in BigQuery · Graph in Spanner · ML on Vertex AI · Explained by SHAP · Summarized by Gemini</sub>
</p>
