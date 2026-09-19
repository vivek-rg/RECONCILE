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

// ==========================================
// ENTERPRISE PLATFORM TYPES (v4)
// ==========================================

export type OrganizationType = 'buyer' | 'seller';

export interface EnterpriseUser {
  id: string;
  email: string;
  full_name: string;
  role: string;
  department: string;
  organization_id: string;
  organization_name: string;
  organization_type: OrganizationType;
  organization_slug: string;
}

export interface DemoAccount {
  email: string;
  full_name: string;
  role: string;
  department?: string;
  organization_name: string;
  organization_type: OrganizationType;
  organization_slug: string;
  label?: string;
}

export interface ComponentBOMItem {
  id: string;
  name: string;
  category: string;
  sku: string;
  unit_of_measure: string;
  target_unit_price: number;
  current_price: number;
  monthly_demand: number;
  criticality: 'low' | 'medium' | 'high' | 'critical';
  primary_supplier_name: string;
  specifications?: Record<string, any>;
}

export interface ComponentSupplierRanking {
  tier: number;
  supplier_id: string;
  supplier_name: string;
  location: string;
  unit_price: number;
  lead_time_days: number;
  reliability_score: number;
  quality_rating: number;
  financial_score: number;
  monthly_capacity: number;
  min_order_qty: number;
  composite_score: number;
  status: string;
  price_trend?: { month: string; price: number }[];
}

export interface ComponentDetail {
  id: string;
  name: string;
  category: string;
  sku: string;
  unit_of_measure: string;
  target_unit_price: number;
  monthly_demand: number;
  criticality: string;
  specifications: Record<string, any>;
  suppliers: ComponentSupplierRanking[];
  sourcing_strategy: {
    primary_supplier: string;
    backup_supplier: string;
    primary_allocation_pct?: number;
    backup_allocation_pct?: number;
    split_ratio: string;
    total_monthly_spend: number;
  };
}

export interface RFQItem {
  id: string;
  rfq_number: string;
  component_id: string;
  component_name?: string;
  target_quantity: number;
  required_delivery_date: string;
  target_price?: number;
  status: 'draft' | 'sent' | 'responded' | 'negotiating' | 'shortlisted' | 'awarded' | 'rejected' | 'expired';
  created_at: string;
  recipient_count?: number;
  quotations_count?: number;
}

export interface QuotationDetail {
  id: string;
  quote_number: string;
  rfq_id: string;
  seller_org_id: string;
  seller_name: string;
  supplier_profile_id: string;
  unit_price: number;
  total_price: number;
  available_quantity: number;
  lead_time_days: number;
  min_order_qty: number;
  logistics_cost: number;
  landed_unit_cost: number;
  payment_terms: string;
  validity_days: number;
  quality_grade: string;
  reliability_score: number;
  status: string;
}

export interface OptimizationAllocation {
  supplier_id: string;
  supplier_name: string;
  allocated_units: number;
  unit_price: number;
  landed_cost_per_unit: number;
  subtotal_cost: number;
  allocation_percentage: number;
}

export interface OptimizationResult {
  rfq_id: string;
  optimization_status: string;
  total_cost: number;
  expected_savings: number;
  baseline_cost: number;
  allocations: OptimizationAllocation[];
  objective_value?: number;
  constraints_met?: boolean;
}

export interface NegotiationMessageItem {
  id: string;
  round_number: number;
  sender_role: 'buyer_agent' | 'seller_agent' | 'human_buyer' | 'human_seller';
  proposed_price: number;
  proposed_quantity: number;
  proposed_lead_time_days: number;
  message_text: string;
  created_at: string;
}

export interface NegotiationDetail {
  id: string;
  negotiation_number: string;
  rfq_id: string;
  quotation_id: string;
  supplier_name: string;
  component_name: string;
  current_round: number;
  max_rounds: number;
  initial_quoted_price: number;
  current_buyer_offer: number;
  current_seller_offer: number;
  target_price: number;
  buyer_policy_bound: number;
  seller_floor_price?: number;
  status: 'active' | 'agreed' | 'rejected' | 'escalated_to_human';
  messages: NegotiationMessageItem[];
  suggested_buyer_counter?: {
    counter_price: number;
    proposed_message: string;
  };
}

export interface AgentRunStep {
  step: string;
  status: 'completed' | 'in_progress' | 'pending';
  timestamp: string;
  details?: string;
}

export interface AgentRunItem {
  id: string;
  agent_name: string;
  task_description: string;
  status: 'running' | 'completed' | 'failed';
  duration_ms?: number;
  correlation_id: string;
  created_at: string;
  completed_at?: string;
  steps_json?: AgentRunStep[];
  result_summary?: string;
}

