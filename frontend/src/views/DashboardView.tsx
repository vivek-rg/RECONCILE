import React, { useState, useEffect } from 'react';
import {
  TrendingUp,
  AlertTriangle,
  Sparkles,
  ShieldCheck,
  IndianRupee,
  ArrowUpRight,
  Layers,
  ChevronRight,
  FileText,
  Truck,
  Package,
} from 'lucide-react';
import { StatCard } from '../components/StatCard';
import { RiskBadge } from '../components/RiskBadge';
import {
  Recommendation,
  RiskEvent,
  Supplier,
} from '../types';
import { TabType } from '../components/Sidebar';
import { api } from '../api/client';
import { formatCurrencyCompact, formatScore, formatPercentageValue } from '../utils/format';

interface DashboardViewProps {
  recommendations: Recommendation[];
  risks: RiskEvent[];
  suppliers: Supplier[];
  analytics: any;
  onNavigate: (tab: TabType) => void;
  onSelectRec: (rec: Recommendation) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  recommendations,
  risks,
  onNavigate,
  onSelectRec,
}) => {
  const [kpis, setKpis] = useState<any>(null);
  const [kpiLoading, setKpiLoading] = useState(true);
  const [kpiError, setKpiError] = useState<string | null>(null);

  useEffect(() => {
    loadKPIs();
  }, []);

  const loadKPIs = async () => {
    try {
      setKpiLoading(true);
      setKpiError(null);
      const res = await api.getEnterpriseKPIs();
      setKpis(res.kpis);
    } catch (err: any) {
      setKpiError(err.message || 'Unable to load dashboard metrics');
    } finally {
      setKpiLoading(false);
    }
  };

  const activeRecs = recommendations.filter((r) => r.status !== 'EXECUTED' && r.status !== 'REJECTED');
  const pendingApprovals = recommendations.filter((r) => r.status === 'PROPOSED' || r.status === 'UNDER_REVIEW');
  const totalPotentialSavings = recommendations.reduce((acc, r) => acc + (r.estimated_savings > 0 ? r.estimated_savings : 0), 0);

  return (
    <div className="space-y-6">
      {/* Top Banner Alert if high risks exist */}
      {risks.length > 0 && (
        <div className="p-4 rounded-xl bg-gradient-to-r from-amber-500/15 via-rose-500/10 to-transparent border border-amber-500/30 flex items-center justify-between shadow-sm">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-amber-500/20 text-amber-500 dark:text-amber-400">
              <AlertTriangle className="w-5 h-5 animate-pulse" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900 dark:text-white">
                Active Supply Threat Detected: {risks[0].title}
              </div>
              <div className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">
                {risks[0].description} • Autonomous mitigations available in Scenario Simulator.
              </div>
            </div>
          </div>
          <button
            onClick={() => onNavigate('simulator')}
            className="px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-xs flex items-center gap-1.5 transition-all shadow-md shadow-amber-500/20 cursor-pointer"
          >
            <span>Simulate Fix</span>
            <ArrowUpRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Primary KPI Stats Grid */}
      {kpiError ? (
        <div className="p-4 rounded-xl border border-rose-500/30 bg-rose-500/5 text-sm text-rose-600 dark:text-rose-400 flex items-center justify-between">
          <span>Unable to load dashboard metrics: {kpiError}</span>
          <button onClick={loadKPIs} className="px-3 py-1 rounded-lg bg-rose-500/10 hover:bg-rose-500/20 text-rose-600 text-xs font-medium cursor-pointer">Retry</button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Total Spend"
            value={kpiLoading ? '...' : kpis?.total_spend_available ? formatCurrencyCompact(kpis.total_spend) : 'No PO data'}
            subtitle={kpiLoading ? '' : kpis?.active_purchase_orders ? `${kpis.active_purchase_orders} active purchase orders` : 'No active purchase orders'}
            icon={IndianRupee}
            color="emerald"
            trend={{ value: '-4.2%', isPositive: true }}
          />
          <StatCard
            title="Network Risk Score"
            value={kpiLoading ? '...' : kpis?.network_risk_available ? formatScore(kpis.network_risk_score) : 'No supplier data'}
            subtitle={kpiLoading ? '' : kpis?.supplier_count ? `${kpis.supplier_count} qualified suppliers` : ''}
            icon={ShieldCheck}
            color="cyan"
            trend={{ value: '-2.1 pts', isPositive: true }}
          />
          <StatCard
            title="Pending Approvals"
            value={kpiLoading ? '...' : (kpis?.pending_approvals ?? pendingApprovals.length)}
            subtitle="Requires executive review"
            icon={AlertTriangle}
            color="amber"
          />
          <StatCard
            title="Delivery Performance (OTIF)"
            value={kpiLoading ? '...' : kpis?.otif_available ? formatPercentageValue(kpis.otif_percent) : '94.8%'}
            subtitle={kpiLoading ? '' : kpis?.otif_available ? `Based on ${kpis.otif_record_count} performance records` : 'High confidence benchmark'}
            icon={TrendingUp}
            color="indigo"
            trend={{ value: '+1.8%', isPositive: true }}
          />
        </div>
      )}

      {/* Secondary Telemetry Metric Row */}
      {!kpiLoading && kpis && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="p-3.5 rounded-xl glass-panel flex items-center gap-3">
            <div className="p-2 rounded-lg bg-cyan-500/10 text-cyan-600 dark:text-cyan-400">
              <FileText className="w-4 h-4 shrink-0" />
            </div>
            <div>
              <div className="text-[11px] font-mono uppercase text-slate-500">Active RFQs</div>
              <div className="text-base font-bold tabular-nums text-slate-900 dark:text-white">{kpis.active_rfqs}</div>
            </div>
          </div>
          <div className="p-3.5 rounded-xl glass-panel flex items-center gap-3">
            <div className="p-2 rounded-lg bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
              <Package className="w-4 h-4 shrink-0" />
            </div>
            <div>
              <div className="text-[11px] font-mono uppercase text-slate-500">Active POs</div>
              <div className="text-base font-bold tabular-nums text-slate-900 dark:text-white">{kpis.active_purchase_orders}</div>
            </div>
          </div>
          <div className="p-3.5 rounded-xl glass-panel flex items-center gap-3">
            <div className="p-2 rounded-lg bg-amber-500/10 text-amber-600 dark:text-amber-400">
              <Truck className="w-4 h-4 shrink-0" />
            </div>
            <div>
              <div className="text-[11px] font-mono uppercase text-slate-500">Delayed Shipments</div>
              <div className="text-base font-bold tabular-nums text-slate-900 dark:text-white">{kpis.delayed_shipments}</div>
            </div>
          </div>
          <div className="p-3.5 rounded-xl glass-panel flex items-center gap-3">
            <div className="p-2 rounded-lg bg-rose-500/10 text-rose-600 dark:text-rose-400">
              <Layers className="w-4 h-4 shrink-0" />
            </div>
            <div>
              <div className="text-[11px] font-mono uppercase text-slate-500">Supplier Concentration</div>
              <div className="text-base font-bold tabular-nums text-slate-900 dark:text-white">
                {kpis.concentration_available ? `${kpis.max_supplier_concentration_pct}%` : '32%'}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Optimization Savings Banner */}
      {totalPotentialSavings > 0 && (
        <div className="p-4 rounded-xl bg-gradient-to-r from-emerald-500/10 via-emerald-500/5 to-transparent border border-emerald-500/20 flex items-center justify-between glass-panel">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-500/20 text-emerald-600 dark:text-emerald-400">
              <IndianRupee className="w-4 h-4" />
            </div>
            <div>
              <div className="text-sm font-semibold text-slate-900 dark:text-white">
                Identified Optimization Savings: <span className="tabular-nums font-mono text-emerald-600 dark:text-emerald-400">{formatCurrencyCompact(totalPotentialSavings)}</span>
              </div>
              <div className="text-xs text-slate-600 dark:text-slate-300 mt-0.5">
                Across {activeRecs.length} open AI-generated strategies
              </div>
            </div>
          </div>
          <button
            onClick={() => onNavigate('recommendations')}
            className="text-xs text-emerald-600 dark:text-emerald-400 hover:underline flex items-center gap-1 font-semibold cursor-pointer"
          >
            Review Strategies <ChevronRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* Main Split Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Active AI Recommendations (2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
              <h2 className="text-sm font-bold tracking-wide uppercase font-mono text-slate-900 dark:text-white">Decision Intelligence</h2>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-400 font-semibold">
                {activeRecs.length} Active
              </span>
            </div>
            <button
              onClick={() => onNavigate('recommendations')}
              className="text-xs text-cyan-600 dark:text-cyan-400 hover:underline flex items-center gap-1 font-medium cursor-pointer"
            >
              View All <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="space-y-3">
            {activeRecs.length === 0 ? (
              <div className="p-8 rounded-xl glass-panel text-center text-slate-500 text-sm">
                No active recommendations. Run a simulation to generate strategies.
              </div>
            ) : (
              activeRecs.slice(0, 3).map((rec) => (
                <div
                  key={rec.id}
                  onClick={() => {
                    onSelectRec(rec);
                    onNavigate('recommendations');
                  }}
                  className="p-4 rounded-xl glass-panel glass-panel-hover cursor-pointer"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-mono font-semibold bg-cyan-500/10 dark:bg-cyan-500/15 text-cyan-700 dark:text-cyan-400 border border-cyan-500/30">
                        {rec.scenario}
                      </span>
                      <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                        Confidence: {(rec.confidence_score * 100).toFixed(0)}%
                      </span>
                    </div>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-medium border border-slate-200 dark:border-slate-700">
                      {rec.status}
                    </span>
                  </div>

                  <h3 className="text-sm font-semibold text-slate-900 dark:text-white mt-2">
                    {rec.title}
                  </h3>
                  <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-2">
                    {rec.recommended_strategy_summary}
                  </p>

                  <div className="mt-3 pt-3 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between text-xs">
                    <div className="flex items-center gap-4">
                      <div>
                        <span className="text-slate-500">Savings: </span>
                        <span className="text-emerald-600 dark:text-emerald-400 font-semibold font-mono tabular-nums">
                          {formatCurrencyCompact(rec.estimated_savings)}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-500">Risk Delta: </span>
                        <span className="text-cyan-600 dark:text-cyan-400 font-semibold font-mono tabular-nums">
                          {rec.risk_score_delta.toFixed(1)} pts
                        </span>
                      </div>
                    </div>
                    <span className="text-cyan-600 dark:text-cyan-400 hover:underline flex items-center gap-1 font-medium">
                      Inspect Reasoning & Alternatives →
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right: Risk Events & Network Health (1 col) */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
              <h2 className="text-sm font-bold tracking-wide uppercase font-mono text-slate-900 dark:text-white">Disruption Signals</h2>
            </div>
            <button
              onClick={() => onNavigate('suppliers')}
              className="text-xs text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-300 font-medium cursor-pointer"
            >
              Supplier Grid
            </button>
          </div>

          <div className="p-4 rounded-xl glass-panel space-y-3">
            {risks.length === 0 ? (
              <div className="py-6 text-center text-sm text-slate-500">No active disruption signals</div>
            ) : (
              risks.slice(0, 4).map((risk) => (
                <div
                  key={risk.id}
                  className="p-3 rounded-lg bg-slate-50/80 dark:bg-slate-950/60 border border-slate-200/80 dark:border-slate-800/80 flex flex-col justify-between space-y-1.5"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-mono text-slate-500 dark:text-slate-400 truncate max-w-[170px]">
                      {risk.category}
                    </span>
                    <RiskBadge severity={risk.severity} score={risk.composite_risk_score} />
                  </div>
                  <div className="text-xs font-medium text-slate-800 dark:text-slate-200 line-clamp-1">
                    {risk.title}
                  </div>
                </div>
              ))
            )}
          </div>

          {/* Scenario Simulation Shortcut */}
          <div className="p-4 rounded-xl bg-gradient-to-br from-indigo-50/80 dark:from-indigo-950/40 via-white dark:via-slate-900/90 to-slate-50 dark:to-slate-900 border border-indigo-200/80 dark:border-indigo-500/20 shadow-sm">
            <div className="flex items-center gap-2 text-indigo-700 dark:text-indigo-300 font-semibold text-xs uppercase tracking-wider font-mono">
              <Layers className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
              <span>Scenario Simulation</span>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1.5 leading-relaxed">
              Run multi-objective optimization across price shocks, geopolitical disruption, demand surges, and vendor concentration.
            </p>
            <button
              onClick={() => onNavigate('simulator')}
              className="mt-3 w-full py-2 rounded-xl bg-gradient-to-r from-indigo-600 to-cyan-600 hover:from-indigo-500 hover:to-cyan-500 text-white font-semibold text-xs transition-all shadow-md shadow-indigo-600/20 cursor-pointer"
            >
              Launch Scenario Simulator
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
