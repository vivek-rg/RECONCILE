-- Migration: 20260919000007_negotiation_reliability_and_events.sql
-- Description: Phase 2/3 Negotiation Reliability, Authoritative States, and Event Lifecycle

-- 1. Relax negotiation_campaigns status constraint
ALTER TABLE negotiation_campaigns DROP CONSTRAINT IF EXISTS negotiation_campaigns_status_check;
ALTER TABLE negotiation_campaigns ADD CONSTRAINT negotiation_campaigns_status_check
    CHECK (status IN (
        'draft', 'awaiting_approval', 'approved', 'active', 'paused',
        'terms_agreed', 'supplier_recommended', 'approval_pending', 'award_approved',
        'completed', 'cancelled'
    ));

ALTER TABLE negotiation_campaigns ADD COLUMN IF NOT EXISTS is_paused BOOLEAN DEFAULT FALSE;
ALTER TABLE negotiation_campaigns ADD COLUMN IF NOT EXISTS paused_at TIMESTAMPTZ;
ALTER TABLE negotiation_campaigns ADD COLUMN IF NOT EXISTS paused_by UUID REFERENCES users(id);

-- 2. Relax negotiations status constraint
ALTER TABLE negotiations DROP CONSTRAINT IF EXISTS negotiations_status_check;
ALTER TABLE negotiations ADD CONSTRAINT negotiations_status_check
    CHECK (status IN (
        'active', 'agreed', 'rejected', 'escalated_to_human',
        'paused', 'cancelled', 'expired', 'terms_agreed', 'completed'
    ));

ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS is_paused BOOLEAN DEFAULT FALSE;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS paused_at TIMESTAMPTZ;
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS paused_by UUID REFERENCES users(id);
ALTER TABLE negotiations ADD COLUMN IF NOT EXISTS pause_reason VARCHAR(255);

-- 3. Relax negotiation_messages sender_type constraint
ALTER TABLE negotiation_messages DROP CONSTRAINT IF EXISTS negotiation_messages_sender_type_check;
ALTER TABLE negotiation_messages ADD CONSTRAINT negotiation_messages_sender_type_check
    CHECK (sender_type IN ('buyer_agent', 'seller_agent', 'buyer_user', 'seller_user', 'system'));

ALTER TABLE negotiation_messages ALTER COLUMN currency SET DEFAULT 'INR';

-- 4. Create negotiation_events table for authoritative event lifecycle
CREATE TABLE IF NOT EXISTS negotiation_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    campaign_id UUID NOT NULL REFERENCES negotiation_campaigns(id) ON DELETE CASCADE,
    negotiation_id UUID REFERENCES negotiations(id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    event_type VARCHAR(100) NOT NULL,
    actor VARCHAR(255) NOT NULL,
    actor_type VARCHAR(50) NOT NULL,
    round_number INT,
    payload_json JSONB DEFAULT '{}'::jsonb,
    policy_check_json JSONB DEFAULT '{}'::jsonb,
    is_simulated BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_neg_events_campaign ON negotiation_events(campaign_id);
CREATE INDEX IF NOT EXISTS idx_neg_events_session ON negotiation_events(negotiation_id);
CREATE INDEX IF NOT EXISTS idx_neg_events_org ON negotiation_events(organization_id);
CREATE INDEX IF NOT EXISTS idx_neg_events_type ON negotiation_events(event_type);
CREATE INDEX IF NOT EXISTS idx_neg_events_created ON negotiation_events(created_at DESC);

ALTER TABLE negotiation_events ENABLE ROW LEVEL SECURITY;

DO $policy$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies WHERE tablename = 'negotiation_events' AND policyname = 'tenant_isolation_negotiation_events'
    ) THEN
        CREATE POLICY tenant_isolation_negotiation_events ON negotiation_events
            USING (organization_id = (current_setting('app.current_org_id', true))::uuid)
            WITH CHECK (organization_id = (current_setting('app.current_org_id', true))::uuid);
    END IF;
END $policy$;

GRANT ALL PRIVILEGES ON TABLE negotiation_events TO reconcile_app;
