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

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
    ...options,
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
  // Suppliers & Products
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
};
