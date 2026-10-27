"""SQLAlchemy Enterprise Models for RECONCILE.

Maps directly to the Supabase PostgreSQL enterprise schema:
- Organization (Multi-tenant: Buyer vs Seller)
- User / Profile
- Component (Mobile hardware: Display, RAM, Camera, Battery, Processor)
- SupplierProfile & SupplierCatalog
- SupplierPriority (Derived priority rankings)
- RFQ & RFQRecipient
- Quotation
- Negotiation & NegotiationMessage (Agent-to-Agent protocol)
- PurchaseOrder (Enterprise POs)
- ApprovalPolicy & ApprovalRequest
- AuditEvent (Immutable governance trail)
- AgentRun & AgentToolCall (Agent transparency)
- Notification
"""

import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy import (
    String,
    Float,
    Integer,
    Boolean,
    ForeignKey,
    DateTime,
    Numeric,
    Text,
    JSON,
    Uuid,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB

JSON_TYPE = JSON().with_variant(JSONB, "postgresql")
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, UUIDMixin, TimestampMixin


class Organization(Base, UUIDMixin, TimestampMixin):
    """Tenant organization: either Buyer or Seller."""
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'buyer' | 'seller'
    industry: Mapped[str] = mapped_column(String(100), default="Electronics & Mobile Hardware")
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    settings_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)

    # Relationships
    users: Mapped[List["EnterpriseUser"]] = relationship("EnterpriseUser", back_populates="organization")


class EnterpriseUser(Base, UUIDMixin, TimestampMixin):
    """User profile belonging to an organization."""
    __tablename__ = "users"
    __table_args__ = {"extend_existing": True}

    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), default="procurement_manager", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    department: Mapped[str] = mapped_column(String(100), default="Supply Chain Operations")

    organization: Mapped["Organization"] = relationship("Organization", back_populates="users")


class Component(Base, UUIDMixin, TimestampMixin):
    """Component master (RAM, Display, Camera, Battery, Processor)."""
    __tablename__ = "components"

    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    unit_of_measure: Mapped[str] = mapped_column(String(50), default="units")
    target_unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    monthly_demand: Mapped[float] = mapped_column(Float, default=100000.0)
    criticality: Mapped[str] = mapped_column(String(50), default="high")
    safety_stock_units: Mapped[float] = mapped_column(Float, default=15000.0)
    reorder_point_units: Mapped[float] = mapped_column(Float, default=25000.0)
    target_lead_time_days: Mapped[int] = mapped_column(Integer, default=7)
    on_hand_inventory: Mapped[float] = mapped_column(Float, default=32000.0)
    reserved_inventory: Mapped[float] = mapped_column(Float, default=8000.0)
    incoming_inventory: Mapped[float] = mapped_column(Float, default=15000.0)
    max_acceptable_price: Mapped[float] = mapped_column(Float, default=950.0)
    max_acceptable_lead_time: Mapped[int] = mapped_column(Integer, default=14)
    specifications_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)


