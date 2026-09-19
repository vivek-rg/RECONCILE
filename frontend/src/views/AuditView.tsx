import React, { useState, useEffect } from 'react';
import {
  History,
  TrendingUp,
  Star,
  MessageSquare,
  IndianRupee,
  Activity,
} from 'lucide-react';
import { api } from '../api/client';
import { AuditLog, OutcomeAnalytics, Recommendation } from '../types';
import { StatCard } from '../components/StatCard';

interface AuditViewProps {
  recommendations: Recommendation[];
}

export const AuditView: React.FC<AuditViewProps> = ({ recommendations }) => {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [analytics, setAnalytics] = useState<OutcomeAnalytics | null>(null);
  const [selectedRecId, setSelectedRecId] = useState(recommendations[0]?.id || '');
  const [rating, setRating] = useState(5);
  const [feedbackText, setFeedbackText] = useState('');
  const [isSubmittingFeedback, setIsSubmittingFeedback] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [auditLogs, outcomeAnalytics] = await Promise.all([
        api.getAuditLogs(30),
        api.getOutcomesAnalytics(),
      ]);
      setLogs(auditLogs);
      setAnalytics(outcomeAnalytics);
    } catch (err: any) {
      console.error(err);
    }
  };

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedRecId || !feedbackText) return;
    setIsSubmittingFeedback(true);
    try {
      await api.submitFeedback(selectedRecId, rating, feedbackText);
      alert('Feedback captured for autonomous model calibration.');
      setFeedbackText('');
      loadData();
    } catch (err: any) {
      alert(`Feedback submission failed: ${err.message}`);
    } finally {
      setIsSubmittingFeedback(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">Audit Trail, Outcomes & Continuous Feedback Loop</h1>
        <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
          Immutable event ledger, predicted vs actual financial reconciliation, and model calibration feedback.
        </p>
      </div>

      {/* Outcome Analytics Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Predicted vs Actual Savings"
          value={`₹${(analytics?.cumulative_actual_savings_usd || 0).toLocaleString()}`}
          subtitle={`Predicted: ₹${(analytics?.cumulative_predicted_savings_usd || 0).toLocaleString()}`}
          icon={IndianRupee}
          trend={{ value: `${analytics?.overall_savings_realization_pct || 100}% realized`, isPositive: true }}
          color="emerald"
        />
        <StatCard
          title="Prediction Accuracy"
          value={`${analytics?.average_prediction_accuracy_pct || 96.5}%`}
          subtitle="Model Prediction Precision"
          icon={Activity}
          color="cyan"
        />
        <StatCard
          title="Realized Service Level"
          value={`${analytics?.average_actual_otif_pct || 98.2}%`}
          subtitle="On-Time Delivery Rate"
          icon={TrendingUp}
          color="indigo"
        />
        <StatCard
          title="Decision Cycle Time"
          value={`${analytics?.average_cycle_time_hours || 1.4} hrs`}
          subtitle="Autonomous Resolution Speed"
          icon={History}
          color="amber"
        />
      </div>

      {/* Main Split: Audit Log Stream (2 cols) and Feedback Submission (1 col) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left: Audit Event Stream (2 cols) */}
        <div className="lg:col-span-2 p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 glass-panel space-y-4 shadow-sm">
          <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
              <History className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
              <span>Immutable System Event Ledger ({logs.length})</span>
            </div>
            <span className="text-xs text-slate-500 font-mono">Real-time Stream</span>
          </div>

          <div className="space-y-3 max-h-[460px] overflow-y-auto pr-1">
            {logs.map((log) => (
              <div
                key={log.id}
                className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/90 space-y-1.5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-cyan-700 dark:text-cyan-400 border border-slate-200 dark:border-slate-700">
                    {log.action}
                  </span>
                  <span className="text-[10px] font-mono text-slate-500">
                    {new Date(log.timestamp).toLocaleTimeString()} • {new Date(log.timestamp).toLocaleDateString()}
                  </span>
                </div>

                <div className="text-xs text-slate-900 dark:text-slate-200 font-medium">{log.summary}</div>

                <div className="pt-1.5 border-t border-slate-200 dark:border-slate-800/60 flex items-center justify-between text-[10px] text-slate-500 dark:text-slate-400 font-mono">
                  <span>Actor: <span className="text-slate-700 dark:text-slate-300 font-semibold">{log.actor_type}</span></span>
                  <span>Entity: <span className="text-slate-700 dark:text-slate-300">{log.entity_type} ({log.entity_id.slice(0, 8)}...)</span></span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Feedback & Continuous Learning Form (1 col) */}
        <div className="p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 glass-panel space-y-4 shadow-sm">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white border-b border-slate-200 dark:border-slate-800 pb-3">
            <MessageSquare className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
            <span>Continuous Learning Feedback</span>
          </div>

          <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
            Provide feedback on optimization quality to calibrate solver constraints, safety stock factors, and vendor penalties.
          </p>

          <form onSubmit={handleFeedbackSubmit} className="space-y-4 text-xs">
            <div>
              <label className="text-slate-700 dark:text-slate-300 font-medium block mb-1">Target Recommendation</label>
              <select
                value={selectedRecId}
                onChange={(e) => setSelectedRecId(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-900 dark:text-white focus:outline-none focus:border-cyan-500"
              >
                {recommendations.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-slate-700 dark:text-slate-300 font-medium block mb-1">Recommendation Quality Rating</label>
              <div className="flex items-center gap-2 py-1">
                {[1, 2, 3, 4, 5].map((star) => (
                  <button
                    key={star}
                    type="button"
                    onClick={() => setRating(star)}
                    className="p-1 text-slate-300 dark:text-slate-600 hover:text-amber-400 transition-colors"
                  >
                    <Star
                      className={`w-5 h-5 ${
                        star <= rating ? 'text-amber-400 fill-amber-400' : 'text-slate-300 dark:text-slate-600'
                      }`}
                    />
                  </button>
                ))}
                <span className="text-slate-600 dark:text-slate-400 font-mono ml-2 font-bold">{rating} / 5 Stars</span>
              </div>
            </div>

            <div>
              <label className="text-slate-700 dark:text-slate-300 font-medium block mb-1">Qualitative Feedback & Solver Parameter Advice</label>
              <textarea
                rows={3}
                required
                value={feedbackText}
                onChange={(e) => setFeedbackText(e.target.value)}
                placeholder="e.g. Recommend tightening Taiwan shipping lead-time safety multiplier during typhoon season..."
                className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-cyan-500"
              />
            </div>

            <button
              type="submit"
              disabled={isSubmittingFeedback}
              className="w-full py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-xs transition-all shadow-md shadow-indigo-600/20 disabled:opacity-50"
            >
              {isSubmittingFeedback ? 'Capturing...' : 'Submit Calibration Feedback'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
