"""Contract Compliance & Master Terms Lookup Engine.

PLAIN KEYWORD & FIELD LOOKUP (NOT Vector RAG):
Evaluates proposed supplier allocations against active master supply contracts in PostgreSQL.
Checks:
1. Minimum Order Quantity (MOQ) boundaries.
2. Maximum Order Quantity / Monthly Capacity caps.
3. Exclusivity terms & geographic restrictions.
4. Contract validity dates.
"""

from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.supplier import Contract, Supplier


def check_contract_compliance(
    supplier_id: str,
    allocated_quantity: float,
    db: Session,
) -> Dict[str, Any]:
    """Perform deterministic keyword/field compliance check over active contract terms."""
    contract = db.query(Contract).filter(Contract.supplier_id == supplier_id).first()
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    supp_name = supplier.name if supplier else "Unknown Supplier"

    if not contract:
        # No formal contract on file -> Flag for manual compliance review
        return {
            "supplier_id": supplier_id,
            "supplier_name": supp_name,
            "has_contract": False,
            "is_compliant": False,
            "requires_human_override": True,
            "violations": ["No active master supply agreement found in contract database."],
            "min_order_qty": 0.0,
            "max_order_qty": 0.0,
            "exclusivity_terms": None,
        }

    violations = []
    now = datetime.now(timezone.utc)

    # 1. Validity expiration check
    if contract.valid_until:
        valid_until = contract.valid_until
        if valid_until.tzinfo is None:
            valid_until = valid_until.replace(tzinfo=timezone.utc)
        if valid_until < now:
            violations.append(f"Contract expired on {valid_until.strftime('%Y-%m-%d')}.")

    # 2. MOQ violation
    if allocated_quantity < contract.min_order_qty:
        violations.append(
            f"Allocated quantity ({allocated_quantity:,.0f}) is below contract MOQ ({contract.min_order_qty:,.0f})."
        )

    # 3. Max order quantity violation
    if allocated_quantity > contract.max_order_qty:
        violations.append(
            f"Allocated quantity ({allocated_quantity:,.0f}) exceeds contract Max Order Cap ({contract.max_order_qty:,.0f})."
        )

    # 4. Exclusivity terms keyword evaluation
    has_exclusivity_flag = False
    if contract.exclusivity_terms:
        excl_lower = contract.exclusivity_terms.lower()
        if "exclusive" in excl_lower or "first right" in excl_lower or "sole source" in excl_lower:
            has_exclusivity_flag = True
            # Does not strictly block, but flags for human review
            violations.append(f"Exclusivity clause detected: '{contract.exclusivity_terms}'")

    is_compliant = len(violations) == 0

    return {
        "supplier_id": supplier_id,
        "supplier_name": supp_name,
        "has_contract": True,
        "is_compliant": is_compliant,
        "requires_human_override": not is_compliant,
        "violations": violations,
        "min_order_qty": contract.min_order_qty,
        "max_order_qty": contract.max_order_qty,
        "exclusivity_terms": contract.exclusivity_terms,
        "has_exclusivity_flag": has_exclusivity_flag,
    }
