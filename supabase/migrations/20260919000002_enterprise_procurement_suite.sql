-- RECONCILE Migration 2: Enterprise Procurement Suite & Operations Expansion
-- Implements Quotation Versions, Volume Tiers, Priority Weight MCDA, Contracts, Shipments,
-- Supplier Performance Scorecards, Onboarding Requests, and Enterprise Documents

-- 1. Quotation Versions
CREATE TABLE IF NOT EXISTS quotation_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    quotation_id UUID NOT NULL REFERENCES quotations(id) ON DELETE CASCADE,
    version_number INT NOT NULL,
    unit_price NUMERIC(12, 2) NOT NULL,
    total_price NUMERIC(14, 2) NOT NULL,
    landed_unit_cost NUMERIC(12, 2) NOT NULL,
    volume_tiers_json JSONB DEFAULT '[]'::jsonb,
    logistics_cost NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    packaging_cost NUMERIC(12, 2) NOT NULL DEFAULT 0.0,
    tax_rate_percent NUMERIC(5, 2) NOT NULL DEFAULT 18.0,
    payment_terms VARCHAR(100) NOT NULL DEFAULT 'Net 30',
    delivery_terms VARCHAR(100) DEFAULT 'FOB Origin',
    validity_days INT NOT NULL DEFAULT 30,
    lead_time_days INT NOT NULL DEFAULT 7,
    min_order_qty NUMERIC(12, 2) NOT NULL DEFAULT 1000,
    change_reason TEXT,
    changed_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    changed_by_name VARCHAR(255) DEFAULT 'Seller Rep',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(quotation_id, version_number)
);
CREATE INDEX IF NOT EXISTS idx_quote_versions_quote ON quotation_versions(quotation_id);

-- 2. Enhance quotations table with versioning and landed-cost fields
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS version_number INT NOT NULL DEFAULT 1;
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS packaging_cost NUMERIC(12, 2) NOT NULL DEFAULT 0.0;
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS tax_rate_percent NUMERIC(5, 2) NOT NULL DEFAULT 18.0;
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS volume_tiers_json JSONB DEFAULT '[]'::jsonb;
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS warranty_months INT DEFAULT 12;
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS delivery_terms VARCHAR(100) DEFAULT 'FOB Origin';
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS discount_percent NUMERIC(5, 2) DEFAULT 0.0;
ALTER TABLE quotations ADD COLUMN IF NOT EXISTS updated_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL;

-- 3. Enhance components table with inventory & sourcing constraints
ALTER TABLE components ADD COLUMN IF NOT EXISTS safety_stock_units NUMERIC(12, 2) DEFAULT 15000.0;
ALTER TABLE components ADD COLUMN IF NOT EXISTS reorder_point_units NUMERIC(12, 2) DEFAULT 25000.0;
ALTER TABLE components ADD COLUMN IF NOT EXISTS target_lead_time_days INT DEFAULT 7;
ALTER TABLE components ADD COLUMN IF NOT EXISTS on_hand_inventory NUMERIC(12, 2) DEFAULT 32000.0;
ALTER TABLE components ADD COLUMN IF NOT EXISTS reserved_inventory NUMERIC(12, 2) DEFAULT 8000.0;
ALTER TABLE components ADD COLUMN IF NOT EXISTS incoming_inventory NUMERIC(12, 2) DEFAULT 15000.0;
ALTER TABLE components ADD COLUMN IF NOT EXISTS max_acceptable_price NUMERIC(12, 2) DEFAULT 950.0;
ALTER TABLE components ADD COLUMN IF NOT EXISTS max_acceptable_lead_time INT DEFAULT 14;