class SupplierProfile(Base, UUIDMixin, TimestampMixin):
    """Supplier directory entry with commercial reliability ratings."""
    __tablename__ = "supplier_profiles"

    seller_org_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str] = mapped_column(String(100), default="India")
    city: Mapped[str] = mapped_column(String(100), default="Chennai")
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    tier: Mapped[str] = mapped_column(String(50), default="Tier-1")
    reliability_score: Mapped[float] = mapped_column(Float, default=0.95)
    quality_rating: Mapped[float] = mapped_column(Float, default=94.0)
    otif_rate_percent: Mapped[float] = mapped_column(Float, default=96.5)
    defect_rate_ppm: Mapped[float] = mapped_column(Float, default=180.0)
    financial_stability_score: Mapped[float] = mapped_column(Float, default=90.0)
    is_preferred: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(50), default="active")
    certifications: Mapped[List[str]] = mapped_column(JSON_TYPE, default=list)
    audit_evidence_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    data_provenance: Mapped[str] = mapped_column(String(50), default="seeded_demo")

    @property
    def state(self) -> Optional[str]:
        if self.audit_evidence_json and isinstance(self.audit_evidence_json, dict):
            disp = self.audit_evidence_json.get("dispatch_location")
            if isinstance(disp, dict) and "state" in disp:
                return disp["state"]
        parts = [p.strip() for p in (self.location or "").split(",")]
        return parts[-1] if len(parts) > 1 else "Tamil Nadu"

    @property
    def pin_code(self) -> Optional[str]:
        if self.audit_evidence_json and isinstance(self.audit_evidence_json, dict):
            disp = self.audit_evidence_json.get("dispatch_location")
            if isinstance(disp, dict) and "pin_code" in disp:
                return disp["pin_code"]
        return "602105"

    @property
    def dispatch_address(self) -> Optional[str]:
        if self.audit_evidence_json and isinstance(self.audit_evidence_json, dict):
            disp = self.audit_evidence_json.get("dispatch_location")
            if isinstance(disp, dict) and "address" in disp:
                return disp["address"]
        return self.location


class SupplierCatalogItem(Base, UUIDMixin, TimestampMixin):
    """Supplier product catalog offering with pricing and private cost limits."""
    __tablename__ = "supplier_catalog"

    supplier_profile_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    manufacturer_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR")
    lead_time_days: Mapped[int] = mapped_column(Integer, default=7)
    min_order_qty: Mapped[float] = mapped_column(Float, default=1000.0)
    monthly_capacity: Mapped[float] = mapped_column(Float, default=200000.0)
    logistics_cost_per_unit: Mapped[float] = mapped_column(Float, default=15.0)
    packaging_cost_per_unit: Mapped[float] = mapped_column(Float, default=5.0)
    insurance_rate_percent: Mapped[float] = mapped_column(Float, default=0.5)
    tax_rate_percent: Mapped[float] = mapped_column(Float, default=18.0)
    stock_on_hand: Mapped[float] = mapped_column(Float, default=50000.0)
    delivery_terms: Mapped[str] = mapped_column(String(50), default="DDP")
    warranty_months: Mapped[int] = mapped_column(Integer, default=12)
    specifications_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    volume_tiers_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    quality_certifications: Mapped[List[str]] = mapped_column(JSON_TYPE, default=list)
    internal_unit_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)  # Private seller cost
    floor_margin_percent: Mapped[Optional[float]] = mapped_column(Float, default=12.0)
    payment_terms: Mapped[str] = mapped_column(String(100), default="Net 30")
    quality_grade: Mapped[str] = mapped_column(String(50), default="Grade A+")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


SupplierCatalog = SupplierCatalogItem


class BuyerShortlist(Base, UUIDMixin, TimestampMixin):
    """Shortlisted supplier offerings by a buyer for a component."""
    __tablename__ = "buyer_shortlists"

    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_profile_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    catalog_item_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_catalog.id", ondelete="SET NULL"), nullable=True, index=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tags_json: Mapped[List[str]] = mapped_column(JSON_TYPE, default=list)


class SourcingReport(Base, UUIDMixin, TimestampMixin):
    """Authoritative 14-section Sourcing Comparison Report record."""
    __tablename__ = "sourcing_reports"

    report_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    strategy: Mapped[str] = mapped_column(String(50), default="balanced")
    report_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)


