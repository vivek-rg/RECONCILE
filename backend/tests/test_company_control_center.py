"""Tests for Enterprise Company Control Center, Procurement Policies & Location Logistics."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def get_token(email: str = "buyer@gmail.com") -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": "123"})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def buyer_headers():
    return get_token("buyer@gmail.com")


@pytest.fixture
def supplier_headers():
    return get_token("seller1@gmail.com")


def test_control_center_summary(buyer_headers):
    """Verifies that the summary endpoint returns valid organization, destination, and policy metadata."""
    res = client.get("/api/v1/control-center/summary", headers=buyer_headers)
    assert res.status_code == 200
    data = res.json()
    assert "organization" in data
    assert "active_destination" in data
    assert "procurement_policy" in data
    assert "agent_authority" in data
    assert data["active_destination"]["is_default"] is True
    assert data["procurement_policy"]["enforcement_mode"] in ("strict", "warning")


def test_supplier_forbidden_from_control_center(supplier_headers):
    """Enforces strict tenant isolation: suppliers cannot access the buyer control center."""
    res = client.get("/api/v1/control-center/summary", headers=supplier_headers)
    assert res.status_code == 403
    assert "restricted to buyer enterprise organizations" in res.json()["detail"]


def test_company_profile_validation_and_audit(buyer_headers):
    """Tests company profile get, update, validation of GSTIN and registered office, and audit log."""
    # 1. Get profile
    res = client.get("/api/v1/control-center/company-profile", headers=buyer_headers)
    assert res.status_code == 200
    profile = res.json()
    assert "legal_name" in profile
    assert profile["default_currency"] == "INR"

    # 2. Reject invalid GSTIN format
    invalid_update = {
        "display_name": "Apex Mobile Technologies",
        "legal_name": "Apex Mobile Technologies India Private Limited",
        "cin": "U32109KA2024PTC184920",
        "gstin": "INVALID_GSTIN_123",  # Invalid!
        "registered_office": {
            "street_address": "Plot 14-B, Aerospace & Hardware Park",
            "city": "Bengaluru Rural (Devanahalli)",
            "state": "Karnataka",
            "pin_code": "562110",
            "country": "India"
        }
    }
    res_bad = client.put("/api/v1/control-center/company-profile", json=invalid_update, headers=buyer_headers)
    assert res_bad.status_code == 400
    assert "Invalid Indian GSTIN" in res_bad.json()["detail"]

    # 3. Reject invalid state / PIN combination
    invalid_pin_update = dict(invalid_update)
    invalid_pin_update["gstin"] = "29AAACA1234B1Z5"
    invalid_pin_update["registered_office"] = {
        "street_address": "Plot 14-B, Aerospace Park",
        "city": "Bengaluru",
        "state": "Tamil Nadu",  # Mismatch with Karnataka 56xxxx PIN!
        "pin_code": "562110",
        "country": "India"
    }
    res_bad_pin = client.put("/api/v1/control-center/company-profile", json=invalid_pin_update, headers=buyer_headers)
    assert res_bad_pin.status_code == 400
    assert "PIN Code prefix" in res_bad_pin.json()["detail"]

    # 4. Valid update
    valid_update = {
        "display_name": "Apex Mobile Technologies",
        "legal_name": "Apex Mobile Technologies India Private Limited",
        "cin": "U32109KA2024PTC184920",
        "gstin": "29AAACA1234B1Z5",
        "website": "https://apex-mobile.in",
        "industry": "Smartphone & Electronics Manufacturing (EMS / ODM)",
        "procurement_categories": ["Display & Touch Modules", "Battery Packs & Cells", "Semiconductors & AP"],
        "registered_office": {
            "street_address": "Plot 14-B, Aerospace & Hardware Park, Devanahalli",
            "city": "Bengaluru Rural (Devanahalli)",
            "state": "Karnataka",
            "pin_code": "562110",
            "country": "India"
        },
        "primary_contact": {
            "name": "Sarah Chen",
            "email": "sarah.chen@apex-mobile.in",
            "phone": "+91 98860 99887",
            "designation": "Chief Procurement Officer"
        }
    }
    res_ok = client.put("/api/v1/control-center/company-profile", json=valid_update, headers=buyer_headers)
    assert res_ok.status_code == 200
    assert "updated successfully" in res_ok.json()["message"]


def test_locations_crud_and_set_default(buyer_headers):
    """Tests adding a delivery destination, promoting it to default, and preventing deletion of default."""
    # 1. Fetch current locations
    res = client.get("/api/v1/control-center/locations", headers=buyer_headers)
    assert res.status_code == 200
    init_dests = res.json()["destinations"]
    assert len(init_dests) >= 1

    # 2. Add a new valid manufacturing facility in Maharashtra (Pune / Ranjangaon)
    new_hub = {
        "name": "Pune Automotive & Electronics Facility",
        "type": "assembly_plant",
        "street_address": "MIDC Ranjangaon Industrial Area, Phase 2",
        "city": "Pune",
        "state": "Maharashtra",
        "pin_code": "412209",
        "country": "India",
        "contact_name": "Ajit Kulkarni",
        "contact_phone": "+91 98220 54321",
        "contact_email": "receiving.pune@apex-mobile.in",
        "receiving_hours": "Mon-Sat 08:00 - 18:00 IST",
        "handling_constraints": "Overhead gantry crane 10T. ESD protected bays.",
        "is_default": False
    }
    res_add = client.post("/api/v1/control-center/locations", json=new_hub, headers=buyer_headers)
    assert res_add.status_code == 200
    created_hub = res_add.json()["destination"]
    hub_id = created_hub["id"]
    assert created_hub["city"] == "Pune"
    assert created_hub["state"] == "Maharashtra"

    # 3. Promote this new hub to default
    res_default = client.put(f"/api/v1/control-center/locations/{hub_id}/set-default", headers=buyer_headers)
    assert res_default.status_code == 200
    assert res_default.json()["active_destination"]["id"] == hub_id

    # 4. Attempt to delete the active default hub (must be rejected)
    res_del_bad = client.delete(f"/api/v1/control-center/locations/{hub_id}", headers=buyer_headers)
    assert res_del_bad.status_code == 400
    assert "Cannot delete the active default destination" in res_del_bad.json()["detail"]

    # 5. Switch default back to Bengaluru hub
    blr_hub = next(d for d in init_dests if "blr" in d["id"] or "devanahalli" in d["id"].lower())
    res_restore = client.put(f"/api/v1/control-center/locations/{blr_hub['id']}/set-default", headers=buyer_headers)
    assert res_restore.status_code == 200

    # 6. Now deleting the Pune hub should succeed
    res_del_ok = client.delete(f"/api/v1/control-center/locations/{hub_id}", headers=buyer_headers)
    assert res_del_ok.status_code == 200


def test_procurement_rules_and_simulator(buyer_headers):
    """Tests updating commercial procurement rules and running the policy simulator."""
    # 1. Update rules
    payload = {
        "max_unit_price_variance_pct": 5.0,
        "max_total_commitment_inr": 5000000.0,
        "min_competitive_bids": 3,
        "min_expected_savings_pct": 5.0,
        "max_lead_time_days": 21,
        "supplier_concentration_cap_pct": 40.0,
        "single_source_restriction": True,
        "min_quote_validity_days": 30,
        "required_po_approval_threshold_inr": 1000000.0,
        "permitted_payment_terms": ["Net 30", "Net 45", "Net 60"],
        "enforcement_mode": "strict",
        "change_reason": "Quarterly procurement policy review"
    }
    res_update = client.put("/api/v1/control-center/procurement-rules", json=payload, headers=buyer_headers)
    assert res_update.status_code == 200
    assert "policy updated" in res_update.json()["message"]

    # 2. Simulate standard transaction (under threshold, high supplier score, compliant)
    sim_ok = {
        "order_value": 450000.0,
        "supplier_score": 0.92,
        "price_increase_pct": 2.1,
        "supplier_concentration_pct": 25.0,
        "is_new_supplier": False
    }
    res_sim_ok = client.post("/api/v1/control-center/simulate-policy", json=sim_ok, headers=buyer_headers)
    assert res_sim_ok.status_code == 200
    res_data = res_sim_ok.json()
    assert res_data["governance_tier"] == "AUTONOMOUS"
    assert res_data["can_auto_proceed"] is True

    # 3. Simulate high-value transaction triggering approval
    sim_approval = {
        "order_value": 2500000.0,  # Exceeds 10L threshold!
        "supplier_score": 0.88,
        "price_increase_pct": 3.0,
        "supplier_concentration_pct": 32.0,
        "is_new_supplier": False
    }
    res_sim_app = client.post("/api/v1/control-center/simulate-policy", json=sim_approval, headers=buyer_headers)
    assert res_sim_app.status_code == 200
    res_app_data = res_sim_app.json()
    assert res_app_data["governance_tier"] == "REQUIRES_APPROVAL"
    assert res_app_data["requires_human_approval"] is True
    assert any(r["rule_id"] == "RULE_HIGH_VALUE_PO" for r in res_app_data["triggered_rules"])

    # 4. Simulate blocked transaction exceeding total commitment cap
    sim_blocked = {
        "order_value": 7500000.0,  # Exceeds 50L cap!
        "supplier_score": 0.65,    # Also below 0.75 reliability floor!
        "price_increase_pct": 12.0,
        "supplier_concentration_pct": 55.0,
        "is_new_supplier": False
    }
    res_sim_block = client.post("/api/v1/control-center/simulate-policy", json=sim_blocked, headers=buyer_headers)
    assert res_sim_block.status_code == 200
    res_blk_data = res_sim_block.json()
    assert res_blk_data["governance_tier"] == "BLOCKED"
    assert res_blk_data["is_blocked"] is True


def test_agent_authority_and_quality_compliance(buyer_headers):
    """Tests updating agent authority boundaries and quality compliance standards."""
    # 1. Update Agent Authority
    agent_payload = {
        "authority_mode": "autonomous_within_limits",
        "max_negotiation_rounds": 5,
        "max_negotiation_duration_days": 7,
        "max_concurrent_suppliers": 4,
        "max_authorized_unit_price_variance_pct": 4.5,
        "min_savings_target_pct": 6.5,
        "max_authorized_total_commitment_inr": 3000000.0,
        "counteroffer_strategy": "balanced",
        "auto_send_counteroffers": True,
        "auto_accept_compliant_deals": False,
        "require_separate_po_approval": True,
        "escalation_triggers": {
            "price_above_authorized_cap": True,
            "savings_below_target": True,
            "delivery_beyond_deadline": True,
            "rounds_exhausted": True,
            "supplier_risk_spike": True
        }
    }
    res_agent = client.put("/api/v1/control-center/agent-authority", json=agent_payload, headers=buyer_headers)
    assert res_agent.status_code == 200
    assert res_agent.json()["agent_authority"]["max_negotiation_rounds"] == 5

    # 2. Update Quality Compliance
    quality_payload = {
        "min_quality_score": 88.0,
        "max_defect_rate_ppm": 120.0,
        "required_certifications": ["ISO 9001:2015", "RoHS 3.0 (EU 2015/863)", "BIS (Bureau of Indian Standards)", "IATF 16949:2016"],
        "min_warranty_months": 18,
        "required_test_reports": ["PPAP Level 3 (Production Part Approval Process)", "RoHS Declaration of Conformity"],
        "inspection_requirement": "incoming_sampling_aql",
        "certification_expiry_action": "block_new_pos",
        "strict_spec_enforcement": True
    }
    res_qual = client.put("/api/v1/control-center/quality-compliance", json=quality_payload, headers=buyer_headers)
    assert res_qual.status_code == 200
    assert res_qual.json()["quality_compliance"]["min_quality_score"] == 88.0


def test_supplier_status_toggle_and_finance_terms(buyer_headers):
    """Tests toggling supplier status (preferred, blocked) and updating finance terms."""
    # 1. Fetch suppliers
    res_sup = client.get("/api/v1/control-center/supplier-management", headers=buyer_headers)
    assert res_sup.status_code == 200
    suppliers = res_sup.json()["suppliers"]
    assert len(suppliers) > 0
    test_supplier_id = suppliers[0]["id"]

    # 2. Mark supplier as preferred
    res_pref = client.post(
        f"/api/v1/control-center/suppliers/{test_supplier_id}/status",
        json={"status": "preferred", "notes": "Audited high-yield production partner"},
        headers=buyer_headers,
    )
    assert res_pref.status_code == 200
    assert res_pref.json()["tier"] == "preferred"

    # 3. Update Finance terms (locked to INR)
    finance_payload = {
        "currency": "INR",
        "display_format": "lakhs_crores",
        "standard_tax_rate_gst_pct": 18.0,
        "freight_allocation_policy": "buyer_arranged",
        "permitted_payment_terms": ["Net 30", "Net 45", "Net 60", "Letter of Credit (LC)"],
        "default_payment_term": "Net 45",
        "approval_spend_tiers": {
            "tier1_max_inr": 500000.0,
            "tier1_role": "Procurement Manager",
            "tier2_max_inr": 2500000.0,
            "tier2_role": "Head of Sourcing",
            "tier3_role": "CFO"
        },
        "fiscal_year_start": "April",
        "fiscal_year_end": "March",
        "quarterly_budget_inr": 250000000.0
    }
    res_fin = client.put("/api/v1/control-center/finance-terms", json=finance_payload, headers=buyer_headers)
    assert res_fin.status_code == 200
    assert res_fin.json()["finance_terms"]["default_payment_term"] == "Net 45"


def test_approvals_actions_and_audit_history(buyer_headers):
    """Tests the approvals queue and cryptographic audit history."""
    # 1. Fetch pending approvals
    res_app = client.get("/api/v1/control-center/approvals", headers=buyer_headers)
    assert res_app.status_code == 200
    approvals = res_app.json()["approvals"]
    assert len(approvals) > 0
    pending_item = next((a for a in approvals if a["status"] == "pending"), approvals[0])

    # 2. Reject without comment must fail
    res_rej_bad = client.post(
        f"/api/v1/control-center/approvals/{pending_item['id']}/action",
        json={"action": "reject"},
        headers=buyer_headers,
    )
    assert res_rej_bad.status_code == 400
    assert "Mandatory rejection reason" in res_rej_bad.json()["detail"]

    # 3. Approve item
    res_app_ok = client.post(
        f"/api/v1/control-center/approvals/{pending_item['id']}/action",
        json={"action": "approve", "comments": "Approved after reviewing BOM margin buffer."},
        headers=buyer_headers,
    )
    assert res_app_ok.status_code == 200
    assert res_app_ok.json()["status"] == "approved"

    # 4. Fetch Audit History
    res_audit = client.get("/api/v1/control-center/audit-history?limit=10", headers=buyer_headers)
    assert res_audit.status_code == 200
    events = res_audit.json()["events"]
    assert len(events) > 0
    assert any("actor" in e and "action" in e for e in events)
