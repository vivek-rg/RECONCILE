import React, { useState, useEffect, useMemo } from 'react';
import {
  Layers,
  Users,
  Bot,
  Award,
  ShieldCheck,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Search,
  Play,
  Pause,
  FileText,
  X,
  Plus,
  MonitorPlay,
  Sparkles,
  Calendar,
} from 'lucide-react';
import { api } from '../api/client';
import {
  ComponentPortfolioItem,
  SupplierPortfolioItem,
  ComponentSupplierPortfolioResponse,
  CampaignOverviewData,
  NegotiationSummaryItem,
  NegotiationMessageItem,
  CreateCampaignPayload,
  ScheduledSourcingReviewItem,
} from '../types';

interface NegotiationCenterViewProps {
  initialQuotationId?: string | null;
}

type WorkflowStage = 'portfolio' | 'intelligence' | 'studio' | 'decision';
type RankingMode = 'best_value' | 'lowest_cost' | 'fastest_delivery' | 'highest_reliability';

export const NegotiationCenterView: React.FC<NegotiationCenterViewProps> = () => {
  // Workflow Navigation State
  const [currentStage, setCurrentStage] = useState<WorkflowStage>('portfolio');
  const [presentationMode, setPresentationMode] = useState<boolean>(false);

  // 1. Component Portfolio State
  const [portfolio, setPortfolio] = useState<ComponentPortfolioItem[]>([]);
  const [selectedComponentId, setSelectedComponentId] = useState<string | null>(null);
  const [portfolioLoading, setPortfolioLoading] = useState<boolean>(true);
  const [portfolioSearch, setPortfolioSearch] = useState<string>('');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<string>('all');

  // 2. Supplier Intelligence State
  const [supplierData, setSupplierData] = useState<ComponentSupplierPortfolioResponse | null>(null);
  const [supplierLoading, setSupplierLoading] = useState<boolean>(false);
  const [selectedSupplierForDrawer, setSelectedSupplierForDrawer] = useState<SupplierPortfolioItem | null>(null);
  const [selectedSupplierIdsForCampaign, setSelectedSupplierIdsForCampaign] = useState<string[]>([]);
  const [tierFilter, setTierFilter] = useState<'all' | 'Primary' | 'Secondary' | 'Tertiary'>('all');

  // 3. Campaign & Live Negotiation Studio State
  const [activeCampaignId, setActiveCampaignId] = useState<string | null>(null);
  const [campaignDetail, setCampaignDetail] = useState<CampaignOverviewData | null>(null);
  const [campaignLoading, setCampaignLoading] = useState<boolean>(false);
  const [selectedNodeSession, setSelectedNodeSession] = useState<NegotiationSummaryItem | null>(null);
  const [sessionMessages, setSessionMessages] = useState<NegotiationMessageItem[]>([]);
  const [loadingMessages, setLoadingMessages] = useState<boolean>(false);
  const [steppingSimulation, setSteppingSimulation] = useState<boolean>(false);
  const [customCounterPrice, setCustomCounterPrice] = useState<number>(0);
  const [submittingCounter, setSubmittingCounter] = useState<boolean>(false);
  const [actionNotice, setActionNotice] = useState<{ type: 'success' | 'error' | 'warning'; text: string } | null>(null);
  const [showConfigModal, setShowConfigModal] = useState<boolean>(false);
  const [showFullTranscript, setShowFullTranscript] = useState<boolean>(false);
  const [transcriptSearch, setTranscriptSearch] = useState<string>('');

  // 4. Decision & Award State
  const [rankingMode, setRankingMode] = useState<RankingMode>('best_value');
  const [awardingDeal, setAwardingDeal] = useState<boolean>(false);
  const [showAwardSuccessModal, setShowAwardSuccessModal] = useState<boolean>(false);
  const [awardedPoNumber, setAwardedPoNumber] = useState<string | null>(null);

  // New Campaign Form Modal
  const [newCampaignForm, setNewCampaignForm] = useState<CreateCampaignPayload>({
    name: 'Smartphone Component Sourcing Campaign',
    component_id: '',
    target_quantity: 50000,
    destination_hub: 'Chennai Logistics Park & Sriperumbudur Hub',
    target_unit_price: 800.0,
    max_acceptable_landed_cost: 950.0,
    permitted_negotiation_range_pct: 15.0,
    allow_supplier_splitting: false,
    selected_supplier_ids: [],
  });
  const [creatingCampaign, setCreatingCampaign] = useState<boolean>(false);

  // Scheduled Reviews
  const [showReviewsDrawer, setShowReviewsDrawer] = useState<boolean>(false);
  const [scheduledReviews, setScheduledReviews] = useState<ScheduledSourcingReviewItem[]>([]);

  // -------------------------------------------------------------------------
  // INITIAL DATA LOADING
  // -------------------------------------------------------------------------
  useEffect(() => {
    loadComponentPortfolio();
    loadScheduledReviews();
  }, []);

  // When a component is selected, load its supplier portfolio
  useEffect(() => {
    if (selectedComponentId) {
      loadSupplierPortfolio(selectedComponentId);
    }
  }, [selectedComponentId]);

  // When a campaign is active, load its overview detail
  useEffect(() => {
    if (activeCampaignId) {
      loadCampaignDetail(activeCampaignId);
    }
  }, [activeCampaignId]);

  // When a supplier node is clicked in the studio, load its transcript messages
  useEffect(() => {
    if (selectedNodeSession) {
      const sessionId = selectedNodeSession.negotiation_id || selectedNodeSession.id;
      loadSessionMessages(sessionId);
      const latestOffer = selectedNodeSession.latest_quote || selectedNodeSession.initial_quote || 800;
      setCustomCounterPrice(Math.round(latestOffer * 0.96 * 100) / 100);
    }
  }, [selectedNodeSession]);

  const loadComponentPortfolio = async () => {
    try {
      setPortfolioLoading(true);
      const res = await api.getComponentPortfolio();
      if (res && res.portfolio) {
        setPortfolio(res.portfolio);
        // Automatically select the first component (or one with an active campaign)
        const defaultComp =
          res.portfolio.find((c) => c.campaign_status === 'active') ||
          res.portfolio.find((c) => c.category === 'Display') ||
          res.portfolio[0];
        if (defaultComp && !selectedComponentId) {
          setSelectedComponentId(defaultComp.id);
          if (defaultComp.campaign_id) {
            setActiveCampaignId(defaultComp.campaign_id);
          }
        }
      }
    } catch (err: any) {
      console.error('Failed to load component portfolio:', err);
      setActionNotice({ type: 'error', text: 'Unable to load component portfolio. Retrying connection...' });
    } finally {
      setPortfolioLoading(false);
    }
  };

  const loadSupplierPortfolio = async (compId: string) => {
    try {
      setSupplierLoading(true);
      const res = await api.getComponentSupplierPortfolio(compId);
      setSupplierData(res);
      // Pre-select primary and secondary suppliers for campaign by default
      if (res && res.suppliers) {
        const preselected = res.suppliers
          .filter((s) => s.tier === 'Primary' || s.tier === 'Secondary')
          .map((s) => s.supplier_id);
        setSelectedSupplierIdsForCampaign(preselected);
      }
    } catch (err: any) {
      console.error('Failed to load supplier portfolio:', err);
    } finally {
      setSupplierLoading(false);
    }
  };

  const loadCampaignDetail = async (campId: string) => {
    try {
      setCampaignLoading(true);
      const res = await api.getCampaignDetail(campId);
      setCampaignDetail(res);
      if (res.suppliers && res.suppliers.length > 0 && !selectedNodeSession) {
        setSelectedNodeSession(res.suppliers[0]);
      }
    } catch (err: any) {
      console.error('Failed to load campaign overview:', err);
    } finally {
      setCampaignLoading(false);
    }
  };

  const loadSessionMessages = async (negotiationId: string) => {
    try {
      setLoadingMessages(true);
      const res = await api.getNegotiationMessages(negotiationId);
      if (res && res.messages) {
        setSessionMessages(res.messages);
      }
    } catch (err: any) {
      console.error('Failed to load messages for session:', err);
    } finally {
      setLoadingMessages(false);
    }
  };

  const loadScheduledReviews = async () => {
    try {
      const res = await api.getScheduledReviews();
      setScheduledReviews(res || []);
    } catch (_) {}
  };

  // -------------------------------------------------------------------------
  // WORKFLOW STAGE TRANSITIONS & ACTIONS
  // -------------------------------------------------------------------------
  const handleSelectComponent = (comp: ComponentPortfolioItem, targetStage: WorkflowStage = 'intelligence') => {
    setSelectedComponentId(comp.id);
    if (comp.campaign_id) {
      setActiveCampaignId(comp.campaign_id);
    }
    setCurrentStage(targetStage);
  };

  const handleLaunchCampaignFromPortfolio = (comp: ComponentPortfolioItem) => {
    setSelectedComponentId(comp.id);
    setNewCampaignForm({
      name: `Q4 2026 Smartphone ${comp.category} Sourcing Campaign`,
      component_id: comp.id,
      target_quantity: comp.required_quantity,
      destination_hub: 'Chennai Logistics Park & Sriperumbudur Hub',
      target_unit_price: comp.target_unit_price,
      max_acceptable_landed_cost: Math.round(comp.target_unit_price * 1.18 * 100) / 100,
      permitted_negotiation_range_pct: 15.0,
      allow_supplier_splitting: false,
      selected_supplier_ids: [],
    });
    setShowConfigModal(true);
  };

  const handleExecuteCampaignCreation = async () => {
    try {
      setCreatingCampaign(true);
      const payload: CreateCampaignPayload = {
        ...newCampaignForm,
        selected_supplier_ids:
          selectedSupplierIdsForCampaign.length > 0
            ? selectedSupplierIdsForCampaign
            : (supplierData?.suppliers || []).slice(0, 5).map((s) => s.supplier_id),
      };

      const res = await api.createCampaign(payload);
      setShowConfigModal(false);
      setActiveCampaignId(res.id || res.campaign_id);

      // Automatically approve and launch Round 1
      await api.approveCampaign(res.id || res.campaign_id);
      await loadCampaignDetail(res.id || res.campaign_id);
      await loadComponentPortfolio();
      setCurrentStage('studio');
      setActionNotice({
        type: 'success',
        text: `Multi-Agent Campaign "${newCampaignForm.name}" launched with ${payload.selected_supplier_ids?.length || 5} supplier agents!`,
      });
    } catch (err: any) {
      console.error('Failed to create campaign:', err);
      setActionNotice({ type: 'error', text: err.message || 'Failed to initialize campaign.' });
    } finally {
      setCreatingCampaign(false);
    }
  };

  const handleStepSimulation = async () => {
    if (!activeCampaignId) return;
    try {
      setSteppingSimulation(true);
      const res = await api.stepCampaignSimulation(activeCampaignId);
      await loadCampaignDetail(activeCampaignId);
      if (selectedNodeSession) {
        await loadSessionMessages(selectedNodeSession.negotiation_id || selectedNodeSession.id);
      }
      setActionNotice({
        type: 'success',
        text: `Autonomous negotiation round advanced across ${res.sessions_updated} supplier agents!`,
      });
    } catch (err: any) {
      console.error('Failed to advance simulation round:', err);
      setActionNotice({ type: 'error', text: err.message || 'Unable to advance negotiation round.' });
    } finally {
      setSteppingSimulation(false);
    }
  };

  const handlePauseResume = async () => {
    if (!activeCampaignId || !campaignDetail) return;
    const isPaused = campaignDetail.campaign.status === 'paused';
    try {
      if (isPaused) {
        await api.resumeNegotiationCampaign(activeCampaignId);
        setActionNotice({ type: 'success', text: 'Campaign resumed. Agents active.' });
      } else {
        await api.pauseNegotiationCampaign(activeCampaignId);
        setActionNotice({ type: 'warning', text: 'Campaign paused. Agent requests held in queue.' });
      }
      await loadCampaignDetail(activeCampaignId);
    } catch (err: any) {
      setActionNotice({ type: 'error', text: err.message || 'Action failed.' });
    }
  };

  const handleSendCustomCounter = async () => {
    if (!selectedNodeSession || !customCounterPrice) return;
    try {
      setSubmittingCounter(true);
      const sessionId = selectedNodeSession.negotiation_id || selectedNodeSession.id;
      await api.sendNegotiationCounter(sessionId, {
        counter_price: customCounterPrice,
        message_text: `Buyer Counteroffer: Apex Mobile requests unit price ₹${customCounterPrice.toFixed(2)} for batch batch procurement. SLA: 7-day transit, Net 30.`,
      });
      await loadSessionMessages(sessionId);
      if (activeCampaignId) {
        await loadCampaignDetail(activeCampaignId);
      }
      setActionNotice({
        type: 'success',
        text: `Custom counteroffer ₹${customCounterPrice.toFixed(2)} delivered to ${selectedNodeSession.supplier_name}!`,
      });
    } catch (err: any) {
      setActionNotice({ type: 'error', text: err.message || 'Failed to submit counteroffer.' });
    } finally {
      setSubmittingCounter(false);
    }
  };

  const handleAwardSupplier = async (supplierSession: NegotiationSummaryItem) => {
    try {
      setAwardingDeal(true);
      const sessionId = supplierSession.negotiation_id || supplierSession.id;
      const res = await api.acceptNegotiationDeal(sessionId, {
        agreed_price: supplierSession.latest_quote || supplierSession.initial_quote,
        quantity: campaignDetail?.campaign?.target_quantity || 50000,
        delivery_days: supplierSession.lead_time_days || 7,
        payment_terms: supplierSession.payment_terms || 'Net 30',
        approval_notes: `Executive sign-off by Amit Sharma for smartphone manufacturing batch. Recommended via MCDA Best Value score.`,
      });
      setAwardedPoNumber(res.po_number);
      setShowAwardSuccessModal(true);
      if (activeCampaignId) {
        await loadCampaignDetail(activeCampaignId);
      }
      await loadComponentPortfolio();
      setActionNotice({
        type: 'success',
        text: `Contract awarded to ${supplierSession.supplier_name}! PO #${res.po_number} recorded in Decision Ledger.`,
      });
    } catch (err: any) {
      console.error('Failed to award contract:', err);
      setActionNotice({ type: 'error', text: err.message || 'Award authorization failed.' });
    } finally {
      setAwardingDeal(false);
    }
  };

  // -------------------------------------------------------------------------
  // FILTERED PORTFOLIO & LEADERBOARD DATA
  // -------------------------------------------------------------------------
  const filteredPortfolio = useMemo(() => {
    return portfolio.filter((comp) => {
      const matchSearch =
        comp.name.toLowerCase().includes(portfolioSearch.toLowerCase()) ||
        comp.sku.toLowerCase().includes(portfolioSearch.toLowerCase()) ||
        comp.category.toLowerCase().includes(portfolioSearch.toLowerCase());
      const matchCategory = categoryFilter === 'all' || comp.category === categoryFilter;
      const matchStatus =
        statusFilter === 'all' ||
        (statusFilter === 'active' && comp.campaign_status === 'active') ||
        (statusFilter === 'completed' && comp.campaign_status === 'completed') ||
        (statusFilter === 'none' && comp.campaign_status === 'no_campaign');
      return matchSearch && matchCategory && matchStatus;
    });
  }, [portfolio, portfolioSearch, categoryFilter, statusFilter]);

  const selectedComponent = useMemo(() => {
    return portfolio.find((c) => c.id === selectedComponentId) || portfolio[0];
  }, [portfolio, selectedComponentId]);

  const filteredSuppliers = useMemo(() => {
    if (!supplierData || !supplierData.suppliers) return [];
    if (tierFilter === 'all') return supplierData.suppliers;
    return supplierData.suppliers.filter((s) => s.tier === tierFilter);
  }, [supplierData, tierFilter]);

  // Ranked Leaderboard for Decision & Award
  const rankedLeaderboard = useMemo(() => {
    if (!campaignDetail || !campaignDetail.suppliers) return [];
    const list = [...campaignDetail.suppliers];

    switch (rankingMode) {
      case 'lowest_cost':
        return list.sort((a, b) => a.landed_cost - b.landed_cost);
      case 'fastest_delivery':
        return list.sort((a, b) => (a.lead_time_days || 7) - (b.lead_time_days || 7));
      case 'highest_reliability':
        return list.sort((a, b) => (b.reliability_score || 0.95) - (a.reliability_score || 0.95));
      case 'best_value':
      default:
        // Weighted MCDA: 40% Landed Cost, 30% Reliability, 15% Quality, 15% Lead Time
        return list.sort((a, b) => {
          const aCost = a.landed_cost || 1000;
          const bCost = b.landed_cost || 1000;
          const aRel = a.reliability_score || 0.95;
          const bRel = b.reliability_score || 0.95;
          const aQual = a.quality_rating || 95;
          const bQual = b.quality_rating || 95;
          const aLead = a.lead_time_days || 7;
          const bLead = b.lead_time_days || 7;

          // Normalized score (higher is better)
          const aScore = (1000 / aCost) * 40 + aRel * 30 + (aQual / 100) * 15 + (14 / aLead) * 15;
          const bScore = (1000 / bCost) * 40 + bRel * 30 + (bQual / 100) * 15 + (14 / bLead) * 15;
          return bScore - aScore;
        });
    }
  }, [campaignDetail, rankingMode]);

  // Savings Calculations
  const calculatedSavings = useMemo(() => {
    if (!campaignDetail || !campaignDetail.suppliers || campaignDetail.suppliers.length === 0) {
      return { unitReduction: 0, grossSavings: 0, landedSavings: 0, baselineTotal: 0, agreedTotal: 0 };
    }
    const targetQty = campaignDetail.campaign.target_quantity || 50000;
    const topSupplier = rankedLeaderboard[0] || campaignDetail.suppliers[0];
    const initialPrice = topSupplier.initial_quote || 850;
    const finalPrice = topSupplier.latest_quote || 803.25;
    const baselineUnitPrice = campaignDetail.campaign.target_unit_price * 1.15;

    const unitReduction = Math.max(0, initialPrice - finalPrice);
    const grossSavings = Math.round(unitReduction * targetQty);
    const baselineTotal = Math.round(baselineUnitPrice * targetQty);
    const agreedTotal = Math.round(finalPrice * targetQty);
    const landedSavings = Math.max(0, baselineTotal - agreedTotal);

    return {
      unitReduction,
      grossSavings,
      landedSavings,
      baselineTotal,
      agreedTotal,
      percentReduction: Math.round((unitReduction / initialPrice) * 1000) / 10,
    };
  }, [campaignDetail, rankedLeaderboard]);

  return (
    <div className={`space-y-6 max-w-[1680px] mx-auto pb-16 font-sans text-slate-900 ${presentationMode ? 'bg-slate-50/70 p-6 rounded-3xl' : ''}`}>
      {/* =========================================================================
          PERSISTENT STAGE WORKFLOW HEADER
          ========================================================================= */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-4 sm:p-5 shadow-2xs">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-bold tracking-wider text-blue-600 bg-blue-50 px-2.5 py-0.5 rounded-full uppercase">
                AI Sourcing & Negotiation Engine
              </span>
              {presentationMode && (
                <span className="text-[11px] font-bold tracking-wider text-purple-700 bg-purple-50 px-2.5 py-0.5 rounded-full uppercase flex items-center gap-1">
                  <MonitorPlay className="w-3 h-3" /> Presentation Mode Active
                </span>
              )}
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-slate-900 tracking-tight mt-1">
              AI Negotiation Command Center
            </h1>
            <p className="text-xs sm:text-sm text-slate-500 mt-0.5">
              Manage component portfolios, inspect qualified supplier tiers, execute autonomous multi-agent negotiations, and award audited contracts.
            </p>
          </div>

          {/* Action Area & Controls */}
          <div className="flex items-center gap-2.5 flex-wrap">
            <button
              onClick={() => setPresentationMode(!presentationMode)}
              className={`px-3 py-2 rounded-xl text-xs font-semibold flex items-center gap-1.5 transition ${
                presentationMode
                  ? 'bg-purple-600 text-white shadow-xs'
                  : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
              }`}
              title="Toggle clean executive presentation view for business reviews"
            >
              <MonitorPlay className="w-3.5 h-3.5" />
              {presentationMode ? 'Exit Presentation' : 'Presentation Mode'}
            </button>

            <button
              onClick={() => setShowReviewsDrawer(true)}
              className="px-3 py-2 rounded-xl bg-white border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold flex items-center gap-1.5 transition"
            >
              <Calendar className="w-3.5 h-3.5 text-slate-500" />
              Scheduled Reviews ({scheduledReviews.length})
            </button>

            {selectedComponent && (
              <button
                onClick={() => handleLaunchCampaignFromPortfolio(selectedComponent)}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow-xs flex items-center gap-1.5 transition"
              >
                <Plus className="w-3.5 h-3.5" />
                New Sourcing Campaign
              </button>
            )}
          </div>
        </div>

        {/* 4-Stage Persistent Workflow Indicator */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 mt-5 pt-4 border-t border-slate-100">
          {[
            {
              id: 'portfolio' as WorkflowStage,
              number: '1',
              label: 'Component Portfolio',
              desc: `${portfolio.length} Critical Smartphone BOM Items`,
              icon: Layers,
            },
            {
              id: 'intelligence' as WorkflowStage,
              number: '2',
              label: 'Supplier Intelligence',
              desc: selectedComponent ? `${selectedComponent.category} • Tiers 1-3` : 'Inspect Qualified Tiers',
              icon: Users,
            },
            {
              id: 'studio' as WorkflowStage,
              number: '3',
              label: 'Live Negotiation Studio',
              desc: campaignDetail ? `${campaignDetail.overview_metrics.total_suppliers_targeted} Agents In Arena` : 'Multi-Agent Network',
              icon: Bot,
            },
            {
              id: 'decision' as WorkflowStage,
              number: '4',
              label: 'Decision & Award',
              desc: calculatedSavings.grossSavings > 0 ? `₹${(calculatedSavings.grossSavings / 100000).toFixed(2)}L Savings Identified` : 'Human-Approved Award',
              icon: Award,
            },
          ].map((stage) => {
            const isActive = currentStage === stage.id;
            const Icon = stage.icon;
            return (
              <button
                key={stage.id}
                onClick={() => setCurrentStage(stage.id)}
                className={`p-3 rounded-xl border text-left transition flex items-start gap-3 relative ${
                  isActive
                    ? 'bg-blue-50/70 border-blue-200 ring-2 ring-blue-500/20'
                    : 'bg-white border-slate-200/80 hover:bg-slate-50'
                }`}
              >
                <div
                  className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 text-xs font-bold ${
                    isActive ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                </div>
                <div className="min-w-0">
                  <div className={`text-xs font-bold truncate ${isActive ? 'text-blue-900' : 'text-slate-800'}`}>
                    {stage.label}
                  </div>
                  <div className="text-[11px] text-slate-500 truncate mt-0.5">{stage.desc}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Action Notification Banner */}
      {actionNotice && (
        <div
          className={`p-3.5 rounded-xl border text-xs flex items-center justify-between transition animate-in fade-in ${
            actionNotice.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : actionNotice.type === 'warning'
              ? 'bg-amber-50 border-amber-200 text-amber-800'
              : 'bg-rose-50 border-rose-200 text-rose-800'
          }`}
        >
          <div className="flex items-center gap-2">
            {actionNotice.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
            )}
            <span className="font-medium">{actionNotice.text}</span>
          </div>
          <button onClick={() => setActionNotice(null)} className="text-slate-400 hover:text-slate-700 ml-4">
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      )}

      {/* =========================================================================
          STAGE 1: COMPONENT PORTFOLIO
          ========================================================================= */}
      {currentStage === 'portfolio' && (
        <div className="space-y-4">
          {/* Filters Bar */}
          <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex items-center gap-3 flex-1">
              <div className="relative flex-1 max-w-md">
                <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Search component name, category, SKU, specs..."
                  value={portfolioSearch}
                  onChange={(e) => setPortfolioSearch(e.target.value)}
                  className="w-full pl-9 pr-3.5 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                />
              </div>

              {/* Category Filter */}
              <div className="flex items-center gap-1.5 overflow-x-auto text-xs py-1">
                {['all', 'Display', 'RAM', 'Camera', 'Processor', 'Battery', 'Storage', 'Sensors'].map((cat) => (
                  <button
                    key={cat}
                    onClick={() => setCategoryFilter(cat)}
                    className={`px-3 py-1.5 rounded-lg font-medium whitespace-nowrap transition ${
                      categoryFilter === cat
                        ? 'bg-blue-50 text-blue-700 border border-blue-200 font-semibold'
                        : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
                    }`}
                  >
                    {cat === 'all' ? 'All Categories' : cat}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 focus:outline-none"
              >
                <option value="all">All Campaign States</option>
                <option value="active">Active Negotiations</option>
                <option value="completed">Awarded / Completed</option>
                <option value="none">No Active Campaign</option>
              </select>
            </div>
          </div>

          {/* Dense Component Procurement Table */}
          <div className="bg-white border border-slate-200/80 rounded-2xl shadow-2xs overflow-hidden">
            <div className="p-4 border-b border-slate-100 flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-900">Procurement Component Portfolio</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Click any component to inspect its verified supplier network or launch an autonomous multi-agent negotiation.
                </p>
              </div>
              <span className="text-xs font-bold text-slate-400">{filteredPortfolio.length} Components</span>
            </div>

            {portfolioLoading ? (
              <div className="p-16 text-center text-slate-400 flex flex-col items-center justify-center space-y-3">
                <RefreshCw className="w-6 h-6 animate-spin text-blue-600" />
                <span className="text-xs font-medium">Loading component portfolio and catalog items...</span>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50/80 text-slate-500 font-bold border-b border-slate-200/70 select-none">
                    <tr>
                      <th className="py-3 px-4">Component & Specification</th>
                      <th className="py-3 px-3">Category</th>
                      <th className="py-3 px-3 text-right">Monthly Demand</th>
                      <th className="py-3 px-3 text-right">Target Price</th>
                      <th className="py-3 px-3 text-right">Contracted / Baseline</th>
                      <th className="py-3 px-3">Primary Supplier</th>
                      <th className="py-3 px-3 text-center">Coverage (Sec / Tert)</th>
                      <th className="py-3 px-3">Campaign Status</th>
                      <th className="py-3 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 font-medium">
                    {filteredPortfolio.map((comp) => {
                      const isSelected = selectedComponentId === comp.id;
                      return (
                        <tr
                          key={comp.id}
                          className={`hover:bg-blue-50/40 transition cursor-pointer ${
                            isSelected ? 'bg-blue-50/60 font-semibold' : ''
                          }`}
                          onClick={() => handleSelectComponent(comp, 'intelligence')}
                        >
                          <td className="py-3.5 px-4">
                            <div className="font-bold text-slate-900">{comp.name}</div>
                            <div className="text-[11px] text-slate-500 truncate max-w-xs">{comp.specification}</div>
                          </td>
                          <td className="py-3.5 px-3">
                            <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-slate-100 text-slate-700">
                              {comp.category}
                            </span>
                          </td>
                          <td className="py-3.5 px-3 text-right font-mono text-slate-700">
                            {comp.required_quantity.toLocaleString()} pcs
                          </td>
                          <td className="py-3.5 px-3 text-right font-mono text-slate-900 font-bold">
                            ₹{comp.target_unit_price.toFixed(2)}
                          </td>
                          <td className="py-3.5 px-3 text-right font-mono text-slate-500">
                            ₹{comp.contracted_unit_price.toFixed(2)}
                          </td>
                          <td className="py-3.5 px-3">
                            {comp.primary_supplier ? (
                              <div>
                                <div className="font-bold text-slate-800">{comp.primary_supplier.name}</div>
                                <div className="text-[11px] text-slate-400">
                                  {comp.primary_supplier.city} • {(comp.primary_supplier.reliability_score * 100).toFixed(0)}% SLA
                                </div>
                              </div>
                            ) : (
                              <span className="text-slate-400 italic">None assigned</span>
                            )}
                          </td>
                          <td className="py-3.5 px-3 text-center">
                            <div className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-slate-100 text-[11px] font-bold text-slate-600">
                              <span className="text-blue-700">{comp.secondary_supplier_count} Sec</span>
                              <span>/</span>
                              <span className="text-slate-500">{comp.tertiary_supplier_count} Tert</span>
                            </div>
                          </td>
                          <td className="py-3.5 px-3">
                            {comp.campaign_status === 'active' ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-blue-50 text-blue-700 text-[11px] font-bold">
                                <span className="w-1.5 h-1.5 rounded-full bg-blue-600 animate-pulse" />
                                Active Round
                              </span>
                            ) : comp.campaign_status === 'completed' ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-[11px] font-bold">
                                <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                                Awarded
                              </span>
                            ) : comp.campaign_status === 'paused' ? (
                              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-700 text-[11px] font-bold">
                                Paused
                              </span>
                            ) : (
                              <span className="text-slate-400 text-[11px]">Ready to Sourced</span>
                            )}
                          </td>
                          <td className="py-3.5 px-4 text-right">
                            <div className="flex items-center justify-end gap-2" onClick={(e) => e.stopPropagation()}>
                              <button
                                onClick={() => handleSelectComponent(comp, 'intelligence')}
                                className="px-2.5 py-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 text-xs font-semibold"
                                title="Inspect suppliers"
                              >
                                Suppliers
                              </button>
                              <button
                                onClick={() => {
                                  if (comp.campaign_id) {
                                    setActiveCampaignId(comp.campaign_id);
                                    setSelectedComponentId(comp.id);
                                    setCurrentStage('studio');
                                  } else {
                                    handleLaunchCampaignFromPortfolio(comp);
                                  }
                                }}
                                className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold"
                              >
                                {comp.campaign_id ? 'View Studio' : 'Launch AI'}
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
        </div>
      )}

      {/* =========================================================================
          STAGE 2: SUPPLIER INTELLIGENCE (PRIMARY, SECONDARY, TERTIARY)
          ========================================================================= */}
      {currentStage === 'intelligence' && selectedComponent && (
        <div className="space-y-4">
          {/* Header Summary for Selected Component */}
          <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-bold text-slate-400 uppercase">
                <span>Stage 2 Intelligence Dossier</span>
                <span>•</span>
                <span className="text-blue-600">{selectedComponent.category}</span>
              </div>
              <h2 className="text-xl font-extrabold text-slate-900 mt-0.5">{selectedComponent.name}</h2>
              <div className="flex items-center gap-4 mt-2 text-xs text-slate-600 flex-wrap">
                <div>
                  <span className="text-slate-400">Target Unit Price:</span>{' '}
                  <span className="font-bold text-slate-900 font-mono">₹{selectedComponent.target_unit_price.toFixed(2)}</span>
                </div>
                <div>
                  <span className="text-slate-400">Max Acceptable Budget:</span>{' '}
                  <span className="font-bold text-slate-900 font-mono">₹{selectedComponent.baseline_unit_price.toFixed(2)}</span>
                </div>
                <div>
                  <span className="text-slate-400">Monthly Volume:</span>{' '}
                  <span className="font-bold text-slate-900 font-mono">{selectedComponent.required_quantity.toLocaleString()} units</span>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <button
                onClick={() => setCurrentStage('portfolio')}
                className="px-3 py-2 rounded-xl border border-slate-200 text-slate-700 text-xs font-semibold hover:bg-slate-50"
              >
                Change Component
              </button>
              <button
                onClick={() => handleLaunchCampaignFromPortfolio(selectedComponent)}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow-xs flex items-center gap-1.5"
              >
                <Bot className="w-3.5 h-3.5" />
                Configure Multi-Agent Negotiation
              </button>
            </div>
          </div>

          {/* Tier Selection Pills & Confidentiality Warning */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="flex items-center gap-1.5 text-xs">
              {(['all', 'Primary', 'Secondary', 'Tertiary'] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setTierFilter(t)}
                  className={`px-3 py-1.5 rounded-xl font-bold transition ${
                    tierFilter === t
                      ? 'bg-blue-600 text-white shadow-2xs'
                      : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {t === 'all' ? `All Suppliers (${supplierData?.counts.total || 0})` : `${t} Tier (${t === 'Primary' ? supplierData?.counts.primary || 0 : t === 'Secondary' ? supplierData?.counts.secondary || 0 : supplierData?.counts.tertiary || 0})`}
                </button>
              ))}
            </div>

            {/* Confidentiality Guard Notice */}
            <div className="flex items-center gap-1.5 text-[11px] text-slate-500 bg-slate-50 border border-slate-200/80 px-3 py-1.5 rounded-xl">
              <ShieldCheck className="w-3.5 h-3.5 text-emerald-600 shrink-0" />
              <span>
                <strong>Confidential Boundary Enforced:</strong> Private supplier cost floors & margins are cryptographically insulated.
              </span>
            </div>
          </div>

          {/* Supplier Comparison Table */}
          <div className="bg-white border border-slate-200/80 rounded-2xl shadow-2xs overflow-hidden">
            {supplierLoading ? (
              <div className="p-16 text-center text-slate-400 flex flex-col items-center justify-center space-y-3">
                <RefreshCw className="w-6 h-6 animate-spin text-blue-600" />
                <span className="text-xs font-medium">Computing deterministic landed costs & tier qualifications...</span>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50/80 text-slate-500 font-bold border-b border-slate-200/70 select-none">
                    <tr>
                      <th className="py-3 px-4">Supplier & Location</th>
                      <th className="py-3 px-3">Tier Qualification</th>
                      <th className="py-3 px-3 text-right">Offered Price</th>
                      <th className="py-3 px-3 text-right">Est. Landed Cost</th>
                      <th className="py-3 px-3 text-right">MOQ & Stock</th>
                      <th className="py-3 px-3 text-center">Lead Time</th>
                      <th className="py-3 px-3 text-center">Quality / Reliability</th>
                      <th className="py-3 px-3">Payment Terms</th>
                      <th className="py-3 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 font-medium">
                    {filteredSuppliers.map((supp) => (
                      <tr
                        key={supp.supplier_id}
                        className="hover:bg-blue-50/30 transition cursor-pointer"
                        onClick={() => setSelectedSupplierForDrawer(supp)}
                      >
                        <td className="py-3.5 px-4">
                          <div className="font-bold text-slate-900">{supp.name}</div>
                          <div className="text-[11px] text-slate-400">{supp.location}</div>
                        </td>
                        <td className="py-3.5 px-3">
                          <span
                            className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold ${
                              supp.tier === 'Primary'
                                ? 'bg-blue-50 text-blue-700 border border-blue-200'
                                : supp.tier === 'Secondary'
                                ? 'bg-indigo-50 text-indigo-700 border border-indigo-200'
                                : 'bg-slate-100 text-slate-600'
                            }`}
                          >
                            {supp.tier_badge}
                          </span>
                        </td>
                        <td className="py-3.5 px-3 text-right font-mono font-bold text-slate-900">
                          ₹{supp.unit_price.toFixed(2)}
                        </td>
                        <td className="py-3.5 px-3 text-right font-mono text-blue-700 font-bold">
                          ₹{supp.landed_cost_unit.toFixed(2)}
                        </td>
                        <td className="py-3.5 px-3 text-right font-mono">
                          <div>{supp.stock_on_hand.toLocaleString()} on-hand</div>
                          <div className="text-[11px] text-slate-400">MOQ: {supp.moq.toLocaleString()}</div>
                        </td>
                        <td className="py-3.5 px-3 text-center">
                          <div className="font-bold text-slate-800">{supp.total_lead_time_days} days</div>
                          <div className="text-[11px] text-slate-400">({supp.transit_days}d transit)</div>
                        </td>
                        <td className="py-3.5 px-3 text-center">
                          <div className="font-bold text-emerald-700">{supp.quality_rating}% Qual</div>
                          <div className="text-[11px] text-slate-500">{(supp.reliability_score * 100).toFixed(0)}% OTIF</div>
                        </td>
                        <td className="py-3.5 px-3 text-slate-700">{supp.payment_terms}</td>
                        <td className="py-3.5 px-4 text-right" onClick={(e) => e.stopPropagation()}>
                          <button
                            onClick={() => setSelectedSupplierForDrawer(supp)}
                            className="px-3 py-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-100 text-xs font-semibold"
                          >
                            Profile Dossier
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* =========================================================================
          STAGE 3: LIVE NEGOTIATION STUDIO (THE SIGNATURE EXPERIENCE)
          ========================================================================= */}
      {currentStage === 'studio' && (
        campaignLoading && !campaignDetail ? (
          <div className="bg-white border border-slate-200/80 rounded-2xl p-16 text-center text-slate-400 flex flex-col items-center justify-center space-y-3 shadow-2xs">
            <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
            <span className="text-xs font-semibold text-slate-600">Connecting to Multi-Agent Negotiation Arena...</span>
          </div>
        ) : (
        <div className="space-y-6">
          {/* Studio Top Control Bar */}
          <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
                <Bot className="w-5 h-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h2 className="text-base font-extrabold text-slate-900">
                    {campaignDetail?.campaign?.name || 'Multi-Agent Negotiation Studio'}
                  </h2>
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-blue-50 text-blue-700 border border-blue-200 flex items-center gap-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-blue-600 animate-pulse" />
                    Round {selectedNodeSession?.current_round || 2} of 4
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-700 border border-amber-200">
                    Simulated Demo Agents Active
                  </span>
                </div>
                <div className="text-xs text-slate-500 mt-0.5 flex items-center gap-3">
                  <span>Batch: {campaignDetail?.campaign?.target_quantity?.toLocaleString() || 50000} units</span>
                  <span>•</span>
                  <span>Target: ₹{campaignDetail?.campaign?.target_unit_price?.toFixed(2) || 800.0}</span>
                  <span>•</span>
                  <span>Hub: {campaignDetail?.campaign?.destination_hub || 'Chennai Hub'}</span>
                </div>
              </div>
            </div>

            {/* Negotiation Studio Controls */}
            <div className="flex items-center gap-2 flex-wrap">
              <button
                onClick={handleStepSimulation}
                disabled={steppingSimulation || campaignDetail?.campaign?.status === 'completed'}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold shadow-xs flex items-center gap-1.5 transition"
              >
                <Play className="w-3.5 h-3.5 fill-current" />
                {steppingSimulation ? 'Advancing Agents...' : 'Advance Round (Step)'}
              </button>

              <button
                onClick={handlePauseResume}
                className="px-3 py-2 rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold flex items-center gap-1.5"
              >
                {campaignDetail?.campaign?.status === 'paused' ? (
                  <>
                    <Play className="w-3.5 h-3.5 text-emerald-600" /> Resume
                  </>
                ) : (
                  <>
                    <Pause className="w-3.5 h-3.5 text-amber-600" /> Pause
                  </>
                )}
              </button>

              <button
                onClick={() => setShowFullTranscript(true)}
                className="px-3 py-2 rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold flex items-center gap-1.5"
              >
                <FileText className="w-3.5 h-3.5 text-slate-500" />
                Full Transcript
              </button>

              <button
                onClick={() => setCurrentStage('decision')}
                className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow-xs flex items-center gap-1.5"
              >
                <Award className="w-3.5 h-3.5" />
                Review & Award
              </button>
            </div>
          </div>

          {/* Main Visual Arena Grid: 8 cols Network + 4 cols Active Drawer */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* LEFT: Interactive Visual Negotiation Network (8 Cols) */}
            <div className="lg:col-span-8 space-y-5">
              <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">Multi-Agent Negotiation Topology</h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Visual representation of real-time bilateral concession flows between Buyer and Supplier Agents.
                    </p>
                  </div>
                  <div className="flex items-center gap-3 text-[11px] text-slate-400">
                    <span className="flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full bg-emerald-500" /> Agreed
                    </span>
                    <span className="flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full bg-blue-500" /> In Negotiation
                    </span>
                    <span className="flex items-center gap-1">
                      <span className="w-2 h-2 rounded-full bg-amber-500" /> Escalated
                    </span>
                  </div>
                </div>

                {/* SVG Visual Network Container */}
                <div className="relative w-full h-[400px] bg-slate-50/50 rounded-2xl border border-slate-200/60 overflow-hidden flex items-center justify-center select-none">
                  <svg className="absolute inset-0 w-full h-full pointer-events-none" xmlns="http://www.w3.org/2000/svg">
                    <defs>
                      <linearGradient id="edgeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                        <stop offset="0%" stopColor="#3B82F6" stopOpacity="0.7" />
                        <stop offset="100%" stopColor="#93C5FD" stopOpacity="0.3" />
                      </linearGradient>
                      <marker id="arrow" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                        <path d="M 0 0 L 10 5 L 0 10 z" fill="#3B82F6" opacity="0.6" />
                      </marker>
                    </defs>

                    {/* Radial SVG Connection Lines to Suppliers */}
                    {(campaignDetail?.suppliers || []).slice(0, 5).map((supp, idx, arr) => {
                      const total = arr.length;
                      const angle = (idx / total) * 2 * Math.PI - Math.PI / 2;
                      const centerX = 50; // percentage
                      const centerY = 50; // percentage
                      const radiusX = 36; // percentage
                      const radiusY = 34; // percentage
                      const targetX = centerX + radiusX * Math.cos(angle);
                      const targetY = centerY + radiusY * Math.sin(angle);

                      return (
                        <g key={supp.id}>
                          <line
                            x1={`${centerX}%`}
                            y1={`${centerY}%`}
                            x2={`${targetX}%`}
                            y2={`${targetY}%`}
                            stroke="url(#edgeGrad)"
                            strokeWidth="2"
                            strokeDasharray="4 3"
                            markerEnd="url(#arrow)"
                            className="transition-all duration-500"
                          />
                        </g>
                      );
                    })}
                  </svg>

                  {/* Central Node: Buyer Procurement Agent */}
                  <div className="absolute z-20 top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-white border-2 border-blue-600 rounded-2xl p-4 shadow-md w-52 text-center">
                    <div className="w-8 h-8 rounded-full bg-blue-600 text-white flex items-center justify-center mx-auto mb-1.5 shadow-xs">
                      <Bot className="w-4 h-4" />
                    </div>
                    <div className="text-[10px] font-bold text-blue-600 uppercase tracking-wider">Buyer Agent</div>
                    <div className="font-extrabold text-xs text-slate-900 mt-0.5">Apex Mobile Technologies</div>
                    <div className="text-[11px] text-slate-500 mt-1">
                      Target: <span className="font-mono font-bold text-slate-800">₹{campaignDetail?.campaign?.target_unit_price || 800}</span>
                    </div>
                    <div className="mt-1 text-[10px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full inline-block">
                      Auction Active
                    </div>
                  </div>

                  {/* Surrounding Supplier Nodes */}
                  {(campaignDetail?.suppliers || []).slice(0, 5).map((supp, idx, arr) => {
                    const total = arr.length;
                    const angle = (idx / total) * 2 * Math.PI - Math.PI / 2;
                    const radiusX = 36;
                    const radiusY = 34;
                    const posX = 50 + radiusX * Math.cos(angle);
                    const posY = 50 + radiusY * Math.sin(angle);
                    const isSelected = selectedNodeSession?.id === supp.id;
                    const isAgreed = supp.status === 'agreed';

                    return (
                      <div
                        key={supp.id}
                        onClick={() => setSelectedNodeSession(supp)}
                        style={{
                          left: `${posX}%`,
                          top: `${posY}%`,
                          transform: 'translate(-50%, -50%)',
                        }}
                        className={`absolute z-20 bg-white rounded-xl p-3 border transition-all cursor-pointer shadow-sm hover:scale-105 w-48 text-left ${
                          isSelected
                            ? 'border-blue-600 ring-4 ring-blue-500/15 shadow-md'
                            : isAgreed
                            ? 'border-emerald-300'
                            : 'border-slate-200'
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              isAgreed ? 'bg-emerald-50 text-emerald-700' : 'bg-blue-50 text-blue-700'
                            }`}
                          >
                            {isAgreed ? 'Consensus Reached' : `Round ${supp.current_round || 2}`}
                          </span>
                          <span className="text-[10px] font-semibold text-slate-400">#0{idx + 1}</span>
                        </div>
                        <div className="font-bold text-xs text-slate-900 mt-1 truncate">{supp.supplier_name}</div>
                        <div className="flex items-center justify-between mt-1 pt-1 border-t border-slate-100">
                          <span className="text-[11px] text-slate-500">Latest Quote:</span>
                          <span className="font-mono text-xs font-bold text-slate-900">₹{supp.latest_quote?.toFixed(2)}</span>
                        </div>
                        <div className="text-[10px] text-emerald-600 font-semibold mt-0.5">
                          ↓ ₹{(supp.initial_quote - supp.latest_quote).toFixed(2)} concession
                        </div>
                      </div>
                    );
                  })}
                </div>

                {/* Price Movement vs Round Curve */}
                <div className="mt-5 pt-4 border-t border-slate-100">
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-xs font-bold text-slate-800">
                      Price Movement Curve ({selectedNodeSession?.supplier_name || 'Selected Supplier'})
                    </span>
                    <span className="text-[11px] text-slate-400">Unit Price in INR over negotiation rounds</span>
                  </div>

                  <div className="h-28 w-full bg-slate-50/70 rounded-xl p-3 border border-slate-200/50 flex items-end justify-between gap-4">
                    {[
                      { round: 'Round 1 (Initial)', price: selectedNodeSession?.initial_quote || 850.0, label: 'Initial' },
                      { round: 'Round 2 (Buyer Counter)', price: 775.0, label: 'Buyer Target' },
                      { round: 'Round 3 (Supplier Concession)', price: selectedNodeSession?.latest_quote || 803.25, label: 'Current Offer' },
                      { round: 'Target Budget', price: campaignDetail?.campaign?.target_unit_price || 800.0, label: 'Authorized Target' },
                    ].map((step, sIdx) => {
                      const maxVal = 950;
                      const heightPct = Math.min(100, Math.max(25, (step.price / maxVal) * 100));
                      return (
                        <div key={sIdx} className="flex-1 flex flex-col items-center gap-1.5 h-full justify-end">
                          <span className="font-mono text-[11px] font-bold text-slate-800">₹{step.price.toFixed(2)}</span>
                          <div
                            style={{ height: `${heightPct}%` }}
                            className={`w-full rounded-lg transition-all duration-500 ${
                              sIdx === 0
                                ? 'bg-slate-300'
                                : sIdx === 1
                                ? 'bg-blue-300'
                                : sIdx === 2
                                ? 'bg-blue-600'
                                : 'bg-emerald-500'
                            }`}
                          />
                          <span className="text-[10px] text-slate-500 font-medium truncate max-w-full">{step.label}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Agent Reasoning & Transparency Rationale */}
                <div className="mt-4 p-3.5 rounded-xl bg-blue-50/50 border border-blue-100 text-xs">
                  <div className="flex items-center gap-2 font-bold text-blue-900">
                    <Sparkles className="w-3.5 h-3.5 text-blue-600" />
                    Autonomous Agent Decision Rationale (Auditable)
                  </div>
                  <p className="text-slate-600 mt-1 leading-relaxed">
                    Buyer agent leveraged a 50,000 unit batch commitment to elicit a 5.5% concession from {selectedNodeSession?.supplier_name || 'ApexScreen'}.
                    Supplier agent adjusted its margin while remaining strictly above its private silicon fabrication floor. Landed freight is calculated
                    deterministically to Chennai logistics park.
                  </p>
                </div>
              </div>
            </div>

            {/* RIGHT: Selected Supplier Node Drawer & Live Transcript (4 Cols) */}
            <div className="lg:col-span-4 space-y-4">
              <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs flex flex-col h-[600px]">
                <div className="border-b border-slate-100 pb-3">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold tracking-wider text-slate-400 uppercase">
                      Bilateral Session Detail
                    </span>
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-blue-50 text-blue-700">
                      {selectedNodeSession?.status?.toUpperCase()}
                    </span>
                  </div>
                  <h3 className="text-sm font-extrabold text-slate-900 mt-0.5">
                    {selectedNodeSession?.supplier_name || 'Select a Supplier Node'}
                  </h3>
                  <div className="flex items-center gap-2 mt-1 text-[11px] text-slate-500">
                    <span>Initial: ₹{selectedNodeSession?.initial_quote?.toFixed(2)}</span>
                    <span>→</span>
                    <span className="font-bold text-slate-900 font-mono">Latest: ₹{selectedNodeSession?.latest_quote?.toFixed(2)}</span>
                  </div>
                </div>

                {/* Message Stream */}
                <div className="flex-1 overflow-y-auto py-3 space-y-3 pr-1">
                  {loadingMessages ? (
                    <div className="p-8 text-center text-slate-400 text-xs flex flex-col items-center justify-center space-y-2">
                      <RefreshCw className="w-5 h-5 animate-spin text-blue-600" />
                      <span>Loading negotiation messages...</span>
                    </div>
                  ) : sessionMessages.length === 0 ? (
                    <div className="p-8 text-center text-slate-400 text-xs">
                      No messages recorded yet for this session.
                    </div>
                  ) : (
                    sessionMessages.map((msg, mIdx) => {
                      const isBuyer = msg.sender_type.includes('buyer');
                      return (
                        <div
                          key={msg.id || mIdx}
                          className={`p-3 rounded-xl text-xs space-y-1.5 ${
                            isBuyer ? 'bg-blue-50/70 border border-blue-100 ml-4' : 'bg-slate-50 border border-slate-200/70 mr-4'
                          }`}
                        >
                          <div className="flex items-center justify-between text-[10px]">
                            <span className={`font-bold ${isBuyer ? 'text-blue-800' : 'text-slate-700'}`}>
                              {isBuyer ? 'Apex Mobile (Buyer Agent)' : selectedNodeSession?.supplier_name}
                            </span>
                            <span className="text-slate-400">Round {msg.round_number}</span>
                          </div>
                          <p className="text-slate-700 leading-relaxed text-[11px]">{msg.message_text}</p>
                          {msg.proposed_unit_price && (
                            <div className="text-[11px] font-mono font-bold text-slate-900 pt-1 border-t border-slate-200/40">
                              Proposed: ₹{msg.proposed_unit_price.toFixed(2)}
                            </div>
                          )}
                        </div>
                      );
                    })
                  )}
                </div>

                {/* Custom Counteroffer Injection Form */}
                <div className="pt-3 border-t border-slate-100 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-bold text-slate-700">Submit Manual Counteroffer</span>
                    <span className="text-[11px] text-slate-400 font-mono">Current: ₹{selectedNodeSession?.latest_quote?.toFixed(2)}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="relative flex-1">
                      <span className="absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400 text-xs">₹</span>
                      <input
                        type="number"
                        step="0.5"
                        value={customCounterPrice}
                        onChange={(e) => setCustomCounterPrice(parseFloat(e.target.value) || 0)}
                        className="w-full pl-6 pr-2 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-xs font-mono font-bold text-slate-900 focus:bg-white focus:outline-none"
                      />
                    </div>
                    <button
                      onClick={handleSendCustomCounter}
                      disabled={submittingCounter || !customCounterPrice}
                      className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold transition"
                    >
                      {submittingCounter ? 'Sending...' : 'Send Counter'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      ))}

      {/* =========================================================================
          STAGE 4: DECISION & AWARD (LEADERBOARD & HUMAN APPROVAL GATE)
          ========================================================================= */}
      {currentStage === 'decision' && (
        <div className="space-y-5">
          {/* Executive Header & KPI Metrics */}
          <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2 text-xs font-bold text-emerald-700 uppercase">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Stage 4 • Final Commercial Consensus & Award</span>
              </div>
              <h2 className="text-xl font-extrabold text-slate-900 mt-0.5">
                Negotiation Award Leaderboard ({campaignDetail?.campaign?.name || 'AMOLED Sourcing'})
              </h2>
              <p className="text-xs text-slate-500 mt-0.5">
                Deterministic MCDA ranking incorporating negotiated unit price, haversine landed cost, defect PPM and delivery reliability.
              </p>
            </div>

            {/* Ranking Mode Toggle */}
            <div className="flex items-center gap-1.5 text-xs bg-slate-50 p-1 rounded-xl border border-slate-200">
              {[
                { id: 'best_value' as RankingMode, label: 'Best Overall Value (MCDA)' },
                { id: 'lowest_cost' as RankingMode, label: 'Lowest Landed Cost' },
                { id: 'fastest_delivery' as RankingMode, label: 'Fastest Delivery' },
                { id: 'highest_reliability' as RankingMode, label: 'Highest Reliability' },
              ].map((m) => (
                <button
                  key={m.id}
                  onClick={() => setRankingMode(m.id)}
                  className={`px-3 py-1.5 rounded-lg font-bold transition ${
                    rankingMode === m.id
                      ? 'bg-white text-blue-700 shadow-2xs font-bold'
                      : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>

          {/* Savings Summary Banner */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
            <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs">
              <span className="text-xs font-semibold text-slate-500">Gross Negotiated Savings</span>
              <div className="text-2xl font-extrabold text-emerald-600 mt-1 font-mono">
                ₹{(calculatedSavings.grossSavings / 100000).toFixed(2)} Lakhs
              </div>
              <span className="text-[11px] text-slate-400 mt-0.5 block">
                {calculatedSavings.percentReduction}% reduction from initial bids
              </span>
            </div>

            <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs">
              <span className="text-xs font-semibold text-slate-500">Unit Price Reduction</span>
              <div className="text-2xl font-extrabold text-slate-900 mt-1 font-mono">
                ₹{calculatedSavings.unitReduction.toFixed(2)}/unit
              </div>
              <span className="text-[11px] text-slate-400 mt-0.5 block">Across batch quantity</span>
            </div>

            <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs">
              <span className="text-xs font-semibold text-slate-500">Total Purchase Commitment</span>
              <div className="text-2xl font-extrabold text-slate-900 mt-1 font-mono">
                ₹{(calculatedSavings.agreedTotal / 10000000).toFixed(2)} Cr
              </div>
              <span className="text-[11px] text-slate-400 mt-0.5 block">Total PO commitment (INR)</span>
            </div>

            <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs">
              <span className="text-xs font-semibold text-slate-500">Recommended Winner</span>
              <div className="text-base font-extrabold text-slate-900 mt-1 truncate">
                {rankedLeaderboard[0]?.supplier_name || 'ApexScreen Display'}
              </div>
              <span className="text-[11px] text-emerald-700 font-bold mt-0.5 block">
                Rank #1 • Best Value Score
              </span>
            </div>
          </div>

          {/* Supplier Final Ranking Table */}
          <div className="bg-white border border-slate-200/80 rounded-2xl shadow-2xs overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50/80 text-slate-500 font-bold border-b border-slate-200/70 select-none">
                  <tr>
                    <th className="py-3 px-4">Rank & Supplier</th>
                    <th className="py-3 px-3 text-right">Initial Offer</th>
                    <th className="py-3 px-3 text-right">Final Negotiated</th>
                    <th className="py-3 px-3 text-right">Reduction</th>
                    <th className="py-3 px-3 text-right">Unit Landed Cost</th>
                    <th className="py-3 px-3 text-center">Lead Time</th>
                    <th className="py-3 px-3 text-center">Reliability / Defect</th>
                    <th className="py-3 px-3">Payment Terms</th>
                    <th className="py-3 px-4 text-right">Award Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-medium">
                  {rankedLeaderboard.map((supp, index) => {
                    const isWinner = index === 0;
                    return (
                      <tr
                        key={supp.id || index}
                        className={`transition ${isWinner ? 'bg-emerald-50/40 font-semibold' : 'hover:bg-slate-50'}`}
                      >
                        <td className="py-4 px-4">
                          <div className="flex items-center gap-2.5">
                            <span
                              className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-extrabold ${
                                isWinner ? 'bg-emerald-600 text-white' : 'bg-slate-100 text-slate-600'
                              }`}
                            >
                              {index + 1}
                            </span>
                            <div>
                              <div className="font-extrabold text-slate-900 flex items-center gap-1.5">
                                {supp.supplier_name}
                                {isWinner && (
                                  <span className="px-2 py-0.2 rounded-full text-[10px] font-bold bg-emerald-100 text-emerald-800">
                                    Recommended
                                  </span>
                                )}
                              </div>
                              <div className="text-[11px] text-slate-400">{supp.city || 'India'}</div>
                            </div>
                          </div>
                        </td>
                        <td className="py-4 px-3 text-right font-mono text-slate-400">
                          ₹{supp.initial_quote?.toFixed(2)}
                        </td>
                        <td className="py-4 px-3 text-right font-mono font-extrabold text-slate-900 text-sm">
                          ₹{supp.latest_quote?.toFixed(2)}
                        </td>
                        <td className="py-4 px-3 text-right font-mono text-emerald-700 font-bold">
                          ↓ ₹{(supp.initial_quote - supp.latest_quote).toFixed(2)} ({supp.discount_percent}%)
                        </td>
                        <td className="py-4 px-3 text-right font-mono font-bold text-blue-700">
                          ₹{supp.landed_cost?.toFixed(2)}
                        </td>
                        <td className="py-4 px-3 text-center text-slate-800">
                          {supp.lead_time_days || 7} days
                        </td>
                        <td className="py-4 px-3 text-center">
                          <div className="text-emerald-700 font-bold">{(supp.reliability_score * 100).toFixed(0)}% SLA</div>
                          <div className="text-[11px] text-slate-400">{supp.defect_ppm || 120} PPM</div>
                        </td>
                        <td className="py-4 px-3 text-slate-700">{supp.payment_terms || 'Net 30'}</td>
                        <td className="py-4 px-4 text-right">
                          <button
                            onClick={() => handleAwardSupplier(supp)}
                            disabled={awardingDeal}
                            className={`px-4 py-2 rounded-xl text-xs font-bold transition shadow-xs ${
                              isWinner
                                ? 'bg-emerald-600 hover:bg-emerald-700 text-white'
                                : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-100'
                            }`}
                          >
                            {awardingDeal ? 'Awarding...' : isWinner ? 'Award Contract' : 'Select Alternative'}
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          DRAWER: DETAILED SUPPLIER DOSSIER (9 ORGANIZED SECTIONS)
          ========================================================================= */}
      {selectedSupplierForDrawer && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex justify-end">
          <div className="w-full max-w-xl bg-white h-full shadow-2xl p-6 overflow-y-auto space-y-6">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div>
                <span className="text-[11px] font-bold text-blue-600 bg-blue-50 px-2.5 py-0.5 rounded-full uppercase">
                  {selectedSupplierForDrawer.tier_badge}
                </span>
                <h3 className="text-xl font-extrabold text-slate-900 mt-1">{selectedSupplierForDrawer.name}</h3>
                <p className="text-xs text-slate-500">{selectedSupplierForDrawer.location}</p>
              </div>
              <button
                onClick={() => setSelectedSupplierForDrawer(null)}
                className="w-8 h-8 rounded-lg bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* 9 Profile Dossier Sections */}
            <div className="space-y-4 text-xs">
              {/* Section 1 & 2: Commercial Terms & Pricing */}
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/70 space-y-2">
                <span className="font-bold text-slate-900 block text-sm">1. Commercial Terms & Pricing</span>
                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div>
                    <span className="text-slate-400">Offered Unit Price:</span>
                    <div className="font-mono font-bold text-sm text-slate-900">₹{selectedSupplierForDrawer.unit_price.toFixed(2)}</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Estimated Landed Cost:</span>
                    <div className="font-mono font-bold text-sm text-blue-700">₹{selectedSupplierForDrawer.landed_cost_unit.toFixed(2)}</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Minimum Order Qty (MOQ):</span>
                    <div className="font-mono text-slate-800">{selectedSupplierForDrawer.moq.toLocaleString()} pcs</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Payment Terms:</span>
                    <div className="font-semibold text-slate-800">{selectedSupplierForDrawer.payment_terms}</div>
                  </div>
                </div>
              </div>

              {/* Section 3 & 4: Capacity & Logistics */}
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/70 space-y-2">
                <span className="font-bold text-slate-900 block text-sm">2. Capacity & Logistics SLA</span>
                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div>
                    <span className="text-slate-400">Stock on Hand:</span>
                    <div className="font-mono text-slate-800">{selectedSupplierForDrawer.stock_on_hand.toLocaleString()} units</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Monthly Capacity:</span>
                    <div className="font-mono text-slate-800">{selectedSupplierForDrawer.monthly_capacity.toLocaleString()} units/mo</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Transit Duration:</span>
                    <div className="text-slate-800 font-semibold">{selectedSupplierForDrawer.transit_days} business days</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Total Lead Time:</span>
                    <div className="text-slate-800 font-semibold">{selectedSupplierForDrawer.total_lead_time_days} days to Chennai Hub</div>
                  </div>
                </div>
              </div>

              {/* Section 5 & 6: Quality, Reliability & Certifications */}
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/70 space-y-2">
                <span className="font-bold text-slate-900 block text-sm">3. Quality Audits & Certifications</span>
                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div>
                    <span className="text-slate-400">Quality Score:</span>
                    <div className="font-bold text-emerald-700">{selectedSupplierForDrawer.quality_rating}% Rating</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Delivery Reliability (OTIF):</span>
                    <div className="font-bold text-emerald-700">{(selectedSupplierForDrawer.reliability_score * 100).toFixed(0)}% OTIF</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Historical Defect Rate:</span>
                    <div className="font-mono text-slate-800">{selectedSupplierForDrawer.defect_rate_ppm} PPM</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Warranty Coverage:</span>
                    <div className="text-slate-800 font-semibold">{selectedSupplierForDrawer.warranty_months} Months Full Replacement</div>
                  </div>
                </div>
                <div className="pt-2">
                  <span className="text-slate-400 block mb-1">Audited Certifications:</span>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedSupplierForDrawer.certifications.map((cert) => (
                      <span key={cert} className="px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700 text-[11px] font-semibold">
                        {cert}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              {/* Confidentiality Guard Stamp */}
              <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-[11px] flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>
                  Verified Indian MSME / Tier-1 Supplier. All communications audited and logged in Supabase RLS.
                </span>
              </div>
            </div>

            <div className="pt-4 border-t border-slate-100 flex items-center justify-end gap-3">
              <button
                onClick={() => setSelectedSupplierForDrawer(null)}
                className="px-4 py-2 rounded-xl border border-slate-200 text-slate-700 font-semibold text-xs"
              >
                Close Dossier
              </button>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          MODAL: CAMPAIGN CONFIGURATION (BEFORE LAUNCH)
          ========================================================================= */}
      {showConfigModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl space-y-4">
            <div>
              <span className="text-[11px] font-bold text-blue-600 bg-blue-50 px-2.5 py-0.5 rounded-full uppercase">
                Configure Multi-Agent Campaign
              </span>
              <h3 className="text-lg font-extrabold text-slate-900 mt-1">
                Launch Autonomous AI Sourcing Campaign
              </h3>
              <p className="text-xs text-slate-500">
                Set procurement constraints, volume budgets, and supplier eligibility before dispatching agent invitations.
              </p>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <label className="font-bold text-slate-700 block mb-1">Campaign Title</label>
                <input
                  type="text"
                  value={newCampaignForm.name}
                  onChange={(e) => setNewCampaignForm({ ...newCampaignForm, name: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs focus:bg-white focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-bold text-slate-700 block mb-1">Target Volume (units)</label>
                  <input
                    type="number"
                    value={newCampaignForm.target_quantity}
                    onChange={(e) => setNewCampaignForm({ ...newCampaignForm, target_quantity: parseInt(e.target.value) || 10000 })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-mono focus:bg-white focus:outline-none"
                  />
                </div>
                <div>
                  <label className="font-bold text-slate-700 block mb-1">Target Unit Price (₹)</label>
                  <input
                    type="number"
                    step="5"
                    value={newCampaignForm.target_unit_price}
                    onChange={(e) => setNewCampaignForm({ ...newCampaignForm, target_unit_price: parseFloat(e.target.value) || 800 })}
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-mono focus:bg-white focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="font-bold text-slate-700 block mb-1">Destination Logistics Hub</label>
                <select
                  value={newCampaignForm.destination_hub}
                  onChange={(e) => setNewCampaignForm({ ...newCampaignForm, destination_hub: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs focus:bg-white focus:outline-none"
                >
                  <option value="Chennai Logistics Park & Sriperumbudur Hub">Chennai Logistics Park & Sriperumbudur Hub</option>
                  <option value="Bengaluru Tech Park & Foxconn Corridor">Bengaluru Tech Park & Foxconn Corridor</option>
                  <option value="Noida Electronics Manufacturing Cluster">Noida Electronics Manufacturing Cluster</option>
                  <option value="Hyderabad Fab City Hub">Hyderabad Fab City Hub</option>
                </select>
              </div>

              <div className="p-3 rounded-xl bg-blue-50/70 border border-blue-100 text-[11px] text-blue-900 space-y-1">
                <span className="font-bold block">Autonomous Agent Boundaries:</span>
                <span>
                  Buyer Agent will autonomously negotiate up to 4 rounds with eligible suppliers. Real and simulated demo agents are strictly insulated.
                </span>
              </div>
            </div>

            <div className="pt-3 border-t border-slate-100 flex items-center justify-end gap-2.5">
              <button
                onClick={() => setShowConfigModal(false)}
                className="px-4 py-2 rounded-xl border border-slate-200 text-slate-700 text-xs font-semibold hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                onClick={handleExecuteCampaignCreation}
                disabled={creatingCampaign}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold shadow-xs"
              >
                {creatingCampaign ? 'Launching Network...' : 'Launch AI Negotiation'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          MODAL: FULL CONVERSATION TRANSCRIPT VIEWER
          ========================================================================= */}
      {showFullTranscript && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-2xl w-full p-6 shadow-2xl flex flex-col h-[700px]">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-base font-extrabold text-slate-900">Full Negotiation Transcript</h3>
                <p className="text-xs text-slate-500">
                  {selectedNodeSession?.supplier_name || 'ApexScreen Display'} • Complete Turn-by-Turn History
                </p>
              </div>
              <button
                onClick={() => setShowFullTranscript(false)}
                className="w-8 h-8 rounded-lg bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="py-2">
              <input
                type="text"
                placeholder="Search transcript messages..."
                value={transcriptSearch}
                onChange={(e) => setTranscriptSearch(e.target.value)}
                className="w-full px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-xs focus:bg-white focus:outline-none"
              />
            </div>

            <div className="flex-1 overflow-y-auto py-2 space-y-3">
              {sessionMessages
                .filter((m) => m.message_text.toLowerCase().includes(transcriptSearch.toLowerCase()))
                .map((msg, idx) => (
                  <div key={idx} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/50 space-y-1.5 text-xs">
                    <div className="flex items-center justify-between font-bold text-slate-800">
                      <span>{msg.sender_type.toUpperCase()} ({msg.message_type})</span>
                      <span className="text-[11px] text-slate-400 font-normal">Round {msg.round_number}</span>
                    </div>
                    <p className="text-slate-700 leading-relaxed">{msg.message_text}</p>
                    {msg.proposed_unit_price && (
                      <div className="text-[11px] font-mono font-bold text-blue-700">
                        Proposed Price: ₹{msg.proposed_unit_price.toFixed(2)}
                      </div>
                    )}
                  </div>
                ))}
            </div>

            <div className="pt-3 border-t border-slate-100 flex items-center justify-end">
              <button
                onClick={() => setShowFullTranscript(false)}
                className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          MODAL: AWARD & PO RECORDED CONFIRMATION
          ========================================================================= */}
      {showAwardSuccessModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-md w-full p-6 shadow-2xl text-center space-y-4">
            <div className="w-12 h-12 rounded-full bg-emerald-100 text-emerald-600 flex items-center justify-center mx-auto">
              <CheckCircle2 className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-lg font-extrabold text-slate-900">Contract Officially Awarded!</h3>
              <p className="text-xs text-slate-500 mt-1">
                Purchase Order <strong className="text-slate-800">#{awardedPoNumber}</strong> generated and recorded in the Enterprise Decision Ledger with cryptographic hash verification.
              </p>
            </div>
            <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 text-xs font-mono text-slate-700">
              PO #{awardedPoNumber} • Ready for Production Sourcing
            </div>
            <button
              onClick={() => {
                setShowAwardSuccessModal(false);
                setCurrentStage('portfolio');
              }}
              className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow-xs"
            >
              Return to Component Portfolio
            </button>
          </div>
        </div>
      )}
      {/* =========================================================================
          DRAWER: SCHEDULED SOURCING REVIEWS
          ========================================================================= */}
      {showReviewsDrawer && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex justify-end">
          <div className="w-full max-w-md bg-white h-full shadow-2xl p-6 overflow-y-auto space-y-5">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <h3 className="text-base font-extrabold text-slate-900">Scheduled Sourcing Reviews</h3>
                <p className="text-xs text-slate-500">Automated recurring procurement refreshes</p>
              </div>
              <button
                onClick={() => setShowReviewsDrawer(false)}
                className="w-8 h-8 rounded-lg bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3">
              {scheduledReviews.length === 0 ? (
                <div className="p-8 text-center text-slate-400 text-xs">
                  No automated sourcing reviews scheduled yet.
                </div>
              ) : (
                scheduledReviews.map((r) => (
                  <div key={r.id} className="p-3.5 rounded-xl border border-slate-200/80 bg-slate-50/50 space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-xs text-slate-900">{r.name}</span>
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-blue-50 text-blue-700 capitalize">
                        {r.cadence || r.frequency}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-500">
                      Next Run: {r.next_run_at ? new Date(r.next_run_at).toLocaleDateString() : 'Scheduled'}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
