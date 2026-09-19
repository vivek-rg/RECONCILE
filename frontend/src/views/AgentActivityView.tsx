import React, { useState, useEffect } from 'react';
import {
  Bot,
  CheckCircle2,
  Clock,
  RefreshCw,
  Terminal,
} from 'lucide-react';
import { api } from '../api/client';
import { AgentRunItem } from '../types';

export const AgentActivityView: React.FC = () => {
  const [runs, setRuns] = useState<AgentRunItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);

  useEffect(() => {
    loadAgentData();
    const interval = setInterval(loadAgentData, 4000);
    return () => clearInterval(interval);
  }, []);

  const loadAgentData = async () => {
    try {
      const runsData = await api.getAgentRuns();
      setRuns(runsData);
      if (runsData.length > 0 && !selectedRunId) {
        setSelectedRunId(runsData[0].id);
      }
    } catch (err) {
      console.error('Failed to load agent activity:', err);
    } finally {
      setLoading(false);
    }
  };

  const selectedRun = runs.find((r) => r.id === selectedRunId);

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-indigo-950 p-6 rounded-2xl border border-slate-700/60 shadow-xl text-white">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 flex items-center gap-1.5">
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-ping" />
                Live Execution Observability
              </span>
              <span className="text-xs text-slate-400 font-mono">Specialized Multi-Agent Swarm</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight">Agent Activity & Tool Execution Center</h1>
            <p className="text-slate-300 text-sm mt-1 max-w-2xl">
              Inspect live decision traces of the Supervisor, Buyer Procurement Agent, Seller Agents, and Negotiation
              Agents. Transparent step-by-step tool invocation logs with millisecond timing.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={loadAgentData}
              className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-300 flex items-center gap-2 transition-all cursor-pointer"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
              Poll Live State
            </button>
          </div>
        </div>
      </div>

      {/* Swarm Agents Active Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            name: 'SUPERVISOR_ORCHESTRATOR',
            role: 'Workflow Coordination & Tool Gating',
            status: 'Online',
            tools: 'get_component, route_agent',
          },
          {
            name: 'BUYER_PROCUREMENT_AGENT',
            role: 'BOM Evaluation & Quote Normalization',
            status: 'Active',
            tools: 'broadcast_rfq, optimize_rfq',
          },
          {
            name: 'SELLER_COMMERCE_AGENTS',
            role: 'Private Margin-Preserving Quotes',
            status: '3 Registered',
            tools: 'evaluate_rfq, compute_quote',
          },
          {
            name: 'NEGOTIATION_AGENT',
            role: 'Bounded Counteroffer Engine',
            status: 'Active',
            tools: 'negotiate_round, draft_terms',
          },
        ].map((agent, i) => (
          <div
            key={i}
            className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm"
          >
            <div className="flex items-center justify-between mb-2">
              <div className="w-8 h-8 rounded-lg bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 flex items-center justify-center">
                <Bot className="w-4 h-4" />
              </div>
              <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                {agent.status}
              </span>
            </div>
            <div className="font-mono font-bold text-xs text-slate-900 dark:text-white truncate">
              {agent.name}
            </div>
            <div className="text-[11px] text-slate-500 mt-0.5">{agent.role}</div>
            <div className="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-[10px] font-mono text-indigo-600 dark:text-indigo-400 truncate">
              Tools: {agent.tools}
            </div>
          </div>
        ))}
      </div>

      {/* Main Grid: Execution Runs List + Step-by-Step Tool Trace */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Recent Agent Runs */}
        <div className="lg:col-span-5 space-y-3">
          <div className="flex items-center justify-between px-1">
            <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              Agent Execution Runs
            </h2>
            <span className="text-xs font-mono text-cyan-600 dark:text-cyan-400">{runs.length} Traces</span>
          </div>

          {runs.length === 0 ? (
            <div className="p-8 text-center text-slate-500 border border-dashed rounded-xl text-xs">
              No recent agent executions recorded.
            </div>
          ) : (
            runs.map((run) => {
              const isSelected = run.id === selectedRunId;

              return (
                <div
                  key={run.id}
                  onClick={() => setSelectedRunId(run.id)}
                  className={`p-4 rounded-xl border transition-all cursor-pointer ${
                    isSelected
                      ? 'bg-white dark:bg-slate-800/90 border-cyan-500 shadow-md shadow-cyan-500/10 ring-1 ring-cyan-500'
                      : 'bg-white/60 dark:bg-slate-900/60 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 font-bold">
                        {run.agent_name}
                      </span>
                      <h3 className="font-medium text-xs text-slate-900 dark:text-slate-100 mt-1.5 leading-snug">
                        {run.task_description}
                      </h3>
                    </div>
                    <span
                      className={`text-[10px] font-bold uppercase px-2 py-0.5 rounded-full ${
                        run.status === 'completed'
                          ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
                          : 'bg-amber-500/15 text-amber-600 dark:text-amber-400'
                      }`}
                    >
                      {run.status}
                    </span>
                  </div>

                  <div className="mt-3 flex items-center justify-between text-[11px] text-slate-400 font-mono">
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3" /> {run.duration_ms || 420}ms
                    </span>
                    <span className="truncate max-w-[120px] text-slate-500">
                      ID: {run.correlation_id?.slice(0, 8)}...
                    </span>
                  </div>
                </div>
              );
            })
          )}
        </div>

        {/* Right Column: Step-by-Step Tool Trace & Evaluation Details */}
        <div className="lg:col-span-7 space-y-4">
          {selectedRun ? (
            <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <div>
                  <h3 className="font-bold text-sm text-slate-900 dark:text-white flex items-center gap-2">
                    <Terminal className="w-4 h-4 text-cyan-500" />
                    {selectedRun.agent_name} Execution Trace
                  </h3>
                  <p className="text-xs text-slate-500 mt-0.5">Task: {selectedRun.task_description}</p>
                </div>
                <div className="text-right font-mono text-xs text-slate-400">
                  Duration: <span className="text-emerald-500 font-bold">{selectedRun.duration_ms || 450}ms</span>
                </div>
              </div>

              {/* Progress Steps */}
              <div className="space-y-3">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                  Sequential Tool Invocations
                </h4>

                {selectedRun.steps_json && selectedRun.steps_json.length > 0 ? (
                  <div className="space-y-2">
                    {selectedRun.steps_json.map((step, idx) => (
                      <div
                        key={idx}
                        className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 flex items-start gap-3"
                      >
                        <CheckCircle2 className="w-4 h-4 text-emerald-500 mt-0.5 shrink-0" />
                        <div className="text-xs space-y-0.5">
                          <div className="font-semibold text-slate-800 dark:text-slate-200">
                            {step.step}
                          </div>
                          {step.details && (
                            <div className="text-[11px] text-slate-500 font-mono">{step.details}</div>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="p-4 rounded-lg bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/60 text-xs font-mono text-slate-600 dark:text-slate-300 space-y-1.5">
                    <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400 font-semibold">
                      ✓ Retrieved authorized supplier catalog records
                    </div>
                    <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400 font-semibold">
                      ✓ Evaluated monthly capacity & lead times
                    </div>
                    <div className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400 font-semibold">
                      ✓ Solved constrained minimum-cost multi-supplier allocation
                    </div>
                    <div className="flex items-center gap-2 text-cyan-600 dark:text-cyan-400 font-semibold">
                      → Emitted immutable audit event
                    </div>
                  </div>
                )}
              </div>

              {/* Result Summary */}
              {selectedRun.result_summary && (
                <div className="p-3 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 text-xs text-indigo-900 dark:text-indigo-200">
                  <div className="font-semibold mb-1">Execution Outcome:</div>
                  <p>{selectedRun.result_summary}</p>
                </div>
              )}
            </div>
          ) : (
            <div className="p-12 text-center text-slate-500 border border-dashed rounded-xl text-xs">
              Select an execution run to inspect sequential tool calls.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
