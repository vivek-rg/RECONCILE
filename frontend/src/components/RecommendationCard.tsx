import React from 'react';
import { Recommendation } from '../lib/api';
import { DataProvenanceBadge } from './DataProvenanceBadge';
import { ApprovalActions } from './ApprovalActions';

interface RecommendationCardProps {
  recommendation: Recommendation;
  onUpdated: () => void;
}

export const RecommendationCard: React.FC<RecommendationCardProps> = ({
  recommendation,
  onUpdated,
}) => {
  const { action_json, score_breakdown_json, explanation_text, expected_savings } = recommendation;
  const allocations = action_json?.allocations || [];
  const isNoAction = action_json?.is_no_action || false;
  const rfqs = recommendation.rfq_messages || [];

  return (
    <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6 hover:shadow-md transition-shadow">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4 pb-4 border-b border-slate-100 dark:border-slate-800">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-xs font-mono font-bold text-slate-500 uppercase">
              REC-{recommendation.id.slice(0, 8)}
            </span>
            <span className="text-xs px-2 py-0.5 rounded-full font-medium bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
              Event: {recommendation.disruption_event_id.slice(0, 8)}
            </span>
            <DataProvenanceBadge provenance="synthetic" />
          </div>
          <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100 mt-1">
            {isNoAction
              ? 'No Action Recommended (Switching Cost Exceeds Savings)'
              : `Constrained Sourcing Plan (${allocations.length} Backup Allocation${allocations.length > 1 ? 's' : ''})`}
          </h3>
        </div>

        <div className="text-right">
          <div className="text-xs text-slate-500 dark:text-slate-400">Projected Net Savings</div>
          <div className={`text-lg font-bold font-mono ${expected_savings > 0 ? 'text-emerald-600 dark:text-emerald-400' : 'text-slate-600 dark:text-slate-400'}`}>
            {expected_savings > 0 ? `+$${expected_savings.toLocaleString('en-US', { minimumFractionDigits: 2 })}` : '$0.00'}
          </div>
        </div>
      </div>

      {/* 1. Grounded LLM Explanation */}
      <div className="mb-5 p-3.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
        <div className="flex items-center space-x-1.5 text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
          <span>💬</span>
          <span>Reasoning Agent Justification (Grounded)</span>
        </div>
        <p className="text-xs leading-relaxed text-slate-600 dark:text-slate-300 italic">
          "{explanation_text || 'No explanation generated.'}"
        </p>
      </div>

      {/* 2. Deterministic Allocation Details */}
      {!isNoAction && allocations.length > 0 && (
        <div className="mb-5">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
            Optimal OR-Tools Allocation Breakdown
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 dark:bg-slate-800/40 text-slate-500 font-semibold border-y border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="py-2 px-3">PO Reference</th>
                  <th className="py-2 px-3">Backup Supplier</th>
                  <th className="py-2 px-3 text-right">Allocated Qty</th>
                  <th className="py-2 px-3 text-right">Unit Price</th>
                  <th className="py-2 px-3 text-right">Lead Time</th>
                  <th className="py-2 px-3 text-right">Subtotal</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
                {allocations.map((alloc, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                    <td className="py-2 px-3 text-slate-700 dark:text-slate-300">{alloc.purchase_order_id.slice(0, 8)}</td>
                    <td className="py-2 px-3 font-sans font-medium text-slate-900 dark:text-slate-100">
                      {alloc.supplier_name}
                      <span className="block text-[10px] text-slate-500">{alloc.location}</span>
                    </td>
                    <td className="py-2 px-3 text-right text-slate-700 dark:text-slate-300">{alloc.allocated_quantity.toLocaleString()}</td>
                    <td className="py-2 px-3 text-right text-slate-700 dark:text-slate-300">${alloc.unit_price.toFixed(2)}</td>
                    <td className="py-2 px-3 text-right text-slate-700 dark:text-slate-300">{alloc.lead_time_days}d</td>
                    <td className="py-2 px-3 text-right font-semibold text-slate-900 dark:text-slate-100">
                      ${alloc.subtotal_cost.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 3. Deterministic MCDA Score Breakdown Matrix */}
      {score_breakdown_json && Object.keys(score_breakdown_json).length > 0 && (
        <div className="mb-5">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
            Deterministic MCDA Scoring Matrix (0–100 Scale)
          </h4>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {Object.entries(score_breakdown_json).map(([suppId, scores]) => (
              <div
                key={suppId}
                className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 text-xs"
              >
                <div className="font-semibold text-slate-900 dark:text-slate-100 truncate mb-1">
                  {scores.supplier_name}
                </div>
                <div className="flex items-center justify-between text-[11px] mb-1">
                  <span className="text-slate-500">Composite Score:</span>
                  <span className="font-bold text-indigo-600 dark:text-indigo-400 font-mono">
                    {scores.composite_score.toFixed(1)}/100
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-x-2 gap-y-0.5 text-[10px] text-slate-500 font-mono">
                  <div>Price Score: {scores.price_score?.toFixed(0)}</div>
                  <div>Lead Time: {scores.lead_time_score?.toFixed(0)}</div>
                  <div>Reliability: {scores.reliability_score ? (scores.reliability_score * 100).toFixed(0) : '-'}%</div>
                  <div>Distance: {scores.distance_km ? `${scores.distance_km}km` : '-'}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 4. RFQ / Vendor Reply Status */}
      {rfqs.length > 0 && (
        <div className="mb-4">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
            RFQ & Messaging Status
          </h4>
          <div className="space-y-1.5">
            {rfqs.map((rfq) => (
              <div
                key={rfq.id}
                className="flex items-center justify-between p-2 rounded bg-slate-50 dark:bg-slate-800/30 border border-slate-200 dark:border-slate-800 text-xs font-mono"
              >
                <div className="flex items-center space-x-2">
                  <span className="uppercase text-[10px] px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-700 text-slate-700 dark:text-slate-300">
                    {rfq.channel}
                  </span>
                  <span className="text-slate-700 dark:text-slate-300 truncate max-w-xs">
                    {rfq.message_text}
                  </span>
                </div>
                <div className="flex items-center space-x-2">
                  {rfq.reply_text ? (
                    <span className="text-emerald-600 dark:text-emerald-400 font-semibold">
                      Reply: ${rfq.reply_parsed_json?.price_per_unit || '-'}/unit
                    </span>
                  ) : (
                    <span className="text-amber-600 dark:text-amber-400">Awaiting Reply</span>
                  )}
                  <DataProvenanceBadge provenance={rfq.data_provenance} />
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 5. Approval Actions */}
      <ApprovalActions recommendation={recommendation} onUpdated={onUpdated} />
    </div>
  );
};

export default RecommendationCard;
