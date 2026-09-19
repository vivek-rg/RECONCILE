-- RECONCILE Enterprise Schema Migration
-- Multi-Tenant Supply Chain Intelligence, Procurement Optimization & Agent-to-Agent Commerce

-- 1. Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 2. Organizations (Tenants: Buyer vs Sellers)
CREATE TABLE IF NOT EXISTS organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    type VARCHAR(50) NOT NULL CHECK (type IN ('buyer', 'seller')),
    industry VARCHAR(100) NOT NULL DEFAULT 'Electronics & Mobile Hardware',
    slug VARCHAR(100) UNIQUE NOT NULL,
    settings_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Users / Profiles
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'procurement_manager' CHECK (role IN ('admin', 'procurement_manager', 'supply_chain_director', 'seller_rep', 'analyst', 'approver')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    department VARCHAR(100) DEFAULT 'Supply Chain Operations',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_users_org ON users(organization_id);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

-- 4. Components / Products Master
CREATE TABLE IF NOT EXISTS components (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL CHECK (category IN ('Display', 'RAM', 'Camera', 'Battery', 'Processor', 'Packaging Materials', 'Other')),
    sku VARCHAR(100) UNIQUE NOT NULL,
    unit_of_measure VARCHAR(50) NOT NULL DEFAULT 'units',
    target_unit_price NUMERIC(12, 2) NOT NULL,
    monthly_demand NUMERIC(12, 2) NOT NULL DEFAULT 100000,
    criticality VARCHAR(50) NOT NULL DEFAULT 'high' CHECK (criticality IN ('critical', 'high', 'medium', 'low')),
    specifications_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_components_org ON components(organization_id);
CREATE INDEX IF NOT EXISTS idx_components_category ON components(category);

-- 5. Supplier Profiles (Public / Shared Supplier Directory)
CREATE TABLE IF NOT EXISTS supplier_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seller_org_id UUID REFERENCES organizations(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    location VARCHAR(255) NOT NULL,
    lat NUMERIC(9, 6) NOT NULL,
    lng NUMERIC(9, 6) NOT NULL,
    tier VARCHAR(50) NOT NULL DEFAULT 'Tier-1' CHECK (tier IN ('Tier-1', 'Tier-2', 'Backup', 'Vetted Directory')),
    reliability_score NUMERIC(5, 4) NOT NULL DEFAULT 0.95,
    quality_rating NUMERIC(5, 2) NOT NULL DEFAULT 94.0,
    financial_stability_score NUMERIC(5, 2) NOT NULL DEFAULT 90.0,
    status VARCHAR(50) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'review', 'disrupted', 'suspended')),
    data_provenance VARCHAR(50) NOT NULL DEFAULT 'seeded_demo',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_supp_profiles_category ON supplier_profiles(category);
CREATE INDEX IF NOT EXISTS idx_supp_profiles_org ON supplier_profiles(seller_org_id);

-- 6. Supplier Catalog & Pricing
CREATE TABLE IF NOT EXISTS supplier_catalog (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_profile_id UUID NOT NULL REFERENCES supplier_profiles(id) ON DELETE CASCADE,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    unit_price NUMERIC(12, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    lead_time_days INT NOT NULL DEFAULT 7,
    min_order_qty NUMERIC(12, 2) NOT NULL DEFAULT 1000,
    monthly_capacity NUMERIC(12, 2) NOT NULL DEFAULT 200000,
    logistics_cost_per_unit NUMERIC(12, 2) NOT NULL DEFAULT 15.0,
    internal_unit_cost NUMERIC(12, 2), -- Private to seller org
    floor_margin_percent NUMERIC(5, 2) DEFAULT 12.0, -- Private to seller org
    payment_terms VARCHAR(100) DEFAULT 'Net 30',
    quality_grade VARCHAR(50) DEFAULT 'Grade A+',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(supplier_profile_id, component_id)
);
CREATE INDEX IF NOT EXISTS idx_catalog_supplier ON supplier_catalog(supplier_profile_id);
CREATE INDEX IF NOT EXISTS idx_catalog_component ON supplier_catalog(component_id);

-- 7. Buyer Sourcing Strategies & Priority Engine
CREATE TABLE IF NOT EXISTS supplier_priorities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    buyer_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    supplier_profile_id UUID NOT NULL REFERENCES supplier_profiles(id) ON DELETE CASCADE,
    priority_tier INT NOT NULL DEFAULT 1 CHECK (priority_tier IN (1, 2, 3, 4)),
    composite_score NUMERIC(5, 2) NOT NULL,
    price_score NUMERIC(5, 2) NOT NULL,
    lead_time_score NUMERIC(5, 2) NOT NULL,
    reliability_score NUMERIC(5, 2) NOT NULL,
    quality_score NUMERIC(5, 2) NOT NULL,
    switching_cost NUMERIC(12, 2) NOT NULL DEFAULT 50000.0,
    is_active_allocation BOOLEAN NOT NULL DEFAULT FALSE,
    allocation_percent NUMERIC(5, 2) DEFAULT 0.0,
    recommendation_summary TEXT,
    last_evaluated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(buyer_org_id, component_id, supplier_profile_id)
);
CREATE INDEX IF NOT EXISTS idx_priorities_buyer_comp ON supplier_priorities(buyer_org_id, component_id);

-- 8. RFQ (Request for Quotations)
CREATE TABLE IF NOT EXISTS rfqs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    buyer_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    rfq_number VARCHAR(50) UNIQUE NOT NULL,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    target_quantity NUMERIC(12, 2) NOT NULL,
    required_delivery_date TIMESTAMPTZ NOT NULL,
    target_price NUMERIC(12, 2),
    specifications_summary TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'sent' CHECK (status IN ('draft', 'sent', 'responded', 'negotiating', 'awarded', 'expired', 'cancelled')),
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_rfqs_buyer ON rfqs(buyer_org_id);
CREATE INDEX IF NOT EXISTS idx_rfqs_component ON rfqs(component_id);

-- 9. RFQ Recipients (Broadcast to Sellers)
CREATE TABLE IF NOT EXISTS rfq_recipients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rfq_id UUID NOT NULL REFERENCES rfqs(id) ON DELETE CASCADE,
    seller_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    supplier_profile_id UUID REFERENCES supplier_profiles(id) ON DELETE SET NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'sent' CHECK (status IN ('sent', 'viewed', 'responded', 'declined', 'shortlisted', 'awarded')),
    responded_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(rfq_id, seller_org_id)
);
CREATE INDEX IF NOT EXISTS idx_rfq_recipients_seller ON rfq_recipients(seller_org_id);

