-- RECONCILE Migration 4: Ensure approval_requests has updated_at column
-- Supports TimestampMixin inheritance on ApprovalRequest model

ALTER TABLE approval_requests 
ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();
