import React, { useState, useEffect } from 'react';
import {
  Layers,
  Send,
  Sparkles,
  CheckCircle2,
} from 'lucide-react';
import { api } from '../api/client';
import { ComponentBOMItem, ComponentDetail } from '../types';

interface ComponentIntelligenceViewProps {
  onOpenRfq: (componentId: string, componentName: string, targetQty: number) => void;
}

export const ComponentIntelligenceView: React.FC<ComponentIntelligenceViewProps> = ({ onOpenRfq }) => {
  const [components, setComponents] = useState<ComponentBOMItem[]>([]);
  const [selectedCompId, setSelectedCompId] = useState<string | null>(null);
  const [componentDetail, setComponentDetail] = useState<ComponentDetail | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [detailLoading, setDetailLoading] = useState<boolean>(false);
  const [aiExplanation, setAiExplanation] = useState<string | null>(null);
  const [explaining, setExplaining] = useState<boolean>(false);

  // Broadcast RFQ Modal State
  const [rfqModalOpen, setRfqModalOpen] = useState(false);
  const [rfqTargetQty, setRfqTargetQty] = useState(100000);
  const [rfqDeliveryDays, setRfqDeliveryDays] = useState(30);
  const [rfqNotes, setRfqNotes] = useState('Standard production batch requirements (RoHS & ISO compliant)');
  const [rfqBroadcasting, setRfqBroadcasting] = useState(false);

  useEffect(() => {
    loadComponents();
  }, []);

  const loadComponents = async () => {
    try {
      setLoading(true);
      const data = await api.getComponents();
      setComponents(data);
      if (data.length > 0 && !selectedCompId) {
        setSelectedCompId(data[0].id);
      }
    } catch (err) {
      console.error('Failed to load BOM components:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (selectedCompId) {
      loadDetail(selectedCompId);
    }
  }, [selectedCompId]);

  const loadDetail = async (id: string) => {
    try {
      setDetailLoading(true);
      setAiExplanation(null);
      const detail = await api.getComponentDetail(id);
      setComponentDetail(detail);
      setRfqTargetQty(detail.monthly_demand || 100000);
    } catch (err) {
      console.error('Failed to load component detail:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleRequestAiExplanation = async () => {
    if (!selectedCompId) return;
    try {
      setExplaining(true);
      const res = await api.explainComponentSourcing(selectedCompId);
      setAiExplanation(res.grounded_explanation);
    } catch (err) {
      console.error('AI explanation error:', err);
      setAiExplanation('Unable to contact AI analysis service. Deterministic sourcing priorities remain active.');
    } finally {
      setExplaining(false);
    }
  };

  const handleBroadcastRfq = async () => {
    if (!selectedCompId) return;
    try {
      setRfqBroadcasting(true);
      await api.broadcastRfq({
        component_id: selectedCompId,
        target_quantity: Number(rfqTargetQty),
        required_delivery_days: Number(rfqDeliveryDays),
        notes: rfqNotes,
      });
      // Notify parent to open RFQ tab
      if (componentDetail) {
        onOpenRfq(componentDetail.id, componentDetail.name, rfqTargetQty);
      }
    } catch (err: any) {
      alert(`RFQ Broadcast failed: ${err.message}`);
    } finally {
      setRfqBroadcasting(false);
    }
  };

  const selectedItem = components.find((c) => c.id === selectedCompId);

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-indigo-950 p-6 rounded-2xl border border-slate-700/60 shadow-xl text-white">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
                Buyer Workspace
              </span>
              <span className="text-xs text-slate-400 font-mono">BOM Sourcing Hierarchy • Mobile OEM</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight">Component Intelligence & Sourcing Network</h1>
            <p className="text-slate-300 text-sm mt-1 max-w-2xl">
              Continuous multi-criteria supplier evaluation across price, capacity, lead time, reliability, and switching costs.
              Deterministic rankings powered by MCDA scoring.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => setRfqModalOpen(true)}
              className="px-4 py-2.5 bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white font-semibold rounded-xl text-sm shadow-lg shadow-cyan-500/25 transition-all flex items-center gap-2 cursor-pointer"
            >
              <Send className="w-4 h-4" />
              Request Quotations (RFQ)
            </button>
          </div>
        </div>
      </div>

      {/* Main Grid: Component Selector + Detailed Sourcing Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: BOM Component Cards */}
        <div className="lg:col-span-4 space-y-3">
          <div className="flex items-center justify-between px-1">
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Bill of Materials (BOM) Items
            </h2>
            <span className="text-xs font-mono text-cyan-600 dark:text-cyan-400">
              {components.length} Components
            </span>
          </div>

          {loading ? (
            <div className="p-8 text-center text-slate-500 animate-pulse font-mono text-sm">
              Loading enterprise BOM items...
            </div>
          ) : (
            components.map((comp) => {
              const isSelected = comp.id === selectedCompId;
              const priceDelta = comp.current_price - comp.target_unit_price;
              const isPriceOver = priceDelta > 0;

              return (
                <div
                  key={comp.id}
                  onClick={() => setSelectedCompId(comp.id)}
                  className={`p-4 rounded-xl border transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-white dark:bg-slate-800/90 border-cyan-500 shadow-md shadow-cyan-500/10 ring-1 ring-cyan-500'
                      : 'bg-white/60 dark:bg-slate-900/60 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
                        {comp.sku}
                      </span>
                      <h3 className="font-semibold text-sm text-slate-900 dark:text-slate-100 mt-1">
                        {comp.name}
                      </h3>
                    </div>
                    <span
                      className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                        comp.criticality === 'critical'
                          ? 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30'
                          : 'bg-indigo-500/15 text-indigo-600 dark:text-indigo-400'
                      }`}
                    >
                      {comp.criticality}
                    </span>
                  </div>

                  <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <div className="text-[11px] text-slate-500 dark:text-slate-400">Current Unit Price</div>
                      <div className="font-mono font-bold text-slate-900 dark:text-white">
                        ₹{comp.current_price.toLocaleString()}
                        {isPriceOver && (
                          <span className="text-[10px] ml-1 text-rose-500 font-normal">
                            (+₹{priceDelta.toFixed(0)})
                          </span>
                        )}
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] text-slate-500 dark:text-slate-400">Primary Supplier</div>
                      <div className="truncate font-medium text-cyan-600 dark:text-cyan-400">
                        {comp.primary_supplier_name}
                      </div>
                    </div>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Right Column: Detailed Supplier Sourcing Hierarchy */}
        <div className="lg:col-span-8 space-y-6">
          {detailLoading ? (
            <div className="h-64 flex items-center justify-center text-slate-500 font-mono text-sm animate-pulse">
              Computing multi-tier supplier rankings...
            </div>
          ) : componentDetail ? (
            <>
              {/* Component Sourcing Summary Banner */}
              <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-100 dark:border-slate-800">
                  <div>
                    <h3 className="font-bold text-lg text-slate-900 dark:text-white flex items-center gap-2">
                      {componentDetail.name}
                      <span className="text-xs font-mono font-normal text-slate-500">
                        ({componentDetail.category})
                      </span>
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Monthly Demand: <span className="font-semibold text-slate-700 dark:text-slate-300">{componentDetail.monthly_demand.toLocaleString()} units</span> • Target Price: <span className="font-semibold text-slate-700 dark:text-slate-300">₹{componentDetail.target_unit_price}</span>
                    </p>
                  </div>

                  <button
                    onClick={handleRequestAiExplanation}
                    disabled={explaining}
                    className="px-3.5 py-1.5 rounded-lg bg-indigo-50 dark:bg-indigo-950/50 border border-indigo-200 dark:border-indigo-800 text-indigo-700 dark:text-indigo-300 hover:bg-indigo-100 dark:hover:bg-indigo-900/50 text-xs font-medium flex items-center gap-2 transition-all cursor-pointer"
                  >
                    <Sparkles className={`w-3.5 h-3.5 ${explaining ? 'animate-spin' : 'text-indigo-500'}`} />
                    {explaining ? 'Analyzing Sourcing Strategy...' : 'Explain Sourcing Strategy'}
                  </button>
                </div>

                {/* AI Explanation Box */}
                {aiExplanation && (
                  <div className="mt-4 p-4 rounded-xl bg-gradient-to-r from-indigo-500/10 via-purple-500/10 to-cyan-500/10 border border-indigo-500/30 text-xs text-slate-700 dark:text-slate-200 leading-relaxed">
                    <div className="flex items-center gap-2 font-semibold text-indigo-600 dark:text-indigo-400 mb-1">
                      <Sparkles className="w-3.5 h-3.5" />
                      AI Strategic Sourcing Intelligence
                    </div>
                    <p>{aiExplanation}</p>
                  </div>
                )}

                {/* Sourcing Strategy Split */}
                <div className="mt-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">Primary Supplier (Tier-1)</div>
                    <div className="font-bold text-sm text-slate-900 dark:text-white mt-0.5">
                      {componentDetail.sourcing_strategy?.primary_supplier || 'Unassigned'}
                    </div>
                    <div className="text-[10px] text-emerald-600 dark:text-emerald-400 mt-1 flex items-center gap-1">
                      <CheckCircle2 className="w-3 h-3" /> {componentDetail.sourcing_strategy?.primary_allocation_pct ?? 70}% Baseline Allocation
                    </div>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">Backup Sourcing Option</div>
                    <div className="font-bold text-sm text-slate-900 dark:text-white mt-0.5">
                      {componentDetail.sourcing_strategy?.backup_supplier || 'Secondary Provider'}
                    </div>
                    <div className="text-[10px] text-cyan-600 dark:text-cyan-400 mt-1 flex items-center gap-1">
                      <Layers className="w-3 h-3" /> {componentDetail.sourcing_strategy?.backup_allocation_pct ?? 30}% Resilience Buffer
                    </div>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
                    <div className="text-[11px] text-slate-500 dark:text-slate-400">Est. Monthly BOM Spend</div>
                    <div className="font-bold text-sm font-mono text-slate-900 dark:text-white mt-0.5">
                      ₹{(componentDetail.sourcing_strategy?.total_monthly_spend || 0).toLocaleString()}
                    </div>
                    <div className="text-[10px] text-slate-500 mt-1">Based on active quotes</div>
                  </div>
                </div>
              </div>

              {/* Supplier Multi-Tier Ranking Table */}
              <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h4 className="font-bold text-sm text-slate-900 dark:text-white">
                      Ranked Supplier Roster
                    </h4>
                    <p className="text-xs text-slate-500">
                      Evaluated on Price, Reliability, Lead Time, Monthly Capacity, and Quality Compliance
                    </p>
                  </div>
                  <span className="text-xs font-mono text-slate-400">
                    {(componentDetail.suppliers || []).length} Qualified Suppliers
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 uppercase font-mono text-[10px]">
                        <th className="py-2.5 px-3">Priority</th>
                        <th className="py-2.5 px-3">Supplier Name</th>
                        <th className="py-2.5 px-3">Location</th>
                        <th className="py-2.5 px-3">Unit Price</th>
                        <th className="py-2.5 px-3">Lead Time</th>
                        <th className="py-2.5 px-3">Reliability</th>
                        <th className="py-2.5 px-3">Quality</th>
                        <th className="py-2.5 px-3">Capacity</th>
                        <th className="py-2.5 px-3 text-right">Score</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                      {(componentDetail.suppliers || []).map((supp, idx) => {
                        const isPrimary = supp.tier === 1;

                        return (
                          <tr
                            key={supp.supplier_id || idx}
                            className={`hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors ${
                              isPrimary ? 'bg-cyan-500/5 dark:bg-cyan-500/10' : ''
                            }`}
                          >
                            <td className="py-3 px-3">
                              <span
                                className={`px-2 py-0.5 rounded-full font-bold text-[10px] ${
                                  isPrimary
                                    ? 'bg-cyan-500 text-white'
                                    : supp.tier === 2
                                    ? 'bg-slate-200 dark:bg-slate-700 text-slate-800 dark:text-slate-200'
                                    : 'bg-slate-100 dark:bg-slate-800 text-slate-500'
                                }`}
                              >
                                Tier {supp.tier}
                              </span>
                            </td>
                            <td className="py-3 px-3 font-semibold text-slate-900 dark:text-white">
                              {supp.supplier_name}
                              {isPrimary && (
                                <span className="ml-2 text-[10px] text-cyan-600 dark:text-cyan-400 font-medium">
                                  (Primary)
                                </span>
                              )}
                            </td>
                            <td className="py-3 px-3 text-slate-500">{supp.location}</td>
                            <td className="py-3 px-3 font-mono font-bold text-slate-900 dark:text-slate-100">
                              ₹{supp.unit_price.toFixed(2)}
                            </td>
                            <td className="py-3 px-3 font-mono">{supp.lead_time_days} days</td>
                            <td className="py-3 px-3">
                              <span className="font-semibold text-emerald-600 dark:text-emerald-400">
                                {(supp.reliability_score * 100).toFixed(0)}%
                              </span>
                            </td>
                            <td className="py-3 px-3">{supp.quality_rating}%</td>
                            <td className="py-3 px-3 font-mono">
                              {supp.monthly_capacity.toLocaleString()} /mo
                            </td>
                            <td className="py-3 px-3 text-right font-mono font-bold text-cyan-600 dark:text-cyan-400">
                              {supp.composite_score.toFixed(1)}/100
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          ) : (
            <div className="p-12 text-center text-slate-500">
              Select a component to inspect supplier hierarchy.
            </div>
          )}
        </div>
      </div>

      {/* Broadcast RFQ Modal */}
      {rfqModalOpen && selectedItem && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 w-full max-w-lg shadow-2xl p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <div>
                <h3 className="font-bold text-lg text-slate-900 dark:text-white">
                  Broadcast RFQ to Seller Agents
                </h3>
                <p className="text-xs text-slate-500">
                  Target Component: <span className="font-semibold text-cyan-600">{selectedItem.name}</span>
                </p>
              </div>
              <button
                onClick={() => setRfqModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-sm font-bold"
              >
                ✕
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Required Order Quantity (Units)
                </label>
                <input
                  type="number"
                  value={rfqTargetQty}
                  onChange={(e) => setRfqTargetQty(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Required Delivery Timeline (Days)
                </label>
                <input
                  type="number"
                  value={rfqDeliveryDays}
                  onChange={(e) => setRfqDeliveryDays(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Technical Specifications & Quality Notes
                </label>
                <textarea
                  rows={2}
                  value={rfqNotes}
                  onChange={(e) => setRfqNotes(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs focus:outline-none focus:ring-2 focus:ring-cyan-500"
                />
              </div>

              <div className="p-3 rounded-lg bg-cyan-500/10 border border-cyan-500/20 text-cyan-800 dark:text-cyan-300 text-[11px]">
                <strong>Multi-Agent Protocol:</strong> The Buyer Procurement Agent will dispatch structured RFQ payloads to all qualified Seller Agents. Each Seller Agent computes responses based on private capacity and internal margins without leaking confidential cost structures.
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <button
                onClick={() => setRfqModalOpen(false)}
                className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 text-slate-700 dark:text-slate-300 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={handleBroadcastRfq}
                disabled={rfqBroadcasting}
                className="px-4 py-2 rounded-lg bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white text-xs font-semibold flex items-center gap-2 cursor-pointer shadow-md disabled:opacity-50"
              >
                <Send className={`w-3.5 h-3.5 ${rfqBroadcasting ? 'animate-spin' : ''}`} />
                {rfqBroadcasting ? 'Broadcasting to Agents...' : 'Broadcast RFQ Now'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
