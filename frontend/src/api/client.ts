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
  getEnterpriseKPIs: (period?: string, category?: string) => {
    const params = new URLSearchParams();
    if (period) params.append('period', period);
    if (category && category !== 'All' && category !== 'All Components') params.append('category', category);
    const qs = params.toString();
    return fetchJson<import('../types').EnterpriseDashboardResponse>(`/dashboard/enterprise-kpis${qs ? `?${qs}` : ''}`);
  },

  getKPIDrilldown: (metricId: string, period?: string, category?: string) => {
    const params = new URLSearchParams();
    if (period) params.append('period', period);
    if (category && category !== 'All' && category !== 'All Components') params.append('category', category);
    const qs = params.toString();
    return fetchJson<import('../types').KPIDrilldownResponse>(`/dashboard/kpi-drilldown/${metricId}${qs ? `?${qs}` : ''}`);
  },

  getComponentCommercial360: (componentId: string) =>
    fetchJson<import('../types').ComponentCommercial360Response>(`/dashboard/components/${componentId}/commercial-360`),

  getComponentCommercialLayers: (componentId: string, destinationHub?: string, quantity = 50000) => {
    const params = new URLSearchParams();
    if (destinationHub) params.append('destination_hub', destinationHub);
    params.append('quantity', String(quantity));
    return fetchJson<any>(`/sourcing/components/${componentId}/commercial-layers?${params.toString()}`);
  },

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

  // Phase 1: Authoritative Component Sourcing Intelligence
  getSourcingDestinations: () =>
    fetchJson<import('../types').SourcingDestinationHub[]>('/sourcing/destinations'),
  getSourcingComponents: () =>
    fetchJson<any[]>('/sourcing/components'),
  searchSourcingSuppliers: (filters: any) =>
    fetchJson<import('../types').SourcingSearchResponse>('/sourcing/search', {
      method: 'POST',
      body: JSON.stringify(filters),
    }),
  getSourcingProductDetail: (supplierId: string, componentId: string, quantity = 50000, destinationHub = 'Chennai Logistics Park & Sriperumbudur Hub') =>
    fetchJson<import('../types').SourcingProductDetailResponse>(
      `/sourcing/suppliers/${supplierId}/products/${componentId}?quantity=${quantity}&destination_hub=${encodeURIComponent(destinationHub)}`
    ),
  generateSourcingRecommendations: (req: { component_id: string; quantity: number; destination_hub: string; strategy: string; top_k: number }) =>
    fetchJson<import('../types').SourcingRecommendationResponse>('/sourcing/recommend', {
      method: 'POST',
      body: JSON.stringify(req),
    }),
  calculateLandedCostPreview: (data: any) =>
    fetchJson<import('../types').LandedCostBreakdown>('/sourcing/calculate-landed-cost', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  createSourcingReport: (data: { component_id: string; quantity: number; destination_hub: string; strategy: string; top_k: number; notes?: string }) =>
    fetchJson<import('../types').SourcingReportData>('/sourcing/reports', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getSourcingReport: (reportId: string) =>
    fetchJson<import('../types').SourcingReportData>(`/sourcing/reports/${encodeURIComponent(reportId)}`),
  getBuyerShortlist: (componentId?: string) =>
    fetchJson<import('../types').BuyerShortlistItem[]>(componentId ? `/sourcing/shortlist?component_id=${componentId}` : '/sourcing/shortlist'),
  addToShortlist: (data: { component_id: string; supplier_profile_id: string; catalog_item_id?: string; notes?: string; tags?: string[] }) =>
    fetchJson<{ status: string; id: string }>('/sourcing/shortlist', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  removeFromShortlist: (supplierId: string, componentId?: string) =>
    fetchJson<{ status: string; count: number }>(
      componentId ? `/sourcing/shortlist/${supplierId}?component_id=${componentId}` : `/sourcing/shortlist/${supplierId}`,
      { method: 'DELETE' }
    ),

  // Phase 2: Multi-Agent AI Negotiation & Campaigns
  getCampaigns: (statusFilter?: string) =>
    fetchJson<{ campaigns: import('../types').NegotiationCampaign[] }>(
      statusFilter ? `/negotiation/campaigns?status_filter=${statusFilter}` : '/negotiation/campaigns'
    ),
  createCampaign: (data: import('../types').CreateCampaignPayload) =>
    fetchJson<{ id: string; campaign_id: string; name: string; status: string; targeted_suppliers_count: number; message: string }>('/negotiation/campaigns', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  approveCampaign: (campaignId: string) =>
    fetchJson<{ id: string; campaign_id: string; status: string; approved_by: string; created_sessions: any[]; message: string }>(
      `/negotiation/campaigns/${campaignId}/approve`,
      { method: 'POST' }
    ),
  getCampaignDetail: (campaignId: string) =>
    fetchJson<import('../types').CampaignOverviewData>(`/negotiation/campaigns/${campaignId}`),
  getNegotiationMessages: (negotiationId: string) =>
    fetchJson<{ messages: import('../types').NegotiationMessageItem[]; total_messages: number }>(
      `/negotiation/sessions/${negotiationId}/messages`
    ),
  sendNegotiationCounter: (
    negotiationId: string,
    payload: {
      action?: string;
      counter_price?: number;
      message_text?: string;
      payment_terms?: string;
      lead_time_days?: number;
      delivery_terms?: string;
      resume_option?: 'keep_paused' | 'resume_auto' | 'require_approval';
    }
  ) =>
    fetchJson<{
      negotiation_id: string;
      round_number: number;
      buyer_counter_price?: number;
      supplier_offered_price?: number;
      response_type?: string;
      new_landed_cost?: number;
      supplier_message?: string;
      status: string;
      is_paused?: boolean;
      message?: string;
    }>(`/negotiation/sessions/${negotiationId}/counter`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  acceptNegotiationDeal: (
    negotiationId: string,
    payload: { agreed_price?: number; quantity?: number; delivery_days?: number; payment_terms?: string; approval_notes?: string }
  ) =>
    fetchJson<{
      negotiation_id: string;
      status: string;
      po_number: string;
      total_amount: number;
      agreed_unit_price: number;
      message: string;
    }>(`/negotiation/sessions/${negotiationId}/accept`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getScheduledReviews: () =>
    fetchJson<import('../types').ScheduledSourcingReviewItem[]>('/negotiation/scheduled-reviews'),
  createScheduledReview: (data: {
    name?: string;
    component_id?: string | null;
    cadence: string;
    frequency?: string;
    baseline_unit_price?: number;
    target_quantity?: number;
    price_delta_alert_pct?: number;
    lead_time_alert_days?: number;
    alert_email?: string;
  }) =>
    fetchJson<import('../types').ScheduledSourcingReviewItem>('/negotiation/scheduled-reviews', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Phase 7: AI Negotiation Command Center API methods
  getComponentPortfolio: () =>
    fetchJson<{ status: string; portfolio: import('../types').ComponentPortfolioItem[]; total_components: number }>('/negotiation/component-portfolio'),

  getComponentSupplierPortfolio: (componentId: string, destinationHub?: string) =>
    fetchJson<import('../types').ComponentSupplierPortfolioResponse>(
      `/negotiation/components/${componentId}/supplier-portfolio${destinationHub ? `?destination_hub=${encodeURIComponent(destinationHub)}` : ''}`
    ),

  stepCampaignSimulation: (campaignId: string) =>
    fetchJson<{
      status: string;
      campaign_id: string;
      campaign_status: string;
      round_advanced: boolean;
      sessions_updated: number;
      details: any[];
    }>(`/negotiation/campaigns/${campaignId}/step-simulation`, { method: 'POST' }),

  pauseNegotiationCampaign: (campaignId: string, reason?: string) =>
    fetchJson<{ campaign_id: string; status: string; message: string }>(
      `/negotiation/campaigns/${campaignId}/pause`,
      { method: 'POST', body: JSON.stringify({ reason }) }
    ),

  resumeNegotiationCampaign: (campaignId: string, reason?: string) =>
    fetchJson<{ campaign_id: string; status: string; message: string }>(
      `/negotiation/campaigns/${campaignId}/resume`,
      { method: 'POST', body: JSON.stringify({ reason }) }
    ),

  cancelNegotiationCampaign: (campaignId: string, reason?: string) =>
    fetchJson<{ campaign_id: string; status: string; message: string }>(
      `/negotiation/campaigns/${campaignId}/cancel`,
      { method: 'POST', body: JSON.stringify({ reason }) }
    ),

  pauseNegotiationSession: (negotiationId: string, reason?: string) =>
    fetchJson<{ negotiation_id: string; status: string; is_paused: boolean; message: string }>(
      `/negotiation/sessions/${negotiationId}/pause`,
      { method: 'POST', body: JSON.stringify({ reason }) }
    ),

  resumeNegotiationSession: (negotiationId: string, reason?: string) =>
    fetchJson<{ negotiation_id: string; status: string; is_paused: boolean; message: string }>(
      `/negotiation/sessions/${negotiationId}/resume`,
      { method: 'POST', body: JSON.stringify({ reason }) }
    ),

  stepSingleSession: (negotiationId: string) =>
    fetchJson<{
      negotiation_id: string;
      round_number: number;
      buyer_counter_price: number;
      supplier_offered_price: number;
      status: string;
      landed_cost: number;
      message: string;
    }>(`/negotiation/sessions/${negotiationId}/step`, { method: 'POST' }),

  getCampaignEvents: (campaignId: string) =>
    fetchJson<{ campaign_id: string; total_events: number; events: any[] }>(
      `/negotiation/campaigns/${campaignId}/events`
    ),

  getSessionEvents: (negotiationId: string) =>
    fetchJson<{ negotiation_id: string; total_events: number; events: any[] }>(
      `/negotiation/sessions/${negotiationId}/events`
    ),



  // Phase 3: Intelligence Reports & Decision Analytics
  getReportsOverview: () =>
    fetchJson<import('../types').ReportsOverviewData>('/reports/overview'),

  getSourcingAnalysisReport: (params: {
    component_id?: string;
    category?: string;
    strategy?: string;
    batch_quantity?: number;
    destination_hub?: string;
  }) =>
    fetchJson<import('../types').SourcingAnalysisReport>('/reports/sourcing-analysis', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  getNegotiationPerformanceReport: (params: {
    date_range_days?: number;
    status_filter?: string;
  }) =>
    fetchJson<import('../types').NegotiationPerformanceReport>('/reports/negotiation-performance', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  getSupplierRiskReport: (params: {
    category?: string;
  }) =>
    fetchJson<import('../types').SupplierRiskReport>('/reports/supplier-risk', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  getSpendAnalysisReport: (params: {
    date_range_days?: number;
    category?: string;
  }) =>
    fetchJson<import('../types').SpendAnalysisReport>('/reports/spend-analysis', {
      method: 'POST',
      body: JSON.stringify(params),
    }),

  getAiExecutiveSummary: (reportType: string, reportData: any) =>
    fetchJson<import('../types').AiExecutiveSummaryResponse>('/reports/executive-summary', {
      method: 'POST',
      body: JSON.stringify({ report_type: reportType, report_data: reportData }),
    }),

  downloadReportCsv: async (reportType: string, reportData: any): Promise<void> => {
    const token = getAuthToken();
    const res = await fetch(`${API_BASE}/reports/export/csv`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ report_type: reportType, report_data: reportData }),
    });

    if (!res.ok) {
      throw new Error(`Failed to download report CSV: ${res.statusText}`);
    }

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `reconcile_${reportType}_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  },

  // -------------------------------------------------------------
  // PHASE 4: Disruption Intelligence & Supplier Risk Monitoring
  // -------------------------------------------------------------
  getDisruptionAlerts: (params?: {
    status_filter?: string;
    severity_filter?: string;
    alert_type_filter?: string;
    provenance_filter?: string;
    search_query?: string;
    page?: number;
    page_size?: number;
  }) => {
    const sp = new URLSearchParams();
    if (params?.status_filter) sp.append('status_filter', params.status_filter);
    if (params?.severity_filter) sp.append('severity_filter', params.severity_filter);
    if (params?.alert_type_filter) sp.append('alert_type_filter', params.alert_type_filter);
    if (params?.provenance_filter) sp.append('provenance_filter', params.provenance_filter);
    if (params?.search_query) sp.append('search_query', params.search_query);
    if (params?.page) sp.append('page', params.page.toString());
    if (params?.page_size) sp.append('page_size', params.page_size.toString());
    const qs = sp.toString();
    return fetchJson<import('../types').DisruptionAlertsResponse>(`/disruptions/alerts${qs ? `?${qs}` : ''}`);
  },

  getDisruptionAlertDetail: (alertId: string) =>
    fetchJson<import('../types').DisruptionAlertDetail>(`/disruptions/alerts/${alertId}`),

  updateDisruptionAlertLifecycle: (alertId: string, payload: import('../types').AlertLifecyclePayload) =>
    fetchJson<import('../types').DisruptionAlert>(`/disruptions/alerts/${alertId}/lifecycle`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  triggerDisruptionScan: () =>
    fetchJson<import('../types').DisruptionScanResponse>('/disruptions/scan', {
      method: 'POST',
    }),

  getMonitoringSources: () =>
    fetchJson<import('../types').MonitoringSourceConfig[]>('/disruptions/sources'),

  refreshMonitoringSources: (sourceKeys?: string[]) =>
    fetchJson<{
      refreshed_at: string;
      results: Array<{
        source_key: string;
        status: string;
        is_connected: boolean;
        message: string;
        signals_ingested: number;
      }>;
    }>('/disruptions/sources/refresh', {
      method: 'POST',
      body: JSON.stringify({ source_keys: sourceKeys }),
    }),

  getAlertAiExplanation: (alertId: string, alertData: any) =>
    fetchJson<import('../types').AlertAiExplanationResponse>(`/disruptions/alerts/${alertId}/ai-explanation`, {
      method: 'POST',
      body: JSON.stringify({ alert_data: alertData }),
    }),

  downloadDisruptionAlertsCsv: async (alerts: any[], metadata?: any): Promise<void> => {
    const token = getAuthToken();
    const res = await fetch(`${API_BASE}/disruptions/export/csv`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({ alerts, metadata }),
    });

    if (!res.ok) {
      throw new Error(`Failed to download disruption alerts CSV: ${res.statusText}`);
    }

    const blob = await res.blob();
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `reconcile_disruption_alerts_${new Date().toISOString().slice(0, 10)}.csv`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  },

  // Phase 6: India Locations & Buyer Profile Settings
  getBuyerProfile: () =>
    fetchJson<import('../types').BuyerProfileResponse>('/organization/buyer-profile'),
  updateBuyerProfile: (data: { legal_name?: string; display_name?: string; registered_office?: any; logistics_preferences?: any }) =>
    fetchJson<{ status: string; profile: import('../types').BuyerProfileResponse }>('/organization/buyer-profile', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  addDeliveryDestination: (data: any) =>
    fetchJson<{ status: string; destination: import('../types').BuyerDeliveryDestination }>('/organization/delivery-destinations', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateDeliveryDestination: (destId: string, data: any) =>
    fetchJson<{ status: string; destination: import('../types').BuyerDeliveryDestination }>(`/organization/delivery-destinations/${destId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteDeliveryDestination: (destId: string) =>
    fetchJson<{ status: string; message: string }>(`/organization/delivery-destinations/${destId}`, {
      method: 'DELETE',
    }),
  setDefaultDeliveryDestination: (destId: string) =>
    fetchJson<{ status: string; message: string }>(`/organization/delivery-destinations/${destId}/set-default`, {
      method: 'POST',
    }),
  getIndiaStates: () =>
    fetchJson<import('../types').IndianState[]>('/locations/india/states'),
  getIndiaCities: (state?: string) =>
    fetchJson<string[]>(state ? `/locations/india/cities?state=${encodeURIComponent(state)}` : '/locations/india/cities'),
  validateIndiaLocation: (data: { state: string; city: string; pin_code: string }) =>
    fetchJson<import('../types').LocationValidationResponse>('/locations/india/validate', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Phase 8: Enterprise Company Control Center (All 9 Domains)
  getControlCenterSummary: () =>
    fetchJson<any>('/control-center/summary'),
  getCompanyProfile: () =>
    fetchJson<any>('/control-center/company-profile'),
  updateCompanyProfile: (data: any) =>
    fetchJson<any>('/control-center/company-profile', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  getControlCenterLocations: () =>
    fetchJson<any>('/control-center/locations'),
  addControlCenterLocation: (data: any) =>
    fetchJson<any>('/control-center/locations', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateControlCenterLocation: (id: string, data: any) =>
    fetchJson<any>(`/control-center/locations/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteControlCenterLocation: (id: string) =>
    fetchJson<any>(`/control-center/locations/${id}`, {
      method: 'DELETE',
    }),
  setDefaultControlCenterLocation: (id: string) =>
    fetchJson<any>(`/control-center/locations/${id}/set-default`, {
      method: 'PUT',
    }),
  updateControlCenterLogistics: (data: any) =>
    fetchJson<any>('/control-center/locations/logistics-preferences', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  estimateControlCenterLogistics: (data: any) =>
    fetchJson<any>('/control-center/locations/estimate-logistics', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getProcurementRules: () =>
    fetchJson<any>('/control-center/procurement-rules'),
  updateProcurementRules: (data: any) =>
    fetchJson<any>('/control-center/procurement-rules', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  simulateProcurementRule: (data: any) =>
    fetchJson<any>('/control-center/procurement-rules/simulate', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getAgentAuthority: () =>
    fetchJson<any>('/control-center/agent-authority'),
  updateAgentAuthority: (data: any) =>
    fetchJson<any>('/control-center/agent-authority', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  getQualityCompliance: () =>
    fetchJson<any>('/control-center/quality-compliance'),
  updateQualityCompliance: (data: any) =>
    fetchJson<any>('/control-center/quality-compliance', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  getSupplierManagement: () =>
    fetchJson<any>('/control-center/supplier-management'),
  updateSupplierManagementPolicy: (data: any) =>
    fetchJson<any>('/control-center/supplier-management', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  setSupplierControlStatus: (supplierId: string, data: { status: string; notes?: string }) =>
    fetchJson<any>(`/control-center/supplier-management/${supplierId}/status`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  getFinanceCommercial: () =>
    fetchJson<any>('/control-center/finance-commercial'),
  updateFinanceCommercial: (data: any) =>
    fetchJson<any>('/control-center/finance-commercial', {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  getApprovalRequests: (status?: string) =>
    fetchJson<any>(status ? `/control-center/approvals?status=${encodeURIComponent(status)}` : '/control-center/approvals'),
  takeApprovalAction: (approvalId: string, data: { action: 'approve' | 'reject'; comments?: string }) =>
    fetchJson<any>(`/control-center/approvals/${approvalId}/action`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getAuditHistory: (limit?: number, entity_type?: string) => {
    const params = new URLSearchParams();
    if (limit) params.set('limit', String(limit));
    if (entity_type) params.set('entity_type', entity_type);
    const qs = params.toString();
    return fetchJson<any>(`/control-center/audit-history${qs ? `?${qs}` : ''}`);
  },
  getIndianStates: () =>
    fetchJson<any>('/control-center/indian-states'),
  validateIndianLocation: (params: { state: string; city: string; pin_code: string; country?: string }) => {
    const p = new URLSearchParams(params as Record<string, string>);
    return fetchJson<any>(`/control-center/validate-location?${p.toString()}`);
  },
};




