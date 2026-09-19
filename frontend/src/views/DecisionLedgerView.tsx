import React, { useState, useEffect } from 'react';
import {
  FileCheck2,
  ShieldCheck,
  Scale,
  Clock,
  HelpCircle,
  CheckCircle2,
  XCircle,
  Database,
} from 'lucide-react';
import { api } from '../api/client';
import { DecisionLedgerItem, DecisionTimelineResponse, TradeOffAnalysisResponse } from '../types';

export const DecisionLedgerView: React.FC = () => {
  const [decisions, setDecisions] = useState<DecisionLedgerItem[]>([]);
  const [selectedDecisionId, setSelectedDecisionId] = useState<string>('');
  const [selectedDecision, setSelectedDecision] = useState<DecisionLedgerItem | null>(null);
  const [timeline, setTimeline] = useState<DecisionTimelineResponse | null>(null);
  const [tradeOffs, setTradeOffs] = useState<TradeOffAnalysisResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadDecisions();
  }, []);

  const loadDecisions = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getDecisionLedgerList(50);
      setDecisions(data);
      if (data.length > 0) {
        setSelectedDecisionId(data[0].decision_id);
        loadDecisionDetails(data[0].decision_id);
      }
    } catch (err: any) {
      console.error('Failed to load decision ledger:', err);
      setError(err?.message || 'Failed to load decision ledger records from backend API.');
    } finally {
      setLoading(false);
    }
  };

  const loadDecisionDetails = async (id: string) => {
    setDetailLoading(true);
    try {
      const [detail, tl, to] = await Promise.all([
        api.getDecisionDetail(id),
        api.getDecisionTimeline(id),
        api.getDecisionTradeOffs(id),
      ]);
      setSelectedDecision(detail);
      setTimeline(tl);
      setTradeOffs(to);
    } catch (err) {
      console.error('Failed to load decision details:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleSelectDecision = (id: string) => {
    setSelectedDecisionId(id);
    loadDecisionDetails(id);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-slate-200 dark:border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white flex items-center gap-2.5">
              <FileCheck2 className="w-7 h-7 text-emerald-600 dark:text-emerald-400" />
              Procurement Decision Ledger
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border border-emerald-500/20">
              IMMUTABLE AUDIT LOG
            </span>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
            Deterministic explainability record for high-stakes sourcing awards, mathematical optimizations, and policy gates.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-md text-xs font-medium bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 shadow-sm">
            <Database className="w-3.5 h-3.5 text-blue-500 dark:text-blue-400" />
            Provenance: Verified System Records
          </span>
        </div>
      </div>

      {/* Grid: Master List & Detail View */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Decision Master List */}
        <div className="lg:col-span-4 space-y-3">
          <div className="flex items-center justify-between pb-2">
            <h2 className="text-sm font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
              Recorded Decisions ({decisions.length})
            </h2>
            <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">Append-Only</span>
          </div>

          {error ? (
            <div className="p-4 bg-rose-50 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-900/40 rounded-xl text-xs text-rose-700 dark:text-rose-300 space-y-2">
              <div className="font-semibold text-rose-800 dark:text-rose-200">Error loading decision ledger</div>
              <p>{error}</p>
              <button
                onClick={loadDecisions}
                className="px-3 py-1 bg-rose-600 hover:bg-rose-500 text-white rounded font-medium transition cursor-pointer"
              >
                Retry
              </button>
            </div>
          ) : loading ? (
            <div className="p-8 text-center text-slate-500 dark:text-slate-400 bg-white dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 rounded-xl shadow-sm">
              Loading decision ledger...
            </div>
          ) : decisions.length === 0 ? (
            <div className="p-8 text-center text-slate-500 dark:text-slate-400 bg-white dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 rounded-xl shadow-sm">
              No decisions recorded yet.
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[700px] overflow-y-auto pr-1">
              {decisions.map((dec) => {
                const isSelected = dec.decision_id === selectedDecisionId;
                return (
                  <div
                    key={dec.decision_id}
                    onClick={() => handleSelectDecision(dec.decision_id)}
                    className={`p-4 rounded-xl border transition cursor-pointer shadow-sm ${
                      isSelected
                        ? 'bg-emerald-50/70 dark:bg-slate-850 border-emerald-500 dark:border-emerald-500/80 ring-1 ring-emerald-500/20'
                        : 'bg-white dark:bg-slate-900/60 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-mono font-bold text-emerald-700 dark:text-emerald-400">
                        {dec.decision_id}
                      </span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                        {dec.final_decision}
                      </span>
                    </div>
                    <p className="text-sm font-semibold text-slate-900 dark:text-white mt-1.5 line-clamp-2">
                      {dec.recommendation}
                    </p>
                    <div className="mt-3 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                      <span className="flex items-center gap-1 font-medium text-slate-700 dark:text-slate-300">
                        <Scale className="w-3.5 h-3.5 text-slate-400" />
                        ₹{(dec.expected_financial_impact || 0).toLocaleString()}
                      </span>
                      <span className="flex items-center gap-1 font-mono text-[11px] text-slate-500">
                        <Clock className="w-3 h-3" />
                        {dec.created_at ? new Date(dec.created_at).toLocaleDateString() : 'Current'}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Column: Explainable Timeline & Trade-Off Matrix */}
        <div className="lg:col-span-8 space-y-6">
          {detailLoading ? (
            <div className="p-12 text-center text-slate-500 dark:text-slate-400 bg-white dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 rounded-xl shadow-sm">
              Retrieving mathematical trade-off proofs...
            </div>
          ) : selectedDecision ? (
            <>
              {/* Summary Banner */}
              <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 space-y-4 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <span className="text-xs font-mono font-bold text-emerald-700 dark:text-emerald-400 tracking-wider">
                      DECISION RECORD: {selectedDecision.decision_id}
                    </span>
                    <h2 className="text-xl font-bold text-slate-900 dark:text-white mt-0.5">
                      {selectedDecision.recommendation}
                    </h2>
                  </div>
                  <div className="text-right">
                    <div className="text-xs text-slate-500 dark:text-slate-400">Expected Commitment</div>
                    <div className="text-2xl font-black font-mono text-slate-900 dark:text-white">
                      ₹{(selectedDecision.expected_financial_impact || 0).toLocaleString()}
                    </div>
                  </div>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-3 border-t border-slate-200 dark:border-slate-800">
                  <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/60">
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase font-semibold">Policy Version</div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-slate-200 mt-0.5 flex items-center gap-1.5">
                      <ShieldCheck className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                      {selectedDecision.policy_version || 'v1.4'}
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/60">
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase font-semibold">Solver Engine</div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-slate-200 mt-0.5 flex items-center gap-1.5">
                      <Scale className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                      {selectedDecision.optimization_model || 'Optimization Engine'}
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/60">
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase font-semibold">Human Approval</div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-slate-200 mt-0.5 flex items-center gap-1.5">
                      {selectedDecision.human_approval_requirement ? (
                        <span className="text-amber-600 dark:text-amber-400 font-bold">Required</span>
                      ) : (
                        <span className="text-emerald-600 dark:text-emerald-400 font-bold">Autonomous</span>
                      )}
                    </div>
                  </div>
                  <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/60">
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase font-semibold">Trigger Mode</div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-slate-200 mt-0.5 truncate">
                      {selectedDecision.trigger}
                    </div>
                  </div>
                </div>
              </div>

              {/* Explainable Timeline: "Why did Reconcile make this decision?" */}
              <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 space-y-4 shadow-sm">
                <div className="flex items-center gap-2">
                  <HelpCircle className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                  <h3 className="text-base font-bold text-slate-900 dark:text-white">
                    Why did Reconcile make this decision?
                  </h3>
                </div>

                {timeline?.why_chosen_summary && (
                  <div className="p-3.5 rounded-xl bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-500/20 text-sm text-emerald-800 dark:text-emerald-300">
                    {timeline.why_chosen_summary}
                  </div>
                )}

                {/* Timeline Stepper */}
                <div className="space-y-4 pt-2">
                  {(timeline?.timeline_events || []).map((ev, idx) => (
                    <div key={idx} className="flex gap-4 items-start">
                      <div className="flex flex-col items-center">
                        <div className="w-7 h-7 rounded-full bg-emerald-100 dark:bg-emerald-500/20 border border-emerald-500 flex items-center justify-center text-xs font-bold text-emerald-700 dark:text-emerald-400">
                          {idx + 1}
                        </div>
                        {idx < (timeline?.timeline_events.length || 0) - 1 && (
                          <div className="w-0.5 h-10 bg-slate-200 dark:bg-slate-800 my-1" />
                        )}
                      </div>
                      <div className="flex-1 pb-2">
                        <div className="flex items-center justify-between">
                          <h4 className="text-sm font-bold text-slate-900 dark:text-white">{ev.title}</h4>
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-700">
                            {ev.stage}
                          </span>
                        </div>
                        <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">{ev.desc}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Trade-Off Matrix (Selected vs Rejected Candidates) */}
              {tradeOffs && (
                <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 space-y-4 shadow-sm">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Scale className="w-5 h-5 text-blue-600 dark:text-blue-400" />
                      <h3 className="text-base font-bold text-slate-900 dark:text-white">Candidate Trade-Off Matrix</h3>
                    </div>
                    <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">Deterministic Elimination Log</span>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 uppercase tracking-wider font-semibold">
                          <th className="py-2.5 px-3">Candidate Supplier</th>
                          <th className="py-2.5 px-3">Quoted Price</th>
                          <th className="py-2.5 px-3">MCDA Score</th>
                          <th className="py-2.5 px-3">Status</th>
                          <th className="py-2.5 px-3">Trade-Off Rationale</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800/60">
                        {/* Winning Candidate */}
                        {tradeOffs.selected_candidate && (
                          <tr className="bg-emerald-50/50 dark:bg-emerald-950/20">
                            <td className="py-3 px-3 font-semibold text-slate-900 dark:text-white flex items-center gap-1.5">
                              <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                              {tradeOffs.selected_candidate.name || 'Selected Primary'}
                            </td>
                            <td className="py-3 px-3 font-mono font-bold text-emerald-700 dark:text-emerald-400">
                              ₹{tradeOffs.selected_candidate.quoted_price || '—'}
                            </td>
                            <td className="py-3 px-3 font-mono text-slate-700 dark:text-slate-300">
                              {tradeOffs.selected_candidate.score ? (tradeOffs.selected_candidate.score * 100).toFixed(0) + '%' : '—'}
                            </td>
                            <td className="py-3 px-3">
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 dark:bg-emerald-500/20 text-emerald-700 dark:text-emerald-400 border border-emerald-300 dark:border-emerald-500/30">
                                SELECTED
                              </span>
                            </td>
                            <td className="py-3 px-3 text-slate-700 dark:text-slate-300">
                              Pareto-optimal balance of unit cost, lead time compliance, and zero switching disruption.
                            </td>
                          </tr>
                        )}

                        {/* Rejected Candidates */}
                        {(tradeOffs.rejected_candidates || []).map((rej, idx) => (
                          <tr key={idx} className="hover:bg-slate-50 dark:hover:bg-slate-800/30">
                            <td className="py-3 px-3 text-slate-700 dark:text-slate-300 flex items-center gap-1.5">
                              <XCircle className="w-4 h-4 text-rose-500" />
                              {rej.name || `Alternative ${idx + 1}`}
                            </td>
                            <td className="py-3 px-3 font-mono text-slate-600 dark:text-slate-400">
                              ₹{rej.quoted_price || '—'}
                            </td>
                            <td className="py-3 px-3 font-mono text-slate-600 dark:text-slate-400">
                              {rej.score ? (rej.score * 100).toFixed(0) + '%' : '—'}
                            </td>
                            <td className="py-3 px-3">
                              <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 dark:bg-rose-500/10 text-rose-700 dark:text-rose-400 border border-rose-300 dark:border-rose-500/20">
                                ELIMINATED
                              </span>
                            </td>
                            <td className="py-3 px-3 text-slate-600 dark:text-slate-400">
                              {rej.reason || 'Eliminated due to unfavorable total landed cost or lead-time risk.'}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          ) : (
            <div className="p-12 text-center text-slate-500 dark:text-slate-400 bg-white dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 rounded-xl shadow-sm">
              Select a decision from the ledger to inspect mathematical explainability proofs.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