class SupplierPriority(Base, UUIDMixin, TimestampMixin):
    """Evaluated supplier priority tier based on MCDA deterministic scoring."""
    __tablename__ = "supplier_priorities"

    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_profile_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    priority_tier: Mapped[int] = mapped_column(Integer, default=1)  # 1 (Primary), 2 (Secondary), 3 (Tertiary)
    composite_score: Mapped[float] = mapped_column(Float, nullable=False)
    price_score: Mapped[float] = mapped_column(Float, nullable=False)
    lead_time_score: Mapped[float] = mapped_column(Float, nullable=False)
    reliability_score: Mapped[float] = mapped_column(Float, nullable=False)
    quality_score: Mapped[float] = mapped_column(Float, nullable=False)
    switching_cost: Mapped[float] = mapped_column(Float, default=50000.0)
    is_active_allocation: Mapped[bool] = mapped_column(Boolean, default=False)
    allocation_percent: Mapped[float] = mapped_column(Float, default=0.0)
    recommendation_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class RFQ(Base, UUIDMixin, TimestampMixin):
    """Request For Quotation issued by Buyer Agent to Seller Agents."""
    __tablename__ = "rfqs"

    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rfq_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    required_delivery_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    target_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    specifications_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="sent")
    created_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)


class RFQRecipient(Base, UUIDMixin):
    """Eligible seller organization targeted in an RFQ broadcast."""
    __tablename__ = "rfq_recipients"

    rfq_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seller_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_profile_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="sent")
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Quotation(Base, UUIDMixin, TimestampMixin):
    """Commercial quotation returned by a Seller Agent."""
    __tablename__ = "quotations"

    rfq_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seller_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_profile_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quote_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    total_price: Mapped[float] = mapped_column(Float, nullable=False)
    available_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False)
    min_order_qty: Mapped[float] = mapped_column(Float, default=1000.0)
    logistics_cost: Mapped[float] = mapped_column(Float, default=0.0)
    packaging_cost: Mapped[float] = mapped_column(Float, default=0.0)
    tax_rate_percent: Mapped[float] = mapped_column(Float, default=18.0)
    volume_tiers_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    warranty_months: Mapped[int] = mapped_column(Integer, default=12)
    delivery_terms: Mapped[str] = mapped_column(String(100), default="FOB Origin")
    discount_percent: Mapped[float] = mapped_column(Float, default=0.0)
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    updated_by_user_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    payment_terms: Mapped[str] = mapped_column(String(100), default="Net 30")
    validity_days: Mapped[int] = mapped_column(Integer, default=30)
    quality_compliance_cert: Mapped[Optional[str]] = mapped_column(String(100), default="ISO-9001 / RoHS")
    status: Mapped[str] = mapped_column(String(50), default="submitted")
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    breakdown_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)


class NegotiationCampaign(Base, UUIDMixin, TimestampMixin):
    """Sourcing & Multi-Agent Negotiation Campaign targeting competing suppliers."""
    __tablename__ = "negotiation_campaigns"

    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    target_quantity: Mapped[int] = mapped_column(Integer, default=50000)
    destination_hub: Mapped[str] = mapped_column(String(255), default="Chennai Logistics Park & Sriperumbudur Hub")
    required_delivery_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    target_unit_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_acceptable_landed_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    min_quality_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    required_certifications: Mapped[List[str]] = mapped_column(JSON_TYPE, default=list)
    permitted_negotiation_range_pct: Mapped[float] = mapped_column(Float, default=15.0)
    allow_supplier_splitting: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(50), default="draft")  # draft, awaiting_approval, approved, active, completed, cancelled
    selected_suppliers: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    approval_thresholds_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    campaign_summary_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    created_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), ForeignKey("users.id"), nullable=True)
    approved_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ScheduledSourcingReview(Base, UUIDMixin, TimestampMixin):
    """Recurring scheduled sourcing review and price refresh automation."""
    __tablename__ = "scheduled_sourcing_reviews"

    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=True, index=True
    )
    frequency: Mapped[str] = mapped_column(String(50), default="monthly")  # biweekly, monthly, quarterly
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    settings_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    last_report_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)


