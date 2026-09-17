"""API route tests for Phase 1."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_api_list_suppliers_and_provenance_filter(async_client: AsyncClient):
    """Test GET /api/v1/suppliers with provenance filtering."""
    response = await async_client.get("/api/v1/suppliers")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 35

    # Filter by real_pilot
    res_pilot = await async_client.get("/api/v1/suppliers?provenance=real_pilot")
    assert res_pilot.status_code == 200
    pilot_data = res_pilot.json()
    assert len(pilot_data) >= 2
    for s in pilot_data:
        assert s["data_provenance"] == "real_pilot"

    # Filter by synthetic
    res_synth = await async_client.get("/api/v1/suppliers?provenance=synthetic")
    assert res_synth.status_code == 200
    synth_data = res_synth.json()
    assert len(synth_data) >= 35
    for s in synth_data:
        assert s["data_provenance"] == "synthetic"


@pytest.mark.asyncio
async def test_api_get_supplier_detail(async_client: AsyncClient):
    """Test GET /api/v1/suppliers/{id}."""
    list_res = await async_client.get("/api/v1/suppliers")
    first_supp = list_res.json()[0]

    detail_res = await async_client.get(f"/api/v1/suppliers/{first_supp['id']}")
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["name"] == first_supp["name"]
    assert "supplier_products" in detail
    assert "contracts" in detail


@pytest.mark.asyncio
async def test_api_list_products(async_client: AsyncClient):
    """Test GET /api/v1/products."""
    response = await async_client.get("/api/v1/products")
    assert response.status_code == 200
    products = response.json()
    assert len(products) >= 10
    assert any(p["name"].startswith("Heavy-Duty Corrugated") for p in products)


@pytest.mark.asyncio
async def test_api_dashboard_summary(async_client: AsyncClient):
    """Test GET /api/v1/dashboard/summary."""
    response = await async_client.get("/api/v1/dashboard/summary")
    assert response.status_code == 200
    summary = response.json()
    assert summary["total_suppliers"] >= 37
    assert "synthetic" in summary["suppliers_by_provenance"]
    assert "real_pilot" in summary["suppliers_by_provenance"]
