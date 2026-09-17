"""Statistical Z-Score Anomaly Detection Engine.

REPLACES ISOLATION FOREST FOR MVP:
In MSME procurement environments with sparse initial order histories (e.g. 5-30 orders per SKU),
unsupervised machine learning models like Isolation Forest and Autoencoders suffer from extreme
overfitting, high false positive rates, and lack interpretability for auditors.
A rigorous statistical Z-Score check against the supplier's own historical distribution provides:
1. Exact, explainable mathematical boundaries: z = (x - mean) / std_dev.
2. Direct attribution of anomaly flags to percentage price hikes or lead-time blowouts.
3. Zero black-box hallucination.
"""

from typing import Dict, Any, List, Optional
import numpy as np
from sqlalchemy.orm import Session

from app.models.supplier import Supplier, SupplierProduct
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem


def compute_z_score(value: float, history: List[float], fallback_mean: float = 20.0, fallback_std: float = 2.0) -> Dict[str, Any]:
    """Compute z-score and statistical deviation percentage for a new observation."""
    if not history or len(history) < 2:
        # Use fallback standard deviation of 10% of mean if history is minimal
        mean = history[0] if history else fallback_mean
        std = max(0.5, mean * 0.10)
    else:
        mean = float(np.mean(history))
        raw_std = float(np.std(history, ddof=1))
        # Ensure minimum realistic variance floor of 5% of mean
        std = max(0.5, raw_std, mean * 0.05)

    z_score = (value - mean) / std if std > 0 else 0.0
    pct_deviation = ((value - mean) / mean) * 100.0 if mean > 0 else 0.0

    # Flag as anomaly if |z| >= 2.5 or percentage deviation >= +25% or <= -35%
    is_anomaly = bool(abs(z_score) >= 2.5 or pct_deviation >= 25.0 or pct_deviation <= -35.0)

    return {
        "value": value,
        "historical_mean": round(mean, 2),
        "historical_std": round(std, 2),
        "z_score": round(z_score, 3),
        "pct_deviation": round(pct_deviation, 2),
        "is_anomaly": is_anomaly,
        "sample_size": len(history)
    }


def check_supplier_product_anomaly(
    supplier_id: str,
    product_id: str,
    new_price: Optional[float],
    new_lead_time_days: Optional[int],
    db: Session,
) -> Dict[str, Any]:
    """Check whether a newly quoted price or lead time is an anomaly for the given supplier."""
    # 1. Fetch historical purchase order prices for this supplier and product
    history_items = (
        db.query(PurchaseOrderItem.price)
        .join(PurchaseOrder, PurchaseOrderItem.po_id == PurchaseOrder.id)
        .filter(
            PurchaseOrder.supplier_id == supplier_id,
            PurchaseOrderItem.product_id == product_id
        )
        .all()
    )
    price_history = [float(row[0]) for row in history_items]

    # If no PO history, fetch current catalog baseline price
    current_sp = (
        db.query(SupplierProduct)
        .filter(
            SupplierProduct.supplier_id == supplier_id,
            SupplierProduct.product_id == product_id
        )
        .first()
    )
    if not price_history and current_sp:
        # Generate baseline distribution around catalog price
        base_p = current_sp.price
        price_history = [base_p * 0.98, base_p * 1.0, base_p * 1.02]

    # Lead time history from catalog or PO delays
    lead_time_base = current_sp.lead_time_days if current_sp else 7
    lead_time_history = [lead_time_base - 1, lead_time_base, lead_time_base + 1]

    # Evaluate price anomaly
    price_eval = None
    if new_price is not None:
        price_eval = compute_z_score(new_price, price_history, fallback_mean=current_sp.price if current_sp else 20.0)

    # Evaluate lead-time anomaly
    lead_time_eval = None
    if new_lead_time_days is not None:
        lead_time_eval = compute_z_score(float(new_lead_time_days), [float(x) for x in lead_time_history], fallback_mean=float(lead_time_base))

    is_overall_anomaly = bool(
        (price_eval and price_eval["is_anomaly"]) or
        (lead_time_eval and lead_time_eval["is_anomaly"])
    )

    return {
        "supplier_id": supplier_id,
        "product_id": product_id,
        "is_overall_anomaly": is_overall_anomaly,
        "price_analysis": price_eval,
        "lead_time_analysis": lead_time_eval,
    }
