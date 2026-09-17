import React, { useState } from 'react';
import { api, Recommendation } from '../lib/api';

interface ApprovalActionsProps {
  recommendation: Recommendation;
  onUpdated: () => void;
}

export const ApprovalActions: React.FC<ApprovalActionsProps> = ({
  recommendation,
  onUpdated,
}) => {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const handleEvaluatePolicy = async () => {
    setLoading(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await api.evaluatePolicy(recommendation.id);
      if (res.auto_executed) {
        setSuccessMsg(`Auto-Approved & Executed via rule: ${res.policy_decision.rule_id}`);
      } else {
        setError(`Policy requires human approval: ${res.policy_decision.rule_description}`);
      }
      onUpdated();
    } catch (err: any) {
      setError(err.message || 'Policy evaluation failed');
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async () => {
    if (!window.confirm('Are you sure you want to approve this sourcing recommendation and generate draft POs in PostgreSQL?')) {
      return;
    }
    setLoading(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await api.approveRecommendation(recommendation.id, 'VP_PROCUREMENT');
      setSuccessMsg('Successfully approved recommendation. Draft purchase orders generated.');
      onUpdated();
    } catch (err: any) {
      setError(err.message || 'Approval failed');
    } finally {
      setLoading(false);
    }
  };

  const handleReject = async () => {
    const reason = window.prompt('Enter reason for rejection:', 'Budget / Operational reallocation canceled');
    if (reason === null) return;

    setLoading(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await api.rejectRecommendation(recommendation.id, 'VP_PROCUREMENT', reason);
      setSuccessMsg('Recommendation marked as rejected.');
      onUpdated();
    } catch (err: any) {
      setError(err.message || 'Rejection failed');
    } finally {
      setLoading(false);
    }
  };

  const isTerminal = ['approved', 'auto_approved', 'rejected', 'executed'].includes(recommendation.status);

  return (
    <div className="mt-4 pt-4 border-t border-slate-200 dark:border-slate-800">
      {error && (
        <div className="mb-3 p-2.5 rounded bg-rose-50 border border-rose-200 text-rose-800 dark:bg-rose-950/50 dark:border-rose-800 dark:text-rose-200 text-xs">
          ⚠️ {error}
        </div>
      )}
      {successMsg && (
        <div className="mb-3 p-2.5 rounded bg-emerald-50 border border-emerald-200 text-emerald-800 dark:bg-emerald-950/50 dark:border-emerald-800 dark:text-emerald-200 text-xs">
          ✅ {successMsg}
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs text-slate-500 dark:text-slate-400 font-medium">
          Status: <span className="font-semibold uppercase text-slate-800 dark:text-slate-200">{recommendation.status}</span>
        </div>

        {!isTerminal ? (
          <div className="flex items-center space-x-2">
            <button
              onClick={handleEvaluatePolicy}
              disabled={loading}
              className="px-3 py-1.5 text-xs font-semibold rounded bg-indigo-50 hover:bg-indigo-100 text-indigo-700 border border-indigo-200 dark:bg-indigo-950/60 dark:hover:bg-indigo-900 dark:text-indigo-300 dark:border-indigo-800 transition-colors disabled:opacity-50"
            >
              Check Policy Engine
            </button>
            <button
              onClick={handleReject}
              disabled={loading}
              className="px-3 py-1.5 text-xs font-semibold rounded bg-slate-100 hover:bg-rose-50 text-slate-700 hover:text-rose-700 border border-slate-200 hover:border-rose-200 dark:bg-slate-800 dark:hover:bg-rose-950/50 dark:text-slate-300 dark:hover:text-rose-300 dark:border-slate-700 transition-colors disabled:opacity-50"
            >
              Reject
            </button>
            <button
              onClick={handleApprove}
              disabled={loading}
              className="px-4 py-1.5 text-xs font-semibold rounded bg-emerald-600 hover:bg-emerald-700 text-white shadow-sm transition-colors disabled:opacity-50"
            >
              Approve & Draft PO
            </button>
          </div>
        ) : (
          <span className="text-xs font-semibold px-2.5 py-1 rounded bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400">
            Sign-off Completed
          </span>
        )}
      </div>
    </div>
  );
};

export default ApprovalActions;
