from enum import Enum
from typing import Optional, Dict, Any, List
from sqlalchemy import String, Float, Boolean, Enum as SQLEnum, ForeignKey, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import Base, TimestampMixin


class PolicyType(str, Enum):
    MAX_SUPPLIER_ALLOCATION = "MAX_SUPPLIER_ALLOCATION"
    PROCUREMENT_VALUE_THRESHOLD = "PROCUREMENT_VALUE_THRESHOLD"
    MIN_SUPPLIER_DIVERSITY = "MIN_SUPPLIER_DIVERSITY"
    MAX_ACCEPTABLE_RISK = "MAX_ACCEPTABLE_RISK"
    SINGLE_SOURCE_PROHIBITION = "SINGLE_SOURCE_PROHIBITION"
    AUTO_EXECUTION_ELIGIBILITY = "AUTO_EXECUTION_ELIGIBILITY"
    ESG_COMPLIANCE_MINIMUM = "ESG_COMPLIANCE_MINIMUM"


class PolicyEnforcementLevel(str, Enum):
    MANDATORY = "MANDATORY"  # Blocks execution if violated
    WARNING = "WARNING"      # Requires managerial signoff
    INFO = "INFO"            # Informational only


class Policy(Base, TimestampMixin):
    __tablename__ = "policies"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    policy_type: Mapped[PolicyType] = mapped_column(SQLEnum(PolicyType), nullable=False)
    enforcement_level: Mapped[PolicyEnforcementLevel] = mapped_column(SQLEnum(PolicyEnforcementLevel), default=PolicyEnforcementLevel.MANDATORY, nullable=False)
    
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_unit: Mapped[str] = mapped_column(String(50), default="PERCENT")  # 'PERCENT', 'USD', 'SCORE', 'COUNT'
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    description: Mapped[str] = mapped_column(Text, nullable=False)
    rule_logic_expression: Mapped[str] = mapped_column(String(255), nullable=False)
    parameters: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)


class PolicyEvaluation(Base, TimestampMixin):
    __tablename__ = "policy_evaluations"

    recommendation_id: Mapped[str] = mapped_column(String(36), ForeignKey("recommendations.id"), index=True, nullable=False)
    policy_id: Mapped[str] = mapped_column(String(36), ForeignKey("policies.id"), index=True, nullable=False)
    
    is_compliant: Mapped[bool] = mapped_column(Boolean, nullable=False)
    actual_value: Mapped[float] = mapped_column(Float, nullable=False)
    threshold_value: Mapped[float] = mapped_column(Float, nullable=False)
    evaluation_result_message: Mapped[str] = mapped_column(Text, nullable=False)
    requires_override: Mapped[bool] = mapped_column(Boolean, default=False)
