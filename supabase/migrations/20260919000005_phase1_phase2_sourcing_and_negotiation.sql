-- Migration: 20260919000005_phase1_phase2_sourcing_and_negotiation.sql
-- Description: Phase 1 & 2 Schema extensions for Component Sourcing Intelligence & Multi-Agent AI Negotiation

-- 1. Relax category check constraint on components table
ALTER TABLE components DROP CONSTRAINT IF EXISTS components_category_check;
ALTER TABLE components ADD CONSTRAINT components_category_check CHECK (category IN (
    'Display', 'RAM', 'Camera', 'Battery', 'Processor', 'Storage', 'Sensors', 'Packaging Materials', 'Other'
));

-- 2. Extend supplier_profiles with Phase 1 sourcing metrics
ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS country VARCHAR(100) DEFAULT 'India';
ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS city VARCHAR(100);
ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS certifications JSONB DEFAULT '[]'::jsonb;
ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS otif_rate_percent NUMERIC(5, 2) DEFAULT 95.0;
ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS defect_rate_ppm NUMERIC(8, 2) DEFAULT 120.0;
ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS is_preferred BOOLEAN DEFAULT FALSE;
ALTER TABLE supplier_profiles ADD COLUMN IF NOT EXISTS audit_evidence_json JSONB DEFAULT '{}'::jsonb;
ALTER TABLE supplier_profiles DROP CONSTRAINT IF EXISTS supplier_profiles_status_check;
ALTER TABLE supplier_profiles ADD CONSTRAINT supplier_profiles_status_check CHECK (status IN ('active', 'inactive', 'review', 'disrupted', 'suspended'));

-- 3. Extend supplier_catalog with Phase 1 technical specs and landed cost parameters
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS model_number VARCHAR(100);
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS manufacturer_name VARCHAR(255);
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS image_url VARCHAR(500);
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS packaging_cost_per_unit NUMERIC(10, 2) DEFAULT 0.0;
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS insurance_rate_percent NUMERIC(8, 4) DEFAULT 0.005;
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS tax_rate_percent NUMERIC(8, 4) DEFAULT 0.18;
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS stock_on_hand INTEGER DEFAULT 0;
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS delivery_terms VARCHAR(50) DEFAULT 'FOB';
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS warranty_months INTEGER DEFAULT 12;
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS specifications_json JSONB DEFAULT '{}'::jsonb;
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS volume_tiers_json JSONB DEFAULT '[]'::jsonb;
ALTER TABLE supplier_catalog ADD COLUMN IF NOT EXISTS quality_certifications JSONB DEFAULT '[]'::jsonb;

-- 4. Buyer Shortlists
CREATE TABLE IF NOT EXISTS buyer_shortlists (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    supplier_profile_id UUID NOT NULL REFERENCES supplier_profiles(id) ON DELETE CASCADE,
    catalog_item_id UUID REFERENCES supplier_catalog(id) ON DELETE CASCADE,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(organization_id, component_id, supplier_profile_id)
);
CREATE INDEX IF NOT EXISTS idx_shortlists_org_comp ON buyer_shortlists(organization_id, component_id);

-- 5. Sourcing Executive Reports
CREATE TABLE IF NOT EXISTS sourcing_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    strategy VARCHAR(50) NOT NULL DEFAULT 'balanced',
    parameters_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    report_data_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    verification_hash VARCHAR(64) NOT NULL,
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_reports_org ON sourcing_reports(organization_id);
CREATE INDEX IF NOT EXISTS idx_reports_comp ON sourcing_reports(component_id);

