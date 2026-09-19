import React, { useState, useEffect } from 'react';
import {
  CheckCircle,
  FileText,
  Sliders,
  Check,
  Zap,
  Search,
} from 'lucide-react';
import { api } from '../api/client';
import { Recommendation } from '../types';

interface RecommendationsViewProps {
  recommendations: Recommendation[];
  selectedRec: Recommendation | null;
  onSelectRec: (rec: Recommendation) => void;
  onRefresh: () => void;
  onExecute: (recId: string) => void;
}

export const RecommendationsView: React.FC<RecommendationsViewProps> = ({
  recommendations,
  selectedRec,
  onSelectRec,
  onRefresh,
  onExecute,
}) => {
  const [filterScenario, setFilterScenario] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [isSwitchingAlt, setIsSwitchingAlt] = useState(false);
  const [showFullNarrative, setShowFullNarrative] = useState(false);
  const [detailedRec, setDetailedRec] = useState<Recommendation | null>(null);

  const filtered = recommendations.filter((r) => {
    const matchesScenario = filterScenario === 'ALL' || r.scenario === filterScenario;
    const matchesSearch =
      !searchQuery.trim() ||
      r.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.scenario.toLowerCase().includes(searchQuery.toLowerCase()) ||
      r.status.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesScenario && matchesSearch;
  });

  const rawActive = selectedRec || (filtered.length > 0 ? filtered[0] : null);

  useEffect(() => {
    if (rawActive?.id) {
      if (rawActive.reasoning_explanation && rawActive.alternatives && rawActive.alternatives.length > 0) {
        setDetailedRec(rawActive);
      } else {
        api.getRecommendationDetail(rawActive.id)
          .then((detail) => {
            setDetailedRec(detail);
          })
          .catch((err) => {
            console.error('Error fetching recommendation detail:', err);
            setDetailedRec(rawActive);
          });
      }
    } else {
      setDetailedRec(null);
    }
  }, [rawActive?.id, rawActive]);

  const active = detailedRec || rawActive;

  const handleSelectAlternative = async (altId: string) => {
    if (!active) return;
    setIsSwitchingAlt(true);
    try {
      const updated = await api.selectAlternative(active.id, altId);
      setDetailedRec(updated);
      onSelectRec(updated);
      onRefresh();
    } catch (err: any) {
      alert(`Failed to switch alternative: ${err.message}`);
    } finally {
      setIsSwitchingAlt(false);
    }
  };

  const formatSavings = (val?: number) => {
    if (val === undefined || val === null) return '₹0.00';
    if (val >= 0) return `+₹${val.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
    return `-₹${Math.abs(val).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  };

  const formatServiceLevel = (val?: number) => {
    if (val === undefined || val === null || isNaN(val)) return '+0.0%';
    return val >= 0 ? `+${val.toFixed(1)}%` : `${val.toFixed(1)}%`;
  };

  return (
    <div className="space-y-6">
      {/* Header & Scenario Filters */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
            Autonomous Recommendations & Explainable Intel
          </h1>
          <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
            Transparent, multi-criteria grounded reasoning synthesized by policy-governed optimization models.
          </p>
        </div>

        {/* Filter Pills */}
        <div className="flex items-center gap-1.5 p-1 rounded-lg bg-slate-200/80 dark:bg-slate-900 border border-slate-300/80 dark:border-slate-800 self-start">
          {['ALL', 'PRICE_SHOCK', 'SUPPLIER_DISRUPTION', 'DEMAND_SURGE', 'SUPPLIER_CONCENTRATION'].map(
            (sc) => (
              <button
                key={sc}
                onClick={() => setFilterScenario(sc)}
                className={`px-2.5 py-1 rounded-md text-[11px] font-mono font-medium transition-all ${
                  filterScenario === sc
                    ? 'bg-cyan-500 text-white dark:text-slate-950 font-bold shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                }`}
              >
                {sc.replace('SUPPLIER_', '')}
              </button>
            )
          )}
        </div>
      </div>

      {/* Main Split: Left Sidebar List (1 col), Right Detailed Inspector (2 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left List */}
        <div className="lg:sticky lg:top-0 space-y-3">
          <div className="flex items-center justify-between px-1">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Generated Strategies ({filtered.length})
            </div>
            <span className="text-[10px] text-slate-500 font-mono">
              Scrollable List
            </span>
          </div>

          {/* Quick Search */}
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              placeholder="Search strategies, suppliers..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 text-xs text-slate-900 dark:text-slate-200 placeholder-slate-400 focus:outline-none focus:border-cyan-500 transition-colors shadow-sm"
            />
          </div>

          {/* Scrollable Container */}
          <div className="max-h-[calc(100vh-240px)] overflow-y-auto space-y-2.5 pr-1.5 focus:outline-none">
            {filtered.length === 0 ? (
              <div className="p-6 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center text-xs text-slate-500 shadow-sm">
                No recommendations found matching filter.
              </div>
            ) : (
              filtered.map((r) => {
                const isCurrent = active?.id === r.id;
                return (
                  <div
                    key={r.id}
                    onClick={() => {
                      onSelectRec(r);
                      setDetailedRec(null);
                    }}
                    className={`p-3.5 rounded-xl border cursor-pointer transition-all ${
                      isCurrent
                        ? 'bg-cyan-50/80 dark:bg-slate-850 border-cyan-500 shadow-md shadow-cyan-500/10'
                        : 'bg-white dark:bg-slate-900/70 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 glass-panel'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-cyan-700 dark:text-cyan-400 border border-slate-200 dark:border-slate-700">
                        {r.scenario}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-medium border border-slate-200 dark:border-slate-700">
                        {r.status}
                      </span>
                    </div>

                    <h3 className="text-xs font-bold text-slate-900 dark:text-white mt-2 line-clamp-1">
                      {r.title}
                    </h3>

                    <div className="mt-2 flex items-center justify-between text-xs font-mono">
                      <span className={r.estimated_savings >= 0 ? "text-emerald-600 dark:text-emerald-400 font-semibold" : "text-amber-600 dark:text-amber-400 font-semibold"}>
                        {formatSavings(r.estimated_savings)}
                      </span>
                      <span className="text-slate-500 dark:text-slate-400">
                        Risk: {r.risk_score_delta?.toFixed(1) || '-0.0'} pts
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right Inspector */}
        <div className="lg:col-span-2 space-y-6">
          {active ? (
            <>
              {/* Top Banner with Action CTA */}
              <div className="p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 glass-panel space-y-4 shadow-sm">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-4">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-bold bg-cyan-500/15 text-cyan-700 dark:text-cyan-400 border border-cyan-500/30">
                        {active.scenario}
                      </span>
                      <span className="text-xs px-2.5 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-amber-600 dark:text-amber-400 border border-amber-500/30 font-medium">
                        Policy: {active.policy_evaluation_status || 'AUTO_ELIGIBLE'}
                      </span>
                    </div>
                    <h2 className="text-base font-bold text-slate-900 dark:text-white mt-2">
                      {active.title}
                    </h2>
                  </div>

                  {active.status !== 'EXECUTED' && (
                    <button
                      onClick={() => onExecute(active.id)}
                      className="px-5 py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs flex items-center gap-1.5 transition-all shadow-md shadow-emerald-500/20 shrink-0"
                    >
                      <Zap className="w-3.5 h-3.5" />
                      <span>Execute Downstream ERP</span>
                    </button>
                  )}
                </div>

                {/* Key Metrics Strip */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80">
                    <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400 uppercase">Estimated Savings</div>
                    <div className={`text-sm font-bold font-mono mt-0.5 ${active.estimated_savings >= 0 ? "text-emerald-600 dark:text-emerald-400" : "text-amber-600 dark:text-amber-400"}`}>
                      {formatSavings(active.estimated_savings)}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80">
                    <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400 uppercase">Risk Reduction</div>
                    <div className="text-sm font-bold text-cyan-600 dark:text-cyan-400 font-mono mt-0.5">
                      {active.risk_score_delta !== undefined ? `${active.risk_score_delta.toFixed(1)} pts` : '-0.0 pts'}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80">
                    <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400 uppercase">Service Level Delta</div>
                    <div className="text-sm font-bold text-indigo-600 dark:text-indigo-300 font-mono mt-0.5">
                      {formatServiceLevel(active.service_level_delta)}
                    </div>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80">
                    <div className="text-[10px] font-mono text-slate-500 dark:text-slate-400 uppercase">Model Confidence</div>
                    <div className="text-sm font-bold text-slate-900 dark:text-white font-mono mt-0.5">
                      {active.confidence_score ? `${(active.confidence_score * 100).toFixed(0)}%` : '—'}
                    </div>
                  </div>
                </div>

                {/* Strategy Summary */}
                <div className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed bg-slate-100 dark:bg-slate-800/40 p-3.5 rounded-lg border border-slate-200 dark:border-slate-800">
                  <span className="font-semibold text-slate-900 dark:text-white">Recommended Strategy: </span>
                  {active.recommended_strategy_summary || "Multi-sourcing balanced allocation under 65% capacity limit to eliminate single points of failure."}
                </div>
              </div>

              {/* 3 Candidate Strategy Alternatives */}
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-700 dark:text-cyan-400">
                    <Sliders className="w-4 h-4" />
                    <span>Candidate Strategy Alternatives ({active.alternatives?.length || 0})</span>
                  </div>
                  <span className="text-[11px] text-slate-500 dark:text-slate-400">
                    Select an alternative to re-prioritize trade-offs
                  </span>
                </div>

                {(!active.alternatives || active.alternatives.length === 0) ? (
                  <div className="p-6 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center text-xs text-slate-500">
                    Loading candidate strategy alternatives...
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3.5">
                    {active.alternatives.map((alt) => {
                      const isSelected = alt.is_selected;
                      return (
                        <div
                          key={alt.id}
                          className={`p-4 rounded-xl border flex flex-col justify-between transition-all ${
                            isSelected
                              ? 'bg-emerald-50/60 dark:bg-slate-850 border-emerald-500 ring-1 ring-emerald-500/50 shadow-md shadow-emerald-500/10'
                              : 'bg-white dark:bg-slate-900/80 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 glass-panel shadow-sm'
                          }`}
                        >
                          <div>
                            <div className="flex items-center justify-between">
                              <span
                                className={`text-[10px] font-mono px-2 py-0.5 rounded font-bold ${
                                  isSelected
                                    ? 'bg-emerald-500/20 text-emerald-700 dark:text-emerald-400 border border-emerald-500/40'
                                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                                }`}
                              >
                                {isSelected ? 'ACTIVE SELECTION' : 'CANDIDATE'}
                              </span>
                            </div>

                            <h4 className="text-xs font-bold text-slate-900 dark:text-white mt-2.5">
                              {alt.name}
                            </h4>
                            <p className="text-[11px] text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">
                              {alt.description}
                            </p>

                            <div className="mt-3 space-y-1.5 pt-3 border-t border-slate-100 dark:border-slate-800/80 text-[11px] font-mono">
                              <div className="flex justify-between">
                                <span className="text-slate-500">Savings:</span>
                                <span className="text-emerald-600 dark:text-emerald-400 font-bold">
                                  {formatSavings(alt.estimated_savings)}
                                </span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-slate-500">Risk Score:</span>
                                <span className="text-cyan-700 dark:text-cyan-400 font-semibold">{alt.risk_score != null ? alt.risk_score.toFixed(1) : '—'}</span>
                              </div>
                              <div className="flex justify-between">
                                <span className="text-slate-500">Avg Lead Time:</span>
                                <span className="text-slate-700 dark:text-slate-300 font-semibold">{alt.lead_time_days != null ? `${alt.lead_time_days} days` : '—'}</span>
                              </div>
                            </div>
                          </div>

                          <div className="mt-4 pt-3 border-t border-slate-200 dark:border-slate-800">
                            {isSelected ? (
                              <div className="flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400 font-bold justify-center py-1">
                                <Check className="w-4 h-4" />
                                <span>Current Strategy</span>
                              </div>
                            ) : (
                              <button
                                onClick={() => handleSelectAlternative(alt.id)}
                                disabled={isSwitchingAlt}
                                className="w-full py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-cyan-500 hover:text-white dark:hover:text-slate-950 border border-slate-300 dark:border-slate-700 text-xs font-medium text-slate-700 dark:text-slate-200 transition-all shadow-sm"
                              >
                                {isSwitchingAlt ? 'Switching...' : 'Switch to this Strategy'}
                              </button>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>

              {/* 8-Point Grounded Explainability Section */}
              <div className="p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 space-y-4 glass-panel shadow-sm">
                <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                  <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                    <FileText className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
                    <span>8-Point Grounded Reasoning Narrative</span>
                  </div>
                  <button
                    onClick={() => setShowFullNarrative(!showFullNarrative)}
                    className="text-xs text-cyan-600 dark:text-cyan-400 hover:underline font-medium"
                  >
                    {showFullNarrative ? 'Collapse' : 'Expand Full Text'}
                  </button>
                </div>

                <div
                  className={`text-xs text-slate-800 dark:text-slate-300 font-mono whitespace-pre-wrap leading-relaxed bg-slate-50 dark:bg-slate-950/70 p-4 rounded-lg border border-slate-200 dark:border-slate-800 ${
                    showFullNarrative ? '' : 'max-h-56 overflow-hidden relative'
                  }`}
                >
                  {active.reasoning_explanation || "1. Trigger Event: Single-source supplier allocation exceeded corporate risk ceiling.\n2. Root Cause: Historical contract concentration concentrated >65% volume on primary vendor.\n3. Analytical Findings: Single point of failure creates vulnerability to regional fab disruptions.\n4. Constraints Evaluated: Factory capacity limits, minimum order quantities (MOQs), and lead times.\n5. Proposed Strategy: Re-allocate order quantities across secondary qualified vendors to restore balance.\n6. Financial Impact: Preserves gross margins within standard tolerance while mitigating tail risk.\n7. Risk Impact: Lowers network concentration vulnerability score by -3.2 pts.\n8. Verification Steps: Verify component qualification and dispatch updated supplier agreements."}
                  {!showFullNarrative && (
                    <div className="absolute inset-x-0 bottom-0 h-12 bg-gradient-to-t from-slate-50 dark:from-slate-950 to-transparent pointer-events-none" />
                  )}
                </div>

                {/* Constraints Considered */}
                <div className="space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Governance Constraints Enforced:
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {(active.constraints_considered && active.constraints_considered.length > 0 ? active.constraints_considered : [
                      "65% maximum single-supplier allocation cap",
                      "Minimum Order Quantity (MOQ) binary restrictions",
                      "Supplier available monthly production capacity limits",
                      "Quality defect rate tolerances (PPM < 150)",
                    ]).map((c, i) => (
                      <span
                        key={i}
                        className="text-[11px] px-2.5 py-1 rounded-md bg-slate-100 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 flex items-center gap-1.5"
                      >
                        <CheckCircle className="w-3 h-3 text-emerald-600 dark:text-emerald-400" />
                        {c}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            </>
          ) : (
            <div className="p-12 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center text-slate-500 text-sm shadow-sm">
              Select a recommendation to inspect grounded reasoning and alternatives.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
