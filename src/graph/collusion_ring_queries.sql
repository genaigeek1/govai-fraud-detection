-- =============================================================================
-- Spanner Graph Queries — Collusion Ring Detection
-- =============================================================================

-- Query 1: Referral loops (circular referral patterns)
-- Providers referring exclusively to each other form a closed loop
GRAPH FraudGraph
MATCH
    (p1:Provider)-[:REFERS_TO]->(p2:Provider)-[:REFERS_TO]->(p3:Provider)-[:REFERS_TO]->(p1)
RETURN
    p1.npi AS provider_1,
    p1.name AS name_1,
    p2.npi AS provider_2,
    p2.name AS name_2,
    p3.npi AS provider_3,
    p3.name AS name_3,
    p1.total_billed + p2.total_billed + p3.total_billed AS ring_total_billed
ORDER BY ring_total_billed DESC;


-- Query 2: Shared address clustering
-- Multiple beneficiaries living at the same address, billed by same provider
GRAPH FraudGraph
MATCH
    (p:Provider)-[:BILLS_FOR]->(b1:Beneficiary)-[:LIVES_AT]->(addr:Address),
    (p)-[:BILLS_FOR]->(b2:Beneficiary)-[:LIVES_AT]->(addr)
WHERE b1.entity_id < b2.entity_id  -- Avoid duplicates
LET beneficiary_count = COUNT(DISTINCT b1.entity_id)
WHERE beneficiary_count >= 5
RETURN
    p.npi,
    p.name AS provider_name,
    addr.address_hash,
    addr.zip_code,
    beneficiary_count,
    p.total_billed
ORDER BY beneficiary_count DESC;


-- Query 3: Shared bank accounts between providers
-- Different providers depositing to the same bank account
GRAPH FraudGraph
MATCH
    (p1:Provider)-[:DEPOSITS_TO]->(acct:BankAccount)<-[:DEPOSITS_TO]-(p2:Provider)
WHERE p1.npi < p2.npi
RETURN
    p1.npi AS provider_1,
    p1.name AS name_1,
    p2.npi AS provider_2,
    p2.name AS name_2,
    acct.account_hash,
    acct.bank_name,
    p1.total_billed + p2.total_billed AS combined_billing
ORDER BY combined_billing DESC;


-- Query 4: Full collusion ring — referral loop + shared address + shared account
GRAPH FraudGraph
MATCH
    (p1:Provider)-[:REFERS_TO]->(p2:Provider)-[:REFERS_TO]->(p3:Provider)-[:REFERS_TO]->(p1),
    (p1)-[:BILLS_FOR]->(b1:Beneficiary)-[:LIVES_AT]->(addr:Address),
    (p2)-[:BILLS_FOR]->(b2:Beneficiary)-[:LIVES_AT]->(addr),
    (p1)-[:DEPOSITS_TO]->(acct:BankAccount)<-[:DEPOSITS_TO]-(p2)
RETURN
    p1.npi AS anchor_provider,
    p2.npi AS colluding_provider_1,
    p3.npi AS colluding_provider_2,
    addr.address_hash AS shared_address,
    acct.account_hash AS shared_account,
    p1.total_billed + p2.total_billed + p3.total_billed AS ring_total_billed,
    COUNT(DISTINCT b1.entity_id) + COUNT(DISTINCT b2.entity_id) AS affected_beneficiaries
ORDER BY ring_total_billed DESC;


-- Query 5: Network degree centrality — most connected providers
GRAPH FraudGraph
MATCH (p:Provider)-[e]->(connected)
LET connection_count = COUNT(*)
WHERE connection_count > 20
RETURN
    p.npi,
    p.name,
    p.specialty,
    connection_count,
    p.total_billed,
    p.risk_score
ORDER BY connection_count DESC
LIMIT 50;
