-- Migration: 20260919000006_phase4_disruption_intelligence_and_monitoring.sql
-- Description: Phase 4 Schema for Disruption Intelligence, Supplier Monitoring, Risk Alerts, and Source Health

-- 1. Supplier Disruption Alerts Table (First-Class Alert Lifecycle & Deduplication)
CREATE TABLE IF NOT EXISTS supplier_disruption_alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    alert_fingerprint VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    alert_type VARCHAR(100) NOT NULL CHECK (alert_type IN (
        'price_spike', 'quote_expiry', 'lead_time_increase', 'delivery_delay',
        'capacity_reduction', 'stock_shortage', 'certification_expired',
        'quality_deterioration', 'supplier_inactivity', 'concentration_risk',
        'external_weather', 'logistics_bottleneck', 'custom'
    )),
    severity VARCHAR(50) NOT NULL DEFAULT 'medium' CHECK (severity IN ('critical', 'high', 'medium', 'low')),
    status VARCHAR(50) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'acknowledged', 'investigating', 'resolved', 'dismissed')),
    data_provenance VARCHAR(50) NOT NULL DEFAULT 'internal_signal' CHECK (data_provenance IN ('verified_external', 'internal_signal', 'synthetic', 'simulated')),
    source VARCHAR(100) NOT NULL,
    confidence_score NUMERIC(4, 2) NOT NULL DEFAULT 0.90,
    supplier_id UUID REFERENCES supplier_profiles(id) ON DELETE SET NULL,
    component_id UUID REFERENCES components(id) ON DELETE SET NULL,
    disruption_event_id UUID REFERENCES disruption_events(id) ON DELETE SET NULL,
    baseline_value NUMERIC(14, 2),
    observed_value NUMERIC(14, 2),
    deviation_percent NUMERIC(8, 2),
    metric_unit VARCHAR(50),
    affected_quantity INTEGER DEFAULT 0,
    financial_exposure NUMERIC(14, 2) DEFAULT 0.00,
    evidence_text TEXT NOT NULL,
    evidence_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    recommended_action TEXT,
    alternative_suppliers_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    assigned_to VARCHAR(150) DEFAULT 'Strategic Sourcing Team',
    acknowledged_by UUID REFERENCES users(id) ON DELETE SET NULL,
    acknowledged_at TIMESTAMPTZ,
    resolved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    resolved_at TIMESTAMPTZ,
    resolution_notes TEXT,
    occurrence_count INTEGER NOT NULL DEFAULT 1,
    delivery_status VARCHAR(50) NOT NULL DEFAULT 'in_app_logged',
    first_detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_alerts_org_fingerprint ON supplier_disruption_alerts(organization_id, alert_fingerprint);
CREATE INDEX IF NOT EXISTS idx_alerts_status ON supplier_disruption_alerts(status);
CREATE INDEX IF NOT EXISTS idx_alerts_severity ON supplier_disruption_alerts(severity);
CREATE INDEX IF NOT EXISTS idx_alerts_supplier ON supplier_disruption_alerts(supplier_id);
CREATE INDEX IF NOT EXISTS idx_alerts_component ON supplier_disruption_alerts(component_id);
CREATE INDEX IF NOT EXISTS idx_alerts_detected ON supplier_disruption_alerts(last_detected_at DESC);

-- 2. Monitoring Source Configs & Source Health Table
CREATE TABLE IF NOT EXISTS monitoring_source_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_key VARCHAR(100) UNIQUE NOT NULL,
    display_name VARCHAR(255) NOT NULL,
    category VARCHAR(100) NOT NULL CHECK (category IN ('external_weather', 'logistics_feed', 'internal_telemetry', 'market_data')),
    status VARCHAR(50) NOT NULL DEFAULT 'operational' CHECK (status IN ('operational', 'demo_mode', 'unconfigured', 'rate_limited', 'error')),
    is_connected BOOLEAN NOT NULL DEFAULT TRUE,
    endpoint_url VARCHAR(500),
    refresh_interval_minutes INTEGER NOT NULL DEFAULT 60,
    retry_limit INTEGER NOT NULL DEFAULT 3,
    timeout_seconds INTEGER NOT NULL DEFAULT 10,
    rate_limit_rpm INTEGER NOT NULL DEFAULT 60,
    last_attempt_at TIMESTAMPTZ,
    last_successful_refresh TIMESTAMPTZ,
    last_error_message TEXT,
    signals_ingested_count INTEGER NOT NULL DEFAULT 0,
    settings_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Row Level Security Policies (RLS)
ALTER TABLE supplier_disruption_alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE monitoring_source_configs ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Disruption alerts viewable by authenticated users" ON supplier_disruption_alerts;
CREATE POLICY "Disruption alerts viewable by authenticated users" ON supplier_disruption_alerts FOR SELECT USING (true);

DROP POLICY IF EXISTS "Disruption alerts manageable by authenticated users" ON supplier_disruption_alerts;
CREATE POLICY "Disruption alerts manageable by authenticated users" ON supplier_disruption_alerts FOR ALL USING (true);

DROP POLICY IF EXISTS "Monitoring source configs viewable by authenticated users" ON monitoring_source_configs;
CREATE POLICY "Monitoring source configs viewable by authenticated users" ON monitoring_source_configs FOR SELECT USING (true);

DROP POLICY IF EXISTS "Monitoring source configs manageable by authenticated users" ON monitoring_source_configs;
CREATE POLICY "Monitoring source configs manageable by authenticated users" ON monitoring_source_configs FOR ALL USING (true);

-- 4. Re-grant privileges to reconcile_app
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO reconcile_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO reconcile_app;
GRANT ALL PRIVILEGES ON ALL ROUTINES IN SCHEMA public TO reconcile_app;
