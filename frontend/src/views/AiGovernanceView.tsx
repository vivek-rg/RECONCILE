import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  Bot,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Lock,
  RefreshCw,
  Terminal,
  Sliders,
} from 'lucide-react';
import { api } from '../api/client';
import { AgentGovernanceFleetItem, AgentActionCheckResponse } from '../types';

export const AiGovernanceView: React.FC = () => {
  const [fleet, setFleet] = useState<AgentGovernanceFleetItem[]>([]);
  const [selectedAgentId, setSelectedAgentId] = useState<string>('buyer_sourcing_agent');
  const [testActionName, setTestActionName] = useState<string>('create_rfq');
  const [checkResult, setCheckResult] = useState<AgentActionCheckResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [checking, setChecking] = useState(false);

  useEffect(() => {
    loadRegistry();
  }, []);

  const [error, setError] = useState<string | null>(null);

  const loadRegistry = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getAgentGovernanceRegistry();
      setFleet(data.fleet);
      if (data.fleet.length > 0) {
        setSelectedAgentId(data.fleet[0].agent_id);
      }
    } catch (err: any) {
      console.error('Failed to load agent governance registry:', err);
      setError(err?.message || 'Failed to load agent fleet registry from API.');
    } finally {
      setLoading(false);
    }
  };

  const handleCheckAction = async () => {
    if (!selectedAgentId || !testActionName) return;
    setChecking(true);
    try {
      const res = await api.checkAgentAction(selectedAgentId, testActionName);
      setCheckResult(res);
    } catch (err) {
      console.error('Action permission check failed:', err);
    } finally {
      setChecking(false);
    }
  };

  const activeAgent = fleet.find((a) => a.agent_id === selectedAgentId) || fleet[0];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-slate-200 dark:border-slate-800">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white flex items-center gap-2.5">
              <ShieldAlert className="w-7 h-7 text-purple-600 dark:text-purple-400" />
              AI Governance & Agent Permissions
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20">
              POLICY-ENFORCED SANDBOX
            </span>
          </div>
          <p className="text-sm text-slate-600 dark:text-slate-400 mt-1">
            Agents have strict zero-trust database boundaries. Autonomous action execution is governed by explicit deterministic policy thresholds.
          </p>
        </div>
        <button
          onClick={loadRegistry}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-50 dark:hover:bg-slate-800 text-xs font-medium transition shadow-sm"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Fleet
        </button>
      </div>

      {error && (
        <div className="p-4 bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/30 rounded-xl text-xs text-rose-800 dark:text-rose-300 flex items-center justify-between">
          <div>
            <div className="font-semibold text-rose-900 dark:text-rose-200">Error loading fleet</div>
            <p>{error}</p>
          </div>
          <button
            onClick={loadRegistry}
            className="px-3 py-1 bg-rose-600 hover:bg-rose-500 text-white rounded font-medium transition"
          >
            Retry
          </button>
        </div>
      )}

      {/* Agent Selector Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {fleet.map((agent) => {
          const isSelected = agent.agent_id === selectedAgentId;
          return (
            <div
              key={agent.agent_id}
              onClick={() => {
                setSelectedAgentId(agent.agent_id);
                setCheckResult(null);
              }}
              className={`p-5 rounded-2xl border transition cursor-pointer space-y-3 ${
                isSelected
                  ? 'bg-purple-50/60 dark:bg-slate-900/90 border-purple-500 shadow-md dark:shadow-lg dark:shadow-purple-950/20'
                  : 'bg-white dark:bg-slate-900/50 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 shadow-sm'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="p-2 rounded-xl bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20">
                  <Bot className="w-5 h-5" />
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-slate-100 dark:bg-slate-800 text-purple-700 dark:text-purple-300">
                  {agent.governance_tier}
                </span>
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">{agent.agent_name}</h3>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-2 leading-relaxed">
                  {agent.purpose}
                </p>
              </div>
              <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs text-slate-500 font-mono">
                <span>Calls: {agent.telemetry?.tool_calls_count || 0}</span>
                <span className="text-emerald-600 dark:text-emerald-400">Violations: {agent.telemetry?.policy_violations_prevented || 0}</span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Active Agent Detail & Permissions Sandbox */}
      {activeAgent && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left: Action Permission Matrix Checker */}
          <div className="lg:col-span-6 space-y-6">
            <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 space-y-4 shadow-sm">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Sliders className="w-5 h-5 text-purple-600 dark:text-purple-400" />
                  Agent Permission Gate
                </h3>
                <span className="text-xs text-slate-500">Live Boundary Test</span>
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-400">
                Test whether an action attempted by <strong className="text-slate-900 dark:text-slate-200">{activeAgent.agent_name}</strong> will execute autonomously, require executive human sign-off, or be blocked at the security perimeter.
              </p>

              <div className="space-y-3 pt-2">
                <div>
                  <label className="text-xs text-slate-600 dark:text-slate-400">Select Action to Test</label>
                  <select
                    value={testActionName}
                    onChange={(e) => setTestActionName(e.target.value)}
                    className="w-full mt-1 px-3.5 py-2 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 text-sm text-slate-900 dark:text-white focus:outline-none focus:border-purple-500 shadow-sm"
                  >
                    {Object.keys(activeAgent.action_matrix || {}).map((act) => (
                      <option key={act} value={act}>
                        {act} ({activeAgent.action_matrix[act]})
                      </option>
                    ))}
                  </select>
                </div>

                <button
                  onClick={handleCheckAction}
                  disabled={checking}
                  className="w-full py-2.5 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white text-sm font-semibold flex items-center justify-center gap-2 transition shadow-lg shadow-purple-900/30"
                >
                  {checking ? <RefreshCw className="w-4 h-4 animate-spin" /> : <ShieldAlert className="w-4 h-4" />}
                  Evaluate Agent Permission
                </button>
              </div>

              {/* Check Result Display */}
              {checkResult && (
                <div
                  className={`p-4 rounded-xl border mt-4 space-y-2 ${
                    checkResult.classification === 'AUTONOMOUS'
                      ? 'bg-emerald-50 dark:bg-emerald-950/20 border-emerald-300 dark:border-emerald-500/40 text-emerald-800 dark:text-emerald-300'
                      : checkResult.classification === 'REQUIRES_APPROVAL'
                      ? 'bg-amber-50 dark:bg-amber-950/20 border-amber-300 dark:border-amber-500/40 text-amber-800 dark:text-amber-300'
                      : 'bg-rose-50 dark:bg-rose-950/20 border-rose-300 dark:border-rose-500/40 text-rose-800 dark:text-rose-300'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider font-mono">
                      CLASSIFICATION: {checkResult.classification}
                    </span>
                    {checkResult.classification === 'AUTONOMOUS' ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                    ) : checkResult.classification === 'REQUIRES_APPROVAL' ? (
                      <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                    ) : (
                      <XCircle className="w-4 h-4 text-rose-600 dark:text-rose-400" />
                    )}
                  </div>
                  <p className="text-xs leading-relaxed">{checkResult.rationale}</p>
                </div>
              )}
            </div>

            {/* Action Classification Legend */}
            <div className="p-5 rounded-2xl bg-white dark:bg-slate-900/50 border border-slate-200 dark:border-slate-800 space-y-3 shadow-sm">
              <h4 className="text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                Enterprise Classification Standard
              </h4>
              <div className="grid grid-cols-3 gap-2 text-xs">
                <div className="p-2.5 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-700 dark:text-emerald-300">
                  <div className="font-bold">AUTONOMOUS</div>
                  <p className="text-[11px] text-emerald-600/80 dark:text-emerald-400/80 mt-0.5">Executes without delay within policy envelope.</p>
                </div>
                <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-700 dark:text-amber-300">
                  <div className="font-bold">REQUIRES APPROVAL</div>
                  <p className="text-[11px] text-amber-600/80 dark:text-amber-400/80 mt-0.5">Dispatches human approval request before PO.</p>
                </div>
                <div className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-700 dark:text-rose-300">
                  <div className="font-bold">BLOCKED</div>
                  <p className="text-[11px] text-rose-600/80 dark:text-rose-400/80 mt-0.5">Zero permission. Strict tenant and role isolation.</p>
                </div>
              </div>
            </div>
          </div>

          {/* Right: Allowed Tools vs Blocked Operations */}
          <div className="lg:col-span-6 space-y-6">
            <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 space-y-4 shadow-sm">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Terminal className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                  Authorized Toolset ({activeAgent.allowed_tools?.length || 0})
                </h3>
                <span className="text-xs text-slate-500 font-mono">Whitelisted Only</span>
              </div>

              <div className="space-y-1.5">
                {(activeAgent.allowed_tools || []).map((t, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs font-mono"
                  >
                    <span className="text-emerald-600 dark:text-emerald-400 flex items-center gap-2">
                      <CheckCircle2 className="w-3.5 h-3.5" />
                      {t}
                    </span>
                    <span className="text-[10px] text-slate-500 uppercase">Authorized</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="p-6 rounded-2xl bg-white dark:bg-slate-900/70 border border-slate-200 dark:border-slate-800 space-y-4 shadow-sm">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                  <Lock className="w-5 h-5 text-rose-600 dark:text-rose-400" />
                  Prohibited Operations ({activeAgent.blocked_operations?.length || 0})
                </h3>
                <span className="text-xs text-rose-600 dark:text-rose-400 font-mono">Security Barrier</span>
              </div>

              <div className="space-y-1.5">
                {(activeAgent.blocked_operations || []).map((b, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs font-mono"
                  >
                    <span className="text-rose-600 dark:text-rose-400 flex items-center gap-2">
                      <XCircle className="w-3.5 h-3.5" />
                      {b}
                    </span>
                    <span className="text-[10px] text-rose-500 uppercase">Forbidden</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