export interface SellerOverviewData {
  seller_organization: string;
  seller_slug: string;
  supplier_name: string;
  reliability_rating: number;
  total_revenue: number;
  active_orders_count: number;
  pending_rfqs_count: number;
  total_quotations_submitted: number;
  total_monthly_capacity: number;
  capacity_utilization_pct: number;
}

export interface SellerCatalogItem {
  id: string;
  component_id: string;
  component_name: string;
  component_sku: string;
  unit_price: number;
  monthly_capacity: number;
  lead_time_days: number;
  min_order_qty: number;
  logistics_cost_per_unit: number;
  payment_terms: string;
  quality_grade: string;
  is_active: boolean;
  internal_unit_cost?: number;
  floor_margin_percent?: number;
}

export interface SellerOrder {
  id: string;
  po_number: string;
  buyer_organization_name: string;
  component_name: string;
  quantity: number;
  unit_price: number;
  total_amount: number;
  status: string;
  expected_delivery_date: string;
  created_at: string;
}

export interface VolumeTier {
  min_quantity: number;
  max_quantity?: number | null;
  unit_price: number;
  discount_percent?: number;
}

export interface QuotationVersion {
  id?: string;
  version_number: number;
  is_current: boolean;
  unit_price: number;
  total_price: number;
  landed_unit_cost: number;
  lead_time_days: number;
  min_order_qty: number;
  logistics_cost: number;
  packaging_cost: number;
  tax_rate_percent: number;
  payment_terms: string;
  delivery_terms?: string;
  volume_tiers?: VolumeTier[];
  changed_by: string;
  change_reason: string;
  created_at?: string;
}

export interface LandedCostBreakdown {
  base_unit_price: number;
  effective_unit_price: number;
  quantity: number;
  subtotal: number;
  discount_amount: number;
  discounted_subtotal: number;
  logistics_total: number;
  packaging_total: number;
  insurance_total: number;
  tax_rate_percent: number;
  tax_amount: number;
  total_landed_cost: number;
  effective_landed_unit_cost: number;
  currency: string;
  applied_tier_label?: string;
}

export interface PriorityWeights {
  weight_price: number;
  weight_reliability: number;
  weight_lead_time: number;
  weight_capacity: number;
  weight_quality: number;
  weight_logistics: number;
  weight_risk: number;
  weight_switching_cost: number;
}

export interface SupplierPerformanceTrend {
  period_label: string;
  otif_rate_percent: number;
  quality_rejection_rate_percent: number;
  avg_lead_time_days: number;
  avg_delay_days: number;
  health_status: 'healthy' | 'watch' | 'at_risk';
}

export interface SupplierScorecard {
  supplier_profile_id: string;
  name: string;
  category: string;
  tier: string;
  location: string;
  reliability_score: number;
  quality_rating: number;
  financial_stability_score: number;
  health_status: 'healthy' | 'watch' | 'at_risk';
  health_reasons: string[];
  current_metrics: {
    otif_rate_percent: number;
    quality_rejection_rate_percent: number;
    avg_lead_time_days: number;
    avg_delay_days: number;
    fill_rate_percent: number;
    order_accuracy_percent: number;
    response_time_hours: number;
  };
  history: SupplierPerformanceTrend[];
}

export interface EnterpriseContract {
  id: string;
  contract_number: string;
  title: string;
  supplier_name: string;
  supplier_profile_id: string;
  component_name: string;
  component_id: string;
  contracted_unit_price: number;
  volume_commitment: number;
  fulfilled_volume: number;
  fulfillment_percent: number;
  start_date: string;
  end_date: string;
  renewal_date?: string;
  days_until_expiry: number;
  status: 'active' | 'expiring_soon' | 'expired' | 'terminated';
  discount_percent: number;
  payment_terms: string;
  delivery_terms: string;
  notes?: string;
}

export interface ShipmentTrackingEvent {
  timestamp: string;
  location: string;
  event: string;
}

export interface Shipment {
  id: string;
  purchase_order_id: string;
  tracking_number: string;
  carrier_name: string;
  shipping_method: string;
  origin_location: string;
  destination_location: string;
  shipped_at?: string;
  estimated_delivery_at: string;
  actual_delivery_at?: string;
  transit_days: number;
  delay_days: number;
  quantity_shipped: number;
  status: 'manifested' | 'in_transit' | 'customs_hold' | 'out_for_delivery' | 'delivered';
  tracking_events_json?: ShipmentTrackingEvent[];
}

export interface SupplierOnboardingItem {
  id: string;
  company_name: string;
  contact_email: string;
  category: string;
  location: string;
  capacity_monthly: number;
  moq: number;
  lead_time_days: number;
  certifications: string[];
  status: 'invited' | 'pending' | 'under_review' | 'approved' | 'rejected' | 'suspended';
  review_notes?: string;
  submitted_at: string;
}