class Negotiation(Base, UUIDMixin, TimestampMixin):
    """Autonomous commercial negotiation protocol between Buyer & Seller Agents."""
    __tablename__ = "negotiations"

    campaign_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("negotiation_campaigns.id", ondelete="CASCADE"), nullable=True, index=True
    )
    rfq_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=True, index=True
    )
    quotation_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("quotations.id", ondelete="CASCADE"), nullable=True, index=True
    )
    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seller_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_profile_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_profiles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    component_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="SET NULL"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(String(50), default="active")  # 'active' | 'agreed' | 'rejected' | 'escalated_to_human' | 'expired'
    communication_channel: Mapped[str] = mapped_column(String(50), default="simulated_demonstration_agent")
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    max_rounds: Mapped[int] = mapped_column(Integer, default=4)
    current_round: Mapped[int] = mapped_column(Integer, default=1)
    target_unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    initial_quoted_price: Mapped[float] = mapped_column(Float, nullable=False)
    current_offered_price: Mapped[float] = mapped_column(Float, nullable=False)
    agreed_unit_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    agreed_lead_time: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    landed_cost: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    landed_cost_breakdown: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    current_counteroffer: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    expiry_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    escalation_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    buyer_policy_limits: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    seller_policy_limits: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)


class NegotiationMessage(Base, UUIDMixin):
    """Round-by-round exchange in an agent negotiation."""
    __tablename__ = "negotiation_messages"

    negotiation_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("negotiations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True, index=True)
    supplier_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True, index=True)
    component_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True, index=True)
    message_type: Mapped[str] = mapped_column(String(50), default="BUYER_COUNTEROFFER")
    sender_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'buyer_agent' | 'seller_agent' | 'buyer_user' | 'seller_user'
    round_number: Mapped[int] = mapped_column(Integer, nullable=False)
    proposed_unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    proposed_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    proposed_lead_time: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR")
    message_text: Mapped[str] = mapped_column(Text, nullable=False)
    structured_terms: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    calculation_evidence_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    is_auto_generated: Mapped[bool] = mapped_column(Boolean, default=True)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class NegotiationEvent(Base, UUIDMixin):
    """Authoritative persisted event representing actual actions in the negotiation workflow."""
    __tablename__ = "negotiation_events"

    campaign_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("negotiation_campaigns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    negotiation_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("negotiations.id", ondelete="CASCADE"), nullable=True, index=True
    )
    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'buyer_agent' | 'seller_agent' | 'buyer_user' | 'seller_user' | 'system'
    round_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    payload_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    policy_check_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class EnterprisePurchaseOrder(Base, UUIDMixin, TimestampMixin):
    """Legally binding B2B purchase order with governance approval status."""
    __tablename__ = "enterprise_purchase_orders"
    __table_args__ = {"extend_existing": True}

    po_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seller_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_profile_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rfq_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    quotation_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    total_amount: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR")
    lead_time_days: Mapped[int] = mapped_column(Integer, nullable=False)
    delivery_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="pending_approval")
    approval_status: Mapped[str] = mapped_column(String(50), default="pending")
    created_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    approved_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)


