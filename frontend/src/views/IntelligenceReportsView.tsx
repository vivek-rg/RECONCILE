import React, { useState, useEffect, useCallback } from 'react';
import {
  FileText,
  TrendingUp,
  ShieldAlert,
  IndianRupee,
  Layers,
  Sparkles,
  Download,
  Printer,
  RefreshCw,
  Search,
  Filter,
  CheckCircle2,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  Info,
  Calendar,
  Cpu,
  ArrowUpRight,
  ArrowDownRight,
  ShieldCheck,
  Award,
  Clock,
} from 'lucide-react';
import { api } from '../api/client';
import { formatCurrency } from '../utils/format';
import {
  ReportsOverviewData,
  SourcingAnalysisReport,
  NegotiationPerformanceReport,
  SupplierRiskReport,
  SpendAnalysisReport,
  AiExecutiveSummaryResponse,
} from '../types';
import { DisruptionMonitoringSection } from '../components/DisruptionMonitoringSection';

type ActiveReportType = 'sourcing-analysis' | 'negotiation-performance' | 'supplier-risk' | 'spend-analysis' | 'disruption-monitoring';

export const IntelligenceReportsView: React.FC = () => {
  const [activeReport, setActiveReport] = useState<ActiveReportType>('sourcing-analysis');
  const [overview, setOverview] = useState<ReportsOverviewData | null>(null);

  // Filter States
  const [dateRangeDays, setDateRangeDays] = useState<number>(180);
  const [selectedCategory, setSelectedCategory] = useState<string>('Display');
  const [selectedStrategy, setSelectedStrategy] = useState<string>('balanced');
  const [searchQuery, setSearchQuery] = useState<string>('');

  // Report Data States
  const [sourcingReport, setSourcingReport] = useState<SourcingAnalysisReport | null>(null);
  const [negotiationReport, setNegotiationReport] = useState<NegotiationPerformanceReport | null>(null);
  const [riskReport, setRiskReport] = useState<SupplierRiskReport | null>(null);
  const [spendReport, setSpendReport] = useState<SpendAnalysisReport | null>(null);

  // UI State
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedDrillDown, setSelectedDrillDown] = useState<any | null>(null);
  const [aiSummary, setAiSummary] = useState<AiExecutiveSummaryResponse | null>(null);
  const [isAiLoading, setIsAiLoading] = useState<boolean>(false);
  const [isSummaryExpanded, setIsSummaryExpanded] = useState<boolean>(true);

  // Load High-Level Overview
  useEffect(() => {
    api.getReportsOverview()
      .then((data) => setOverview(data))
      .catch((err) => console.error('Failed to load reports overview:', err));
  }, []);

  // Fetch Report Data based on active tab and filters
  const loadReportData = useCallback(async () => {
    if (activeReport === 'disruption-monitoring') {
      setLoading(false);
      setRefreshing(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      if (activeReport === 'sourcing-analysis') {
        const data = await api.getSourcingAnalysisReport({
          category: selectedCategory === 'All' ? 'Display' : selectedCategory,
          strategy: selectedStrategy,
          batch_quantity: 25000,
        });
        setSourcingReport(data);
      } else if (activeReport === 'negotiation-performance') {
        const data = await api.getNegotiationPerformanceReport({
          date_range_days: dateRangeDays,
          status_filter: 'all',
        });
        setNegotiationReport(data);
      } else if (activeReport === 'supplier-risk') {
        const data = await api.getSupplierRiskReport({
          category: selectedCategory === 'All' ? 'all' : selectedCategory,
        });
        setRiskReport(data);
      } else if (activeReport === 'spend-analysis') {
        const data = await api.getSpendAnalysisReport({
          date_range_days: dateRangeDays,
          category: selectedCategory === 'All' ? 'all' : selectedCategory,
        });
        setSpendReport(data);
      }
    } catch (err: any) {
      console.error('Error fetching report:', err);
      setError(err?.message || 'Failed to load report data from Supabase backend.');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [activeReport, selectedCategory, selectedStrategy, dateRangeDays]);

  useEffect(() => {
    loadReportData();
    setAiSummary(null); // Reset AI summary when switching reports
  }, [loadReportData]);

  // Handle AI Executive Summary Request
  const handleGenerateAiSummary = async () => {
    setIsAiLoading(true);
    try {
      let currentData: any = null;
      if (activeReport === 'sourcing-analysis') currentData = sourcingReport;
      else if (activeReport === 'negotiation-performance') currentData = negotiationReport;
      else if (activeReport === 'supplier-risk') currentData = riskReport;
      else if (activeReport === 'spend-analysis') currentData = spendReport;
      else if (activeReport === 'disruption-monitoring') {
        const alertsData = await api.getDisruptionAlerts();
        currentData = alertsData;
      }

      if (!currentData) return;

      const res = await api.getAiExecutiveSummary(activeReport, currentData);
      setAiSummary(res);
      setIsSummaryExpanded(true);
    } catch (err: any) {
      console.error('AI summary error:', err);
      alert(`Could not generate AI Executive Summary: ${err.message}`);
    } finally {
      setIsAiLoading(false);
    }
  };

  // Handle CSV Download
  const handleExportCsv = async () => {
    try {
      let currentData: any = null;
      if (activeReport === 'sourcing-analysis') currentData = sourcingReport;
      else if (activeReport === 'negotiation-performance') currentData = negotiationReport;
      else if (activeReport === 'supplier-risk') currentData = riskReport;
      else if (activeReport === 'spend-analysis') currentData = spendReport;
      else if (activeReport === 'disruption-monitoring') {
        const alertsData = await api.getDisruptionAlerts();
        await api.downloadDisruptionAlertsCsv(alertsData.alerts, alertsData.summary);
        return;
      }

      if (!currentData) return;
      await api.downloadReportCsv(activeReport, currentData);
    } catch (err: any) {
      alert(`Export failed: ${err.message}`);
    }
  };

  // Handle Print/PDF
  const handlePrint = () => {
    window.print();
  };

  const categoriesList = ['All', 'Display', 'RAM', 'Camera', 'Battery', 'Processor', 'Storage', 'Sensors'];

  return (
    <div className="space-y-6 pb-12">
      {/* ---------------- 1. WORKSPACE HEADER & NAVIGATION TABS ---------------- */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 bg-white/70 dark:bg-slate-900/70 p-5 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-md shadow-sm">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="p-2 rounded-xl bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/20">
              <FileText className="w-5 h-5" />
            </span>
            <div>
              <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">
                Intelligence Reports & Decision Analytics
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Authoritative Supabase reporting across sourcing, multi-agent negotiation, supplier risk & commercial spend.
              </p>
            </div>
          </div>
        </div>

        {/* Global Action Toolbar */}
        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={handleGenerateAiSummary}
            disabled={isAiLoading || loading}
            className="flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-semibold bg-gradient-to-r from-cyan-500 to-blue-600 text-white shadow-md shadow-cyan-500/20 hover:opacity-95 disabled:opacity-50 transition-all"
          >
            <Sparkles className={`w-3.5 h-3.5 ${isAiLoading ? 'animate-spin' : ''}`} />
            <span>{isAiLoading ? 'Synthesizing...' : 'AI Executive Summary'}</span>
          </button>

          <button
            onClick={handleExportCsv}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 transition-all"
            title="Download RFC 4180 CSV sanitized against formula injection"
          >
            <Download className="w-3.5 h-3.5 text-slate-500" />
            <span>Export CSV</span>
          </button>

          <button
            onClick={handlePrint}
            className="flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 transition-all"
            title="Print or Save as PDF"
          >
            <Printer className="w-3.5 h-3.5 text-slate-500" />
            <span>Print / PDF</span>
          </button>

          <button
            onClick={() => {
              setRefreshing(true);
              loadReportData();
            }}
            disabled={refreshing}
            className="p-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 transition-all"
            title="Refresh Report Data"
          >
            <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin text-cyan-500' : ''}`} />
          </button>
        </div>
      </div>

      {/* ---------------- HIGH-LEVEL PORTFOLIO TELEMETRY ---------------- */}
      {overview && (
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-3 p-4 rounded-2xl bg-white/60 dark:bg-slate-900/60 border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm text-xs">
          <div>
            <span className="text-slate-400 text-[10px] uppercase font-bold tracking-wider">Components</span>
            <p className="font-bold text-slate-800 dark:text-slate-100 text-sm mt-0.5">{overview.kpis.monitored_components}</p>
          </div>
          <div>
            <span className="text-slate-400 text-[10px] uppercase font-bold tracking-wider">Suppliers</span>
            <p className="font-bold text-slate-800 dark:text-slate-100 text-sm mt-0.5">{overview.kpis.qualified_suppliers}</p>
          </div>
          <div>
            <span className="text-slate-400 text-[10px] uppercase font-bold tracking-wider">Campaigns</span>
            <p className="font-bold text-slate-800 dark:text-slate-100 text-sm mt-0.5">{overview.kpis.total_campaigns}</p>
          </div>
          <div>
            <span className="text-slate-400 text-[10px] uppercase font-bold tracking-wider">Agreed Deals</span>
            <p className="font-bold text-emerald-600 dark:text-emerald-400 text-sm mt-0.5">{overview.kpis.agreed_deals}</p>
          </div>
          <div>
            <span className="text-slate-400 text-[10px] uppercase font-bold tracking-wider">Committed PO</span>
            <p className="font-bold text-blue-600 dark:text-blue-400 text-sm mt-0.5">{formatCurrency(overview.kpis.total_committed_spend, true)}</p>
          </div>
          <div>
            <span className="text-slate-400 text-[10px] uppercase font-bold tracking-wider">Paid Spend</span>
            <p className="font-bold text-cyan-600 dark:text-cyan-400 text-sm mt-0.5">{formatCurrency(overview.kpis.total_paid_spend, true)}</p>
          </div>
          <div>
            <span className="text-slate-400 text-[10px] uppercase font-bold tracking-wider">Portfolio OTIF</span>
            <p className="font-bold text-purple-600 dark:text-purple-400 text-sm mt-0.5">{overview.kpis.portfolio_average_otif}%</p>
          </div>
        </div>
      )}

      {/* ---------------- 2. REPORT TYPE SELECTOR CARDS ---------------- */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
        {[
          {
            id: 'sourcing-analysis' as ActiveReportType,
            title: 'Sourcing Analysis',
            subtitle: 'MCDA Rankings & Landed Cost',
            icon: Layers,
            badge: sourcingReport ? `${sourcingReport.summary.eligible_candidates_count} Eligible` : 'Active',
            color: 'cyan',
          },
          {
            id: 'negotiation-performance' as ActiveReportType,
            title: 'Negotiation Performance',
            subtitle: 'Concessions & Savings Ledger',
            icon: TrendingUp,
            badge: negotiationReport ? `${formatCurrency(negotiationReport.savings_classification.negotiated_approved_savings, true)} Saved` : 'Audit',
            color: 'emerald',
          },
          {
            id: 'supplier-risk' as ActiveReportType,
            title: 'Supplier Risk & Performance',
            subtitle: 'Quarterly OTIF & HHI Index',
            icon: ShieldAlert,
            badge: riskReport ? `${riskReport.summary.suppliers_at_risk_count} At Risk` : 'Live',
            color: 'amber',
          },
          {
            id: 'spend-analysis' as ActiveReportType,
            title: 'Procurement Spend Analysis',
            subtitle: 'Committed PO vs Paid Spend',
            icon: IndianRupee,
            badge: spendReport ? `${formatCurrency(spendReport.kpi_summary.total_committed_spend, true)} Spend` : 'Verified',
            color: 'blue',
          },
          {
            id: 'disruption-monitoring' as ActiveReportType,
            title: 'Disruption & Risk Alerts',
            subtitle: 'Live Telemetry & SLAs',
            icon: AlertTriangle,
            badge: 'Live Monitor',
            color: 'rose',
          },
        ].map((item) => {
          const Icon = item.icon;
          const isActive = activeReport === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveReport(item.id)}
              className={`text-left p-4 rounded-2xl border transition-all relative overflow-hidden group ${
                isActive
                  ? 'bg-slate-900 text-white border-cyan-500/50 shadow-lg shadow-cyan-500/10 dark:bg-slate-800'
                  : 'bg-white dark:bg-slate-900/60 text-slate-800 dark:text-slate-200 border-slate-200/80 dark:border-slate-800/80 hover:border-slate-300 dark:hover:border-slate-700 hover:shadow-sm'
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <div className={`p-2 rounded-xl ${isActive ? 'bg-cyan-500/20 text-cyan-400' : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400'}`}>
                  <Icon className="w-4 h-4" />
                </div>
                <span className={`text-[11px] font-semibold px-2 py-0.5 rounded-full ${isActive ? 'bg-cyan-500/20 text-cyan-300 border border-cyan-500/30' : 'bg-slate-100 dark:bg-slate-800 text-slate-500'}`}>
                  {item.badge}
                </span>
              </div>
              <h3 className="font-bold text-sm tracking-tight">{item.title}</h3>
              <p className={`text-xs mt-0.5 ${isActive ? 'text-slate-300' : 'text-slate-500 dark:text-slate-400'}`}>
                {item.subtitle}
              </p>
            </button>
          );
        })}
      </div>

      {/* ---------------- 3. CONTEXTUAL FILTER BAR (Reports 1-4) ---------------- */}
      {activeReport !== 'disruption-monitoring' && (
        <div className="flex flex-wrap items-center justify-between gap-3 bg-white/60 dark:bg-slate-900/60 p-3 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 backdrop-blur-sm">
          <div className="flex items-center gap-2 flex-wrap text-xs">
            <span className="flex items-center gap-1 font-semibold text-slate-600 dark:text-slate-400 mr-1">
              <Filter className="w-3.5 h-3.5 text-cyan-500" />
              Filters:
            </span>

            {/* Category Filter */}
            <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
              <Cpu className="w-3.5 h-3.5 text-slate-400" />
              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                className="bg-transparent border-none text-slate-800 dark:text-slate-200 font-medium focus:outline-none cursor-pointer"
              >
                {categoriesList.map((cat) => (
                  <option key={cat} value={cat} className="dark:bg-slate-900">
                    Category: {cat}
                  </option>
                ))}
              </select>
            </div>

            {/* Strategy Filter (For Sourcing Analysis) */}
            {activeReport === 'sourcing-analysis' && (
              <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
                <Award className="w-3.5 h-3.5 text-slate-400" />
                <select
                  value={selectedStrategy}
                  onChange={(e) => setSelectedStrategy(e.target.value)}
                  className="bg-transparent border-none text-slate-800 dark:text-slate-200 font-medium focus:outline-none cursor-pointer"
                >
                  <option value="balanced" className="dark:bg-slate-900">Strategy: Balanced MCDA</option>
                  <option value="lowest_cost" className="dark:bg-slate-900">Strategy: Lowest Landed Cost</option>
                  <option value="highest_reliability" className="dark:bg-slate-900">Strategy: Highest Reliability</option>
                  <option value="fastest_delivery" className="dark:bg-slate-900">Strategy: Fastest Delivery Lead Time</option>
                </select>
              </div>
            )}

            {/* Date Range Preset (For Negotiation & Spend) */}
            {(activeReport === 'negotiation-performance' || activeReport === 'spend-analysis') && (
              <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-800 px-2 py-1 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
                <Calendar className="w-3.5 h-3.5 text-slate-400" />
                <select
                  value={dateRangeDays}
                  onChange={(e) => setDateRangeDays(Number(e.target.value))}
                  className="bg-transparent border-none text-slate-800 dark:text-slate-200 font-medium focus:outline-none cursor-pointer"
                >
                  <option value={30} className="dark:bg-slate-900">Period: Last 30 Days</option>
                  <option value={90} className="dark:bg-slate-900">Period: Last 90 Days</option>
                  <option value={180} className="dark:bg-slate-900">Period: Last 180 Days</option>
                  <option value={365} className="dark:bg-slate-900">Period: Last 1 Year</option>
                </select>
              </div>
            )}
          </div>

          {/* Search Filter */}
          <div className="relative min-w-[200px]">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter suppliers or items..."
              className="w-full pl-8 pr-3 py-1.5 rounded-xl text-xs bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-white border border-slate-200/60 dark:border-slate-700/60 focus:outline-none focus:border-cyan-500"
            />
          </div>
        </div>
      )}

      {/* ---------------- 4. AI EXECUTIVE SUMMARY CARD ---------------- */}
      {aiSummary && (
        <div className="bg-gradient-to-br from-slate-900 via-slate-900 to-slate-950 text-white rounded-2xl border border-cyan-500/30 p-5 shadow-xl shadow-cyan-500/5 relative overflow-hidden">
          <div className="flex items-center justify-between mb-3 border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2.5">
              <span className="p-1.5 rounded-lg bg-cyan-500/20 text-cyan-400 border border-cyan-500/40">
                <Sparkles className="w-4 h-4" />
              </span>
              <div>
                <h2 className="text-sm font-bold tracking-tight text-white flex items-center gap-2">
                  AI Executive Summary
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-300 border border-cyan-500/30">
                    Grounded in Supabase Telemetry
                  </span>
                </h2>
                <span className="text-[10px] text-slate-400">
                  Model: {aiSummary.model} • Zero Financial Hallucination Guardrail Active
                </span>
              </div>
            </div>

            <button
              onClick={() => setIsSummaryExpanded(!isSummaryExpanded)}
              className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800 transition-all"
            >
              {isSummaryExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
            </button>
          </div>

          {isSummaryExpanded && (
            <div className="prose prose-invert prose-xs max-w-none text-slate-300 leading-relaxed space-y-2 whitespace-pre-wrap font-sans text-xs">
              {aiSummary.executive_summary_markdown}
            </div>
          )}
        </div>
      )}

      {/* ---------------- 5. DYNAMIC REPORT CONTENT ---------------- */}
      {loading ? (
        <div className="p-12 text-center bg-white/40 dark:bg-slate-900/40 rounded-2xl border border-slate-200/80 dark:border-slate-800/80">
          <RefreshCw className="w-8 h-8 mx-auto text-cyan-500 animate-spin mb-3" />
          <p className="text-sm font-semibold text-slate-700 dark:text-slate-300">
            Querying Authoritative Supabase Telemetry...
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Executing deterministic mathematical aggregation and MCDA rankings
          </p>
        </div>
      ) : error ? (
        <div className="p-8 text-center bg-rose-500/10 rounded-2xl border border-rose-500/30 text-rose-600 dark:text-rose-400">
          <AlertTriangle className="w-8 h-8 mx-auto mb-2 text-rose-500" />
          <p className="text-sm font-bold">Report Loading Error</p>
          <p className="text-xs mt-1">{error}</p>
        </div>
      ) : (
        <div>
          {/* ============================================================ */}
          {/* TAB 1: SOURCING ANALYSIS REPORT                             */}
          {/* ============================================================ */}
          {activeReport === 'sourcing-analysis' && sourcingReport && (
            <div className="space-y-5">
              {/* Sourcing KPI Summary Banner */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Selected Component</span>
                  <p className="text-sm font-bold text-slate-900 dark:text-white mt-1 truncate">
                    {sourcingReport.component.name}
                  </p>
                  <span className="text-[10px] font-mono text-cyan-500">{sourcingReport.component.sku}</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Top-Ranked Partner</span>
                  <p className="text-sm font-bold text-emerald-600 dark:text-emerald-400 mt-1 truncate">
                    #{1} {sourcingReport.summary.top_ranked_supplier}
                  </p>
                  <span className="text-[10px] text-slate-400">Composite: {sourcingReport.summary.top_composite_score}/100</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Effective Landed Unit Cost</span>
                  <p className="text-sm font-bold text-slate-900 dark:text-white mt-1">
                    {formatCurrency(sourcingReport.summary.effective_landed_unit_cost)}
                  </p>
                  <span className="text-[10px] text-slate-400">Target: {formatCurrency(sourcingReport.component.target_unit_price)}</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Evaluated Candidates</span>
                  <p className="text-sm font-bold text-slate-900 dark:text-white mt-1">
                    {sourcingReport.summary.eligible_candidates_count} Eligible
                  </p>
                  <span className="text-[10px] text-rose-500">{sourcingReport.summary.excluded_candidates_count} Excluded</span>
                </div>
              </div>

              {/* Selection Rationale Callout */}
              <div className="p-3.5 rounded-xl bg-cyan-500/10 border border-cyan-500/20 text-xs text-slate-700 dark:text-slate-300 flex items-start gap-2.5">
                <Info className="w-4 h-4 text-cyan-500 flex-shrink-0 mt-0.5" />
                <p>
                  <strong className="text-slate-900 dark:text-white">Deterministic Sourcing Rationale: </strong>
                  {sourcingReport.summary.selection_rationale}
                </p>
              </div>

              {/* Statutory Tax & Duty Model Disclosure */}
              <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/20 text-xs text-slate-700 dark:text-slate-300 flex items-start gap-2.5">
                <Info className="w-4 h-4 text-amber-500 flex-shrink-0 mt-0.5" />
                <p>
                  <strong className="text-slate-900 dark:text-white">Statutory Duty & Logistics Disclosure: </strong>
                  Landed cost estimations apply ₹25.00/unit logistics freight, 7.5% Basic Customs Duty (Customs Tariff Act), and 18.0% IGST under Section 3(7). All monetary figures standardized to Indian Rupees (INR / ₹).
                </p>
              </div>

              {/* Ranked Competing Suppliers Table */}
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 overflow-hidden shadow-sm">
                <div className="px-5 py-3 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
                  <h3 className="font-bold text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Eligible Competing Suppliers ({sourcingReport.ranked_suppliers.length})
                  </h3>
                  <span className="text-[10px] text-slate-400">MCDA Strategy: {sourcingReport.parameters.strategy}</span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200/80 dark:border-slate-800">
                        <th className="py-3 px-4">Rank</th>
                        <th className="py-3 px-4">Supplier & Facility</th>
                        <th className="py-3 px-4 text-right">Quoted Price (₹)</th>
                        <th className="py-3 px-4 text-right">Landed Unit Cost (₹)</th>
                        <th className="py-3 px-4 text-center">Lead Time</th>
                        <th className="py-3 px-4 text-center">OTIF %</th>
                        <th className="py-3 px-4 text-center">Quality</th>
                        <th className="py-3 px-4 text-center">Composite Score</th>
                        <th className="py-3 px-4">Audit & Missing Data</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {sourcingReport.ranked_suppliers
                        .filter((s) => !searchQuery || s.supplier_name.toLowerCase().includes(searchQuery.toLowerCase()))
                        .map((s) => (
                          <tr
                            key={s.supplier_id}
                            onClick={() => setSelectedDrillDown(s)}
                            className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 cursor-pointer transition-colors"
                          >
                            <td className="py-3.5 px-4 font-bold">
                              <span className={`inline-flex items-center justify-center w-6 h-6 rounded-full text-[11px] font-bold ${
                                s.rank === 1
                                  ? 'bg-amber-500 text-white'
                                  : s.rank <= 3
                                  ? 'bg-slate-200 dark:bg-slate-700 text-slate-800 dark:text-slate-200'
                                  : 'text-slate-400'
                              }`}>
                                {s.rank}
                              </span>
                            </td>
                            <td className="py-3.5 px-4">
                              <p className="font-semibold text-slate-900 dark:text-white">{s.supplier_name}</p>
                              <span className="text-[10px] text-slate-400">{s.location} • {s.tier}</span>
                            </td>
                            <td className="py-3.5 px-4 text-right font-mono font-medium text-slate-900 dark:text-white">
                              {formatCurrency(s.quoted_unit_price)}
                            </td>
                            <td className="py-3.5 px-4 text-right font-mono font-bold text-cyan-600 dark:text-cyan-400">
                              {formatCurrency(s.landed_cost.effective_landed_unit_cost)}
                            </td>
                            <td className="py-3.5 px-4 text-center">
                              <span className="inline-flex items-center gap-1 font-mono text-slate-700 dark:text-slate-300">
                                <Clock className="w-3 h-3 text-slate-400" />
                                {s.lead_time_days}d
                              </span>
                            </td>
                            <td className="py-3.5 px-4 text-center font-mono font-medium text-emerald-600 dark:text-emerald-400">
                              {s.otif_rate_percent}%
                            </td>
                            <td className="py-3.5 px-4 text-center font-mono text-slate-700 dark:text-slate-300">
                              {s.quality_rating}%
                            </td>
                            <td className="py-3.5 px-4 text-center">
                              <span className="inline-block px-2 py-0.5 rounded-full text-[11px] font-bold font-mono bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/20">
                                {s.scores.composite_score.toFixed(1)}
                              </span>
                            </td>
                            <td className="py-3.5 px-4">
                              {s.missing_data_flags.length > 0 ? (
                                <div className="flex items-center gap-1 text-[10px] text-amber-500">
                                  <AlertTriangle className="w-3.5 h-3.5 flex-shrink-0" />
                                  <span>{s.missing_data_flags[0]}</span>
                                </div>
                              ) : (
                                <div className="flex items-center gap-1 text-[10px] text-emerald-500">
                                  <CheckCircle2 className="w-3.5 h-3.5 flex-shrink-0" />
                                  <span>Fully Audited</span>
                                </div>
                              )}
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* ============================================================ */}
          {/* TAB 2: NEGOTIATION PERFORMANCE REPORT                       */}
          {/* ============================================================ */}
          {activeReport === 'negotiation-performance' && negotiationReport && (
            <div className="space-y-5">
              {/* Savings Classification Banner (Strict Separation) */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Approved Negotiated Savings</span>
                  <p className="text-lg font-bold text-emerald-600 dark:text-emerald-400 mt-1">
                    {formatCurrency(negotiationReport.savings_classification.negotiated_approved_savings)}
                  </p>
                  <span className="text-[10px] text-emerald-500 font-medium">
                    {negotiationReport.savings_classification.negotiated_savings_percentage}% below baseline quote
                  </span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Realized Invoiced Savings</span>
                  <p className="text-lg font-bold text-cyan-600 dark:text-cyan-400 mt-1">
                    {formatCurrency(negotiationReport.savings_classification.realized_savings)}
                  </p>
                  <span className="text-[10px] text-slate-400">Strictly on delivered & reconciled POs</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Pending Proposed Savings</span>
                  <p className="text-lg font-bold text-amber-500 mt-1">
                    {formatCurrency(negotiationReport.savings_classification.proposed_savings)}
                  </p>
                  <span className="text-[10px] text-slate-400">In open counteroffer rounds</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Negotiation Efficiency</span>
                  <p className="text-lg font-bold text-slate-900 dark:text-white mt-1">
                    {negotiationReport.kpi_summary.average_rounds_to_agreement} Rounds
                  </p>
                  <span className="text-[10px] text-slate-400">Response Rate: {negotiationReport.kpi_summary.supplier_response_rate_pct}%</span>
                </div>
              </div>

              {/* Strict Governance Notice */}
              <div className="p-3.5 rounded-xl bg-slate-100 dark:bg-slate-800/60 border border-slate-200/80 dark:border-slate-700/80 text-xs text-slate-600 dark:text-slate-300 flex items-start gap-2.5">
                <ShieldCheck className="w-4 h-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                <p>
                  <strong className="text-slate-900 dark:text-white">Savings Integrity Rule: </strong>
                  {negotiationReport.savings_classification.governance_note}
                </p>
              </div>

              {/* Sessions Breakdown Table */}
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 overflow-hidden shadow-sm">
                <div className="px-5 py-3 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
                  <h3 className="font-bold text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Negotiation Sessions ({negotiationReport.sessions.length})
                  </h3>
                  <span className="text-[10px] text-slate-400">Total Campaigns: {negotiationReport.kpi_summary.total_campaigns}</span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200/80 dark:border-slate-800">
                        <th className="py-3 px-4">Campaign Title</th>
                        <th className="py-3 px-4">Supplier Partner</th>
                        <th className="py-3 px-4 text-right">Initial Quote (₹)</th>
                        <th className="py-3 px-4 text-right">Agreed / Latest (₹)</th>
                        <th className="py-3 px-4 text-right">Savings (₹)</th>
                        <th className="py-3 px-4 text-center">Discount %</th>
                        <th className="py-3 px-4 text-center">Rounds</th>
                        <th className="py-3 px-4 text-center">Status</th>
                        <th className="py-3 px-4">Awarded PO</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {negotiationReport.sessions
                        .filter((s) => !searchQuery || s.supplier_name.toLowerCase().includes(searchQuery.toLowerCase()) || s.campaign_title.toLowerCase().includes(searchQuery.toLowerCase()))
                        .map((s) => (
                          <tr
                            key={s.negotiation_id}
                            onClick={() => setSelectedDrillDown(s)}
                            className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 cursor-pointer transition-colors"
                          >
                            <td className="py-3.5 px-4">
                              <p className="font-semibold text-slate-900 dark:text-white truncate max-w-[220px]">
                                {s.campaign_title}
                              </p>
                              <span className="text-[10px] text-slate-400">{s.component_name}</span>
                            </td>
                            <td className="py-3.5 px-4">
                              <p className="font-medium text-slate-800 dark:text-slate-200">{s.supplier_name}</p>
                              <span className="text-[10px] text-slate-400">Qty: {s.target_quantity.toLocaleString()} units</span>
                            </td>
                            <td className="py-3.5 px-4 text-right font-mono text-slate-500 line-through">
                              {formatCurrency(s.initial_quote_unit)}
                            </td>
                            <td className="py-3.5 px-4 text-right font-mono font-bold text-slate-900 dark:text-white">
                              {formatCurrency(s.latest_offer_unit)}
                            </td>
                            <td className="py-3.5 px-4 text-right font-mono font-bold text-emerald-600 dark:text-emerald-400">
                              +{formatCurrency(s.total_savings)}
                            </td>
                            <td className="py-3.5 px-4 text-center">
                              <span className="inline-block px-1.5 py-0.5 rounded font-mono text-[10px] font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
                                {s.savings_percent}%
                              </span>
                            </td>
                            <td className="py-3.5 px-4 text-center font-mono text-slate-600 dark:text-slate-400">
                              {s.rounds_completed}
                            </td>
                            <td className="py-3.5 px-4 text-center">
                              <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                s.status === 'agreed'
                                  ? 'bg-emerald-500/10 text-emerald-600 border border-emerald-500/20'
                                  : s.status === 'active'
                                  ? 'bg-cyan-500/10 text-cyan-600 border border-cyan-500/20'
                                  : 'bg-amber-500/10 text-amber-600 border border-amber-500/20'
                              }`}>
                                {s.status.toUpperCase()}
                              </span>
                            </td>
                            <td className="py-3.5 px-4 font-mono text-[11px] text-cyan-600 dark:text-cyan-400">
                              {s.po_number || 'Pending Award'}
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* ============================================================ */}
          {/* TAB 3: SUPPLIER RISK & PERFORMANCE REPORT                   */}
          {/* ============================================================ */}
          {activeReport === 'supplier-risk' && riskReport && (
            <div className="space-y-5">
              {/* Risk Summary Banner */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Portfolio Delivery (OTIF)</span>
                  <p className="text-lg font-bold text-slate-900 dark:text-white mt-1">
                    {riskReport.summary.portfolio_average_otif}%
                  </p>
                  <span className="text-[10px] text-emerald-500">Weighted Average Reliability</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Suppliers On Watch / At Risk</span>
                  <p className="text-lg font-bold text-amber-500 mt-1">
                    {riskReport.summary.suppliers_at_risk_count} Suppliers
                  </p>
                  <span className="text-[10px] text-slate-400">Out of {riskReport.summary.total_evaluated_suppliers} evaluated</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Average Defect Rate</span>
                  <p className="text-lg font-bold text-slate-900 dark:text-white mt-1">
                    {riskReport.summary.portfolio_average_defect_ppm} PPM
                  </p>
                  <span className="text-[10px] text-slate-400">Parts Per Million Target &lt; 200</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">ISO / RoHS Compliance</span>
                  <p className="text-lg font-bold text-cyan-600 dark:text-cyan-400 mt-1">
                    {riskReport.summary.iso_certification_compliance_rate}%
                  </p>
                  <span className="text-[10px] text-slate-400">Audited Certificate Records</span>
                </div>
              </div>

              {/* Category Concentration & HHI Index */}
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 p-5 shadow-sm">
                <h3 className="font-bold text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-3">
                  Category Supply Concentration & Herfindahl-Hirschman Index (HHI)
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {riskReport.category_concentration.map((cat) => (
                    <div
                      key={cat.category}
                      className="p-3.5 rounded-xl border border-slate-200/60 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-800/30"
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-bold text-xs text-slate-900 dark:text-white">{cat.category}</span>
                        <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                          cat.concentration_risk === 'Low'
                            ? 'bg-emerald-500/10 text-emerald-600'
                            : 'bg-amber-500/10 text-amber-600'
                        }`}>
                          {cat.concentration_risk} Exposure
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-xs text-slate-500">
                        <span>Qualified Vendors: {cat.qualified_suppliers_count}</span>
                        <span className="font-mono">HHI: {cat.herfindahl_index}</span>
                      </div>
                      <div className="mt-2 w-full bg-slate-200 dark:bg-slate-700 h-1.5 rounded-full overflow-hidden">
                        <div
                          className={`h-full ${cat.herfindahl_index > 2000 ? 'bg-amber-500' : 'bg-emerald-500'}`}
                          style={{ width: `${Math.min(100, (cat.herfindahl_index / 2500) * 100)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Supplier Risk Scorecards Table */}
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 overflow-hidden shadow-sm">
                <div className="px-5 py-3 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
                  <h3 className="font-bold text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Supplier Performance Scorecards ({riskReport.supplier_scorecards.length})
                  </h3>
                  <span className="text-[10px] text-slate-400">Evaluated Quarterly</span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200/80 dark:border-slate-800">
                        <th className="py-3 px-4">Supplier</th>
                        <th className="py-3 px-4">Category</th>
                        <th className="py-3 px-4 text-center">Health Status</th>
                        <th className="py-3 px-4 text-center">OTIF %</th>
                        <th className="py-3 px-4 text-center">Quality %</th>
                        <th className="py-3 px-4 text-center">Defect PPM</th>
                        <th className="py-3 px-4 text-center">Q1→Q3 Trajectory</th>
                        <th className="py-3 px-4">Risk Flags</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {riskReport.supplier_scorecards
                        .filter((s) => !searchQuery || s.supplier_name.toLowerCase().includes(searchQuery.toLowerCase()))
                        .map((s) => (
                          <tr
                            key={s.supplier_id}
                            onClick={() => setSelectedDrillDown(s)}
                            className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 cursor-pointer transition-colors"
                          >
                            <td className="py-3.5 px-4 font-semibold text-slate-900 dark:text-white">
                              {s.supplier_name}
                              <span className="block text-[10px] font-normal text-slate-400">{s.location}</span>
                            </td>
                            <td className="py-3.5 px-4 text-slate-700 dark:text-slate-300 font-medium">
                              {s.category}
                            </td>
                            <td className="py-3.5 px-4 text-center">
                              <span className={`inline-block px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                s.health_status === 'healthy'
                                  ? 'bg-emerald-500/10 text-emerald-600'
                                  : s.health_status === 'watch'
                                  ? 'bg-amber-500/10 text-amber-600'
                                  : 'bg-rose-500/10 text-rose-600'
                              }`}>
                                {s.health_status.toUpperCase()}
                              </span>
                            </td>
                            <td className="py-3.5 px-4 text-center font-mono font-medium text-slate-900 dark:text-white">
                              {s.otif_rate_percent}%
                            </td>
                            <td className="py-3.5 px-4 text-center font-mono text-slate-700 dark:text-slate-300">
                              {s.quality_rating}%
                            </td>
                            <td className="py-3.5 px-4 text-center font-mono text-slate-700 dark:text-slate-300">
                              {s.defect_rate_ppm}
                            </td>
                            <td className="py-3.5 px-4 text-center">
                              <span className={`inline-flex items-center gap-0.5 text-[11px] font-mono font-bold ${
                                s.otif_trajectory_drift >= 0 ? 'text-emerald-500' : 'text-rose-500'
                              }`}>
                                {s.otif_trajectory_drift >= 0 ? <ArrowUpRight className="w-3 h-3" /> : <ArrowDownRight className="w-3 h-3" />}
                                {s.otif_trajectory_drift > 0 ? `+${s.otif_trajectory_drift}%` : `${s.otif_trajectory_drift}%`}
                              </span>
                            </td>
                            <td className="py-3.5 px-4">
                              {s.risk_indicators.length > 0 ? (
                                <span className="text-[10px] text-amber-500 truncate block max-w-[200px]" title={s.risk_indicators.join('; ')}>
                                  {s.risk_indicators[0]}
                                </span>
                              ) : (
                                <span className="text-[10px] text-slate-400">Optimal</span>
                              )}
                            </td>
                          </tr>
                        ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* ============================================================ */}
          {/* TAB 4: PROCUREMENT SPEND ANALYSIS                           */}
          {/* ============================================================ */}
          {activeReport === 'spend-analysis' && spendReport && (
            <div className="space-y-5">
              {/* Spend KPI Summary Banner */}
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Total Committed Spend (POs)</span>
                  <p className="text-lg font-bold text-slate-900 dark:text-white mt-1">
                    {formatCurrency(spendReport.kpi_summary.total_committed_spend, true)}
                  </p>
                  <span className="text-[10px] text-slate-400">{spendReport.kpi_summary.total_purchase_orders} Approved Orders</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Realized / Paid Spend</span>
                  <p className="text-lg font-bold text-emerald-600 dark:text-emerald-400 mt-1">
                    {formatCurrency(spendReport.kpi_summary.total_paid_spend, true)}
                  </p>
                  <span className="text-[10px] text-emerald-500">4-Way Matched Invoices</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Active Supplier Allocation</span>
                  <p className="text-lg font-bold text-cyan-600 dark:text-cyan-400 mt-1">
                    {spendReport.kpi_summary.active_suppliers_count} Suppliers
                  </p>
                  <span className="text-[10px] text-slate-400">Receiving awarded PO volume</span>
                </div>

                <div className="p-4 rounded-xl bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800">
                  <span className="text-[11px] font-medium text-slate-500 dark:text-slate-400">Logistics & Statutory Assumptions</span>
                  <p className="text-[11px] text-slate-600 dark:text-slate-300 mt-1 font-mono">
                    Logistics ₹25.00/u • IGST 18%
                  </p>
                  <span className="text-[10px] text-slate-400">Customs Duty 7.5% BCD</span>
                </div>
              </div>

              {/* Category Spend Breakdown Table */}
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 overflow-hidden shadow-sm">
                <div className="px-5 py-3 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
                  <h3 className="font-bold text-xs uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Committed Spend by Smartphone Component Category
                  </h3>
                  <span className="text-[10px] text-slate-400">Reporting Period: {dateRangeDays} Days</span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-800/50 text-slate-500 font-semibold border-b border-slate-200/80 dark:border-slate-800">
                        <th className="py-3 px-4">Category</th>
                        <th className="py-3 px-4 text-center">PO Count</th>
                        <th className="py-3 px-4 text-right">Committed Spend (₹)</th>
                        <th className="py-3 px-4 text-right">Paid Spend (₹)</th>
                        <th className="py-3 px-4 text-right">Average Unit Price (₹)</th>
                        <th className="py-3 px-4 text-right">Avg Landed Cost (₹)</th>
                        <th className="py-3 px-4 text-center">Spend Share %</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {spendReport.category_spend.map((cs) => (
                        <tr key={cs.category} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                          <td className="py-3.5 px-4 font-bold text-slate-900 dark:text-white">
                            {cs.category}
                          </td>
                          <td className="py-3.5 px-4 text-center font-mono text-slate-600 dark:text-slate-400">
                            {cs.po_count}
                          </td>
                          <td className="py-3.5 px-4 text-right font-mono font-bold text-slate-900 dark:text-white">
                            {formatCurrency(cs.committed_spend)}
                          </td>
                          <td className="py-3.5 px-4 text-right font-mono text-emerald-600 dark:text-emerald-400 font-medium">
                            {formatCurrency(cs.paid_spend)}
                          </td>
                          <td className="py-3.5 px-4 text-right font-mono text-slate-700 dark:text-slate-300">
                            {formatCurrency(cs.average_unit_price)}
                          </td>
                          <td className="py-3.5 px-4 text-right font-mono text-cyan-600 dark:text-cyan-400">
                            {formatCurrency(cs.average_landed_cost)}
                          </td>
                          <td className="py-3.5 px-4 text-center">
                            <span className="inline-block px-2 py-0.5 rounded-full font-mono text-[10px] font-bold bg-cyan-500/10 text-cyan-600 dark:text-cyan-400">
                              {cs.spend_share_percent}%
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Second-Source Savings Opportunities Callout */}
              {spendReport.savings_opportunities.length > 0 && (
                <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 p-5 shadow-sm">
                  <div className="flex items-center gap-2 mb-3">
                    <Sparkles className="w-4 h-4 text-amber-500" />
                    <h3 className="font-bold text-xs uppercase tracking-wider text-slate-900 dark:text-white">
                      Identified Second-Source Price Optimization Opportunities
                    </h3>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {spendReport.savings_opportunities.map((opp, idx) => (
                      <div
                        key={idx}
                        className="p-3.5 rounded-xl border border-emerald-500/20 bg-emerald-500/5 flex items-center justify-between text-xs"
                      >
                        <div>
                          <p className="font-bold text-slate-900 dark:text-white">{opp.component_name}</p>
                          <span className="text-[10px] text-slate-500">
                            Alternative: <strong className="text-slate-700 dark:text-slate-300">{opp.alternative_supplier}</strong> offering {formatCurrency(opp.alternative_unit_price)}/u
                          </span>
                        </div>
                        <div className="text-right">
                          <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400 text-sm">
                            +{formatCurrency(opp.estimated_batch_savings)}
                          </span>
                          <span className="block text-[10px] text-slate-400">Potential Batch Savings</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* ============================================================ */}
          {/* TAB 5: DISRUPTION INTELLIGENCE & SUPPLIER RISK MONITORING   */}
          {/* ============================================================ */}
          {activeReport === 'disruption-monitoring' && (
            <DisruptionMonitoringSection />
          )}

          {/* ---------------- 6. DRILL-DOWN INSPECTION MODAL ---------------- */}
          {selectedDrillDown && (
            <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4">
              <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 max-w-xl w-full p-6 shadow-2xl relative">
                <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                  <div className="flex items-center gap-2">
                    <Info className="w-5 h-5 text-cyan-500" />
                    <h3 className="font-bold text-base text-slate-900 dark:text-white">
                      Source Record Provenance & Audit Detail
                    </h3>
                  </div>
                  <button
                    onClick={() => setSelectedDrillDown(null)}
                    className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 p-1"
                  >
                    ✕
                  </button>
                </div>

                <div className="py-4 space-y-3 text-xs">
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 font-mono text-[11px] overflow-x-auto max-h-72">
                    <pre>{JSON.stringify(selectedDrillDown, null, 2)}</pre>
                  </div>
                  <p className="text-[11px] text-slate-500">
                    This underlying record is persisted in authoritative Supabase PostgreSQL with strict RLS tenant isolation.
                  </p>
                </div>

                <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex justify-end">
                  <button
                    onClick={() => setSelectedDrillDown(null)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700 transition-all"
                  >
                    Close
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* ---------------- 7. PROVENANCE FOOTER ---------------- */}
          <div className="mt-8 pt-4 border-t border-slate-200/60 dark:border-slate-800/60 flex flex-col sm:flex-row items-center justify-between text-[11px] text-slate-400 gap-2">
            <span>
              Authoritative Supabase PostgreSQL Single Source of Truth • RFC 4180 CSV Formula Sanitization Active
            </span>
            <span>
              All synthetic demonstration data labeled: <code className="text-cyan-500">data_provenance="synthetic"</code>
            </span>
          </div>
        </div>
      )}
    </div>
  );
};
