from fastapi import APIRouter
from app.api.v1.endpoints import (
    ingestion,
    suppliers,
    products,
    risks,
    opportunities,
    demand,
    inventory,
    impact,
    optimization,
    agents,
    recommendations,
    policies,
    approvals,
    executions,
    audit,
)

api_router = APIRouter()

# Register endpoint routers
api_router.include_router(ingestion.router)
api_router.include_router(suppliers.router)
api_router.include_router(products.router)
api_router.include_router(risks.router)
api_router.include_router(opportunities.router)
api_router.include_router(demand.router)
api_router.include_router(inventory.router)
api_router.include_router(impact.router)
api_router.include_router(optimization.router)
api_router.include_router(agents.router)
api_router.include_router(recommendations.router)
api_router.include_router(policies.router)
api_router.include_router(approvals.router)
api_router.include_router(executions.router)
api_router.include_router(audit.router)


@api_router.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "online",
        "service": "RECONCILE Core Engine",
        "version": "1.0.0",
        "layers": [
            "Data Ingestion & Connectors",
            "Knowledge Model & Supplier Profiles",
            "Risk & Opportunity Engines",
            "Demand & Inventory Engine",
            "Impact Analysis & Blast Radius",
            "OR-Tools Optimization",
            "Multi-Agent Orchestrator",
            "Policy & Governance",
            "Simulated Execution",
            "Audit & Outcomes",
        ],
    }
