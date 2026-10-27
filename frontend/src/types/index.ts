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

// ==========================================
// Enterprise Procurement Dashboard
// ==========================================

export interface DashboardKPIs {
  total_spend: number;
  total_spend_available: boolean;
  total_spend_formatted?: string;
  spend_trend_pct?: number;
  spend_trend_period?: string;
  open_purchase_order_value?: number;
  open_purchase_order_value_formatted?: string;
  reconciled_spend?: number;
  reconciled_spend_formatted?: string;
  inventory_value?: number;
  inventory_value_formatted?: string;
  active_purchase_orders: number;
  network_risk_score: number | null;
  network_risk_available: boolean;
  supplier_count: number;
  suppliers_at_risk: number;
  suppliers_at_risk_new?: number;
  suppliers_at_risk_subtext?: string;
  otif_percent: number | null;
  otif_available: boolean;
  otif_record_count: number;
  pending_approvals: number;
  active_rfqs: number;
  rfqs_in_negotiation?: number;
  active_sourcing_requests: number;
  active_negotiations: number;
  potential_cost_savings: number;
  cost_savings_formatted?: string;
  savings_trend_pct?: number;
  savings_trend_period?: string;
  delayed_shipments: number;
  max_supplier_concentration_pct: number | null;
  concentration_available: boolean;
  top_supplier_name: string;
}

export interface ComponentPurchasingItem {
  component_id: string;
  component_name: string;
  specification: string;
  category: string;
  contracted_supplier: string;
  contract_number?: string | null;
  contract_status: string;
  contracted_unit_price?: number | null;
  contracted_unit_price_formatted?: string;
  contracted_quantity?: number | null;
  purchased_quantity: number;
  received_quantity: number;
  outstanding_quantity: number;
  total_po_value: number;
  total_po_value_formatted: string;
  latest_quoted_price?: number | null;
  latest_quoted_price_formatted?: string;
  comparison_supplier?: string | null;
  savings_or_premium_per_unit?: number | null;
  savings_or_premium_pct?: number | null;
  is_savings: boolean;
  lead_time_days: number;
  status: string;
  last_updated: string;
}

export interface KPIDrilldownRecord {
  record_id: string;
  record_number: string;
  entity_name: string;
  partner_name?: string;
  date: string;
  status: string;
  quantity?: number;
  unit_price?: number;
  unit_price_formatted?: string;
  amount: number;
  formatted_amount: string;
  data_provenance: string;
}

export interface KPIDrilldownResponse {
  status: string;
  metric_id: string;
  metric_name: string;
  definition: string;
  calculation_formula: string;
  reporting_period: string;
  category_filter: string;
  total_value: number;
  total_value_formatted: string;
  records_count: number;
  data_provenance: string;
  assumptions_exclusions: string;
  last_refreshed_at: string;
  contributing_records: KPIDrilldownRecord[];
}

export interface ComponentCommercial360Response {
  status: string;
  component: {
    id: string;
    name: string;
    sku: string;
    category: string;
    target_unit_price: number;
    target_unit_price_formatted: string;
    monthly_demand: number;
    specifications: Record<string, any>;
  };
  contract?: {
    contract_id: string;
    contract_number: string;
    title: string;
    supplier_id: string;
    supplier_name: string;
    contracted_unit_price: number;
    contracted_unit_price_formatted: string;
    volume_commitment: number;
    fulfilled_volume: number;
    remaining_volume: number;
    discount_percent: number;
    payment_terms: string;
    delivery_terms: string;
    start_date: string;
    end_date: string;
    status: string;
  } | null;
  purchase_orders: Array<{
    po_number: string;
    supplier_name: string;
    quantity: number;
    unit_price: number;
    unit_price_formatted: string;
    total_amount: number;
    total_amount_formatted: string;
    status: string;
    order_date: string;
    delivery_date: string;
  }>;
  shipments: Array<{
    tracking_number: string;
    carrier: string;
    origin: string;
    destination: string;
    quantity_shipped: number;
    status: string;
    estimated_delivery: string;
    actual_delivery: string;
  }>;
  catalog_alternatives: Array<{
    supplier_id: string;
    supplier_name: string;
    tier: string;
    location: string;
    unit_price: number;
    unit_price_formatted: string;
    min_order_qty: number;
    lead_time_days: number;
    monthly_capacity: number;
    reliability_score: number;
    quality_rating: number;
    price_diff_vs_contract: number;
    price_diff_pct: number;
    is_savings: boolean;
  }>;
  rfqs: Array<{
    rfq_number: string;
    target_quantity: number;
    target_price: number;
    target_price_formatted: string;
    status: string;
    created_at: string;
  }>;
  negotiations: Array<{
    negotiation_id: string;
    supplier_name: string;
    status: string;
    target_price: number;
    current_offer_price?: number;
    current_offer_formatted?: string;
    rounds_completed: number;
  }>;
}

