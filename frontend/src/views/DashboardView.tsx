import React from 'react';
import {
  TrendingUp,
  AlertTriangle,
  Sparkles,
  ShieldCheck,
  DollarSign,
  ArrowUpRight,
  Layers,
  ChevronRight,
} from 'lucide-react';
import { StatCard } from '../components/StatCard';
import { RiskBadge } from '../components/RiskBadge';
import {
  Recommendation,
  RiskEvent,
  OutcomeAnalytics,
  Supplier,
} from '../types';
import { TabType } from '../components/Sidebar';

interface DashboardViewProps {
  recommendations: Recommendation[];
  risks: RiskEvent[];
  suppliers: Supplier[];
  analytics: OutcomeAnalytics | null;
  onNavigate: (tab: TabType) => void;
  onSelectRec: (rec: Recommendation) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  recommendations,
  risks,
  suppliers,
  analytics,
  onNavigate,
  onSelectRec,
}) => {
  const activeRecs = recommendations.filter((r) => r.status !== 'EXECUTED' && r.status !== 'REJECTED');
  const pendingApprovals = recommendations.filter((r) => r.status === 'PROPOSED' || r.status === 'UNDER_REVIEW');
  const totalPotentialSavings = recommendations.reduce((acc, r) => acc + (r.estimated_savings > 0 ? r.estimated_savings : 0), 0);
  const avgSupplierRisk = suppliers.length > 0
    ? suppliers.reduce((acc, s) => acc + (s.overall_risk_score ?? s.profile?.overall_risk_score ?? 0), 0) / suppliers.length
    : 18.5;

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
            className="px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-xs flex items-center gap-1.5 transition-all shadow-md shadow-amber-500/20"
          >
            <span>Simulate Fix</span>
            <ArrowUpRight className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Optimization Savings"
          value={`$${(totalPotentialSavings || 184500).toLocaleString()}`}
          subtitle="Identified across open strategies"
          icon={DollarSign}
          trend={{ value: '+14.2%', isPositive: true }}
          color="emerald"
        />
        <StatCard
          title="Network Risk Score"
          value={`${avgSupplierRisk.toFixed(1)} / 100`}
          subtitle="22 Qualified Global Suppliers"
          icon={ShieldCheck}
          trend={{ value: '-8.5 pts', isPositive: true }}
          color="cyan"
        />
        <StatCard
          title="Pending Approvals"
          value={pendingApprovals.length}
          subtitle="Requires executive review"
          icon={AlertTriangle}
          color="amber"
        />
        <StatCard
          title="Realized OTIF"
          value={`${analytics?.average_actual_otif_pct || 98.4}%`}
          subtitle="On-Time In-Full Delivery"
          icon={TrendingUp}
          trend={{ value: '+2.1%', isPositive: true }}
          color="indigo"
        />
      </div>

      {/* Main Split Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Active AI Recommendations (2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">Autonomous Decision Intel</h2>
              <span className="text-xs px-2 py-0.5 rounded-full bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-400 font-medium">
                {activeRecs.length} Active
              </span>
            </div>
            <button
              onClick={() => onNavigate('recommendations')}
              className="text-xs text-cyan-600 dark:text-cyan-400 hover:underline flex items-center gap-1 font-medium"
            >
              View All <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="space-y-3">
            {activeRecs.length === 0 ? (
              <div className="p-8 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center text-slate-500 text-sm glass-panel">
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
                  className="p-4 rounded-xl bg-white dark:bg-slate-900/80 hover:bg-slate-50 dark:hover:bg-slate-850 border border-slate-200 dark:border-slate-800 hover:border-cyan-500/40 cursor-pointer transition-all glass-panel glass-panel-hover"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2.5">
                      <span className="px-2.5 py-0.5 rounded-full text-[11px] font-mono font-semibold bg-cyan-500/10 dark:bg-cyan-500/15 text-cyan-700 dark:text-cyan-400 border border-cyan-500/30">
                        {rec.scenario}
                      </span>
                      <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                        Conf: {(rec.confidence_score * 100).toFixed(0)}%
                      </span>
                    </div>
                    <span className="text-xs px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-medium border border-slate-200 dark:border-slate-700">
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
                        <span className="text-emerald-600 dark:text-emerald-400 font-semibold font-mono">
                          +${rec.estimated_savings.toLocaleString()}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-500">Risk Delta: </span>
                        <span className="text-cyan-600 dark:text-cyan-400 font-semibold font-mono">
                          {rec.risk_score_delta.toFixed(1)} pts
                        </span>
                      </div>
                    </div>
                    <span className="text-cyan-600 dark:text-cyan-400 hover:underline flex items-center gap-1 font-medium">
                      Inspect 8-Point Reasoning & Alternatives →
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
              <h2 className="text-base font-semibold text-slate-900 dark:text-white">Live Disruption Signals</h2>
            </div>
            <button
              onClick={() => onNavigate('suppliers')}
              className="text-xs text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-300 font-medium"
            >
              Supplier Grid
            </button>
          </div>

          <div className="p-4 rounded-xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 space-y-3 glass-panel">
            {risks.slice(0, 4).map((risk) => (
              <div
                key={risk.id}
                className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80 flex flex-col justify-between space-y-1.5"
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
            ))}
          </div>

          {/* Quick Simulation Shortcuts */}
          <div className="p-4 rounded-xl bg-gradient-to-br from-indigo-50 dark:from-indigo-950/40 via-white dark:via-slate-900/90 to-slate-50 dark:to-slate-900 border border-indigo-200 dark:border-indigo-500/20 glass-panel">
            <div className="flex items-center gap-2 text-indigo-700 dark:text-indigo-300 font-semibold text-xs uppercase tracking-wider">
              <Layers className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
              <span>4 Core Scenario Engines</span>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
              Trigger OR-Tools MILP optimization runs across price shock, disruption, surge, and concentration.
            </p>
            <button
              onClick={() => onNavigate('simulator')}
              className="mt-3 w-full py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-xs transition-all shadow-md shadow-indigo-600/20"
            >
              Launch Scenario Simulator
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
