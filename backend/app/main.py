"""FastAPI Main Application Entrypoint for RECONCILE v3."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.api.routes_suppliers import router as suppliers_router
from app.api.routes_dashboard import router as dashboard_router
from app.api.routes_events import router as events_router
from app.api.routes_intelligence import router as intelligence_router
from app.api.routes_recommendations import router as recommendations_router
from app.api.routes_messaging import router as messaging_router
from app.api.routes_audit import router as audit_router
from app.api.routes_whatif import router as whatif_router

app = FastAPI(
    title=settings.APP_NAME,
    version="3.0.0",
    description="RECONCILE v3: Policy-Governed Decision Engine for MSME Manufacturers",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
)

# Setup CORS for Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(suppliers_router, prefix=settings.API_V1_STR, tags=["Suppliers & Products"])
app.include_router(dashboard_router, prefix=settings.API_V1_STR, tags=["Executive Dashboard"])
app.include_router(events_router, prefix=settings.API_V1_STR, tags=["Disruption Events & Signal Ingestion"])
app.include_router(intelligence_router, prefix=settings.API_V1_STR, tags=["Intelligence & Impact Engine"])
app.include_router(recommendations_router, prefix=settings.API_V1_STR, tags=["Optimization & Recommendations"])
app.include_router(messaging_router, prefix=settings.API_V1_STR, tags=["Reasoning, Messaging & Contracts"])
app.include_router(audit_router, prefix=settings.API_V1_STR, tags=["Audit Trail & Governance History"])
app.include_router(whatif_router, prefix=settings.API_V1_STR, tags=["What-If Scenario Simulation"])


@app.get("/")
async def root():
    return {
        "platform": "RECONCILE v3",
        "description": "Policy-governed decision engine for MSME manufacturers",
        "api_docs": f"{settings.API_V1_STR}/docs",
        "status": "healthy"
    }


@app.get("/health")
async def health_check():
    return {"status": "ok", "version": "3.0.0"}