export interface SpendByCategoryItem {
  category: string;
  amount: number;
  percentage: number;
  po_count: number;
  formatted?: string;
  color?: string;
}

export interface TopSupplierDisplayItem {
  rank: number;
  name: string;
  location: string;
  score: number;
  unit_price: number;
  transit_days: number;
  stock_status: string;
  rating: number;
  avatar_letter: string;
  avatar_bg?: string;
}

export interface SupplierNetworkStats {
  supplier_partners: number;
  states_count: number;
  states_supported: number;
  avg_transit_days: number;
  cities_count: number;
  markers: Array<{ city: string; state: string; lat: number; lng: number; count: number }>;
}

export interface RecentProcurementActivityItem {
  po_number: string;
  component: string;
  component_id?: string;
  supplier: string;
  supplier_id?: string;
  quantity: number;
  unit_price?: number;
  value_inr: number;
  value_formatted?: string;
  status: string;
  expected_delivery: string;
  order_date?: string;
}

export interface ActiveDisruptionAlertItem {
  id: string;
  severity: 'Critical' | 'High' | 'Medium' | string;
  title: string;
  subtitle: string;
  time_ago: string;
  financial_exposure?: number;
  data_provenance?: string;
  is_verified?: boolean;
}

export interface SourcingPipelineItem {
  rfq_id: string;
  rfq_number: string;
  component_id: string;
  component_name: string;
  category: string;
  target_quantity: number;
  target_price: number | null;
  target_price_formatted?: string;
  status: string;
  quotes_count: number;
  required_delivery_date: string | null;
  assigned_buyer: string;
}

export interface SupplierIntelligenceItem {
  id: string;
  name: string;
  category: string;
  location: string;
  reliability_score: number;
  reliability_percent: number;
  quality_rating: number;
  lead_time_days: number;
  monthly_capacity: number;
  tier: string;
  risk_status: string;
  is_preferred: boolean;
  data_provenance: string;
}

export interface DisruptionAlertItem {
  id: string;
  type: string;
  severity: string;
  source: string;
  data_provenance: string;
  is_verified: boolean;
  lat: number | null;
  lng: number | null;
  created_at: string | null;
}

export interface RecommendedActionItem {
  id: string;
  title: string;
  description: string;
  priority: 'critical' | 'high' | 'medium' | 'low';
  target_tab: string;
  sub_tab?: string;
  action_label: string;
}

export interface EnterpriseDashboardResponse {
  status: string;
  currency: string;
  reporting_period?: string;
  category_filter?: string;
  kpis: DashboardKPIs;
  spend_by_category: SpendByCategoryItem[];
  component_purchasing_overview?: ComponentPurchasingItem[];
  sourcing_pipeline: SourcingPipelineItem[];
  supplier_intelligence?: SupplierIntelligenceItem[];
  disruption_alerts: DisruptionAlertItem[];
  recommended_actions: RecommendedActionItem[];
  top_suppliers_display?: TopSupplierDisplayItem[];
  supplier_network_stats?: SupplierNetworkStats;
  recent_procurement_activity?: RecentProcurementActivityItem[];
  active_disruptions_alerts?: ActiveDisruptionAlertItem[];
}

// ---------------- SOURCING INTELLIGENCE WORKSPACE TYPES ----------------

export interface SourcingDestinationHub {
  id: string;
  name: string;
  state: string;
  lat: number;
  lng: number;
  freight_index: number;
  is_primary: boolean;
}

