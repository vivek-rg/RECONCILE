import React, { useState, useEffect } from 'react';
import {
  Network,
  AlertTriangle,
  Factory,
  Cpu,
  Truck,
  ShoppingCart,
  IndianRupee,
  ShieldAlert,
  Sparkles,
  RefreshCw,
} from 'lucide-react';
import { api } from '../api/client';
import { RiskGraphTopologyResponse, DisruptionSimulationResponse } from '../types';

export const RiskGraphView: React.FC = () => {
  const [topology, setTopology] = useState<RiskGraphTopologyResponse | null>(null);
  const [selectedSupplierId, setSelectedSupplierId] = useState<string>('');
  const [simulationResult, setSimulationResult] = useState<DisruptionSimulationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [simulating, setSimulating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadTopology();
  }, []);

  const loadTopology = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getRiskGraphTopology();
      setTopology(data);
      const firstSupplier = data.nodes.find((n) => n.type === 'supplier');
      if (firstSupplier) {
        setSelectedSupplierId(firstSupplier.entity_id);
      }
    } catch (err: any) {
      console.error('Failed to load risk graph topology:', err);
      setError(err?.message || 'Failed to load risk graph topology from backend API.');
    } finally {
      setLoading(false);
    }
  };

  const handleSimulateDisruption = async () => {
    if (!selectedSupplierId) return;
    setSimulating(true);
    try {
      const res = await api.simulateRiskDisruption(selectedSupplierId);
      setSimulationResult(res);
    } catch (err) {
      console.error('Disruption simulation failed:', err);
    } finally {
      setSimulating(false);
    }
  };

  const suppliers = topology?.nodes.filter((n) => n.type === 'supplier') || [];
  const components = topology?.nodes.filter((n) => n.type === 'component') || [];
  const pos = topology?.nodes.filter((n) => n.type === 'purchase_order') || [];
  const lines = topology?.nodes.filter((n) => n.type === 'production_line') || [];
  const orders = topology?.nodes.filter((n) => n.type === 'customer_order') || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-slate-200 dark:border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white flex items-center gap-2.5">
              <Network className="w-7 h-7 text-indigo-600 dark:text-indigo-400" />
              Procurement Risk Graph
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-indigo-500/10 text-indigo-700 dark:text-indigo-400 border border-indigo-500/20">
              MULTI-TIER TOPOLOGY
            </span>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
            Deterministic graph traversal answering: <span className="text-slate-800 dark:text-slate-200 font-medium">"What happens if Supplier X becomes unavailable?"</span> across components, factory lines, and customer commitments.
          </p>
        </div>
        <button
          onClick={loadTopology}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-50 dark:hover:bg-slate-800 text-xs font-medium transition shadow-sm disabled:opacity-50 cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Topology
        </button>
      </div>

      {error && (
        <div className="p-4 bg-rose-50 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-900/40 rounded-xl text-xs text-rose-700 dark:text-rose-300 flex items-center justify-between">
          <div>
            <div className="font-semibold text-rose-800 dark:text-rose-200">Error loading topology</div>
            <p>{error}</p>
          </div>
          <button
            onClick={loadTopology}
            className="px-3 py-1 bg-rose-600 hover:bg-rose-500 text-white rounded font-medium transition cursor-pointer"
          >
            Retry
          </button>
        </div>
      )}

      {/* Network Summary Counters */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        <div className="p-3.5 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-1.5 font-semibold">
            <Truck className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            Suppliers
          </div>
          <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
            {topology?.summary.suppliers_count || 0}
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-1.5 font-semibold">
            <Cpu className="w-3.5 h-3.5 text-purple-600 dark:text-purple-400" />
            Components (BOM)
          </div>
          <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
            {topology?.summary.components_count || 0}
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-1.5 font-semibold">
            <ShoppingCart className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
            Active POs
          </div>
          <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
            {topology?.summary.purchase_orders_count || 0}
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-1.5 font-semibold">
            <Factory className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" />
            Assembly Lines
          </div>
          <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
            {topology?.summary.production_lines_count || 0}
          </div>
        </div>

        <div className="p-3.5 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-[11px] text-slate-500 dark:text-slate-400 uppercase tracking-wider flex items-center gap-1.5 font-semibold">
            <IndianRupee className="w-3.5 h-3.5 text-rose-600 dark:text-rose-400" />
            Customer Commitments
          </div>
          <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
            {topology?.summary.customer_orders_count || 0}
          </div>
        </div>
      </div>

      {/* Disruption Simulator Trigger Bar */}
      <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-indigo-200 dark:border-indigo-500/30 shadow-sm flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-indigo-50 dark:bg-indigo-500/20 border border-indigo-200 dark:border-indigo-500/40 flex items-center justify-center text-indigo-600 dark:text-indigo-400">
            <ShieldAlert className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Disruption Blast Radius Simulator</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Select a tier-1 supplier to model upstream stockout, factory line shutdown, and revenue impact.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3 w-full md:w-auto">
          <select
            value={selectedSupplierId}
            onChange={(e) => setSelectedSupplierId(e.target.value)}
            className="px-3 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:border-indigo-500 shadow-sm cursor-pointer"
          >
            {suppliers.map((s) => (
              <option key={s.entity_id} value={s.entity_id}>
                {s.label} ({s.tier || 'Tier-1'})
              </option>
            ))}
          </select>
          <button
            onClick={handleSimulateDisruption}
            disabled={simulating || !selectedSupplierId}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white text-sm font-semibold flex items-center gap-2 transition whitespace-nowrap shadow-md shadow-indigo-600/20 cursor-pointer"
          >
            {simulating ? <RefreshCw className="w-4 h-4 animate-spin" /> : <AlertTriangle className="w-4 h-4" />}
            Simulate Disruption
          </button>
        </div>
      </div>

      {/* Disruption Blast Radius Results */}
      {simulationResult && (
        <div className="p-6 rounded-2xl bg-white dark:bg-slate-900 border border-rose-300 dark:border-rose-500/40 space-y-6 animate-in fade-in duration-300 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200 dark:border-slate-800">
            <div>
              <span className="text-xs font-mono text-rose-600 dark:text-rose-400 font-bold uppercase tracking-wider">
                SIMULATION SCENARIO: SUPPLIER OUTAGE (14-DAY FORCE MAJEURE)
              </span>
              <h2 className="text-xl font-bold text-slate-900 dark:text-white mt-1">
                Blast Radius: {simulationResult.disrupted_supplier_name}
              </h2>
            </div>
            <div className="text-right">
              <span className="text-xs text-slate-500 dark:text-slate-400">Total Revenue at Risk</span>
              <div className="text-2xl font-black font-mono text-rose-600 dark:text-rose-400">
                ₹{(simulationResult.financial_exposure?.at_risk_revenue || 0).toLocaleString()}
              </div>
            </div>
          </div>

          {/* Impact 4-Column Summary */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800">
              <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5 font-semibold">
                <Cpu className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                Affected Components
              </div>
              <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                {simulationResult.affected_components?.length || 0} SKUs
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                Immediate deficit on assembly line inputs.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800">
              <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5 font-semibold">
                <Factory className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                Halted Production Lines
              </div>
              <div className="text-xl font-bold font-mono text-amber-600 dark:text-amber-400 mt-1">
                {simulationResult.affected_production_lines?.length || 0} Factory Cells
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                Daily throughput idle within 7 days of stockout.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800">
              <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5 font-semibold">
                <Truck className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                Delayed In-Transit POs
              </div>
              <div className="text-xl font-bold font-mono text-slate-900 dark:text-white mt-1">
                ₹{(simulationResult.financial_exposure?.delayed_po_value || 0).toLocaleString()}
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                Committed purchase orders frozen at ports.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800">
              <div className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5 font-semibold">
                <IndianRupee className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                Switching Cost
              </div>
              <div className="text-xl font-bold font-mono text-emerald-600 dark:text-emerald-400 mt-1">
                ₹{(simulationResult.financial_exposure?.estimated_switching_cost || 0).toLocaleString()}
              </div>
              <p className="text-[11px] text-slate-500 mt-1">
                Tooling re-qualification & expedited logistics.
              </p>
            </div>
          </div>

          {/* Mitigations & Alternative Suppliers */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-2">
            <div className="space-y-3">
              <h4 className="text-sm font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                Alternative Qualified Suppliers
              </h4>
              <div className="space-y-2">
                {(simulationResult.alternative_suppliers || []).map((alt) => (
                  <div
                    key={alt.id}
                    className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 flex items-center justify-between shadow-sm"
                  >
                    <div>
                      <div className="text-sm font-bold text-slate-900 dark:text-white">{alt.name}</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                        Reliability Rating: {(alt.reliability * 100).toFixed(0)}%
                      </div>
                    </div>
                    <span className="px-2.5 py-1 rounded-md text-xs font-medium bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border border-emerald-500/20">
                      READY FOR QUOTA
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="space-y-3">
              <h4 className="text-sm font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                Deterministic SCM Action Plan
              </h4>
              <div className="p-4 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/20 border border-indigo-200 dark:border-indigo-500/20 space-y-2">
                <div className="text-sm font-semibold text-indigo-700 dark:text-indigo-300 flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                  Recommended Mitigation
                </div>
                <p className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed">
                  {simulationResult.recommended_mitigation}
                </p>
                <div className="text-[11px] text-slate-500 dark:text-slate-400 pt-2 border-t border-indigo-200 dark:border-indigo-500/20">
                  Calculated by deterministic graph traversal algorithms. Zero hallucinated dependencies.
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 5-Tier Supply Chain Topology Flow */}
      <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 space-y-4 shadow-sm">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">5-Tier Dependency Flow</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Supplier &rarr; Component (BOM) &rarr; Purchase Order &rarr; Assembly Line &rarr; Customer Order
            </p>
          </div>
          <span className="text-xs font-mono text-slate-500 font-semibold">Live Database Traversal</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 pt-2">
          {/* Tier 1: Suppliers */}
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2.5">
            <div className="text-xs font-bold text-blue-600 dark:text-blue-400 flex items-center gap-1.5 uppercase tracking-wider">
              <Truck className="w-4 h-4" /> Tier 1: Suppliers
            </div>
            <div className="space-y-2">
              {suppliers.map((s) => (
                <div key={s.id} className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs shadow-sm">
                  <div className="font-semibold text-slate-900 dark:text-white truncate">{s.label}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5">{s.tier || 'Strategic'}</div>
                </div>
              ))}
            </div>
          </div>

          {/* Tier 2: Components */}
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2.5">
            <div className="text-xs font-bold text-purple-600 dark:text-purple-400 flex items-center gap-1.5 uppercase tracking-wider">
              <Cpu className="w-4 h-4" /> Tier 2: Components
            </div>
            <div className="space-y-2">
              {components.map((c) => (
                <div key={c.id} className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs shadow-sm">
                  <div className="font-semibold text-slate-900 dark:text-white truncate">{c.label}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5 font-mono">
                    {(c.inventory || 0).toLocaleString()} on-hand
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Tier 3: Purchase Orders */}
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2.5">
            <div className="text-xs font-bold text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5 uppercase tracking-wider">
              <ShoppingCart className="w-4 h-4" /> Tier 3: Open POs
            </div>
            <div className="space-y-2">
              {pos.map((p) => (
                <div key={p.id} className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs shadow-sm">
                  <div className="font-semibold text-slate-900 dark:text-white truncate">{p.label}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5 font-mono">
                    ₹{(p.amount || 0).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Tier 4: Production Lines */}
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2.5">
            <div className="text-xs font-bold text-amber-600 dark:text-amber-400 flex items-center gap-1.5 uppercase tracking-wider">
              <Factory className="w-4 h-4" /> Tier 4: Assembly
            </div>
            <div className="space-y-2">
              {lines.map((l) => (
                <div key={l.id} className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs shadow-sm">
                  <div className="font-semibold text-slate-900 dark:text-white truncate">{l.label}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5 font-mono">
                    {(l.daily_burn || 3500).toLocaleString()}/day
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Tier 5: Customer Commitments */}
          <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2.5">
            <div className="text-xs font-bold text-rose-600 dark:text-rose-400 flex items-center gap-1.5 uppercase tracking-wider">
              <IndianRupee className="w-4 h-4" /> Tier 5: Commitments
            </div>
            <div className="space-y-2">
              {orders.map((o) => (
                <div key={o.id} className="p-2.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs shadow-sm">
                  <div className="font-semibold text-slate-900 dark:text-white truncate">{o.label}</div>
                  <div className="text-[11px] text-rose-600 dark:text-rose-400 mt-0.5 font-mono font-medium">
                    ₹{(o.value || 0).toLocaleString()}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