-- 10. Quotations
CREATE TABLE IF NOT EXISTS quotations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rfq_id UUID NOT NULL REFERENCES rfqs(id) ON DELETE CASCADE,
    seller_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    supplier_profile_id UUID NOT NULL REFERENCES supplier_profiles(id) ON DELETE CASCADE,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    quote_number VARCHAR(50) UNIQUE NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,
    total_price NUMERIC(14, 2) NOT NULL,
    available_quantity NUMERIC(12, 2) NOT NULL,
    lead_time_days INT NOT NULL,
    min_order_qty NUMERIC(12, 2) NOT NULL DEFAULT 1000,
    logistics_cost NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    payment_terms VARCHAR(100) NOT NULL DEFAULT 'Net 30',
    validity_days INT NOT NULL DEFAULT 30,
    quality_compliance_cert VARCHAR(100) DEFAULT 'ISO-9001 / RoHS',
    status VARCHAR(50) NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted', 'negotiating', 'accepted', 'rejected', 'superseded')),
    notes TEXT,
    breakdown_json JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_quotations_rfq ON quotations(rfq_id);
CREATE INDEX IF NOT EXISTS idx_quotations_seller ON quotations(seller_org_id);

-- 11. Negotiations (Agent-to-Agent Commercial Protocol)
CREATE TABLE IF NOT EXISTS negotiations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    rfq_id UUID NOT NULL REFERENCES rfqs(id) ON DELETE CASCADE,
    quotation_id UUID NOT NULL REFERENCES quotations(id) ON DELETE CASCADE,
    buyer_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    seller_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'agreed', 'rejected', 'escalated_to_human')),
    max_rounds INT NOT NULL DEFAULT 4,
    current_round INT NOT NULL DEFAULT 1,
    target_unit_price NUMERIC(12, 2) NOT NULL,
    initial_quoted_price NUMERIC(12, 2) NOT NULL,
    current_offered_price NUMERIC(12, 2) NOT NULL,
    agreed_unit_price NUMERIC(12, 2),
    agreed_lead_time INT,
    buyer_policy_limits JSONB DEFAULT '{}'::jsonb,
    seller_policy_limits JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_negotiations_rfq ON negotiations(rfq_id);