export interface SourcingSupplierItem {
  supplier_id: string;
  catalog_item_id: string;
  supplier_name: string;
  category: string;
  tier: string;
  location: string;
  country: string;
  city: string;
  distance_km: number;
  destination_hub: string;
  model_number: string;
  manufacturer_name: string;
  quality_grade: string;
  warranty_months: number;
  delivery_terms: string;
  payment_terms: string;
  lead_time_days: number;
  min_order_qty: number;
  monthly_capacity: number;
  stock_on_hand: number;
  reliability_score: number;
  quality_rating: number;
  otif_rate_percent: number;
  defect_rate_ppm: number;
  financial_stability_score: number;
  is_preferred: boolean;
  certifications: string[];
  audit_evidence: Record<string, any>;
  data_provenance: string;
  base_unit_price: number;
  effective_unit_price: number;
  subtotal: number;
  discount_amount: number;
  logistics_total: number;
  packaging_total: number;
  insurance_total: number;
  tax_amount: number;
  total_landed_cost: number;
  effective_landed_unit_cost: number;
  applied_tier_label?: string | null;
  currency: string;
  is_eligible: boolean;
  exclusion_reasons: string[];
  risk_warnings: string[];
  is_shortlisted: boolean;
  logistics_details?: LogisticsDetails;
}

export interface SourcingSearchResponse {
  component: {
    id: string;
    name: string;
    category: string;
    sku: string;
    target_unit_price: number;
    target_lead_time_days: number;
    monthly_demand: number;
    specifications: Record<string, any>;
  };
  search_parameters: {
    quantity: number;
    destination_hub: string;
    max_lead_time_days?: number | null;
    max_budget_per_unit?: number | null;
    min_otif_percent?: number | null;
    max_defect_ppm?: number | null;
    min_quality_rating?: number | null;
    only_preferred: boolean;
  };
  total_suppliers_discovered: number;
  eligible_count: number;
  excluded_count: number;
  suppliers: SourcingSupplierItem[];
}

export interface SourcingRecommendationItem extends SourcingSupplierItem {
  rank: number;
  scores: {
    composite_score: number;
    cost_score: number;
    lead_time_score: number;
    reliability_score: number;
    quality_score: number;
    distance_score: number;
  };
  landed_cost: LandedCostBreakdown;
  commercial_comparison?: {
    baseline_price: number;
    baseline_type: string;
    baseline_supplier: string;
    unit_difference: number;
    total_difference: number;
    percentage_difference: number;
    is_savings: boolean;
    comparison_label: string;
  };
}

export interface SourcingRecommendationResponse {
  component: {
    id: string;
    name: string;
    category: string;
    sku: string;
    target_unit_price: number;
    monthly_demand: number;
  };
  existing_contract?: any | null;
  sourcing_parameters: {
    quantity: number;
    destination_hub: string;
    strategy: string;
    strategy_weights: Record<string, number>;
    top_k: number;
  };
  evaluation_summary: {
    total_candidates_screened: number;
    eligible_candidates_count: number;
    disqualified_count: number;
    disqualification_log: Array<{ supplier_name: string; reasons: string[] }>;
  };
  grounded_ai_explanation: string;
  recommendations: SourcingRecommendationItem[];
}

export interface SourcingProductDetailResponse {
  supplier: {
    id: string;
    name: string;
    category: string;
    tier: string;
    location: string;
    country: string;
    city: string;
    status: string;
    reliability_score: number;
    quality_rating: number;
    otif_rate_percent: number;
    defect_rate_ppm: number;
    financial_stability_score: number;
    is_preferred: boolean;
    certifications: string[];
    audit_evidence: Record<string, any>;
    data_provenance: string;
  };
  component: {
    id: string;
    name: string;
    category: string;
    sku: string;
    specifications: Record<string, any>;
  };
  product: {
    catalog_item_id: string;
    model_number?: string;
    manufacturer_name?: string;
    quality_grade: string;
    lead_time_days: number;
    min_order_qty: number;
    monthly_capacity: number;
    stock_on_hand: number;
    delivery_terms: string;
    warranty_months: number;
    payment_terms: string;
    volume_tiers: Array<{ min_quantity: number; max_quantity: number | null; unit_price: number }>;
    specifications: Record<string, any>;
  };
  logistics: LogisticsDetails & {
    destination_hub: string;
    distance_km: number;
    estimated_transit_days: number;
    customs_clearance_required: boolean;
  };
  landed_cost: LandedCostBreakdown;
  is_shortlisted: boolean;
}