class ApprovalPolicy(Base, UUIDMixin, TimestampMixin):
    """Configurable governance rule defining financial and risk thresholds."""
    __tablename__ = "approval_policies"

    org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rule_id: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    condition_type: Mapped[str] = mapped_column(String(50), nullable=False)
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False)
    action_type: Mapped[str] = mapped_column(String(50), default="requires_approval")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ApprovalRequest(Base, UUIDMixin, TimestampMixin):
    """Action requiring human executive or manager sign-off."""
    __tablename__ = "approval_requests"

    org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purchase_order_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    recommendation_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(50), default="medium")
    triggered_rules: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    status: Mapped[str] = mapped_column(String(50), default="pending")
    requested_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    reviewed_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    comments: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditEvent(Base, UUIDMixin):
    """Immutable audit trail for all human, agent, and policy actions."""
    __tablename__ = "audit_events"

    org_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True, index=True)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(50), nullable=False)  # 'user' | 'agent' | 'policy_engine'
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    old_values: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON_TYPE, nullable=True)
    new_values: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON_TYPE, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    correlation_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class AgentRun(Base, UUIDMixin):
    """Agent transparency execution log."""
    __tablename__ = "agent_runs"

    org_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True, index=True)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    task_description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="running")
    steps_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    result_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    correlation_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Notification(Base, UUIDMixin):
    """In-app alert notification."""
    __tablename__ = "notifications"

    org_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(50), default="info")
    link_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class QuotationVersion(Base, UUIDMixin):
    """Immutable snapshot of a quotation version for diffing and historical tracking."""
    __tablename__ = "quotation_versions"

    quotation_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("quotations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    total_price: Mapped[float] = mapped_column(Float, nullable=False)
    landed_unit_cost: Mapped[float] = mapped_column(Float, nullable=False)
    volume_tiers_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    logistics_cost: Mapped[float] = mapped_column(Float, default=0.0)
    packaging_cost: Mapped[float] = mapped_column(Float, default=0.0)
    tax_rate_percent: Mapped[float] = mapped_column(Float, default=18.0)
    payment_terms: Mapped[str] = mapped_column(String(100), default="Net 30")
    delivery_terms: Mapped[str] = mapped_column(String(100), default="FOB Origin")
    validity_days: Mapped[int] = mapped_column(Integer, default=30)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=7)
    min_order_qty: Mapped[float] = mapped_column(Float, default=1000.0)
    change_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changed_by_user_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    changed_by_name: Mapped[str] = mapped_column(String(255), default="Seller Rep")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class PriorityWeights(Base, UUIDMixin, TimestampMixin):
    """Configurable MCDA priority weights per buyer organization."""
    __tablename__ = "priority_weights"

    org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    weight_price: Mapped[float] = mapped_column(Float, default=0.30)
    weight_reliability: Mapped[float] = mapped_column(Float, default=0.25)
    weight_lead_time: Mapped[float] = mapped_column(Float, default=0.15)
    weight_capacity: Mapped[float] = mapped_column(Float, default=0.10)
    weight_quality: Mapped[float] = mapped_column(Float, default=0.10)
    weight_logistics: Mapped[float] = mapped_column(Float, default=0.05)
    weight_risk: Mapped[float] = mapped_column(Float, default=0.05)
    weight_switching_cost: Mapped[float] = mapped_column(Float, default=0.00)


class EnterpriseContract(Base, UUIDMixin, TimestampMixin):
    """Commercial supply contract with volume commitments and validity boundaries."""
    __tablename__ = "enterprise_contracts"

    contract_number: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seller_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    supplier_profile_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="active")  # 'draft' | 'active' | 'expiring_soon' | 'expired'
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    renewal_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    contracted_unit_price: Mapped[float] = mapped_column(Float, nullable=False)
    volume_commitment: Mapped[float] = mapped_column(Float, nullable=False)
    fulfilled_volume: Mapped[float] = mapped_column(Float, default=0.0)
    discount_percent: Mapped[float] = mapped_column(Float, default=0.0)
    payment_terms: Mapped[str] = mapped_column(String(100), default="Net 30")
    delivery_terms: Mapped[str] = mapped_column(String(100), default="FOB Origin")
    early_termination_penalty: Mapped[float] = mapped_column(Float, default=50000.0)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class SupplierOnboardingRequest(Base, UUIDMixin, TimestampMixin):
    """Self-service supplier onboarding submission and vetting workflow."""
    __tablename__ = "supplier_onboarding_requests"

    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seller_org_id: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    company_name: Mapped[str] = mapped_column(String(255), nullable=False)
    contact_email: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    business_registration_no: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    location: Mapped[str] = mapped_column(String(255), nullable=False)
    capacity_monthly: Mapped[float] = mapped_column(Float, default=50000.0)
    moq: Mapped[float] = mapped_column(Float, default=1000.0)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=10)
    certifications: Mapped[List[str]] = mapped_column(JSON_TYPE, default=list)
    status: Mapped[str] = mapped_column(String(50), default="under_review")  # 'invited' | 'pending' | 'under_review' | 'approved' | 'rejected'
    review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    reviewed_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)


