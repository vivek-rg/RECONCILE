import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_policies_and_approvals_api(async_client: AsyncClient):
    # 1. List Policies
    pol_res = await async_client.get("/api/v1/policies")
    assert pol_res.status_code == 200
    policies = pol_res.json()
    assert len(policies) >= 5
    assert any(p["code"] == "POL-MAX-ALLOC" for p in policies)

    # 2. Generate a recommendation to approve/reject
    gen_payload = {
        "scenario_type": "PRICE_SHOCK",
        "trigger_parameters": {
            "supplier_id": "SUP-001",
            "price_increase_percentage": 25.0,
            "product_ids": ["PROD-001"],
        },
        "title": "Governance Approval Test Recommendation",
    }
    rec_res = await async_client.post("/api/v1/recommendations/generate", json=gen_payload)
    assert rec_res.status_code == 201
    rec_id = rec_res.json()["id"]

    # 3. Evaluate Policies on Recommendation
    eval_res = await async_client.post(f"/api/v1/policies/evaluate/{rec_id}")
    assert eval_res.status_code == 200
    eval_data = eval_res.json()
    assert eval_data["recommendation_id"] == rec_id
    assert eval_data["total_policies_checked"] >= 5

    # 4. Check Pending Approvals
    pending_res = await async_client.get("/api/v1/approvals/pending")
    assert pending_res.status_code == 200
    pending = pending_res.json()
    assert any(p["id"] == rec_id for p in pending)

    # 5. Modify Recommendation
    mod_res = await async_client.post(
        f"/api/v1/approvals/{rec_id}/modify",
        json={
            "reviewer_name": "Senior Category Manager",
            "notes": "Requesting 10% higher safety buffer for secondary vendor.",
            "adjusted_parameters": {"safety_buffer_mult": 1.10},
        },
    )
    assert mod_res.status_code == 200
    assert mod_res.json()["action_taken"] == "MODIFIED"
    assert mod_res.json()["new_status"] == "UNDER_REVIEW"

    # 6. Approve Recommendation with Overrides
    approve_res = await async_client.post(
        f"/api/v1/approvals/{rec_id}/approve",
        json={
            "reviewer_name": "Chief Supply Chain Officer",
            "comments": "Approved given high priority production demand.",
            "overrides": [
                {
                    "policy_code": "POL-SPEND-LIMIT",
                    "justification": "Approved under Q3 strategic re-allocation reserve budget.",
                }
            ],
        },
    )
    assert approve_res.status_code == 200
    assert approve_res.json()["action_taken"] == "APPROVED"
    assert approve_res.json()["new_status"] == "APPROVED"
    assert approve_res.json()["audit_log_id"] is not None

    # 7. Generate second recommendation and Reject it
    rec_res_2 = await async_client.post("/api/v1/recommendations/generate", json=gen_payload)
    assert rec_res_2.status_code == 201
    rec_id_2 = rec_res_2.json()["id"]

    reject_res = await async_client.post(
        f"/api/v1/approvals/{rec_id_2}/reject",
        json={
            "reviewer_name": "Procurement Director",
            "rejection_reason": "Vendor negotiation in progress; deferring allocation change.",
        },
    )
    assert reject_res.status_code == 200
    assert reject_res.json()["action_taken"] == "REJECTED"
    assert reject_res.json()["new_status"] == "REJECTED"