export interface SourcingReportSection {
  section_number: number;
  title: string;
  content: Record<string, any>;
}

export interface SourcingReportData {
  report_id: string;
  title: string;
  buyer_organization: string;
  generated_by: string;
  created_at: string;
  cryptographic_hash: string;
  component: Record<string, any>;
  parameters: Record<string, any>;
  sections: SourcingReportSection[];
  recommendations: SourcingRecommendationItem[];
}

export interface BuyerShortlistItem {
  id: string;
  component_id: string;
  component_name: string;
  supplier_id: string;
  supplier_name: string;
  location: string;
  tier: string;
  reliability_score: number;
  unit_price: number;
  lead_time_days: number;
  notes?: string | null;
  created_at?: string | null;
}

// ==========================================
// PHASE 2: MULTI-AGENT AI NEGOTIATION TYPES
// ==========================================

export interface NegotiationCampaign {
  id: string;
  name: string;
  status: 'draft' | 'active' | 'completed' | 'paused' | 'cancelled';
  component_id: string;
  component_name?: string;
  component_category?: string;
  target_quantity: number;
  target_unit_price: number;
  max_acceptable_landed_cost: number;
  destination_hub: string;
  required_delivery_date: string;
  permitted_negotiation_range_pct: number;
  allow_supplier_splitting: boolean;
  selected_supplier_ids?: string[];
  targeted_suppliers_count?: number;
  created_at?: string;
  approved_at?: string | null;
}

export interface NegotiationSummaryItem {
  id: string;
  negotiation_id: string;
  supplier_id: string;
  supplier_name: string;
  country: string;
  city: string;
  reliability_score: number;
  quality_rating: number;
  otif_percent: number;
  defect_ppm: number;
  initial_quote: number;
  initial_quoted_price?: number;
  latest_quote: number;
  current_offered_price?: number;
  landed_cost: number;
  landed_unit_cost?: number;
  landed_cost_breakdown?: Record<string, any>;
  total_spend: number;
  savings_vs_initial: number;
  discount_percent: number;
  lead_time_days: number;
  payment_terms: string;
  current_round: number;
  max_rounds: number;
  status: 'active' | 'agreed' | 'rejected' | 'escalated_to_human' | 'expired' | 'paused' | 'cancelled';
  is_paused?: boolean;
  communication_channel?: string;
  is_simulated?: boolean;
  escalation_reason?: string | null;
  message_count: number;
  latest_message_text?: string;
  latest_sender?: string;
}

export interface NegotiationEventItem {
  id: string;
  campaign_id: string;
  negotiation_id: string | null;
  event_type: string;
  actor: string;
  actor_type: string;
  round_number?: number | null;
  payload?: Record<string, any>;
  policy_check?: Record<string, any>;
  is_simulated: boolean;
  provenance?: 'verified_connected_channel' | 'authorized_supplier_portal' | 'simulated_demo_response' | 'human_buyer_override' | 'internal_system_event' | string;
  provenance_label?: string;
  created_at: string;
}

export interface CampaignOverviewData {
  campaign: NegotiationCampaign;
  overview_metrics: {
    total_suppliers_targeted: number;
    requests_sent: number;
    responses_received: number;
    counteroffers_pending: number;
    agreed_deals: number;
    escalated_to_human: number;
    best_landed_cost: number;
    best_supplier_name: string;
    total_savings_identified: number;
  };
  suppliers: NegotiationSummaryItem[];
  negotiations?: NegotiationSummaryItem[];
}

