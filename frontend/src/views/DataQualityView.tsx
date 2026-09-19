import React, { useState, useEffect } from 'react';
import {
  ShieldCheck,
  AlertTriangle,
  AlertOctagon,
  RefreshCw,
  Search,
  Filter,
  CheckCircle2,
  Database,
  Sparkles,
  Info,
} from 'lucide-react';
import { api } from '../api/client';
import { DataQualityAuditResponse } from '../types';

export const DataQualityView: React.FC = () => {
  const [auditData, setAuditData] = useState<DataQualityAuditResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [auditing, setAuditing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filterSeverity, setFilterSeverity] = useState<'all' | 'critical' | 'warning'>('all');
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    loadDataQualitySummary();
  }, []);

  const loadDataQualitySummary = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getDataQualitySummary();
      setAuditData(data);
    } catch (err: any) {
      console.error('Failed to load data quality summary:', err);
      setError(err?.message || 'Failed to load enterprise data quality metrics.');
    } finally {
      setLoading(false);
    }
  };

  const handleRunAudit = async () => {
    setAuditing(true);
    setError(null);
    try {
      const result = await api.runDataQualityAudit();
      setAuditData(result);
    } catch (err: any) {
      console.error('Failed to trigger deep audit:', err);
      setError(err?.message || 'Failed to execute deep data quality audit.');
    } finally {
      setAuditing(false);
    }
  };

  const getSeverityBadge = (sev: string) => {
    if (sev === 'critical') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-500/10 text-rose-400 border border-rose-500/20">
          <AlertOctagon className="w-3 h-3" /> CRITICAL
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-500/10 text-amber-400 border border-amber-500/20">
        <AlertTriangle className="w-3 h-3" /> WARNING
      </span>
    );
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'HEALTHY':
        return 'text-emerald-400 border-emerald-500/20 bg-emerald-500/10';
      case 'WARNINGS':
        return 'text-amber-400 border-amber-500/20 bg-amber-500/10';
      case 'CRITICAL':
        return 'text-rose-400 border-rose-500/20 bg-rose-500/10';
      default:
        return 'text-slate-400 border-slate-500/20 bg-slate-500/10';
    }
  };

  const filteredIssues = (auditData?.issues || []).filter((issue) => {
    const matchesSeverity = filterSeverity === 'all' || issue.severity === filterSeverity;
    const matchesSearch =
      issue.entity_label.toLowerCase().includes(searchTerm.toLowerCase()) ||
      issue.issue_type.toLowerCase().includes(searchTerm.toLowerCase()) ||
      issue.details.toLowerCase().includes(searchTerm.toLowerCase()) ||
      issue.field_name.toLowerCase().includes(searchTerm.toLowerCase());
    return matchesSeverity && matchesSearch;
  });

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800/80 pb-5">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-teal-500/10 border border-teal-500/20 text-teal-400">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-semibold text-white tracking-tight">Enterprise Master Data Quality</h1>
                <span className="px-2 py-0.5 rounded text-[11px] font-mono tracking-wide bg-teal-500/10 text-teal-400 border border-teal-500/20">
                  REAL-TIME INTEGRITY AUDIT
                </span>
              </div>
              <p className="text-sm text-slate-400 mt-0.5">
                Automated continuous validation of supplier parameters, quotations, contracts, and lead-time constraints.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={loadDataQualitySummary}
            disabled={loading || auditing}
            className="px-3.5 py-2 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 text-sm font-medium flex items-center gap-2 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={handleRunAudit}
            disabled={auditing}
            className="px-4 py-2 rounded-lg bg-teal-600 hover:bg-teal-500 text-white text-sm font-medium flex items-center gap-2 shadow-lg shadow-teal-500/20 transition-all disabled:opacity-50"
          >
            <Sparkles className={`w-4 h-4 ${auditing ? 'animate-spin' : ''}`} />
            {auditing ? 'Running Deep Audit...' : 'Run Master Audit'}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-300 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <AlertOctagon className="w-5 h-5 text-rose-400 shrink-0" />
            <span className="text-sm font-medium">{error}</span>
          </div>
          <button
            onClick={loadDataQualitySummary}
            className="px-3 py-1 bg-rose-500/20 hover:bg-rose-500/30 text-rose-300 rounded text-xs font-semibold"
          >
            Retry
          </button>
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Health Score Gauge */}
        <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Overall Data Health</span>
            <ShieldCheck className="w-4 h-4 text-teal-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold font-mono text-white">
              {auditData ? `${auditData.overall_score}%` : '---'}
            </span>
            {auditData && (
              <span className={`px-2 py-0.5 rounded text-[10px] font-semibold border ${getStatusColor(auditData.status)}`}>
                {auditData.status}
              </span>
            )}
          </div>
          <div className="w-full bg-slate-800 rounded-full h-1.5 mt-3 overflow-hidden">
            <div
              className={`h-1.5 rounded-full transition-all duration-500 ${
                (auditData?.overall_score || 0) > 80
                  ? 'bg-emerald-400'
                  : (auditData?.overall_score || 0) > 60
                  ? 'bg-amber-400'
                  : 'bg-rose-400'
              }`}
              style={{ width: `${auditData?.overall_score || 0}%` }}
            />
          </div>
        </div>

        {/* Entities Audited */}
        <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Entities Audited</span>
            <Database className="w-4 h-4 text-blue-400" />
          </div>
          <p className="text-2xl font-bold text-white mt-2">
            {auditData?.entities_audited ?? 0}
          </p>
          <div className="text-xs text-slate-500 mt-1">Suppliers, Quotations, Components</div>
        </div>

        {/* Critical Defects */}
        <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Critical Defects</span>
            <AlertOctagon className="w-4 h-4 text-rose-400" />
          </div>
          <p className="text-2xl font-bold text-rose-400 mt-2">
            {auditData?.critical_count ?? 0}
          </p>
          <div className="text-xs text-slate-500 mt-1">Zero-price, broken FKs, missing caps</div>
        </div>

        {/* Advisory Warnings */}
        <div className="p-4 rounded-xl bg-slate-900/60 border border-slate-800/80">
          <div className="flex items-center justify-between text-slate-400 text-xs font-medium">
            <span>Advisory Warnings</span>
            <AlertTriangle className="w-4 h-4 text-amber-400" />
          </div>
          <p className="text-2xl font-bold text-amber-400 mt-2">
            {auditData?.warnings_count ?? 0}
          </p>
          <div className="text-xs text-slate-500 mt-1">Stale quotes, outlier lead times</div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="flex flex-col sm:flex-row items-center justify-between gap-3 bg-slate-900/60 p-3 rounded-xl border border-slate-800/80">
        <div className="relative w-full sm:w-80">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            placeholder="Search entity, defect or remediation..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-9 pr-4 py-1.5 bg-slate-950 border border-slate-800 rounded-lg text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-teal-500/50"
          />
        </div>

        <div className="flex items-center gap-1.5 self-end sm:self-center">
          <span className="text-xs text-slate-500 mr-1 flex items-center gap-1">
            <Filter className="w-3.5 h-3.5" /> Severity:
          </span>
          {(['all', 'critical', 'warning'] as const).map((sev) => (
            <button
              key={sev}
              onClick={() => setFilterSeverity(sev)}
              className={`px-2.5 py-1 rounded-md text-xs font-medium capitalize transition-colors ${
                filterSeverity === sev
                  ? 'bg-teal-500/20 text-teal-300 border border-teal-500/30'
                  : 'bg-slate-950 text-slate-400 border border-slate-800 hover:text-white'
              }`}
            >
              {sev}
            </button>
          ))}
        </div>
      </div>

      {/* Defects Table */}
      <div className="bg-slate-900/60 border border-slate-800/80 rounded-xl overflow-hidden">
        <div className="p-4 border-b border-slate-800/80 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-white">Detected Master Data Discrepancies</h3>
          <span className="text-xs text-slate-500 font-mono">
            Showing {filteredIssues.length} of {auditData?.issues?.length || 0} issues
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/60 text-slate-400 uppercase tracking-wider font-semibold border-b border-slate-800/80">
              <tr>
                <th className="p-3.5">Severity</th>
                <th className="p-3.5">Entity / Scope</th>
                <th className="p-3.5">Issue Classification</th>
                <th className="p-3.5">Root Cause Details</th>
                <th className="p-3.5">Suggested Actionable Remediation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {filteredIssues.length === 0 ? (
                <tr>
                  <td colSpan={5} className="p-8 text-center text-slate-500">
                    <div className="flex flex-col items-center justify-center gap-2">
                      <CheckCircle2 className="w-6 h-6 text-emerald-400" />
                      <span>Zero defects found matching the current criteria. Master data is verified.</span>
                    </div>
                  </td>
                </tr>
              ) : (
                filteredIssues.map((issue, idx) => (
                  <tr key={idx} className="hover:bg-slate-800/30 transition-colors">
                    <td className="p-3.5 whitespace-nowrap">{getSeverityBadge(issue.severity)}</td>
                    <td className="p-3.5 whitespace-nowrap">
                      <div className="font-semibold text-slate-200">{issue.entity_label}</div>
                      <div className="text-[11px] text-slate-500 font-mono">
                        {issue.entity_type} • {issue.field_name}
                      </div>
                    </td>
                    <td className="p-3.5 whitespace-nowrap font-mono text-slate-300">
                      {issue.issue_type}
                    </td>
                    <td className="p-3.5 text-slate-300 max-w-sm">
                      {issue.details}
                    </td>
                    <td className="p-3.5 max-w-sm">
                      <div className="flex items-start gap-1.5 text-teal-300 bg-teal-500/10 p-2 rounded border border-teal-500/20">
                        <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                        <span className="text-[11px]">{issue.remediation_action}</span>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Provenance note footer */}
        {auditData?.provenance_note && (
          <div className="p-3 bg-slate-950/80 border-t border-slate-800/80 text-[11px] text-slate-500 flex items-center justify-between">
            <span>Provenance: {auditData.provenance_note}</span>
            <span>Audited at: {new Date(auditData.audit_timestamp).toLocaleString()}</span>
          </div>
        )}
      </div>
    </div>
  );
};
