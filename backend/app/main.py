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
from app.api.routes_auth import router as auth_router
from app.api.routes_components import router as components_router
from app.api.routes_rfq import router as rfq_router
from app.api.routes_negotiation import router as negotiation_router
from app.api.routes_agent_activity import router as agent_activity_router
from app.api.routes_seller import router as seller_router
from app.api.routes_quotation_mgmt import router as quotation_mgmt_router
from app.api.routes_supplier_scorecard import router as supplier_scorecard_router
from app.api.routes_contracts_orders import router as contracts_orders_router
from app.api.routes_copilot import router as copilot_router
from app.api.routes_decision_ledger import router as decision_ledger_router
from app.api.routes_workflow import router as workflow_router
from app.api.routes_policy_engine import router as policy_engine_router
from app.api.routes_risk_graph import router as risk_graph_router
from app.api.routes_observability import router as observability_router
from app.api.routes_governance import router as governance_router
from app.api.routes_reconciliation import router as reconciliation_router
from app.api.routes_data_quality import router as data_quality_router
from app.api.routes_component_sourcing import router as sourcing_router
from app.api.routes_negotiation_campaigns import router as campaigns_router
from app.api.routes_intelligence_reports import router as reports_router
from app.api.routes_disruption_monitoring import router as disruption_monitoring_router
from app.api.routes_organization_settings import router as organization_settings_router
from app.api.routes_company_control_center import router as company_control_center_router

app = FastAPI(
    title="RECONCILE Enterprise Platform",
    version="4.0.0",
    description="Enterprise Supply Chain Intelligence, Procurement Optimization & Agent-to-Agent Commerce Platform",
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
app.include_router(auth_router, prefix=settings.API_V1_STR, tags=["Authentication & Tenant Isolation"])
app.include_router(organization_settings_router, prefix=settings.API_V1_STR, tags=["Buyer Organization & Delivery Settings"])
app.include_router(company_control_center_router, prefix=settings.API_V1_STR, tags=["Enterprise Company Control Center"])
app.include_router(components_router, prefix=settings.API_V1_STR, tags=["Component Intelligence & BOM"])
app.include_router(sourcing_router, prefix=settings.API_V1_STR, tags=["Component Sourcing Intelligence"])
app.include_router(campaigns_router, prefix=settings.API_V1_STR, tags=["Multi-Agent AI Negotiation Campaigns"])
app.include_router(reports_router, prefix=settings.API_V1_STR, tags=["Intelligence Reports & Decision Analytics"])
app.include_router(disruption_monitoring_router, prefix=settings.API_V1_STR, tags=["Disruption Intelligence & Risk Monitoring"])
app.include_router(rfq_router, prefix=settings.API_V1_STR, tags=["RFQ Broadcast & Quote Normalization"])
app.include_router(negotiation_router, prefix=settings.API_V1_STR, tags=["Agent-to-Agent Negotiation Engine"])
app.include_router(agent_activity_router, prefix=settings.API_V1_STR, tags=["Multi-Agent Activity & Observability"])
app.include_router(seller_router, prefix=settings.API_V1_STR, tags=["Seller Organization Workspace"])
app.include_router(quotation_mgmt_router, prefix=settings.API_V1_STR, tags=["Quotation Management"])
app.include_router(supplier_scorecard_router, prefix=settings.API_V1_STR, tags=["Supplier Scorecards & Intelligence"])
app.include_router(contracts_orders_router, prefix=settings.API_V1_STR, tags=["Contracts, Orders & Logistics"])
app.include_router(copilot_router, prefix=settings.API_V1_STR, tags=["AI Copilot & Operations Hub"])
app.include_router(decision_ledger_router, prefix=settings.API_V1_STR, tags=["Procurement Decision Ledger & Explainability"])
app.include_router(workflow_router, prefix=settings.API_V1_STR, tags=["State-Machine Workflow Engine"])
app.include_router(policy_engine_router, prefix=settings.API_V1_STR, tags=["Policy-as-Code Engine v1.4"])
app.include_router(risk_graph_engine_router := risk_graph_router, prefix=settings.API_V1_STR, tags=["Multi-Tier Procurement Risk Graph"])
app.include_router(observability_router, prefix=settings.API_V1_STR, tags=["Operations Center & Observability"])
app.include_router(governance_router, prefix=settings.API_V1_STR, tags=["AI Governance Center & Agent Permissions"])
app.include_router(reconciliation_router, prefix=settings.API_V1_STR, tags=["4-Way Commercial Financial Reconciliation"])
app.include_router(data_quality_router, prefix=settings.API_V1_STR, tags=["Data Quality Engine"])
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
