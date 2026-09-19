import React, { useState, useEffect } from 'react';
import {
  CheckCircle2,
  Calculator,
} from 'lucide-react';
import { api } from '../api/client';
import { RFQItem, QuotationDetail, OptimizationResult } from '../types';

interface RfqQuotesViewProps {
  initialRfqId?: string | null;
  onStartNegotiation: (quotationId: string, supplierName: string) => void;
  onEditQuote?: (quotationId: string) => void;
}

export const RfqQuotesView: React.FC<RfqQuotesViewProps> = ({
  initialRfqId,
  onStartNegotiation,
  onEditQuote,
}) => {
  const [rfqs, setRfqs] = useState<RFQItem[]>([]);
  const [selectedRfqId, setSelectedRfqId] = useState<string | null>(initialRfqId || null);
  const [quotes, setQuotes] = useState<QuotationDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [quotesLoading, setQuotesLoading] = useState(false);

  // Optimization State (OR-Tools MILP)
  const [optimization, setOptimization] = useState<OptimizationResult | null>(null);
  const [optimizing, setOptimizing] = useState(false);

  // Award State
  const [awarding, setAwarding] = useState(false);
  const [awardSuccess, setAwardSuccess] = useState<string | null>(null);

  useEffect(() => {
    loadRfqs();
  }, []);

  const loadRfqs = async () => {
    try {
      setLoading(true);
      const data = await api.getRfqs();
      setRfqs(data);
      if (data.length > 0 && !selectedRfqId) {
        setSelectedRfqId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load RFQs:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedRfqId) {
      loadQuotes(selectedRfqId);
    }
  }, [selectedRfqId]);

  const loadQuotes = async (rfqId: string) => {
    try {
      setQuotesLoading(true);
      setOptimization(null);
      setAwardSuccess(null);
      const res = await api.getRfqQuotes(rfqId);
      setQuotes(res.quotes);
    } catch (err) {
      console.error('Failed to load quotations:', err);
    } finally {
      setQuotesLoading(false);
    }
  };

  const handleRunOptimization = async () => {
    if (!selectedRfqId) return;
    try {
      setOptimizing(true);
      const result = await api.optimizeRfq(selectedRfqId);
      setOptimization(result);
    } catch (err: any) {
      alert(`Optimization failed: ${err.message}`);
    } finally {
      setOptimizing(false);
    }
  };

  const handleAward = async (supplierProfileId: string, supplierName: string) => {
    if (!selectedRfqId) return;
    const confirm = window.confirm(`Award RFQ to ${supplierName} and generate Enterprise Purchase Order?`);
    if (!confirm) return;

    try {
      setAwarding(true);
      const res = await api.awardRfq(selectedRfqId, supplierProfileId, `Awarded based on optimal quotation`);
      setAwardSuccess(`Purchase Order #${res.purchase_order_number} generated! Status: ${res.approval_status}`);
      loadRfqs();
    } catch (err: any) {
      alert(`Award failed: ${err.message}`);
    } finally {
      setAwarding(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-indigo-950 p-6 rounded-2xl border border-slate-700/60 shadow-xl text-white">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                RFQ & Quotation Hub
              </span>
              <span className="text-xs text-slate-400 font-mono">Agent-Normalized Quote Matrix</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight">Quotations & Sourcing Optimization</h1>
            <p className="text-slate-300 text-sm mt-1 max-w-2xl">
              Inspect normalized quotations generated autonomously by authorized Seller Agents. Run deterministic
              constrained optimization to calculate the cost-optimal multi-supplier allocation under capacity constraints.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={handleRunOptimization}
              disabled={optimizing || quotes.length === 0}
              className="px-4 py-2.5 bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-400 hover:to-teal-500 text-white font-semibold rounded-xl text-sm shadow-lg shadow-emerald-500/25 transition-all flex items-center gap-2 cursor-pointer disabled:opacity-50"
            >
              <Calculator className={`w-4 h-4 ${optimizing ? 'animate-spin' : ''}`} />
              {optimizing ? 'Calculating Allocation...' : 'Compare & Optimize'}
            </button>
          </div>
        </div>
      </div>

      {awardSuccess && (
        <div className="p-4 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-700 dark:text-emerald-300 flex items-center gap-3 text-sm font-semibold">
          <CheckCircle2 className="w-5 h-5 text-emerald-500 shrink-0" />
          <span>{awardSuccess}</span>
        </div>
      )}

      {/* Main Grid: RFQ List + Quotation Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: RFQ Broadcasts List */}
        <div className="lg:col-span-4 space-y-3">
          <div className="flex items-center justify-between px-1">
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Active RFQ Broadcasts
            </h2>
            <span className="text-xs font-mono text-cyan-600 dark:text-cyan-400">{rfqs.length} Broadcasts</span>
          </div>

          {loading ? (
            <div className="p-8 text-center text-slate-500 animate-pulse font-mono text-sm">
              Loading RFQ records...
            </div>
          ) : rfqs.length === 0 ? (
            <div className="p-8 text-center text-slate-500 border border-dashed rounded-xl text-sm">
              No RFQs found. Request quotations from Component Intelligence.
            </div>
          ) : (
            rfqs.map((rfq) => {
              const isSelected = rfq.id === selectedRfqId;

              return (
                <div
                  key={rfq.id}
                  onClick={() => setSelectedRfqId(rfq.id)}
                  className={`p-4 rounded-xl border transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-white dark:bg-slate-800/90 border-indigo-500 shadow-md shadow-indigo-500/10 ring-1 ring-indigo-500'
                      : 'bg-white/60 dark:bg-slate-900/60 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
                        {rfq.rfq_number}
                      </span>
                      <h3 className="font-semibold text-sm text-slate-900 dark:text-slate-100 mt-1">
                        {rfq.component_name || 'Component RFQ'}
                      </h3>
                    </div>
                    <span
                      className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                        rfq.status === 'awarded'
                          ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30'
                          : rfq.status === 'responded'
                          ? 'bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30'
                          : 'bg-slate-100 dark:bg-slate-800 text-slate-500'
                      }`}
                    >
                      {rfq.status}
                    </span>
                  </div>

                  <div className="mt-3 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                    <div>
                      Qty: <span className="font-bold text-slate-800 dark:text-slate-200">{rfq.target_quantity.toLocaleString()}</span> units
                    </div>
                    <div className="font-mono text-[11px] text-indigo-600 dark:text-indigo-400">
                      {rfq.quotations_count || 0} Quotes Received
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Right Column: Quotes Matrix & Optimization Breakdown */}
        <div className="lg:col-span-8 space-y-6">
          {quotesLoading ? (
            <div className="h-64 flex items-center justify-center text-slate-500 font-mono text-sm animate-pulse">
              Normalizing seller agent quotes...
            </div>
          ) : quotes.length > 0 ? (
            <>
              {/* Optimization Results Card (if computed) */}
              {optimization && (
                <div className="p-5 rounded-2xl bg-gradient-to-tr from-emerald-950/30 via-slate-900 to-teal-950/20 border border-emerald-500/40 shadow-xl space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className="w-8 h-8 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
                        <Calculator className="w-4 h-4" />
                      </div>
                      <div>
                        <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                          Optimal Multi-Supplier Allocation
                        </h3>
                        <p className="text-xs text-slate-400 font-mono">
                          Status: <span className="text-emerald-400 font-bold uppercase">{optimization.optimization_status}</span>
                        </p>
                      </div>
                    </div>

                    <div className="text-right">
                      <div className="text-xs text-slate-400">Projected Sourcing Savings</div>
                      <div className="text-lg font-mono font-bold text-emerald-400">
                        ₹{optimization.expected_savings.toLocaleString()}
                      </div>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
                      <span className="text-slate-400 text-[11px]">Total Optimized Cost</span>
                      <div className="text-base font-bold font-mono text-white mt-0.5">
                        ₹{optimization.total_cost.toLocaleString()}
                      </div>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
                      <span className="text-slate-400 text-[11px]">Baseline Benchmark</span>
                      <div className="text-base font-bold font-mono text-slate-300 mt-0.5">
                        ₹{optimization.baseline_cost.toLocaleString()}
                      </div>
                    </div>
                    <div className="p-3 rounded-lg bg-slate-900/80 border border-slate-800">
                      <span className="text-slate-400 text-[11px]">Supplier Distribution</span>
                      <div className="text-base font-bold text-cyan-400 mt-0.5">
                        {optimization.allocations.length} Active Supplier{optimization.allocations.length > 1 ? 's' : ''}
                      </div>
                    </div>
                  </div>

                  {/* Allocation Table */}
                  <div className="border border-slate-800 rounded-xl overflow-hidden text-xs">
                    <table className="w-full text-left">
                      <thead className="bg-slate-800/80 text-slate-400 uppercase font-mono text-[10px]">
                        <tr>
                          <th className="py-2 px-3">Allocated Supplier</th>
                          <th className="py-2 px-3">Units Awarded</th>
                          <th className="py-2 px-3">Unit Price</th>
                          <th className="py-2 px-3">Share %</th>
                          <th className="py-2 px-3 text-right">Subtotal</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {optimization.allocations.map((alloc) => (
                          <tr key={alloc.supplier_id} className="bg-slate-900/40">
                            <td className="py-2.5 px-3 font-semibold text-white">{alloc.supplier_name}</td>
                            <td className="py-2.5 px-3 font-mono">{alloc.allocated_units.toLocaleString()}</td>
                            <td className="py-2.5 px-3 font-mono">₹{alloc.unit_price}</td>
                            <td className="py-2.5 px-3 font-mono text-emerald-400">{alloc.allocation_percentage}%</td>
                            <td className="py-2.5 px-3 text-right font-mono font-bold text-white">
                              ₹{alloc.subtotal_cost.toLocaleString()}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Quotation Matrix Table */}
              <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                      Normalized Quotation Comparison
                    </h3>
                    <p className="text-xs text-slate-500">
                      Standardized commercial terms generated by Seller Agents
                    </p>
                  </div>
                  <span className="text-xs font-mono text-cyan-600 dark:text-cyan-400">
                    {quotes.length} Quotes Normalized
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 uppercase font-mono text-[10px]">
                        <th className="py-2.5 px-3">Supplier</th>
                        <th className="py-2.5 px-3">Unit Price</th>
                        <th className="py-2.5 px-3">Logistics</th>
                        <th className="py-2.5 px-3">Landed Cost</th>
                        <th className="py-2.5 px-3">Available</th>
                        <th className="py-2.5 px-3">Lead Time</th>
                        <th className="py-2.5 px-3">Terms</th>
                        <th className="py-2.5 px-3 text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                      {quotes.map((q) => (
                        <tr key={q.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
                          <td className="py-3 px-3">
                            <div className="font-semibold text-slate-900 dark:text-white">{q.seller_name}</div>
                            <div className="text-[10px] font-mono text-slate-500">{q.quote_number}</div>
                          </td>
                          <td className="py-3 px-3 font-mono font-bold text-slate-900 dark:text-white">
                            ₹{(q.unit_price || 0).toFixed(2)}
                          </td>
                          <td className="py-3 px-3 font-mono text-slate-500">₹{q.logistics_cost || 0}</td>
                          <td className="py-3 px-3 font-mono font-bold text-cyan-600 dark:text-cyan-400">
                            ₹{(q.landed_unit_cost ?? (q.unit_price + (q.logistics_cost || 0))).toFixed(2)}
                          </td>
                          <td className="py-3 px-3 font-mono">{(q.available_quantity || 0).toLocaleString()}</td>
                          <td className="py-3 px-3 font-mono">{q.lead_time_days || 7} days</td>
                          <td className="py-3 px-3 text-slate-500">{q.payment_terms || 'Net 30'}</td>
                          <td className="py-3 px-3 text-right space-x-1.5 whitespace-nowrap">
                            {onEditQuote && (
                              <button
                                onClick={() => onEditQuote(q.id)}
                                title="Edit quote terms, configure volume tiers, or review version history"
                                className="px-2 py-1 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 text-[11px] font-semibold border border-slate-300 dark:border-slate-700 transition-colors cursor-pointer"
                              >
                                ✏️ Version
                              </button>
                            )}
                            <button
                              onClick={() => onStartNegotiation(q.id, q.seller_name)}
                              className="px-2.5 py-1 rounded bg-indigo-50 dark:bg-indigo-950 text-indigo-600 dark:text-indigo-400 hover:bg-indigo-100 text-[11px] font-semibold transition-colors cursor-pointer"
                            >
                              Negotiate
                            </button>
                            <button
                              onClick={() => handleAward(q.supplier_profile_id, q.seller_name)}
                              disabled={awarding}
                              className="px-2.5 py-1 rounded bg-emerald-500 text-white hover:bg-emerald-600 text-[11px] font-semibold transition-colors cursor-pointer disabled:opacity-50"
                            >
                              Award
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : (
            <div className="p-12 text-center text-slate-500 border border-dashed rounded-xl">
              Select an active RFQ to inspect responding quotations.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