export interface EnterpriseDocItem {
  id: string;
  title: string;
  doc_type: string;
  file_url: string;
  file_size_bytes: number;
  mime_type: string;
  version_number: number;
  is_confidential: boolean;
  created_at: string;
}

export interface SearchResultItem {
  id: string;
  type: 'component' | 'supplier' | 'rfq' | 'purchase_order' | 'contract';
  title: string;
  subtitle: string;
  badge: string;
  action_view: string;
}

export interface CopilotQueryResponse {
  status: string;
  query: string;
  answer: string;
  governance_mode: 'AUTONOMOUS' | 'REQUIRES APPROVAL' | 'BLOCKED';
  boundary_explanation: string;
  data_citations: { type: string; count: number }[];
}

export interface BulkImportPreviewResponse {
  status: string;
  import_type: string;
  total_rows: number;
  valid_rows_count: number;
  has_errors: boolean;
  errors: string[];
  warnings: string[];
  preview_rows: Record<string, any>[];
}

// ==========================================
// Enterprise Decision Ledger & Explainability
// ==========================================

export interface DecisionLedgerItem {
  decision_id: string;
  entity_type: string;
  entity_id: string;
  trigger: string;
  recommendation: string;
  final_decision: string;
  expected_financial_impact: number;
  policy_version: string;
  created_at: string;
  candidate_suppliers?: any[];
  rejected_candidates?: any[];
  rejection_reasons?: string[];
  constraints?: Record<string, any>;
  optimization_model?: string;
  optimization_output?: Record<string, any>;
  human_approval_requirement?: boolean;
  approver?: string;
}

export interface DecisionTimelineEvent {
  stage: string;
  title: string;
  desc: string;
  status: string;
}

export interface DecisionTimelineResponse {
  decision_id: string;
  timeline_events: DecisionTimelineEvent[];
  why_chosen_summary: string;
}

export interface TradeOffAnalysisResponse {
  decision_id: string;
  selected_candidate: Record<string, any>;
  rejected_candidates: any[];
  rejection_reasons: string[];
  constraints_applied: Record<string, any>;
}

// ==========================================
// State-Machine Workflow
// ==========================================

export interface WorkflowTransitionRequest {
  entity_type: string;
  entity_id: string;
  target_state: string;
  reason?: string;
  execution_payload?: Record<string, any>;
}

export interface WorkflowHistoryItem {
  id: string;
  from_state: string;
  to_state: string;
  actor_id?: string;
  actor_name: string;
  actor_role: string;
  reason?: string;
  created_at: string;
}

export interface WorkflowHistoryResponse {
  entity_type: string;
  entity_id: string;
  transitions: WorkflowHistoryItem[];
  total_transitions: number;
}

// ==========================================
// Policy-as-Code Engine
// ==========================================

export interface PolicyDefinitionItem {
  policy_id: string;
  version: string;
  name: string;
  description: string;
  conditions_json: any[];
  actions_json: any[];
  severity: string;
}

export interface PolicySimulationResponse {
  simulation_status: 'APPROVED' | 'REQUIRES_EXECUTIVE_APPROVAL' | 'BLOCKED';
  policy_version: string;
  is_approved: boolean;
  requires_human_approval: boolean;
  triggered_actions: any[];
  tested_context: Record<string, any>;
  simulation_note: string;
}

// ==========================================
// Multi-Tier Procurement Risk Graph
// ==========================================

export interface RiskGraphNode {
  id: string;
  entity_id: string;
  type: 'supplier' | 'component' | 'purchase_order' | 'production_line' | 'customer_order';
  label: string;
  tier?: string;
  reliability?: number;
  category?: string;
  inventory?: number;
  amount?: number;
  status?: string;
  daily_burn?: number;
  value?: number;
}

export interface RiskGraphLink {
  source: string;
  target: string;
  relationship: string;
}

export interface RiskGraphTopologyResponse {
  nodes: RiskGraphNode[];
  links: RiskGraphLink[];
  summary: {
    total_nodes: number;
    total_edges: number;
    suppliers_count: number;
    components_count: number;
    purchase_orders_count: number;
    production_lines_count: number;
    customer_orders_count: number;
  };
}

export interface DisruptionSimulationResponse {
  disrupted_supplier_id: string;
  disrupted_supplier_name: string;
  disruption_duration_days: number;
  affected_components: { id: string; name: string; on_hand: number }[];
  affected_purchase_orders: { po_number: string; amount: number }[];
  affected_production_lines: { id: string; name: string; daily_burn: number }[];
  affected_customer_orders: { order_number: string; customer: string; value: number }[];
  financial_exposure: {
    delayed_po_value: number;
    at_risk_revenue: number;
    estimated_switching_cost: number;
  };
  alternative_suppliers: { id: string; name: string; reliability: number }[];
  recommended_mitigation: string;
}