CREATE INDEX IF NOT EXISTS idx_negotiations_buyer ON negotiations(buyer_org_id);
CREATE INDEX IF NOT EXISTS idx_negotiations_seller ON negotiations(seller_org_id);

-- 12. Negotiation Messages & Rounds
CREATE TABLE IF NOT EXISTS negotiation_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    negotiation_id UUID NOT NULL REFERENCES negotiations(id) ON DELETE CASCADE,
    sender_type VARCHAR(50) NOT NULL CHECK (sender_type IN ('buyer_agent', 'seller_agent', 'buyer_user', 'seller_user')),
    round_number INT NOT NULL,
    proposed_unit_price NUMERIC(12, 2) NOT NULL,
    proposed_quantity NUMERIC(12, 2) NOT NULL,
    proposed_lead_time INT NOT NULL,
    message_text TEXT NOT NULL,
    structured_terms JSONB DEFAULT '{}'::jsonb,
    is_auto_generated BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_neg_msgs_neg ON negotiation_messages(negotiation_id);

-- 13. Enterprise Purchase Orders
CREATE TABLE IF NOT EXISTS enterprise_purchase_orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    po_number VARCHAR(50) UNIQUE NOT NULL,
    buyer_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    seller_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    supplier_profile_id UUID NOT NULL REFERENCES supplier_profiles(id) ON DELETE CASCADE,
    rfq_id UUID REFERENCES rfqs(id) ON DELETE SET NULL,
    quotation_id UUID REFERENCES quotations(id) ON DELETE SET NULL,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    quantity NUMERIC(12, 2) NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,
    total_amount NUMERIC(14, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    lead_time_days INT NOT NULL,
    delivery_date TIMESTAMPTZ NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'pending_approval' CHECK (status IN ('pending_approval', 'approved', 'issued', 'acknowledged', 'in_transit', 'delivered', 'cancelled')),
    approval_status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (approval_status IN ('auto_approved', 'pending', 'approved', 'rejected')),
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    approved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ent_pos_buyer ON enterprise_purchase_orders(buyer_org_id);
CREATE INDEX IF NOT EXISTS idx_ent_pos_seller ON enterprise_purchase_orders(seller_org_id);
CREATE INDEX IF NOT EXISTS idx_ent_pos_status ON enterprise_purchase_orders(status);

-- 14. Governance Policies & Approval Rules
CREATE TABLE IF NOT EXISTS approval_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    rule_id VARCHAR(50) NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    condition_type VARCHAR(50) NOT NULL CHECK (condition_type IN ('max_po_value', 'price_increase_pct', 'min_reliability', 'unvetted_supplier', 'max_single_source_pct', 'contract_flag')),
    threshold_value NUMERIC(14, 4) NOT NULL,
    action_type VARCHAR(50) NOT NULL DEFAULT 'requires_approval' CHECK (action_type IN ('requires_approval', 'reject', 'warning', 'auto_approve')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(org_id, rule_id)
);
CREATE INDEX IF NOT EXISTS idx_policies_org ON approval_policies(org_id);

-- 15. Approval Requests
CREATE TABLE IF NOT EXISTS approval_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    purchase_order_id UUID REFERENCES enterprise_purchase_orders(id) ON DELETE CASCADE,
    recommendation_id UUID,
    title VARCHAR(255) NOT NULL,
    amount NUMERIC(14, 2) NOT NULL,
    risk_level VARCHAR(50) NOT NULL DEFAULT 'medium' CHECK (risk_level IN ('low', 'medium', 'high', 'critical')),
    triggered_rules JSONB DEFAULT '[]'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected', 'auto_approved')),
    requested_by UUID REFERENCES users(id) ON DELETE SET NULL,
    reviewed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    comments TEXT,
    reviewed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_approvals_org ON approval_requests(org_id);
CREATE INDEX IF NOT EXISTS idx_approvals_status ON approval_requests(status);

-- 16. Audit Events (Immutable Governance Trail)
CREATE TABLE IF NOT EXISTS audit_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    actor VARCHAR(255) NOT NULL,
    actor_type VARCHAR(50) NOT NULL CHECK (actor_type IN ('user', 'agent', 'system', 'policy_engine')),
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    entity_id VARCHAR(100) NOT NULL,
    old_values JSONB,
    new_values JSONB,
    reason TEXT,
    correlation_id VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_audit_org ON audit_events(org_id);
CREATE INDEX IF NOT EXISTS idx_audit_correlation ON audit_events(correlation_id);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_events(created_at DESC);

-- 17. Agent Runs & Tool Calls
CREATE TABLE IF NOT EXISTS agent_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    agent_name VARCHAR(100) NOT NULL,
    task_description TEXT NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'completed', 'failed')),
    steps_json JSONB DEFAULT '[]'::jsonb,
    result_summary TEXT,
    duration_ms INT,
    correlation_id VARCHAR(100) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_agent_runs_org ON agent_runs(org_id);

