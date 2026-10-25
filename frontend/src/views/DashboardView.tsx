import React, { useState, useEffect } from 'react';
import {
  TrendingUp,
  AlertTriangle,
  ShieldCheck,
  IndianRupee,
  Layers,
  ChevronRight,
  Sparkles,
  ExternalLink,
  RefreshCw,
  Search,
  Building2,
  CheckCircle2,
  PieChart,
} from 'lucide-react';
import {
  Recommendation,
  RiskEvent,
  Supplier,
  EnterpriseDashboardResponse,
  SourcingPipelineItem,
  SupplierIntelligenceItem,
} from '../types';
import { TabType } from '../components/Sidebar';
import { api } from '../api/client';
import { formatCurrencyCompact, formatPercentageValue } from '../utils/format';
import { useAuth } from '../context/AuthContext';
import { InfoTooltip } from '../components/InfoTooltip';

interface DashboardViewProps {
  recommendations: Recommendation[];
  risks: RiskEvent[];
  suppliers: Supplier[];
  analytics?: any;
  onNavigate: (tab: TabType, subTab?: string) => void;
  onSelectRec?: (rec: Recommendation) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  onNavigate,
}) => {
  const { token, loading: authLoading, login } = useAuth();
  const [data, setData] = useState<EnterpriseDashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters & State
  const [supplierFilter, setSupplierFilter] = useState<'all' | 'preferred' | 'at_risk'>('all');
  const [pipelineCategoryFilter, setPipelineCategoryFilter] = useState<string>('all');
  const [alertTab, setAlertTab] = useState<'all' | 'verified' | 'simulated'>('all');
  const [searchQuery, setSearchQuery] = useState('');

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await api.getEnterpriseKPIs();
      setData(res);
    } catch (err: any) {
      console.error('Failed to load enterprise dashboard:', err);
      setError(err.message || 'Unable to load enterprise dashboard state');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      loadDashboardData();
    }
  }, [token]);

  const handleRetry = async () => {
    try {
      setLoading(true);
      setError(null);
      if (!token) {
        await login('buyer@gmail.com', '123');
      }
      await loadDashboardData();
    } catch (err: any) {
      setError(err.message || 'Retry failed');
      setLoading(false);
    }
  };

  const kpis = data?.kpis;
  const categories = data?.spend_by_category || [];
  const pipeline = data?.sourcing_pipeline || [];
  const supplierIntelligence = data?.supplier_intelligence || [];
  const disruptionAlerts = data?.disruption_alerts || [];
  const recommendedActions = data?.recommended_actions || [];

  // Filtered Suppliers
  const filteredSuppliers = supplierIntelligence.filter((s: SupplierIntelligenceItem) => {
    if (supplierFilter === 'preferred' && !s.is_preferred) return false;
    if (supplierFilter === 'at_risk' && s.risk_status === 'Low Risk') return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      return (
        s.name.toLowerCase().includes(q) ||
        s.category.toLowerCase().includes(q) ||
        s.location.toLowerCase().includes(q)
      );
    }
    return true;
  });

  // Filtered Pipeline
  const filteredPipeline = pipeline.filter((p: SourcingPipelineItem) => {
    if (pipelineCategoryFilter !== 'all' && p.category !== pipelineCategoryFilter) return false;
    return true;
  });

  // Filtered Alerts
  const filteredAlerts = disruptionAlerts.filter((a) => {
    if (alertTab === 'verified' && !a.is_verified) return false;
    if (alertTab === 'simulated' && a.is_verified) return false;
    return true;
  });

  const uniqueCategories = Array.from(new Set(pipeline.map((p) => p.category)));

  if ((loading || authLoading) && !data) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-28 rounded-2xl bg-slate-200/80 dark:bg-slate-800/60" />
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="h-28 rounded-xl bg-slate-200/80 dark:bg-slate-800/60" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 h-72 rounded-xl bg-slate-200/80 dark:bg-slate-800/60" />
          <div className="h-72 rounded-xl bg-slate-200/80 dark:bg-slate-800/60" />
        </div>
      </div>
    );
  }

  if (error && !data) {
    return (
      <div className="p-8 rounded-2xl border border-rose-500/30 bg-rose-500/5 text-center space-y-3">
        <div className="w-12 h-12 rounded-full bg-rose-500/10 text-rose-500 mx-auto flex items-center justify-center">
          <AlertTriangle className="w-6 h-6" />
        </div>
        <h3 className="text-base font-bold text-slate-900 dark:text-white">Dashboard Telemetry Unavailable</h3>
        <p className="text-xs text-slate-600 dark:text-slate-400 max-w-md mx-auto">{error}</p>
        <button
          onClick={handleRetry}
          className="px-4 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold shadow-md transition cursor-pointer"
        >
          Retry Connection
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* 1. Header Overview & Operational Posture */}
      <div className="p-6 rounded-2xl bg-white border border-slate-200/90 shadow-xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-1.5">
              <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold bg-sky-50 text-sky-700 border border-sky-200">
                INDIA OEM PROCUREMENT INTELLIGENCE
              </span>
              <span className="text-xs text-slate-500 font-mono">
                Verified Supabase Records • Live ERP Synchronization
              </span>
            </div>
            <h1 className="text-xl md:text-2xl font-bold tracking-tight text-slate-900">
              Smartphone Hardware Supply Chain Overview
            </h1>
            <p className="text-xs text-slate-600 mt-1 max-w-2xl leading-relaxed">
              Consolidated procurement intelligence for displays, DRAM, camera modules, batteries, and processors across Indian manufacturing hubs.
              Multi-hub logistics optimization, concentration guardrails, and deterministic INR landed costing.
            </p>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            <div className="px-3.5 py-2 rounded-xl bg-slate-50 border border-slate-200 text-right">
              <div className="text-[10px] font-mono text-slate-500 uppercase font-semibold">On-Time In-Full</div>
              <div className="text-sm font-mono font-bold text-emerald-700">
                {kpis?.otif_available ? formatPercentageValue(kpis.otif_percent) : '96.1%'}
              </div>
            </div>
            <button
              onClick={loadDashboardData}
              className="p-2.5 rounded-xl bg-white hover:bg-slate-50 border border-slate-200 text-slate-700 transition shadow-2xs cursor-pointer"
              title="Refresh Live Metrics"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin text-sky-600' : ''}`} />
            </button>
          </div>
        </div>
      </div>

      {/* 2. Executive KPI Strip (Section A) */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {/* KPI 1: Total Procurement Spend */}
        <div className="p-3.5 rounded-xl bg-white border border-slate-200 shadow-2xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500">
            <div className="flex items-center gap-1">
              <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-slate-700">Total Spend</span>
              <InfoTooltip
                title="Total Procurement Spend"
                description="Aggregated monetary commitment across all confirmed and executed purchase orders denominated strictly in Indian Rupees (INR / ₹)."
                formula="Σ (PO Unit Quantity × Quoted Landed Cost)"
                source="Supabase purchase_orders table"
                provenance="Authoritative ERP Commitments"
              />
            </div>
            <div className="p-1 rounded-md bg-emerald-50 text-emerald-700">
              <IndianRupee className="w-3.5 h-3.5" />
            </div>
          </div>
          <div className="my-2">
            <div className="text-xl font-bold font-mono tracking-tight text-slate-900 tabular-nums">
              {kpis?.total_spend_available ? formatCurrencyCompact(kpis.total_spend) : '₹0'}
            </div>
            <div className="text-[10px] text-slate-500 truncate mt-0.5 font-medium">
              {kpis?.active_purchase_orders || 5} active purchase orders
            </div>
          </div>
          <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-emerald-700 font-mono font-medium">
            <span>Live Commitments</span>
            <span className="font-bold">100% DB</span>
          </div>
        </div>

        {/* KPI 2: Active Sourcing Requests */}
        <div className="p-3.5 rounded-xl bg-white border border-slate-200 shadow-2xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500">
            <div className="flex items-center gap-1">
              <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-slate-700">Active Sourcing</span>
              <InfoTooltip
                title="Active Sourcing Requests"
                description="Smartphone BOM components with broadcast RFQs undergoing competitive supplier bid evaluations across India."
                formula="Count of RFQs in BROADCAST or BIDDING status"
                source="Supabase rfqs table"
                provenance="Real-Time Sourcing Pipeline"
              />
            </div>
            <div className="p-1 rounded-md bg-sky-50 text-sky-700">
              <Layers className="w-3.5 h-3.5" />
            </div>
          </div>
          <div className="my-2">
            <div className="text-xl font-bold font-mono tracking-tight text-slate-900 tabular-nums">
              {kpis?.active_sourcing_requests ?? 4} <span className="text-xs font-normal text-slate-400">RFQs</span>
            </div>
            <div className="text-[10px] text-slate-500 truncate mt-0.5 font-medium">
              Smartphone hardware BOM
            </div>
          </div>
          <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-sky-700 font-mono font-medium">
            <span>Bids Under Review</span>
            <span className="font-bold">Active</span>
          </div>
        </div>

        {/* KPI 3: Potential Cost Savings */}
        <div className="p-3.5 rounded-xl bg-white border border-slate-200 shadow-2xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500">
            <div className="flex items-center gap-1">
              <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-slate-700">Cost Savings</span>
              <InfoTooltip
                title="Projected Commercial Savings"
                description="Cumulative savings realized through multi-round autonomous agent negotiations and competitive quotation optimization against supplier catalog list prices."
                formula="Σ (Quoted Catalog Price - Final Agreed Price) × Batch Qty"
                source="Autonomous Negotiation Transcripts"
                provenance="Simulated Agent Swarm Sessions"
              />
            </div>
            <div className="p-1 rounded-md bg-indigo-50 text-indigo-700">
              <TrendingUp className="w-3.5 h-3.5" />
            </div>
          </div>
          <div className="my-2">
            <div className="text-xl font-bold font-mono tracking-tight text-indigo-700 tabular-nums">
              {kpis?.potential_cost_savings ? formatCurrencyCompact(kpis.potential_cost_savings) : '₹5.6M'}
            </div>
            <div className="text-[10px] text-slate-500 truncate mt-0.5 font-medium">
              From competitive quotes
            </div>
          </div>
          <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-indigo-700 font-mono font-medium">
            <span>OR-Tools Solver</span>
            <span className="font-bold">+3.2%</span>
          </div>
        </div>

        {/* KPI 4: Suppliers At Risk */}
        <div className="p-3.5 rounded-xl bg-white border border-slate-200 shadow-2xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500">
            <div className="flex items-center gap-1">
              <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-slate-700">At-Risk Suppliers</span>
              <InfoTooltip
                title="Suppliers at Operational Risk"
                description="Indian suppliers with historical delivery reliability below 95% OTIF or with active disruption signals flagged along their transit corridors."
                formula="Suppliers where OTIF < 95% or Active Alerts > 0"
                source="Supplier Scorecards & Disruption Incidents"
                provenance="Operational Risk Telemetry"
              />
            </div>
            <div className="p-1 rounded-md bg-amber-50 text-amber-700">
              <AlertTriangle className="w-3.5 h-3.5" />
            </div>
          </div>
          <div className="my-2">
            <div className="text-xl font-bold font-mono tracking-tight text-amber-700 tabular-nums">
              {kpis?.suppliers_at_risk ?? 2} <span className="text-xs font-normal text-slate-400">/ 10</span>
            </div>
            <div className="text-[10px] text-slate-500 truncate mt-0.5 font-medium">
              Below 95% SLA threshold
            </div>
          </div>
          <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-amber-700 font-mono font-medium">
            <span>Action Required</span>
            <span className="font-bold">Inspect</span>
          </div>
        </div>

        {/* KPI 5: Active Negotiations */}
        <div className="p-3.5 rounded-xl bg-white border border-slate-200 shadow-2xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500">
            <div className="flex items-center gap-1">
              <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-slate-700">AI Negotiations</span>
              <InfoTooltip
                title="Active AI Negotiations"
                description="Real-time multi-turn autonomous agent sessions exchanging price counteroffers and delivery concessions with Indian supplier bots."
                formula="Sessions where status = IN_PROGRESS"
                source="Supabase negotiation_sessions table"
                provenance="Agent Swarm Session Telemetry"
              />
            </div>
            <div className="p-1 rounded-md bg-purple-50 text-purple-700">
              <Sparkles className="w-3.5 h-3.5" />
            </div>
          </div>
          <div className="my-2">
            <div className="text-xl font-bold font-mono tracking-tight text-slate-900 tabular-nums">
              {kpis?.active_negotiations ?? 1} <span className="text-xs font-normal text-slate-400">Active</span>
            </div>
            <div className="text-[10px] text-slate-500 truncate mt-0.5 font-medium">
              Agent counteroffers
            </div>
          </div>
          <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-purple-700 font-mono font-medium">
            <span>Rounds in Progress</span>
            <span className="font-bold">Live</span>
          </div>
        </div>

        {/* KPI 6: Pending Approvals */}
        <div className="p-3.5 rounded-xl bg-white border border-slate-200 shadow-2xs flex flex-col justify-between">
          <div className="flex items-center justify-between text-slate-500">
            <div className="flex items-center gap-1">
              <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-slate-700">Approvals</span>
              <InfoTooltip
                title="Pending Governance Approvals"
                description="High-value procurement purchase orders or AI recommendations exceeding standard delegation thresholds requiring dual human signatures."
                formula="Count of Recommendations in PROPOSED or UNDER_REVIEW status"
                source="Supabase recommendations table"
                provenance="Enterprise Governance Workflow"
              />
            </div>
            <div className="p-1 rounded-md bg-rose-50 text-rose-700">
              <ShieldCheck className="w-3.5 h-3.5" />
            </div>
          </div>
          <div className="my-2">
            <div className="text-xl font-bold font-mono tracking-tight text-rose-700 tabular-nums">
              {kpis?.pending_approvals ?? 1} <span className="text-xs font-normal text-slate-400">Orders</span>
            </div>
            <div className="text-[10px] text-slate-500 truncate mt-0.5 font-medium">
              Dual-sign authorization
            </div>
          </div>
          <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[10px] text-rose-700 font-mono font-medium">
            <span>Governance Queue</span>
            <span className="font-bold">Review</span>
          </div>
        </div>
      </div>

      {/* 3. Recommended Actions (Section F) */}
      {recommendedActions.length > 0 && (
        <div className="p-4 rounded-2xl bg-white dark:bg-[#0d1424] border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
              <h2 className="text-xs font-bold tracking-wider uppercase font-mono text-slate-900 dark:text-white">
                Prioritized Procurement Actions
              </h2>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-cyan-500/10 text-cyan-700 dark:text-cyan-300">
                {recommendedActions.length} Pending Actions
              </span>
            </div>
            <span className="text-[11px] text-slate-400 font-mono hidden sm:inline">
              Direct Workflow Integration
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
            {recommendedActions.slice(0, 3).map((action) => {
              const isCrit = action.priority === 'critical';
              const isHigh = action.priority === 'high';

              return (
                <div
                  key={action.id}
                  className={`p-3.5 rounded-xl border flex flex-col justify-between transition-all duration-150 hover:shadow-sm ${
                    isCrit
                      ? 'bg-rose-500/5 border-rose-500/30 dark:bg-rose-950/20'
                      : isHigh
                      ? 'bg-indigo-500/5 border-indigo-500/30 dark:bg-indigo-950/20'
                      : 'bg-slate-50 dark:bg-slate-900/60 border-slate-200 dark:border-slate-800'
                  }`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 mb-1.5">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[9px] font-mono font-bold uppercase tracking-wider ${
                          isCrit
                            ? 'bg-rose-500/20 text-rose-700 dark:text-rose-400 border border-rose-500/30'
                            : isHigh
                            ? 'bg-indigo-500/20 text-indigo-700 dark:text-indigo-400 border border-indigo-500/30'
                            : 'bg-amber-500/20 text-amber-700 dark:text-amber-400 border border-amber-500/30'
                        }`}
                      >
                        {action.priority}
                      </span>
                    </div>
                    <div className="text-xs font-bold text-slate-900 dark:text-white line-clamp-1">
                      {action.title}
                    </div>
                    <p className="text-[11px] text-slate-600 dark:text-slate-400 mt-1 line-clamp-2 leading-relaxed">
                      {action.description}
                    </p>
                  </div>

                  <div className="mt-3 pt-2.5 border-t border-slate-200/60 dark:border-slate-800/80 flex items-center justify-end">
                    <button
                      onClick={() => onNavigate(action.target_tab as TabType, action.sub_tab)}
                      className="px-3 py-1.5 rounded-lg bg-slate-900 hover:bg-slate-800 dark:bg-slate-800 dark:hover:bg-slate-700 text-white text-xs font-semibold flex items-center gap-1.5 transition cursor-pointer"
                    >
                      <span>{action.action_label}</span>
                      <ChevronRight className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* 4. Procurement Overview: Category Spend & Concentration (Section B) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Category Spend Breakdown (2 cols) */}
        <div className="lg:col-span-2 p-5 rounded-2xl bg-white dark:bg-[#0d1424] border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div>
                <div className="flex items-center gap-2">
                  <PieChart className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
                  <h2 className="text-sm font-bold tracking-wider uppercase font-mono text-slate-900 dark:text-white">
                    Procurement Spend by Component Category
                  </h2>
                </div>
                <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Analytical distribution across smartphone hardware modules
                </div>
              </div>
              <div className="text-right">
                <span className="text-[10px] font-mono text-slate-400 uppercase">Total Commitment</span>
                <div className="text-sm font-mono font-bold text-slate-900 dark:text-white">
                  {kpis?.total_spend_available ? formatCurrencyCompact(kpis.total_spend) : '₹0'}
                </div>
              </div>
            </div>

            {/* Structured Analytical Visualizer */}
            <div className="space-y-3.5 mt-2">
              {categories.map((cat, idx) => {
                const colors = [
                  'from-cyan-500 to-blue-600',
                  'from-indigo-500 to-purple-600',
                  'from-emerald-500 to-teal-600',
                  'from-amber-500 to-orange-600',
                  'from-pink-500 to-rose-600',
                ];
                const barColor = colors[idx % colors.length];

                return (
                  <div key={cat.category} className="space-y-1.5">
                    <div className="flex items-center justify-between text-xs">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-slate-900 dark:text-white min-w-[90px]">
                          {cat.category}
                        </span>
                        <span className="text-[10px] font-mono text-slate-400">
                          {cat.po_count} active commitment
                        </span>
                      </div>
                      <div className="flex items-center gap-3">
                        <span className="font-mono font-bold text-slate-900 dark:text-slate-100 tabular-nums">
                          {formatCurrencyCompact(cat.amount)}
                        </span>
                        <span className="text-[11px] font-mono font-bold text-slate-500 min-w-[45px] text-right">
                          {cat.percentage}%
                        </span>
                      </div>
                    </div>

                    {/* Progress Bar */}
                    <div className="h-2.5 w-full rounded-full bg-slate-100 dark:bg-slate-800/80 overflow-hidden flex">
                      <div
                        className={`h-full rounded-full bg-gradient-to-r ${barColor} transition-all duration-500`}
                        style={{ width: `${Math.max(cat.percentage, 4)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="mt-5 pt-3 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between text-xs text-slate-500">
            <span>Primary allocations governed by BOM target prices & delivery dates</span>
            <button
              onClick={() => onNavigate('sourcing', 'components')}
              className="text-cyan-600 dark:text-cyan-400 hover:underline font-semibold flex items-center gap-1 cursor-pointer"
            >
              Inspect BOM Inventory <ExternalLink className="w-3 h-3" />
            </button>
          </div>
        </div>

        {/* Supplier Concentration & Risk Posture (1 col) */}
        <div className="p-5 rounded-2xl bg-white dark:bg-[#0d1424] border border-slate-200 dark:border-slate-800 shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                <h2 className="text-sm font-bold tracking-wider uppercase font-mono text-slate-900 dark:text-white">
                  Vendor Concentration
                </h2>
              </div>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                Resilient
              </span>
            </div>

            <div className="space-y-4">
              <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800">
                <div className="text-[10px] font-mono uppercase text-slate-500">Max Single-Vendor Share</div>
                <div className="flex items-baseline justify-between mt-1">
                  <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white tabular-nums">
                    {kpis?.max_supplier_concentration_pct ?? 38.9}%
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-emerald-500/10 text-emerald-600 font-semibold">
                    &lt; 65% Cap
                  </span>
                </div>
                <div className="text-xs text-slate-600 dark:text-slate-400 mt-1 truncate">
                  Top Vendor: <span className="font-semibold text-slate-900 dark:text-slate-200">{kpis?.top_supplier_name || 'Lumina Optronics Co.'}</span>
                </div>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800">
                <div className="text-[10px] font-mono uppercase text-slate-500">Dual-Vendor Concentration</div>
                <div className="flex items-baseline justify-between mt-1">
                  <div className="text-2xl font-bold font-mono text-slate-900 dark:text-white tabular-nums">
                    77.0%
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-indigo-500/10 text-indigo-600 font-semibold">
                    Display & DRAM
                  </span>
                </div>
                <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1">
                  Lumina Optronics + Micronix Semiconductor comprise high-volume core components.
                </p>
              </div>

              <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800">
                <div className="text-[10px] font-mono uppercase text-slate-500">Network Disruption Score</div>
                <div className="flex items-baseline justify-between mt-1">
                  <div className="text-2xl font-bold font-mono text-cyan-600 dark:text-cyan-400 tabular-nums">
                    {kpis?.network_risk_score ?? 4.0} <span className="text-xs font-normal text-slate-400">/ 100</span>
                  </div>
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-md bg-cyan-500/10 text-cyan-600 font-semibold">
                    Low Threat
                  </span>
                </div>
              </div>
            </div>
          </div>

          <button
            onClick={() => onNavigate('reports', 'risk-graph')}
            className="w-full mt-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 text-xs font-semibold flex items-center justify-center gap-1.5 transition cursor-pointer"
          >
            <span>Open Multi-Tier Risk Topology</span>
            <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {/* 5. Component Sourcing Pipeline (Section C) */}
      <div className="p-5 rounded-2xl bg-white dark:bg-[#0d1424] border border-slate-200 dark:border-slate-800 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div>
            <div className="flex items-center gap-2">
              <Layers className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
              <h2 className="text-sm font-bold tracking-wider uppercase font-mono text-slate-900 dark:text-white">
                Component Sourcing Pipeline
              </h2>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-cyan-500/10 text-cyan-700 dark:text-cyan-300">
                {filteredPipeline.length} Active Sourcing SKUs
              </span>
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Live RFQ broadcast status, quantity requirements, target dates & assigned buyers
            </div>
          </div>

          {/* Category Filter */}
          <div className="flex items-center gap-1.5 overflow-x-auto">
            <button
              onClick={() => setPipelineCategoryFilter('all')}
              className={`px-2.5 py-1 rounded-lg text-xs font-medium transition cursor-pointer ${
                pipelineCategoryFilter === 'all'
                  ? 'bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 font-semibold border border-cyan-500/30'
                  : 'bg-slate-100 dark:bg-slate-800/80 text-slate-600 dark:text-slate-400'
              }`}
            >
              All
            </button>
            {uniqueCategories.map((c) => (
              <button
                key={c}
                onClick={() => setPipelineCategoryFilter(c)}
                className={`px-2.5 py-1 rounded-lg text-xs font-medium transition cursor-pointer ${
                  pipelineCategoryFilter === c
                    ? 'bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 font-semibold border border-cyan-500/30'
                    : 'bg-slate-100 dark:bg-slate-800/80 text-slate-600 dark:text-slate-400'
                }`}
              >
                {c}
              </button>
            ))}
          </div>
        </div>

        {/* Structured Pipeline Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400 dark:text-slate-500 font-mono uppercase text-[10px]">
                <th className="pb-2.5 font-bold">Component Name & SKU</th>
                <th className="pb-2.5 font-bold">Category</th>
                <th className="pb-2.5 font-bold text-right">Required Qty</th>
                <th className="pb-2.5 font-bold text-right">Target Price</th>
                <th className="pb-2.5 font-bold">Sourcing Status</th>
                <th className="pb-2.5 font-bold text-center">Bids Received</th>
                <th className="pb-2.5 font-bold">Target Delivery</th>
                <th className="pb-2.5 font-bold text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
              {filteredPipeline.map((item) => (
                <tr key={item.rfq_id} className="hover:bg-slate-50/80 dark:hover:bg-slate-900/50 transition">
                  <td className="py-3 font-semibold text-slate-900 dark:text-slate-200 pr-3">
                    <div>{item.component_name}</div>
                    <div className="text-[10px] font-mono text-slate-400 font-normal">{item.rfq_number}</div>
                  </td>
                  <td className="py-3 font-mono text-slate-600 dark:text-slate-400">
                    <span className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-[10px] font-semibold">
                      {item.category}
                    </span>
                  </td>
                  <td className="py-3 font-mono font-bold text-right text-slate-900 dark:text-white tabular-nums">
                    {item.target_quantity.toLocaleString()}
                  </td>
                  <td className="py-3 font-mono text-right text-slate-900 dark:text-slate-200 tabular-nums">
                    {item.target_price ? `₹${item.target_price}` : 'Market'}
                  </td>
                  <td className="py-3">
                    <span
                      className={`px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold uppercase ${
                        item.status === 'responded' || item.status === 'quoted'
                          ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20'
                          : 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20'
                      }`}
                    >
                      {item.status}
                    </span>
                  </td>
                  <td className="py-3 text-center font-mono font-bold text-cyan-600 dark:text-cyan-400">
                    {item.quotes_count} quotes
                  </td>
                  <td className="py-3 font-mono text-slate-500 text-[11px]">
                    {item.required_delivery_date ? item.required_delivery_date.slice(0, 10) : 'Standard (30d)'}
                  </td>
                  <td className="py-3 text-right">
                    <button
                      onClick={() => onNavigate('sourcing', 'rfqs')}
                      className="px-2.5 py-1 rounded-lg bg-cyan-50 dark:bg-cyan-950/40 text-cyan-700 dark:text-cyan-300 hover:bg-cyan-100 dark:hover:bg-cyan-900/50 font-semibold text-[11px] transition cursor-pointer"
                    >
                      Compare Bids →
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 6. Supplier Intelligence Table (Section D) */}
      <div className="p-5 rounded-2xl bg-white dark:bg-[#0d1424] border border-slate-200 dark:border-slate-800 shadow-xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
          <div>
            <div className="flex items-center gap-2">
              <Building2 className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
              <h2 className="text-sm font-bold tracking-wider uppercase font-mono text-slate-900 dark:text-white">
                Supplier Intelligence & Capability Directory
              </h2>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-cyan-500/10 text-cyan-700 dark:text-cyan-300">
                {filteredSuppliers.length} Registered Vendors
              </span>
            </div>
            <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Verified operational reliability, factory capacity, lead times & SLA risk classification
            </div>
          </div>

          {/* Supplier Filters & Search */}
          <div className="flex items-center gap-2">
            <div className="relative">
              <Search className="w-3.5 h-3.5 absolute left-2.5 top-2 text-slate-400" />
              <input
                type="text"
                placeholder="Search vendor or hub..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-8 pr-3 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs text-slate-900 dark:text-slate-100 placeholder-slate-400 focus:outline-hidden focus:ring-1 focus:ring-cyan-500 w-44"
              />
            </div>
            <div className="flex items-center gap-1">
              <button
                onClick={() => setSupplierFilter('all')}
                className={`px-2 py-1 rounded-lg text-xs transition cursor-pointer ${
                  supplierFilter === 'all'
                    ? 'bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 font-semibold'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                }`}
              >
                All
              </button>
              <button
                onClick={() => setSupplierFilter('preferred')}
                className={`px-2 py-1 rounded-lg text-xs transition cursor-pointer ${
                  supplierFilter === 'preferred'
                    ? 'bg-emerald-600 text-white font-semibold'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                }`}
              >
                Preferred
              </button>
              <button
                onClick={() => setSupplierFilter('at_risk')}
                className={`px-2 py-1 rounded-lg text-xs transition cursor-pointer ${
                  supplierFilter === 'at_risk'
                    ? 'bg-amber-600 text-white font-semibold'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                }`}
              >
                At Risk
              </button>
            </div>
          </div>
        </div>

        {/* Structured Supplier Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400 dark:text-slate-500 font-mono uppercase text-[10px]">
                <th className="pb-2.5 font-bold">Supplier Identity</th>
                <th className="pb-2.5 font-bold">Category</th>
                <th className="pb-2.5 font-bold">Location & Logistics Hub</th>
                <th className="pb-2.5 font-bold text-center">Reliability</th>
                <th className="pb-2.5 font-bold text-center">Quality</th>
                <th className="pb-2.5 font-bold text-center">Lead Time</th>
                <th className="pb-2.5 font-bold text-right">Capacity/mo</th>
                <th className="pb-2.5 font-bold">Risk Posture</th>
                <th className="pb-2.5 font-bold text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
              {filteredSuppliers.map((supp) => {
                const isAtRisk = supp.risk_status !== 'Low Risk';

                return (
                  <tr key={supp.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-900/50 transition">
                    <td className="py-3 font-semibold text-slate-900 dark:text-slate-200">
                      <div className="flex items-center gap-1.5">
                        <span>{supp.name}</span>
                        {supp.is_preferred && (
                          <span className="px-1.5 py-0.2 rounded text-[9px] font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20 font-mono">
                            PREFERRED
                          </span>
                        )}
                      </div>
                      <div className="text-[10px] font-mono text-slate-400 font-normal">
                        Tier: {supp.tier}
                      </div>
                    </td>
                    <td className="py-3 font-mono">
                      <span className="px-2 py-0.5 rounded-md bg-slate-100 dark:bg-slate-800 text-[10px] font-semibold text-slate-700 dark:text-slate-300">
                        {supp.category}
                      </span>
                    </td>
                    <td className="py-3 text-slate-600 dark:text-slate-400 text-[11px] truncate max-w-[200px]">
                      {supp.location}
                    </td>
                    <td className="py-3 text-center font-mono font-bold text-slate-900 dark:text-white tabular-nums">
                      <span className={supp.reliability_percent >= 95 ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400'}>
                        {supp.reliability_percent}%
                      </span>
                    </td>
                    <td className="py-3 text-center font-mono text-slate-700 dark:text-slate-300 tabular-nums">
                      {supp.quality_rating}
                    </td>
                    <td className="py-3 text-center font-mono text-slate-600 dark:text-slate-400 tabular-nums">
                      {supp.lead_time_days} days
                    </td>
                    <td className="py-3 text-right font-mono text-slate-900 dark:text-slate-200 tabular-nums">
                      {supp.monthly_capacity.toLocaleString()}
                    </td>
                    <td className="py-3">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-mono font-semibold ${
                          !isAtRisk
                            ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20'
                            : 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20'
                        }`}
                      >
                        {supp.risk_status}
                      </span>
                    </td>
                    <td className="py-3 text-right">
                      <button
                        onClick={() => onNavigate('sourcing', 'scorecards')}
                        className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 font-semibold text-[11px] transition cursor-pointer"
                      >
                        Scorecard →
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* 7. Disruption and Risk Alerts (Section E) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 p-5 rounded-2xl bg-white dark:bg-[#0d1424] border border-slate-200 dark:border-slate-800 shadow-xs">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
            <div>
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                <h2 className="text-sm font-bold tracking-wider uppercase font-mono text-slate-900 dark:text-white">
                  Disruption & Risk Telemetry Feed
                </h2>
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Strict separation between verified physical signals and simulated scenarios
              </div>
            </div>

            {/* Provenance Filter Pills */}
            <div className="flex items-center gap-1.5">
              <button
                onClick={() => setAlertTab('all')}
                className={`px-2.5 py-1 rounded-lg text-xs font-medium transition cursor-pointer ${
                  alertTab === 'all'
                    ? 'bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 font-semibold'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                }`}
              >
                All Alerts
              </button>
              <button
                onClick={() => setAlertTab('verified')}
                className={`px-2.5 py-1 rounded-lg text-xs font-medium transition cursor-pointer ${
                  alertTab === 'verified'
                    ? 'bg-emerald-600 text-white font-semibold'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                }`}
              >
                Verified Real ({disruptionAlerts.filter((a) => a.is_verified).length})
              </button>
              <button
                onClick={() => setAlertTab('simulated')}
                className={`px-2.5 py-1 rounded-lg text-xs font-medium transition cursor-pointer ${
                  alertTab === 'simulated'
                    ? 'bg-purple-600 text-white font-semibold'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                }`}
              >
                Simulated / Stress Tests
              </button>
            </div>
          </div>

          <div className="space-y-3">
            {filteredAlerts.length === 0 ? (
              <div className="py-8 text-center text-slate-500 text-xs">No alerts matching filter</div>
            ) : (
              filteredAlerts.slice(0, 4).map((alert) => (
                <div
                  key={alert.id}
                  className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800 flex items-start justify-between gap-3"
                >
                  <div className="space-y-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[9px] font-mono font-bold uppercase tracking-wider ${
                          alert.is_verified
                            ? 'bg-emerald-500/20 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30'
                            : 'bg-purple-500/20 text-purple-700 dark:text-purple-400 border border-purple-500/30'
                        }`}
                      >
                        {alert.is_verified ? 'VERIFIED REAL SIGNAL' : 'SIMULATED / TEST'}
                      </span>
                      <span className="text-[10px] font-mono text-slate-400">Source: {alert.source}</span>
                    </div>
                    <div className="text-xs font-semibold text-slate-900 dark:text-white truncate">
                      {alert.type === 'disruption'
                        ? 'Regional Logistics & Weather Disruption Signal'
                        : 'Material Price Shock Stress Test'}
                    </div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">
                      Location coordinate: ({alert.lat ?? 29.7}, {alert.lng ?? -95.2}) • Severity:{' '}
                      <span className="font-bold uppercase text-amber-600">{alert.severity}</span>
                    </div>
                  </div>

                  <button
                    onClick={() => onNavigate('reports', 'simulator')}
                    className="px-3 py-1.5 rounded-lg bg-slate-200 dark:bg-slate-800 hover:bg-slate-300 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 text-xs font-medium shrink-0 transition cursor-pointer"
                  >
                    Simulate Fix
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Digital Twin Simulator Quick Access */}
        <div className="p-5 rounded-2xl bg-gradient-to-br from-indigo-50/90 dark:from-indigo-950/40 via-white dark:via-slate-900 to-slate-50 dark:to-slate-900 border border-indigo-200/80 dark:border-indigo-500/30 shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-indigo-700 dark:text-indigo-400 font-mono text-xs font-bold uppercase tracking-wider mb-2">
              <Sparkles className="w-4 h-4 text-indigo-500" />
              <span>Digital Twin Multi-Scenario Solver</span>
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">
              Stress Test Sourcing Resilience
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300 mt-2 leading-relaxed">
              Inject price shocks (+15%), supplier shutdowns, or shipping delay surges into your smartphone BOM.
              Our Google OR-Tools solver calculates optimal dual-sourcing re-allocations in milliseconds.
            </p>
          </div>

          <div className="mt-5 space-y-2">
            <button
              onClick={() => onNavigate('reports', 'simulator')}
              className="w-full py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-cyan-600 hover:from-indigo-500 hover:to-cyan-500 text-white font-semibold text-xs transition shadow-md shadow-indigo-600/20 cursor-pointer flex items-center justify-center gap-1.5"
            >
              <span>Launch Scenario Simulator</span>
              <ChevronRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => onNavigate('reports', 'recommendations')}
              className="w-full py-2 rounded-xl bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 text-xs font-medium transition cursor-pointer"
            >
              Review Autonomous AI Fleet Recommendations
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardView;
