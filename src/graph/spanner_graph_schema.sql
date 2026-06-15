-- =============================================================================
-- Spanner Graph Schema — Fraud Network Entity Graph
-- Models entities and relationships for collusion ring detection
-- =============================================================================

-- Node tables
CREATE TABLE IF NOT EXISTS Provider (
    npi           STRING(10) NOT NULL,
    name          STRING(256),
    specialty     STRING(128),
    zip_code      STRING(10),
    total_billed  FLOAT64,
    claim_count   INT64,
    risk_score    FLOAT64,
) PRIMARY KEY (npi);

CREATE TABLE IF NOT EXISTS Beneficiary (
    entity_id     STRING(36) NOT NULL,
    dob_token     STRING(64),
    zip_code      STRING(10),
    agency_codes  ARRAY<STRING(10)>,
    claim_count   INT64,
) PRIMARY KEY (entity_id);

CREATE TABLE IF NOT EXISTS Address (
    address_hash  STRING(64) NOT NULL,
    zip_code      STRING(10),
    state_code    STRING(2),
    address_type  STRING(32),  -- RESIDENTIAL, COMMERCIAL, PO_BOX
) PRIMARY KEY (address_hash);

CREATE TABLE IF NOT EXISTS BankAccount (
    account_hash  STRING(64) NOT NULL,
    bank_name     STRING(128),
    account_type  STRING(32),
) PRIMARY KEY (account_hash);

CREATE TABLE IF NOT EXISTS Phone (
    phone_hash    STRING(64) NOT NULL,
) PRIMARY KEY (phone_hash);

-- Edge tables
CREATE TABLE IF NOT EXISTS BillsFor (
    npi           STRING(10) NOT NULL,
    entity_id     STRING(36) NOT NULL,
    claim_count   INT64,
    total_amount  FLOAT64,
    first_claim   DATE,
    last_claim    DATE,
    CONSTRAINT FK_BillsFor_Provider FOREIGN KEY (npi) REFERENCES Provider(npi),
    CONSTRAINT FK_BillsFor_Beneficiary FOREIGN KEY (entity_id) REFERENCES Beneficiary(entity_id),
) PRIMARY KEY (npi, entity_id);

CREATE TABLE IF NOT EXISTS RefersTo (
    referring_npi STRING(10) NOT NULL,
    referred_npi  STRING(10) NOT NULL,
    referral_count INT64,
    CONSTRAINT FK_RefersTo_From FOREIGN KEY (referring_npi) REFERENCES Provider(npi),
    CONSTRAINT FK_RefersTo_To FOREIGN KEY (referred_npi) REFERENCES Provider(npi),
) PRIMARY KEY (referring_npi, referred_npi);

CREATE TABLE IF NOT EXISTS LivesAt (
    entity_id     STRING(36) NOT NULL,
    address_hash  STRING(64) NOT NULL,
    CONSTRAINT FK_LivesAt_Beneficiary FOREIGN KEY (entity_id) REFERENCES Beneficiary(entity_id),
    CONSTRAINT FK_LivesAt_Address FOREIGN KEY (address_hash) REFERENCES Address(address_hash),
) PRIMARY KEY (entity_id, address_hash);

CREATE TABLE IF NOT EXISTS DepositsTo (
    npi           STRING(10) NOT NULL,
    account_hash  STRING(64) NOT NULL,
    CONSTRAINT FK_DepositsTo_Provider FOREIGN KEY (npi) REFERENCES Provider(npi),
    CONSTRAINT FK_DepositsTo_Account FOREIGN KEY (account_hash) REFERENCES BankAccount(account_hash),
) PRIMARY KEY (npi, account_hash);

CREATE TABLE IF NOT EXISTS HasPhone (
    entity_id     STRING(36) NOT NULL,
    phone_hash    STRING(64) NOT NULL,
    CONSTRAINT FK_HasPhone_Beneficiary FOREIGN KEY (entity_id) REFERENCES Beneficiary(entity_id),
    CONSTRAINT FK_HasPhone_Phone FOREIGN KEY (phone_hash) REFERENCES Phone(phone_hash),
) PRIMARY KEY (entity_id, phone_hash);

-- Property graph definition
CREATE OR REPLACE PROPERTY GRAPH FraudGraph
    NODE TABLES (
        Provider,
        Beneficiary,
        Address,
        BankAccount,
        Phone
    )
    EDGE TABLES (
        BillsFor SOURCE KEY (npi) REFERENCES Provider DESTINATION KEY (entity_id) REFERENCES Beneficiary,
        RefersTo SOURCE KEY (referring_npi) REFERENCES Provider DESTINATION KEY (referred_npi) REFERENCES Provider,
        LivesAt SOURCE KEY (entity_id) REFERENCES Beneficiary DESTINATION KEY (address_hash) REFERENCES Address,
        DepositsTo SOURCE KEY (npi) REFERENCES Provider DESTINATION KEY (account_hash) REFERENCES BankAccount,
        HasPhone SOURCE KEY (entity_id) REFERENCES Beneficiary DESTINATION KEY (phone_hash) REFERENCES Phone
    );