export interface NegotiationMessageItem {
  id: string;
  negotiation_id: string;
  campaign_id: string;
  supplier_id: string;
  component_id: string;
  message_type:
    | 'RFQ_INITIATION'
    | 'SUPPLIER_QUOTATION'
    | 'CLARIFICATION_REQUEST'
    | 'BUYER_COUNTEROFFER'
    | 'SUPPLIER_COUNTEROFFER'
    | 'ACCEPTANCE_PROPOSAL'
    | 'REJECTION'
    | 'EXPIRY'
    | 'HUMAN_APPROVAL_REQUEST'
    | 'FINAL_NEGOTIATED_QUOTATION';
  sender_type: 'buyer_agent' | 'seller_agent' | 'supplier_agent' | 'buyer_user' | 'supplier_user' | 'seller_user' | string;
  round_number: number;
  proposed_unit_price: number;
  proposed_quantity: number;
  proposed_lead_time: number;
  currency: string;
  message_text: string;
  structured_terms: Record<string, any>;
  calculation_evidence_json: Record<string, any>;
  is_auto_generated: boolean;
  is_simulated: boolean;
  provenance?: 'verified_connected_channel' | 'authorized_supplier_portal' | 'simulated_demo_response' | 'human_buyer_override' | 'internal_system_event' | string;
  provenance_label?: string;
  idempotency_key?: string;
  created_at: string;
  is_pending?: boolean;
}

export interface ScheduledSourcingReviewItem {
  id: string;
  name: string;
  frequency: string;
  cadence: string;
  component_id?: string | null;
  component_name: string;
  is_active: boolean;
  status: string;
  baseline_unit_price: number;
  target_quantity: number;
  last_run_at?: string | null;
  next_run_at?: string | null;
  settings?: Record<string, any>;
}

export interface CreateCampaignPayload {
  name: string;
  component_id: string;
  target_quantity: number;
  destination_hub: string;
  required_delivery_date?: string;
  target_unit_price?: number;
  max_acceptable_landed_cost?: number;
  min_quality_score?: number;
  required_certifications?: string[];
  permitted_negotiation_range_pct?: number;
  allow_supplier_splitting?: boolean;
  selected_supplier_ids: string[];
}

// ---------------- PHASE 3: INTELLIGENCE REPORTS & DECISION ANALYTICS ----------------

export interface ReportsOverviewData {
  workspace: string;
  buyer_organization_id: string;
  kpis: {
    monitored_components: number;
    qualified_suppliers: number;
    total_campaigns: number;
    active_negotiations: number;
    agreed_deals: number;
    total_committed_spend: number;
    total_paid_spend: number;
    portfolio_average_otif: number;
    currency: string;
  };
  available_reports: Array<{
    id: string;
    title: string;
    description: string;
  }>;
  provenance_disclosure: string;
}

export interface SourcingRankedSupplier {
  rank: number;
  supplier_id: string;
  supplier_name: string;
  tier: string;
  location: string;
  country: string;
  quoted_unit_price: number;
  currency: string;
  moq: number;
  lead_time_days: number;
  otif_rate_percent: number;
  quality_rating: number;
  defect_rate_ppm: number;
  certifications: string[];
  landed_cost: {
    base_unit_price: number;
    freight_unit: number;
    customs_duty_unit: number;
    tax_unit: number;
    effective_landed_unit_cost: number;
    total_commitment: number;
  };
  scores: {
    composite_score: number;
    price_score: number;
    reliability_score: number;
    lead_time_score: number;
    quality_score: number;
    logistics_score: number;
  };
  missing_data_flags: string[];
  data_provenance: string;
  is_synthetic: boolean;
}

export interface SourcingAnalysisReport {
  report_type: 'sourcing_analysis';
  generated_at: string;
  component: {
    id: string;
    name: string;
    category: string;
    sku: string;
    target_unit_price: number;
    monthly_demand: number;
    specifications: Record<string, any>;
  };
  parameters: {
    strategy: string;
    weights: Record<string, number>;
    batch_quantity: number;
    destination_hub: string;
    currency: string;
  };
  summary: {
    eligible_candidates_count: number;
    excluded_candidates_count: number;
    top_ranked_supplier: string;
    top_composite_score: number;
    effective_landed_unit_cost: number;
    selection_rationale: string;
  };
  ranked_suppliers: SourcingRankedSupplier[];
  exclusions: Array<{
    supplier_name: string;
    reason: string;
  }>;
  provenance_disclosure: string;
}

