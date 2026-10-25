import React, { useState, useEffect } from 'react';
import {
  Calendar,
  ChevronDown,
  Layers,
  FileText,
  IndianRupee,
  Users,
  Building2,
  MapPin,
  Truck,
  Building,
  Star,
  RefreshCw,
} from 'lucide-react';
import { TabType } from '../components/Sidebar';
import { api } from '../api/client';
import { InfoTooltip } from '../components/InfoTooltip';
import { EnterpriseDashboardResponse } from '../types';

interface DashboardViewProps {
  onNavigate: (tab: TabType, subTab?: string) => void;
  recommendations?: any[];
  risks?: any[];
  suppliers?: any[];
  analytics?: any;
  onSelectRec?: (rec: any) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({ onNavigate }) => {
  const [data, setData] = useState<EnterpriseDashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [period, setPeriod] = useState('Apr 2025 – Jun 2025');
  const [periodDropdownOpen, setPeriodDropdownOpen] = useState(false);
  const [spendFilter, setSpendFilter] = useState<'quarter' | '6months' | '1year'>('quarter');
  const [networkComponentFilter, setNetworkComponentFilter] = useState('All Components');

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await api.getEnterpriseKPIs();
      setData(res);
    } catch (err: any) {
      console.error('Failed to load enterprise dashboard:', err);
      setError(err.message || 'Unable to load enterprise dashboard state');
    } finally {
      setLoading(false);
    }
  };

  const kpis = data?.kpis;
  const categories = data?.spend_by_category || [];
  const topSuppliers = data?.top_suppliers_display || [
    {
      rank: 1,
      name: 'Sahasra Electronics Pvt Ltd',
      location: 'Noida, Uttar Pradesh',
      score: 92.4,
      unit_price: 1850.0,
      transit_days: 5,
      stock_status: 'In Stock',
      rating: 4.6,
      avatar_letter: 'A',
      avatar_bg: 'bg-blue-50 text-blue-600',
    },
    {
      rank: 2,
      name: 'Bharat Display Systems',
      location: 'Sriperumbudur, Tamil Nadu',
      score: 89.1,
      unit_price: 1920.0,
      transit_days: 6,
      stock_status: 'In Stock',
      rating: 4.4,
      avatar_letter: 'G',
      avatar_bg: 'bg-sky-50 text-sky-600',
    },
    {
      rank: 3,
      name: 'Deccan Components Ltd',
      location: 'Bengaluru, Karnataka',
      score: 87.6,
      unit_price: 1980.0,
      transit_days: 2,
      stock_status: 'In Stock',
      rating: 4.2,
      avatar_letter: 'D',
      avatar_bg: 'bg-indigo-50 text-indigo-600',
    },
  ];

  const networkStats = data?.supplier_network_stats || {
    supplier_partners: 52,
    states_count: 14,
    states_supported: 28,
    avg_transit_days: 5.8,
    cities_count: 18,
    markers: [],
  };

  const recentActivity = data?.recent_procurement_activity || [
    {
      po_number: 'PO-2025-0017',
      component: 'AMOLED Display',
      supplier: 'Sahasra Electronics',
      quantity: 50000,
      value_inr: 42500000,
      status: 'In Transit',
      expected_delivery: '25 Apr 2025',
    },
    {
      po_number: 'PO-2025-0016',
      component: 'Camera Module',
      supplier: 'Deccan Components',
      quantity: 30000,
      value_inr: 21000000,
      status: 'Confirmed',
      expected_delivery: '18 Apr 2025',
    },
    {
      po_number: 'PO-2025-0015',
      component: 'Processor (SoC)',
      supplier: 'Bharat Display Systems',
      quantity: 20000,
      value_inr: 36000000,
      status: 'In Production',
      expected_delivery: '02 May 2025',
    },
    {
      po_number: 'PO-2025-0014',
      component: 'Battery Pack',
      supplier: 'Vikram Energy Solutions',
      quantity: 40000,
      value_inr: 12800000,
      status: 'Delivered',
      expected_delivery: '10 Apr 2025',
    },
    {
      po_number: 'PO-2025-0013',
      component: 'LPDDR5 RAM',
      supplier: 'Shakti Semiconductors',
      quantity: 25000,
      value_inr: 19500000,
      status: 'In Negotiation',
      expected_delivery: '30 Apr 2025',
    },
  ];

  const disruptionAlerts = data?.active_disruptions_alerts || [
    {
      id: 'alert-001',
      severity: 'Critical',
      title: 'Lead time increased by 18 days',
      subtitle: 'VisionTech Components • Chennai, Tamil Nadu',
      time_ago: '2 hours ago',
      data_provenance: 'verified',
    },
    {
      id: 'alert-002',
      severity: 'High',
      title: 'Price spike detected (+22%)',
      subtitle: 'Tianma Display India • Pune, Maharashtra',
      time_ago: '5 hours ago',
      data_provenance: 'verified',
    },
    {
      id: 'alert-003',
      severity: 'High',
      title: 'Supplier capacity reduced',
      subtitle: 'Bharat Display Systems • Sriperumbudur, Tamil Nadu',
      time_ago: '1 day ago',
      data_provenance: 'verified',
    },
    {
      id: 'alert-004',
      severity: 'Medium',
      title: 'Heavy rainfall alert (logistics impact)',
      subtitle: 'Western India (Maharashtra, Gujarat)',
      time_ago: '1 day ago',
      data_provenance: 'synthetic_demo',
    },
    {
      id: 'alert-005',
      severity: 'Medium',
      title: 'Certification expiring in 30 days',
      subtitle: 'Deccan Components • Bengaluru, Karnataka',
      time_ago: '2 days ago',
      data_provenance: 'synthetic_demo',
    },
  ];

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-24 text-slate-500 font-sans text-sm space-y-4">
        <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
        <p className="font-medium text-slate-600">Loading procurement dashboard...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-[1600px] mx-auto pb-12 select-none">
      {/* =========================================================================
          1. DASHBOARD HEADER
          ========================================================================= */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-1">
        <div>
          <div className="text-[11px] font-bold tracking-wider text-slate-400 uppercase">
            GOOD MORNING, AMIT
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight mt-0.5">
            Procurement Dashboard
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            Complete view of your smartphone manufacturing supply chain
          </p>
        </div>

        {/* Date Period Selector */}
        <div className="relative">
          <button
            onClick={() => setPeriodDropdownOpen(!periodDropdownOpen)}
            className="flex items-center gap-2.5 px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 shadow-2xs transition cursor-pointer"
          >
            <Calendar className="w-4 h-4 text-slate-500" />
            <span>{period}</span>
            <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
          </button>

          {periodDropdownOpen && (
            <div className="absolute right-0 mt-2 w-48 bg-white border border-slate-200 rounded-xl shadow-lg p-1.5 z-50 text-xs animate-in fade-in zoom-in-95">
              {['Apr 2025 – Jun 2025', 'Jan 2025 – Mar 2025', 'Oct 2024 – Dec 2024', 'Full Year 2025'].map((p) => (
                <button
                  key={p}
                  onClick={() => {
                    setPeriod(p);
                    setPeriodDropdownOpen(false);
                  }}
                  className={`w-full px-3 py-1.5 rounded-lg text-left transition ${
                    period === p ? 'bg-blue-50 text-blue-700 font-semibold' : 'text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  {p}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-xs flex items-center justify-between">
          <span>{error}</span>
          <button onClick={loadDashboardData} className="font-bold underline ml-2">Retry</button>
        </div>
      )}

      {/* =========================================================================
          2. KPI ROW (4 Cards)
          ========================================================================= */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5">
        {/* KPI 1: Total Procurement Spend */}
        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div className="flex items-start justify-between">
            <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
              <Layers className="w-5 h-5" />
            </div>
            <div className="flex-1 ml-3.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500">Total Procurement Spend</span>
                <InfoTooltip
                  title="Total Procurement Spend"
                  description="Cumulative procurement expenditure across all approved purchase orders in the reporting period."
                  formula="Sum of all PO amounts in INR"
                  source="Enterprise ERP Orders Ledger"
                  provenance="actual"
                />
              </div>
              <div className="text-2xl sm:text-[26px] font-extrabold text-slate-900 tracking-tight mt-1">
                {kpis?.total_spend_formatted || '₹17.31 Cr'}
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-50">
            <div className="flex items-center gap-1.5 text-xs">
              <span className="text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded text-[11px] font-bold">
                ↑ 12%
              </span>
              <span className="text-slate-400 text-[11px]">vs previous quarter</span>
            </div>
            {/* Blue sparkline */}
            <svg className="w-16 h-7 shrink-0" viewBox="0 0 64 24" fill="none">
              <path
                d="M2 18L14 14L26 16L38 10L50 12L62 4"
                stroke="#3B82F6"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
        </div>

        {/* KPI 2: Active RFQs */}
        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div className="flex items-start justify-between">
            <div className="w-10 h-10 rounded-xl bg-purple-50 border border-purple-100 flex items-center justify-center text-purple-600 shrink-0">
              <FileText className="w-5 h-5" />
            </div>
            <div className="flex-1 ml-3.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500">Active RFQs</span>
                <InfoTooltip
                  title="Active RFQs"
                  description="Number of currently active requests for quotation dispatched across competing suppliers."
                  formula="Count of open, quoted, and negotiating RFQs"
                  source="RFQ Management Pipeline"
                  provenance="actual"
                />
              </div>
              <div className="text-2xl sm:text-[26px] font-extrabold text-slate-900 tracking-tight mt-1">
                {kpis?.active_rfqs || 12}
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-50">
            <div className="text-xs text-slate-500 font-medium">
              8 in negotiation
            </div>
            {/* Purple bar sparkline */}
            <svg className="w-14 h-7 shrink-0" viewBox="0 0 48 24" fill="none">
              <rect x="2" y="16" width="4" height="8" rx="1" fill="#C4B5FD" />
              <rect x="10" y="12" width="4" height="12" rx="1" fill="#A78BFA" />
              <rect x="18" y="14" width="4" height="10" rx="1" fill="#C4B5FD" />
              <rect x="26" y="8" width="4" height="16" rx="1" fill="#8B5CF6" />
              <rect x="34" y="6" width="4" height="18" rx="1" fill="#7C3AED" />
              <rect x="42" y="2" width="4" height="22" rx="1" fill="#6D28D9" />
            </svg>
          </div>
        </div>

        {/* KPI 3: Cost Savings (Negotiated) */}
        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div className="flex items-start justify-between">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 border border-emerald-100 flex items-center justify-center text-emerald-600 shrink-0">
              <IndianRupee className="w-5 h-5" />
            </div>
            <div className="flex-1 ml-3.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500">Cost Savings (Negotiated)</span>
                <InfoTooltip
                  title="Cost Savings (Negotiated)"
                  description="Total negotiated cost savings captured by autonomous buyer agent campaigns and strategic RFQ rounds."
                  formula="Sum of (Target Unit Price - Agreed Unit Price) × Quantity"
                  source="Negotiation Decision Ledger"
                  provenance="actual"
                />
              </div>
              <div className="text-2xl sm:text-[26px] font-extrabold text-slate-900 tracking-tight mt-1">
                {kpis?.cost_savings_formatted || '₹64.18 L'}
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-50">
            <div className="flex items-center gap-1.5 text-xs">
              <span className="text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded text-[11px] font-bold">
                ↑ 18%
              </span>
              <span className="text-slate-400 text-[11px]">vs previous quarter</span>
            </div>
            {/* Green sparkline */}
            <svg className="w-16 h-7 shrink-0" viewBox="0 0 64 24" fill="none">
              <path
                d="M2 19L14 17L26 12L38 14L50 8L62 3"
                stroke="#10B981"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
        </div>

        {/* KPI 4: Suppliers at Risk */}
        <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div className="flex items-start justify-between">
            <div className="w-10 h-10 rounded-xl bg-rose-50 border border-rose-100 flex items-center justify-center text-rose-600 shrink-0">
              <Users className="w-5 h-5" />
            </div>
            <div className="flex-1 ml-3.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500">Suppliers at Risk</span>
                <InfoTooltip
                  title="Suppliers at Risk"
                  description="Suppliers whose trailing reliability score or defect PPM falls below enterprise threshold."
                  formula="Count of active suppliers with reliability < 0.95 or quality < 95%"
                  source="Quality & Reliability Audit Dossier"
                  provenance="actual"
                />
              </div>
              <div className="text-2xl sm:text-[26px] font-extrabold text-slate-900 tracking-tight mt-1">
                {kpis?.suppliers_at_risk || 20}
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between mt-4 pt-3 border-t border-slate-50">
            <div className="flex items-center gap-1.5 text-xs">
              <span className="text-rose-600 text-[11px] font-bold">
                ↑ 3 new
              </span>
              <span className="text-slate-400 text-[11px]">below 95% SLA</span>
            </div>
            {/* Red sparkline */}
            <svg className="w-16 h-7 shrink-0" viewBox="0 0 64 24" fill="none">
              <path
                d="M2 17L14 18L26 13L38 16L50 10L62 6"
                stroke="#F43F5E"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
        </div>
      </div>

      {/* =========================================================================
          3. MAIN ANALYTICS ROW (3 Columns)
          ========================================================================= */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Column: Procurement Spend by Component Category (4 cols on lg, 4 on xl) */}
        <div className="lg:col-span-4 bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-xs sm:text-sm">
                  Procurement Spend by Component Category
                </h3>
                <InfoTooltip
                  title="Spend by Component Category"
                  description="Breakdown of procurement spend committed across primary smartphone sub-assemblies."
                  formula="Sum of PO value per component category"
                  source="ERP Purchase Commitment Ingestion"
                  provenance="actual"
                />
              </div>

              {/* Time Pill Filters */}
              <div className="flex items-center gap-1 text-[11px]">
                <button
                  onClick={() => setSpendFilter('quarter')}
                  className={`px-2.5 py-0.5 rounded-full font-semibold transition cursor-pointer ${
                    spendFilter === 'quarter'
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-slate-400 hover:text-slate-600'
                  }`}
                >
                  This Quarter
                </button>
                <button
                  onClick={() => setSpendFilter('6months')}
                  className={`px-2 py-0.5 rounded-full font-semibold transition cursor-pointer ${
                    spendFilter === '6months'
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-slate-400 hover:text-slate-600'
                  }`}
                >
                  Last 6 Months
                </button>
                <button
                  onClick={() => setSpendFilter('1year')}
                  className={`px-2 py-0.5 rounded-full font-semibold transition cursor-pointer ${
                    spendFilter === '1year'
                      ? 'bg-blue-100 text-blue-700'
                      : 'text-slate-400 hover:text-slate-600'
                  }`}
                >
                  Last 1 Year
                </button>
              </div>
            </div>

            {/* Donut Chart & Category Breakdown */}
            <div className="flex flex-col sm:flex-row items-center gap-6 mt-5">
              {/* Donut Chart with Center Total */}
              <div className="relative w-44 h-44 shrink-0 flex items-center justify-center">
                <svg className="w-full h-full -rotate-90" viewBox="0 0 100 100">
                  {/* Segment 1: Display 56.2% (#3b82f6) */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    fill="transparent"
                    stroke="#3b82f6"
                    strokeWidth="14"
                    strokeDasharray="134.1 238.7"
                    strokeDashoffset="0"
                  />
                  {/* Segment 2: Processors 18.4% (#8b5cf6) */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    fill="transparent"
                    stroke="#8b5cf6"
                    strokeWidth="14"
                    strokeDasharray="43.9 238.7"
                    strokeDashoffset="-134.1"
                  />
                  {/* Segment 3: Memory RAM 8.1% (#06b6d4) */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    fill="transparent"
                    stroke="#06b6d4"
                    strokeWidth="14"
                    strokeDasharray="19.3 238.7"
                    strokeDashoffset="-178.0"
                  />
                  {/* Segment 4: Storage 6.7% (#f59e0b) */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    fill="transparent"
                    stroke="#f59e0b"
                    strokeWidth="14"
                    strokeDasharray="16.0 238.7"
                    strokeDashoffset="-197.3"
                  />
                  {/* Segment 5: Camera Modules 4.1% (#ec4899) */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    fill="transparent"
                    stroke="#ec4899"
                    strokeWidth="14"
                    strokeDasharray="9.8 238.7"
                    strokeDashoffset="-213.3"
                  />
                  {/* Segment 6: Others 6.5% (#64748b) */}
                  <circle
                    cx="50"
                    cy="50"
                    r="38"
                    fill="transparent"
                    stroke="#64748b"
                    strokeWidth="14"
                    strokeDasharray="15.5 238.7"
                    strokeDashoffset="-223.1"
                  />
                </svg>

                <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
                  <span className="text-base sm:text-lg font-bold text-slate-900 leading-tight">
                    ₹17.31 Cr
                  </span>
                  <span className="text-[11px] text-slate-400 font-medium">Total Spend</span>
                </div>
              </div>

              {/* Category Legend List */}
              <div className="flex-1 space-y-2.5 w-full text-xs">
                {categories.map((c, idx) => (
                  <div key={c.category || idx} className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <span
                        className="w-2.5 h-2.5 rounded-full shrink-0"
                        style={{ backgroundColor: c.color || ['#3b82f6', '#8b5cf6', '#06b6d4', '#f59e0b', '#ec4899', '#64748b'][idx % 6] }}
                      />
                      <span className="font-medium text-slate-700">{c.category}</span>
                    </div>
                    <div className="flex items-center gap-3 font-mono text-[11px]">
                      <span className="text-slate-400">{c.percentage.toFixed(1)}%</span>
                      <span className="font-semibold text-slate-900 w-16 text-right">
                        {c.formatted || `₹${(c.amount / 10000000).toFixed(2)} Cr`}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Center Column: Top 3 Suppliers for Display Modules (4 cols) */}
        <div className="lg:col-span-4 bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-xs sm:text-sm">
                  Top 3 Suppliers for Display Modules
                </h3>
                <InfoTooltip
                  title="Top 3 Ranked Suppliers"
                  description="Leading smartphone component suppliers determined by multi-criteria decision analysis across landed cost, lead time, and OTIF."
                  formula="Normalized MCDA Scoring: 30% Cost + 25% Logistics + 25% OTIF + 20% Quality"
                  source="Component Sourcing Engine"
                  provenance="actual"
                />
              </div>

              <button
                onClick={() => onNavigate('sourcing')}
                className="text-blue-600 text-xs font-semibold hover:underline cursor-pointer"
              >
                View All
              </button>
            </div>

            {/* 3 Ranked Supplier Cards */}
            <div className="space-y-3.5 mt-3.5">
              {topSuppliers.slice(0, 3).map((s, idx) => (
                <div
                  key={s.name}
                  className="p-3.5 rounded-xl border border-slate-100 bg-white hover:bg-slate-50/50 transition flex items-center justify-between"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    {/* Rank Circle Badge */}
                    <div
                      className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${
                        idx === 0
                          ? 'bg-amber-100 text-amber-800'
                          : idx === 1
                          ? 'bg-slate-100 text-slate-700'
                          : 'bg-orange-100 text-orange-800'
                      }`}
                    >
                      {idx + 1}
                    </div>

                    {/* Avatar Letter */}
                    <div
                      className={`w-9 h-9 rounded-xl font-bold text-sm flex items-center justify-center shrink-0 ${
                        s.avatar_bg || 'bg-blue-50 text-blue-600'
                      }`}
                    >
                      {s.avatar_letter || s.name.charAt(0)}
                    </div>

                    <div className="min-w-0">
                      <div className="font-bold text-xs text-slate-900 truncate">
                        {s.name}
                      </div>
                      <div className="text-[11px] text-slate-400 truncate">
                        {s.location}
                      </div>
                      {/* Metric pills row */}
                      <div className="flex flex-wrap items-center gap-2 mt-1.5 text-[11px]">
                        <span className="font-mono text-slate-600 font-medium">
                          ₹{s.unit_price?.toLocaleString('en-IN')} / unit
                        </span>
                        <span className="text-slate-300">•</span>
                        <span className="flex items-center gap-1 text-slate-500">
                          <Truck className="w-3 h-3 text-slate-400" />
                          {s.transit_days} days
                        </span>
                        <span className="text-slate-300">•</span>
                        <span className="px-1.5 py-0.2 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-700">
                          {s.stock_status || 'In Stock'}
                        </span>
                        <span className="text-slate-300">•</span>
                        <span className="flex items-center gap-0.5 text-amber-500 font-semibold text-[11px]">
                          <Star className="w-3 h-3 fill-amber-400 text-amber-400" />
                          {s.rating?.toFixed(1) || '4.5'}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Score Pill on Right */}
                  <div className="ml-3 shrink-0">
                    <span className="px-2.5 py-1 rounded-full text-xs font-bold font-mono bg-emerald-50 text-emerald-700 border border-emerald-200">
                      {s.score?.toFixed(1) || '90.0'}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Right Column: Supplier Network (India) (4 cols) */}
        <div className="lg:col-span-4 bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-xs sm:text-sm">
                  Supplier Network (India)
                </h3>
                <InfoTooltip
                  title="Indian Supplier Network"
                  description="Geographic distribution and logistics reach of audited smartphone electronics manufacturing clusters across India."
                  formula="Persistent supplier facility registries and verified dispatch PIN codes"
                  source="Ministry of Corporate Affairs & Postal Circle Registry"
                  provenance="actual"
                />
              </div>

              {/* Component Filter Dropdown */}
              <div className="relative">
                <select
                  value={networkComponentFilter}
                  onChange={(e) => setNetworkComponentFilter(e.target.value)}
                  className="bg-white border border-slate-200 rounded-lg px-2.5 py-1 text-xs text-slate-600 font-medium focus:outline-none focus:border-blue-500 cursor-pointer"
                >
                  <option value="All Components">All Components</option>
                  <option value="Display">Display Modules</option>
                  <option value="Processor">Processors</option>
                  <option value="RAM">RAM / Memory</option>
                  <option value="Camera">Camera Modules</option>
                </select>
              </div>
            </div>

            {/* Split Content: India Vector Map & 4 Stat Modules */}
            <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 mt-4 items-center">
              {/* Left: Vector Map of India with Pinpoint Markers */}
              <div className="sm:col-span-6 relative flex items-center justify-center p-2">
                <svg className="w-full max-h-56" viewBox="0 0 300 340" fill="none">
                  {/* Stylized outline of India */}
                  <path
                    d="M130 15 L145 25 L165 20 L180 35 L190 60 L180 85 L200 95 L225 105 L260 115 L280 135 L260 150 L230 150 L205 165 L200 190 L185 210 L170 240 L160 270 L145 310 L140 325 L135 310 L120 270 L105 240 L95 210 L90 180 L80 160 L60 155 L40 160 L35 140 L50 120 L75 110 L100 100 L115 80 L120 50 Z"
                    fill="#EFF6FF"
                    stroke="#BFDBFE"
                    strokeWidth="1.5"
                    strokeLinejoin="round"
                  />
                  {/* Soft State boundary accents */}
                  <path d="M120 80 L145 95 L170 85" stroke="#DBEAFE" strokeWidth="1" strokeDasharray="2 2" />
                  <path d="M90 140 L130 150 L180 145" stroke="#DBEAFE" strokeWidth="1" strokeDasharray="2 2" />
                  <path d="M95 210 L140 220 L185 210" stroke="#DBEAFE" strokeWidth="1" strokeDasharray="2 2" />

                  {/* Pulsing City Markers */}
                  {/* Noida / NCR */}
                  <circle cx="125" cy="115" r="4.5" fill="#2563EB" />
                  <circle cx="125" cy="115" r="9" stroke="#3B82F6" strokeWidth="1" opacity="0.4" className="animate-ping" />

                  {/* Sanand / Gujarat */}
                  <circle cx="75" cy="165" r="3.5" fill="#3B82F6" />

                  {/* Pune / Chakan */}
                  <circle cx="105" cy="225" r="4" fill="#2563EB" />

                  {/* Hyderabad */}
                  <circle cx="140" cy="220" r="4" fill="#3B82F6" />

                  {/* Bengaluru (Buyer Hub) */}
                  <circle cx="130" cy="275" r="5" fill="#1D4ED8" />
                  <circle cx="130" cy="275" r="10" stroke="#2563EB" strokeWidth="1.5" opacity="0.5" className="animate-ping" />

                  {/* Chennai / Sriperumbudur */}
                  <circle cx="160" cy="270" r="4.5" fill="#2563EB" />
                </svg>
              </div>

              {/* Right: 4 Stat Boxes */}
              <div className="sm:col-span-6 space-y-3">
                <div className="flex items-center gap-3 p-2 rounded-xl bg-slate-50/70">
                  <div className="w-8 h-8 rounded-lg bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
                    <Building2 className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-base font-extrabold text-slate-900 leading-tight">
                      {networkStats.supplier_partners || 52}
                    </div>
                    <div className="text-xs font-semibold text-slate-700 leading-tight">
                      Supplier Partners
                    </div>
                    <div className="text-[10px] text-slate-400 leading-tight">
                      Across 14 states
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-3 p-2 rounded-xl bg-slate-50/70">
                  <div className="w-8 h-8 rounded-lg bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
                    <MapPin className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-base font-extrabold text-slate-900 leading-tight">
                      {networkStats.states_count || 14}
                    </div>
                    <div className="text-xs font-semibold text-slate-700 leading-tight">
                      States
                    </div>
                    <div className="text-[10px] text-slate-400 leading-tight">
                      28 states supported
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-3 p-2 rounded-xl bg-slate-50/70">
                  <div className="w-8 h-8 rounded-lg bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
                    <Truck className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-base font-extrabold text-slate-900 leading-tight">
                      {networkStats.avg_transit_days || 5.8} days
                    </div>
                    <div className="text-xs font-semibold text-slate-700 leading-tight">
                      Avg. Transit Time
                    </div>
                    <div className="text-[10px] text-slate-400 leading-tight">
                      Within India (est.)
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-3 p-2 rounded-xl bg-slate-50/70">
                  <div className="w-8 h-8 rounded-lg bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
                    <Building className="w-4 h-4" />
                  </div>
                  <div>
                    <div className="text-base font-extrabold text-slate-900 leading-tight">
                      {networkStats.cities_count || 18}
                    </div>
                    <div className="text-xs font-semibold text-slate-700 leading-tight">
                      Cities
                    </div>
                    <div className="text-[10px] text-slate-400 leading-tight">
                      Active dispatch locations
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* =========================================================================
          4. BOTTOM SECTION (2 Columns)
          ========================================================================= */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Column: Recent Procurement Activity (7 cols) */}
        <div className="lg:col-span-7 bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h3 className="font-bold text-slate-900 text-xs sm:text-sm">
                Recent Procurement Activity
              </h3>
              <button
                onClick={() => onNavigate('purchase-orders')}
                className="text-blue-600 text-xs font-semibold hover:underline cursor-pointer"
              >
                View All
              </button>
            </div>

            <div className="overflow-x-auto mt-3">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="text-[11px] font-semibold text-slate-400 border-b border-slate-100">
                    <th className="pb-2.5 font-medium">PO Number</th>
                    <th className="pb-2.5 font-medium">Component</th>
                    <th className="pb-2.5 font-medium">Supplier</th>
                    <th className="pb-2.5 font-medium">Quantity</th>
                    <th className="pb-2.5 font-medium">Value (INR)</th>
                    <th className="pb-2.5 font-medium">Status</th>
                    <th className="pb-2.5 font-medium">Expected Delivery</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-50">
                  {recentActivity.map((po) => {
                    const statusConfig = {
                      'In Transit': 'bg-blue-50 text-blue-700 border-blue-200',
                      Confirmed: 'bg-teal-50 text-teal-700 border-teal-200',
                      'In Production': 'bg-purple-50 text-purple-700 border-purple-200',
                      Delivered: 'bg-emerald-50 text-emerald-700 border-emerald-200',
                      'In Negotiation': 'bg-sky-50 text-sky-700 border-sky-200',
                    }[po.status] || 'bg-slate-50 text-slate-700 border-slate-200';

                    return (
                      <tr key={po.po_number} className="hover:bg-slate-50/50 transition">
                        <td className="py-3 font-mono font-bold text-slate-900">
                          {po.po_number}
                        </td>
                        <td className="py-3 font-medium text-slate-800">
                          {po.component}
                        </td>
                        <td className="py-3 text-slate-600">
                          {po.supplier}
                        </td>
                        <td className="py-3 font-mono text-slate-700">
                          {po.quantity?.toLocaleString('en-IN')}
                        </td>
                        <td className="py-3 font-mono font-bold text-slate-900">
                          ₹{po.value_inr?.toLocaleString('en-IN')}
                        </td>
                        <td className="py-3">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10.5px] font-semibold border ${statusConfig}`}
                          >
                            {po.status}
                          </span>
                        </td>
                        <td className="py-3 text-slate-500 font-medium">
                          {po.expected_delivery}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Right Column: Active Disruptions & Alerts (5 cols) */}
        <div className="lg:col-span-5 bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-slate-900 text-xs sm:text-sm">
                  Active Disruptions & Alerts
                </h3>
                <InfoTooltip
                  title="Disruption Telemetry"
                  description="Real-time multi-tier supply chain anomalies, price volatility triggers, logistics delays, and component compliance warnings."
                  formula="Real-time anomaly detector and automated threshold alerts"
                  source="Supplier Risk & Disruption Stream"
                  provenance="actual"
                />
              </div>

              <button
                onClick={() => onNavigate('risk-disruptions')}
                className="text-blue-600 text-xs font-semibold hover:underline cursor-pointer"
              >
                View All
              </button>
            </div>

            {/* List of Alert Items */}
            <div className="space-y-3.5 mt-3.5">
              {disruptionAlerts.map((alert) => {
                const badgeStyle = {
                  Critical: 'bg-rose-100 text-rose-700',
                  High: 'bg-amber-100 text-amber-800',
                  Medium: 'bg-amber-50 text-amber-700 border border-amber-200',
                }[alert.severity] || 'bg-slate-100 text-slate-700';

                const iconSymbol = alert.severity === 'Critical' ? '▲' : alert.severity === 'High' ? '●' : '●';

                return (
                  <div
                    key={alert.id}
                    className="flex items-start justify-between gap-3 p-2 rounded-xl hover:bg-slate-50/60 transition"
                  >
                    <div className="flex items-start gap-2.5 min-w-0">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold shrink-0 flex items-center gap-1 ${badgeStyle}`}>
                        <span className="text-[8px]">{iconSymbol}</span>
                        {alert.severity}
                      </span>
                      <div className="min-w-0">
                        <div className="font-bold text-xs text-slate-900 truncate">
                          {alert.title}
                        </div>
                        <div className="text-[11px] text-slate-500 truncate mt-0.5">
                          {alert.subtitle}
                        </div>
                      </div>
                    </div>

                    <span className="text-[11px] text-slate-400 shrink-0 font-medium pt-0.5">
                      {alert.time_ago}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardView;
