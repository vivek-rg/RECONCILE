"""Integration tests for Risk and Opportunity REST API endpoints"""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_trigger_risk_evaluation_api(async_client: AsyncClient):
    response = await async_client.post("/api/v1/risks/evaluate")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "risks_detected" in data


@pytest.mark.asyncio
async def test_get_risks_list_api(async_client: AsyncClient):
    await async_client.post("/api/v1/risks/evaluate")
    response = await async_client.get("/api/v1/risks")
    assert response.status_code == 200
    risks = response.json()
    assert len(risks) > 0
    first = risks[0]
    assert "title" in first
    assert "category" in first
    assert "severity" in first
    assert "composite_risk_score" in first


@pytest.mark.asyncio
async def test_get_risk_summary_api(async_client: AsyncClient):
    await async_client.post("/api/v1/risks/evaluate")
    response = await async_client.get("/api/v1/risks/summary")
    assert response.status_code == 200
    summary = response.json()
    assert "overall_network_risk_score" in summary
    assert "total_active_risks" in summary
    assert "categories_breakdown" in summary


@pytest.mark.asyncio
async def test_trigger_opportunity_scan_api(async_client: AsyncClient):
    response = await async_client.post("/api/v1/opportunities/scan")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "SUCCESS"
    assert "opportunities_found" in data
    assert "total_potential_savings_usd" in data


@pytest.mark.asyncio
async def test_get_opportunities_list_api(async_client: AsyncClient):
    await async_client.post("/api/v1/opportunities/scan")
    response = await async_client.get("/api/v1/opportunities")
    assert response.status_code == 200
    opps = response.json()
    assert len(opps) > 0
    first = opps[0]
    assert "title" in first
    assert "type" in first
    assert "estimated_annual_savings" in first
    assert first["estimated_annual_savings"] > 0


@pytest.mark.asyncio
async def test_get_opportunity_summary_api(async_client: AsyncClient):
    await async_client.post("/api/v1/opportunities/scan")
    response = await async_client.get("/api/v1/opportunities/summary")
    assert response.status_code == 200
    summary = response.json()
    assert "total_opportunities" in summary
    assert "total_projected_annual_savings_usd" in summary
    assert summary["total_projected_annual_savings_usd"] > 0