export interface NegotiationPerformanceReport {
  report_type: 'negotiation_performance';
  generated_at: string;
  reporting_period_days: number;
  kpi_summary: {
    total_campaigns: number;
    total_negotiation_sessions: number;
    completed_agreed_count: number;
    active_negotiations_count: number;
    escalated_count: number;
    rejected_expired_count: number;
    supplier_response_rate_pct: number;
    average_rounds_to_agreement: number;
  };
  savings_classification: {
    proposed_savings: number;
    negotiated_approved_savings: number;
    negotiated_savings_percentage: number;
    realized_savings: number;
    realized_spend_invoiced: number;
    baseline_quoted_spend: number;
    agreed_committed_spend: number;
    currency: string;
    governance_note: string;
  };
  sessions: Array<{
    negotiation_id: string;
    campaign_id: string;
    campaign_title: string;
    component_name: string;
    supplier_name: string;
    initial_quote_unit: number;
    latest_offer_unit: number;
    agreed_unit_price: number | null;
    target_quantity: number;
    currency: string;
    unit_savings: number;
    total_savings: number;
    savings_percent: number;
    rounds_completed: number;
    duration_minutes: number;
    status: string;
    communication_channel: string;
    is_simulated: boolean;
    po_number: string | null;
    created_at: string | null;
  }>;
  provenance_disclosure: string;
}

export interface SupplierRiskReport {
  report_type: 'supplier_risk';
  generated_at: string;
  summary: {
    total_evaluated_suppliers: number;
    suppliers_at_risk_count: number;
    portfolio_average_otif: number;
    portfolio_average_defect_ppm: number;
    iso_certification_compliance_rate: number;
    high_concentration_categories_count: number;
  };
  category_concentration: Array<{
    category: string;
    qualified_suppliers_count: number;
    top1_supplier_share_pct: number;
    top2_supplier_share_pct: number;
    herfindahl_index: number;
    concentration_risk: string;
    single_source_exposure: boolean;
  }>;
  supplier_scorecards: Array<{
    supplier_id: string;
    supplier_name: string;
    category: string;
    location: string;
    country: string;
    tier: string;
    otif_rate_percent: number;
    quality_rating: number;
    defect_rate_ppm: number;
    health_status: 'healthy' | 'watch' | 'at_risk';
    otif_trajectory_drift: number;
    historical_quarters: Array<{
      period: string;
      otif_rate: number;
      quality_rejection_rate: number;
      avg_lead_time: number;
      delay_days: number;
      health_status: string;
    }>;
    certifications: string[];
    risk_indicators: string[];
    data_freshness: string;
    data_provenance: string;
  }>;
  provenance_disclosure: string;
}

export interface SpendAnalysisReport {
  report_type: 'spend_analysis';
  generated_at: string;
  reporting_period_days: number;
  kpi_summary: {
    total_committed_spend: number;
    total_paid_spend: number;
    total_purchase_orders: number;
    active_suppliers_count: number;
    currency: string;
    calculation_assumptions: string;
  };
  category_spend: Array<{
    category: string;
    po_count: number;
    committed_spend: number;
    paid_spend: number;
    total_units: number;
    average_unit_price: number;
    average_landed_cost: number;
    spend_share_percent: number;
    components_count: number;
  }>;
  top_suppliers_spend: Array<{
    supplier_name: string;
    supplier_id: string;
    location: string;
    tier: string;
    po_count: number;
    committed_spend: number;
    paid_spend: number;
    spend_share_percent: number;
    currency: string;
  }>;
  savings_opportunities: Array<{
    component_name: string;
    category: string;
    alternative_supplier: string;
    alternative_unit_price: number;
    baseline_target_price: number;
    unit_savings_delta: number;
    estimated_batch_savings: number;
    currency: string;
  }>;
  provenance_disclosure: string;
}

export interface AiExecutiveSummaryResponse {
  status: 'success' | 'fallback';
  model: string;
  executive_summary_markdown: string;
  is_grounded: boolean;
  generated_at: string;
}

// -------------------------------------------------------------
// PHASE 4: Disruption Intelligence & Supplier Risk Monitoring Types
// -------------------------------------------------------------