// ==========================================
// Operations Center & Observability
// ==========================================

export interface SystemObservabilityMetrics {
  timestamp: string;
  database: {
    status: string;
    latency_ms: number;
    engine: string;
    connection_pool: string;
  };
  llm_provider: {
    provider: string;
    primary_model: string;
    keys_configured: number;
    circuit_breaker: string;
    total_requests: number;
    active_cooldowns: number;
    rate_limit_errors_429: number;
  };
  workflow_engine: {
    total_state_transitions: number;
    domain_events_published: number;
    failed_events_queue: number;
    queue_depth: number;
    retry_policy: string;
  };
  enterprise_adapters: {
    system_name: string;
    adapter_version: string;
    protocol: string;
    is_connected: boolean;
    latency_ms: number;
    last_sync_time: string;
    endpoint_url: string;
    circuit_breaker_status: string;
  }[];
  provenance_note: string;
}

export interface LifecycleTraceStage {
  stage: string;
  actor: string;
  timestamp: string;
  status: string;
  details: Record<string, any>;
}

export interface LifecycleTraceResponse {
  trace_id: string;
  stages: LifecycleTraceStage[];
  total_stages: number;
  status: string;
}

// ==========================================
// AI Governance
// ==========================================

export interface AgentGovernanceFleetItem {
  agent_id: string;
  agent_name: string;
  purpose: string;
  model: string;
  model_version: string;
  governance_tier: string;
  allowed_tools: string[];
  blocked_operations: string[];
  action_matrix: Record<string, 'AUTONOMOUS' | 'REQUIRES_APPROVAL' | 'BLOCKED'>;
  telemetry: {
    token_usage_total: number;
    avg_latency_ms: number;
    tool_calls_count: number;
    policy_violations_prevented: number;
    human_overrides: number;
    status: string;
  };
}

export interface AgentGovernanceRegistryResponse {
  fleet: AgentGovernanceFleetItem[];
  total_agents: number;
  governance_policy: string;
}

export interface AgentActionCheckResponse {
  agent_id: string;
  action_name: string;
  classification: 'AUTONOMOUS' | 'REQUIRES_APPROVAL' | 'BLOCKED';
  is_executable_immediately: boolean;
  rationale: string;
}

// ==========================================
// Financial Reconciliation (4-Way Match)
// ==========================================

export interface FinancialReconciliationRecordItem {
  id: string;
  reconciliation_id: string;
  invoice_number: string;
  quoted_amount: number;
  po_amount: number;
  actual_invoiced_amount: number;
  unit_price_variance: number;
  freight_variance: number;
  tax_variance: number;
  quantity_variance: number;
  net_landed_variance: number;
  status: 'CLEARED' | 'MINOR_DISCREPANCY' | 'MAJOR_VARIANCE' | 'BLOCKED';
  variance_explanation: string;
  reconciled_at: string;
}

// ==========================================
// Data Quality Engine
// ==========================================

export interface DataQualityIssueItem {
  entity_type: string;
  entity_id: string;
  entity_label: string;
  field_name: string;
  issue_type: string;
  severity: 'warning' | 'critical';
  details: string;
  remediation_action: string;
}

export interface DataQualityAuditResponse {
  overall_score: number;
  status: 'HEALTHY' | 'WARNINGS' | 'CRITICAL';
  entities_audited: number;
  critical_count: number;
  warnings_count: number;
  issues: DataQualityIssueItem[];
  audit_timestamp: string;
  provenance_note: string;
}

// ==========================================
// Digital Twin Multi-Scenario Engine
// ==========================================

export interface DigitalTwinStateSnapshot {
  state_name: string;
  total_spend: number;
  avg_unit_cost: number;
  avg_lead_time_days: number;
  service_level_pct: number;
  risk_index: number;
  active_suppliers_count: number;
  allocations: any[];
  details: Record<string, any>;
}

export interface DigitalTwinSimulationResponse {
  scenario_id: string;
  scenario_type: string;
  target_entity: string;
  parameter_applied: string;
  timestamp: string;
  current_state: DigitalTwinStateSnapshot;
  scenario_state: DigitalTwinStateSnapshot;
  optimized_state: DigitalTwinStateSnapshot;
  affected_suppliers: any[];
  affected_components: any[];
  affected_purchase_orders: any[];
  delta_financial_impact: number;
  mitigation_savings: number;
  provenance_note: string;
}


