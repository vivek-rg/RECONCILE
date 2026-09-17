"""Integration tests for Suppliers and Products REST API Endpoints"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_api_list_suppliers(async_client: AsyncClient):
    response = await async_client.get("/api/v1/suppliers")
    assert response.status_code == 200
    suppliers = response.json()
    assert len(suppliers) >= 20
    first = suppliers[0]
    assert "code" in first
    assert "tier" in first
    assert "overall_risk_score" in first


@pytest.mark.asyncio
async def test_api_get_supplier_profile(async_client: AsyncClient):
    response = await async_client.get("/api/v1/suppliers/SUP-001")
    assert response.status_code == 200
    profile = response.json()
    assert profile["code"] == "SUP-001"
    assert "financial_health_score" in profile
    assert "supplied_products" in profile
    assert len(profile["supplied_products"]) > 0
    assert "alternatives_by_product" in profile


@pytest.mark.asyncio
async def test_api_get_supplier_alternatives(async_client: AsyncClient):
    response = await async_client.get("/api/v1/suppliers/SUP-001/alternatives")
    assert response.status_code == 200
    alts = response.json()
    assert len(alts) > 0
    first_map = alts[0]
    assert "product_sku" in first_map
    assert "alternatives" in first_map
    assert len(first_map["alternatives"]) > 0
    top_cand = first_map["alternatives"][0]
    assert "suitability_score" in top_cand
    assert "price_delta_pct" in top_cand


@pytest.mark.asyncio
async def test_api_get_supplier_products(async_client: AsyncClient):
    response = await async_client.get("/api/v1/suppliers/SUP-001/products")
    assert response.status_code == 200
    products = response.json()
    assert len(products) > 0
    first_prod = products[0]
    assert "sku" in first_prod
    assert "unit_price" in first_prod


@pytest.mark.asyncio
async def test_api_list_products(async_client: AsyncClient):
    response = await async_client.get("/api/v1/products")
    assert response.status_code == 200
    products = response.json()
    assert len(products) >= 50
    first = products[0]
    assert "sku" in first
    assert "stock_status" in first
    assert "days_of_supply" in first


@pytest.mark.asyncio
async def test_api_get_product_detail(async_client: AsyncClient):
    response = await async_client.get("/api/v1/products/MCU-32X-PRO")
    assert response.status_code == 200
    detail = response.json()
    assert detail["sku"] == "MCU-32X-PRO"
    assert "qualified_suppliers_count" in detail
    assert detail["qualified_suppliers_count"] >= 2


@pytest.mark.asyncio
async def test_api_get_product_suppliers_sourcing(async_client: AsyncClient):
    response = await async_client.get("/api/v1/products/MCU-32X-PRO/suppliers")
    assert response.status_code == 200
    sourcing = response.json()
    assert sourcing["sku"] == "MCU-32X-PRO"
    assert "suppliers" in sourcing
    assert len(sourcing["suppliers"]) >= 2