export type AlertSeverity = 'critical' | 'high' | 'medium' | 'low';
export type AlertStatus = 'open' | 'acknowledged' | 'investigating' | 'resolved' | 'dismissed';
export type DataProvenance = 'verified_external' | 'internal_signal' | 'synthetic' | 'simulated';

export interface DisruptionAlert {
  id: string;
  organization_id: string;
  alert_fingerprint: string;
  title: string;
  alert_type: string;
  severity: AlertSeverity;
  status: AlertStatus;
  data_provenance: DataProvenance;
  source: string;
  confidence_score: number;
  supplier_id?: string;
  supplier_name?: string;
  component_id?: string;
  component_name?: string;
  component_category?: string;
  baseline_value?: number;
  observed_value?: number;
  deviation_percent?: number;
  metric_unit?: string;
  affected_quantity?: number;
  financial_exposure: number;
  evidence_text: string;
  recommended_action?: string;
  assigned_to?: string;
  acknowledged_by?: string;
  acknowledged_at?: string;
  resolved_by?: string;
  resolved_at?: string;
  resolution_notes?: string;
  occurrence_count: number;
  first_detected_at: string;
  last_detected_at: string;
  created_at: string;
  updated_at: string;
}

export interface DisruptionAlertSummary {
  total_alerts: number;
  critical_alerts: number;
  high_alerts: number;
  medium_alerts: number;
  low_alerts: number;
  open_alerts: number;
  acknowledged_alerts: number;
  investigating_alerts: number;
  resolved_alerts: number;
  total_financial_exposure_inr?: number;
  total_financial_exposure?: number;
  total_financial_exposure_usd: number;
  currency: string;
}

export interface DisruptionAlertsResponse {
  alerts: DisruptionAlert[];
  total_count: number;
  page: number;
  page_size: number;
  summary: DisruptionAlertSummary;
}

export interface AlternativeSupplierOption {
  supplier_profile_id: string;
  supplier_name: string;
  unit_price: number;
  lead_time_days: number;
  quality_score: number;
  otif_score: number;
  country: string;
  is_eligible: boolean;
  score: number;
}

export interface ImpactedPurchaseOrder {
  id: string;
  po_number: string;
  quantity: number;
  total_amount: number;
  status: string;
  delivery_date?: string;
}

export interface DisruptionAlertDetail extends DisruptionAlert {
  evidence_json: Record<string, any>;
  alternative_suppliers: AlternativeSupplierOption[];
  impacted_purchase_orders: ImpactedPurchaseOrder[];
}

export interface MonitoringSourceConfig {
  id: string;
  source_key: string;
  display_name: string;
  category: 'external_weather' | 'logistics_feed' | 'internal_telemetry' | 'market_data';
  status: 'operational' | 'degraded' | 'unconfigured' | 'offline';
  is_connected: boolean;
  refresh_interval_minutes: number;
  retry_limit: number;
  timeout_seconds: number;
  rate_limit_rpm: number;
  last_successful_refresh?: string;
  last_error_message?: string;
  signals_ingested_count: number;
}

export interface AlertLifecyclePayload {
  new_status: AlertStatus;
  resolution_notes?: string;
  assigned_to?: string;
}

export interface DisruptionScanResponse {
  status: string;
  signals_scanned: number;
  new_alerts_created: number;
  existing_alerts_updated: number;
  total_active_alerts: number;
  scanned_at: string;
}

export interface AlertAiExplanationResponse {
  status: 'success' | 'fallback';
  model: string;
  explanation_markdown: string;
  is_grounded: boolean;
  generated_at: string;
}

// ---------------- PHASE 6: INDIA LOCATION & BUYER PROFILE TYPES ----------------

export interface LogisticsDetails {
  origin_city: string;
  origin_state: string;
  origin_pin: string;
  destination_hub: string;
  destination_state: string;
  destination_pin: string;
  straight_line_km: number;
  road_distance_km: number;
  transport_mode: string;
  production_prep_days: number;
  dispatch_readiness_days: number;
  transit_days: number;
  receiving_buffer_days: number;
  total_delivery_lead_time_days: number;
  estimated_calendar_days: number;
  route_description: string;
  corridor_factor: number;
  freight_subtotal_inr: number;
  freight_gst_inr: number;
  freight_total_inr: number;
  data_provenance: string;
  verification_status: string;
}

