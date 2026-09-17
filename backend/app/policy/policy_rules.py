"""Configurable policy thresholds and rule definitions.

Rules:
1. Low-risk auto-proceed:
   - Expected savings below configured threshold (e.g. $10,000)
   - All allocated backup suppliers are known/existing partners
   - Zero contract compliance violations or exclusivity flags
   -> Auto-approves and creates draft PO with zero human input.
2. High-risk / New supplier / Contract flag:
   - Any new/unproven supplier
   - Savings / PO value exceeding threshold
   - Any contract compliance violation or exclusivity warning
   -> Strictly blocks pending explicit human approval.
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class PolicyThresholdConfig(BaseModel):
    """Configurable policy threshold configuration (not hardcoded)."""
    max_auto_approved_savings: float = Field(
        default=10000.0,
        description="Maximum expected savings allowed for zero-human-touch auto-execution."
    )
    max_auto_po_value: float = Field(
        default=50000.0,
        description="Maximum total purchase order value allowed for auto-execution."
    )
    require_existing_partner: bool = Field(
        default=True,
        description="Whether all allocated suppliers must be known/existing partners to auto-proceed."
    )
    require_zero_contract_flags: bool = Field(
        default=True,
        description="Whether any contract violation/exclusivity flag forces human approval."
    )


# Active default policy configuration
DEFAULT_POLICY_CONFIG = PolicyThresholdConfig()


class PolicyDecision(BaseModel):
    """Structured decision output from Policy Engine."""
    recommendation_id: str
    decision: str  # 'AUTO_PROCEED' | 'REQUIRES_HUMAN_APPROVAL' | 'REJECT_BLOCKED'
    rule_id: str
    rule_description: str
    can_auto_proceed: bool
    requires_human_approval: bool
    contract_flags: List[str] = Field(default_factory=list)
    supplier_status_flags: List[str] = Field(default_factory=list)
    evaluated_thresholds: Dict[str, Any] = Field(default_factory=dict)
