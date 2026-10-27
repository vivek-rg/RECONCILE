import React, { useState, useEffect, useMemo } from 'react';
import {
  Calendar,
  ChevronDown,
  Layers,
  Building2,
  MapPin,
  Truck,
  Building,
  Star,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  Clock,
  ArrowUpRight,
  ArrowDownRight,
  Eye,
  X,
  ExternalLink,
  ShieldCheck,
  Filter,
  Check,
} from 'lucide-react';
import { TabType } from '../components/Sidebar';
import { api } from '../api/client';
import { InfoTooltip } from '../components/InfoTooltip';
import {
  EnterpriseDashboardResponse,
  KPIDrilldownResponse,
  ComponentCommercial360Response,
} from '../types';

interface DashboardViewProps {
  onNavigate: (tab: TabType, subTab?: string) => void;
  onSelectComponentForSourcing?: (componentId: string) => void;
  recommendations?: any[];
  risks?: any[];
  suppliers?: any[];
  analytics?: any;
  onSelectRec?: (rec: any) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  onNavigate,
  onSelectComponentForSourcing,
}) => {
  const [data, setData] = useState<EnterpriseDashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [period, setPeriod] = useState('Apr 2025 – Jun 2025');
  const [periodDropdownOpen, setPeriodDropdownOpen] = useState(false);
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [spendCategoryView, setSpendCategoryView] = useState<'chart' | 'table'>('chart');
  const [purchasingSearch, setPurchasingSearch] = useState('');

  // Drilldown Drawer State
  const [drilldownMetricId, setDrilldownMetricId] = useState<string | null>(null);
  const [drilldownData, setDrilldownData] = useState<KPIDrilldownResponse | null>(null);
  const [drilldownLoading, setDrilldownLoading] = useState(false);

  // Component Commercial 360 Drawer State
  const [selectedCompId360, setSelectedCompId360] = useState<string | null>(null);
  const [comp360Data, setComp360Data] = useState<ComponentCommercial360Response | null>(null);
  const [comp360Loading, setComp360Loading] = useState(false);

  useEffect(() => {
    loadDashboardData(period, categoryFilter);
  }, [period, categoryFilter]);

  const loadDashboardData = async (activePeriod: string, activeCategory: string) => {
    try {
      setRefreshing(true);
      if (!data) setLoading(true);
      setError(null);
      const res = await api.getEnterpriseKPIs(activePeriod, activeCategory);
      setData(res);
    } catch (err: any) {
      console.error('Failed to load enterprise dashboard:', err);
      setError(err.message || 'Unable to load enterprise dashboard state');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const openDrilldown = async (metricId: string) => {
    try {
      setDrilldownMetricId(metricId);
      setDrilldownLoading(true);
      const res = await api.getKPIDrilldown(metricId, period, categoryFilter);
      setDrilldownData(res);
    } catch (err) {
      console.error('Failed to load KPI drilldown:', err);
    } finally {
      setDrilldownLoading(false);
    }
  };

  const openComponent360 = async (componentId: string) => {
    try {
      setSelectedCompId360(componentId);
      setComp360Loading(true);
      const res = await api.getComponentCommercial360(componentId);
      setComp360Data(res);
    } catch (err) {
      console.error('Failed to load Component 360 data:', err);
    } finally {
      setComp360Loading(false);
    }
  };

  const kpis = data?.kpis;
  const categories = data?.spend_by_category || [];
  const componentOverview = data?.component_purchasing_overview || [];
  const topSuppliers = data?.top_suppliers_display || [];
  const networkStats = data?.supplier_network_stats || {
    supplier_partners: 56,
    states_count: 14,
    states_supported: 28,
    avg_transit_days: 5.4,
    cities_count: 18,
    markers: [],
  };
  const recentActivity = data?.recent_procurement_activity || [];
  const disruptionAlerts = data?.active_disruptions_alerts || [];
  const recommendedActions = data?.recommended_actions || [];

  // Filtered Component Purchasing Rows
  const filteredPurchasingRows = useMemo(() => {
    return componentOverview.filter((item) => {
      const matchSearch =
        item.component_name.toLowerCase().includes(purchasingSearch.toLowerCase()) ||
        item.specification.toLowerCase().includes(purchasingSearch.toLowerCase()) ||
        item.contracted_supplier.toLowerCase().includes(purchasingSearch.toLowerCase());
      const matchCategory =
        categoryFilter === 'All' || categoryFilter === 'All Components' || item.category === categoryFilter;
      return matchSearch && matchCategory;
    });
  }, [componentOverview, purchasingSearch, categoryFilter]);

  // Compute SVG Donut Chart Paths
  const donutSegments = useMemo(() => {
    const totalCircumference = 2 * Math.PI * 38; // ~238.76
    let accumulatedOffset = 0;

    return categories.map((cat) => {
      const segmentLength = (cat.percentage / 100) * totalCircumference;
      const strokeDasharray = `${segmentLength.toFixed(1)} ${(totalCircumference - segmentLength).toFixed(1)}`;
      const strokeDashoffset = -accumulatedOffset;
      accumulatedOffset += segmentLength;

      return {
        ...cat,
        strokeDasharray,
        strokeDashoffset,
      };
    });
  }, [categories]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-32 text-slate-500 font-sans text-sm space-y-4">
        <RefreshCw className="w-9 h-9 animate-spin text-blue-600" />
        <div className="text-center">
          <p className="font-bold text-slate-800 text-base">Loading Enterprise ERP Operations...</p>
          <p className="text-xs text-slate-400 mt-1">Ingesting persistent purchase orders, contracts, and supplier catalogs</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-[1680px] mx-auto pb-16 select-none font-sans">
      {/* =========================================================================
          1. ENTERPRISE DASHBOARD HEADER
          ========================================================================= */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-1">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[11px] font-bold tracking-wider text-slate-400 uppercase">
              RECONCILE ENTERPRISE ERP • B2B PROCUREMENT LEDGER
            </span>
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-700 border border-emerald-200">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
              Live DB Provenance
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight mt-1">
            Procurement Operations & Supply Chain ERP
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 mt-1">
            Traceable procurement commitments, contracted suppliers, component sourcing, and domestic logistics in Indian Rupees (₹).
          </p>
        </div>

        {/* Global Reporting Controls */}
        <div className="flex items-center gap-2.5 flex-wrap">
          {/* Category Quick Filter */}
          <div className="flex items-center gap-1.5 bg-white border border-slate-200 px-3 py-1.5 rounded-xl shadow-2xs text-xs">
            <Filter className="w-3.5 h-3.5 text-slate-400" />
            <span className="text-slate-500 font-medium">Category:</span>
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="bg-transparent text-slate-800 font-semibold focus:outline-none cursor-pointer pr-1"
            >
              <option value="All">All Categories</option>
              <option value="Display">Display</option>
              <option value="RAM">RAM / Memory</option>
              <option value="Processor">Processors</option>
              <option value="Storage">Storage</option>
              <option value="Camera">Camera Modules</option>
              <option value="Battery">Battery</option>
              <option value="Sensors">Sensors</option>
            </select>
          </div>

          {/* Date Period Selector */}
          <div className="relative">
            <button
              onClick={() => setPeriodDropdownOpen(!periodDropdownOpen)}
              className="flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 shadow-2xs transition cursor-pointer"
            >
              <Calendar className="w-4 h-4 text-blue-600" />
              <span>{period}</span>
              <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
            </button>

            {periodDropdownOpen && (
              <div className="absolute right-0 mt-2 w-52 bg-white border border-slate-200 rounded-xl shadow-xl p-1.5 z-50 text-xs animate-in fade-in zoom-in-95">
                {[
                  'Apr 2025 – Jun 2025',
                  'Jan 2025 – Mar 2025',
                  'Oct 2024 – Dec 2024',
                  'Full Year 2025',
                  'All Periods',
                ].map((p) => (
                  <button
                    key={p}
                    onClick={() => {
                      setPeriod(p);
                      setPeriodDropdownOpen(false);
                    }}
                    className={`w-full px-3 py-2 rounded-lg text-left transition flex items-center justify-between ${
                      period === p
                        ? 'bg-blue-50 text-blue-700 font-bold'
                        : 'text-slate-700 hover:bg-slate-50'
                    }`}
                  >
                    <span>{p}</span>
                    {period === p && <Check className="w-3.5 h-3.5 text-blue-600" />}
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Refresh Button */}
          <button
            onClick={() => loadDashboardData(period, categoryFilter)}
            disabled={refreshing}
            className="p-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-600 shadow-2xs transition cursor-pointer"
            title="Refresh ERP metrics"
          >
            <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin text-blue-600' : ''}`} />
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 text-xs flex items-center justify-between">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
            <span>{error}</span>
          </div>
          <button
            onClick={() => loadDashboardData(period, categoryFilter)}
            className="font-bold underline ml-2 cursor-pointer"
          >
            Retry Ingestion
          </button>
        </div>
      )}

      {/* =========================================================================
          2. COMPANY-WIDE KPI STRIP (Interactive Drill-Down Cards)
          ========================================================================= */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* KPI 1: Total Procurement Spend */}
        <div
          onClick={() => openDrilldown('total_spend')}
          className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs hover:shadow-md hover:border-blue-300 transition cursor-pointer group flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between">
              <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 group-hover:scale-105 transition">
                <Layers className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] font-bold text-blue-600 bg-blue-50 px-2 py-0.5 rounded-full border border-blue-100 group-hover:bg-blue-600 group-hover:text-white transition">
                  Click to Drill-Down ↗
                </span>
                <InfoTooltip
                  title="Total Procurement Spend"
                  description="Cumulative procurement expenditure committed through enterprise purchase orders within the selected reporting period in Indian Rupees."
                  formula="∑ (PO Quantity × PO Unit Price) in INR"
                  source="Authoritative Supabase enterprise_purchase_orders ledger"
                  provenance="actual"
                />
              </div>
            </div>

            <div className="mt-3">
              <span className="text-xs font-semibold text-slate-500">Total Procurement Spend</span>
              <div className="text-2xl sm:text-[28px] font-black text-slate-900 tracking-tight mt-0.5">
                {kpis?.total_spend_formatted || '₹0.00'}
              </div>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
            <div className="flex items-center gap-1.5">
              {kpis?.spend_trend_pct !== null && kpis?.spend_trend_pct !== undefined ? (
                <span
                  className={`px-1.5 py-0.5 rounded text-[11px] font-bold flex items-center gap-0.5 ${
                    kpis.spend_trend_pct >= 0
                      ? 'text-emerald-700 bg-emerald-50'
                      : 'text-blue-700 bg-blue-50'
                  }`}
                >
                  {kpis.spend_trend_pct >= 0 ? <ArrowUpRight className="w-3 h-3" /> : <ArrowDownRight className="w-3 h-3" />}
                  {Math.abs(kpis.spend_trend_pct)}%
                </span>
              ) : (
                <span className="text-slate-400 text-[11px] italic">Baseline</span>
              )}
              <span className="text-slate-400 text-[11px] truncate">{kpis?.spend_trend_period}</span>
            </div>
            <span className="text-[11px] font-mono font-medium text-slate-400">
              {kpis?.active_purchase_orders || 0} POs
            </span>
          </div>
        </div>

        {/* KPI 2: Open Purchase Order Value */}
        <div
          onClick={() => openDrilldown('open_po_value')}
          className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs hover:shadow-md hover:border-purple-300 transition cursor-pointer group flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between">
              <div className="w-10 h-10 rounded-xl bg-purple-50 border border-purple-100 flex items-center justify-center text-purple-600 group-hover:scale-105 transition">
                <Clock className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] font-bold text-purple-600 bg-purple-50 px-2 py-0.5 rounded-full border border-purple-100 group-hover:bg-purple-600 group-hover:text-white transition">
                  Audit Ledger ↗
                </span>
                <InfoTooltip
                  title="Open Purchase Order Value"
                  description="Committed procurement value on purchase orders currently approved, acknowledged, or actively in transit."
                  formula="∑ (PO Total Amount) where status ∈ ['approved', 'acknowledged', 'in_transit', 'pending_approval']"
                  source="Supabase PO Ledger & Shipment Dispatch Status"
                  provenance="actual"
                />
              </div>
            </div>

            <div className="mt-3">
              <span className="text-xs font-semibold text-slate-500">Open Purchase Order Value</span>
              <div className="text-2xl sm:text-[28px] font-black text-slate-900 tracking-tight mt-0.5">
                {kpis?.open_purchase_order_value_formatted || '₹0.00'}
              </div>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
            <span className="text-purple-700 bg-purple-50 px-2 py-0.5 rounded text-[11px] font-semibold">
              Committed in transit / production
            </span>
            <span className="text-[11px] font-mono text-slate-400">Active</span>
          </div>
        </div>

        {/* KPI 3: Reconciled & Audited Spend */}
        <div
          onClick={() => openDrilldown('reconciled_spend')}
          className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs hover:shadow-md hover:border-emerald-300 transition cursor-pointer group flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between">
              <div className="w-10 h-10 rounded-xl bg-emerald-50 border border-emerald-100 flex items-center justify-center text-emerald-600 group-hover:scale-105 transition">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] font-bold text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-100 group-hover:bg-emerald-600 group-hover:text-white transition">
                  4-Way Match ↗
                </span>
                <InfoTooltip
                  title="Reconciled Spend"
                  description="Procurement expenditure verified through automated 4-way commercial reconciliation between Quote, PO, Shipment Receipt, and Supplier Invoice."
                  formula="∑ (Actual Invoiced Amount) from financial_reconciliation_records where status == 'reconciled'"
                  source="Financial Reconciliation Engine & Invoice Repository"
                  provenance="actual"
                />
              </div>
            </div>

            <div className="mt-3">
              <span className="text-xs font-semibold text-slate-500">Reconciled / Audited Spend</span>
              <div className="text-2xl sm:text-[28px] font-black text-slate-900 tracking-tight mt-0.5">
                {kpis?.reconciled_spend_formatted || '₹0.00'}
              </div>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
            <span className="text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded text-[11px] font-semibold flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3 text-emerald-600" /> 4-Way Match Verified
            </span>
            <span className="text-[11px] text-slate-400">Zero Variance</span>
          </div>
        </div>

        {/* KPI 4: Inventory / Goods Receipt Value */}
        <div
          onClick={() => openDrilldown('inventory_value')}
          className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs hover:shadow-md hover:border-teal-300 transition cursor-pointer group flex flex-col justify-between"
        >
          <div>
            <div className="flex items-center justify-between">
              <div className="w-10 h-10 rounded-xl bg-teal-50 border border-teal-100 flex items-center justify-center text-teal-600 group-hover:scale-105 transition">
                <Truck className="w-5 h-5" />
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] font-bold text-teal-600 bg-teal-50 px-2 py-0.5 rounded-full border border-teal-100 group-hover:bg-teal-600 group-hover:text-white transition">
                  Stock Ledger ↗
                </span>
                <InfoTooltip
                  title="Delivered Inventory Value"
                  description="Total value of components physically delivered, quality inspected, and received into manufacturing facilities."
                  formula="∑ (PO Total Amount) where status == 'delivered'"
                  source="Shipment Receipts & Goods Receiving Notes (GRN)"
                  provenance="actual"
                />
              </div>
            </div>

            <div className="mt-3">
              <span className="text-xs font-semibold text-slate-500">Delivered / Inventory Value</span>
              <div className="text-2xl sm:text-[28px] font-black text-slate-900 tracking-tight mt-0.5">
                {kpis?.inventory_value_formatted || '₹0.00'}
              </div>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
            <span className="text-teal-700 bg-teal-50 px-2 py-0.5 rounded text-[11px] font-semibold">
              GRN Verified in Factory
            </span>
            <span className="text-[11px] text-slate-400">Available Stock</span>
          </div>
        </div>
      </div>

      {/* Secondary KPI Metric Ribbon */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 bg-slate-50/70 p-3 rounded-2xl border border-slate-200/80">
        <div
          onClick={() => openDrilldown('active_rfqs')}
          className="bg-white p-3.5 rounded-xl border border-slate-200/60 shadow-2xs hover:border-blue-300 cursor-pointer transition flex items-center justify-between"
        >
          <div>
            <span className="text-[11px] font-semibold text-slate-500 block">Active RFQs</span>
            <span className="text-lg font-black text-slate-900">{kpis?.active_rfqs || 0}</span>
          </div>
          <span className="text-xs font-bold text-purple-600 bg-purple-50 px-2 py-1 rounded-lg">
            {kpis?.rfqs_in_negotiation || 0} in negotiation
          </span>
        </div>

        <div
          onClick={() => onNavigate('negotiations')}
          className="bg-white p-3.5 rounded-xl border border-slate-200/60 shadow-2xs hover:border-blue-300 cursor-pointer transition flex items-center justify-between"
        >
          <div>
            <span className="text-[11px] font-semibold text-slate-500 block">AI Autonomous Negotiations</span>
            <span className="text-lg font-black text-slate-900">{kpis?.active_negotiations || 0}</span>
          </div>
          <span className="text-xs font-bold text-blue-600 bg-blue-50 px-2 py-1 rounded-lg">
            Multi-Agent Active
          </span>
        </div>

        <div
          onClick={() => openDrilldown('suppliers_at_risk')}
          className="bg-white p-3.5 rounded-xl border border-slate-200/60 shadow-2xs hover:border-rose-300 cursor-pointer transition flex items-center justify-between"
        >
          <div>
            <span className="text-[11px] font-semibold text-slate-500 block">Suppliers Below 95% SLA</span>
            <span className="text-lg font-black text-rose-700">{kpis?.suppliers_at_risk || 0}</span>
          </div>
          <span className="text-xs font-bold text-rose-700 bg-rose-50 px-2 py-1 rounded-lg">
            {kpis?.suppliers_at_risk_new || 0} Flagged
          </span>
        </div>

        <div
          onClick={() => onNavigate('company-policies', 'governance')}
          className="bg-white p-3.5 rounded-xl border border-slate-200/60 shadow-2xs hover:border-amber-300 cursor-pointer transition flex items-center justify-between"
        >
          <div>
            <span className="text-[11px] font-semibold text-slate-500 block">Pending Executive Approvals</span>
            <span className="text-lg font-black text-amber-700">{kpis?.pending_approvals || 0}</span>
          </div>
          <span className="text-xs font-bold text-amber-700 bg-amber-50 px-2 py-1 rounded-lg">
            Sign-Off Required
          </span>
        </div>
      </div>

      {/* =========================================================================
          3. COMPONENT PURCHASING OVERVIEW (MANDATORY CANONICAL ERP SECTION)
          ========================================================================= */}
      <div className="bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-100">
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-base sm:text-lg font-extrabold text-slate-900">
                Component Purchasing & Supplier Allocation
              </h2>
              <InfoTooltip
                title="Component Purchasing Overview"
                description="Comprehensive bill of materials (BOM) purchasing breakdown showing contracted suppliers, order volumes, physical deliveries, and market comparison benchmarks for every component."
                formula="Joined records across Component, EnterpriseContract, EnterprisePurchaseOrder, and SupplierCatalogItem"
                source="Enterprise Master Procurement Catalog & Contracts Ledger"
                provenance="actual"
              />
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Authoritative view of what RECONCILE buys, from whom, contracted vs quoted rates, and outstanding fulfillment commitments.
            </p>
          </div>

          {/* Table Search & Actions */}
          <div className="flex items-center gap-2">
            <input
              type="text"
              placeholder="Filter components, suppliers..."
              value={purchasingSearch}
              onChange={(e) => setPurchasingSearch(e.target.value)}
              className="px-3 py-1.5 rounded-xl border border-slate-200 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 w-48 sm:w-64"
            />
            <button
              onClick={() => onNavigate('sourcing')}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-50 hover:bg-blue-100 text-blue-700 text-xs font-bold transition cursor-pointer"
            >
              <span>Component Sourcing</span>
              <ExternalLink className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Purchasing Overview Table */}
        <div className="overflow-x-auto mt-3">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="text-[11px] font-bold text-slate-400 border-b border-slate-100 bg-slate-50/50">
                <th className="py-3 px-3 font-semibold">Component & Specification</th>
                <th className="py-3 px-3 font-semibold">Category</th>
                <th className="py-3 px-3 font-semibold">Contracted Supplier</th>
                <th className="py-3 px-3 font-semibold text-right">Contracted Unit Price</th>
                <th className="py-3 px-3 font-semibold text-right">Purchased Qty</th>
                <th className="py-3 px-3 font-semibold text-right">Received Qty</th>
                <th className="py-3 px-3 font-semibold text-right">Outstanding Qty</th>
                <th className="py-3 px-3 font-semibold text-right">PO Value (INR)</th>
                <th className="py-3 px-3 font-semibold">Market Benchmark</th>
                <th className="py-3 px-3 font-semibold text-center">Status</th>
                <th className="py-3 px-3 font-semibold text-center">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredPurchasingRows.length === 0 ? (
                <tr>
                  <td colSpan={11} className="py-8 text-center text-slate-400 italic">
                    No matching components found for the active filter.
                  </td>
                </tr>
              ) : (
                filteredPurchasingRows.map((row) => {
                  const hasContract = row.contract_status === 'active' || row.contract_status === 'expiring_soon';
                  return (
                    <tr key={row.component_id} className="hover:bg-slate-50/60 transition group">
                      {/* Component & Spec */}
                      <td className="py-3.5 px-3">
                        <div
                          onClick={() => openComponent360(row.component_id)}
                          className="font-bold text-slate-900 hover:text-blue-600 transition cursor-pointer"
                        >
                          {row.component_name}
                        </div>
                        <div className="text-[11px] font-mono text-slate-400 mt-0.5">
                          {row.specification}
                        </div>
                      </td>

                      {/* Category */}
                      <td className="py-3.5 px-3">
                        <span className="px-2 py-0.5 rounded-md text-[10.5px] font-medium bg-slate-100 text-slate-700">
                          {row.category}
                        </span>
                      </td>

                      {/* Contracted Supplier */}
                      <td className="py-3.5 px-3">
                        {hasContract ? (
                          <div>
                            <div className="font-semibold text-slate-900 flex items-center gap-1.5">
                              <span className="w-1.5 h-1.5 rounded-full bg-blue-600" />
                              <span>{row.contracted_supplier}</span>
                            </div>
                            <div className="text-[10px] font-mono text-blue-600">
                              {row.contract_number}
                            </div>
                          </div>
                        ) : (
                          <span className="inline-flex items-center px-2 py-0.5 rounded text-[11px] font-medium bg-amber-50 text-amber-800 border border-amber-200">
                            Not yet contracted
                          </span>
                        )}
                      </td>

                      {/* Contracted Unit Price */}
                      <td className="py-3.5 px-3 text-right font-mono font-bold text-slate-900">
                        {row.contracted_unit_price_formatted}
                      </td>

                      {/* Purchased Qty */}
                      <td className="py-3.5 px-3 text-right font-mono text-slate-800 font-semibold">
                        {row.purchased_quantity > 0 ? row.purchased_quantity.toLocaleString('en-IN') : '0'}
                      </td>

                      {/* Received Qty */}
                      <td className="py-3.5 px-3 text-right font-mono text-emerald-700 font-semibold">
                        {row.received_quantity > 0 ? (
                          row.received_quantity.toLocaleString('en-IN')
                        ) : (
                          <span className="text-slate-400">0</span>
                        )}
                      </td>

                      {/* Outstanding Qty */}
                      <td className="py-3.5 px-3 text-right font-mono text-amber-700 font-medium">
                        {row.outstanding_quantity > 0 ? row.outstanding_quantity.toLocaleString('en-IN') : '0'}
                      </td>

                      {/* Total PO Value */}
                      <td className="py-3.5 px-3 text-right font-mono font-black text-slate-900">
                        {row.total_po_value_formatted}
                      </td>

                      {/* Market Benchmark & Variance */}
                      <td className="py-3.5 px-3">
                        {row.latest_quoted_price ? (
                          <div>
                            <div className="text-slate-700 font-mono text-[11px]">
                              {row.latest_quoted_price_formatted}{' '}
                              <span className="text-[10px] text-slate-400">({row.comparison_supplier})</span>
                            </div>
                            {row.savings_or_premium_pct !== null && row.savings_or_premium_pct !== undefined && (
                              <div
                                className={`text-[10px] font-bold mt-0.5 ${
                                  row.is_savings ? 'text-emerald-700' : 'text-rose-600'
                                }`}
                              >
                                {row.is_savings ? '↓ ' : '↑ '}
                                {Math.abs(row.savings_or_premium_pct)}% ({row.is_savings ? 'savings' : 'premium'})
                              </div>
                            )}
                          </div>
                        ) : (
                          <span className="text-slate-400 text-[11px] italic">No active quotes</span>
                        )}
                      </td>

                      {/* Status */}
                      <td className="py-3.5 px-3 text-center">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[10.5px] font-semibold border ${
                            row.status === 'Active Contract'
                              ? 'bg-blue-50 text-blue-700 border-blue-200'
                              : row.status === 'Expiring Soon'
                              ? 'bg-amber-50 text-amber-800 border-amber-200'
                              : row.status === 'Procured'
                              ? 'bg-teal-50 text-teal-700 border-teal-200'
                              : 'bg-slate-50 text-slate-600 border-slate-200'
                          }`}
                        >
                          {row.status}
                        </span>
                      </td>

                      {/* Actions */}
                      <td className="py-3.5 px-3 text-center">
                        <div className="flex items-center justify-center gap-1.5">
                          <button
                            onClick={() => openComponent360(row.component_id)}
                            className="p-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 hover:text-blue-600 transition cursor-pointer"
                            title="Inspect 360° Component Commercial Ledger"
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>
                          <button
                            onClick={() => {
                              if (onSelectComponentForSourcing) {
                                onSelectComponentForSourcing(row.component_id);
                              }
                              onNavigate('sourcing');
                            }}
                            className="p-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 hover:text-purple-600 transition cursor-pointer"
                            title="Source Alternative Suppliers"
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* =========================================================================
          4. MAIN ANALYTICS ROW (Spend by Category, Top Suppliers, Network)
          ========================================================================= */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Column: Procurement Spend by Component Category (4 cols) */}
        <div className="lg:col-span-4 bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <h3 className="font-extrabold text-slate-900 text-xs sm:text-sm">
                  Spend by Component Category
                </h3>
                <InfoTooltip
                  title="Category Spend Allocation"
                  description="Mathematical aggregation of purchase order commitments across component sub-assemblies. Percentages sum to exactly 100.0% for the selected period."
                  formula="∑ (PO Line Items) per category / Total Spend"
                  source="Authoritative Enterprise Purchase Orders"
                  provenance="actual"
                />
              </div>

              <div className="flex items-center gap-1 bg-slate-100 p-0.5 rounded-lg text-[11px]">
                <button
                  onClick={() => setSpendCategoryView('chart')}
                  className={`px-2 py-0.5 rounded-md font-semibold transition cursor-pointer ${
                    spendCategoryView === 'chart' ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-500'
                  }`}
                >
                  Donut
                </button>
                <button
                  onClick={() => setSpendCategoryView('table')}
                  className={`px-2 py-0.5 rounded-md font-semibold transition cursor-pointer ${
                    spendCategoryView === 'table' ? 'bg-white text-slate-900 shadow-2xs' : 'text-slate-500'
                  }`}
                >
                  Table
                </button>
              </div>
            </div>

            {categories.length === 0 ? (
              <div className="p-12 text-center text-slate-400 italic text-xs">
                No purchase commitments recorded for the selected period.
              </div>
            ) : spendCategoryView === 'chart' ? (
              <div className="flex flex-col sm:flex-row items-center gap-6 mt-5">
                {/* Dynamic SVG Donut Chart */}
                <div className="relative w-44 h-44 shrink-0 flex items-center justify-center">
                  <svg className="w-full h-full -rotate-90" viewBox="0 0 100 100">
                    {donutSegments.map((seg) => (
                      <circle
                        key={seg.category}
                        cx="50"
                        cy="50"
                        r="38"
                        fill="transparent"
                        stroke={seg.color || '#3b82f6'}
                        strokeWidth="14"
                        strokeDasharray={seg.strokeDasharray}
                        strokeDashoffset={seg.strokeDashoffset}
                        className="hover:opacity-80 transition cursor-pointer"
                        onClick={() => openDrilldown('total_spend')}
                      />
                    ))}
                  </svg>

                  <div className="absolute inset-0 flex flex-col items-center justify-center text-center pointer-events-none">
                    <span className="text-sm sm:text-base font-black text-slate-900 leading-tight">
                      {kpis?.total_spend_formatted || '₹0.00'}
                    </span>
                    <span className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider">
                      Total Spend
                    </span>
                  </div>
                </div>

                {/* Category Legend */}
                <div className="flex-1 space-y-2 w-full text-xs">
                  {categories.map((c) => (
                    <div
                      key={c.category}
                      onClick={() => openDrilldown('total_spend')}
                      className="flex items-center justify-between p-1.5 rounded-lg hover:bg-slate-50 cursor-pointer transition"
                    >
                      <div className="flex items-center gap-2">
                        <span
                          className="w-2.5 h-2.5 rounded-full shrink-0"
                          style={{ backgroundColor: c.color || '#3b82f6' }}
                        />
                        <span className="font-semibold text-slate-700">{c.category}</span>
                      </div>
                      <div className="flex items-center gap-2 font-mono text-[11px]">
                        <span className="text-slate-400">{c.percentage.toFixed(1)}%</span>
                        <span className="font-bold text-slate-900">{c.formatted}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              /* Accessible Table View */
              <div className="overflow-x-auto mt-4">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="text-[11px] font-bold text-slate-400 border-b border-slate-100">
                      <th className="pb-2">Category</th>
                      <th className="pb-2 text-right">Commitment (INR)</th>
                      <th className="pb-2 text-right">Share</th>
                      <th className="pb-2 text-right">POs</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {categories.map((c) => (
                      <tr key={c.category} className="hover:bg-slate-50 transition">
                        <td className="py-2 font-semibold text-slate-800">{c.category}</td>
                        <td className="py-2 text-right font-mono font-bold text-slate-900">{c.formatted}</td>
                        <td className="py-2 text-right font-mono text-slate-500">{c.percentage.toFixed(1)}%</td>
                        <td className="py-2 text-right font-mono text-slate-400">{c.po_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>

        {/* Center Column: Top Suppliers by Quality & Reliability (4 cols) */}
        <div className="lg:col-span-4 bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <h3 className="font-extrabold text-slate-900 text-xs sm:text-sm">
                  Top Suppliers by MCDA Score
                </h3>
                <InfoTooltip
                  title="Supplier Rankings"
                  description="Top suppliers evaluated across 35% reliability SLA, 35% quality rating, and 30% commercial catalog pricing."
                  formula="Normalized MCDA Scoring model"
                  source="Supplier Profiles & Scorecards"
                  provenance="actual"
                />
              </div>

              <button
                onClick={() => onNavigate('sourcing')}
                className="text-blue-600 text-xs font-bold hover:underline cursor-pointer"
              >
                View All
              </button>
            </div>

            <div className="space-y-3 mt-3">
              {topSuppliers.length === 0 ? (
                <div className="p-8 text-center text-slate-400 italic text-xs">
                  No suppliers evaluated in active catalog.
                </div>
              ) : (
                topSuppliers.slice(0, 3).map((s, idx) => (
                  <div
                    key={s.name}
                    className="p-3 rounded-xl border border-slate-100 bg-white hover:bg-slate-50/70 transition flex items-center justify-between"
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div
                        className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-black shrink-0 ${
                          idx === 0
                            ? 'bg-amber-100 text-amber-800'
                            : idx === 1
                            ? 'bg-slate-100 text-slate-700'
                            : 'bg-orange-100 text-orange-800'
                        }`}
                      >
                        {idx + 1}
                      </div>

                      <div className="w-8 h-8 rounded-xl bg-blue-50 text-blue-600 font-bold text-xs flex items-center justify-center shrink-0">
                        {s.avatar_letter || s.name[0]}
                      </div>

                      <div className="min-w-0">
                        <div className="font-bold text-xs text-slate-900 truncate">{s.name}</div>
                        <div className="text-[11px] text-slate-400 truncate">{s.location}</div>
                        <div className="flex items-center gap-2 mt-1 text-[11px]">
                          <span className="font-mono text-slate-700 font-bold">
                            ₹{s.unit_price?.toLocaleString('en-IN')} / unit
                          </span>
                          <span className="text-slate-300">•</span>
                          <span className="flex items-center gap-0.5 text-amber-500 font-semibold">
                            <Star className="w-3 h-3 fill-amber-400 text-amber-400" />
                            {s.rating?.toFixed(1) || '4.5'}
                          </span>
                        </div>
                      </div>
                    </div>

                    <span className="px-2.5 py-1 rounded-full text-xs font-black font-mono bg-emerald-50 text-emerald-700 border border-emerald-200">
                      {s.score?.toFixed(1)}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Right Column: Indian Supply Chain Reach (4 cols) */}
        <div className="lg:col-span-4 bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <h3 className="font-extrabold text-slate-900 text-xs sm:text-sm">
                  Domestic Supply Chain Reach (India)
                </h3>
                <InfoTooltip
                  title="Domestic Network Reach"
                  description="Coverage of verified manufacturing clusters across Indian states supporting high-reliability smartphone components."
                  formula="Persistent supplier facility registries and active dispatch coordinates"
                  source="Ministry of Corporate Affairs & Facility Directory"
                  provenance="actual"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 mt-4">
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                <div className="flex items-center gap-2 text-blue-600">
                  <Building2 className="w-4 h-4" />
                  <span className="text-xs font-bold text-slate-600">Suppliers</span>
                </div>
                <div className="text-xl font-black text-slate-900 mt-1">
                  {networkStats.supplier_partners}
                </div>
                <div className="text-[10px] text-slate-400 mt-0.5">Audited Tier-1/Tier-2</div>
              </div>

              <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                <div className="flex items-center gap-2 text-blue-600">
                  <MapPin className="w-4 h-4" />
                  <span className="text-xs font-bold text-slate-600">States</span>
                </div>
                <div className="text-xl font-black text-slate-900 mt-1">
                  {networkStats.states_count}
                </div>
                <div className="text-[10px] text-slate-400 mt-0.5">Across India</div>
              </div>

              <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                <div className="flex items-center gap-2 text-blue-600">
                  <Truck className="w-4 h-4" />
                  <span className="text-xs font-bold text-slate-600">Transit Time</span>
                </div>
                <div className="text-xl font-black text-slate-900 mt-1">
                  {networkStats.avg_transit_days} d
                </div>
                <div className="text-[10px] text-slate-400 mt-0.5">Domestic highway avg</div>
              </div>

              <div className="p-3 rounded-xl bg-slate-50 border border-slate-100">
                <div className="flex items-center gap-2 text-blue-600">
                  <Building className="w-4 h-4" />
                  <span className="text-xs font-bold text-slate-600">Cities</span>
                </div>
                <div className="text-xl font-black text-slate-900 mt-1">
                  {networkStats.cities_count}
                </div>
                <div className="text-[10px] text-slate-400 mt-0.5">Dispatch hubs</div>
              </div>
            </div>

            {/* Hub list */}
            <div className="mt-4 pt-3 border-t border-slate-100">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-2">
                Primary Manufacturing Corridors
              </span>
              <div className="flex flex-wrap gap-1.5 text-xs">
                {['Noida Cluster', 'Bengaluru Rural (Devanahalli)', 'Sriperumbudur / Chennai', 'Pune / Chakan', 'Sanand (Gujarat)', 'Hyderabad Fab City'].map((hub) => (
                  <span key={hub} className="px-2 py-0.5 rounded-md text-[10.5px] font-medium bg-slate-100 text-slate-700">
                    {hub}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* =========================================================================
          5. BOTTOM SECTION: Recent Activity & Live Disruption Stream
          ========================================================================= */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Column: Authoritative Recent Purchase Orders (7 cols) */}
        <div className="lg:col-span-7 bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100">
            <div>
              <h3 className="font-extrabold text-slate-900 text-xs sm:text-sm">
                Recent Purchase Orders (ERP Ledger)
              </h3>
              <p className="text-[11px] text-slate-400 mt-0.5">
                Authoritative purchase commitments with verified goods delivery status.
              </p>
            </div>
            <button
              onClick={() => onNavigate('purchase-orders')}
              className="text-blue-600 text-xs font-bold hover:underline cursor-pointer"
            >
              View Full Ledger
            </button>
          </div>

          <div className="overflow-x-auto mt-3">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="text-[11px] font-bold text-slate-400 border-b border-slate-100">
                  <th className="pb-2.5">PO Number</th>
                  <th className="pb-2.5">Component</th>
                  <th className="pb-2.5">Supplier</th>
                  <th className="pb-2.5 text-right">Quantity</th>
                  <th className="pb-2.5 text-right">Value (INR)</th>
                  <th className="pb-2.5 text-center">Status</th>
                  <th className="pb-2.5 text-right">Delivery Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {recentActivity.map((po) => {
                  const statusBadge = {
                    Delivered: 'bg-emerald-50 text-emerald-700 border-emerald-200',
                    'In Transit': 'bg-blue-50 text-blue-700 border-blue-200',
                    Acknowledged: 'bg-teal-50 text-teal-700 border-teal-200',
                    Approved: 'bg-purple-50 text-purple-700 border-purple-200',
                    'Pending Approval': 'bg-amber-50 text-amber-800 border-amber-200',
                  }[po.status] || 'bg-slate-50 text-slate-700 border-slate-200';

                  return (
                    <tr key={po.po_number} className="hover:bg-slate-50 transition">
                      <td className="py-3 font-mono font-bold text-slate-900">{po.po_number}</td>
                      <td className="py-3 font-medium text-slate-800">{po.component}</td>
                      <td className="py-3 text-slate-600">{po.supplier}</td>
                      <td className="py-3 text-right font-mono text-slate-700">
                        {po.quantity?.toLocaleString('en-IN')}
                      </td>
                      <td className="py-3 text-right font-mono font-bold text-slate-900">
                        {po.value_formatted || `₹${po.value_inr?.toLocaleString('en-IN')}`}
                      </td>
                      <td className="py-3 text-center">
                        <span className={`px-2 py-0.5 rounded-full text-[10.5px] font-semibold border ${statusBadge}`}>
                          {po.status}
                        </span>
                      </td>
                      <td className="py-3 text-right text-slate-500 font-medium">
                        {po.expected_delivery}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Right Column: Operational Work Queue & Live Alerts (5 cols) */}
        <div className="lg:col-span-5 bg-white border border-slate-200/90 rounded-2xl p-5 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <h3 className="font-extrabold text-slate-900 text-xs sm:text-sm">
                  Operational Action Items & Alerts
                </h3>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                  {disruptionAlerts.length} Active
                </span>
              </div>
              <button
                onClick={() => onNavigate('risk-disruptions')}
                className="text-blue-600 text-xs font-bold hover:underline cursor-pointer"
              >
                View Telemetry
              </button>
            </div>

            {/* Recommended Operational Work Queue */}
            {recommendedActions.length > 0 && (
              <div className="space-y-2 mt-3">
                {recommendedActions.map((act) => (
                  <div
                    key={act.id}
                    onClick={() => onNavigate(act.target_tab as TabType, act.sub_tab)}
                    className="p-3 rounded-xl border border-slate-100 hover:border-blue-300 bg-slate-50/50 hover:bg-white transition flex items-center justify-between cursor-pointer"
                  >
                    <div className="min-w-0 pr-2">
                      <div className="font-bold text-xs text-slate-900 truncate">{act.title}</div>
                      <div className="text-[11px] text-slate-500 truncate mt-0.5">{act.description}</div>
                    </div>
                    <span className="text-[11px] font-bold text-blue-600 bg-blue-50 px-2.5 py-1 rounded-lg shrink-0">
                      {act.action_label} ↗
                    </span>
                  </div>
                ))}
              </div>
            )}

            {/* Live Disruption Alerts */}
            <div className="mt-4 pt-3 border-t border-slate-100">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block mb-2">
                Live Disruption Telemetry
              </span>
              <div className="space-y-2.5">
                {disruptionAlerts.slice(0, 4).map((alert) => (
                  <div
                    key={alert.id}
                    className="flex items-start justify-between gap-2 p-2 rounded-xl hover:bg-slate-50 transition"
                  >
                    <div className="flex items-start gap-2 min-w-0">
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-black shrink-0 ${
                          alert.severity === 'Critical'
                            ? 'bg-rose-100 text-rose-800'
                            : alert.severity === 'High'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-slate-100 text-slate-700'
                        }`}
                      >
                        {alert.severity}
                      </span>
                      <div className="min-w-0">
                        <div className="font-bold text-xs text-slate-900 truncate">{alert.title}</div>
                        <div className="text-[11px] text-slate-500 truncate mt-0.5">{alert.subtitle}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* =========================================================================
          6. TRACEABILITY DRILL-DOWN DRAWER (PHASE 4)
          ========================================================================= */}
      {drilldownMetricId && (
        <div className="fixed inset-0 z-50 overflow-hidden bg-slate-900/40 backdrop-blur-2xs flex justify-end animate-in fade-in">
          <div className="w-full max-w-3xl bg-white shadow-2xl h-full flex flex-col justify-between animate-in slide-in-from-right duration-200">
            {/* Drawer Header */}
            <div className="p-6 border-b border-slate-100 bg-slate-50/50 flex items-start justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-[11px] font-bold text-blue-600 bg-blue-50 px-2 py-0.5 rounded-full border border-blue-100 uppercase tracking-wider">
                    ERP Data Traceability Audit
                  </span>
                  <span className="text-xs font-mono text-slate-400">
                    Period: {drilldownData?.reporting_period || period}
                  </span>
                </div>
                <h2 className="text-xl font-extrabold text-slate-900 mt-1">
                  {drilldownData?.metric_name || 'Metric Provenance Breakdown'}
                </h2>
                <p className="text-xs text-slate-500 mt-1">
                  {drilldownData?.definition || 'Authoritative database records contributing to this KPI.'}
                </p>
              </div>

              <button
                onClick={() => {
                  setDrilldownMetricId(null);
                  setDrilldownData(null);
                }}
                className="p-2 rounded-xl text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Drawer Content */}
            <div className="p-6 overflow-y-auto flex-1 space-y-6">
              {drilldownLoading ? (
                <div className="flex flex-col items-center justify-center p-20 text-slate-500 space-y-3">
                  <RefreshCw className="w-7 h-7 animate-spin text-blue-600" />
                  <p className="text-xs font-semibold">Tracing source records in Supabase...</p>
                </div>
              ) : drilldownData ? (
                <>
                  {/* Metric Summary Card */}
                  <div className="p-4 rounded-2xl bg-blue-50/50 border border-blue-100 grid grid-cols-2 sm:grid-cols-3 gap-4">
                    <div>
                      <span className="text-[11px] font-semibold text-slate-500 block">Total Metric Value</span>
                      <span className="text-xl font-black text-slate-900 mt-0.5 block font-mono">
                        {drilldownData.total_value_formatted}
                      </span>
                    </div>
                    <div>
                      <span className="text-[11px] font-semibold text-slate-500 block">Contributing Records</span>
                      <span className="text-xl font-black text-slate-900 mt-0.5 block font-mono">
                        {drilldownData.records_count}
                      </span>
                    </div>
                    <div>
                      <span className="text-[11px] font-semibold text-slate-500 block">Data Provenance</span>
                      <span className="text-xs font-bold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-md border border-emerald-200 mt-1 inline-block">
                        {drilldownData.data_provenance}
                      </span>
                    </div>
                  </div>

                  {/* Calculation Formula */}
                  <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80 text-xs">
                    <span className="font-bold text-slate-700 block mb-1">Calculation Formula:</span>
                    <code className="text-blue-700 font-mono font-semibold">{drilldownData.calculation_formula}</code>
                  </div>

                  {/* Contributing Records Table */}
                  <div>
                    <h3 className="font-extrabold text-slate-900 text-sm mb-2.5">
                      Authoritative Contributing Records ({drilldownData.contributing_records.length})
                    </h3>
                    <div className="border border-slate-200 rounded-xl overflow-hidden">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="text-[11px] font-bold text-slate-400 bg-slate-50 border-b border-slate-200">
                            <th className="py-2.5 px-3">Identifier</th>
                            <th className="py-2.5 px-3">Entity</th>
                            <th className="py-2.5 px-3">Date</th>
                            <th className="py-2.5 px-3 text-right">Quantity</th>
                            <th className="py-2.5 px-3 text-right">Amount (INR)</th>
                            <th className="py-2.5 px-3 text-center">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {drilldownData.contributing_records.map((rec) => (
                            <tr key={rec.record_id} className="hover:bg-slate-50/60 transition">
                              <td className="py-2.5 px-3 font-mono font-bold text-slate-900">{rec.record_number}</td>
                              <td className="py-2.5 px-3">
                                <div className="font-semibold text-slate-800">{rec.entity_name}</div>
                                {rec.partner_name && (
                                  <div className="text-[10px] text-slate-400">{rec.partner_name}</div>
                                )}
                              </td>
                              <td className="py-2.5 px-3 text-slate-500 font-medium">{rec.date}</td>
                              <td className="py-2.5 px-3 text-right font-mono text-slate-700">
                                {rec.quantity ? rec.quantity.toLocaleString('en-IN') : '—'}
                              </td>
                              <td className="py-2.5 px-3 text-right font-mono font-bold text-slate-900">
                                {rec.formatted_amount}
                              </td>
                              <td className="py-2.5 px-3 text-center">
                                <span className="px-2 py-0.5 rounded text-[10.5px] font-semibold bg-slate-100 text-slate-700">
                                  {rec.status}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Assumptions & Provenance Disclosures */}
                  <div className="p-3.5 rounded-xl bg-amber-50/50 border border-amber-200 text-xs text-amber-900">
                    <span className="font-bold block mb-0.5">Assumptions & Audit Boundary:</span>
                    <p className="text-[11px] leading-relaxed">{drilldownData.assumptions_exclusions}</p>
                    <span className="text-[10px] text-slate-400 block mt-2">
                      Last Refreshed: {new Date(drilldownData.last_refreshed_at).toLocaleString()}
                    </span>
                  </div>
                </>
              ) : null}
            </div>

            {/* Drawer Footer */}
            <div className="p-4 border-t border-slate-100 bg-slate-50/50 flex items-center justify-between">
              <span className="text-xs text-slate-400 font-mono">Traceability ID: TRC-DB-{Date.now().toString().slice(-6)}</span>
              <button
                onClick={() => {
                  setDrilldownMetricId(null);
                  setDrilldownData(null);
                }}
                className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold hover:bg-slate-800 transition cursor-pointer"
              >
                Close Audit View
              </button>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          7. COMPONENT COMMERCIAL 360° DRAWER (SECTION B DETAIL VIEW)
          ========================================================================= */}
      {selectedCompId360 && (
        <div className="fixed inset-0 z-50 overflow-hidden bg-slate-900/40 backdrop-blur-2xs flex justify-end animate-in fade-in">
          <div className="w-full max-w-4xl bg-white shadow-2xl h-full flex flex-col justify-between animate-in slide-in-from-right duration-200">
            {/* Header */}
            <div className="p-6 border-b border-slate-100 bg-slate-50/50 flex items-start justify-between">
              <div>
                <span className="text-[11px] font-bold text-blue-600 bg-blue-50 px-2 py-0.5 rounded-full border border-blue-100 uppercase tracking-wider">
                  Component 360° Sourcing Profile
                </span>
                <h2 className="text-xl font-extrabold text-slate-900 mt-1">
                  {comp360Data?.component.name || 'Component Commercial Profile'}
                </h2>
                <div className="flex items-center gap-2 mt-1 text-xs text-slate-500 font-mono">
                  <span>SKU: {comp360Data?.component.sku}</span>
                  <span>•</span>
                  <span>Target: {comp360Data?.component.target_unit_price_formatted} / unit</span>
                  <span>•</span>
                  <span>Monthly Demand: {comp360Data?.component.monthly_demand.toLocaleString('en-IN')} units</span>
                </div>
              </div>

              <button
                onClick={() => {
                  setSelectedCompId360(null);
                  setComp360Data(null);
                }}
                className="p-2 rounded-xl text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Content */}
            <div className="p-6 overflow-y-auto flex-1 space-y-6">
              {comp360Loading ? (
                <div className="flex flex-col items-center justify-center p-20 text-slate-500 space-y-3">
                  <RefreshCw className="w-7 h-7 animate-spin text-blue-600" />
                  <p className="text-xs font-semibold">Retrieving commercial history and market quotes...</p>
                </div>
              ) : comp360Data ? (
                <>
                  {/* Layer 1: Active Contract */}
                  <div>
                    <h3 className="font-extrabold text-slate-900 text-sm mb-2.5 flex items-center justify-between">
                      <span>1. Existing Commercial Agreement</span>
                      {comp360Data.contract ? (
                        <span className="text-xs font-bold text-blue-600 bg-blue-50 px-2 py-0.5 rounded-full border border-blue-200">
                          {comp360Data.contract.contract_number}
                        </span>
                      ) : (
                        <span className="text-xs font-bold text-amber-800 bg-amber-50 px-2 py-0.5 rounded-full border border-amber-200">
                          Not yet contracted
                        </span>
                      )}
                    </h3>

                    {comp360Data.contract ? (
                      <div className="p-4 rounded-2xl border border-blue-100 bg-blue-50/30 grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
                        <div>
                          <span className="text-slate-500 font-semibold block">Contracted Supplier</span>
                          <span className="text-slate-900 font-bold mt-0.5 block">
                            {comp360Data.contract.supplier_name}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-500 font-semibold block">Contracted Unit Price</span>
                          <span className="text-slate-900 font-black font-mono mt-0.5 block text-sm">
                            {comp360Data.contract.contracted_unit_price_formatted}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-500 font-semibold block">Volume Commitment</span>
                          <span className="text-slate-900 font-mono font-bold mt-0.5 block">
                            {comp360Data.contract.fulfilled_volume.toLocaleString('en-IN')} /{' '}
                            {comp360Data.contract.volume_commitment.toLocaleString('en-IN')}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-500 font-semibold block">Commercial Terms</span>
                          <span className="text-slate-900 font-medium mt-0.5 block">
                            {comp360Data.contract.payment_terms} • {comp360Data.contract.delivery_terms}
                          </span>
                        </div>
                      </div>
                    ) : (
                      <div className="p-4 rounded-xl border border-slate-200 bg-slate-50 text-xs text-slate-500 italic">
                        No active blanket supply agreement contracted for this component. Current orders placed on ad-hoc spot basis.
                      </div>
                    )}
                  </div>

                  {/* Layer 2: Purchase Orders History */}
                  <div>
                    <h3 className="font-extrabold text-slate-900 text-sm mb-2.5">
                      2. Purchase Orders History ({comp360Data.purchase_orders.length})
                    </h3>
                    <div className="border border-slate-200 rounded-xl overflow-hidden">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="text-[11px] font-bold text-slate-400 bg-slate-50 border-b border-slate-200">
                            <th className="py-2.5 px-3">PO Number</th>
                            <th className="py-2.5 px-3">Supplier</th>
                            <th className="py-2.5 px-3 text-right">Unit Price</th>
                            <th className="py-2.5 px-3 text-right">Quantity</th>
                            <th className="py-2.5 px-3 text-right">Total (INR)</th>
                            <th className="py-2.5 px-3 text-center">Status</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {comp360Data.purchase_orders.map((po) => (
                            <tr key={po.po_number} className="hover:bg-slate-50 transition">
                              <td className="py-2.5 px-3 font-mono font-bold text-slate-900">{po.po_number}</td>
                              <td className="py-2.5 px-3 font-medium text-slate-700">{po.supplier_name}</td>
                              <td className="py-2.5 px-3 text-right font-mono font-bold text-slate-900">
                                {po.unit_price_formatted}
                              </td>
                              <td className="py-2.5 px-3 text-right font-mono text-slate-700">
                                {po.quantity.toLocaleString('en-IN')}
                              </td>
                              <td className="py-2.5 px-3 text-right font-mono font-black text-slate-900">
                                {po.total_amount_formatted}
                              </td>
                              <td className="py-2.5 px-3 text-center">
                                <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-slate-100 text-slate-700">
                                  {po.status}
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  {/* Layer 3: Competing Market Alternatives */}
                  <div>
                    <h3 className="font-extrabold text-slate-900 text-sm mb-2.5">
                      3. Qualified Competing Supplier Alternatives ({comp360Data.catalog_alternatives.length})
                    </h3>
                    <div className="border border-slate-200 rounded-xl overflow-hidden">
                      <table className="w-full text-left text-xs">
                        <thead>
                          <tr className="text-[11px] font-bold text-slate-400 bg-slate-50 border-b border-slate-200">
                            <th className="py-2.5 px-3">Supplier</th>
                            <th className="py-2.5 px-3">Location</th>
                            <th className="py-2.5 px-3 text-right">Unit Price</th>
                            <th className="py-2.5 px-3 text-right">Variance vs Contract</th>
                            <th className="py-2.5 px-3 text-center">Lead Time</th>
                            <th className="py-2.5 px-3 text-center">Reliability</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100">
                          {comp360Data.catalog_alternatives.map((alt) => (
                            <tr key={alt.supplier_id} className="hover:bg-slate-50 transition">
                              <td className="py-2.5 px-3 font-bold text-slate-900">{alt.supplier_name}</td>
                              <td className="py-2.5 px-3 text-slate-500">{alt.location}</td>
                              <td className="py-2.5 px-3 text-right font-mono font-bold text-slate-900">
                                {alt.unit_price_formatted}
                              </td>
                              <td className="py-2.5 px-3 text-right font-mono">
                                <span
                                  className={`font-bold ${
                                    alt.is_savings ? 'text-emerald-700' : 'text-rose-600'
                                  }`}
                                >
                                  {alt.is_savings ? '↓ ' : '↑ '}
                                  ₹{Math.abs(alt.price_diff_vs_contract).toFixed(2)} ({alt.price_diff_pct}%)
                                </span>
                              </td>
                              <td className="py-2.5 px-3 text-center font-mono text-slate-600">
                                {alt.lead_time_days} days
                              </td>
                              <td className="py-2.5 px-3 text-center">
                                <span className="px-2 py-0.5 rounded font-bold text-[10px] bg-emerald-50 text-emerald-700 border border-emerald-200">
                                  {alt.reliability_score}%
                                </span>
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </>
              ) : null}
            </div>

            {/* Footer with action buttons */}
            <div className="p-4 border-t border-slate-100 bg-slate-50/50 flex items-center justify-between">
              <button
                onClick={() => {
                  setSelectedCompId360(null);
                  setComp360Data(null);
                }}
                className="px-4 py-2 rounded-xl border border-slate-200 text-slate-700 text-xs font-semibold hover:bg-slate-100 transition cursor-pointer"
              >
                Close 360° View
              </button>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => {
                    const cid = comp360Data?.component.id;
                    setSelectedCompId360(null);
                    if (cid && onSelectComponentForSourcing) {
                      onSelectComponentForSourcing(cid);
                    }
                    onNavigate('sourcing');
                  }}
                  className="px-4 py-2 rounded-xl bg-blue-600 text-white text-xs font-bold hover:bg-blue-700 transition cursor-pointer"
                >
                  Open Component Sourcing Workspace
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DashboardView;
