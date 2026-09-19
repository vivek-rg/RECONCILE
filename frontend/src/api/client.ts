import {
  Supplier,
  Product,
  RiskEvent,
  Recommendation,
  Policy,
  Execution,
  AuditLog,
  OutcomeAnalytics,
} from '../types';

const API_BASE = '/api/v1';

let authToken: string | null = localStorage.getItem('reconcile_token');

export function setAuthToken(token: string | null) {
  authToken = token;
  if (token) {
    localStorage.setItem('reconcile_token', token);
  } else {
    localStorage.removeItem('reconcile_token');
  }
}

export function getAuthToken(): string | null {
  return authToken || localStorage.getItem('reconcile_token');
}

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const token = getAuthToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options?.headers as Record<string, string>),
  };

  const res = await fetch(`${API_BASE}${url}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    let errorDetail = res.statusText;
    try {
      const err = await res.json();
      errorDetail = err.detail || JSON.stringify(err);
    } catch (_) {}
    throw new Error(errorDetail);
  }

  return res.json();
}

export const api = {
  // Authentication & Multi-Tenancy
  login: (email: string, password = '123') =>
    fetchJson<{ access_token: string; token_type: string; user: any }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),
  getMe: () => fetchJson<any>('/auth/me'),
  getDemoAccounts: () => fetchJson<{ accounts: any[] }>('/auth/demo-accounts'),

  // Component Intelligence (BOM & Sourcing)
  getComponents: () => fetchJson<any[]>('/components'),
  getComponentDetail: (id: string) => fetchJson<any>(`/components/${id}`),
  explainComponentSourcing: (id: string) => fetchJson<any>(`/components/${id}/explain`, { method: 'POST' }),

  // RFQ Broadcast & Quote Normalization
  broadcastRfq: (data: { component_id: string; target_quantity: number; required_delivery_days: number; target_price?: number; notes?: string }) =>
    fetchJson<any>('/rfqs/broadcast', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getRfqs: () => fetchJson<any[]>('/rfqs'),
  getRfqQuotes: (rfqId: string) => fetchJson<{ rfq: any; quotes: any[] }>(`/rfqs/${rfqId}/quotes`),
  optimizeRfq: (rfqId: string) => fetchJson<any>(`/rfqs/${rfqId}/optimize`, { method: 'POST' }),
  awardRfq: (rfqId: string, winner_supplier_id: string, notes?: string) =>
    fetchJson<any>(`/rfqs/${rfqId}/award`, {
      method: 'POST',
      body: JSON.stringify({ winner_supplier_id, notes }),
    }),

  // Agent-to-Agent Negotiation Engine
  initiateNegotiation: (data: { quotation_id: string; target_price?: number; initial_message?: string }) =>
    fetchJson<any>('/negotiations/initiate', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getNegotiation: (id: string) => fetchJson<any>(`/negotiations/${id}`),
  executeNegotiationRound: (id: string, data: { action: 'counter' | 'accept' | 'reject' | 'clarify'; counter_price?: number; message_text?: string }) =>
    fetchJson<any>(`/negotiations/${id}/round`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  acceptNegotiationOffer: (id: string) =>
    fetchJson<any>(`/negotiations/${id}/accept`, { method: 'POST' }),

  // Multi-Agent Activity & Observability
  getAgentRuns: () => fetchJson<any[]>('/agent-activity/runs'),
  getAgentLiveStatus: () => fetchJson<any>('/agent-activity/live-status'),

  // Seller Organization Workspace
  getSellerOverview: () => fetchJson<any>('/seller/overview'),
  getSellerCatalog: () => fetchJson<any[]>('/seller/catalog'),
  getSellerOrders: () => fetchJson<any[]>('/seller/orders'),

  // Existing Suppliers & Products
  getSuppliers: () => fetchJson<Supplier[]>('/suppliers'),
  getSupplierDetail: (id: string) => fetchJson<Supplier>(`/suppliers/${id}`),
  getProducts: () => fetchJson<Product[]>('/products'),

  // Risk & Opportunities
  getRisks: () => fetchJson<RiskEvent[]>('/risks'),
  getOpportunities: () => fetchJson<any[]>('/opportunities'),

  // Recommendations
  getRecommendations: (scenario?: string, status?: string) => {
    const params = new URLSearchParams();
    if (scenario) params.append('scenario', scenario);
    if (status) params.append('status', status);
    const query = params.toString() ? `?${params.toString()}` : '';
    return fetchJson<Recommendation[]>(`/recommendations${query}`);
  },
  getRecommendationDetail: (id: string) => fetchJson<Recommendation>(`/recommendations/${id}`),
  generateRecommendation: (scenario_type: string, trigger_parameters: Record<string, any>, title?: string) =>
    fetchJson<Recommendation>('/recommendations/generate', {
      method: 'POST',
      body: JSON.stringify({ scenario_type, trigger_parameters, title }),
    }),
  selectAlternative: (recId: string, alternative_id: string) =>
    fetchJson<Recommendation>(`/recommendations/${recId}/select-alternative`, {
      method: 'POST',
      body: JSON.stringify({ alternative_id }),
    }),

  // Policies & Approvals
  getPolicies: () => fetchJson<Policy[]>('/policies'),
  evaluatePolicies: (recId: string) => fetchJson<any>(`/policies/evaluate/${recId}`, { method: 'POST' }),
  getPendingApprovals: () => fetchJson<Recommendation[]>('/approvals/pending'),
  approveRecommendation: (recId: string, reviewer_name: string, comments?: string, overrides: any[] = []) =>
    fetchJson<any>(`/approvals/${recId}/approve`, {
      method: 'POST',
      body: JSON.stringify({ reviewer_name, comments, overrides }),
    }),
  rejectRecommendation: (recId: string, reviewer_name: string, rejection_reason: string) =>
    fetchJson<any>(`/approvals/${recId}/reject`, {
      method: 'POST',
      body: JSON.stringify({ reviewer_name, rejection_reason }),
    }),

  // Execution
  executeRecommendation: (recId: string, operator_id = 'Ops Director') =>
    fetchJson<Execution>(`/executions/execute/${recId}`, {
      method: 'POST',
      body: JSON.stringify({
        execution_connector: 'Simulated Enterprise Gateway (SAP S/4HANA & Blue Yonder)',
        operator_id,
        auto_sync_inventory: true,
        generate_rfqs: true,
      }),
    }),
  getExecutions: () => fetchJson<any[]>('/executions'),
  getExecutionDetail: (id: string) => fetchJson<Execution>(`/executions/${id}`),

  // Audit & Outcomes
  getAuditLogs: (limit = 25) => fetchJson<AuditLog[]>(`/audit/logs?limit=${limit}`),
  getOutcomesAnalytics: () => fetchJson<OutcomeAnalytics>('/audit/outcomes/analytics'),
  submitFeedback: (recommendation_id: string, rating: number, feedback_text: string) =>
    fetchJson<any>('/audit/feedback', {
      method: 'POST',
      body: JSON.stringify({ recommendation_id, rating, feedback_text }),
    }),

  // Enterprise Quotation Management & Versioning
  calculateLandedCost: (data: any) =>
    fetchJson<{ status: string; breakdown: any }>('/quotations/calculate-landed-cost', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateQuotationManual: (quotationId: string, data: any) =>
    fetchJson<any>(`/quotations/${quotationId}/update-manual`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getQuotationVersions: (quotationId: string) =>
    fetchJson<{ status: string; quotation_id: string; quote_number: string; current_version_number: number; versions: any[] }>(`/quotations/${quotationId}/versions`),

  // Supplier Intelligence, Scorecards & MCDA Priority Weights
  getSupplierScorecards: (buyerOrgId?: string) => {
    const q = buyerOrgId ? `?buyer_org_id=${buyerOrgId}` : '';
    return fetchJson<{ status: string; scorecards: any[] }>(`/supplier-scorecards${q}`);
  },
  getPriorityWeights: (orgId: string) =>
    fetchJson<{ status: string; weights: any }>(`/supplier-scorecards/weights?org_id=${orgId}`),
  updatePriorityWeights: (data: any) =>
    fetchJson<any>('/supplier-scorecards/weights', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getConcentrationAnalysis: (orgId: string, threshold = 70.0) =>
    fetchJson<any>(`/supplier-scorecards/concentration?org_id=${orgId}&threshold_percent=${threshold}`),
  getSwitchingCosts: (componentId: string) =>
    fetchJson<any>(`/supplier-scorecards/switching-costs?component_id=${componentId}`),
  getOnboardingRequests: (buyerOrgId: string) =>
    fetchJson<{ status: string; requests: any[] }>(`/supplier-scorecards/onboarding?buyer_org_id=${buyerOrgId}`),
  submitOnboardingRequest: (data: any) =>
    fetchJson<any>('/supplier-scorecards/onboarding', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  reviewOnboardingRequest: (requestId: string, data: any) =>
    fetchJson<any>(`/supplier-scorecards/onboarding/${requestId}/review`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    }),

  // Contracts, Purchase Order Shipments & Document Vault
  getPurchaseOrders: (orgId?: string) => {
    const q = orgId ? `?org_id=${orgId}` : '';
    return fetchJson<{ status: string; purchase_orders: any[] }>(`/purchase-orders${q}`);
  },
  getContracts: (orgId: string) =>
    fetchJson<{ status: string; contracts: any[] }>(`/contracts?org_id=${orgId}`),
  createContract: (data: any) =>
    fetchJson<any>('/contracts', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updatePOLifecycle: (poId: string, data: any) =>
    fetchJson<any>(`/purchase-orders/${poId}/lifecycle`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getPOShipments: (poId: string) =>
    fetchJson<{ status: string; shipments: any[] }>(`/purchase-orders/${poId}/shipments`),
  createPOShipment: (poId: string, data: any) =>
    fetchJson<any>(`/purchase-orders/${poId}/shipments`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getDocuments: (orgId: string, docType?: string) => {
    const q = docType ? `&doc_type=${docType}` : '';
    return fetchJson<{ status: string; documents: any[] }>(`/documents?org_id=${orgId}${q}`);
  },
  uploadDocument: (data: any) =>
    fetchJson<any>('/documents', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // AI Copilot, Global Search & Bulk CSV
  queryCopilot: (data: { query: string; org_id: string; context_type?: string }) =>
    fetchJson<any>('/copilot/query', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  globalSearch: (query: string, orgId?: string) => {
    const orgParam = orgId ? `&org_id=${orgId}` : '';
    return fetchJson<{ status: string; query: string; results: any[] }>(`/copilot/search?q=${encodeURIComponent(query)}${orgParam}`);
  },
  previewBulkCsv: (data: { import_type: string; csv_content: string; org_id: string }) =>
    fetchJson<any>('/copilot/bulk/import-preview', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  commitBulkCsv: (data: { import_type: string; org_id: string; rows: any[] }) =>
    fetchJson<any>('/copilot/bulk/import-commit', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getReportExportUrl: (reportType: string, orgId: string) =>
    `/api/v1/copilot/reports/export?report_type=${reportType}&org_id=${orgId}`,

  // ==========================================
  // Enterprise Transformation Platform APIs
  // ==========================================

  // Executive Dashboard — Real KPIs from database
  getEnterpriseKPIs: () =>
    fetchJson<{ status: string; currency: string; kpis: any }>('/dashboard/enterprise-kpis'),

  // Decision Ledger & Explainability
  getDecisionLedgerList: (limit = 50) =>
    fetchJson<import('../types').DecisionLedgerItem[]>(`/decision-ledger/list?limit=${limit}`),
  getDecisionDetail: (decisionId: string) =>
    fetchJson<import('../types').DecisionLedgerItem>(`/decision-ledger/${decisionId}`),
  getDecisionTimeline: (decisionId: string) =>
    fetchJson<import('../types').DecisionTimelineResponse>(`/decision-ledger/${decisionId}/timeline`),
  getDecisionTradeOffs: (decisionId: string) =>
    fetchJson<import('../types').TradeOffAnalysisResponse>(`/decision-ledger/${decisionId}/trade-offs`),

  // State-Machine Workflow Engine
  transitionWorkflowState: (data: import('../types').WorkflowTransitionRequest) =>
    fetchJson<any>('/workflow/transition', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getWorkflowHistory: (entityType: string, entityId: string) =>
    fetchJson<import('../types').WorkflowHistoryResponse>(`/workflow/history/${entityType}/${entityId}`),

  // Policy-as-Code Engine v1.4
  getPolicyDefinitions: () =>
    fetchJson<{ active_policies: import('../types').PolicyDefinitionItem[]; policy_engine_version: string; evaluation_mode: string }>('/policies/definitions'),
  simulatePolicy: (context: Record<string, any>, policyVersion = 'v1.4') =>
    fetchJson<import('../types').PolicySimulationResponse>('/policies/simulate', {
      method: 'POST',
      body: JSON.stringify({ policy_version: policyVersion, context }),
    }),
  evaluatePolicy: (context: Record<string, any>) =>
    fetchJson<any>('/policies/evaluate', {
      method: 'POST',
      body: JSON.stringify({ context }),
    }),

  // Multi-Tier Procurement Risk Graph
  getRiskGraphTopology: () =>
    fetchJson<import('../types').RiskGraphTopologyResponse>('/risk-graph/topology'),
  simulateRiskDisruption: (supplierId: string) =>
    fetchJson<import('../types').DisruptionSimulationResponse>('/risk-graph/simulate-disruption', {
      method: 'POST',
      body: JSON.stringify({ supplier_id: supplierId }),
    }),

  // Operations Center & Observability
  getObservabilityMetrics: () =>
    fetchJson<import('../types').SystemObservabilityMetrics>('/observability/metrics'),
  getLifecycleTrace: (traceId: string) =>
    fetchJson<import('../types').LifecycleTraceResponse>(`/observability/trace/${encodeURIComponent(traceId)}`),

  // AI Governance Center
  getAgentGovernanceRegistry: () =>
    fetchJson<import('../types').AgentGovernanceRegistryResponse>('/governance/agents'),
  checkAgentAction: (agentId: string, actionName: string, parameters?: Record<string, any>) =>
    fetchJson<import('../types').AgentActionCheckResponse>('/governance/check-action', {
      method: 'POST',
      body: JSON.stringify({ agent_id: agentId, action_name: actionName, parameters }),
    }),

  // 4-Way Financial Commercial Reconciliation
  executeReconciliation: (data: any) =>
    fetchJson<any>('/reconciliation/execute', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getReconciliationList: (limit = 50) =>
    fetchJson<import('../types').FinancialReconciliationRecordItem[]>(`/reconciliation/list?limit=${limit}`),

  // Data Quality Engine
  runDataQualityAudit: () =>
    fetchJson<import('../types').DataQualityAuditResponse>('/data-quality/audit', {
      method: 'POST',
    }),
  getDataQualitySummary: () =>
    fetchJson<import('../types').DataQualityAuditResponse>('/data-quality/summary'),

  // Digital Twin Multi-Scenario Simulator
  runDigitalTwinSimulation: (data: { scenario_type: string; target_supplier_id?: string; target_component_id?: string; magnitude_pct?: number; lead_time_added_days?: number }) =>
    fetchJson<import('../types').DigitalTwinSimulationResponse>('/whatif/digital-twin', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
};

