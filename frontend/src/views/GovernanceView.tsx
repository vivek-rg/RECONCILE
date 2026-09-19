import React, { useState } from 'react';
import {
  ShieldCheck,
  AlertTriangle,
  Check,
  X,
  FileCheck,
} from 'lucide-react';
import { api } from '../api/client';
import { Policy, Recommendation } from '../types';

interface GovernanceViewProps {
  policies: Policy[];
  pendingRecommendations: Recommendation[];
  onRefresh: () => void;
}

export const GovernanceView: React.FC<GovernanceViewProps> = ({
  policies,
  pendingRecommendations,
  onRefresh,
}) => {
  const [selectedRec, setSelectedRec] = useState<Recommendation | null>(
    pendingRecommendations.length > 0 ? pendingRecommendations[0] : null
  );
  const [reviewerName, setReviewerName] = useState('Chief Supply Chain Officer');
  const [approvalComments, setApprovalComments] = useState('Approved under quarterly resilience review.');
  const [overridePolicyCode, setOverridePolicyCode] = useState('POL-SPEND-LIMIT');
  const [overrideJustification, setOverrideJustification] = useState('Executive exception granted for strategic mitigation.');
  const [enableOverride, setEnableOverride] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);

  const handleApprove = async () => {
    if (!selectedRec) return;
    setIsProcessing(true);
    try {
      const overrides = enableOverride
        ? [{ policy_code: overridePolicyCode, justification: overrideJustification }]
        : [];
      await api.approveRecommendation(selectedRec.id, reviewerName, approvalComments, overrides);
      alert(`Recommendation '${selectedRec.title}' approved successfully.`);
      onRefresh();
    } catch (err: any) {
      alert(`Approval error: ${err.message}`);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReject = async () => {
    if (!selectedRec) return;
    const reason = prompt('Please enter the mandatory rejection reason:');
    if (!reason) return;
    setIsProcessing(true);
    try {
      await api.rejectRecommendation(selectedRec.id, reviewerName, reason);
      alert(`Recommendation rejected.`);
      onRefresh();
    } catch (err: any) {
      alert(`Rejection error: ${err.message}`);
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">Corporate Governance & Human-in-the-Loop Approvals</h1>
        <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
          Enterprise guardrails, single-sourcing bans, spend thresholds, and executive policy overrides.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left: Pending Approval Queue (1 col) */}
        <div className="lg:sticky lg:top-0 space-y-3">
          <div className="flex items-center justify-between px-1">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-amber-600 dark:text-amber-400">
              <AlertTriangle className="w-4 h-4" />
              <span>Pending Approvals ({pendingRecommendations.length})</span>
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Scrollable</span>
          </div>

          <div className="max-h-[calc(100vh-220px)] overflow-y-auto space-y-2.5 pr-1.5 focus:outline-none">
            {pendingRecommendations.length === 0 ? (
              <div className="p-8 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center text-xs text-slate-500 shadow-sm">
                All recommendations are approved or auto-executed.
              </div>
            ) : (
              pendingRecommendations.map((rec) => {
                const isSelected = selectedRec?.id === rec.id;
                return (
                  <div
                    key={rec.id}
                    onClick={() => setSelectedRec(rec)}
                    className={`p-4 rounded-xl border cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-amber-50/70 dark:bg-slate-850 border-amber-500 shadow-md shadow-amber-500/10'
                        : 'bg-white dark:bg-slate-900/70 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 glass-panel shadow-sm'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-cyan-700 dark:text-cyan-400 border border-slate-200 dark:border-slate-700 font-bold">
                        {rec.scenario}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-700 dark:text-amber-400 border border-amber-500/30 font-semibold">
                        REQUIRES SIGN-OFF
                      </span>
                    </div>

                    <h4 className="text-xs font-bold text-slate-900 dark:text-white mt-2 line-clamp-1">
                      {rec.title}
                    </h4>

                    <div className="mt-2.5 flex items-center justify-between text-xs font-mono">
                      <span className="text-emerald-600 dark:text-emerald-400 font-semibold">
                        +₹{rec.estimated_savings.toLocaleString()}
                      </span>
                      <span className="text-slate-500 dark:text-slate-400">
                        {rec.risk_score_delta.toFixed(1)} pts risk
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Middle: Approval Sign-Off Modal (1 col) */}
        <div className="p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 glass-panel flex flex-col justify-between space-y-4 shadow-sm">
          <div>
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white border-b border-slate-200 dark:border-slate-800 pb-3">
              <FileCheck className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
              <span>Executive Sign-Off Action</span>
            </div>

            {selectedRec ? (
              <div className="mt-4 space-y-4 text-xs">
                <div>
                  <label className="text-slate-600 dark:text-slate-400 font-medium block mb-1">Target Recommendation</label>
                  <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white font-medium">
                    {selectedRec.title}
                  </div>
                </div>

                <div>
                  <label className="text-slate-600 dark:text-slate-400 font-medium block mb-1">Reviewer Identity</label>
                  <input
                    type="text"
                    value={reviewerName}
                    onChange={(e) => setReviewerName(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:border-cyan-500"
                  />
                </div>

                <div>
                  <label className="text-slate-600 dark:text-slate-400 font-medium block mb-1">Approval Comments</label>
                  <textarea
                    rows={2}
                    value={approvalComments}
                    onChange={(e) => setApprovalComments(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:border-cyan-500"
                  />
                </div>

                {/* Policy Overrides Section */}
                <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-800 dark:text-slate-200">Grant Policy Override</span>
                    <input
                      type="checkbox"
                      checked={enableOverride}
                      onChange={(e) => setEnableOverride(e.target.checked)}
                      className="accent-amber-500 w-4 h-4 rounded cursor-pointer"
                    />
                  </div>

                  {enableOverride && (
                    <div className="space-y-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                      <div>
                        <label className="text-slate-600 dark:text-slate-400 text-[11px] block">Policy Rule</label>
                        <select
                          value={overridePolicyCode}
                          onChange={(e) => setOverridePolicyCode(e.target.value)}
                          className="w-full px-2 py-1.5 rounded bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-900 dark:text-white text-xs"
                        >
                          {policies.map((p) => (
                            <option key={p.id} value={p.code}>
                              {p.code} - {p.name}
                            </option>
                          ))}
                        </select>
                      </div>
                      <div>
                        <label className="text-slate-600 dark:text-slate-400 text-[11px] block">Business Justification</label>
                        <input
                          type="text"
                          value={overrideJustification}
                          onChange={(e) => setOverrideJustification(e.target.value)}
                          className="w-full px-2 py-1.5 rounded bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-900 dark:text-white text-xs"
                        />
                      </div>
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div className="text-center py-8 text-slate-500 text-xs">
                Select a recommendation to sign off or reject.
              </div>
            )}
          </div>

          {selectedRec && (
            <div className="flex items-center gap-3 pt-4 border-t border-slate-200 dark:border-slate-800">
              <button
                onClick={handleReject}
                disabled={isProcessing}
                className="flex-1 py-2.5 rounded-lg bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/40 text-rose-600 dark:text-rose-400 font-bold text-xs flex items-center justify-center gap-1.5 transition-all shadow-sm"
              >
                <X className="w-3.5 h-3.5" />
                <span>Reject</span>
              </button>
              <button
                onClick={handleApprove}
                disabled={isProcessing}
                className="flex-1 py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs flex items-center justify-center gap-1.5 transition-all shadow-md shadow-emerald-500/20"
              >
                <Check className="w-3.5 h-3.5" />
                <span>Approve & Sign</span>
              </button>
            </div>
          )}
        </div>

        {/* Right: Active Policies Master List (1 col) */}
        <div className="p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 glass-panel space-y-4 shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
              <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
              <span>Active Governance Rules ({policies.length})</span>
            </div>
          </div>

          <div className="space-y-3 max-h-[480px] overflow-y-auto pr-1">
            {policies.map((p) => (
              <div
                key={p.id}
                className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800 space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold text-cyan-700 dark:text-cyan-400">
                    {p.code}
                  </span>
                  <span
                    className={`text-[10px] px-2 py-0.5 rounded font-bold font-mono ${
                      p.enforcement_level === 'MANDATORY'
                        ? 'bg-rose-500/15 text-rose-700 dark:text-rose-400 border border-rose-500/30'
                        : 'bg-amber-500/15 text-amber-700 dark:text-amber-400 border border-amber-500/30'
                    }`}
                  >
                    {p.enforcement_level}
                  </span>
                </div>

                <div className="text-xs font-bold text-slate-900 dark:text-white">{p.name}</div>
                <div className="text-[11px] text-slate-600 dark:text-slate-400 leading-tight">{p.description}</div>

                <div className="pt-2 border-t border-slate-200 dark:border-slate-800/80 flex items-center justify-between text-[11px] font-mono text-slate-700 dark:text-slate-300">
                  <span>Threshold:</span>
                  <span className="font-bold text-slate-900 dark:text-white">
                    {p.threshold_unit === 'USD' || p.threshold_unit === 'INR' ? `₹${p.threshold_value.toLocaleString()}` : `${p.threshold_value} ${p.threshold_unit}`}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
