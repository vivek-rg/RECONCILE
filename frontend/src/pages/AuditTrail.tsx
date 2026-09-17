import React, { useEffect, useState } from 'react';
import { api, AuditLogItem, DisruptionEvent } from '../lib/api';
import { DataProvenanceBadge } from '../components/DataProvenanceBadge';

export const AuditTrail: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [events, setEvents] = useState<DisruptionEvent[]>([]);
  const [selectedEventId, setSelectedEventId] = useState<string>('all');
  const [actorFilter, setActorFilter] = useState<string>('all');
  const [_loading, setLoading] = useState(true);

  const loadLogs = async () => {
    try {
      const [logsData, eventsData] = await Promise.all([
        api.getAuditLogs(selectedEventId !== 'all' ? selectedEventId : undefined, undefined, 100),
        api.getEvents(undefined, 20),
      ]);
      setLogs(logsData);
      setEvents(eventsData);
    } catch (err) {
      console.error('Failed loading audit logs:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLogs();
  }, [selectedEventId]);

  const filteredLogs = logs.filter((l) => {
    if (actorFilter !== 'all' && l.actor !== actorFilter) return false;
    return true;
  });

  const getActorBadge = (actor: string) => {
    if (actor.includes('SUPERVISOR')) return 'bg-purple-100 text-purple-800 dark:bg-purple-950 dark:text-purple-300';
    if (actor.includes('MONITORING')) return 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300';
    if (actor.includes('SOURCING')) return 'bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300';
    if (actor.includes('POLICY')) return 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300';
    if (actor.includes('PO_GENERATOR')) return 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300';
    return 'bg-slate-100 text-slate-800 dark:bg-slate-800 dark:text-slate-300';
  };

  return (
    <div className="space-y-6">
      {/* Header and Filter Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100">
              Governance & Decision Audit Trail
            </h2>
            <DataProvenanceBadge provenance="real" size="sm" />
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Immutable, timestamped record of every signal trigger, risk score, RFQ exchange, policy check, and PO execution.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <select
            value={selectedEventId}
            onChange={(e) => setSelectedEventId(e.target.value)}
            className="px-3 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 font-mono focus:ring-2 focus:ring-indigo-500"
          >
            <option value="all">All Events ({events.length})</option>
            {events.map((ev) => (
              <option key={ev.id} value={ev.id}>
                [{ev.severity.toUpperCase()}] {ev.type} ({ev.id.slice(0, 8)})
              </option>
            ))}
          </select>

          <select
            value={actorFilter}
            onChange={(e) => setActorFilter(e.target.value)}
            className="px-3 py-1.5 text-xs rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-900 dark:text-slate-100 font-mono focus:ring-2 focus:ring-indigo-500"
          >
            <option value="all">All Actors</option>
            <option value="SUPERVISOR_AGENT">SUPERVISOR_AGENT</option>
            <option value="MONITORING_AGENT">MONITORING_AGENT</option>
            <option value="SOURCING_AGENT">SOURCING_AGENT</option>
            <option value="POLICY_ENGINE">POLICY_ENGINE</option>
            <option value="PO_GENERATOR">PO_GENERATOR</option>
            <option value="NOTIFIER">NOTIFIER</option>
          </select>
        </div>
      </div>

      {/* Timeline Table */}
      <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="py-3 px-4 w-44">Timestamp (UTC)</th>
                <th className="py-3 px-4 w-36">Actor / Agent</th>
                <th className="py-3 px-4 w-32">Event Ref</th>
                <th className="py-3 px-4">Audit Description</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
              {filteredLogs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/30">
                  <td className="py-3 px-4 text-slate-500 text-[11px]">
                    {new Date(log.timestamp).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 font-sans">
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full font-mono ${getActorBadge(log.actor)}`}>
                      {log.actor}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-600 dark:text-slate-400 text-[11px]">
                    {log.event_id ? log.event_id.slice(0, 8) : '—'}
                  </td>
                  <td className="py-3 px-4 font-sans text-slate-800 dark:text-slate-200 text-xs leading-relaxed">
                    {log.description}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default AuditTrail;