class SupplierPerformanceRecord(Base, UUIDMixin):
    """Historical supplier performance scorecard entry (OTIF, Quality, Delay)."""
    __tablename__ = "supplier_performance_records"

    supplier_profile_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("supplier_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    buyer_org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    period_label: Mapped[str] = mapped_column(String(50), nullable=False)  # '2026-Q1', '2026-08'
    otif_rate_percent: Mapped[float] = mapped_column(Float, nullable=False)
    quality_rejection_rate_percent: Mapped[float] = mapped_column(Float, nullable=False)
    price_variance_percent: Mapped[float] = mapped_column(Float, default=0.0)
    avg_lead_time_days: Mapped[float] = mapped_column(Float, nullable=False)
    avg_delay_days: Mapped[float] = mapped_column(Float, default=0.0)
    fill_rate_percent: Mapped[float] = mapped_column(Float, default=98.0)
    order_accuracy_percent: Mapped[float] = mapped_column(Float, default=99.0)
    response_time_hours: Mapped[float] = mapped_column(Float, default=4.5)
    health_status: Mapped[str] = mapped_column(String(50), default="healthy")  # 'healthy' | 'watch' | 'at_risk'
    total_orders_evaluated: Mapped[int] = mapped_column(Integer, default=24)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class EnterpriseDocument(Base, UUIDMixin):
    """Organization-isolated document vault (specs, ISO certificates, contract drafts)."""
    __tablename__ = "enterprise_documents"

    org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(100), nullable=False)  # 'quotation' | 'rfq' | 'purchase_order' | 'contract' | 'certification' | 'product_specification'
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=1048576)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/pdf")
    version_number: Mapped[int] = mapped_column(Integer, default=1)
    related_entity_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    related_entity_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    uploaded_by: Mapped[Optional[str]] = mapped_column(Uuid(as_uuid=False), nullable=True)
    is_confidential: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Shipment(Base, UUIDMixin, TimestampMixin):
    """Carrier tracking and logistics status for purchase orders."""
    __tablename__ = "shipments"

    purchase_order_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("enterprise_purchase_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tracking_number: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    carrier_name: Mapped[str] = mapped_column(String(100), default="BlueDart Express")
    shipping_method: Mapped[str] = mapped_column(String(100), default="Air Cargo")
    origin_location: Mapped[str] = mapped_column(String(255), nullable=False)
    destination_location: Mapped[str] = mapped_column(String(255), nullable=False)
    shipped_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    estimated_delivery_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actual_delivery_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    transit_days: Mapped[int] = mapped_column(Integer, default=3)
    delay_days: Mapped[int] = mapped_column(Integer, default=0)
    quantity_shipped: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="in_transit")  # 'manifested' | 'in_transit' | 'customs_hold' | 'out_for_delivery' | 'delivered'
    tracking_events_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)


class DecisionLedger(Base, UUIDMixin):
    """First-class record of procurement sourcing and optimization decisions."""
    __tablename__ = "decision_ledger"

    decision_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    trigger: Mapped[str] = mapped_column(String(100), nullable=False)
    input_dataset_references: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    data_timestamps: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    data_freshness: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    candidate_suppliers: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    rejected_candidates: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    rejection_reasons: Mapped[List[str]] = mapped_column(JSON_TYPE, default=list)
    constraints: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    policy_version: Mapped[str] = mapped_column(String(50), default="v1.4")
    policy_result: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    optimization_model: Mapped[str] = mapped_column(String(150), default="Google OR-Tools MILP")
    optimization_parameters: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    optimization_output: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    expected_financial_impact: Mapped[float] = mapped_column(Float, default=0.0)
    expected_operational_impact: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    human_approval_requirement: Mapped[bool] = mapped_column(Boolean, default=False)
    approver: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    final_decision: Mapped[str] = mapped_column(String(50), default="PROPOSED")
    execution_result: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class WorkflowTransitionHistory(Base, UUIDMixin):
    """Audited state machine transition record for procurement entities."""
    __tablename__ = "workflow_transition_history"

    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    from_state: Mapped[str] = mapped_column(String(50), nullable=False)
    to_state: Mapped[str] = mapped_column(String(50), nullable=False)
    actor_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    actor_name: Mapped[str] = mapped_column(String(255), default="System Workflow Engine")
    actor_role: Mapped[str] = mapped_column(String(100), default="procurement_manager")
    org_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class PolicyDefinition(Base, UUIDMixin, TimestampMixin):
    """Structured, versioned policy-as-code definition."""
    __tablename__ = "policy_definitions"

    policy_id: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(50), default="v1.0")
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    conditions_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    actions_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON_TYPE, default=list)
    severity: Mapped[str] = mapped_column(String(50), default="requires_approval")
    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    effective_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str] = mapped_column(String(255), default="System Admin")
    change_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="active")


