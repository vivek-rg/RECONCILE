import React, { useEffect, useState } from 'react';
import { api, Recommendation, DisruptionEvent } from '../lib/api';
import { RecommendationCard } from '../components/RecommendationCard';

export const Recommendations: React.FC = () => {
  const [recommendations, setRecommendations] = useState<Recommendation[]>([]);
  const [events, setEvents] = useState<DisruptionEvent[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [selectedEventId, setSelectedEventId] = useState<string>('');
  const [_loading, setLoading] = useState(true);
  const [triggering, setTriggering] = useState(false);

  const loadData = async () => {
    try {
      const [recsData, eventsData] = await Promise.all([
        api.getRecommendations(),
        api.getEvents(undefined, 20),
      ]);
      setRecommendations(recsData);
      setEvents(eventsData);
      if (eventsData.length > 0 && !selectedEventId) {
        setSelectedEventId(eventsData[0].id);
      }
    } catch (err) {
      console.error('Failed loading recommendations:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleRunPipeline = async () => {
    if (!selectedEventId) {
      alert('Please select an active disruption event first.');
      return;
    }
    setTriggering(true);
    try {
      await api.triggerAgentPipeline(selectedEventId);
      await loadData();
    } catch (err: any) {
      alert(`Pipeline trigger error: ${err.message}`);
    } finally {
      setTriggering(false);
    }
  };

  const filteredRecs = recommendations.filter((r) => {
    if (statusFilter === 'all') return true;
    return r.status === statusFilter;
  });

  return (
    <div className="space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
            Optimization & Sourcing Recommendations
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            4-Agent orchestrated allocations governed by deterministic OR-Tools optimization & policy checks
          </p>
        </div>

        {/* Trigger Pipeline Selector */}
        <div className="flex items-center space-x-2.5">
          <select
            value={selectedEventId}
            onChange={(e) => setSelectedEventId(e.target.value)}
            className="px-3 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-slate-100 font-mono focus:outline-none focus:ring-2 focus:ring-indigo-500"
          >
            {events.map((ev) => (
              <option key={ev.id} value={ev.id}>
                [{ev.severity.toUpperCase()}] {ev.type} ({ev.id.slice(0, 8)})
              </option>
            ))}
          </select>

          <button
            onClick={handleRunPipeline}
            disabled={triggering || !selectedEventId}
            className="px-4 py-1.5 rounded-lg text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white shadow-sm transition-colors flex items-center space-x-1.5 disabled:opacity-50"
          >
            {triggering ? (
              <>
                <span className="w-3 h-3 border-2 border-white border-t-transparent rounded-full animate-spin" />
                <span>Running Pipeline...</span>
              </>
            ) : (
              <>
                <span>🚀</span>
                <span>Run 4-Agent Pipeline</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex items-center space-x-2 border-b border-slate-200 dark:border-slate-800 pb-2">
        {['all', 'pending_review', 'approved', 'auto_approved', 'rejected'].map((st) => (
          <button
            key={st}
            onClick={() => setStatusFilter(st)}
            className={`px-3 py-1 text-xs font-semibold rounded-lg capitalize transition-colors ${
              statusFilter === st
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
            }`}
          >
            {st.replace('_', ' ')}
          </button>
        ))}
      </div>

      {/* Recommendation Cards List */}
      {filteredRecs.length === 0 ? (
        <div className="p-12 text-center rounded-xl bg-slate-50 dark:bg-slate-900/40 border border-slate-200 dark:border-slate-800">
          <p className="text-sm font-semibold text-slate-600 dark:text-slate-400">
            No recommendations found matching status '{statusFilter}'.
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Select an active event above and click "Run 4-Agent Pipeline" to generate allocations.
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {filteredRecs.map((rec) => (
            <RecommendationCard key={rec.id} recommendation={rec} onUpdated={loadData} />
          ))}
        </div>
      )}
    </div>
  );
};

export default Recommendations;
