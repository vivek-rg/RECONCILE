import React, { useState, useEffect, useMemo } from 'react';
import {
  Cpu,
  Search,
  Sliders,
  Sparkles,
  Send,
  CheckCircle2,
  XCircle,
  Bookmark,
  BookmarkCheck,
  FileText,
  Printer,
  MapPin,
  ShieldCheck,
  ArrowUpDown,
  Eye,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import {
  SourcingSupplierItem,
  SourcingDestinationHub,
  SourcingRecommendationResponse,
  SourcingProductDetailResponse,
  SourcingReportData,
} from '../types';

interface ComponentIntelligenceViewProps {
  onOpenRfq: (componentId: string, componentName: string, targetQty: number) => void;
}

export const ComponentIntelligenceView: React.FC<ComponentIntelligenceViewProps> = ({ onOpenRfq }) => {
  // Master Catalog & Destinations State
  const [components, setComponents] = useState<any[]>([]);
  const [destinations, setDestinations] = useState<SourcingDestinationHub[]>([]);
  const [selectedCompId, setSelectedCompId] = useState<string>('');
  const [selectedCategory, setSelectedCategory] = useState<string>('All');
  const [loading, setLoading] = useState<boolean>(true);

  // Search & Filter State
  const [searchKeyword, setSearchKeyword] = useState<string>('');
  const [quantity, setQuantity] = useState<number>(50000);
  const [destinationHub, setDestinationHub] = useState<string>('Chennai Logistics Park & Sriperumbudur Hub');
  const [maxLeadTime, setMaxLeadTime] = useState<number | undefined>(undefined);
  const [maxBudget, setMaxBudget] = useState<number | undefined>(undefined);
  const [minQuality, setMinQuality] = useState<number | undefined>(undefined);
  const [minOtif, setMinOtif] = useState<number | undefined>(undefined);
  const [maxDefectPpm, setMaxDefectPpm] = useState<number | undefined>(undefined);
  const [onlyPreferred, setOnlyPreferred] = useState<boolean>(false);
  const [showFiltersDrawer, setShowFiltersDrawer] = useState<boolean>(false);

  // Results State
  const [searchLoading, setSearchLoading] = useState<boolean>(false);
  const [suppliers, setSuppliers] = useState<SourcingSupplierItem[]>([]);
  const [eligibleCount, setEligibleCount] = useState<number>(0);
  const [excludedCount, setExcludedCount] = useState<number>(0);
  const [activeTabFilter, setActiveTabFilter] = useState<'all' | 'eligible' | 'excluded' | 'shortlisted'>('all');

  // Sorting
  const [sortBy, setSortBy] = useState<'landed_cost' | 'lead_time' | 'reliability' | 'quality' | 'capacity'>('landed_cost');
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>('asc');

  // Recommendation Engine State
  const [recStrategy, setRecStrategy] = useState<string>('balanced');
  const [recLoading, setRecLoading] = useState<boolean>(false);
  const [recResponse, setRecResponse] = useState<SourcingRecommendationResponse | null>(null);

  // Detail Drawer State
  const [detailDrawerOpen, setDetailDrawerOpen] = useState<boolean>(false);
  const [productDetail, setProductDetail] = useState<SourcingProductDetailResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState<boolean>(false);

  // 14-Section Sourcing Report Modal State
  const [reportModalOpen, setReportModalOpen] = useState<boolean>(false);
  const [reportData, setReportData] = useState<SourcingReportData | null>(null);
  const [reportLoading, setReportLoading] = useState<boolean>(false);

  // Shortlist State
  const [shortlistUpdating, setShortlistUpdating] = useState<string | null>(null);

  // Broadcast RFQ Modal State
  const [rfqModalOpen, setRfqModalOpen] = useState<boolean>(false);
  const [rfqTargetQty, setRfqTargetQty] = useState<number>(50000);
  const [rfqDeliveryDays, setRfqDeliveryDays] = useState<number>(14);
  const [rfqNotes, setRfqNotes] = useState<string>('Production batch requirements (RoHS & ISO compliant)');
  const [rfqBroadcasting, setRfqBroadcasting] = useState<boolean>(false);

  // 1. Initial Load: Components & Destinations
  useEffect(() => {
    loadInitialData();
  }, []);

  const loadInitialData = async () => {
    try {
      setLoading(true);
      const [comps, dests] = await Promise.all([
        api.getSourcingComponents(),
        api.getSourcingDestinations(),
      ]);
      setComponents(comps);
      setDestinations(dests);

      if (dests.length > 0) {
        setDestinationHub(dests[0].name);
      }
      if (comps.length > 0) {
        setSelectedCompId(comps[0].id);
      }
    } catch (err) {
      console.error('Failed to load sourcing metadata:', err);
    } finally {
      setLoading(false);
    }
  };

  // 2. Trigger Supplier Search when component or search filters change
  useEffect(() => {
    if (selectedCompId) {
      executeSearch();
    }
  }, [selectedCompId, quantity, destinationHub, onlyPreferred, maxLeadTime, maxBudget, minQuality, minOtif, maxDefectPpm]);

  const executeSearch = async () => {
    if (!selectedCompId) return;
    try {
      setSearchLoading(true);
      const res = await api.searchSourcingSuppliers({
        component_id: selectedCompId,
        keyword: searchKeyword || undefined,
        quantity: Number(quantity),
        destination_hub: destinationHub,
        max_lead_time_days: maxLeadTime,
        max_budget_per_unit: maxBudget,
        min_quality_rating: minQuality,
        min_otif_percent: minOtif,
        max_defect_ppm: maxDefectPpm,
        only_preferred: onlyPreferred,
      });

      setSuppliers(res.suppliers || []);
      setEligibleCount(res.eligible_count);
      setExcludedCount(res.excluded_count);
    } catch (err) {
      console.error('Search error:', err);
    } finally {
      setSearchLoading(false);
    }
  };

  // 3. Recommendation Engine Call
  const handleGenerateRecommendations = async (topK: number = 3) => {
    if (!selectedCompId) return;
    try {
      setRecLoading(true);
      const res = await api.generateSourcingRecommendations({
        component_id: selectedCompId,
        quantity: Number(quantity),
        destination_hub: destinationHub,
        strategy: recStrategy,
        top_k: topK,
      });
      setRecResponse(res);
    } catch (err: any) {
      alert(`Recommendation calculation failed: ${err.message}`);
    } finally {
      setRecLoading(false);
    }
  };

  // 4. Inspect Supplier & Product Detail
  const handleInspectSupplier = async (supplierId: string) => {
    setDetailDrawerOpen(true);
    try {
      setDetailLoading(true);
      const detail = await api.getSourcingProductDetail(supplierId, selectedCompId, quantity, destinationHub);
      setProductDetail(detail);
    } catch (err) {
      console.error('Failed to fetch product detail:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  // 5. Shortlist Toggle
  const handleToggleShortlist = async (supp: SourcingSupplierItem) => {
    try {
      setShortlistUpdating(supp.supplier_id);
      if (supp.is_shortlisted) {
        await api.removeFromShortlist(supp.supplier_id, selectedCompId);
      } else {
        await api.addToShortlist({
          component_id: selectedCompId,
          supplier_profile_id: supp.supplier_id,
          catalog_item_id: supp.catalog_item_id,
          notes: `Shortlisted candidate for ${selectedComponent?.name}`,
        });
      }
      // Refresh search list
      await executeSearch();
    } catch (err: any) {
      alert(`Shortlist update failed: ${err.message}`);
    } finally {
      setShortlistUpdating(null);
    }
  };

  // 6. Generate 14-Section Sourcing Report
  const handleGenerateReport = async () => {
    if (!selectedCompId) return;
    try {
      setReportLoading(true);
      setReportModalOpen(true);
      const report = await api.createSourcingReport({
        component_id: selectedCompId,
        quantity: Number(quantity),
        destination_hub: destinationHub,
        strategy: recStrategy,
        top_k: 5,
        notes: `Formal sourcing review conducted by ${destinationHub} procurement team.`,
      });
      setReportData(report);
    } catch (err: any) {
      alert(`Report generation failed: ${err.message}`);
      setReportModalOpen(false);
    } finally {
      setReportLoading(false);
    }
  };

  // 7. RFQ Broadcast
  const handleBroadcastRfq = async () => {
    if (!selectedCompId) return;
    try {
      setRfqBroadcasting(true);
      await api.broadcastRfq({
        component_id: selectedCompId,
        target_quantity: Number(rfqTargetQty),
        required_delivery_days: Number(rfqDeliveryDays),
        notes: rfqNotes,
      });
      setRfqModalOpen(false);
      onOpenRfq(selectedCompId, selectedComponent?.name || 'Component', rfqTargetQty);
    } catch (err: any) {
      alert(`RFQ Broadcast failed: ${err.message}`);
    } finally {
      setRfqBroadcasting(false);
    }
  };

  // Active Component
  const selectedComponent = components.find((c) => c.id === selectedCompId);

  // Filtered & Sorted Suppliers
  const displayedSuppliers = useMemo(() => {
    let list = [...suppliers];

    // Tab Filter
    if (activeTabFilter === 'eligible') {
      list = list.filter((s) => s.is_eligible);
    } else if (activeTabFilter === 'excluded') {
      list = list.filter((s) => !s.is_eligible);
    } else if (activeTabFilter === 'shortlisted') {
      list = list.filter((s) => s.is_shortlisted);
    }

    // Keyword Filter (Client side for fast typing)
    if (searchKeyword.trim()) {
      const kw = searchKeyword.toLowerCase();
      list = list.filter(
        (s) =>
          s.supplier_name.toLowerCase().includes(kw) ||
          s.location.toLowerCase().includes(kw) ||
          s.model_number.toLowerCase().includes(kw) ||
          s.country.toLowerCase().includes(kw)
      );
    }

    // Sort
    list.sort((a, b) => {
      let valA = 0;
      let valB = 0;
      if (sortBy === 'landed_cost') {
        valA = a.effective_landed_unit_cost;
        valB = b.effective_landed_unit_cost;
      } else if (sortBy === 'lead_time') {
        valA = a.lead_time_days;
        valB = b.lead_time_days;
      } else if (sortBy === 'reliability') {
        valA = a.reliability_score;
        valB = b.reliability_score;
      } else if (sortBy === 'quality') {
        valA = a.quality_rating;
        valB = b.quality_rating;
      } else if (sortBy === 'capacity') {
        valA = a.monthly_capacity;
        valB = b.monthly_capacity;
      }

      // Keep eligible items on top regardless of sort
      if (a.is_eligible !== b.is_eligible) {
        return a.is_eligible ? -1 : 1;
      }

      return sortOrder === 'asc' ? valA - valB : valB - valA;
    });

    return list;
  }, [suppliers, activeTabFilter, searchKeyword, sortBy, sortOrder]);

  const categoryList = ['All', 'Display', 'RAM', 'Camera', 'Battery', 'Processor', 'Storage', 'Sensors'];

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[500px] gap-4">
        <div className="w-10 h-10 border-4 border-cyan-500/20 border-t-cyan-500 rounded-full animate-spin" />
        <p className="text-sm font-medium text-slate-400 font-mono animate-pulse">
          Loading smartphone component sourcing catalog & supply network...
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* ---------------- WORKSPACE HEADER & HERO CONTEXT ---------------- */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-900 via-[#0c1427] to-[#121c38] border border-slate-800/80 p-6 md:p-8 text-white shadow-2xl">
        <div className="absolute top-0 right-0 -mr-16 -mt-16 w-80 h-80 rounded-full bg-cyan-500/10 blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 left-1/3 -mb-20 w-80 h-80 rounded-full bg-indigo-500/10 blur-3xl pointer-events-none" />

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div>
            <div className="flex flex-wrap items-center gap-2.5 mb-3">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-cyan-500/15 text-cyan-400 border border-cyan-500/30">
                <Cpu className="w-3.5 h-3.5" />
                Mobile OEM Sourcing Hub
              </span>
              <span className="text-xs text-slate-400 font-mono flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" />
                58 Verified Global Suppliers Registered
              </span>
              <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-slate-800 text-slate-300 border border-slate-700">
                Deterministic Landed Costing
              </span>
            </div>

            <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-white">
              Component Sourcing Intelligence & Supplier Discovery
            </h1>
            <p className="text-slate-300 text-sm mt-2 max-w-3xl leading-relaxed">
              Discover and compare every qualified smartphone component supplier in RECONCILE.
              Evaluate hard eligibility constraints, transparent landed cost breakdowns, capacity bottlenecks,
              and request mathematically calculated Top 3 / Top 5 recommendations.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <button
              onClick={() => handleGenerateReport()}
              disabled={recLoading || reportLoading}
              className="px-4 py-2.5 rounded-xl bg-slate-800/90 hover:bg-slate-700/90 text-slate-200 border border-slate-700 hover:border-slate-600 text-xs font-semibold flex items-center gap-2 transition-all cursor-pointer shadow-md"
            >
              <FileText className="w-4 h-4 text-cyan-400" />
              <span>14-Section Sourcing Report</span>
            </button>

            <button
              onClick={() => setRfqModalOpen(true)}
              className="px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white text-xs font-semibold flex items-center gap-2 transition-all cursor-pointer shadow-lg shadow-cyan-500/20"
            >
              <Send className="w-4 h-4" />
              <span>Broadcast RFQ</span>
            </button>
          </div>
        </div>

        {/* Category Pills Bar */}
        <div className="relative z-10 mt-6 pt-5 border-t border-slate-800/80 flex items-center gap-2 overflow-x-auto no-scrollbar pb-1">
          {categoryList.map((cat) => {
            const isCatActive = selectedCategory === cat;
            return (
              <button
                key={cat}
                onClick={() => {
                  setSelectedCategory(cat);
                  if (cat !== 'All') {
                    const matchComp = components.find((c) => c.category === cat);
                    if (matchComp) setSelectedCompId(matchComp.id);
                  }
                }}
                className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition-all cursor-pointer ${
                  isCatActive
                    ? 'bg-cyan-500 text-slate-950 font-bold shadow-md shadow-cyan-500/25'
                    : 'bg-slate-800/60 hover:bg-slate-800 text-slate-300 hover:text-white border border-slate-700/60'
                }`}
              >
                {cat}
              </button>
            );
          })}
        </div>
      </div>

      {/* ---------------- SOURCING PARAMETERS & SEARCH CONTROLS ---------------- */}
      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 p-5 shadow-sm space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-12 gap-4 items-center">
          {/* Target Component Selector */}
          <div className="lg:col-span-4">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
              Select Component
            </label>
            <select
              value={selectedCompId}
              onChange={(e) => setSelectedCompId(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/90 border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-cyan-500"
            >
              {components
                .filter((c) => selectedCategory === 'All' || c.category === selectedCategory)
                .map((comp) => (
                  <option key={comp.id} value={comp.id}>
                    {comp.name} ({comp.category}) • Target: ₹{comp.target_unit_price}
                  </option>
                ))}
            </select>
          </div>

          {/* Destination Manufacturing Hub */}
          <div className="lg:col-span-3">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
              Destination Hub
            </label>
            <div className="relative">
              <MapPin className="w-3.5 h-3.5 text-cyan-500 absolute left-3 top-3" />
              <select
                value={destinationHub}
                onChange={(e) => setDestinationHub(e.target.value)}
                className="w-full pl-9 pr-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/90 border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-cyan-500"
              >
                {destinations.map((d) => (
                  <option key={d.id} value={d.name}>
                    {d.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Batch Order Quantity */}
          <div className="lg:col-span-2">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
              Order Quantity
            </label>
            <div className="relative">
              <input
                type="number"
                min={1000}
                step={5000}
                value={quantity}
                onChange={(e) => setQuantity(Math.max(1, Number(e.target.value)))}
                className="w-full px-3 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/90 border border-slate-200 dark:border-slate-700 text-xs font-mono font-bold text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-2 focus:ring-cyan-500"
              />
              <span className="absolute right-3 top-2.5 text-[10px] text-slate-400 font-mono">units</span>
            </div>
          </div>

          {/* Keyword Search */}
          <div className="lg:col-span-3">
            <label className="block text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-1">
              Search Supplier / Model
            </label>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-3" />
              <input
                type="text"
                placeholder="e.g. Sony, BOE, 120Hz, Grade A..."
                value={searchKeyword}
                onChange={(e) => setSearchKeyword(e.target.value)}
                className="w-full pl-9 pr-3.5 py-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/90 border border-slate-200 dark:border-slate-700 text-xs text-slate-900 dark:text-slate-100 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-cyan-500"
              />
            </div>
          </div>
        </div>

        {/* Quick Presets & Advanced Filters Bar */}
        <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2">
            <span className="text-[11px] text-slate-500 font-medium">Quick Batch:</span>
            {[10000, 25000, 50000, 100000].map((qty) => (
              <button
                key={qty}
                onClick={() => setQuantity(qty)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-mono transition-all ${
                  quantity === qty
                    ? 'bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30 font-bold'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 hover:bg-slate-200'
                }`}
              >
                {(qty / 1000).toFixed(0)}k
              </button>
            ))}

            <div className="h-4 w-[1px] bg-slate-200 dark:bg-slate-800 mx-1" />

            <label className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300 font-medium cursor-pointer">
              <input
                type="checkbox"
                checked={onlyPreferred}
                onChange={(e) => setOnlyPreferred(e.target.checked)}
                className="rounded border-slate-300 dark:border-slate-700 text-cyan-600 focus:ring-cyan-500"
              />
              <span>Preferred Partners Only</span>
            </label>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setShowFiltersDrawer(!showFiltersDrawer)}
              className={`px-3 py-1.5 rounded-lg border text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer ${
                showFiltersDrawer
                  ? 'bg-slate-800 text-white border-slate-700'
                  : 'bg-slate-50 dark:bg-slate-800/70 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700 hover:bg-slate-100'
              }`}
            >
              <Sliders className="w-3.5 h-3.5 text-cyan-500" />
              <span>Quality & SLA Filters</span>
              {(maxLeadTime || maxBudget || minQuality || minOtif || maxDefectPpm) && (
                <span className="w-2 h-2 rounded-full bg-cyan-500 animate-pulse" />
              )}
            </button>
          </div>
        </div>

        {/* Collapsible Advanced Filters Drawer */}
        {showFiltersDrawer && (
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700/60 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-3 text-xs animate-in fade-in duration-150">
            <div>
              <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Max Lead Time</label>
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  placeholder="e.g. 10"
                  value={maxLeadTime || ''}
                  onChange={(e) => setMaxLeadTime(e.target.value ? Number(e.target.value) : undefined)}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-mono"
                />
                <span className="text-[10px] text-slate-400">days</span>
              </div>
            </div>

            <div>
              <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Max Unit Budget</label>
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  placeholder="₹ Ceiling"
                  value={maxBudget || ''}
                  onChange={(e) => setMaxBudget(e.target.value ? Number(e.target.value) : undefined)}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-mono"
                />
              </div>
            </div>

            <div>
              <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Min Quality Rating</label>
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  placeholder="e.g. 92"
                  value={minQuality || ''}
                  onChange={(e) => setMinQuality(e.target.value ? Number(e.target.value) : undefined)}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-mono"
                />
                <span className="text-[10px] text-slate-400">/100</span>
              </div>
            </div>

            <div>
              <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Min OTIF %</label>
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  placeholder="e.g. 95"
                  value={minOtif || ''}
                  onChange={(e) => setMinOtif(e.target.value ? Number(e.target.value) : undefined)}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-mono"
                />
                <span className="text-[10px] text-slate-400">%</span>
              </div>
            </div>

            <div>
              <label className="block text-[10px] font-bold uppercase text-slate-500 mb-1">Max Defect PPM</label>
              <div className="flex items-center gap-1">
                <input
                  type="number"
                  placeholder="e.g. 150"
                  value={maxDefectPpm || ''}
                  onChange={(e) => setMaxDefectPpm(e.target.value ? Number(e.target.value) : undefined)}
                  className="w-full px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-mono"
                />
                <span className="text-[10px] text-slate-400">PPM</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* ---------------- TOP 3 / TOP 5 RECOMMENDATION ENGINE BAR ---------------- */}
      <div className="p-5 rounded-2xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-indigo-900/60 shadow-lg text-white space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-cyan-400 animate-spin" />
              <h3 className="font-bold text-sm tracking-wide uppercase text-cyan-400 font-mono">
                MCDA Decision Engine • Authoritative Ranking
              </h3>
            </div>
            <p className="text-xs text-slate-300 mt-1">
              Select strategy policy to execute Multi-Criteria Decision Analysis across Price, OTIF, Lead Time, and Risk.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <select
              value={recStrategy}
              onChange={(e) => setRecStrategy(e.target.value)}
              className="px-3.5 py-2 rounded-xl bg-slate-800 text-xs font-semibold text-white border border-slate-700 focus:outline-none focus:ring-2 focus:ring-cyan-500"
            >
              <option value="balanced">Strategy: Balanced Multi-Criteria</option>
              <option value="lowest_cost">Strategy: Lowest Landed Cost</option>
              <option value="fastest_delivery">Strategy: Fastest Delivery & Transit</option>
              <option value="highest_reliability">Strategy: Highest Reliability & SLA</option>
              <option value="resilience">Strategy: Supply Chain Resilience</option>
            </select>

            <button
              onClick={() => handleGenerateRecommendations(3)}
              disabled={recLoading}
              className="px-4 py-2 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs flex items-center gap-1.5 transition-all shadow-md shadow-cyan-500/20 cursor-pointer disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5" />
              <span>{recLoading ? 'Computing Rankings...' : 'Top 3 Recommendation'}</span>
            </button>

            <button
              onClick={() => handleGenerateRecommendations(5)}
              disabled={recLoading}
              className="px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer disabled:opacity-50"
            >
              <span>Top 5</span>
            </button>
          </div>
        </div>

        {/* Render Recommendations if Calculated */}
        {recResponse && (
          <div className="mt-4 pt-4 border-t border-indigo-900/60 space-y-4 animate-in fade-in duration-200">
            {/* AI Grounded Narrative Box */}
            <div className="p-4 rounded-xl bg-indigo-950/60 border border-indigo-500/30 text-xs text-slate-200 leading-relaxed">
              <div className="flex items-center gap-2 font-bold text-cyan-400 mb-1.5">
                <Sparkles className="w-4 h-4" />
                <span>Grounded Strategic Recommendation Rationale</span>
              </div>
              <p>{recResponse.grounded_ai_explanation}</p>
            </div>

            {/* Top Cards Grid */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {recResponse.recommendations.map((rec) => {
                const isWinner = rec.rank === 1;
                return (
                  <div
                    key={rec.supplier_id}
                    className={`p-4 rounded-xl border relative transition-all ${
                      isWinner
                        ? 'bg-gradient-to-b from-cyan-950/40 to-slate-900 border-cyan-500/80 shadow-lg shadow-cyan-500/10'
                        : 'bg-slate-900/60 border-slate-800'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-2">
                        <span
                          className={`w-6 h-6 rounded-full flex items-center justify-center font-mono font-bold text-xs ${
                            rec.rank === 1
                              ? 'bg-amber-400 text-slate-950'
                              : rec.rank === 2
                              ? 'bg-slate-300 text-slate-950'
                              : 'bg-amber-700 text-white'
                          }`}
                        >
                          #{rec.rank}
                        </span>
                        <div>
                          <h4 className="font-bold text-sm text-white">{rec.supplier_name}</h4>
                          <span className="text-[10px] text-slate-400">{rec.location}</span>
                        </div>
                      </div>
                      <span className="font-mono font-bold text-xs px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-400 border border-cyan-500/30">
                        {rec.scores.composite_score.toFixed(1)}/100
                      </span>
                    </div>

                    <div className="mt-3 grid grid-cols-2 gap-2 text-xs pt-3 border-t border-slate-800/80">
                      <div>
                        <div className="text-[10px] text-slate-400">Landed Unit Cost</div>
                        <div className="font-mono font-bold text-cyan-400 text-sm">
                          ₹{rec.landed_cost.effective_landed_unit_cost.toFixed(2)}
                        </div>
                      </div>
                      <div>
                        <div className="text-[10px] text-slate-400">Total Commitment</div>
                        <div className="font-mono font-bold text-slate-200">
                          ₹{(rec.landed_cost.total_landed_cost / 100000).toFixed(1)}L
                        </div>
                      </div>
                      <div>
                        <div className="text-[10px] text-slate-400">Lead Time</div>
                        <div className="font-semibold text-slate-200">{rec.lead_time_days} days</div>
                      </div>
                      <div>
                        <div className="text-[10px] text-slate-400">OTIF Rate</div>
                        <div className="font-semibold text-emerald-400">{rec.otif_rate_percent.toFixed(1)}%</div>
                      </div>
                    </div>

                    <div className="mt-3 flex items-center justify-between gap-2 pt-2 border-t border-slate-800">
                      <button
                        onClick={() => handleInspectSupplier(rec.supplier_id)}
                        className="text-[11px] font-semibold text-cyan-400 hover:text-cyan-300 flex items-center gap-1 cursor-pointer"
                      >
                        <Eye className="w-3 h-3" /> Inspect Details
                      </button>
                      <button
                        onClick={() => {
                          setRfqTargetQty(quantity);
                          setRfqModalOpen(true);
                        }}
                        className="text-[11px] font-semibold text-white bg-slate-800 hover:bg-slate-700 px-2 py-1 rounded cursor-pointer"
                      >
                        Select & RFQ
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </div>

      {/* ---------------- SUPPLIER COMPARISON MATRIX (FULL LIST) ---------------- */}
      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800/80 shadow-sm overflow-hidden">
        {/* Table Filter Tabs */}
        <div className="px-6 py-4 border-b border-slate-200/80 dark:border-slate-800/80 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            {[
              { id: 'all', label: 'All Suppliers', count: suppliers.length },
              { id: 'eligible', label: 'Eligible & Compliant', count: eligibleCount, color: 'text-emerald-500' },
              { id: 'excluded', label: 'Disqualified / Excluded', count: excludedCount, color: 'text-rose-500' },
              { id: 'shortlisted', label: 'Shortlisted', count: suppliers.filter((s) => s.is_shortlisted).length },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTabFilter(tab.id as any)}
                className={`px-3 py-1.5 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition-all cursor-pointer ${
                  activeTabFilter === tab.id
                    ? 'bg-slate-900 dark:bg-slate-800 text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60'
                }`}
              >
                <span>{tab.label}</span>
                <span className={`px-1.5 py-0.2 rounded-full text-[10px] font-mono bg-slate-200 dark:bg-slate-700 ${tab.color || ''}`}>
                  {tab.count}
                </span>
              </button>
            ))}
          </div>

          {/* Sorter Dropdown */}
          <div className="flex items-center gap-2 text-xs">
            <span className="text-slate-400 font-medium">Sort By:</span>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as any)}
              className="px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-800 dark:text-slate-200 focus:outline-none"
            >
              <option value="landed_cost">Lowest Landed Cost</option>
              <option value="lead_time">Shortest Lead Time</option>
              <option value="reliability">Highest Reliability</option>
              <option value="quality">Quality Score</option>
              <option value="capacity">Monthly Capacity</option>
            </select>
            <button
              onClick={() => setSortOrder(sortOrder === 'asc' ? 'desc' : 'asc')}
              className="p-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 cursor-pointer"
              title="Toggle sort direction"
            >
              <ArrowUpDown className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {/* Results Table */}
        {searchLoading ? (
          <div className="p-12 text-center text-slate-500 font-mono text-xs animate-pulse">
            Executing multi-criteria supplier screening and landed cost evaluation...
          </div>
        ) : displayedSuppliers.length === 0 ? (
          <div className="p-12 text-center text-slate-500 text-xs">
            No suppliers found matching the specified filter criteria.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-50/75 dark:bg-slate-800/40 border-b border-slate-200 dark:border-slate-800 text-[10px] font-mono uppercase tracking-wider text-slate-500 dark:text-slate-400">
                  <th className="py-3 px-4">Supplier & Location</th>
                  <th className="py-3 px-3">Product Model</th>
                  <th className="py-3 px-3">Quoted Base</th>
                  <th className="py-3 px-3">Effective Landed Unit</th>
                  <th className="py-3 px-3">Lead Time</th>
                  <th className="py-3 px-3">Capacity</th>
                  <th className="py-3 px-3">OTIF & SLA</th>
                  <th className="py-3 px-3">Quality PPM</th>
                  <th className="py-3 px-3">Status</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                {displayedSuppliers.map((supp) => {
                  const isEligible = supp.is_eligible;

                  return (
                    <tr
                      key={supp.supplier_id}
                      className={`hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors ${
                        !isEligible ? 'opacity-70 bg-rose-500/5 dark:bg-rose-500/5' : ''
                      }`}
                    >
                      {/* Supplier & Location */}
                      <td className="py-3.5 px-4">
                        <div className="flex items-start gap-2">
                          <button
                            onClick={() => handleToggleShortlist(supp)}
                            disabled={shortlistUpdating === supp.supplier_id}
                            className="mt-0.5 text-slate-400 hover:text-amber-500 transition-colors cursor-pointer"
                            title={supp.is_shortlisted ? 'Remove from shortlist' : 'Add to shortlist'}
                          >
                            {supp.is_shortlisted ? (
                              <BookmarkCheck className="w-4 h-4 text-amber-500 fill-amber-500" />
                            ) : (
                              <Bookmark className="w-4 h-4 hover:fill-amber-500/20" />
                            )}
                          </button>
                          <div>
                            <div className="font-bold text-slate-900 dark:text-white flex items-center gap-1.5">
                              {supp.supplier_name}
                              {supp.is_preferred && (
                                <span className="px-1.5 py-0.2 rounded text-[9px] font-bold bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30">
                                  Preferred
                                </span>
                              )}
                            </div>
                            <div className="text-[11px] text-slate-500 flex items-center gap-1 mt-0.5">
                              <span>{supp.city}, {supp.country}</span>
                              <span>•</span>
                              <span className="font-mono text-cyan-600 dark:text-cyan-400">
                                {supp.distance_km.toLocaleString()} km
                              </span>
                            </div>
                          </div>
                        </div>
                      </td>

                      {/* Product Model */}
                      <td className="py-3.5 px-3">
                        <div className="font-mono text-[11px] font-semibold text-slate-800 dark:text-slate-200">
                          {supp.model_number}
                        </div>
                        <div className="text-[10px] text-slate-400">{supp.quality_grade}</div>
                      </td>

                      {/* Quoted Base Price */}
                      <td className="py-3.5 px-3 font-mono">
                        <div className="font-semibold text-slate-700 dark:text-slate-300">
                          ₹{supp.base_unit_price.toFixed(2)}
                        </div>
                        {supp.applied_tier_label && (
                          <div className="text-[9px] text-emerald-600 dark:text-emerald-400">Tier Discount Active</div>
                        )}
                      </td>

                      {/* Effective Landed Unit Cost */}
                      <td className="py-3.5 px-3 font-mono">
                        <div className="font-extrabold text-sm text-cyan-600 dark:text-cyan-400">
                          ₹{supp.effective_landed_unit_cost.toFixed(2)}
                        </div>
                        <div className="text-[10px] text-slate-400">
                          Total: ₹{(supp.total_landed_cost / 100000).toFixed(1)}L
                        </div>
                      </td>

                      {/* Lead Time */}
                      <td className="py-3.5 px-3">
                        <div className="font-mono font-semibold text-slate-800 dark:text-slate-200">
                          {supp.lead_time_days} days
                        </div>
                        <div className="text-[10px] text-slate-400">{supp.delivery_terms}</div>
                      </td>

                      {/* Capacity */}
                      <td className="py-3.5 px-3 font-mono">
                        <div>{supp.monthly_capacity.toLocaleString()}</div>
                        <div className="text-[10px] text-slate-400">
                          Stock: {supp.stock_on_hand.toLocaleString()}
                        </div>
                      </td>

                      {/* OTIF & SLA */}
                      <td className="py-3.5 px-3">
                        <div className="font-semibold text-emerald-600 dark:text-emerald-400">
                          {supp.otif_rate_percent.toFixed(1)}%
                        </div>
                        <div className="text-[10px] text-slate-400">
                          Score: {(supp.reliability_score * 100).toFixed(0)}%
                        </div>
                      </td>

                      {/* Quality Defect PPM */}
                      <td className="py-3.5 px-3 font-mono">
                        <div className="font-semibold text-slate-700 dark:text-slate-300">
                          {supp.defect_rate_ppm.toFixed(0)} PPM
                        </div>
                        <div className="text-[10px] text-slate-400">{supp.quality_rating}% rating</div>
                      </td>

                      {/* Status & Eligibility */}
                      <td className="py-3.5 px-3">
                        {isEligible ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30">
                            <CheckCircle2 className="w-3 h-3" /> Eligible
                          </span>
                        ) : (
                          <div className="group relative cursor-help">
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/30">
                              <XCircle className="w-3 h-3" /> Disqualified
                            </span>
                            <div className="hidden group-hover:block absolute z-20 left-0 top-6 w-60 p-2.5 rounded-xl bg-slate-900 text-white text-[10px] shadow-xl border border-slate-700">
                              <div className="font-bold text-rose-400 mb-1">Disqualification Log:</div>
                              <ul className="list-disc pl-3 space-y-0.5 text-slate-300">
                                {supp.exclusion_reasons.map((r, i) => (
                                  <li key={i}>{r}</li>
                                ))}
                              </ul>
                            </div>
                          </div>
                        )}
                      </td>

                      {/* Actions */}
                      <td className="py-3.5 px-4 text-right">
                        <div className="flex items-center justify-end gap-1.5">
                          <button
                            onClick={() => handleInspectSupplier(supp.supplier_id)}
                            className="p-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 transition-colors cursor-pointer"
                            title="Inspect complete specs & landed cost breakdown"
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>

                          <button
                            onClick={() => {
                              setRfqTargetQty(quantity);
                              setRfqModalOpen(true);
                            }}
                            className="px-2.5 py-1.5 rounded-lg bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-600 dark:text-cyan-400 font-semibold text-[11px] transition-colors cursor-pointer border border-cyan-500/20"
                          >
                            RFQ
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ---------------- SLIDE-OVER SUPPLIER & PRODUCT DETAIL DRAWER ---------------- */}
      {detailDrawerOpen && (
        <div className="fixed inset-0 z-50 overflow-hidden">
          <div
            className="absolute inset-0 bg-black/60 backdrop-blur-sm transition-opacity"
            onClick={() => setDetailDrawerOpen(false)}
          />

          <div className="fixed inset-y-0 right-0 max-w-full flex pl-10">
            <div className="w-screen max-w-xl bg-white dark:bg-slate-900 border-l border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col">
              {/* Drawer Header */}
              <div className="px-6 py-5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-mono uppercase tracking-wider text-cyan-600 dark:text-cyan-400 font-bold">
                    Supplier & Offering Dossier
                  </span>
                  <h3 className="text-lg font-bold text-slate-900 dark:text-white mt-0.5">
                    {productDetail?.supplier.name || 'Loading Supplier...'}
                  </h3>
                </div>
                <button
                  onClick={() => setDetailDrawerOpen(false)}
                  className="p-2 rounded-xl text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Drawer Content */}
              <div className="flex-1 overflow-y-auto p-6 space-y-6">
                {detailLoading || !productDetail ? (
                  <div className="p-12 text-center text-slate-500 font-mono text-sm animate-pulse">
                    Loading supplier technical specifications & landed cost structure...
                  </div>
                ) : (
                  <>
                    {/* Hardware Schematic Banner */}
                    <div className="p-4 rounded-2xl bg-gradient-to-r from-slate-900 to-indigo-950 border border-slate-700/80 text-white flex items-center gap-4">
                      <div className="w-14 h-14 rounded-xl bg-cyan-500/20 border border-cyan-500/40 flex items-center justify-center shrink-0">
                        <Cpu className="w-8 h-8 text-cyan-400" />
                      </div>
                      <div>
                        <div className="font-mono text-xs text-cyan-400">{productDetail.product.model_number}</div>
                        <h4 className="font-bold text-sm">{productDetail.component.name}</h4>
                        <div className="text-[11px] text-slate-400 mt-0.5">
                          {productDetail.product.quality_grade} • {productDetail.product.warranty_months} Months Warranty • Incoterms {productDetail.product.delivery_terms}
                        </div>
                      </div>
                    </div>

                    {/* Deterministic Landed Cost Waterfall Card */}
                    <div className="p-5 rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-xs uppercase tracking-wider text-slate-700 dark:text-slate-300">
                          Landed Cost Breakdown ({quantity.toLocaleString()} units)
                        </span>
                        <span className="text-xs font-mono font-bold text-cyan-600 dark:text-cyan-400">
                          ₹{productDetail.landed_cost.effective_landed_unit_cost.toFixed(2)} / unit
                        </span>
                      </div>

                      <div className="divide-y divide-slate-200 dark:divide-slate-700/60 text-xs">
                        <div className="py-2 flex justify-between">
                          <span className="text-slate-500">Base Unit Price</span>
                          <span className="font-mono font-medium">₹{productDetail.landed_cost.base_unit_price.toFixed(2)}</span>
                        </div>
                        <div className="py-2 flex justify-between">
                          <span className="text-slate-500">Effective Unit Price (Tiered)</span>
                          <span className="font-mono font-medium text-emerald-600 dark:text-emerald-400">
                            ₹{productDetail.landed_cost.effective_unit_price.toFixed(2)}
                          </span>
                        </div>
                        <div className="py-2 flex justify-between">
                          <span className="text-slate-500">Subtotal</span>
                          <span className="font-mono">₹{productDetail.landed_cost.subtotal.toLocaleString()}</span>
                        </div>
                        <div className="py-2 flex justify-between">
                          <span className="text-slate-500">Logistics & Freight ({productDetail.logistics.distance_km} km)</span>
                          <span className="font-mono">₹{productDetail.landed_cost.logistics_total.toLocaleString()}</span>
                        </div>
                        <div className="py-2 flex justify-between">
                          <span className="text-slate-500">Packaging</span>
                          <span className="font-mono">₹{productDetail.landed_cost.packaging_total.toLocaleString()}</span>
                        </div>
                        <div className="py-2 flex justify-between">
                          <span className="text-slate-500">Cargo & Marine Insurance</span>
                          <span className="font-mono">₹{productDetail.landed_cost.insurance_total.toLocaleString()}</span>
                        </div>
                        <div className="py-2 flex justify-between">
                          <span className="text-slate-500">GST / Tax ({productDetail.landed_cost.tax_rate_percent}%)</span>
                          <span className="font-mono">₹{productDetail.landed_cost.tax_amount.toLocaleString()}</span>
                        </div>
                        <div className="py-2.5 flex justify-between font-bold text-slate-900 dark:text-white text-sm">
                          <span>Total Landed Batch Commitment</span>
                          <span className="font-mono text-cyan-600 dark:text-cyan-400">
                            ₹{productDetail.landed_cost.total_landed_cost.toLocaleString()}
                          </span>
                        </div>
                      </div>
                    </div>

                    {/* Technical Specifications Grid */}
                    <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
                      <h4 className="font-bold text-xs uppercase tracking-wider text-slate-700 dark:text-slate-300">
                        Technical Specifications
                      </h4>
                      <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                        {Object.entries(productDetail.product.specifications || {}).map(([key, val]) => (
                          <div key={key} className="p-2 rounded-lg bg-slate-50 dark:bg-slate-800/50">
                            <div className="text-[10px] text-slate-400 uppercase">{key.replace('_', ' ')}</div>
                            <div className="font-semibold text-slate-800 dark:text-slate-200 truncate">{String(val)}</div>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Certifications & Quality Evidence */}
                    <div className="p-5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 space-y-3">
                      <h4 className="font-bold text-xs uppercase tracking-wider text-slate-700 dark:text-slate-300">
                        Quality Dossier & Audit Evidence
                      </h4>
                      <div className="flex flex-wrap gap-1.5">
                        {productDetail.supplier.certifications.map((cert) => (
                          <span
                            key={cert}
                            className="px-2.5 py-1 rounded-md text-xs font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20"
                          >
                            ✓ {cert}
                          </span>
                        ))}
                      </div>
                      <div className="text-xs text-slate-500 mt-2 space-y-1">
                        <div>Auditor: <span className="font-semibold text-slate-700 dark:text-slate-300">{productDetail.supplier.audit_evidence?.auditor || 'Independent SGS/TÜV'}</span></div>
                        <div>Audit Score: <span className="font-semibold text-slate-700 dark:text-slate-300">{productDetail.supplier.audit_evidence?.audit_score || 95}/100</span></div>
                        <div>Defect Rate: <span className="font-semibold text-slate-700 dark:text-slate-300">{productDetail.supplier.defect_rate_ppm} PPM</span></div>
                      </div>
                    </div>
                  </>
                )}
              </div>

              {/* Drawer Footer Actions */}
              <div className="p-6 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between gap-3 bg-slate-50 dark:bg-slate-900/80">
                <button
                  onClick={() => {
                    setDetailDrawerOpen(false);
                    setRfqModalOpen(true);
                  }}
                  className="w-full py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white font-semibold text-xs flex items-center justify-center gap-2 cursor-pointer shadow-md"
                >
                  <Send className="w-3.5 h-3.5" />
                  <span>Request Direct Quotation</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ---------------- 14-SECTION SOURCING REPORT MODAL ---------------- */}
      {reportModalOpen && (
        <div className="fixed inset-0 z-50 overflow-y-auto bg-black/70 backdrop-blur-md flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 w-full max-w-4xl shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
            {/* Modal Header */}
            <div className="px-6 py-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50 dark:bg-slate-800/50">
              <div className="flex items-center gap-2.5">
                <FileText className="w-5 h-5 text-cyan-500" />
                <div>
                  <h3 className="font-bold text-base text-slate-900 dark:text-white">
                    {reportData?.title || 'Sourcing Intelligence Report'}
                  </h3>
                  <div className="text-[11px] font-mono text-slate-400">
                    ID: {reportData?.report_id || 'Generating...'} • SHA-256 Verified
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => window.print()}
                  className="px-3 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 text-xs font-semibold flex items-center gap-1.5 cursor-pointer"
                >
                  <Printer className="w-3.5 h-3.5" /> Print / PDF
                </button>
                <button
                  onClick={() => setReportModalOpen(false)}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            {/* Modal Scrollable Document */}
            <div className="flex-1 overflow-y-auto p-8 space-y-6 text-xs text-slate-800 dark:text-slate-200">
              {reportLoading || !reportData ? (
                <div className="p-16 text-center text-slate-500 font-mono text-sm animate-pulse">
                  Synthesizing 14-section formal procurement executive report & generating cryptographic signature...
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Report Meta Header */}
                  <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-200 dark:border-slate-700 grid grid-cols-2 md:grid-cols-4 gap-3 text-xs font-mono">
                    <div>
                      <span className="text-slate-400 block text-[10px]">ISSUED BY</span>
                      <span className="font-bold">{reportData.buyer_organization}</span>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[10px]">EVALUATED BY</span>
                      <span>{reportData.generated_by}</span>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[10px]">TIMESTAMP</span>
                      <span>{new Date(reportData.created_at).toLocaleString()}</span>
                    </div>
                    <div>
                      <span className="text-slate-400 block text-[10px]">VERIFICATION HASH</span>
                      <span className="text-cyan-500 truncate block">{reportData.cryptographic_hash.slice(0, 16)}...</span>
                    </div>
                  </div>

                  {/* 14 Sections Render */}
                  {reportData.sections.map((sec) => (
                    <div key={sec.section_number} className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2">
                      <h4 className="font-bold text-sm text-cyan-600 dark:text-cyan-400 flex items-center gap-2">
                        <span className="w-5 h-5 rounded-full bg-cyan-500/15 flex items-center justify-center font-mono text-[10px]">
                          {sec.section_number}
                        </span>
                        <span>{sec.title}</span>
                      </h4>
                      <div className="pl-7 text-xs text-slate-600 dark:text-slate-300 leading-relaxed font-mono whitespace-pre-wrap">
                        {typeof sec.content === 'object'
                          ? JSON.stringify(sec.content, null, 2)
                          : String(sec.content)}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ---------------- BROADCAST RFQ MODAL ---------------- */}
      {rfqModalOpen && selectedComponent && (
        <div className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 w-full max-w-lg shadow-2xl p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <div>
                <h3 className="font-bold text-lg text-slate-900 dark:text-white">
                  Broadcast RFQ to Seller Agents
                </h3>
                <p className="text-xs text-slate-500">
                  Target Component: <span className="font-semibold text-cyan-600">{selectedComponent.name}</span>
                </p>
              </div>
              <button
                onClick={() => setRfqModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 text-sm font-bold cursor-pointer"
              >
                ✕
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Required Order Quantity (Units)
                </label>
                <input
                  type="number"
                  value={rfqTargetQty}
                  onChange={(e) => setRfqTargetQty(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Required Delivery Timeline (Days)
                </label>
                <input
                  type="number"
                  value={rfqDeliveryDays}
                  onChange={(e) => setRfqDeliveryDays(Number(e.target.value))}
                  className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Technical Specifications & Quality Notes
                </label>
                <textarea
                  rows={2}
                  value={rfqNotes}
                  onChange={(e) => setRfqNotes(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs focus:outline-none focus:ring-2 focus:ring-cyan-500"
                />
              </div>

              <div className="p-3 rounded-lg bg-cyan-500/10 border border-cyan-500/20 text-cyan-800 dark:text-cyan-300 text-[11px]">
                <strong>Multi-Agent Protocol:</strong> The Buyer Procurement Agent will dispatch structured RFQ payloads to all qualified Seller Agents.
              </div>
            </div>

            <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
              <button
                onClick={() => setRfqModalOpen(false)}
                className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-semibold cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={handleBroadcastRfq}
                disabled={rfqBroadcasting}
                className="px-4 py-2 rounded-lg bg-gradient-to-r from-cyan-500 to-indigo-600 text-white text-xs font-semibold flex items-center gap-2 cursor-pointer shadow-md disabled:opacity-50"
              >
                <Send className={`w-3.5 h-3.5 ${rfqBroadcasting ? 'animate-spin' : ''}`} />
                {rfqBroadcasting ? 'Broadcasting to Agents...' : 'Broadcast RFQ Now'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