export interface RegisteredOfficeAddress {
  address_line1: string;
  address_line2?: string;
  city: string;
  state: string;
  pin_code: string;
  country: string;
  latitude?: number | null;
  longitude?: number | null;
  verification_status?: string;
}

export interface BuyerDeliveryDestination {
  id: string;
  name: string;
  hub_type: string;
  address_line1: string;
  city: string;
  state: string;
  pin_code: string;
  country: string;
  latitude: number;
  longitude: number;
  is_default: boolean;
  contact_person?: string;
  contact_phone?: string;
  contact_email?: string;
  receiving_hours?: string;
  business_days_only?: boolean;
  transit_insurance_required?: boolean;
  verification_status?: string;
}

export interface BuyerLogisticsPreferences {
  default_freight_mode: string;
  receiving_buffer_days: number;
  business_days_only: boolean;
  transit_insurance_required: boolean;
  max_acceptable_lead_time_days: number;
}

export interface BuyerProfileResponse {
  organization_id: string;
  legal_name: string;
  display_name: string;
  cin: string;
  gstin: string;
  country: string;
  registered_office: RegisteredOfficeAddress;
  delivery_destinations: BuyerDeliveryDestination[];
  logistics_preferences: BuyerLogisticsPreferences;
  location_verification_status: string;
  updated_at?: string;
}

export interface IndianState {
  code: string;
  name: string;
  type: 'State' | 'Union Territory';
  pin_prefixes: string[];
}

export interface LocationValidationResponse {
  valid: boolean;
  pin_code: string;
  state: string;
  city: string;
  coordinates: {
    lat: number;
    lng: number;
  };
  provenance: string;
  verification_status: string;
  issues: string[];
}

// ==========================================
// Phase 7: AI Negotiation Command Center
// ==========================================

export interface ComponentPortfolioItem {
  id: string;
  component_id: string;
  name: string;
  sku: string;
  category: string;
  specification: string;
  specifications_json?: Record<string, any>;
  required_quantity: number;
  target_unit_price: number;
  contracted_unit_price: number;
  baseline_unit_price: number;
  primary_supplier: {
    id: string;
    name: string;
    city: string;
    tier: string;
    offered_price: number;
    reliability_score: number;
  } | null;
  secondary_supplier_count: number;
  tertiary_supplier_count: number;
  total_supplier_count: number;
  campaign_id: string | null;
  campaign_status: string;
  campaign_name: string | null;
  last_activity: string | null;
}

export interface SupplierPortfolioItem {
  supplier_id: string;
  name: string;
  tier: 'Primary' | 'Secondary' | 'Tertiary';
  tier_badge: string;
  raw_tier: string;
  is_preferred: boolean;
  location: string;
  city: string;
  state: string;
  country: string;
  lat: number;
  lng: number;
  unit_price: number;
  currency: string;
  contracted_baseline_price: number;
  moq: number;
  stock_on_hand: number;
  monthly_capacity: number;
  capacity_freshness: string;
  dispatch_readiness: string;
  lead_time_days: number;
  transit_days: number;
  total_lead_time_days: number;
  landed_cost_unit: number;
  total_landed_cost: number;
  landed_breakdown?: Record<string, any>;
  quality_rating: number;
  reliability_score: number;
  otif_rate_percent: number;
  defect_rate_ppm: number;
  certifications: string[];
  payment_terms: string;
  warranty_months: number;
  delivery_terms: string;
  quote_validity_days: number;
  risk_score: number;
  financial_stability_score: number;
  data_provenance: string;
  is_simulated: boolean;
  agent_status: string;
}

export interface ComponentSupplierPortfolioResponse {
  status: string;
  component: {
    id: string;
    name: string;
    category: string;
    target_unit_price: number;
    max_acceptable_price: number;
    monthly_demand: number;
    specifications: Record<string, any>;
  };
  suppliers: SupplierPortfolioItem[];
  tiers: {
    primary: SupplierPortfolioItem[];
    secondary: SupplierPortfolioItem[];
    tertiary: SupplierPortfolioItem[];
  };
  counts: {
    total: number;
    primary: number;
    secondary: number;
    tertiary: number;
  };
}