class DomainEvent(Base, UUIDMixin):
    """Transactional domain event for event-driven outbox pattern."""
    __tablename__ = "domain_events"

    event_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    aggregate_type: Mapped[str] = mapped_column(String(100), nullable=False)
    aggregate_id: Mapped[str] = mapped_column(String(100), nullable=False)
    org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    payload_json: Mapped[Dict[str, Any]] = mapped_column(JSON_TYPE, default=dict)
    status: Mapped[str] = mapped_column(String(50), default="published")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class FinancialReconciliationRecord(Base, UUIDMixin):
    """4-way match commercial reconciliation between quote, PO, shipment, and invoice."""
    __tablename__ = "financial_reconciliation_records"

    reconciliation_id: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    organization_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quotation_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("quotations.id", ondelete="SET NULL"), nullable=True
    )
    purchase_order_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("enterprise_purchase_orders.id", ondelete="SET NULL"), nullable=True
    )
    shipment_id: Mapped[Optional[str]] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("shipments.id", ondelete="SET NULL"), nullable=True
    )
    invoice_number: Mapped[str] = mapped_column(String(100), nullable=False)
    quoted_amount: Mapped[float] = mapped_column(Float, nullable=False)
    po_amount: Mapped[float] = mapped_column(Float, nullable=False)
    actual_invoiced_amount: Mapped[float] = mapped_column(Float, nullable=False)
    unit_price_variance: Mapped[float] = mapped_column(Float, default=0.0)
    freight_variance: Mapped[float] = mapped_column(Float, default=0.0)
    tax_variance: Mapped[float] = mapped_column(Float, default=0.0)
    quantity_variance: Mapped[float] = mapped_column(Float, default=0.0)
    net_landed_variance: Mapped[float] = mapped_column(Float, default=0.0)
    variance_explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="reconciled")
    reconciled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class DataQualityIssue(Base, UUIDMixin):
    """Catalog, inventory, and supplier profile quality defect."""
    __tablename__ = "data_quality_issues"

    org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_label: Mapped[str] = mapped_column(String(255), nullable=False)
    field_name: Mapped[str] = mapped_column(String(100), nullable=False)
    issue_type: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[str] = mapped_column(String(50), default="warning")
    details: Mapped[str] = mapped_column(Text, nullable=False)
    remediation_action: Mapped[str] = mapped_column(Text, nullable=False)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ProductionLine(Base, UUIDMixin):
    """Factory production line consuming components in the supply chain risk graph."""
    __tablename__ = "production_lines"

    org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    line_code: Mapped[str] = mapped_column(String(50), nullable=False)
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    daily_consumption_units: Mapped[float] = mapped_column(Float, default=3500.0)
    status: Mapped[str] = mapped_column(String(50), default="operational")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class CustomerOrder(Base, UUIDMixin):
    """Downstream customer delivery commitment tied to component supply."""
    __tablename__ = "customer_orders"

    org_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    order_number: Mapped[str] = mapped_column(String(100), nullable=False)
    customer_name: Mapped[str] = mapped_column(String(255), nullable=False)
    component_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), ForeignKey("components.id", ondelete="CASCADE"), nullable=False, index=True
    )
    committed_units: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    financial_value: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="confirmed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


