-- RECONCILE Migration 3: Final Enterprise-Grade Transformation Suite
-- Implements Decision Ledger, State Machine Transitions, Policy-as-Code,
-- Domain Events Outbox, 4-Way Financial Reconciliation, Data Quality Audit,
-- and Multi-Tier Supply Chain Risk Dependency Graph (Production Lines & Customer Orders).

-- 1. Procurement Decision Ledger
CREATE TABLE IF NOT EXISTS decision_ledger (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    decision_id VARCHAR(100) UNIQUE NOT NULL,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    entity_type VARCHAR(100) NOT NULL,
    entity_id VARCHAR(100) NOT NULL,
    trigger VARCHAR(100) NOT NULL,
    input_dataset_references JSONB DEFAULT '{}'::jsonb,
    data_timestamps JSONB DEFAULT '{}'::jsonb,
    data_freshness JSONB DEFAULT '{}'::jsonb,
    candidate_suppliers JSONB DEFAULT '[]'::jsonb,
    rejected_candidates JSONB DEFAULT '[]'::jsonb,
    rejection_reasons JSONB DEFAULT '[]'::jsonb,
    constraints JSONB DEFAULT '{}'::jsonb,
    policy_version VARCHAR(50) NOT NULL DEFAULT 'v1.4',
    policy_result JSONB DEFAULT '{}'::jsonb,
    optimization_model VARCHAR(150) NOT NULL DEFAULT 'Google OR-Tools MILP',
    optimization_parameters JSONB DEFAULT '{}'::jsonb,
    optimization_output JSONB DEFAULT '{}'::jsonb,
    recommendation TEXT NOT NULL,
    expected_financial_impact NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
    expected_operational_impact JSONB DEFAULT '{}'::jsonb,
    human_approval_requirement BOOLEAN NOT NULL DEFAULT FALSE,
    approver VARCHAR(255),
    final_decision VARCHAR(50) NOT NULL DEFAULT 'PROPOSED',
    execution_result JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_decision_ledger_org ON decision_ledger(organization_id);
CREATE INDEX IF NOT EXISTS idx_decision_ledger_entity ON decision_ledger(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_decision_ledger_created ON decision_ledger(created_at DESC);

-- 2. State-Machine Workflow Transition History
CREATE TABLE IF NOT EXISTS workflow_transition_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type VARCHAR(50) NOT NULL,
    entity_id VARCHAR(100) NOT NULL,
    from_state VARCHAR(50) NOT NULL,
    to_state VARCHAR(50) NOT NULL,
    actor_id VARCHAR(100),
    actor_name VARCHAR(255) DEFAULT 'System Workflow Engine',
    actor_role VARCHAR(100) DEFAULT 'procurement_manager',
    org_id UUID REFERENCES organizations(id) ON DELETE SET NULL,
    reason TEXT,
    metadata_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_workflow_history_entity ON workflow_transition_history(entity_type, entity_id);
CREATE INDEX IF NOT EXISTS idx_workflow_history_created ON workflow_transition_history(created_at DESC);

-- 3. Versioned Policy-as-Code Definitions
CREATE TABLE IF NOT EXISTS policy_definitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_id VARCHAR(100) NOT NULL,
    version VARCHAR(50) NOT NULL DEFAULT 'v1.0',
    name VARCHAR(255) NOT NULL,
    description TEXT,
    conditions_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    actions_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    severity VARCHAR(50) NOT NULL DEFAULT 'requires_approval',
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    effective_from TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    effective_until TIMESTAMPTZ,
    created_by VARCHAR(255) DEFAULT 'System Admin',
    change_reason TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(organization_id, policy_id, version)
);
CREATE INDEX IF NOT EXISTS idx_policy_defs_org ON policy_definitions(organization_id, status);

-- 4. Transactional Domain Event Outbox
CREATE TABLE IF NOT EXISTS domain_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id VARCHAR(100) UNIQUE NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    aggregate_type VARCHAR(100) NOT NULL,
    aggregate_id VARCHAR(100) NOT NULL,
    org_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    payload_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'published',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_domain_events_type ON domain_events(event_type);
CREATE INDEX IF NOT EXISTS idx_domain_events_aggregate ON domain_events(aggregate_type, aggregate_id);
CREATE INDEX IF NOT EXISTS idx_domain_events_org ON domain_events(org_id);

-- 5. Four-Way Financial Reconciliation Records
CREATE TABLE IF NOT EXISTS financial_reconciliation_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reconciliation_id VARCHAR(100) UNIQUE NOT NULL,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    quotation_id UUID REFERENCES quotations(id) ON DELETE SET NULL,
    purchase_order_id UUID REFERENCES enterprise_purchase_orders(id) ON DELETE SET NULL,
    shipment_id UUID REFERENCES shipments(id) ON DELETE SET NULL,
    invoice_number VARCHAR(100) NOT NULL,
    quoted_amount NUMERIC(14, 2) NOT NULL,
    po_amount NUMERIC(14, 2) NOT NULL,
    actual_invoiced_amount NUMERIC(14, 2) NOT NULL,
    unit_price_variance NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    freight_variance NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    tax_variance NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    quantity_variance NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    net_landed_variance NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
    variance_explanation TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'reconciled',
    reconciled_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_financial_rec_org ON financial_reconciliation_records(organization_id);

-- 6. Continuous Data Quality Audit Issues
CREATE TABLE IF NOT EXISTS data_quality_issues (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    entity_type VARCHAR(50) NOT NULL,
    entity_id VARCHAR(100) NOT NULL,
    entity_label VARCHAR(255) NOT NULL,
    field_name VARCHAR(100) NOT NULL,
    issue_type VARCHAR(100) NOT NULL,
    severity VARCHAR(50) NOT NULL DEFAULT 'warning',
    details TEXT NOT NULL,
    remediation_action TEXT NOT NULL,
    is_resolved BOOLEAN NOT NULL DEFAULT FALSE,
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_data_quality_org ON data_quality_issues(org_id, is_resolved);

-- 7. Multi-Tier Risk Dependency Graph Nodes
CREATE TABLE IF NOT EXISTS production_lines (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    line_code VARCHAR(50) NOT NULL,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    daily_consumption_units NUMERIC(12, 2) NOT NULL DEFAULT 3500.0,
    status VARCHAR(50) NOT NULL DEFAULT 'operational',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_prod_lines_comp ON production_lines(component_id);

CREATE TABLE IF NOT EXISTS customer_orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    order_number VARCHAR(100) NOT NULL,
    customer_name VARCHAR(255) NOT NULL,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    committed_units NUMERIC(12, 2) NOT NULL,
    delivery_deadline TIMESTAMPTZ NOT NULL,
    financial_value NUMERIC(14, 2) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'confirmed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_cust_orders_comp ON customer_orders(component_id);

-- 8. Provenance & Confidence Field Enhancements
ALTER TABLE components ADD COLUMN IF NOT EXISTS provenance_source VARCHAR(100) DEFAULT 'BOM Engineering Master';
ALTER TABLE components ADD COLUMN IF NOT EXISTS provenance_freshness VARCHAR(50) DEFAULT 'current';
ALTER TABLE components ADD COLUMN IF NOT EXISTS is_simulation BOOLEAN DEFAULT TRUE;

ALTER TABLE quotations ADD COLUMN IF NOT EXISTS provenance_source VARCHAR(100) DEFAULT 'Seller Agent API';
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS provenance_confidence NUMERIC(4, 3) DEFAULT 0.98;
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS is_simulation BOOLEAN DEFAULT TRUE;

ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS provenance_source VARCHAR(100) DEFAULT 'Vendor Directory Vetted';
ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS is_simulation BOOLEAN DEFAULT TRUE;

ALTER TABLE shipments ADD COLUMN IF NOT EXISTS provenance_source VARCHAR(100) DEFAULT 'BlueDart Carrier EDI';
ALTER TABLE shipments ADD COLUMN IF NOT EXISTS is_simulation BOOLEAN DEFAULT TRUE;