-- 4. Dynamic Priority Weights for Buyer MCDA Ranking
CREATE TABLE IF NOT EXISTS priority_weights (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    weight_price NUMERIC(5, 2) NOT NULL DEFAULT 0.30,
    weight_reliability NUMERIC(5, 2) NOT NULL DEFAULT 0.25,
    weight_lead_time NUMERIC(5, 2) NOT NULL DEFAULT 0.15,
    weight_capacity NUMERIC(5, 2) NOT NULL DEFAULT 0.10,
    weight_quality NUMERIC(5, 2) NOT NULL DEFAULT 0.10,
    weight_logistics NUMERIC(5, 2) NOT NULL DEFAULT 0.05,
    weight_risk NUMERIC(5, 2) NOT NULL DEFAULT 0.05,
    weight_switching_cost NUMERIC(5, 2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(org_id)
);
CREATE INDEX IF NOT EXISTS idx_priority_weights_org ON priority_weights(org_id);

-- 5. Enterprise Contracts
CREATE TABLE IF NOT EXISTS enterprise_contracts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    contract_number VARCHAR(100) UNIQUE NOT NULL,
    buyer_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    seller_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    supplier_profile_id UUID NOT NULL REFERENCES supplier_profiles(id) ON DELETE CASCADE,
    component_id UUID NOT NULL REFERENCES components(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'active' CHECK (status IN ('draft', 'active', 'expiring_soon', 'expired', 'terminated', 'renewed')),
    start_date TIMESTAMPTZ NOT NULL,
    end_date TIMESTAMPTZ NOT NULL,
    renewal_date TIMESTAMPTZ,
    contracted_unit_price NUMERIC(12, 2) NOT NULL,
    volume_commitment NUMERIC(14, 2) NOT NULL,
    fulfilled_volume NUMERIC(14, 2) NOT NULL DEFAULT 0.0,
    discount_percent NUMERIC(5, 2) DEFAULT 0.0,
    payment_terms VARCHAR(100) DEFAULT 'Net 30',
    delivery_terms VARCHAR(100) DEFAULT 'FOB Origin',
    early_termination_penalty NUMERIC(12, 2) DEFAULT 50000.0,
    notes TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_ent_contracts_buyer ON enterprise_contracts(buyer_org_id);
CREATE INDEX IF NOT EXISTS idx_ent_contracts_seller ON enterprise_contracts(seller_org_id);
CREATE INDEX IF NOT EXISTS idx_ent_contracts_comp ON enterprise_contracts(component_id);

-- 6. Supplier Onboarding Requests
CREATE TABLE IF NOT EXISTS supplier_onboarding_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    buyer_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    seller_org_id UUID REFERENCES organizations(id) ON DELETE SET NULL,
    company_name VARCHAR(255) NOT NULL,
    contact_email VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL,
    business_registration_no VARCHAR(100),
    location VARCHAR(255) NOT NULL,
    capacity_monthly NUMERIC(14, 2) NOT NULL DEFAULT 50000,
    moq NUMERIC(12, 2) NOT NULL DEFAULT 1000,
    lead_time_days INT NOT NULL DEFAULT 10,
    certifications JSONB DEFAULT '["ISO-9001", "RoHS"]'::jsonb,
    status VARCHAR(50) NOT NULL DEFAULT 'under_review' CHECK (status IN ('invited', 'pending', 'under_review', 'approved', 'rejected', 'suspended')),
    review_notes TEXT,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewed_at TIMESTAMPTZ,
    reviewed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_onboarding_buyer ON supplier_onboarding_requests(buyer_org_id);

-- 7. Historical Supplier Performance Records
CREATE TABLE IF NOT EXISTS supplier_performance_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_profile_id UUID NOT NULL REFERENCES supplier_profiles(id) ON DELETE CASCADE,
    buyer_org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    period_label VARCHAR(50) NOT NULL,
    otif_rate_percent NUMERIC(5, 2) NOT NULL,
    quality_rejection_rate_percent NUMERIC(5, 2) NOT NULL,
    price_variance_percent NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    avg_lead_time_days NUMERIC(5, 2) NOT NULL,
    avg_delay_days NUMERIC(5, 2) NOT NULL DEFAULT 0.0,
    fill_rate_percent NUMERIC(5, 2) NOT NULL DEFAULT 98.0,
    order_accuracy_percent NUMERIC(5, 2) NOT NULL DEFAULT 99.0,
    response_time_hours NUMERIC(5, 2) NOT NULL DEFAULT 4.5,
    health_status VARCHAR(50) NOT NULL DEFAULT 'healthy' CHECK (health_status IN ('healthy', 'watch', 'at_risk')),
    total_orders_evaluated INT NOT NULL DEFAULT 24,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(supplier_profile_id, buyer_org_id, period_label)
);
CREATE INDEX IF NOT EXISTS idx_scorecards_supp ON supplier_performance_records(supplier_profile_id);

-- 8. Enterprise Document Vault
CREATE TABLE IF NOT EXISTS enterprise_documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    doc_type VARCHAR(100) NOT NULL CHECK (doc_type IN ('quotation', 'rfq', 'purchase_order', 'contract', 'certification', 'product_specification', 'invoice', 'quality_report')),
    file_url VARCHAR(500) NOT NULL,
    file_size_bytes INT DEFAULT 1048576,
    mime_type VARCHAR(100) DEFAULT 'application/pdf',
    version_number INT DEFAULT 1,
    related_entity_type VARCHAR(100),
    related_entity_id VARCHAR(100),
    uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    is_confidential BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_docs_org ON enterprise_documents(org_id);

-- 9. Enterprise Purchase Orders (ensure present if remote had earlier draft)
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

-- 10. Purchase Order Shipments & Logistics Tracking
CREATE TABLE IF NOT EXISTS shipments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    purchase_order_id UUID NOT NULL REFERENCES enterprise_purchase_orders(id) ON DELETE CASCADE,
    tracking_number VARCHAR(100) UNIQUE NOT NULL,
    carrier_name VARCHAR(100) NOT NULL DEFAULT 'BlueDart Express',
    shipping_method VARCHAR(100) NOT NULL DEFAULT 'Air Cargo',
    origin_location VARCHAR(255) NOT NULL,
    destination_location VARCHAR(255) NOT NULL,
    shipped_at TIMESTAMPTZ,
    estimated_delivery_at TIMESTAMPTZ NOT NULL,
    actual_delivery_at TIMESTAMPTZ,
    transit_days INT NOT NULL DEFAULT 3,
    delay_days INT NOT NULL DEFAULT 0,
    quantity_shipped NUMERIC(12, 2) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'in_transit' CHECK (status IN ('manifested', 'in_transit', 'customs_hold', 'out_for_delivery', 'delivered', 'returned')),
    tracking_events_json JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_shipments_po ON shipments(purchase_order_id);

-- 10. Enable RLS
ALTER TABLE quotation_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE priority_weights ENABLE ROW LEVEL SECURITY;
ALTER TABLE enterprise_contracts ENABLE ROW LEVEL SECURITY;
ALTER TABLE supplier_onboarding_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE supplier_performance_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE enterprise_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE shipments ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Public can view active enterprise contracts" ON enterprise_contracts;
CREATE POLICY "Public can view active enterprise contracts" ON enterprise_contracts FOR SELECT USING (true);