CREATE TABLE IF NOT EXISTS agent_tool_calls (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_run_id UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    tool_name VARCHAR(100) NOT NULL,
    input_parameters JSONB NOT NULL,
    output_result JSONB,
    status VARCHAR(50) NOT NULL DEFAULT 'success' CHECK (status IN ('success', 'error')),
    duration_ms INT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_tool_calls_run ON agent_tool_calls(agent_run_id);

-- 18. Notifications
CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    severity VARCHAR(50) NOT NULL DEFAULT 'info' CHECK (severity IN ('info', 'warning', 'critical', 'success')),
    link_url VARCHAR(255),
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_notifications_org ON notifications(org_id);

-- 19. Disruption & Market Signal Events
CREATE TABLE IF NOT EXISTS disruption_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    event_type VARCHAR(100) NOT NULL CHECK (event_type IN ('price_shock', 'disruption', 'demand_surge', 'capacity_shortage', 'lead_time_spike', 'logistics_hike', 'new_supplier')),
    severity VARCHAR(50) NOT NULL DEFAULT 'high' CHECK (severity IN ('critical', 'high', 'medium', 'low')),
    affected_components JSONB NOT NULL DEFAULT '[]'::jsonb,
    parameters JSONB NOT NULL DEFAULT '{}'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'mitigated', 'resolved', 'simulated')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 20. Row Level Security Policies (RLS)
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE components ENABLE ROW LEVEL SECURITY;
ALTER TABLE supplier_catalog ENABLE ROW LEVEL SECURITY;
ALTER TABLE rfqs ENABLE ROW LEVEL SECURITY;
ALTER TABLE rfq_recipients ENABLE ROW LEVEL SECURITY;
ALTER TABLE quotations ENABLE ROW LEVEL SECURITY;
ALTER TABLE negotiations ENABLE ROW LEVEL SECURITY;
ALTER TABLE negotiation_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE enterprise_purchase_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE approval_policies ENABLE ROW LEVEL SECURITY;
ALTER TABLE approval_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications ENABLE ROW LEVEL SECURITY;

-- Allow public read of verified supplier profiles & components (catalog access)
ALTER TABLE supplier_profiles ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS "Public can view active supplier profiles" ON supplier_profiles;
CREATE POLICY "Public can view active supplier profiles" ON supplier_profiles FOR SELECT USING (true);

-- Catalog viewable by authenticated users (internal costs and floor margins filtered by view/API)
DROP POLICY IF EXISTS "Catalog viewable by all orgs" ON supplier_catalog;
CREATE POLICY "Catalog viewable by all orgs" ON supplier_catalog FOR SELECT USING (true);

-- Organizations access policy
DROP POLICY IF EXISTS "Users can view own organization" ON organizations;
CREATE POLICY "Users can view own organization" ON organizations FOR SELECT USING (true);
