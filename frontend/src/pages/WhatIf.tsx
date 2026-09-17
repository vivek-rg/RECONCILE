import React, { useState, useEffect } from 'react';
import { api, Supplier, WhatIfResponse } from '../lib/api';
import { DataProvenanceBadge } from '../components/DataProvenanceBadge';

export const WhatIf: React.FC = () => {
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [selectedSupplierId, setSelectedSupplierId] = useState<string>('');
  const [scenarioType, setScenarioType] = useState<string>('price_shock');
  const [priceChangePct, setPriceChangePct] = useState<number>(25.0);
  const [leadTimeDelay, setLeadTimeDelay] = useState<number>(5);
  const [demandQty, setDemandQty] = useState<number>(3000);
  const [disruptionRadius, setDisruptionRadius] = useState<number>(100);

  const [simulationResult, setSimulationResult] = useState<WhatIfResponse | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api.getSuppliers().then((data) => {
      setSuppliers(data);
      if (data.length > 0) setSelectedSupplierId(data[0].id);
    });
  }, []);

  const handleSimulate = async () => {
    setLoading(true);
    try {
      const res = await api.simulateWhatIf({
        scenario_type: scenarioType,
        target_supplier_id: selectedSupplierId,
        price_change_pct: priceChangePct,
        lead_time_delay_days: leadTimeDelay,
        demand_quantity: demandQty,
        disruption_radius_km: disruptionRadius,
      });
      setSimulationResult(res);
    } catch (err: any) {
      alert(`Simulation error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
              What-If Scenario Simulator
            </h2>
            <DataProvenanceBadge provenance="simulated" size="md" />
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Evaluate hypothetical price spikes, natural disasters, or lead-time delays across suppliers without altering production tables.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Scenario Configuration Controls */}
        <div className="lg:col-span-1 bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-5 space-y-4">
          <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">
            Scenario Parameters
          </h3>

          <div>
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
              Disruption Scenario Type
            </label>
            <select
              value={scenarioType}
              onChange={(e) => setScenarioType(e.target.value)}
              className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-indigo-500"
            >
              <option value="price_shock">Price Shock (+% Surcharge)</option>
              <option value="regional_disruption">Regional Weather Disaster (Radius Blast)</option>
              <option value="lead_time_delay">Shipment / Port Delay (+Days)</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
              Affected Primary Supplier
            </label>
            <select
              value={selectedSupplierId}
              onChange={(e) => setSelectedSupplierId(e.target.value)}
              className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-slate-100 focus:ring-2 focus:ring-indigo-500"
            >
              {suppliers.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.location})
                </option>
              ))}
            </select>
          </div>

          {scenarioType === 'price_shock' && (
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                <span>Price Increase</span>
                <span className="font-mono text-indigo-600 dark:text-indigo-400 font-bold">+{priceChangePct}%</span>
              </div>
              <input
                type="range"
                min="5"
                max="80"
                step="5"
                value={priceChangePct}
                onChange={(e) => setPriceChangePct(Number(e.target.value))}
                className="w-full"
              />
            </div>
          )}

          {scenarioType === 'lead_time_delay' && (
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                <span>Additional Delay</span>
                <span className="font-mono text-indigo-600 dark:text-indigo-400 font-bold">+{leadTimeDelay} days</span>
              </div>
              <input
                type="range"
                min="2"
                max="30"
                step="1"
                value={leadTimeDelay}
                onChange={(e) => setLeadTimeDelay(Number(e.target.value))}
                className="w-full"
              />
            </div>
          )}

          {scenarioType === 'regional_disruption' && (
            <div>
              <div className="flex justify-between text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                <span>Disruption Blast Radius</span>
                <span className="font-mono text-rose-600 dark:text-rose-400 font-bold">{disruptionRadius} km</span>
              </div>
              <input
                type="range"
                min="20"
                max="300"
                step="20"
                value={disruptionRadius}
                onChange={(e) => setDisruptionRadius(Number(e.target.value))}
                className="w-full"
              />
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
              Order Demand Quantity
            </label>
            <input
              type="number"
              value={demandQty}
              onChange={(e) => setDemandQty(Number(e.target.value))}
              className="w-full px-3 py-2 text-xs rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-slate-100 font-mono"
            />
          </div>

          <button
            onClick={handleSimulate}
            disabled={loading}
            className="w-full py-2.5 rounded-lg text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white shadow-sm transition-colors flex items-center justify-center space-x-2 disabled:opacity-50"
          >
            {loading ? (
              <>
                <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                <span>Solving OR-Tools MILP...</span>
              </>
            ) : (
              <>
                <span>⚡</span>
                <span>Run What-If Simulation</span>
              </>
            )}
          </button>
        </div>

        {/* Simulation Output */}
        <div className="lg:col-span-2 space-y-4">
          {simulationResult ? (
            <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6 space-y-5">
              <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
                <div>
                  <div className="text-xs uppercase font-bold text-slate-500">Simulation Output</div>
                  <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-0.5">
                    OR-Tools Optimized Strategy Comparison
                  </h3>
                </div>
                <DataProvenanceBadge provenance="simulated" />
              </div>

              {/* Cost Comparison Grid */}
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800">
                  <div className="text-[10px] uppercase font-bold text-slate-500">Baseline (Shocked) Cost</div>
                  <div className="text-xl font-bold font-mono text-slate-900 dark:text-slate-100 mt-1">
                    ${simulationResult.baseline_cost.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-indigo-50/50 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900">
                  <div className="text-[10px] uppercase font-bold text-indigo-700 dark:text-indigo-300">Reallocated Cost</div>
                  <div className="text-xl font-bold font-mono text-indigo-700 dark:text-indigo-300 mt-1">
                    ${simulationResult.simulated_cost.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                  </div>
                </div>

                <div className="p-3.5 rounded-xl bg-emerald-50/50 dark:bg-emerald-950/30 border border-emerald-100 dark:border-emerald-900">
                  <div className="text-[10px] uppercase font-bold text-emerald-700 dark:text-emerald-300">Net Cost Avoidance</div>
                  <div className="text-xl font-bold font-mono text-emerald-700 dark:text-emerald-300 mt-1">
                    +${simulationResult.expected_savings_or_cost_avoidance.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                  </div>
                </div>
              </div>

              {/* Allocation List */}
              {simulationResult.allocations.length > 0 && (
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                    Simulated Sourcing Allocation
                  </h4>
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs text-left">
                      <thead className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-y border-slate-200 dark:border-slate-800">
                        <tr>
                          <th className="py-2 px-3">Supplier</th>
                          <th className="py-2 px-3 text-right">Allocated Qty</th>
                          <th className="py-2 px-3 text-right">Unit Price</th>
                          <th className="py-2 px-3 text-right">Total Subtotal</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
                        {simulationResult.allocations.map((a, i) => (
                          <tr key={i}>
                            <td className="py-2 px-3 font-sans font-medium text-slate-900 dark:text-slate-100">{a.supplier_name}</td>
                            <td className="py-2 px-3 text-right text-slate-700 dark:text-slate-300">{a.allocated_quantity.toLocaleString()}</td>
                            <td className="py-2 px-3 text-right text-slate-700 dark:text-slate-300">${a.unit_price.toFixed(2)}</td>
                            <td className="py-2 px-3 text-right font-semibold text-slate-900 dark:text-slate-100">
                              ${a.subtotal_cost.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              <div className="p-3 rounded bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900/60 text-[11px] text-amber-800 dark:text-amber-300">
                ℹ️ <strong>Provenance Guarantee:</strong> {simulationResult.provenance_note}
              </div>
            </div>
          ) : (
            <div className="p-16 text-center rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800">
              <span className="text-3xl">🧪</span>
              <p className="text-sm font-semibold text-slate-700 dark:text-slate-300 mt-2">
                Configure scenario parameters and click "Run What-If Simulation"
              </p>
              <p className="text-xs text-slate-400 mt-1">
                Zero database records will be created or updated during simulation.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default WhatIf;
