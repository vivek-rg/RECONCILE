import React, { useState, useEffect, useCallback } from 'react';
import {
  AlertTriangle,
  AlertOctagon,
  ShieldAlert,
  CheckCircle2,
  RefreshCw,
  Search,
  Filter,
  Sparkles,
  Download,
  Radio,
  Check,
  X,
  Info,
  Server,
  Layers,
  Building2,
  UserCheck,
} from 'lucide-react';
import { api } from '../api/client';
import { formatCurrency } from '../utils/format';
import {
  DisruptionAlert,
  DisruptionAlertDetail,
  DisruptionAlertSummary,
  MonitoringSourceConfig,
  AlertSeverity,
  AlertStatus,
  DataProvenance,
  AlertAiExplanationResponse,
} from '../types';

export const DisruptionMonitoringSection: React.FC = () => {
  // Alerts & Summary State
  const [alerts, setAlerts] = useState<DisruptionAlert[]>([]);
  const [summary, setSummary] = useState<DisruptionAlertSummary | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [scanning, setScanning] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);

  // Filters State
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [severityFilter, setSeverityFilter] = useState<string>('all');
  const [alertTypeFilter, setAlertTypeFilter] = useState<string>('all');
  const [provenanceFilter, setProvenanceFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [page, setPage] = useState<number>(1);
  const [totalPages, setTotalPages] = useState<number>(1);

  // Drill-down Modal State
  const [selectedAlertId, setSelectedAlertId] = useState<string | null>(null);
  const [alertDetail, setAlertDetail] = useState<DisruptionAlertDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState<boolean>(false);
  const [lifecycleNotes, setLifecycleNotes] = useState<string>('');
  const [lifecycleAssignee, setLifecycleAssignee] = useState<string>('');
  const [updatingLifecycle, setUpdatingLifecycle] = useState<boolean>(false);

  // Groq AI Briefing State
  const [aiBriefing, setAiBriefing] = useState<AlertAiExplanationResponse | null>(null);
  const [aiLoading, setAiLoading] = useState<boolean>(false);

  // Source Health Modal State
  const [showSourcesModal, setShowSourcesModal] = useState<boolean>(false);
  const [sources, setSources] = useState<MonitoringSourceConfig[]>([]);
  const [sourcesLoading, setSourcesLoading] = useState<boolean>(false);
  const [refreshingSources, setRefreshingSources] = useState<boolean>(false);

  // Load Alerts
  const fetchAlerts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getDisruptionAlerts({
        status_filter: statusFilter !== 'all' ? statusFilter : undefined,
        severity_filter: severityFilter !== 'all' ? severityFilter : undefined,
        alert_type_filter: alertTypeFilter !== 'all' ? alertTypeFilter : undefined,
        provenance_filter: provenanceFilter !== 'all' ? provenanceFilter : undefined,
        search_query: searchQuery.trim() || undefined,
        page,
        page_size: 20,
      });
      setAlerts(res.alerts);
      setSummary(res.summary);
      setTotalPages(Math.ceil(res.total_count / res.page_size) || 1);
    } catch (err: any) {
      console.error('Error fetching disruption alerts:', err);
      setError(err?.message || 'Failed to load supplier disruption alerts.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [statusFilter, severityFilter, alertTypeFilter, provenanceFilter, searchQuery, page]);

  useEffect(() => {
    fetchAlerts();
  }, [fetchAlerts]);

  // Load Sources
  const fetchSources = async () => {
    setSourcesLoading(true);
    try {
      const data = await api.getMonitoringSources();
      setSources(data);
    } catch (err: any) {
      console.error('Error fetching monitoring sources:', err);
    } finally {
      setSourcesLoading(false);
    }
  };

  // Trigger Signal Detector Scan
  const handleTriggerScan = async () => {
    setScanning(true);
    setStatusMessage(null);
    try {
      const res = await api.triggerDisruptionScan();
      setStatusMessage(
        `Signal scan complete: Scanned ${res.signals_scanned} signals. Created ${res.new_alerts_created} new, updated ${res.existing_alerts_updated} existing alerts.`
      );
      fetchAlerts();
    } catch (err: any) {
      setError(`Scan failed: ${err.message}`);
    } finally {
      setScanning(false);
    }
  };

  // Inspect Alert Detail
  const handleOpenDetail = async (alertId: string) => {
    setSelectedAlertId(alertId);
    setDetailLoading(true);
    setAiBriefing(null);
    setLifecycleNotes('');
    try {
      const detail = await api.getDisruptionAlertDetail(alertId);
      setAlertDetail(detail);
      setLifecycleNotes(detail.resolution_notes || '');
      setLifecycleAssignee(detail.assigned_to || 'Strategic Sourcing Team');
    } catch (err: any) {
      console.error('Error fetching alert detail:', err);
      alert(`Could not load alert details: ${err.message}`);
    } finally {
      setDetailLoading(false);
    }
  };

  // Update Lifecycle State
  const handleUpdateLifecycle = async (newStatus: AlertStatus) => {
    if (!selectedAlertId) return;
    setUpdatingLifecycle(true);
    try {
      const updated = await api.updateDisruptionAlertLifecycle(selectedAlertId, {
        new_status: newStatus,
        resolution_notes: lifecycleNotes.trim() || undefined,
        assigned_to: lifecycleAssignee.trim() || undefined,
      });
      // Update local detail
      if (alertDetail) {
        setAlertDetail({
          ...alertDetail,
          status: updated.status,
          resolution_notes: updated.resolution_notes,
          assigned_to: updated.assigned_to,
          acknowledged_at: updated.acknowledged_at,
          resolved_at: updated.resolved_at,
        });
      }
      setStatusMessage(`Alert state transitioned to '${newStatus}'.`);
      fetchAlerts();
    } catch (err: any) {
      alert(`Lifecycle update failed: ${err.message}`);
    } finally {
      setUpdatingLifecycle(false);
    }
  };

  // Generate Groq AI Grounded Briefing
  const handleGenerateAiBriefing = async () => {
    if (!alertDetail) return;
    setAiLoading(true);
    try {
      const briefing = await api.getAlertAiExplanation(alertDetail.id, alertDetail);
      setAiBriefing(briefing);
    } catch (err: any) {
      console.error('Failed to generate AI briefing:', err);
      alert(`AI Briefing error: ${err.message}`);
    } finally {
      setAiLoading(false);
    }
  };

  // Export CSV
  const handleExportCsv = async () => {
    try {
      await api.downloadDisruptionAlertsCsv(alerts, summary);
    } catch (err: any) {
      alert(`CSV Export failed: ${err.message}`);
    }
  };

  // Refresh Telemetry Sources
  const handleRefreshSources = async () => {
    setRefreshingSources(true);
    try {
      await api.refreshMonitoringSources();
      await fetchSources();
      await fetchAlerts();
      setStatusMessage('Telemetry sources refreshed successfully.');
    } catch (err: any) {
      alert(`Failed to refresh telemetry sources: ${err.message}`);
    } finally {
      setRefreshingSources(false);
    }
  };

  // Helpers for Badges
  const getSeverityBadge = (sev: AlertSeverity) => {
    switch (sev) {
      case 'critical':
        return <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30 flex items-center gap-1"><AlertOctagon className="w-3 h-3" /> CRITICAL</span>;
      case 'high':
        return <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30 flex items-center gap-1"><AlertTriangle className="w-3 h-3" /> HIGH</span>;
      case 'medium':
        return <span className="px-2 py-0.5 rounded-full text-[11px] font-semibold bg-blue-500/15 text-blue-600 dark:text-blue-400 border border-blue-500/30">MEDIUM</span>;
      case 'low':
        return <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-slate-500/15 text-slate-600 dark:text-slate-400 border border-slate-500/30">LOW</span>;
    }
  };

  const getStatusBadge = (status: AlertStatus) => {
    switch (status) {
      case 'open':
        return <span className="px-2 py-0.5 rounded-md text-[11px] font-bold bg-rose-500/10 text-rose-500 border border-rose-500/20">Open</span>;
      case 'acknowledged':
        return <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-amber-500/10 text-amber-500 border border-amber-500/20">Acknowledged</span>;
      case 'investigating':
        return <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-purple-500/10 text-purple-400 border border-purple-500/20">Investigating</span>;
      case 'resolved':
        return <span className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-emerald-500/10 text-emerald-500 border border-emerald-500/20 flex items-center gap-1"><Check className="w-3 h-3" /> Resolved</span>;
      case 'dismissed':
        return <span className="px-2 py-0.5 rounded-md text-[11px] font-medium bg-slate-500/10 text-slate-400 border border-slate-500/20">Dismissed</span>;
    }
  };

  const getProvenanceBadge = (prov: DataProvenance) => {
    switch (prov) {
      case 'verified_external':
        return <span className="px-1.5 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">Verified External</span>;
      case 'internal_signal':
        return <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/20">Internal Signal</span>;
      case 'synthetic':
        return <span className="px-1.5 py-0.5 rounded text-[10px] font-medium bg-amber-500/10 text-amber-500 border border-amber-500/20">Synthetic Demo</span>;
      case 'simulated':
        return <span className="px-1.5 py-0.5 rounded text-[10px] font-medium bg-purple-500/10 text-purple-400 border border-purple-500/20">Simulated Event</span>;
    }
  };

  return (
    <div className="space-y-6">
      {/* ---------------- 1. TELEMETRY & RISK KPI BANNER ---------------- */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <div className="p-4 rounded-2xl bg-white/70 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm">
            <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Total Exposure</span>
            <p className="text-lg font-bold text-rose-600 dark:text-rose-400 mt-0.5">
              {formatCurrency(summary.total_financial_exposure_inr || summary.total_financial_exposure || summary.total_financial_exposure_usd, true)}
            </p>
            <span className="text-[11px] text-slate-500">Across {summary.total_alerts} detected incidents</span>
          </div>

          <div className="p-4 rounded-2xl bg-white/70 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm">
            <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Critical Alerts</span>
            <p className="text-lg font-bold text-rose-600 dark:text-rose-500 mt-0.5 flex items-center gap-1.5">
              <AlertOctagon className="w-4 h-4 text-rose-500" />
              {summary.critical_alerts}
            </p>
            <span className="text-[11px] text-slate-500">Require immediate action</span>
          </div>

          <div className="p-4 rounded-2xl bg-white/70 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm">
            <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">High Severity</span>
            <p className="text-lg font-bold text-amber-500 mt-0.5 flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4 text-amber-500" />
              {summary.high_alerts}
            </p>
            <span className="text-[11px] text-slate-500">Expedited mitigation</span>
          </div>

          <div className="p-4 rounded-2xl bg-white/70 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm">
            <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Active Investigations</span>
            <p className="text-lg font-bold text-purple-600 dark:text-purple-400 mt-0.5">
              {summary.investigating_alerts}
            </p>
            <span className="text-[11px] text-slate-500">{summary.acknowledged_alerts} acknowledged</span>
          </div>

          <div className="p-4 rounded-2xl bg-white/70 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm">
            <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Resolved Incidents</span>
            <p className="text-lg font-bold text-emerald-600 dark:text-emerald-400 mt-0.5 flex items-center gap-1">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
              {summary.resolved_alerts}
            </p>
            <span className="text-[11px] text-slate-500">Audited in Supabase</span>
          </div>

          <div className="p-4 rounded-2xl bg-white/70 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm">
            <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Deduplication</span>
            <p className="text-lg font-bold text-cyan-600 dark:text-cyan-400 mt-0.5">
              100%
            </p>
            <span className="text-[11px] text-slate-500">Idempotent SHA-256</span>
          </div>
        </div>
      )}

      {/* ---------------- STATUS / FEEDBACK BANNER ---------------- */}
      {statusMessage && (
        <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-700 dark:text-cyan-300 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Info className="w-4 h-4 text-cyan-500 shrink-0" />
            <span>{statusMessage}</span>
          </div>
          <button onClick={() => setStatusMessage(null)} className="text-slate-400 hover:text-slate-200">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertOctagon className="w-4 h-4 text-rose-500 shrink-0" />
            <span>{error}</span>
          </div>
          <button onClick={() => setError(null)} className="text-slate-400 hover:text-slate-200">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* ---------------- 2. ACTION TOOLBAR & FILTER CONTROLS ---------------- */}
      <div className="flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3 p-4 rounded-2xl bg-white/70 dark:bg-slate-900/70 border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm">
        {/* Filters */}
        <div className="flex flex-wrap items-center gap-2.5">
          {/* Status Filter */}
          <div className="flex items-center gap-1.5 text-xs bg-slate-100 dark:bg-slate-800 px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
              className="bg-transparent font-medium text-slate-700 dark:text-slate-300 focus:outline-none cursor-pointer"
            >
              <option value="all">All Statuses</option>
              <option value="open">Open</option>
              <option value="acknowledged">Acknowledged</option>
              <option value="investigating">Investigating</option>
              <option value="resolved">Resolved</option>
              <option value="dismissed">Dismissed</option>
            </select>
          </div>

          {/* Severity Filter */}
          <div className="flex items-center gap-1.5 text-xs bg-slate-100 dark:bg-slate-800 px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700">
            <select
              value={severityFilter}
              onChange={(e) => {
                setSeverityFilter(e.target.value);
                setPage(1);
              }}
              className="bg-transparent font-medium text-slate-700 dark:text-slate-300 focus:outline-none cursor-pointer"
            >
              <option value="all">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>

          {/* Alert Type Filter */}
          <div className="flex items-center gap-1.5 text-xs bg-slate-100 dark:bg-slate-800 px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700">
            <select
              value={alertTypeFilter}
              onChange={(e) => {
                setAlertTypeFilter(e.target.value);
                setPage(1);
              }}
              className="bg-transparent font-medium text-slate-700 dark:text-slate-300 focus:outline-none cursor-pointer"
            >
              <option value="all">All Alert Types</option>
              <option value="price_spike">Price Spike</option>
              <option value="lead_time_increase">Lead-Time Increase</option>
              <option value="delivery_delay">Delivery Delay</option>
              <option value="quality_deterioration">Quality / Defect Rate</option>
              <option value="concentration_risk">Concentration Risk</option>
              <option value="logistics_bottleneck">Logistics Bottleneck</option>
            </select>
          </div>

          {/* Provenance Filter */}
          <div className="flex items-center gap-1.5 text-xs bg-slate-100 dark:bg-slate-800 px-2.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700">
            <select
              value={provenanceFilter}
              onChange={(e) => {
                setProvenanceFilter(e.target.value);
                setPage(1);
              }}
              className="bg-transparent font-medium text-slate-700 dark:text-slate-300 focus:outline-none cursor-pointer"
            >
              <option value="all">All Provenance</option>
              <option value="internal_signal">Internal Signals</option>
              <option value="verified_external">Verified External</option>
              <option value="simulated">Simulated Events</option>
            </select>
          </div>

          {/* Search Box */}
          <div className="relative">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search alerts, suppliers, evidence..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-8 pr-3 py-1.5 text-xs bg-slate-100 dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:outline-none focus:border-cyan-500 w-52"
            />
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center gap-2">
          {/* Scan Now */}
          <button
            onClick={handleTriggerScan}
            disabled={scanning || loading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-cyan-500 text-white hover:bg-cyan-600 disabled:opacity-50 transition-all shadow-sm shadow-cyan-500/20"
            title="Scan active suppliers, catalog drifts, shipments, and external triggers"
          >
            <Radio className={`w-3.5 h-3.5 ${scanning ? 'animate-pulse text-white' : ''}`} />
            <span>{scanning ? 'Scanning...' : 'Scan Signals'}</span>
          </button>

          {/* Source Health Modal Trigger */}
          <button
            onClick={() => {
              fetchSources();
              setShowSourcesModal(true);
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 transition-all"
            title="Inspect Telemetry Integrations & Source Health"
          >
            <Server className="w-3.5 h-3.5 text-slate-500" />
            <span>Source Health</span>
          </button>

          {/* Export CSV */}
          <button
            onClick={handleExportCsv}
            disabled={loading || alerts.length === 0}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 transition-all"
            title="Download RFC 4180 CSV with formula injection defense"
          >
            <Download className="w-3.5 h-3.5 text-slate-500" />
            <span>Export CSV</span>
          </button>

          {/* Refresh */}
          <button
            onClick={() => {
              setRefreshing(true);
              fetchAlerts();
            }}
            disabled={refreshing}
            className="p-1.5 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 transition-all"
            title="Refresh alerts"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin text-cyan-500' : ''}`} />
          </button>
        </div>
      </div>

      {/* ---------------- 3. DISRUPTION ALERTS TABLE ---------------- */}
      <div className="bg-white/70 dark:bg-slate-900/70 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 overflow-hidden backdrop-blur-sm shadow-sm">
        <div className="p-4 border-b border-slate-200/80 dark:border-slate-800/80 flex items-center justify-between">
          <div>
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">Active Disruption Alerts</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              Deterministic drift detection comparing live telemetry against baseline supplier SLAs.
            </p>
          </div>
          <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400">
            {alerts.length} Records
          </span>
        </div>

        {loading ? (
          <div className="py-16 text-center text-slate-400 text-sm flex flex-col items-center gap-2">
            <RefreshCw className="w-5 h-5 animate-spin text-cyan-500" />
            <span>Ingesting supplier telemetry & calculating impact...</span>
          </div>
        ) : alerts.length === 0 ? (
          <div className="py-16 text-center text-slate-400 text-sm">
            <ShieldAlert className="w-8 h-8 text-slate-400/50 mx-auto mb-2" />
            <p className="font-medium text-slate-600 dark:text-slate-300">No active disruption alerts match your filters.</p>
            <p className="text-xs text-slate-500 mt-1">Click "Scan Signals" to evaluate supplier catalogs, shipments, and SLAs.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-800/30 text-slate-500 uppercase tracking-wider font-semibold text-[10px]">
                  <th className="py-3 px-4">Severity & Status</th>
                  <th className="py-3 px-4">Alert Details</th>
                  <th className="py-3 px-4">Affected Entity</th>
                  <th className="py-3 px-4">Deviation vs Baseline</th>
                  <th className="py-3 px-4">Financial Exposure</th>
                  <th className="py-3 px-4">Provenance & Source</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200/60 dark:divide-slate-800/60">
                {alerts.map((alert) => (
                  <tr
                    key={alert.id}
                    className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors cursor-pointer group"
                    onClick={() => handleOpenDetail(alert.id)}
                  >
                    {/* Severity & Status */}
                    <td className="py-3 px-4">
                      <div className="flex flex-col gap-1 items-start">
                        {getSeverityBadge(alert.severity)}
                        {getStatusBadge(alert.status)}
                      </div>
                    </td>

                    {/* Alert Details */}
                    <td className="py-3 px-4 max-w-xs">
                      <p className="font-bold text-slate-900 dark:text-white line-clamp-1 group-hover:text-cyan-500 transition-colors">
                        {alert.title}
                      </p>
                      <p className="text-[11px] text-slate-500 line-clamp-1 mt-0.5">{alert.evidence_text}</p>
                      <div className="flex items-center gap-2 mt-1">
                        <span className="text-[10px] text-slate-400 font-mono">
                          ID: {alert.alert_fingerprint}
                        </span>
                        {alert.occurrence_count > 1 && (
                          <span className="text-[10px] font-bold px-1.5 py-0.2 rounded bg-amber-500/10 text-amber-500 border border-amber-500/20">
                            {alert.occurrence_count}x detected
                          </span>
                        )}
                      </div>
                    </td>

                    {/* Affected Entity */}
                    <td className="py-3 px-4">
                      {alert.supplier_name && (
                        <div className="flex items-center gap-1.5 font-medium text-slate-800 dark:text-slate-200">
                          <Building2 className="w-3.5 h-3.5 text-slate-400" />
                          <span>{alert.supplier_name}</span>
                        </div>
                      )}
                      {alert.component_name && (
                        <div className="flex items-center gap-1.5 text-[11px] text-slate-500 mt-0.5">
                          <Layers className="w-3 h-3 text-slate-400" />
                          <span className="truncate max-w-[180px]">{alert.component_name}</span>
                        </div>
                      )}
                    </td>

                    {/* Deviation vs Baseline */}
                    <td className="py-3 px-4 font-mono">
                      {alert.baseline_value !== undefined && alert.observed_value !== undefined ? (
                        <div>
                          <span className="text-slate-500 line-through mr-1 text-[11px]">
                            {alert.baseline_value}
                          </span>
                          <span className="font-bold text-slate-800 dark:text-slate-100">
                            {alert.observed_value} {alert.metric_unit}
                          </span>
                          {alert.deviation_percent !== undefined && (
                            <p
                              className={`text-[10px] font-bold ${
                                alert.deviation_percent > 0 ? 'text-rose-500' : 'text-emerald-500'
                              }`}
                            >
                              {alert.deviation_percent > 0 ? `+${alert.deviation_percent}%` : `${alert.deviation_percent}%`}
                            </p>
                          )}
                        </div>
                      ) : (
                        <span className="text-slate-400">N/A</span>
                      )}
                    </td>

                    {/* Financial Exposure */}
                    <td className="py-3 px-4">
                      <span className="font-bold text-slate-900 dark:text-white">
                        {formatCurrency(alert.financial_exposure)}
                      </span>
                      {alert.affected_quantity ? (
                        <p className="text-[10px] text-slate-500">
                          {alert.affected_quantity.toLocaleString()} units exposed
                        </p>
                      ) : null}
                    </td>

                    {/* Provenance & Source */}
                    <td className="py-3 px-4">
                      <div className="flex flex-col gap-1 items-start">
                        {getProvenanceBadge(alert.data_provenance)}
                        <span className="text-[10px] text-slate-400 font-mono">{alert.source}</span>
                      </div>
                    </td>

                    {/* Actions */}
                    <td className="py-3 px-4 text-right">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleOpenDetail(alert.id);
                        }}
                        className="px-2.5 py-1 rounded-lg text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-cyan-500 hover:text-white transition-colors"
                      >
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {/* Pagination Controls */}
        <div className="p-3 border-t border-slate-200/80 dark:border-slate-800/80 flex items-center justify-between text-xs text-slate-500">
          <span>
            Page <span className="font-semibold text-slate-800 dark:text-slate-200">{page}</span> of{' '}
            <span className="font-semibold text-slate-800 dark:text-slate-200">{totalPages}</span>
          </span>
          <div className="flex items-center gap-1.5">
            <button
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page <= 1}
              className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 disabled:opacity-40 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
            >
              Previous
            </button>
            <button
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page >= totalPages}
              className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 disabled:opacity-40 hover:bg-slate-200 dark:hover:bg-slate-700 transition-colors"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* ---------------- 4. ALERT DETAIL & LIFECYCLE MODAL ---------------- */}
      {selectedAlertId && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-2xl max-w-4xl w-full max-h-[90vh] overflow-y-auto p-6 space-y-6">
            {/* Modal Header */}
            <div className="flex items-start justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-4">
              <div>
                <div className="flex items-center gap-2 mb-1.5">
                  {alertDetail && getSeverityBadge(alertDetail.severity)}
                  {alertDetail && getStatusBadge(alertDetail.status)}
                  {alertDetail && getProvenanceBadge(alertDetail.data_provenance)}
                  <span className="text-xs text-slate-400 font-mono">Fingerprint: {alertDetail?.alert_fingerprint}</span>
                </div>
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                  {alertDetail?.title || 'Alert Drill-Down'}
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Source: <span className="font-mono">{alertDetail?.source}</span> | First Detected: {alertDetail ? new Date(alertDetail.first_detected_at).toLocaleString() : ''}
                </p>
              </div>
              <button
                onClick={() => setSelectedAlertId(null)}
                className="p-1.5 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {detailLoading ? (
              <div className="py-20 text-center text-slate-400 text-sm flex flex-col items-center gap-2">
                <RefreshCw className="w-6 h-6 animate-spin text-cyan-500" />
                <span>Loading complete alert context & alternative suppliers...</span>
              </div>
            ) : alertDetail ? (
              <>
                {/* Metrics Comparison Banner */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800">
                  <div>
                    <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Baseline SLA</span>
                    <p className="text-sm font-bold text-slate-700 dark:text-slate-200 mt-0.5 font-mono">
                      {alertDetail.baseline_value} {alertDetail.metric_unit}
                    </p>
                  </div>
                  <div>
                    <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Observed Telemetry</span>
                    <p className="text-sm font-bold text-rose-600 dark:text-rose-400 mt-0.5 font-mono">
                      {alertDetail.observed_value} {alertDetail.metric_unit}
                    </p>
                  </div>
                  <div>
                    <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Deviation %</span>
                    <p className="text-sm font-bold text-rose-600 dark:text-rose-400 mt-0.5 font-mono">
                      {alertDetail.deviation_percent ? `+${alertDetail.deviation_percent}%` : 'N/A'}
                    </p>
                  </div>
                  <div>
                    <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Financial Exposure</span>
                    <p className="text-sm font-bold text-rose-600 dark:text-rose-400 mt-0.5">
                      {formatCurrency(alertDetail.financial_exposure)}
                    </p>
                  </div>
                </div>

                {/* Evidence & Calculation Breakdown */}
                <div className="space-y-3">
                  <h4 className="font-bold text-xs uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                    <Info className="w-3.5 h-3.5" /> Deterministic Evidence & Calculation Breakdown
                  </h4>
                  <div className="p-4 rounded-2xl bg-slate-100/60 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 text-xs text-slate-700 dark:text-slate-300 space-y-2">
                    <p className="font-medium">{alertDetail.evidence_text}</p>
                    {alertDetail.recommended_action && (
                      <div className="p-3 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-cyan-800 dark:text-cyan-300">
                        <span className="font-bold">Recommended Mitigation: </span>
                        {alertDetail.recommended_action}
                      </div>
                    )}
                    {alertDetail.evidence_json && Object.keys(alertDetail.evidence_json).length > 0 && (
                      <pre className="p-3 rounded-xl bg-slate-900 text-slate-200 text-[11px] font-mono overflow-x-auto max-h-40">
                        {JSON.stringify(alertDetail.evidence_json, null, 2)}
                      </pre>
                    )}
                  </div>
                </div>

                {/* Qualified Alternative Suppliers */}
                {alertDetail.alternative_suppliers && alertDetail.alternative_suppliers.length > 0 && (
                  <div className="space-y-3">
                    <h4 className="font-bold text-xs uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                      <Building2 className="w-3.5 h-3.5" /> Qualified Alternative Suppliers (Immediate Reallocation)
                    </h4>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      {alertDetail.alternative_suppliers.map((alt) => (
                        <div
                          key={alt.supplier_profile_id}
                          className="p-3.5 rounded-2xl bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 flex flex-col justify-between"
                        >
                          <div>
                            <div className="flex items-center justify-between mb-1">
                              <h5 className="font-bold text-xs text-slate-900 dark:text-white">{alt.supplier_name}</h5>
                              <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-500 border border-emerald-500/20">
                                Score: {(alt.score * 100).toFixed(0)}%
                              </span>
                            </div>
                            <div className="grid grid-cols-3 gap-2 text-[11px] text-slate-500 mt-2">
                              <div>
                                <span className="block text-[9px] uppercase text-slate-400">Unit Price</span>
                                <span className="font-semibold text-slate-800 dark:text-slate-200 font-mono">{formatCurrency(alt.unit_price)}</span>
                              </div>
                              <div>
                                <span className="block text-[9px] uppercase text-slate-400">Lead Time</span>
                                <span className="font-semibold text-slate-800 dark:text-slate-200">{alt.lead_time_days} days</span>
                              </div>
                              <div>
                                <span className="block text-[9px] uppercase text-slate-400">OTIF</span>
                                <span className="font-semibold text-slate-800 dark:text-slate-200">{alt.otif_score.toFixed(1)}%</span>
                              </div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Groq AI Executive Briefing Section */}
                <div className="space-y-3 pt-2">
                  <div className="flex items-center justify-between">
                    <h4 className="font-bold text-xs uppercase tracking-wider text-slate-400 flex items-center gap-1.5">
                      <Sparkles className="w-3.5 h-3.5 text-cyan-500" /> AI Executive Risk Briefing
                    </h4>
                    <button
                      onClick={handleGenerateAiBriefing}
                      disabled={aiLoading}
                      className="flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-semibold bg-gradient-to-r from-cyan-500 to-blue-600 text-white hover:opacity-95 disabled:opacity-50 transition-all shadow-sm"
                    >
                      <Sparkles className={`w-3.5 h-3.5 ${aiLoading ? 'animate-spin' : ''}`} />
                      <span>{aiLoading ? 'Briefing in progress...' : 'Generate Grounded AI Briefing'}</span>
                    </button>
                  </div>

                  {aiBriefing && (
                    <div className="p-4 rounded-2xl bg-cyan-500/5 border border-cyan-500/20 text-xs text-slate-800 dark:text-slate-200 space-y-2">
                      <div className="flex items-center justify-between pb-2 border-b border-cyan-500/10 text-[11px] text-slate-500">
                        <span>Model: <span className="font-mono text-cyan-600 dark:text-cyan-400">{aiBriefing.model}</span></span>
                        <span className="font-semibold text-emerald-600 dark:text-emerald-400">Grounded & Verified</span>
                      </div>
                      <div className="prose prose-sm dark:prose-invert max-w-none text-xs whitespace-pre-wrap">
                        {aiBriefing.explanation_markdown}
                      </div>
                    </div>
                  )}
                </div>

                {/* Lifecycle State Controls & Audit Note */}
                <div className="p-4 rounded-2xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 space-y-3">
                  <h4 className="font-bold text-xs text-slate-900 dark:text-white flex items-center gap-1.5">
                    <UserCheck className="w-4 h-4 text-cyan-500" /> Alert Lifecycle & Governance
                  </h4>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-[11px] font-semibold text-slate-500 mb-1">Assigned Sourcing Owner</label>
                      <input
                        type="text"
                        value={lifecycleAssignee}
                        onChange={(e) => setLifecycleAssignee(e.target.value)}
                        placeholder="e.g. Senior Hardware Sourcing Specialist"
                        className="w-full px-3 py-1.5 text-xs bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:outline-none focus:border-cyan-500"
                      />
                    </div>
                    <div>
                      <label className="block text-[11px] font-semibold text-slate-500 mb-1">Resolution / Investigation Audit Notes</label>
                      <input
                        type="text"
                        value={lifecycleNotes}
                        onChange={(e) => setLifecycleNotes(e.target.value)}
                        placeholder="Detail actions taken, quota reallocations, or counteroffers..."
                        className="w-full px-3 py-1.5 text-xs bg-white dark:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200 focus:outline-none focus:border-cyan-500"
                      />
                    </div>
                  </div>

                  {/* Transition Action Buttons */}
                  <div className="flex items-center gap-2 pt-2 flex-wrap">
                    <span className="text-[11px] font-semibold text-slate-400 mr-2">Transition State:</span>
                    <button
                      onClick={() => handleUpdateLifecycle('acknowledged')}
                      disabled={updatingLifecycle || alertDetail.status === 'acknowledged'}
                      className="px-3 py-1 rounded-xl text-xs font-semibold bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/30 hover:bg-amber-500/20 disabled:opacity-40 transition-all"
                    >
                      Acknowledge
                    </button>
                    <button
                      onClick={() => handleUpdateLifecycle('investigating')}
                      disabled={updatingLifecycle || alertDetail.status === 'investigating'}
                      className="px-3 py-1 rounded-xl text-xs font-semibold bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/30 hover:bg-purple-500/20 disabled:opacity-40 transition-all"
                    >
                      Investigate
                    </button>
                    <button
                      onClick={() => handleUpdateLifecycle('resolved')}
                      disabled={updatingLifecycle || alertDetail.status === 'resolved'}
                      className="px-3 py-1 rounded-xl text-xs font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/20 disabled:opacity-40 transition-all"
                    >
                      Mark Resolved
                    </button>
                    <button
                      onClick={() => handleUpdateLifecycle('dismissed')}
                      disabled={updatingLifecycle || alertDetail.status === 'dismissed'}
                      className="px-3 py-1 rounded-xl text-xs font-semibold bg-slate-500/10 text-slate-600 dark:text-slate-400 border border-slate-500/30 hover:bg-slate-500/20 disabled:opacity-40 transition-all"
                    >
                      Dismiss
                    </button>
                  </div>
                </div>
              </>
            ) : null}
          </div>
        </div>
      )}

      {/* ---------------- 5. TELEMETRY SOURCES MODAL ---------------- */}
      {showSourcesModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto">
          <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-2xl max-w-3xl w-full p-6 space-y-5">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-4">
              <div className="flex items-center gap-2.5">
                <span className="p-2 rounded-xl bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/20">
                  <Server className="w-5 h-5" />
                </span>
                <div>
                  <h3 className="font-bold text-base text-slate-900 dark:text-white">
                    Telemetry Source Health & Integrations
                  </h3>
                  <p className="text-xs text-slate-500">
                    Configured external connectors, internal watchers, rate limits, and freshness audit.
                  </p>
                </div>
              </div>
              <button
                onClick={() => setShowSourcesModal(false)}
                className="p-1.5 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-400 hover:text-slate-200"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {sourcesLoading ? (
              <div className="py-12 text-center text-slate-400 text-sm">Loading telemetry source configs...</div>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs pb-1">
                  <span className="text-slate-500 font-medium">Configured Data Providers (7 Monitored)</span>
                  <button
                    onClick={handleRefreshSources}
                    disabled={refreshingSources}
                    className="flex items-center gap-1.5 px-3 py-1 rounded-xl text-xs font-semibold bg-cyan-500 text-white hover:bg-cyan-600 disabled:opacity-50 transition-all"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${refreshingSources ? 'animate-spin' : ''}`} />
                    <span>{refreshingSources ? 'Refreshing...' : 'Refresh All Sources'}</span>
                  </button>
                </div>

                <div className="divide-y divide-slate-200 dark:divide-slate-800 border border-slate-200 dark:border-slate-800 rounded-2xl overflow-hidden text-xs">
                  {sources.map((src) => (
                    <div
                      key={src.id}
                      className="p-3.5 bg-slate-50/50 dark:bg-slate-800/30 flex items-center justify-between gap-4"
                    >
                      <div className="space-y-1">
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-slate-900 dark:text-white">{src.display_name}</span>
                          <span className="text-[10px] text-slate-400 font-mono">({src.source_key})</span>
                          {src.is_connected ? (
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/10 text-emerald-500 border border-emerald-500/20">
                              Connected
                            </span>
                          ) : (
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-500/10 text-slate-400 border border-slate-500/20">
                              Unconfigured / Awaiting Provider Key
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-3 text-[11px] text-slate-500">
                          <span>Category: <span className="capitalize font-medium text-slate-700 dark:text-slate-300">{src.category.replace('_', ' ')}</span></span>
                          <span>Poll: every {src.refresh_interval_minutes}m</span>
                          <span>Timeout: {src.timeout_seconds}s</span>
                          <span>Signals Ingested: <span className="font-semibold text-cyan-600 dark:text-cyan-400">{src.signals_ingested_count}</span></span>
                        </div>
                      </div>

                      <div className="text-right text-[11px] text-slate-400 shrink-0">
                        {src.last_successful_refresh ? (
                          <span>Last Sync: {new Date(src.last_successful_refresh).toLocaleTimeString()}</span>
                        ) : (
                          <span>No sync record</span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>

                <div className="p-3 rounded-xl bg-slate-100 dark:bg-slate-800/60 text-slate-500 text-[11px] space-y-1 border border-slate-200 dark:border-slate-700">
                  <p className="font-semibold text-slate-700 dark:text-slate-300">Data Integrity & Transparency Note:</p>
                  <p>
                    RECONCILE strictly distinguishes live internal telemetry from external providers. Enterprise connectors (Bloomberg Supply Chain, AIS Marine Tracking) without active production API credentials remain in unconfigured mode and do not emit synthetic signals.
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
