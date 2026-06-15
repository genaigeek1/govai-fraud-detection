# Data Governance & PII Handling

## Principles

1. **PII is tokenized at ingestion** — raw PII never enters the analytics layer
2. **Deterministic tokenization** — same input always produces same token (enables cross-agency matching)
3. **Key management via Cloud KMS** — encryption keys never leave Google's FIPS 140-2 Level 3 HSMs
4. **Row-level security** — agency analysts only see their own agency's data
5. **Audit logging** — all data access logged via Cloud Audit Logs

## PII Tokenization Flow

```
Raw PII (SSN, DOB, Name)
    ↓
Cloud DLP API — Deterministic Encryption
    ↓
Tokenized values (TOK-xxxxx, DOB-xxxxx, NAME-xxxxx)
    ↓
BigQuery (only tokenized values stored)
```

### Cloud DLP Configuration

```python
# Deterministic encryption ensures:
# 1. Same SSN → same token (enables entity resolution)
# 2. Token cannot be reversed without KMS key
# 3. Tokens are consistent across agencies

DLP_DETERMINISTIC_ENCRYPT(
    ssn,
    'projects/p/locations/us/keyRings/fraud/cryptoKeys/pii'
)
```

## Access Control Model

| Role | BigQuery Access | Spanner Access | DLP Keys |
|------|----------------|----------------|----------|
| Agency Analyst | Own agency rows only (row-level security) | Read-only graph queries | No |
| Fraud Investigator (SIU) | Cross-agency read | Read-only graph | No |
| Data Engineer | All zones (pipeline SA) | DDL + write | No |
| Security Admin | Audit logs only | Audit logs only | Key rotation |

## Compliance Alignment

- **HIPAA**: Medicaid claims handled per Business Associate Agreement
- **FedRAMP**: All GCP services are FedRAMP-authorized
- **NIST 800-53**: Access controls aligned to AC, AU, SC families
- **CMS Program Integrity**: FWA detection requirements met
