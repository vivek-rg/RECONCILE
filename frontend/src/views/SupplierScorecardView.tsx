import React, { useState, useEffect } from 'react';
import { api } from '../api/client';
import { formatPercentageValue } from '../utils/format';
import {
  SupplierScorecard,
  PriorityWeights,
  SupplierOnboardingItem,
} from '../types';

interface SupplierScorecardViewProps {
  orgId: string;
}

export const SupplierScorecardView: React.FC<SupplierScorecardViewProps> = ({ orgId }) => {
  const [activeTab, setActiveTab] = useState<'scorecards' | 'weights' | 'concentration' | 'onboarding'>('scorecards');
  
  // Scorecard State
  const [scorecards, setScorecards] = useState<SupplierScorecard[]>([]);
  const [loadingScorecards, setLoadingScorecards] = useState<boolean>(true);
  const [expandedSupplier, setExpandedSupplier] = useState<string | null>(null);

  // Priority Weights State
  const [weights, setWeights] = useState<PriorityWeights>({
    weight_price: 0.30,
    weight_reliability: 0.25,
    weight_lead_time: 0.15,
    weight_capacity: 0.10,
    weight_quality: 0.10,
    weight_logistics: 0.05,
    weight_risk: 0.05,
    weight_switching_cost: 0.00,
  });
  const [recalculating, setRecalculating] = useState<boolean>(false);
  const [recalculatedRankings, setRecalculatedRankings] = useState<Record<string, any>>({});
  const [weightsSuccessMsg, setWeightsSuccessMsg] = useState<string | null>(null);

  // Concentration & Switching Cost State
  const [concentrations, setConcentrations] = useState<any[]>([]);
  const [componentsList, setComponentsList] = useState<any[]>([]);
  const [selectedCompForSwitching, setSelectedCompForSwitching] = useState<string>('');
  const [switchingCostData, setSwitchingCostData] = useState<any>(null);
  const [loadingSwitching, setLoadingSwitching] = useState<boolean>(false);

  // Onboarding State
  const [onboardingRequests, setOnboardingRequests] = useState<SupplierOnboardingItem[]>([]);
  const [loadingOnboarding, setLoadingOnboarding] = useState<boolean>(false);
  const [showInviteModal, setShowInviteModal] = useState<boolean>(false);
  const [inviteForm, setInviteForm] = useState({
    company_name: '',
    contact_email: '',
    category: 'Displays',
    location: 'Bangalore, India',
    capacity_monthly: 50000,
    moq: 1000,
    lead_time_days: 10,
    certifications: 'ISO-9001, RoHS, IATF-16949',
  });

  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Load Scorecards & Initial Data
  useEffect(() => {
    loadScorecards();
    loadWeights();
    loadConcentration();
    loadComponents();
    loadOnboarding();
  }, [orgId]);

  const loadScorecards = async () => {
    setLoadingScorecards(true);
    try {
      const res = await api.getSupplierScorecards(orgId);
      setScorecards(res.scorecards || []);
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to load scorecards');
    } finally {
      setLoadingScorecards(false);
    }
  };

  const loadWeights = async () => {
    try {
      const res = await api.getPriorityWeights(orgId);
      if (res.weights) {
        setWeights(res.weights);
      }
    } catch (err: any) {
      console.error('Failed to load weights', err);
    }
  };

  const loadConcentration = async () => {
    try {
      const res = await api.getConcentrationAnalysis(orgId, 70.0);
      setConcentrations(res.components_concentration || []);
    } catch (err: any) {
      console.error('Failed to load concentration', err);
    }
  };

  const loadComponents = async () => {
    try {
      const res = await api.getComponents();
      const list = res || [];
      setComponentsList(list);
      if (list.length > 0 && !selectedCompForSwitching) {
        setSelectedCompForSwitching(list[0].id);
        fetchSwitchingCosts(list[0].id);
      }
    } catch (err: any) {
      console.error('Failed to load components', err);
    }
  };

  const fetchSwitchingCosts = async (compId: string) => {
    setLoadingSwitching(true);
    try {
      const res = await api.getSwitchingCosts(compId);
      setSwitchingCostData(res);
    } catch (err: any) {
      console.error('Failed to load switching costs', err);
    } finally {
      setLoadingSwitching(false);
    }
  };

  const loadOnboarding = async () => {
    setLoadingOnboarding(true);
    try {
      const res = await api.getOnboardingRequests(orgId);
      setOnboardingRequests(res.requests || []);
    } catch (err: any) {
      console.error('Failed to load onboarding requests', err);
    } finally {
      setLoadingOnboarding(false);
    }
  };

  // Weight Sliders Handler
  const handleWeightChange = (key: keyof PriorityWeights, val: number) => {
    setWeights((prev) => ({
      ...prev,
      [key]: Math.max(0, Math.min(1, val)),
    }));
  };

  const applyPreset = (preset: 'cost' | 'resilience' | 'lead_time' | 'balanced') => {
    if (preset === 'cost') {
      setWeights({
        weight_price: 0.60,
        weight_reliability: 0.15,
        weight_lead_time: 0.10,
        weight_capacity: 0.05,
        weight_quality: 0.05,
        weight_logistics: 0.05,
        weight_risk: 0.00,
        weight_switching_cost: 0.00,
      });
    } else if (preset === 'resilience') {
      setWeights({
        weight_price: 0.15,
        weight_reliability: 0.35,
        weight_lead_time: 0.10,
        weight_capacity: 0.15,
        weight_quality: 0.10,
        weight_logistics: 0.05,
        weight_risk: 0.10,
        weight_switching_cost: 0.00,
      });
    } else if (preset === 'lead_time') {
      setWeights({
        weight_price: 0.20,
        weight_reliability: 0.20,
        weight_lead_time: 0.40,
        weight_capacity: 0.10,
        weight_quality: 0.05,
        weight_logistics: 0.05,
        weight_risk: 0.00,
        weight_switching_cost: 0.00,
      });
    } else {
      setWeights({
        weight_price: 0.30,
        weight_reliability: 0.25,
        weight_lead_time: 0.15,
        weight_capacity: 0.10,
        weight_quality: 0.10,
        weight_logistics: 0.05,
        weight_risk: 0.05,
        weight_switching_cost: 0.00,
      });
    }
  };

  const handleRecalculateMCDA = async () => {
    setRecalculating(true);
    setWeightsSuccessMsg(null);
    setErrorMsg(null);
    try {
      const payload = {
        org_id: orgId,
        ...weights,
      };
      const res = await api.updatePriorityWeights(payload);
      setRecalculatedRankings(res.rankings_by_component || {});
      setWeightsSuccessMsg('MCDA supplier rankings updated and audited successfully across all components.');
      loadScorecards();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to update priority weights');
    } finally {
      setRecalculating(false);
    }
  };

  const handleReviewOnboarding = async (reqId: string, decision: 'approved' | 'rejected') => {
    try {
      await api.reviewOnboardingRequest(reqId, {
        decision,
        review_notes: `Manual audit decision made by procurement manager: ${decision.toUpperCase()}.`,
      });
      loadOnboarding();
      loadScorecards();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to review request');
    }
  };

  const handleSubmitOnboarding = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.submitOnboardingRequest({
        buyer_org_id: orgId,
        company_name: inviteForm.company_name,
        contact_email: inviteForm.contact_email,
        category: inviteForm.category,
        location: inviteForm.location,
        capacity_monthly: Number(inviteForm.capacity_monthly),
        moq: Number(inviteForm.moq),
        lead_time_days: Number(inviteForm.lead_time_days),
        certifications: inviteForm.certifications.split(',').map((c) => c.trim()),
      });
      setShowInviteModal(false);
      setInviteForm({
        company_name: '',
        contact_email: '',
        category: 'Displays',
        location: 'Bangalore, India',
        capacity_monthly: 50000,
        moq: 1000,
        lead_time_days: 10,
        certifications: 'ISO-9001, RoHS, IATF-16949',
      });
      loadOnboarding();
    } catch (err: any) {
      setErrorMsg(err.message || 'Failed to submit onboarding request');
    }
  };

  const totalWeightSum = Object.values(weights).reduce((acc, curr) => acc + curr, 0);

  return (
    <div className="space-y-6 animate-fade-in pb-12">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-slate-900/60 p-6 rounded-2xl border border-slate-800">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <h1 className="text-2xl font-bold text-white tracking-tight">
              Supplier Performance Scorecards & Intelligence
            </h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-mono bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              AUDITED METRICS
            </span>
          </div>
          <p className="text-sm text-slate-400">
            Real-time OTIF calculation, multi-factor MCDA dynamic weighting, single-source risk, and itemized switching economics.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowInviteModal(true)}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/20 flex items-center gap-2 transition"
          >
            <span>➕</span> Invite New Supplier
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 flex items-start gap-3">
          <span className="text-lg">⚠️</span>
          <div>
            <p className="font-semibold text-rose-200">Error</p>
            <p className="text-xs">{errorMsg}</p>
          </div>
        </div>
      )}

      {/* Tabs Navigation */}
      <div className="flex border-b border-slate-800 gap-6 text-sm font-medium">
        {[
          { id: 'scorecards', label: 'Scorecards & Health', icon: '🎯' },
          { id: 'weights', label: 'MCDA Decision Weights', icon: '🎚️' },
          { id: 'concentration', label: 'Concentration & Switching', icon: '🛡️' },
          { id: 'onboarding', label: 'Onboarding Pipeline', icon: '📋' },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id as any)}
            className={`pb-3.5 flex items-center gap-2 transition-all relative ${
              activeTab === t.id
                ? 'text-indigo-400 font-semibold border-b-2 border-indigo-500'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <span>{t.icon}</span>
            <span>{t.label}</span>
          </button>
        ))}
      </div>

      {/* TAB 1: SCORECARDS & HEALTH */}
      {activeTab === 'scorecards' && (
        <div className="space-y-4">
          {loadingScorecards ? (
            <div className="p-12 text-center text-slate-500 text-sm">Loading audited supplier metrics...</div>
          ) : scorecards.length === 0 ? (
            <div className="p-12 text-center text-slate-500 text-sm border border-slate-800 rounded-2xl bg-slate-900/30">
              No supplier scorecards recorded yet.
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4">
              {scorecards.map((s) => {
                const isExpanded = expandedSupplier === s.supplier_profile_id;
                const healthColor =
                  s.health_status === 'healthy'
                    ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                    : s.health_status === 'watch'
                    ? 'bg-amber-500/10 text-amber-400 border-amber-500/30'
                    : 'bg-rose-500/10 text-rose-400 border-rose-500/30';

                return (
                  <div
                    key={s.supplier_profile_id}
                    className="border border-slate-800 rounded-2xl bg-slate-900/40 p-5 hover:border-slate-700 transition"
                  >
                    <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                      {/* Left: Supplier Info */}
                      <div className="flex items-center gap-4">
                        <div className="w-12 h-12 rounded-xl bg-slate-800 border border-slate-700 flex items-center justify-center text-lg font-bold text-slate-300">
                          {s.name.charAt(0)}
                        </div>
                        <div>
                          <div className="flex items-center gap-2">
                            <h3 className="text-base font-bold text-white">{s.name}</h3>
                            <span className={`text-[10px] uppercase font-mono px-2 py-0.5 rounded-full border ${healthColor}`}>
                              {s.health_status.toUpperCase()}
                            </span>
                            <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-400 border border-slate-700">
                              {s.tier}
                            </span>
                          </div>
                          <div className="text-xs text-slate-400 mt-1 flex items-center gap-3">
                            <span>📍 {s.location}</span>
                            <span>📦 {s.category}</span>
                            <span>🏛️ Fin. Stability: {s.financial_stability_score != null ? formatPercentageValue(s.financial_stability_score, 0) : '—'}</span>
                          </div>
                        </div>
                      </div>

                      {/* Middle: Calculated Metrics */}
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 bg-slate-950/60 p-3 rounded-xl border border-slate-800/80">
                        <div>
                          <div className="text-[10px] uppercase text-slate-500 font-mono">OTIF Rate</div>
                          <div className="text-sm font-bold text-white font-mono mt-0.5">
                            {s.current_metrics?.otif_rate_percent != null ? `${s.current_metrics.otif_rate_percent.toFixed(1)}%` : '—'}
                          </div>
                          <div className="w-16 bg-slate-800 h-1 rounded-full mt-1 overflow-hidden">
                            <div
                              className="bg-emerald-500 h-full rounded-full"
                              style={{ width: `${s.current_metrics?.otif_rate_percent ?? 0}%` }}
                            />
                          </div>
                        </div>

                        <div>
                          <div className="text-[10px] uppercase text-slate-500 font-mono">Quality Rejection</div>
                          <div className="text-sm font-bold text-white font-mono mt-0.5">
                            {s.current_metrics?.quality_rejection_rate_percent != null ? `${s.current_metrics.quality_rejection_rate_percent.toFixed(2)}%` : '—'}
                          </div>
                          <div className="text-[10px] text-slate-500 mt-0.5">Defect tolerance &lt;1%</div>
                        </div>

                        <div>
                          <div className="text-[10px] uppercase text-slate-500 font-mono">Avg Delay Days</div>
                          <div className="text-sm font-bold text-white font-mono mt-0.5">
                            {s.current_metrics?.avg_delay_days != null ? `${s.current_metrics.avg_delay_days.toFixed(1)} d` : '—'}
                          </div>
                          <div className="text-[10px] text-slate-500 mt-0.5">Over last 90 days</div>
                        </div>

                        <div>
                          <div className="text-[10px] uppercase text-slate-500 font-mono">Response Time</div>
                          <div className="text-sm font-bold text-white font-mono mt-0.5">
                            {s.current_metrics?.response_time_hours != null ? `${s.current_metrics.response_time_hours.toFixed(0)} hrs` : '—'}
                          </div>
                          <div className="text-[10px] text-slate-500 mt-0.5">RFQ responsiveness</div>
                        </div>
                      </div>

                      {/* Right: Expand Toggle */}
                      <div>
                        <button
                          onClick={() => setExpandedSupplier(isExpanded ? null : s.supplier_profile_id)}
                          className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium border border-slate-700 flex items-center gap-1.5 transition"
                        >
                          <span>{isExpanded ? 'Hide History' : 'View Trends'}</span>
                          <span>{isExpanded ? '▲' : '▼'}</span>
                        </button>
                      </div>
                    </div>

                    {/* Expandable Historical Trends */}
                    {isExpanded && (
                      <div className="mt-4 pt-4 border-t border-slate-800/80 space-y-3">
                        <div className="flex items-center justify-between">
                          <h4 className="text-xs font-semibold text-slate-300 uppercase tracking-wider font-mono">
                            Deterministic Quarterly Performance Records
                          </h4>
                          {s.health_reasons && s.health_reasons.length > 0 && (
                            <div className="text-xs text-amber-400 font-mono">
                              Health Factors: {s.health_reasons.join(', ')}
                            </div>
                          )}
                        </div>

                        <div className="overflow-x-auto">
                          <table className="w-full text-left text-xs font-mono">
                            <thead className="bg-slate-950/60 text-slate-500 uppercase text-[10px]">
                              <tr>
                                <th className="p-2.5">Period</th>
                                <th className="p-2.5">OTIF Rate</th>
                                <th className="p-2.5">Quality Rejection</th>
                                <th className="p-2.5">Avg Lead Time</th>
                                <th className="p-2.5">Avg Delay</th>
                                <th className="p-2.5">Health State</th>
                              </tr>
                            </thead>
                            <tbody className="divide-y divide-slate-800/50">
                              {(s.history || []).map((h, idx) => (
                                <tr key={idx} className="hover:bg-slate-800/20">
                                  <td className="p-2.5 font-bold text-slate-200">{h.period_label}</td>
                                  <td className="p-2.5 text-emerald-400">{h.otif_rate_percent.toFixed(1)}%</td>
                                  <td className="p-2.5 text-slate-300">{h.quality_rejection_rate_percent.toFixed(2)}%</td>
                                  <td className="p-2.5 text-slate-300">{h.avg_lead_time_days} days</td>
                                  <td className="p-2.5 text-slate-300">{h.avg_delay_days.toFixed(1)} days</td>
                                  <td className="p-2.5">
                                    <span className={`px-2 py-0.5 rounded text-[10px] font-semibold uppercase ${
                                      h.health_status === 'healthy' ? 'text-emerald-400' : 'text-amber-400'
                                    }`}>
                                      {h.health_status}
                                    </span>
                                  </td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: MCDA DECISION WEIGHTS */}
      {activeTab === 'weights' && (
        <div className="space-y-6">
          <div className="p-5 rounded-2xl bg-slate-900/40 border border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <h3 className="text-base font-bold text-white">
                Multi-Criteria Decision Analysis (MCDA) Priorities
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Adjust criteria weights to reflect your organization's current strategic focus. All weights normalize to 100%.
              </p>
            </div>

            <div className="flex items-center gap-2">
              <span className="text-xs text-slate-400">Presets:</span>
              <button
                onClick={() => applyPreset('cost')}
                className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-300 border border-slate-700 transition"
              >
                Cost Focused
              </button>
              <button
                onClick={() => applyPreset('resilience')}
                className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-300 border border-slate-700 transition"
              >
                Resilience
              </button>
              <button
                onClick={() => applyPreset('lead_time')}
                className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-300 border border-slate-700 transition"
              >
                Fast Lead Time
              </button>
              <button
                onClick={() => applyPreset('balanced')}
                className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-300 border border-slate-700 transition"
              >
                Balanced
              </button>
            </div>
          </div>

          {weightsSuccessMsg && (
            <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 flex items-center gap-3 text-xs">
              <span>✅</span>
              <span>{weightsSuccessMsg}</span>
            </div>
          )}

          {/* Sliders Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[
              { key: 'weight_price', label: 'Unit Price / Total Cost', desc: 'Prioritizes lower quote unit prices and volume tier savings' },
              { key: 'weight_reliability', label: 'OTIF & Historical Reliability', desc: 'Favors suppliers with &gt;95% on-time full fulfillment' },
              { key: 'weight_lead_time', label: 'Speed / Lead Time Days', desc: 'Favors faster component transit and cycle times' },
              { key: 'weight_capacity', label: 'Monthly Production Capacity', desc: 'Favors suppliers capable of absorbing high demand surges' },
              { key: 'weight_quality', label: 'Quality Rating & Low PPM', desc: 'Favors suppliers with certified ISO/IATF quality &lt;0.5% rejection' },
              { key: 'weight_logistics', label: 'Logistics & Freight Overhead', desc: 'Favors local suppliers with minimal per-unit shipping fees' },
              { key: 'weight_risk', label: 'Geopolitical & Disruption Resilience', desc: 'Downweights vendors located in high-risk transit bottlenecks' },
              { key: 'weight_switching_cost', label: 'Switching Cost Minimization', desc: 'Heavily penalizes switching to vendors requiring high tooling setup' },
            ].map((item) => {
              const val = (weights as any)[item.key] || 0;
              const pct = (val * 100).toFixed(0);
              return (
                <div key={item.key} className="p-4 rounded-xl bg-slate-900/30 border border-slate-800/90 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-semibold text-white">{item.label}</span>
                    <span className="font-mono font-bold text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded border border-indigo-500/20">
                      {pct}%
                    </span>
                  </div>
                  <input
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    value={val}
                    onChange={(e) => handleWeightChange(item.key as any, parseFloat(e.target.value))}
                    className="w-full h-1.5 bg-slate-800 rounded-lg appearance-none cursor-pointer accent-indigo-500"
                  />
                  <p className="text-[11px] text-slate-400">{item.desc}</p>
                </div>
              );
            })}
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-xl bg-slate-950/70 border border-slate-800">
            <div className="text-xs text-slate-400">
              Total Weight Sum: <strong className="text-white font-mono">{(totalWeightSum * 100).toFixed(0)}%</strong>{' '}
              {Math.abs(totalWeightSum - 1.0) > 0.01 && (
                <span className="text-amber-400 ml-2">(Auto-normalized during recalculation)</span>
              )}
            </div>

            <button
              onClick={handleRecalculateMCDA}
              disabled={recalculating}
              className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-lg shadow-indigo-600/20 flex items-center justify-center gap-2 transition"
            >
              {recalculating ? 'Recalculating MCDA...' : '⚡ Apply & Recalculate Rankings'}
            </button>
          </div>

          {/* Recalculated Component Rankings Display */}
          {Object.keys(recalculatedRankings).length > 0 && (
            <div className="space-y-3 pt-2">
              <h4 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
                Real-Time Component Sourcing Recalculation Output
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {Object.entries(recalculatedRankings).map(([compName, res]: [string, any]) => (
                  <div key={compName} className="p-4 rounded-xl bg-slate-900/50 border border-slate-800 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-white text-xs font-mono">{compName}</span>
                      <span className="text-[10px] text-emerald-400 font-mono bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                        OPTIMIZED ALLOCATION
                      </span>
                    </div>

                    <div className="space-y-2">
                      {(res.rankings || []).map((r: any, idx: number) => (
                        <div
                          key={idx}
                          className="flex items-center justify-between p-2.5 rounded-lg bg-slate-950/60 border border-slate-800/80 text-xs"
                        >
                          <div className="flex items-center gap-2">
                            <span className={`w-5 h-5 rounded-full flex items-center justify-center font-bold text-[10px] ${
                              idx === 0 ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-400'
                            }`}>
                              {idx + 1}
                            </span>
                            <div>
                              <div className="font-semibold text-white">{r.name}</div>
                              <div className="text-[10px] text-slate-400">₹{r.unit_price} • {r.lead_time_days}d lead time</div>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="font-mono font-bold text-indigo-300">
                              Score: {(r.composite_score * 100).toFixed(1)}
                            </div>
                            <div className="text-[10px] text-slate-500">Tier {r.priority_tier}</div>
                          </div>
                        </div>
                      ))}
                    </div>

                    <div className="text-[11px] text-slate-400 bg-slate-950/40 p-2.5 rounded-lg border border-slate-800/60">
                      💡 <strong>Deterministic Rationale:</strong> {res.rationale || 'Ranked via MCDA utility scores against price, reliability, and lead time.'}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 3: CONCENTRATION & SWITCHING COSTS */}
      {activeTab === 'concentration' && (
        <div className="space-y-6">
          {/* Concentration Cards */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-white">Spend & Volume Concentration</h3>
                <p className="text-xs text-slate-400">
                  Components with &gt;70% dependency on a single supplier trigger high concentration risk alerts.
                </p>
              </div>
              <span className="text-xs font-mono text-indigo-400 bg-indigo-500/10 px-2.5 py-1 rounded border border-indigo-500/20">
                HERFINDAHL-HIRSCHMAN INDEX
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {concentrations.map((item, idx) => {
                const conc = item.concentration || {};
                const isHighRisk = conc.is_single_source_risk;

                return (
                  <div
                    key={idx}
                    className={`p-5 rounded-2xl border transition ${
                      isHighRisk
                        ? 'bg-rose-950/20 border-rose-500/40'
                        : 'bg-slate-900/40 border-slate-800'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <h4 className="text-sm font-bold text-white">{item.component_name}</h4>
                        <div className="text-xs text-slate-400 mt-0.5">
                          {item.category} • Monthly Demand: {item.monthly_demand?.toLocaleString()} units
                        </div>
                      </div>
                      <span className={`px-2.5 py-0.5 rounded-full text-xs font-mono uppercase font-bold border ${
                        isHighRisk
                          ? 'bg-rose-500/10 text-rose-400 border-rose-500/30'
                          : 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                      }`}>
                        {isHighRisk ? 'HIGH CONCENTRATION' : 'BALANCED'}
                      </span>
                    </div>

                    <div className="mt-4 space-y-2">
                      <div className="flex justify-between text-xs font-mono">
                        <span className="text-slate-400">Primary Supplier: {conc.primary_supplier_name || 'N/A'}</span>
                        <span className="font-bold text-white">{conc.max_spend_concentration_percent?.toFixed(1)}%</span>
                      </div>
                      <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                        <div
                          className={`h-full rounded-full ${isHighRisk ? 'bg-rose-500' : 'bg-indigo-500'}`}
                          style={{ width: `${conc.max_spend_concentration_percent || 0}%` }}
                        />
                      </div>
                    </div>

                    {isHighRisk && (
                      <div className="mt-3 p-2.5 rounded-lg bg-rose-500/10 border border-rose-500/20 text-rose-300 text-xs flex items-center gap-2">
                        <span>⚠️</span>
                        <span>{conc.single_source_warning || 'Exceeds diversification threshold limit.'}</span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Switching Costs Section */}
          <div className="p-6 rounded-2xl bg-slate-900/40 border border-slate-800 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h3 className="text-base font-bold text-white">Multi-Factor Switching Cost Analysis</h3>
                <p className="text-xs text-slate-400">
                  Itemized transition costs (tooling, testing, qualification, freight setup) to prevent premature vendor changes.
                </p>
              </div>

              <div className="flex items-center gap-2">
                <label className="text-xs text-slate-400">Target Component:</label>
                <select
                  value={selectedCompForSwitching}
                  onChange={(e) => {
                    setSelectedCompForSwitching(e.target.value);
                    fetchSwitchingCosts(e.target.value);
                  }}
                  className="bg-slate-800 border border-slate-700 text-xs text-white rounded-lg px-3 py-1.5 focus:outline-none focus:border-indigo-500"
                >
                  {componentsList.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.sku})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {loadingSwitching ? (
              <div className="p-8 text-center text-slate-500 text-xs">Computing transition costs...</div>
            ) : switchingCostData && switchingCostData.alternatives?.length > 0 ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
                {switchingCostData.alternatives.map((alt: any, idx: number) => {
                  const bd = alt.switching_cost_breakdown || {};
                  return (
                    <div key={idx} className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-3">
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="font-bold text-white text-sm">{alt.supplier_name}</div>
                          <div className="text-xs text-slate-400">
                            Unit Price: ₹{alt.unit_price} • {alt.lead_time_days} days lead time • {alt.tier}
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="text-[10px] text-slate-500 uppercase font-mono">Total Switching Fee</div>
                          <div className="text-sm font-bold text-amber-400 font-mono">
                            ₹{bd.total_switching_cost?.toLocaleString() || '0'}
                          </div>
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-2 text-xs font-mono bg-slate-900/60 p-2.5 rounded-lg border border-slate-800/80">
                        <div className="text-slate-400">Tooling Setup: <strong className="text-slate-200">₹{bd.tooling_cost?.toLocaleString()}</strong></div>
                        <div className="text-slate-400">Qualification: <strong className="text-slate-200">₹{bd.qualification_cost?.toLocaleString()}</strong></div>
                        <div className="text-slate-400">Testing & Cert: <strong className="text-slate-200">₹{bd.testing_certification?.toLocaleString()}</strong></div>
                        <div className="text-slate-400">Logistics Setup: <strong className="text-slate-200">₹{bd.logistics_setup?.toLocaleString()}</strong></div>
                      </div>

                      <div className="text-[11px] text-slate-300 bg-slate-900/40 p-2.5 rounded-lg border border-slate-800/60">
                        📊 {alt.net_economic_impact_summary}
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <div className="p-6 text-center text-slate-500 text-xs">
                No alternative supplier quotes available for switching simulation on this component.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: ONBOARDING PIPELINE */}
      {activeTab === 'onboarding' && (
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-base font-bold text-white">Supplier Onboarding Applications</h3>
              <p className="text-xs text-slate-400">
                Self-service supplier registration, capacity verification, and qualification review.
              </p>
            </div>
          </div>

          {loadingOnboarding ? (
            <div className="p-8 text-center text-slate-500 text-xs">Loading onboarding roster...</div>
          ) : onboardingRequests.length === 0 ? (
            <div className="p-8 text-center text-slate-500 text-xs border border-slate-800 rounded-xl bg-slate-900/30">
              No pending onboarding requests.
            </div>
          ) : (
            <div className="overflow-x-auto border border-slate-800 rounded-xl bg-slate-900/40">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950/80 text-slate-400 uppercase text-[10px] font-mono border-b border-slate-800">
                  <tr>
                    <th className="p-3">Company</th>
                    <th className="p-3">Category & Location</th>
                    <th className="p-3">Monthly Cap.</th>
                    <th className="p-3">Lead Time & MOQ</th>
                    <th className="p-3">Certifications</th>
                    <th className="p-3">Status</th>
                    <th className="p-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {onboardingRequests.map((req) => (
                    <tr key={req.id} className="hover:bg-slate-800/20">
                      <td className="p-3">
                        <div className="font-bold text-white">{req.company_name}</div>
                        <div className="text-[11px] text-slate-400">{req.contact_email}</div>
                      </td>
                      <td className="p-3">
                        <div className="text-slate-300">{req.category}</div>
                        <div className="text-[11px] text-slate-500">{req.location}</div>
                      </td>
                      <td className="p-3 font-mono text-slate-300">
                        {req.capacity_monthly?.toLocaleString()} units
                      </td>
                      <td className="p-3 font-mono text-slate-300">
                        {req.lead_time_days}d / {req.moq} MOQ
                      </td>
                      <td className="p-3">
                        <div className="flex flex-wrap gap-1">
                          {(req.certifications || []).map((c, i) => (
                            <span key={i} className="px-1.5 py-0.5 rounded text-[10px] bg-slate-800 text-slate-300 border border-slate-700">
                              {c}
                            </span>
                          ))}
                        </div>
                      </td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-mono uppercase font-bold border ${
                          req.status === 'approved'
                            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30'
                            : req.status === 'rejected'
                            ? 'bg-rose-500/10 text-rose-400 border-rose-500/30'
                            : 'bg-amber-500/10 text-amber-400 border-amber-500/30'
                        }`}>
                          {req.status}
                        </span>
                      </td>
                      <td className="p-3 text-right">
                        {req.status !== 'approved' && req.status !== 'rejected' ? (
                          <div className="flex items-center justify-end gap-1.5">
                            <button
                              onClick={() => handleReviewOnboarding(req.id, 'approved')}
                              className="px-2.5 py-1 rounded bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 text-[11px] font-semibold border border-emerald-500/30 transition"
                            >
                              Approve
                            </button>
                            <button
                              onClick={() => handleReviewOnboarding(req.id, 'rejected')}
                              className="px-2.5 py-1 rounded bg-rose-600/20 hover:bg-rose-600/30 text-rose-300 text-[11px] font-semibold border border-rose-500/30 transition"
                            >
                              Reject
                            </button>
                          </div>
                        ) : (
                          <span className="text-[11px] text-slate-500 font-mono">Reviewed</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Invite Supplier Modal */}
      {showInviteModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm">
          <div className="bg-slate-900 border border-slate-800 rounded-2xl w-full max-w-lg p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-base font-bold text-white">Invite / Register Supplier</h3>
              <button
                onClick={() => setShowInviteModal(false)}
                className="text-slate-400 hover:text-white text-sm"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleSubmitOnboarding} className="space-y-3 text-xs">
              <div>
                <label className="text-slate-400 block mb-1">Company Legal Name</label>
                <input
                  type="text"
                  required
                  value={inviteForm.company_name}
                  onChange={(e) => setInviteForm({ ...inviteForm, company_name: e.target.value })}
                  placeholder="e.g. Apex Precision Displays Ltd"
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-slate-400 block mb-1">Contact Email</label>
                  <input
                    type="email"
                    required
                    value={inviteForm.contact_email}
                    onChange={(e) => setInviteForm({ ...inviteForm, contact_email: e.target.value })}
                    placeholder="procurement@apex.com"
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-400 block mb-1">Category</label>
                  <input
                    type="text"
                    required
                    value={inviteForm.category}
                    onChange={(e) => setInviteForm({ ...inviteForm, category: e.target.value })}
                    placeholder="Displays, Memory, SoC"
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Location / Facilities</label>
                <input
                  type="text"
                  required
                  value={inviteForm.location}
                  onChange={(e) => setInviteForm({ ...inviteForm, location: e.target.value })}
                  placeholder="e.g. Noida, UP, India"
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="text-slate-400 block mb-1">Monthly Cap.</label>
                  <input
                    type="number"
                    required
                    value={inviteForm.capacity_monthly}
                    onChange={(e) => setInviteForm({ ...inviteForm, capacity_monthly: Number(e.target.value) })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-400 block mb-1">MOQ</label>
                  <input
                    type="number"
                    required
                    value={inviteForm.moq}
                    onChange={(e) => setInviteForm({ ...inviteForm, moq: Number(e.target.value) })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="text-slate-400 block mb-1">Lead Time (days)</label>
                  <input
                    type="number"
                    required
                    value={inviteForm.lead_time_days}
                    onChange={(e) => setInviteForm({ ...inviteForm, lead_time_days: Number(e.target.value) })}
                    className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div>
                <label className="text-slate-400 block mb-1">Certifications (comma-separated)</label>
                <input
                  type="text"
                  value={inviteForm.certifications}
                  onChange={(e) => setInviteForm({ ...inviteForm, certifications: e.target.value })}
                  placeholder="ISO-9001, RoHS, IATF-16949"
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2 text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowInviteModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold shadow-lg shadow-indigo-600/20"
                >
                  Submit Application
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
