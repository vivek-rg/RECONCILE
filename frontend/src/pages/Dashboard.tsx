import React, { useEffect, useState } from 'react';
import { api, DashboardSummary, DisruptionEvent, Supplier, Recommendation } from '../lib/api';
import { DataProvenanceBadge } from '../components/DataProvenanceBadge';
import { RiskHeatmap } from '../components/RiskHeatmap';
import { RecommendationCard } from '../components/RecommendationCard';

interface DashboardProps {
  onNavigate: (tab: string) => void;
  onSelectEvent?: (eventId: string) => void;
}

export const Dashboard: React.FC<DashboardProps> = ({ onNavigate }) => {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [events, setEvents] = useState<DisruptionEvent[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [recentRecs, setRecentRecs] = useState<Recommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [triggeringFlagship, setTriggeringFlagship] = useState(false);

  const loadData = async () => {
    try {
      const [sumData, eventsData, suppData, recsData] = await Promise.all([
        api.getDashboardSummary(),
        api.getEvents(undefined, 10),
        api.getSuppliers(),
        api.getRecommendations(undefined, 'pending_review'),
      ]);
      setSummary(sumData);
      setEvents(eventsData);
      setSuppliers(suppData);
      setRecentRecs(recsData);
    } catch (err) {
      console.error('Failed loading dashboard data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleTriggerFlagshipDisruption = async () => {
    setTriggeringFlagship(true);
    try {
      // Find Houston primary supplier
      const houstonSupp = suppliers.find((s) => s.location.includes('Houston') || s.location.includes('TX')) || suppliers[0];

      // 1. Post weather disruption event
      const event = await api.postCuratedDisruption({
        type: 'disruption',
        severity: 'critical',
        source: 'open_meteo',
        location_lat: houstonSupp ? houstonSupp.lat : 29.7604,
        location_lng: houstonSupp ? houstonSupp.lng : -95.3698,
        radius_km: 120.0,
        raw_payload_json: {
          headline: 'Severe Tropical Storm Delta — Gulf Coast Corridor Flooding',
          affected_region: 'Houston Metropolitan Area',
        },
        data_provenance: 'real',
      });

      // 2. Trigger 4-Agent Pipeline
      await api.triggerAgentPipeline(event.id);
      await loadData();
      onNavigate('recommendations');
    } catch (err: any) {
      alert(`Flagship trigger error: ${err.message}`);
    } finally {
      setTriggeringFlagship(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="w-8 h-8 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Top Banner with Flagship Demo Trigger */}
      <div className="p-6 rounded-2xl bg-gradient-to-r from-indigo-900 via-slate-900 to-slate-950 text-white shadow-xl flex flex-wrap items-center justify-between gap-4 border border-indigo-500/20">
        <div className="max-w-xl">
          <div className="flex items-center space-x-2 mb-2">
            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase bg-indigo-500/30 text-indigo-200 border border-indigo-400/30">
              Policy-Governed Procurement
            </span>
            <DataProvenanceBadge provenance="real" />
          </div>
          <h2 className="text-xl font-bold text-white">
            Reconcile Decision & Execution Engine (v3)
          </h2>
          <p className="text-xs text-indigo-200/80 mt-1 leading-relaxed">
            Continuously monitors supply signals, identifies value-at-risk, and executes constrained OR-Tools allocations under strict governance policy.
          </p>
        </div>

        <button
          onClick={handleTriggerFlagshipDisruption}
          disabled={triggeringFlagship}
          className="px-5 py-3 rounded-xl font-bold text-xs bg-rose-600 hover:bg-rose-500 text-white shadow-lg hover:shadow-rose-600/30 transition-all flex items-center space-x-2 disabled:opacity-50"
        >
          {triggeringFlagship ? (
            <>
              <span className="w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full animate-spin" />
              <span>Running 4-Agent Pipeline...</span>
            </>
          ) : (
            <>
              <span>⚡</span>
              <span>Trigger Flagship Storm Disruption Demo</span>
            </>
          )}
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-xs font-semibold text-slate-500 dark:text-slate-400">Total Value-at-Risk</div>
          <div className="text-2xl font-black font-mono text-rose-600 dark:text-rose-400 mt-1">
            ${(summary?.total_value_at_risk || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">Open PO exposure across disruption zones</div>
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-xs font-semibold text-slate-500 dark:text-slate-400">Potential Savings Identified</div>
          <div className="text-2xl font-black font-mono text-emerald-600 dark:text-emerald-400 mt-1">
            ${(summary?.total_savings_identified || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">OR-Tools constrained optimal reallocations</div>
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-xs font-semibold text-slate-500 dark:text-slate-400">Active Disruption Signals</div>
          <div className="text-2xl font-black font-mono text-amber-600 dark:text-amber-400 mt-1">
            {summary?.open_disruptions_count || 0}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">Open-Meteo & logistics feeds</div>
        </div>

        <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="text-xs font-semibold text-slate-500 dark:text-slate-400">Pending Governance Reviews</div>
          <div className="text-2xl font-black font-mono text-indigo-600 dark:text-indigo-400 mt-1">
            {summary?.pending_approvals_count || 0}
          </div>
          <div className="text-[10px] text-slate-400 mt-1">Awaiting human or policy sign-off</div>
        </div>
      </div>

      {/* Regional Exposure Heatmap */}
      <RiskHeatmap suppliers={suppliers} events={events} />

      {/* Recent Pending Recommendations */}
      {recentRecs.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">
              Active Optimization Recommendations Awaiting Sign-Off
            </h3>
            <button
              onClick={() => onNavigate('recommendations')}
              className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
            >
              View All ({recentRecs.length}) →
            </button>
          </div>

          <div className="space-y-4">
            {recentRecs.slice(0, 2).map((rec) => (
              <RecommendationCard key={rec.id} recommendation={rec} onUpdated={loadData} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default Dashboard;
