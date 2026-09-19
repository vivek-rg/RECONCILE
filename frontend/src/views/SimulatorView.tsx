import React, { useState, useEffect } from 'react';
import {
  TrendingUp,
  AlertOctagon,
  Zap,
  Layers,
  Sparkles,
  ArrowRight,
  Sliders,
  CheckCircle2,
  BarChart3,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  AreaChart,
  Area,
} from 'recharts';
import { api } from '../api/client';
import { Recommendation, Supplier } from '../types';
import { useTheme } from '../context/ThemeContext';

interface SimulatorViewProps {
  suppliers: Supplier[];
  onRecommendationGenerated: (rec: Recommendation) => void;
}

export const SimulatorView: React.FC<SimulatorViewProps> = ({
  suppliers,
  onRecommendationGenerated,
}) => {
  const { theme } = useTheme();
  const isDark = theme === 'dark';

  const [selectedScenario, setSelectedScenario] = useState<
    'PRICE_SHOCK' | 'DISRUPTION' | 'DEMAND_SURGE' | 'CONCENTRATION'
  >('PRICE_SHOCK');

  // Interactive Sliders State
  const [priceIncreasePct, setPriceIncreasePct] = useState(25);
  const [disruptionDays, setDisruptionDays] = useState(30);
  const [demandSurgePct, setDemandSurgePct] = useState(45);
  const [maxAllowedSharePct, setMaxAllowedSharePct] = useState(65);
  const [targetSupplierId, setTargetSupplierId] = useState('SUP-001');

  const [costWeight, setCostWeight] = useState(0.40);
  const [riskWeight, setRiskWeight] = useState(0.35);
  const leadTimeWeight = 0.25;

  const [isRunning, setIsRunning] = useState(false);
  const [lastGenerated, setLastGenerated] = useState<Recommendation | null>(null);
  const [activeTab, setActiveTab] = useState<'allocation' | 'tradeoffs' | 'sensitivity'>('allocation');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (suppliers.length > 0 && (!targetSupplierId || !suppliers.find(s => s.code === targetSupplierId))) {
      setTargetSupplierId(suppliers[0].code);
    }
  }, [suppliers, targetSupplierId]);

  const handleRunSimulation = async () => {
    setIsRunning(true);
    setErrorMsg(null);
    try {
      let params: Record<string, any> = {
        weight_cost: costWeight,
        weight_risk: riskWeight,
        weight_lead_time: leadTimeWeight,
      };

      let title = '';
      if (selectedScenario === 'PRICE_SHOCK') {
        params = {
          ...params,
          supplier_id: targetSupplierId,
          price_increase_percentage: priceIncreasePct,
          product_ids: ['PROD-001'],
        };
        title = `Price Shock Mitigation: ${priceIncreasePct}% increase on ${targetSupplierId}`;
      } else if (selectedScenario === 'DISRUPTION') {
        params = {
          ...params,
          disrupted_supplier_id: targetSupplierId,
          expected_duration_days: disruptionDays,
        };
        title = `Supplier Disruption Continuity: ${disruptionDays}-Day Outage (${targetSupplierId})`;
      } else if (selectedScenario === 'DEMAND_SURGE') {
        params = {
          ...params,
          surge_percentage: demandSurgePct,
          duration_days: 30,
        };
        title = `Demand Surge Allocation: +${demandSurgePct}% Volume Expansion`;
      } else {
        params = {
          ...params,
          supplier_id: targetSupplierId,
          max_allowed_share_pct: maxAllowedSharePct,
        };
        title = `Concentration De-Risking: Reallocating ${targetSupplierId} (≤${maxAllowedSharePct}% single-source cap)`;
      }

      const rec = await api.generateRecommendation(selectedScenario, params, title);
      setLastGenerated(rec);
      onRecommendationGenerated(rec);
    } catch (err: any) {
      setErrorMsg(err.message || 'Simulation failed');
    } finally {
      setIsRunning(false);
    }
  };

  const scenarios = [
    {
      id: 'PRICE_SHOCK' as const,
      title: 'Scenario 1: Supplier Price Shock',
      desc: 'Primary semiconductor supplier announces sudden price increase. Optimizer redistributes volume across second-sources.',
      icon: TrendingUp,
      badge: 'Cost Inflation',
      color: 'amber',
    },
    {
      id: 'DISRUPTION' as const,
      title: 'Scenario 2: Supplier Disruption',
      desc: 'Severe typhoon shuts down port facilities. Schedules emergency air freight and re-routes allocation.',
      icon: AlertOctagon,
      badge: 'Facility Outage',
      color: 'rose',
    },
    {
      id: 'DEMAND_SURGE' as const,
      title: 'Scenario 3: Demand Surge',
      desc: 'Sudden +45% spike in enterprise vehicle orders. Solves multi-vendor capacity limits, MOQs, and buffer stock.',
      icon: Zap,
      badge: 'Surge Buffer',
      color: 'cyan',
    },
    {
      id: 'CONCENTRATION' as const,
      title: 'Scenario 4: Supplier Concentration',
      desc: '82% single-source concentration detected. Enforces strict <=65% corporate allocation ceiling.',
      icon: Layers,
      badge: 'Governance Cap',
      color: 'indigo',
    },
  ];

  // Dynamic Chart Data based on current scenario & optimization
  const allocationChartData = [
    {
      supplier: 'SUP-001 (TSMC)',
      Baseline: selectedScenario === 'CONCENTRATION' ? 82 : selectedScenario === 'PRICE_SHOCK' ? 70 : 60,
      Optimized: selectedScenario === 'DISRUPTION' ? 0 : 35,
    },
    {
      supplier: 'SUP-002 (Samsung)',
      Baseline: 15,
      Optimized: selectedScenario === 'PRICE_SHOCK' ? 40 : 35,
    },
    {
      supplier: 'SUP-003 (GlobalFoundries)',
      Baseline: 10,
      Optimized: selectedScenario === 'DISRUPTION' ? 45 : 20,
    },
    {
      supplier: 'SUP-005 (SMIC)',
      Baseline: 5,
      Optimized: 10,
    },
  ];

  const radarChartData = [
    { subject: 'Procurement Cost', Baseline: 40, Balanced: 85, AggressiveCost: 95, Resilience: 60 },
    { subject: 'Risk Reduction', Baseline: 30, Balanced: 80, AggressiveCost: 55, Resilience: 95 },
    { subject: 'Lead Time Speed', Baseline: 60, Balanced: 75, AggressiveCost: 60, Resilience: 92 },
    { subject: 'Capacity Buffer', Baseline: 45, Balanced: 88, AggressiveCost: 70, Resilience: 90 },
    { subject: 'ESG Score', Baseline: 70, Balanced: 85, AggressiveCost: 65, Resilience: 90 },
    { subject: 'Governance Compliance', Baseline: 50, Balanced: 100, AggressiveCost: 80, Resilience: 100 },
  ];

  const sensitivityChartData = [
    { param: '10%', BaselineCost: 100000, OptimizedCost: 92000, Savings: 8000 },
    { param: '20%', BaselineCost: 110000, OptimizedCost: 96000, Savings: 14000 },
    { param: '30%', BaselineCost: 120000, OptimizedCost: 99000, Savings: 21000 },
    { param: '40%', BaselineCost: 130000, OptimizedCost: 103000, Savings: 27000 },
    { param: '50%', BaselineCost: 140000, OptimizedCost: 107000, Savings: 33000 },
  ];

  const tooltipStyle = {
    backgroundColor: isDark ? '#0f172a' : '#ffffff',
    borderColor: isDark ? '#334155' : '#e2e8f0',
    borderRadius: '8px',
    color: isDark ? '#ffffff' : '#0f172a',
    fontSize: '12px',
    boxShadow: isDark ? 'none' : '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
          Scenario Simulator UI & Real-Time Dynamic Visualization
        </h1>
        <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">
          Explore supply chain disruption vectors with interactive parameter sliders, multi-objective trade-off radars, and real-time optimization simulation traces.
        </p>
      </div>

      {/* 4 Core Scenario Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {scenarios.map((sc) => {
          const Icon = sc.icon;
          const isSelected = selectedScenario === sc.id;
          return (
            <div
              key={sc.id}
              onClick={() => setSelectedScenario(sc.id)}
              className={`p-4 rounded-xl border cursor-pointer transition-all flex flex-col justify-between ${
                isSelected
                  ? 'bg-cyan-50 dark:bg-slate-850 border-cyan-500 shadow-lg shadow-cyan-500/10 ring-1 ring-cyan-500'
                  : 'bg-white dark:bg-slate-900/80 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 glass-panel glass-panel-hover'
              }`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-cyan-700 dark:text-cyan-400 font-semibold border border-slate-200 dark:border-slate-700">
                    {sc.badge}
                  </span>
                  <div
                    className={`p-2 rounded-lg ${
                      isSelected ? 'bg-cyan-500 text-white dark:text-slate-950 font-bold' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                    }`}
                  >
                    <Icon className="w-4 h-4" />
                  </div>
                </div>
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white mt-3">{sc.title}</h3>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1.5 leading-relaxed">{sc.desc}</p>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between text-xs">
                <span className={`font-medium ${isSelected ? 'text-cyan-600 dark:text-cyan-400 font-bold' : 'text-slate-500'}`}>
                  {isSelected ? 'Active Configuration' : 'Select Scenario'}
                </span>
                {isSelected && <CheckCircle2 className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />}
              </div>
            </div>
          );
        })}
      </div>

      {/* Controls & Configuration */}
      <div className="p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 glass-panel space-y-6 shadow-sm">
        <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            <Sliders className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
            <span>Interactive Disruption & Objective Calibration</span>
          </div>
          <span className="text-xs text-slate-500 dark:text-slate-400 font-mono">
            Digital Twin Optimization Engine
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 text-xs">
          {/* Col 1: Target Supplier */}
          <div className="space-y-2">
            <label className="text-slate-700 dark:text-slate-300 font-medium block">
              Shocked / Target Supplier
            </label>
            <select
              value={targetSupplierId}
              onChange={(e) => setTargetSupplierId(e.target.value)}
              className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 text-slate-900 dark:text-white text-xs focus:outline-none focus:border-cyan-500"
            >
              {suppliers.map((s) => (
                <option key={s.id} value={s.code}>
                  {s.code} - {s.name} ({s.country})
                </option>
              ))}
            </select>
            <div className="text-[11px] text-slate-500">
              Select primary vendor subject to stress conditions.
            </div>
          </div>

          {/* Col 2: Magnitude Slider */}
          <div className="space-y-2">
            {selectedScenario === 'PRICE_SHOCK' && (
              <>
                <div className="flex justify-between text-slate-700 dark:text-slate-300">
                  <span>Price Shock Magnitude</span>
                  <span className="font-mono text-amber-600 dark:text-amber-400 font-bold">+{priceIncreasePct}%</span>
                </div>
                <input
                  type="range"
                  min="5"
                  max="60"
                  step="5"
                  value={priceIncreasePct}
                  onChange={(e) => setPriceIncreasePct(Number(e.target.value))}
                  className="w-full accent-amber-500 bg-slate-200 dark:bg-slate-800 rounded-lg h-2"
                />
                <div className="text-[11px] text-slate-500">
                  Unit cost shock applied to primary supplier.
                </div>
              </>
            )}

            {selectedScenario === 'DISRUPTION' && (
              <>
                <div className="flex justify-between text-slate-700 dark:text-slate-300">
                  <span>Outage Duration</span>
                  <span className="font-mono text-rose-600 dark:text-rose-400 font-bold">{disruptionDays} Days</span>
                </div>
                <input
                  type="range"
                  min="7"
                  max="90"
                  step="1"
                  value={disruptionDays}
                  onChange={(e) => setDisruptionDays(Number(e.target.value))}
                  className="w-full accent-rose-500 bg-slate-200 dark:bg-slate-800 rounded-lg h-2"
                />
                <div className="text-[11px] text-slate-500">
                  Expected facility downtime and port closure.
                </div>
              </>
            )}

            {selectedScenario === 'DEMAND_SURGE' && (
              <>
                <div className="flex justify-between text-slate-700 dark:text-slate-300">
                  <span>Surge Expansion</span>
                  <span className="font-mono text-cyan-600 dark:text-cyan-400 font-bold">+{demandSurgePct}%</span>
                </div>
                <input
                  type="range"
                  min="10"
                  max="100"
                  step="5"
                  value={demandSurgePct}
                  onChange={(e) => setDemandSurgePct(Number(e.target.value))}
                  className="w-full accent-cyan-500 bg-slate-200 dark:bg-slate-800 rounded-lg h-2"
                />
                <div className="text-[11px] text-slate-500">
                  Sudden unplanned volume surge across SKUs.
                </div>
              </>
            )}

            {selectedScenario === 'CONCENTRATION' && (
              <>
                <div className="flex justify-between text-slate-700 dark:text-slate-300">
                  <span>Single-Source Policy Cap</span>
                  <span className="font-mono text-cyan-600 dark:text-cyan-400 font-bold">&le;{maxAllowedSharePct}%</span>
                </div>
                <input
                  type="range"
                  min="40"
                  max="80"
                  step="5"
                  value={maxAllowedSharePct}
                  onChange={(e) => setMaxAllowedSharePct(Number(e.target.value))}
                  className="w-full accent-cyan-500 bg-slate-200 dark:bg-slate-800 rounded-lg h-2"
                />
                <div className="text-[11px] text-slate-500">
                  Enforces strict maximum single-source volume ceiling.
                </div>
              </>
            )}
          </div>

          {/* Col 3: Objective Weighting */}
          <div className="space-y-2">
            <div className="flex justify-between text-slate-700 dark:text-slate-300">
              <span>Cost vs Risk Balance</span>
              <span className="font-mono text-emerald-600 dark:text-emerald-400 font-semibold">
                {(costWeight * 100).toFixed(0)}% / {(riskWeight * 100).toFixed(0)}%
              </span>
            </div>
            <input
              type="range"
              min="0.1"
              max="0.8"
              step="0.05"
              value={costWeight}
              onChange={(e) => {
                const cw = Number(e.target.value);
                setCostWeight(cw);
                setRiskWeight(Number((1.0 - cw - leadTimeWeight).toFixed(2)));
              }}
              className="w-full accent-emerald-500 bg-slate-200 dark:bg-slate-800 rounded-lg h-2"
            />
            <div className="text-[11px] text-slate-500">
              Weighting between procurement savings and network risk.
            </div>
          </div>

          {/* Col 4: Action Button */}
          <div className="flex flex-col justify-end">
            <button
              onClick={handleRunSimulation}
              disabled={isRunning}
              className="w-full py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-lg shadow-cyan-500/25 transition-all disabled:opacity-50"
            >
              <Sparkles className={`w-4 h-4 ${isRunning ? 'animate-spin' : ''}`} />
              <span>{isRunning ? 'Running Optimization Engine...' : 'Run Optimization Simulation'}</span>
              {!isRunning && <ArrowRight className="w-4 h-4" />}
            </button>
            {errorMsg && <div className="text-[11px] text-rose-500 mt-1.5 truncate">{errorMsg}</div>}
          </div>
        </div>
      </div>

      {/* Latest Optimization Run Banner if populated */}
      {lastGenerated && (
        <div className="p-4 rounded-xl bg-gradient-to-r from-cyan-500/15 via-indigo-500/10 to-transparent border border-cyan-500/30 flex items-center justify-between shadow-sm">
          <div>
            <div className="flex items-center gap-2">
              <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-cyan-500/20 text-cyan-700 dark:text-cyan-400 border border-cyan-500/30">
                SOLVED OPTIMAL
              </span>
              <span className="text-xs font-bold text-slate-900 dark:text-white">{lastGenerated.title}</span>
            </div>
            <div className="text-xs text-slate-600 dark:text-slate-300 mt-1 flex items-center gap-4 font-mono">
              <span>Savings: <strong className="text-emerald-600 dark:text-emerald-400">+₹{lastGenerated.estimated_savings.toLocaleString()}</strong></span>
              <span>Risk Delta: <strong className="text-cyan-600 dark:text-cyan-400">{lastGenerated.risk_score_delta.toFixed(1)} pts</strong></span>
              <span>Confidence: <strong className="text-indigo-600 dark:text-indigo-300">{(lastGenerated.confidence_score * 100).toFixed(0)}%</strong></span>
            </div>
          </div>
          <span className="text-xs text-cyan-600 dark:text-cyan-400 font-semibold font-mono">
            3 Candidate Alternatives Available →
          </span>
        </div>
      )}

      {/* Visual Analytics Deep Dive */}
      <div className="p-6 rounded-xl bg-white dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 glass-panel space-y-6 shadow-sm">
        {/* Visualization Tabs */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-4">
          <div className="flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-cyan-600 dark:text-cyan-400" />
            <span className="text-sm font-bold text-slate-900 dark:text-white">Dynamic Optimization Analytics</span>
          </div>

          <div className="flex items-center gap-1.5 p-1 rounded-lg bg-slate-100 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
            <button
              onClick={() => setActiveTab('allocation')}
              className={`px-3 py-1 rounded-md text-xs font-medium transition-all ${
                activeTab === 'allocation'
                  ? 'bg-cyan-500 text-white dark:text-slate-950 font-bold shadow-sm'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              Volume Allocation Split (%)
            </button>
            <button
              onClick={() => setActiveTab('tradeoffs')}
              className={`px-3 py-1 rounded-md text-xs font-medium transition-all ${
                activeTab === 'tradeoffs'
                  ? 'bg-cyan-500 text-white dark:text-slate-950 font-bold shadow-sm'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              Multi-Objective Trade-Off Radar
            </button>
            <button
              onClick={() => setActiveTab('sensitivity')}
              className={`px-3 py-1 rounded-md text-xs font-medium transition-all ${
                activeTab === 'sensitivity'
                  ? 'bg-cyan-500 text-white dark:text-slate-950 font-bold shadow-sm'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              Sensitivity Curve
            </button>
          </div>
        </div>

        {/* Chart View 1: Allocation Split */}
        {activeTab === 'allocation' && (
          <div className="space-y-3">
            <div className="text-xs text-slate-600 dark:text-slate-400">
              Comparison between <span className="text-slate-900 dark:text-slate-200 font-semibold">Baseline Allocation</span> vs <span className="text-cyan-600 dark:text-cyan-400 font-semibold">Optimized Allocation</span> across suppliers.
            </div>
            <div className="h-72 w-full pt-2">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={allocationChartData} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={isDark ? '#1e293b' : '#f1f5f9'} />
                  <XAxis dataKey="supplier" stroke={isDark ? '#64748b' : '#94a3b8'} tick={{ fill: isDark ? '#94a3b8' : '#64748b', fontSize: 11 }} />
                  <YAxis stroke={isDark ? '#64748b' : '#94a3b8'} tick={{ fill: isDark ? '#94a3b8' : '#64748b', fontSize: 11 }} unit="%" />
                  <Tooltip contentStyle={tooltipStyle} />
                  <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                  <Bar dataKey="Baseline" fill={isDark ? '#64748b' : '#94a3b8'} radius={[4, 4, 0, 0]} name="Baseline Allocation %" />
                  <Bar dataKey="Optimized" fill="#06b6d4" radius={[4, 4, 0, 0]} name="Optimized Allocation %" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Chart View 2: Multi-Objective Trade-Off Radar */}
        {activeTab === 'tradeoffs' && (
          <div className="space-y-3">
            <div className="text-xs text-slate-600 dark:text-slate-400">
              Multi-criteria performance comparison across the 3 Candidate Alternatives (Strategy A, B, C) vs Baseline.
            </div>
            <div className="h-80 w-full flex items-center justify-center">
              <ResponsiveContainer width="100%" height="100%">
                <RadarChart outerRadius={110} data={radarChartData}>
                  <PolarGrid stroke={isDark ? '#334155' : '#e2e8f0'} />
                  <PolarAngleAxis dataKey="subject" stroke={isDark ? '#94a3b8' : '#64748b'} tick={{ fill: isDark ? '#cbd5e1' : '#475569', fontSize: 11 }} />
                  <PolarRadiusAxis stroke={isDark ? '#475569' : '#cbd5e1'} angle={30} domain={[0, 100]} />
                  <Radar name="Baseline (Status Quo)" dataKey="Baseline" stroke="#64748b" fill="#64748b" fillOpacity={0.2} />
                  <Radar name="Strategy A (Balanced)" dataKey="Balanced" stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.35} />
                  <Radar name="Strategy B (Low Cost)" dataKey="AggressiveCost" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.2} />
                  <Radar name="Strategy C (Resilience)" dataKey="Resilience" stroke="#10b981" fill="#10b981" fillOpacity={0.25} />
                  <Legend wrapperStyle={{ fontSize: '11px', paddingTop: '10px' }} />
                  <Tooltip contentStyle={tooltipStyle} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Chart View 3: Sensitivity Curve */}
        {activeTab === 'sensitivity' && (
          <div className="space-y-3">
            <div className="text-xs text-slate-600 dark:text-slate-400">
              Procurement expenditure and realized savings as disruption intensity scales from 10% to 50%.
            </div>
            <div className="h-72 w-full pt-2">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={sensitivityChartData} margin={{ top: 20, right: 30, left: 0, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={isDark ? '#1e293b' : '#f1f5f9'} />
                  <XAxis dataKey="param" stroke={isDark ? '#64748b' : '#94a3b8'} tick={{ fill: isDark ? '#94a3b8' : '#64748b', fontSize: 11 }} />
                  <YAxis stroke={isDark ? '#64748b' : '#94a3b8'} tick={{ fill: isDark ? '#94a3b8' : '#64748b', fontSize: 11 }} tickFormatter={(v) => `$${v / 1000}k`} />
                  <Tooltip contentStyle={tooltipStyle} formatter={(val: any) => [`$${Number(val).toLocaleString()}`, '']} />
                  <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />
                  <Area type="monotone" dataKey="BaselineCost" stroke="#f43f5e" fill="#f43f5e" fillOpacity={0.15} name="Unmitigated Spend ($)" />
                  <Area type="monotone" dataKey="OptimizedCost" stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.25} name="Reconcile Spend ($)" />
                  <Area type="monotone" dataKey="Savings" stroke="#10b981" fill="#10b981" fillOpacity={0.35} name="Realized Savings ($)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
