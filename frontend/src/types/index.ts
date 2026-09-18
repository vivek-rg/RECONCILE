export type SupplierTier = 'STRATEGIC' | 'PREFERRED' | 'STANDARD' | 'BACKUP' | 'PHASE_OUT';

export interface SupplierProfile {
  id: string;
  supplier_id: string;
  overall_risk_score: number;
  financial_health_score: number;
  geopolitical_risk_score: number;
  operational_reliability: number;
  quality_score: number;
  esg_score: number;
  average_lead_time_days: number;
  expedited_lead_time_days: number;
  max_monthly_capacity_units: number;
  available_monthly_capacity_units: number;
  min_order_quantity: number;
  is_single_source_capable: boolean;
  iso_certified: boolean;
  summary_notes: string;
}

export interface Supplier {
  id: string;
  code: string;
  name: string;
  tier: SupplierTier;
  status: string;
  country: string;
  region: string;
  currency: string;
  payment_terms?: string;
  overall_risk_score?: number;
  operational_reliability?: number;
  quality_score?: number;
  average_lead_time_days?: number;
  available_monthly_capacity_units?: number;
  products_supplied_count?: number;
  profile?: SupplierProfile;
}

export interface Product {
  id: string;
  sku: string;
  name: string;
  standard_cost: number;
  target_inventory: number;
  safety_stock_units: number;
  reorder_point_units: number;
  is_critical: boolean;
  unit_of_measure: string;
}

export interface RiskEvent {
  id: string;
  title: string;
  category: string;
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: string;
  probability_score: number;
  impact_score: number;
  composite_risk_score: number;
  supplier_id?: string;
  product_id?: string;
  description: string;
  root_cause_explanation?: string;
  affected_entities?: Record<string, any>;
  created_at: string;
}

export interface RecommendationAlternative {
  id: string;
  name: string;
  description: string;
  estimated_cost: number;
  estimated_savings: number;
  risk_score: number;
  lead_time_days: number;
  tradeoff_summary: string;
  is_selected: boolean;
}

export interface Recommendation {
  id: string;
  scenario: 'PRICE_SHOCK' | 'SUPPLIER_DISRUPTION' | 'DEMAND_SURGE' | 'SUPPLIER_CONCENTRATION';
  status: 'PROPOSED' | 'UNDER_REVIEW' | 'APPROVED' | 'REJECTED' | 'EXECUTED';
  title: string;
  trigger_event: Record<string, any>;
  affected_entities: Record<string, any>;
  current_strategy_summary: string;
  recommended_strategy_summary: string;
  estimated_cost_delta: number;
  estimated_savings: number;
  risk_score_delta: number;
  service_level_delta: number;
  confidence_score: number;
  reasoning_explanation: string;
  constraints_considered: string[];
  policy_evaluation_status: string;
  alternatives: RecommendationAlternative[];
  created_at: string;
}

export interface Policy {
  id: string;
  name: string;
  code: string;
  policy_type: string;
  enforcement_level: 'MANDATORY' | 'WARNING' | 'INFO';
  threshold_value: number;
  threshold_unit: string;
  is_active: boolean;
  description: string;
}

export interface ExecutionItem {
  id: string;
  action_type: string;
  target_entity_type: string;
  target_entity_id?: string;
  action_payload: Record<string, any>;
  response_payload: Record<string, any>;
  status: string;
  created_at: string;
}

export interface Execution {
  id: string;
  recommendation_id: string;
  status: string;
  execution_connector: string;
  summary: string;
  started_at?: string;
  completed_at?: string;
  items: ExecutionItem[];
}

export interface AuditLog {
  id: string;
  action: string;
  actor_type: string;
  actor_id?: string;
  entity_type: string;
  entity_id: string;
  summary: string;
  timestamp: string;
}

export interface OutcomeAnalytics {
  total_outcomes_tracked: number;
  cumulative_predicted_savings_usd: number;
  cumulative_actual_savings_usd: number;
  overall_savings_realization_pct: number;
  average_prediction_accuracy_pct: number;
  average_actual_otif_pct: number;
  average_cycle_time_hours: number;
}