-- 6. Phase 2 Negotiation Campaigns
CREATE TABLE IF NOT EXISTS negotiation_campaigns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    target_quantity INTEGER NOT NULL DEFAULT 50000,
    destination_hub VARCHAR(255) NOT NULL DEFAULT 'Chennai Logistics Park & Sriperumbudur Hub',
    required_delivery_date TIMESTAMPTZ,
    target_unit_price NUMERIC(12, 2),
    max_acceptable_landed_cost NUMERIC(12, 2),
    min_quality_score NUMERIC(5, 2),
    required_certifications JSONB DEFAULT '[]'::jsonb,
    permitted_negotiation_range_pct NUMERIC(5, 2) DEFAULT 15.0,
    allow_supplier_splitting BOOLEAN DEFAULT FALSE,
    status VARCHAR(50) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'awaiting_approval', 'approved', 'active', 'completed', 'cancelled')),
    selected_suppliers JSONB DEFAULT '[]'::jsonb,
    approval_thresholds_json JSONB DEFAULT '{}'::jsonb,
    campaign_summary_json JSONB DEFAULT '{}'::jsonb,
    created_by UUID REFERENCES users(id),
    approved_by UUID REFERENCES users(id),
    approved_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_neg_campaigns_org ON negotiation_campaigns(organization_id);
CREATE INDEX IF NOT EXISTS idx_neg_campaigns_status ON negotiation_campaigns(status);

-- 7. Relax and Extend negotiations Table
ALTER TABLE negotiations ALTER COLUMN rfq_id DROP NOT NULL;
ALTER TABLE negotiations ALTER COLUMN quotation_id DROP NOT NULL;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS campaign_id UUID REFERENCES negotiation_campaigns(id) ON DELETE CASCADE;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS component_id UUID REFERENCES components(id) ON DELETE SET NULL;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS supplier_profile_id UUID REFERENCES supplier_profiles(id) ON DELETE SET NULL;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS communication_channel VARCHAR(50) DEFAULT 'simulated_demonstration_agent';
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS is_simulated BOOLEAN DEFAULT TRUE;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS landed_cost NUMERIC(12, 2);
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS landed_cost_breakdown JSONB DEFAULT '{}'::jsonb;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS current_counteroffer JSONB DEFAULT '{}'::jsonb;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS expiry_at TIMESTAMPTZ;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS escalation_reason VARCHAR(255);
CREATE INDEX IF NOT EXISTS idx_negotiations_campaign ON negotiations(campaign_id);

-- 8. Extend negotiation_messages Table
ALTER TABLE negotiation_messages ADD COLUMN IF NOT EXISTS message_type VARCHAR(50) DEFAULT 'BUYER_COUNTEROFFER';
ALTER TABLE negotiation_messages ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(100);
ALTER TABLE negotiation_messages ADD COLUMN IF NOT EXISTS campaign_id UUID;
ALTER TABLE negotiation_messages ADD COLUMN IF NOT EXISTS supplier_id UUID;
ALTER TABLE negotiation_messages ADD COLUMN IF NOT EXISTS component_id UUID;
ALTER TABLE negotiation_messages ADD COLUMN IF NOT EXISTS currency VARCHAR(10) DEFAULT 'USD';
ALTER TABLE negotiation_messages ADD COLUMN IF NOT EXISTS is_simulated BOOLEAN DEFAULT TRUE;
ALTER TABLE negotiation_messages ADD COLUMN IF NOT EXISTS calculation_evidence_json JSONB DEFAULT '{}'::jsonb;
CREATE INDEX IF NOT EXISTS idx_neg_msgs_idempotency ON negotiation_messages(idempotency_key);
CREATE INDEX IF NOT EXISTS idx_neg_msgs_campaign ON negotiation_messages(campaign_id);

-- 9. Scheduled Sourcing Reviews (Recurring Automation)
CREATE TABLE IF NOT EXISTS scheduled_sourcing_reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    component_id UUID REFERENCES components(id) ON DELETE CASCADE,
    frequency VARCHAR(50) NOT NULL DEFAULT 'monthly' CHECK (frequency IN ('biweekly', 'monthly', 'quarterly')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_run_at TIMESTAMPTZ,
    next_run_at TIMESTAMPTZ,
    settings_json JSONB DEFAULT '{}'::jsonb,
    last_report_id UUID REFERENCES sourcing_reports(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_sched_reviews_org ON scheduled_sourcing_reviews(organization_id);

-- 10. Re-grant full permissions to reconcile_app
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO reconcile_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO reconcile_app;
GRANT ALL PRIVILEGES ON ALL ROUTINES IN SCHEMA public TO reconcile_app;
