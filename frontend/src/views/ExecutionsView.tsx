import React, { useState, useEffect } from 'react';
import {
  Zap,
  Package,
  FileSpreadsheet,
  Truck,
  Boxes,
} from 'lucide-react';
import { api } from '../api/client';
import { Execution } from '../types';

export const ExecutionsView: React.FC = () => {
  const [executions, setExecutions] = useState<any[]>([]);
  const [selectedExecution, setSelectedExecution] = useState<Execution | null>(null);

  useEffect(() => {
    loadExecutions();
  }, []);

  const loadExecutions = async () => {
    try {
      const list = await api.getExecutions();
      setExecutions(list);
      if (list.length > 0) {
        const detail = await api.getExecutionDetail(list[0].id);
        setSelectedExecution(detail);
      }
    } catch (err: any) {
      console.error(err);
    }
  };

  const handleSelectExecution = async (id: string) => {
    try {
      const detail = await api.getExecutionDetail(id);
      setSelectedExecution(detail);
    } catch (err: any) {
      console.error(err);
    }
  };

  const getActionIcon = (actionType: string) => {
    switch (actionType) {
      case 'PO_CREATION':
      case 'PO_UPDATE':
        return Package;
      case 'RFQ_GENERATION':
        return FileSpreadsheet;
      case 'SHIPMENT_REROUTE':
        return Truck;
      case 'INVENTORY_REPLENISHMENT':
        return Boxes;
      default:
        return Zap;
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">Simulated Downstream Enterprise Execution & Orchestrator</h1>
        <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
          Real-time transaction log for simulated SAP S/4HANA POs, Ariba RFQs, Blue Yonder WMS, and Manhattan TMS.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
        {/* Left: Execution Batches (1 col) */}
        <div className="lg:sticky lg:top-0 space-y-3">
          <div className="flex items-center justify-between px-1">
            <div className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Execution Batches ({executions.length})
            </div>
            <span className="text-[10px] text-slate-500 font-mono">Scrollable</span>
          </div>

          <div className="max-h-[calc(100vh-220px)] overflow-y-auto space-y-2.5 pr-1.5 focus:outline-none">
            {executions.length === 0 ? (
              <div className="p-8 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center text-xs text-slate-500 shadow-sm">
                No executions yet. Approve a recommendation to trigger execution.
              </div>
            ) : (
              executions.map((e) => {
                const isSelected = selectedExecution?.id === e.id;
                return (
                  <div
                    key={e.id}
                    onClick={() => handleSelectExecution(e.id)}
                    className={`p-4 rounded-xl border cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-emerald-50/70 dark:bg-slate-850 border-emerald-500 shadow-md shadow-emerald-500/10'
                        : 'bg-white dark:bg-slate-900/70 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 glass-panel shadow-sm'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30 font-bold">
                        {e.status}
                      </span>
                      <span className="text-[10px] text-slate-500 dark:text-slate-400 font-mono">
                        {e.completed_actions} / {e.total_actions} Actions
                      </span>
                    </div>

                    <h4 className="text-xs font-bold text-slate-900 dark:text-white mt-2 line-clamp-1">
                      {e.summary}
                    </h4>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 font-mono mt-1 truncate">
                      Target: {e.execution_connector}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right: Detailed Execution Item Trace (2 cols) */}
        <div className="lg:col-span-2 space-y-4">
          {selectedExecution ? (
            <div className="p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 glass-panel space-y-6 shadow-sm">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-mono font-bold bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30">
                      {selectedExecution.status}
                    </span>
                    <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
                      ID: {selectedExecution.id.slice(0, 8)}...
                    </span>
                  </div>
                  <h2 className="text-base font-bold text-slate-900 dark:text-white mt-1.5">
                    {selectedExecution.summary}
                  </h2>
                </div>
              </div>

              {/* Action Items Timeline */}
              <div className="space-y-4">
                <div className="text-xs font-semibold uppercase tracking-wider text-cyan-700 dark:text-cyan-400">
                  Downstream Transaction Trace ({selectedExecution.items?.length || 0} Actions)
                </div>

                <div className="space-y-3">
                  {selectedExecution.items?.map((item) => {
                    const Icon = getActionIcon(item.action_type);
                    return (
                      <div
                        key={item.id}
                        className="p-4 rounded-xl bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 space-y-3"
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <div className="p-2 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-cyan-600 dark:text-cyan-400">
                              <Icon className="w-4 h-4" />
                            </div>
                            <div>
                              <div className="text-xs font-bold text-slate-900 dark:text-white font-mono">
                                {item.action_type}
                              </div>
                              <div className="text-[11px] text-slate-500 dark:text-slate-400">
                                Target Entity: <span className="text-slate-700 dark:text-slate-200 font-mono">{item.target_entity_type}</span>
                              </div>
                            </div>
                          </div>
                          <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/40">
                            {item.status}
                          </span>
                        </div>

                        {/* Action & Response JSON Payloads */}
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2 border-t border-slate-200 dark:border-slate-800/80 text-[11px]">
                          <div>
                            <div className="text-slate-500 font-mono uppercase text-[10px] mb-1">
                              Action Payload Dispatched
                            </div>
                            <pre className="bg-slate-100 dark:bg-slate-900 p-2.5 rounded border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-300 font-mono overflow-x-auto max-h-28 text-[10px]">
                              {JSON.stringify(item.action_payload, null, 2)}
                            </pre>
                          </div>

                          <div>
                            <div className="text-slate-500 font-mono uppercase text-[10px] mb-1">
                              Enterprise System Confirmation
                            </div>
                            <pre className="bg-slate-100 dark:bg-slate-900 p-2.5 rounded border border-slate-200 dark:border-slate-800 text-emerald-700 dark:text-emerald-300 font-mono overflow-x-auto max-h-28 text-[10px]">
                              {JSON.stringify(item.response_payload, null, 2)}
                            </pre>
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
          ) : (
            <div className="p-12 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 text-center text-slate-500 text-sm shadow-sm">
              Select an execution batch to inspect downstream transactions.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
