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
  Sparkles,
  Calendar,
  History,
  SlidersHorizontal,
  ArrowUpRight,
  UserCheck,
  Send,
  Eye,
  ChevronRight,
  TrendingDown,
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
  NegotiationEventItem,
} from '../types';

interface NegotiationCenterViewProps {
  initialQuotationId?: string | null;
}

type WorkflowStage = 'portfolio' | 'intelligence' | 'studio' | 'decision';
type RankingMode = 'best_value' | 'lowest_cost' | 'fastest_delivery' | 'highest_reliability';
type InterventionActionType = 'counter' | 'clarification' | 'reject' | 'human_review';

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
  const [, setCampaignLoading] = useState<boolean>(false);
  const [selectedNodeSession, setSelectedNodeSession] = useState<NegotiationSummaryItem | null>(null);
  const [sessionMessages, setSessionMessages] = useState<NegotiationMessageItem[]>([]);
  const [loadingMessages, setLoadingMessages] = useState<boolean>(false);
  const [steppingSimulation, setSteppingSimulation] = useState<boolean>(false);
  const [actionNotice, setActionNotice] = useState<{ type: 'success' | 'error' | 'warning'; text: string } | null>(null);
  const [showConfigModal, setShowConfigModal] = useState<boolean>(false);
  const [showFullTranscript, setShowFullTranscript] = useState<boolean>(false);
  const [transcriptSearch, setTranscriptSearch] = useState<string>('');

  // Live Auto-Polling Engine State
  const [isAutoPolling, setIsAutoPolling] = useState<boolean>(true);
  const [lastSyncTime, setLastSyncTime] = useState<Date | null>(new Date());
  const [studioViewMode, setStudioViewMode] = useState<'topology' | 'table'>('topology');

  // Manual Intervention Modal State
  const [showInterventionModal, setShowInterventionModal] = useState<boolean>(false);
  const [interventionAction, setInterventionAction] = useState<InterventionActionType>('counter');
  const [customCounterPrice, setCustomCounterPrice] = useState<number>(0);
  const [interventionPaymentTerms, setInterventionPaymentTerms] = useState<string>('Net 45');
  const [interventionLeadDays, setInterventionLeadDays] = useState<number>(7);
  const [interventionMessage, setInterventionMessage] = useState<string>('');
  const [interventionResumeOption, setInterventionResumeOption] = useState<'keep_paused' | 'resume_auto'>('resume_auto');
  const [submittingIntervention, setSubmittingIntervention] = useState<boolean>(false);
  const [interventionError, setInterventionError] = useState<string | null>(null);
  const [quickCounterError, setQuickCounterError] = useState<string | null>(null);

  // Authoritative Event Timeline Modal State
  const [showTimelineModal, setShowTimelineModal] = useState<boolean>(false);
  const [timelineEvents, setTimelineEvents] = useState<NegotiationEventItem[]>([]);
  const [loadingTimeline, setLoadingTimeline] = useState<boolean>(false);
  const [timelineScope, setTimelineScope] = useState<'campaign' | 'session'>('campaign');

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
      setInterventionPaymentTerms(selectedNodeSession.payment_terms || 'Net 45');
      setInterventionLeadDays(selectedNodeSession.lead_time_days || 7);
      setInterventionMessage(
        `Round ${(selectedNodeSession.current_round || 1) + 1} Counteroffer: Apex Mobile requests unit price ₹${(
          latestOffer * 0.96
        ).toFixed(2)} with Net 45 payment terms and 7-day transit SLA.`
      );
    }
  }, [selectedNodeSession]);

  // -------------------------------------------------------------------------
  // REACTIVE LIVE AUTO-POLLING ENGINE
  // -------------------------------------------------------------------------
  useEffect(() => {
    if (currentStage !== 'studio' || !activeCampaignId || !isAutoPolling) return;
    const campStatus = campaignDetail?.campaign?.status;
    if (campStatus === 'paused' || campStatus === 'completed' || campStatus === 'cancelled') {
      return;
    }

    const interval = setInterval(async () => {
      try {
        const detail = await api.getCampaignDetail(activeCampaignId);
        setCampaignDetail(detail);
        setLastSyncTime(new Date());

        // Refresh currently viewed session messages if selected
        if (selectedNodeSession) {
          const sId = selectedNodeSession.negotiation_id || selectedNodeSession.id;
          const msgRes = await api.getNegotiationMessages(sId);
          if (msgRes && msgRes.messages) {
            const seen = new Set<string>();
            const deduped = msgRes.messages.filter((m: any) => {
              const k = m.id || `${m.sender}-${m.timestamp}-${m.content?.substring(0, 20)}`;
              if (seen.has(k)) return false;
              seen.add(k);
              return true;
            });
            setSessionMessages(deduped);
          }
        }
      } catch (err) {
        console.debug('Background poll skipped:', err);
      }
    }, 3500);

    return () => clearInterval(interval);
  }, [currentStage, activeCampaignId, isAutoPolling, campaignDetail?.campaign?.status, selectedNodeSession]);

  const loadComponentPortfolio = async () => {
    try {
      setPortfolioLoading(true);
      const res = await api.getComponentPortfolio();
      if (res && res.portfolio) {
        setPortfolio(res.portfolio);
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
    } finally {
      setPortfolioLoading(false);
    }
  };

  const loadSupplierPortfolio = async (compId: string) => {
    try {
      setSupplierLoading(true);
      const res = await api.getComponentSupplierPortfolio(compId);
      if (res) {
        setSupplierData(res);
        if (res.suppliers && res.suppliers.length > 0) {
          setSelectedSupplierIdsForCampaign(res.suppliers.slice(0, 5).map((s) => s.supplier_id));
        }
      }
    } catch (err: any) {
      console.error('Failed to load supplier portfolio:', err);
    } finally {
      setSupplierLoading(false);
    }
  };

  const loadCampaignDetail = async (campId: string, showSpinner = true) => {
    try {
      if (showSpinner) setCampaignLoading(true);
      const res = await api.getCampaignDetail(campId);
      if (res) {
        setCampaignDetail(res);
        setLastSyncTime(new Date());
        if (res.suppliers && res.suppliers.length > 0) {
          // Keep current selection if valid, else pick first
          setSelectedNodeSession((prev) => {
            if (prev) {
              const updated = res.suppliers.find((s) => (s.negotiation_id || s.id) === (prev.negotiation_id || prev.id));
              if (updated) return updated;
            }
            return res.suppliers[0];
          });
        }
      }
    } catch (err: any) {
      console.error('Failed to load campaign detail:', err);
    } finally {
      if (showSpinner) setCampaignLoading(false);
    }
  };

  const loadSessionMessages = async (sessionId: string, showSpinner = true) => {
    try {
      if (showSpinner) setLoadingMessages(true);
      const res = await api.getNegotiationMessages(sessionId);
      if (res && res.messages) {
        const seen = new Set<string>();
        const deduped = res.messages.filter((m: any) => {
          const k = m.id || `${m.sender}-${m.timestamp}-${m.content?.substring(0, 20)}`;
          if (seen.has(k)) return false;
          seen.add(k);
          return true;
        });
        setSessionMessages(deduped);
      }
    } catch (err: any) {
      console.error('Failed to load negotiation messages:', err);
    } finally {
      if (showSpinner) setLoadingMessages(false);
    }
  };

  const loadScheduledReviews = async () => {
    try {
      const res = await api.getScheduledReviews();
      setScheduledReviews(res || []);
    } catch (_) {}
  };

  const loadTimelineEvents = async (scope: 'campaign' | 'session') => {
    try {
      setLoadingTimeline(true);
      setTimelineScope(scope);
      if (scope === 'session' && selectedNodeSession) {
        const sid = selectedNodeSession.negotiation_id || selectedNodeSession.id;
        const res = await api.getSessionEvents(sid);
        setTimelineEvents(res.events || []);
      } else if (activeCampaignId) {
        const res = await api.getCampaignEvents(activeCampaignId);
        setTimelineEvents(res.events || []);
      }
      setShowTimelineModal(true);
    } catch (err: any) {
      console.error('Failed to load timeline events:', err);
      setActionNotice({ type: 'error', text: 'Could not load event timeline.' });
    } finally {
      setLoadingTimeline(false);
    }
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
        text: `Multi-Agent Campaign "${newCampaignForm.name}" launched with ${
          payload.selected_supplier_ids?.length || 5
        } supplier agents!`,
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

  const handlePauseResumeCampaign = async () => {
    if (!activeCampaignId || !campaignDetail) return;
    const isPaused = campaignDetail.campaign.status === 'paused';
    try {
      if (isPaused) {
        await api.resumeNegotiationCampaign(activeCampaignId);
        setActionNotice({ type: 'success', text: 'Campaign resumed. Multi-agent negotiation loop active.' });
      } else {
        await api.pauseNegotiationCampaign(activeCampaignId, 'Manual pause by buyer');
        setActionNotice({ type: 'warning', text: 'Campaign paused. All automated rounds safely frozen.' });
      }
      await loadCampaignDetail(activeCampaignId);
    } catch (err: any) {
      setActionNotice({ type: 'error', text: err.message || 'Action failed.' });
    }
  };

  const handleToggleSessionPause = async (session: NegotiationSummaryItem) => {
    const sessionId = session.negotiation_id || session.id;
    const isPaused = session.is_paused || session.status === 'paused';
    try {
      if (isPaused) {
        await api.resumeNegotiationSession(sessionId);
        setActionNotice({ type: 'success', text: `Session with ${session.supplier_name} resumed.` });
      } else {
        await api.pauseNegotiationSession(sessionId, 'Individual session pause by buyer');
        setActionNotice({ type: 'warning', text: `Session with ${session.supplier_name} paused.` });
      }
      if (activeCampaignId) {
        await loadCampaignDetail(activeCampaignId, false);
      }
      await loadSessionMessages(sessionId, false);
    } catch (err: any) {
      setActionNotice({ type: 'error', text: err.message || 'Failed to toggle session pause state.' });
    }
  };

  const handleStepSingleSession = async (session: NegotiationSummaryItem) => {
    const sessionId = session.negotiation_id || session.id;
    try {
      const res = await api.stepSingleSession(sessionId);
      setActionNotice({
        type: 'success',
        text: `Round ${res.round_number} advanced for ${session.supplier_name}: Latest quote ₹${res.supplier_offered_price.toFixed(
          2
        )}`,
      });
      if (activeCampaignId) {
        await loadCampaignDetail(activeCampaignId, false);
      }
      await loadSessionMessages(sessionId);
    } catch (err: any) {
      setActionNotice({ type: 'error', text: err.message || 'Failed to step session.' });
    }
  };

  const handleExecuteIntervention = async () => {
    if (!selectedNodeSession) return;
    if (selectedNodeSession.status === 'agreed') {
      setInterventionError(`Negotiation with ${selectedNodeSession.supplier_name} has already concluded with an awarded contract.`);
      return;
    }
    try {
      setSubmittingIntervention(true);
      setInterventionError(null);
      const sessionId = selectedNodeSession.negotiation_id || selectedNodeSession.id;

      const res = await api.sendNegotiationCounter(sessionId, {
        action: interventionAction,
        counter_price: interventionAction === 'counter' ? customCounterPrice : undefined,
        payment_terms: interventionPaymentTerms,
        lead_time_days: interventionLeadDays,
        message_text: interventionMessage,
        resume_option: interventionResumeOption,
      });

      setShowInterventionModal(false);
      await loadSessionMessages(sessionId);
      if (activeCampaignId) {
        await loadCampaignDetail(activeCampaignId);
      }

      setActionNotice({
        type: 'success',
        text: res.message || `Manual intervention (${interventionAction}) executed with ${selectedNodeSession.supplier_name}.`,
      });
    } catch (err: any) {
      const errMsg = err.message || 'Failed to submit manual intervention.';
      setInterventionError(errMsg);
      setActionNotice({ type: 'error', text: errMsg });
    } finally {
      setSubmittingIntervention(false);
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
  // DYNAMIC PRICE MOVEMENT CURVE (COMPUTED FROM REAL PERSISTED MESSAGES)
  // -------------------------------------------------------------------------
  const priceHistoryCurve = useMemo(() => {
    if (!selectedNodeSession) return [];
    const initQ = selectedNodeSession.initial_quote || 850.0;
    const targetBudget = campaignDetail?.campaign?.target_unit_price || 800.0;

    const points: { label: string; price: number; type: 'initial' | 'buyer' | 'supplier' | 'target'; round: number }[] = [
      { label: 'Initial Quote (R1)', price: initQ, type: 'initial', round: 1 },
    ];

    // Extract real quotes from persisted messages
    const sorted = [...sessionMessages].sort((a, b) => (a.round_number || 0) - (b.round_number || 0));

    sorted.forEach((m) => {
      if (m.proposed_unit_price && m.proposed_unit_price > 0 && m.round_number > 1) {
        const isBuyer = m.sender_type?.includes('buyer');
        const isConsensus = m.message_type === 'ACCEPTANCE_PROPOSAL' || m.message_type === 'FINAL_NEGOTIATED_QUOTATION';
        points.push({
          label: isConsensus
            ? `Consensus (R${m.round_number})`
            : isBuyer
            ? `Buyer Counter (R${m.round_number})`
            : `Supplier Concession (R${m.round_number})`,
          price: m.proposed_unit_price,
          type: isBuyer ? 'buyer' : 'supplier',
          round: m.round_number,
        });
      }
    });

    // Reference target line
    points.push({
      label: 'Authorized Target',
      price: targetBudget,
      type: 'target',
      round: 0,
    });

    return points;
  }, [selectedNodeSession, sessionMessages, campaignDetail]);

  // Dynamic Transparency Rationale
  const dynamicRationale = useMemo(() => {
    if (!selectedNodeSession) return '';
    const suppName = selectedNodeSession.supplier_name || 'Supplier';
    const initQ = selectedNodeSession.initial_quote || 850;
    const latestQ = selectedNodeSession.latest_quote || 800;
    const concession = Math.max(0, initQ - latestQ);
    const discPct = initQ > 0 ? ((concession / initQ) * 100).toFixed(1) : '0';
    const batchQty = campaignDetail?.campaign?.target_quantity || 50000;
    const hub = campaignDetail?.campaign?.destination_hub || 'Chennai Logistics Park';

    return `Buyer Agent leveraged a ${batchQty.toLocaleString()} unit production batch commitment to negotiate a ₹${concession.toFixed(
      2
    )}/unit (${discPct}%) commercial concession from ${suppName}. The supplier agent defended its margin curve while honoring private cost floors. Multi-modal landed freight is deterministically verified to ${hub}.`;
  }, [selectedNodeSession, campaignDetail]);

  // Policy validation for manual intervention form
  const interventionPolicyCheck = useMemo(() => {
    if (!selectedNodeSession) return { allowed: true, discountPct: 0, maxAllowedPct: 15 };
    const initQ = selectedNodeSession.initial_quote || 850;
    const maxPct = campaignDetail?.campaign?.permitted_negotiation_range_pct || 15.0;
    const discountPct = initQ > 0 ? ((initQ - customCounterPrice) / initQ) * 100 : 0;
    const allowed = discountPct <= maxPct;
    return {
      allowed,
      discountPct: Math.round(discountPct * 10) / 10,
      maxAllowedPct: maxPct,
    };
  }, [selectedNodeSession, customCounterPrice, campaignDetail]);

  const renderProvenanceBadge = (msg: {
    provenance?: string;
    sender_type?: string;
    is_simulated?: boolean;
    is_pending?: boolean;
  }) => {
    if (msg.is_pending) {
      return (
        <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold bg-amber-100 text-amber-800 border border-amber-200 animate-pulse">
          Delivering...
        </span>
      );
    }
    if (
      msg.provenance === 'authorized_supplier_portal' ||
      msg.sender_type === 'seller_user' ||
      msg.sender_type === 'supplier_user'
    ) {
      return (
        <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold bg-purple-100 text-purple-800 border border-purple-200">
          Supplier Portal
        </span>
      );
    }
    if (msg.sender_type === 'seller_agent' || msg.sender_type === 'supplier_agent') {
      return (
        <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200">
          Strategic Supplier Agent
        </span>
      );
    }
    if (msg.provenance === 'human_buyer_override' || msg.sender_type === 'buyer_user') {
      return (
        <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold bg-indigo-100 text-indigo-800 border border-indigo-200">
          Human Buyer
        </span>
      );
    }
    if (msg.sender_type === 'buyer_agent') {
      return (
        <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold bg-blue-100 text-blue-800 border border-blue-200">
          Autonomous Buyer Agent
        </span>
      );
    }
    if (msg.provenance === 'internal_system_event' || msg.sender_type === 'system') {
      return (
        <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold bg-slate-100 text-slate-700 border border-slate-200">
          System Event
        </span>
      );
    }
    return (
      <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200">
        Verified Connected Channel
      </span>
    );
  };

  // Filtered Portfolio & Leaderboard Data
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
        return list.sort((a, b) => (a.landed_cost || a.latest_quote) - (b.landed_cost || b.latest_quote));
      case 'fastest_delivery':
        return list.sort((a, b) => (a.lead_time_days || 7) - (b.lead_time_days || 7));
      case 'highest_reliability':
        return list.sort((a, b) => (b.reliability_score || 0.95) - (a.reliability_score || 0.95));
      case 'best_value':
      default:
        return list.sort((a, b) => {
          const aCost = a.landed_cost || a.latest_quote || 1000;
          const bCost = b.landed_cost || b.latest_quote || 1000;
          const aRel = a.reliability_score || 0.95;
          const bRel = b.reliability_score || 0.95;
          const aQual = a.quality_rating || 95;
          const bQual = b.quality_rating || 95;
          const aLead = a.lead_time_days || 7;
          const bLead = b.lead_time_days || 7;

          const aScore = (1000 / aCost) * 40 + aRel * 30 + (aQual / 100) * 15 + (14 / aLead) * 15;
          const bScore = (1000 / bCost) * 40 + bRel * 30 + (bQual / 100) * 15 + (14 / bLead) * 15;
          return bScore - aScore;
        });
    }
  }, [campaignDetail, rankingMode]);

  // Savings Calculations
  const calculatedSavings = useMemo(() => {
    if (!campaignDetail || !campaignDetail.suppliers || campaignDetail.suppliers.length === 0) {
      return { unitReduction: 0, grossSavings: 0, landedSavings: 0, baselineTotal: 0, agreedTotal: 0, percentReduction: 0 };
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
    <div className="space-y-6 pb-12 font-sans text-slate-800">
      {/* =========================================================================
          TOP COMMAND BAR & STAGE STEPPER
          ========================================================================= */}
      <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-xs">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-lg font-black text-slate-900 tracking-tight">AI Negotiation Studio</h1>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-50 text-blue-700 border border-blue-200">
                  Supabase Stateful Multi-Agent
                </span>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-600 border border-slate-200">
                  INR Pricing
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-0.5">
                Autonomous procurement agents, human intervention controls, and auditable event ledger in INR.
              </p>
            </div>
          </div>

          {/* Quick Actions & Navigation Controls */}
          <div className="flex items-center gap-2 flex-wrap">
            <button
              onClick={() => setShowReviewsDrawer(true)}
              className="px-3 py-1.5 rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold flex items-center gap-1.5 transition"
            >
              <Calendar className="w-3.5 h-3.5 text-slate-500" />
              <span>Sourcing Reviews ({scheduledReviews.length})</span>
            </button>

            {activeCampaignId && (
              <button
                onClick={() => loadTimelineEvents('campaign')}
                className="px-3 py-1.5 rounded-xl border border-blue-200 bg-blue-50/60 text-blue-700 hover:bg-blue-100/60 text-xs font-bold flex items-center gap-1.5 transition"
              >
                <History className="w-3.5 h-3.5 text-blue-600" />
                <span>Event Timeline</span>
              </button>
            )}

            <button
              onClick={() => setPresentationMode(!presentationMode)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition flex items-center gap-1.5 ${
                presentationMode
                  ? 'bg-blue-600 text-white border-blue-600 shadow-xs'
                  : 'border-slate-200 text-slate-700 hover:bg-slate-50'
              }`}
            >
              <Eye className="w-3.5 h-3.5" />
              <span>{presentationMode ? 'Executive Mode' : 'Operational'}</span>
            </button>
          </div>
        </div>

        {/* 4-Stage Workflow Breadcrumb Stepper */}
        <div className="mt-4 pt-3 border-t border-slate-100 grid grid-cols-2 md:grid-cols-4 gap-2">
          {[
            {
              id: 'portfolio' as WorkflowStage,
              number: '1',
              title: 'Component Portfolio',
              subtitle: 'Procurement demand & spend',
              icon: Layers,
            },
            {
              id: 'intelligence' as WorkflowStage,
              number: '2',
              title: 'Supplier Intelligence',
              subtitle: 'Tiered profiles & capacity',
              icon: Users,
            },
            {
              id: 'studio' as WorkflowStage,
              number: '3',
              title: 'Live Negotiation Studio',
              subtitle: 'Stateful multi-agent arena',
              icon: Bot,
            },
            {
              id: 'decision' as WorkflowStage,
              number: '4',
              title: 'Decision & Award',
              subtitle: 'MCDA scoring & PO generation',
              icon: Award,
            },
          ].map((stage) => {
            const Icon = stage.icon;
            const isActive = currentStage === stage.id;
            return (
              <button
                key={stage.id}
                onClick={() => setCurrentStage(stage.id)}
                className={`p-2.5 rounded-xl text-left border transition flex items-center gap-3 ${
                  isActive
                    ? 'bg-blue-50/80 border-blue-300 ring-2 ring-blue-500/10 shadow-2xs'
                    : 'bg-white border-slate-200/80 hover:bg-slate-50 text-slate-600'
                }`}
              >
                <div
                  className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold shrink-0 ${
                    isActive ? 'bg-blue-600 text-white shadow-xs' : 'bg-slate-100 text-slate-500'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                </div>
                <div className="min-w-0">
                  <div className={`text-xs font-extrabold truncate ${isActive ? 'text-blue-900' : 'text-slate-900'}`}>
                    {stage.title}
                  </div>
                  <div className="text-[10px] text-slate-500 truncate">{stage.subtitle}</div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Global Action Notification Banner */}
      {actionNotice && (
        <div
          className={`p-3 rounded-xl border text-xs flex items-center justify-between shadow-2xs transition-all ${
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
          <button onClick={() => setActionNotice(null)} className="text-slate-400 hover:text-slate-600">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* =========================================================================
          STAGE 1: COMPONENT PORTFOLIO
          ========================================================================= */}
      {currentStage === 'portfolio' && (
        <div className="space-y-5">
          {/* Portfolio Filter & Search Bar */}
          <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex items-center gap-2 flex-1">
              <div className="relative flex-1 max-w-sm">
                <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
                <input
                  type="text"
                  placeholder="Search components by SKU, category or title..."
                  value={portfolioSearch}
                  onChange={(e) => setPortfolioSearch(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs focus:bg-white focus:outline-none focus:ring-2 focus:ring-blue-500/20"
                />
              </div>

              <select
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 focus:bg-white focus:outline-none"
              >
                <option value="all">All Categories</option>
                <option value="Display">Displays (AMOLED/LCD)</option>
                <option value="Processor">Processors & SoCs</option>
                <option value="Memory">Memory & Storage</option>
                <option value="Camera">Camera Modules</option>
                <option value="Battery">Batteries & PMIC</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 focus:bg-white focus:outline-none"
              >
                <option value="all">All Campaign States</option>
                <option value="active">Active Campaigns</option>
                <option value="completed">Completed & Awarded</option>
                <option value="none">No Campaign</option>
              </select>
            </div>

            <div className="text-xs text-slate-500 font-medium">
              Showing <strong className="text-slate-900">{filteredPortfolio.length}</strong> strategic components
            </div>
          </div>

          {/* Component Portfolio Table */}
          {portfolioLoading ? (
            <div className="bg-white border border-slate-200/80 rounded-2xl p-16 text-center text-slate-400 flex flex-col items-center justify-center space-y-3 shadow-2xs">
              <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
              <span className="text-xs font-semibold text-slate-600">Loading Enterprise Component Portfolio...</span>
            </div>
          ) : (
            <div className="bg-white border border-slate-200/80 rounded-2xl shadow-2xs overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50/80 text-slate-500 font-bold border-b border-slate-200/70 select-none">
                    <tr>
                      <th className="py-3 px-4">Component & Category</th>
                      <th className="py-3 px-3">Primary Supplier</th>
                      <th className="py-3 px-3 text-right">Target Price</th>
                      <th className="py-3 px-3 text-right">Annual Spend</th>
                      <th className="py-3 px-3 text-center">Coverage (P/S/T)</th>
                      <th className="py-3 px-3 text-center">Status</th>
                      <th className="py-3 px-4 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 font-medium">
                    {filteredPortfolio.map((comp) => {
                      const isSelected = comp.id === selectedComponentId;
                      return (
                        <tr
                          key={comp.id}
                          className={`transition ${isSelected ? 'bg-blue-50/40 font-semibold' : 'hover:bg-slate-50'}`}
                        >
                          <td className="py-3.5 px-4">
                            <div className="flex items-center gap-2.5">
                              <div className="w-8 h-8 rounded-lg bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-700 font-mono text-[10px] font-bold">
                                {comp.category.slice(0, 3).toUpperCase()}
                              </div>
                              <div>
                                <div className="font-extrabold text-slate-900">{comp.name}</div>
                                <div className="text-[11px] text-slate-400 font-mono">{comp.sku}</div>
                              </div>
                            </div>
                          </td>
                          <td className="py-3.5 px-3">
                            <div className="text-slate-800">{comp.primary_supplier?.name || 'Multi-Source'}</div>
                            <div className="text-[11px] text-slate-400">{comp.primary_supplier?.city || 'India'}</div>
                          </td>
                          <td className="py-3.5 px-3 text-right font-mono text-slate-900 font-bold">
                            ₹{comp.target_unit_price.toFixed(2)}
                          </td>
                          <td className="py-3.5 px-3 text-right font-mono text-slate-700">
                            ₹{(((comp.required_quantity || 10000) * comp.target_unit_price) / 10000000).toFixed(2)} Cr
                          </td>
                          <td className="py-3.5 px-3 text-center">
                            <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700">
                              {comp.primary_supplier ? 1 : 0} / {comp.secondary_supplier_count} / {comp.tertiary_supplier_count}
                            </span>
                          </td>
                          <td className="py-3.5 px-3 text-center">
                            <span
                              className={`px-2 py-0.5 rounded text-[10px] font-bold capitalize ${
                                comp.campaign_status === 'active'
                                  ? 'bg-blue-50 text-blue-700 border border-blue-200'
                                  : comp.campaign_status === 'completed'
                                  ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                  : 'bg-slate-100 text-slate-600'
                              }`}
                            >
                              {comp.campaign_status.replace('_', ' ')}
                            </span>
                          </td>
                          <td className="py-3.5 px-4 text-right">
                            <div className="flex items-center justify-end gap-2">
                              {comp.campaign_status === 'active' && comp.campaign_id ? (
                                <button
                                  onClick={() => {
                                    setSelectedComponentId(comp.id);
                                    setActiveCampaignId(comp.campaign_id!);
                                    setCurrentStage('studio');
                                  }}
                                  className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold transition shadow-xs flex items-center gap-1"
                                >
                                  <span>View Studio</span>
                                  <ArrowUpRight className="w-3.5 h-3.5" />
                                </button>
                              ) : (
                                <button
                                  onClick={() => handleLaunchCampaignFromPortfolio(comp)}
                                  className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 hover:bg-slate-50 text-slate-700 text-xs font-semibold transition"
                                >
                                  Configure Campaign
                                </button>
                              )}
                              <button
                                onClick={() => handleSelectComponent(comp, 'intelligence')}
                                className="p-1.5 rounded-lg border border-slate-200 text-slate-500 hover:bg-slate-50"
                                title="Inspect Suppliers"
                              >
                                <ChevronRight className="w-4 h-4" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* =========================================================================
          STAGE 2: SUPPLIER INTELLIGENCE & DOSSIER
          ========================================================================= */}
      {currentStage === 'intelligence' && (
        <div className="space-y-5">
          {/* Top Component Context Banner */}
          <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div>
              <span className="text-[11px] font-bold text-blue-600 uppercase tracking-wider">
                Stage 2 • Supplier Intelligence & Evaluation
              </span>
              <h2 className="text-base font-extrabold text-slate-900 mt-0.5">
                {selectedComponent ? selectedComponent.name : 'Component Suppliers'}
              </h2>
              <p className="text-xs text-slate-500">
                Audited Indian and Global Tier-1/MSME suppliers ready for automated RFQ issuance.
              </p>
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              <div className="flex items-center gap-1 text-xs bg-slate-50 p-1 rounded-xl border border-slate-200">
                {(['all', 'Primary', 'Secondary', 'Tertiary'] as const).map((t) => (
                  <button
                    key={t}
                    onClick={() => setTierFilter(t)}
                    className={`px-2.5 py-1 rounded-lg font-bold transition text-xs ${
                      tierFilter === t ? 'bg-white text-blue-700 shadow-2xs' : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    {t === 'all' ? 'All Tiers' : t}
                  </button>
                ))}
              </div>

              <button
                onClick={() => {
                  if (selectedComponent) handleLaunchCampaignFromPortfolio(selectedComponent);
                }}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold transition shadow-xs flex items-center gap-1.5"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Launch Campaign for Selected</span>
              </button>
            </div>
          </div>

          {/* Supplier Grid */}
          {supplierLoading ? (
            <div className="bg-white border border-slate-200/80 rounded-2xl p-16 text-center text-slate-400 flex flex-col items-center justify-center space-y-3 shadow-2xs">
              <RefreshCw className="w-8 h-8 animate-spin text-blue-600" />
              <span className="text-xs font-semibold text-slate-600">Gathering Supplier Commercial Metrics...</span>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredSuppliers.map((supp) => {
                const isSelectedForCampaign = selectedSupplierIdsForCampaign.includes(supp.supplier_id);
                return (
                  <div
                    key={supp.supplier_id}
                    className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs hover:border-blue-300 transition-all flex flex-col justify-between space-y-3"
                  >
                    <div>
                      <div className="flex items-center justify-between">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                            supp.tier === 'Primary'
                              ? 'bg-emerald-50 text-emerald-700'
                              : supp.tier === 'Secondary'
                              ? 'bg-blue-50 text-blue-700'
                              : 'bg-amber-50 text-amber-700'
                          }`}
                        >
                          {supp.tier} Supplier
                        </span>
                        <input
                          type="checkbox"
                          checked={isSelectedForCampaign}
                          onChange={(e) => {
                            if (e.target.checked) {
                              setSelectedSupplierIdsForCampaign([...selectedSupplierIdsForCampaign, supp.supplier_id]);
                            } else {
                              setSelectedSupplierIdsForCampaign(
                                selectedSupplierIdsForCampaign.filter((id) => id !== supp.supplier_id)
                              );
                            }
                          }}
                          className="rounded text-blue-600"
                        />
                      </div>
                      <h3 className="font-extrabold text-sm text-slate-900 mt-2">{supp.name}</h3>
                      <p className="text-xs text-slate-500">{supp.location}</p>

                      <div className="grid grid-cols-2 gap-2 mt-3 pt-3 border-t border-slate-100 text-xs">
                        <div>
                          <span className="text-slate-400 text-[11px]">Unit Price:</span>
                          <div className="font-mono font-bold text-slate-900">₹{supp.unit_price.toFixed(2)}</div>
                        </div>
                        <div>
                          <span className="text-slate-400 text-[11px]">Est. Landed Cost:</span>
                          <div className="font-mono font-bold text-blue-700">₹{supp.landed_cost_unit.toFixed(2)}</div>
                        </div>
                        <div>
                          <span className="text-slate-400 text-[11px]">Reliability SLA:</span>
                          <div className="font-bold text-emerald-700">{(supp.reliability_score * 100).toFixed(0)}% OTIF</div>
                        </div>
                        <div>
                          <span className="text-slate-400 text-[11px]">Lead Time:</span>
                          <div className="font-semibold text-slate-800">{supp.total_lead_time_days} days</div>
                        </div>
                      </div>
                    </div>

                    <div className="pt-2 border-t border-slate-100 flex items-center justify-between">
                      <button
                        onClick={() => setSelectedSupplierForDrawer(supp)}
                        className="text-xs text-blue-600 hover:text-blue-800 font-bold flex items-center gap-1"
                      >
                        <span>View 9-Part Dossier</span>
                        <ChevronRight className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* =========================================================================
          STAGE 3: LIVE NEGOTIATION STUDIO (RELIABILITY & MULTI-AGENT OVERHAUL)
          ========================================================================= */}
      {currentStage === 'studio' && (
        <div className="space-y-6">
          {/* Studio Top Control Bar */}
          <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
                <Bot className="w-5 h-5" />
              </div>
              <div>
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 className="text-base font-extrabold text-slate-900">
                    {campaignDetail?.campaign?.name || 'Multi-Agent Negotiation Studio'}
                  </h2>
                  <span
                    className={`px-2 py-0.5 rounded-full text-[11px] font-bold border flex items-center gap-1 ${
                      campaignDetail?.campaign?.status === 'paused'
                        ? 'bg-amber-50 text-amber-700 border-amber-200'
                        : campaignDetail?.campaign?.status === 'completed'
                        ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                        : 'bg-blue-50 text-blue-700 border-blue-200'
                    }`}
                  >
                    <span
                      className={`w-1.5 h-1.5 rounded-full ${
                        campaignDetail?.campaign?.status === 'paused'
                          ? 'bg-amber-500'
                          : campaignDetail?.campaign?.status === 'completed'
                          ? 'bg-emerald-500'
                          : 'bg-blue-600 animate-pulse'
                      }`}
                    />
                    Status: {campaignDetail?.campaign?.status?.toUpperCase() || 'ACTIVE'}
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-[11px] font-bold bg-slate-100 text-slate-700 border border-slate-200">
                    Round {selectedNodeSession?.current_round || 2} of {selectedNodeSession?.max_rounds || 4}
                  </span>
                  <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-50 text-amber-800 border border-amber-200">
                    Simulated Demo Agents
                  </span>
                </div>

                <div className="text-xs text-slate-500 mt-1 flex items-center gap-3 flex-wrap">
                  <span>Target: <strong className="text-slate-800 font-mono">₹{campaignDetail?.campaign?.target_unit_price?.toFixed(2) || '800.00'}</strong></span>
                  <span>•</span>
                  <span>Batch: <strong className="text-slate-800">{campaignDetail?.campaign?.target_quantity?.toLocaleString() || 50000}</strong> units</span>
                  <span>•</span>
                  <span>Hub: {campaignDetail?.campaign?.destination_hub || 'Chennai Hub'}</span>
                  <span>•</span>
                  {/* Live Sync Status Indicator */}
                  <div className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-slate-50 border border-slate-200 text-[11px]">
                    <span
                      className={`w-2 h-2 rounded-full ${
                        campaignDetail?.campaign?.status === 'paused'
                          ? 'bg-amber-500'
                          : isAutoPolling
                          ? 'bg-emerald-500 animate-pulse'
                          : 'bg-slate-400'
                      }`}
                    />
                    <span className="text-slate-600 font-medium">
                      {campaignDetail?.campaign?.status === 'paused' ? 'Paused' : isAutoPolling ? 'Live Sync Active' : 'Sync Paused'}
                    </span>
                    <button
                      onClick={() => setIsAutoPolling(!isAutoPolling)}
                      className="ml-1 text-[10px] text-blue-600 hover:underline font-bold"
                      title="Toggle background refresh"
                    >
                      {isAutoPolling ? 'Pause' : 'Resume'}
                    </button>
                    {lastSyncTime && (
                      <span className="text-slate-400 text-[10px] ml-1">
                        ({lastSyncTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })})
                      </span>
                    )}
                  </div>
                </div>
              </div>
            </div>

            {/* Negotiation Studio Controls */}
            <div className="flex items-center gap-2 flex-wrap">
              {/* Advance Round (Step) */}
              <button
                onClick={handleStepSimulation}
                disabled={steppingSimulation || campaignDetail?.campaign?.status === 'paused' || campaignDetail?.campaign?.status === 'completed'}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold shadow-xs flex items-center gap-1.5 transition"
              >
                <Play className="w-3.5 h-3.5 fill-current" />
                <span>{steppingSimulation ? 'Advancing Agents...' : 'Advance Round (Step)'}</span>
              </button>

              {/* Pause / Resume Campaign */}
              <button
                onClick={handlePauseResumeCampaign}
                className={`px-3 py-2 rounded-xl border text-xs font-bold flex items-center gap-1.5 transition ${
                  campaignDetail?.campaign?.status === 'paused'
                    ? 'border-emerald-300 bg-emerald-50 text-emerald-800 hover:bg-emerald-100'
                    : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                }`}
              >
                {campaignDetail?.campaign?.status === 'paused' ? (
                  <>
                    <Play className="w-3.5 h-3.5 text-emerald-600" />
                    <span>Resume Campaign</span>
                  </>
                ) : (
                  <>
                    <Pause className="w-3.5 h-3.5 text-amber-600" />
                    <span>Pause Campaign</span>
                  </>
                )}
              </button>

              {/* Event Timeline Modal Trigger */}
              <button
                onClick={() => loadTimelineEvents('campaign')}
                className="px-3 py-2 rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold flex items-center gap-1.5"
              >
                <History className="w-3.5 h-3.5 text-blue-600" />
                <span>Event Timeline</span>
              </button>

              {/* Full Transcript */}
              <button
                onClick={() => setShowFullTranscript(true)}
                className="px-3 py-2 rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 text-xs font-semibold flex items-center gap-1.5"
              >
                <FileText className="w-3.5 h-3.5 text-slate-500" />
                <span>Full Transcript</span>
              </button>

              {/* Review & Award */}
              <button
                onClick={() => setCurrentStage('decision')}
                className="px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold shadow-xs flex items-center gap-1.5 transition"
              >
                <Award className="w-3.5 h-3.5" />
                <span>Review & Award</span>
              </button>
            </div>
          </div>

          {/* Main Visual Arena Grid: 8 cols Topology/Table + 4 cols Active Drawer */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            {/* LEFT: Multi-Agent Topology Canvas & Dynamic Price Movement (8 Cols) */}
            <div className="lg:col-span-8 space-y-5">
              <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-2xs">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-sm font-bold text-slate-900">Multi-Agent Negotiation Topology</h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Visual representation of real-time bilateral concession flows between Buyer and Supplier Agents.
                    </p>
                  </div>
                  {/* View Mode Toggle: Topology Canvas vs Dense Table */}
                  <div className="flex items-center gap-2">
                    <div className="flex items-center bg-slate-100 p-0.5 rounded-lg border border-slate-200 text-[11px] font-bold">
                      <button
                        onClick={() => setStudioViewMode('topology')}
                        className={`px-2.5 py-1 rounded-md transition ${
                          studioViewMode === 'topology' ? 'bg-white text-blue-700 shadow-2xs' : 'text-slate-500'
                        }`}
                      >
                        Topology Canvas
                      </button>
                      <button
                        onClick={() => setStudioViewMode('table')}
                        className={`px-2.5 py-1 rounded-md transition ${
                          studioViewMode === 'table' ? 'bg-white text-blue-700 shadow-2xs' : 'text-slate-500'
                        }`}
                      >
                        Supplier Table View
                      </button>
                    </div>
                  </div>
                </div>

                {/* VIEW MODE 1: Interactive Radial SVG Topology Canvas */}
                {studioViewMode === 'topology' ? (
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
                        const centerX = 50;
                        const centerY = 50;
                        const radiusX = 36;
                        const radiusY = 34;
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

                    {/* Central Node: Real Buyer Procurement Agent */}
                    <div className="absolute z-20 top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 bg-white border-2 border-blue-600 rounded-2xl p-4 shadow-md w-52 text-center">
                      <div className="w-8 h-8 rounded-full bg-blue-600 text-white flex items-center justify-center mx-auto mb-1.5 shadow-xs">
                        <Bot className="w-4 h-4" />
                      </div>
                      <div className="text-[10px] font-bold text-blue-600 uppercase tracking-wider">Buyer Agent</div>
                      <div className="font-extrabold text-xs text-slate-900 mt-0.5">Apex Mobile Technologies</div>
                      <div className="text-[11px] text-slate-500 mt-1">
                        Target: <span className="font-mono font-bold text-slate-800">₹{campaignDetail?.campaign?.target_unit_price?.toFixed(2) || '800.00'}</span>
                      </div>
                      <div className="mt-1 text-[10px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full inline-block">
                        {campaignDetail?.campaign?.status === 'paused' ? 'Arena Paused' : 'Active Multi-Party Auction'}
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
                      const isSelected = (selectedNodeSession?.negotiation_id || selectedNodeSession?.id) === (supp.negotiation_id || supp.id);
                      const isAgreed = supp.status === 'agreed';
                      const isPaused = supp.is_paused || supp.status === 'paused';
                      const concession = Math.max(0, (supp.initial_quote || 0) - (supp.latest_quote || 0));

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
                              : isPaused
                              ? 'border-amber-300 bg-amber-50/20'
                              : 'border-slate-200'
                          }`}
                        >
                          <div className="flex items-center justify-between">
                            <span
                              className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                isAgreed
                                  ? 'bg-emerald-50 text-emerald-700'
                                  : isPaused
                                  ? 'bg-amber-100 text-amber-800'
                                  : 'bg-blue-50 text-blue-700'
                              }`}
                            >
                              {isAgreed ? 'Consensus' : isPaused ? 'Paused' : `Round ${supp.current_round || 2}`}
                            </span>
                            <span className="text-[10px] font-semibold text-slate-400">#0{idx + 1}</span>
                          </div>
                          <div className="font-bold text-xs text-slate-900 mt-1 truncate">{supp.supplier_name}</div>
                          <div className="flex items-center justify-between mt-1 pt-1 border-t border-slate-100">
                            <span className="text-[11px] text-slate-500">Quote:</span>
                            <span className="font-mono text-xs font-bold text-slate-900">₹{supp.latest_quote?.toFixed(2)}</span>
                          </div>
                          {concession > 0 && (
                            <div className="text-[10px] text-emerald-600 font-semibold mt-0.5">
                              ↓ ₹{concession.toFixed(2)} concession
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                ) : (
                  /* VIEW MODE 2: Dense Supplier Table View */
                  <div className="overflow-x-auto border border-slate-200 rounded-xl">
                    <table className="w-full text-left text-xs">
                      <thead className="bg-slate-50 text-slate-500 font-bold border-b border-slate-200">
                        <tr>
                          <th className="py-2.5 px-3">Supplier Agent</th>
                          <th className="py-2.5 px-3 text-right">Initial Bid</th>
                          <th className="py-2.5 px-3 text-right">Latest Quote</th>
                          <th className="py-2.5 px-3 text-right">Concession</th>
                          <th className="py-2.5 px-3 text-center">Round</th>
                          <th className="py-2.5 px-3 text-center">Status</th>
                          <th className="py-2.5 px-3 text-right">Actions</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 font-medium">
                        {(campaignDetail?.suppliers || []).map((supp) => {
                          const isSelected = (selectedNodeSession?.negotiation_id || selectedNodeSession?.id) === (supp.negotiation_id || supp.id);
                          const isPaused = supp.is_paused || supp.status === 'paused';
                          const concession = Math.max(0, (supp.initial_quote || 0) - (supp.latest_quote || 0));
                          return (
                            <tr
                              key={supp.id}
                              onClick={() => setSelectedNodeSession(supp)}
                              className={`cursor-pointer transition ${isSelected ? 'bg-blue-50/60 font-semibold' : 'hover:bg-slate-50'}`}
                            >
                              <td className="py-2.5 px-3">
                                <div className="font-bold text-slate-900">{supp.supplier_name}</div>
                                <div className="text-[10px] text-slate-400 font-normal">{supp.city || 'India'} • Simulated Agent</div>
                              </td>
                              <td className="py-2.5 px-3 text-right font-mono text-slate-500">₹{supp.initial_quote?.toFixed(2)}</td>
                              <td className="py-2.5 px-3 text-right font-mono font-bold text-slate-900">₹{supp.latest_quote?.toFixed(2)}</td>
                              <td className="py-2.5 px-3 text-right font-mono text-emerald-700">↓ ₹{concession.toFixed(2)}</td>
                              <td className="py-2.5 px-3 text-center font-mono">R{supp.current_round || 2}/4</td>
                              <td className="py-2.5 px-3 text-center">
                                <span
                                  className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                    supp.status === 'agreed'
                                      ? 'bg-emerald-50 text-emerald-700'
                                      : isPaused
                                      ? 'bg-amber-50 text-amber-800'
                                      : 'bg-blue-50 text-blue-700'
                                  }`}
                                >
                                  {supp.status}
                                </span>
                              </td>
                              <td className="py-2.5 px-3 text-right">
                                <div className="flex items-center justify-end gap-1">
                                  <button
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      handleStepSingleSession(supp);
                                    }}
                                    disabled={supp.status === 'agreed'}
                                    className="px-2 py-1 rounded bg-blue-50 hover:bg-blue-100 text-blue-700 text-[10px] font-bold"
                                  >
                                    Step
                                  </button>
                                  <button
                                    onClick={(e) => {
                                      e.stopPropagation();
                                      handleToggleSessionPause(supp);
                                    }}
                                    className="px-2 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 text-[10px] font-semibold"
                                  >
                                    {isPaused ? 'Resume' : 'Pause'}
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

                {/* DYNAMIC PRICE MOVEMENT VS ROUND CURVE (NO HARDCODED POINTS) */}
                <div className="mt-5 pt-4 border-t border-slate-100">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <TrendingDown className="w-4 h-4 text-blue-600" />
                      <span className="text-xs font-bold text-slate-800">
                        Dynamic Price Movement Curve ({selectedNodeSession?.supplier_name || 'Selected Supplier'})
                      </span>
                    </div>
                    <span className="text-[11px] text-slate-400">Plotted from authoritative Supabase message history in INR</span>
                  </div>

                  <div className="h-32 w-full bg-slate-50/70 rounded-xl p-3 border border-slate-200/50 flex items-end justify-between gap-3">
                    {priceHistoryCurve.map((step, sIdx) => {
                      const maxVal = Math.max(...priceHistoryCurve.map((p) => p.price), 900) * 1.05;
                      const heightPct = Math.min(100, Math.max(25, (step.price / maxVal) * 100));
                      return (
                        <div key={sIdx} className="flex-1 flex flex-col items-center gap-1.5 h-full justify-end">
                          <span className="font-mono text-[11px] font-bold text-slate-800">₹{step.price.toFixed(2)}</span>
                          <div
                            style={{ height: `${heightPct}%` }}
                            className={`w-full rounded-lg transition-all duration-500 shadow-2xs ${
                              step.type === 'initial'
                                ? 'bg-slate-300'
                                : step.type === 'buyer'
                                ? 'bg-blue-400'
                                : step.type === 'supplier'
                                ? 'bg-blue-600'
                                : 'bg-emerald-500'
                            }`}
                          />
                          <span className="text-[10px] text-slate-500 font-medium truncate max-w-full text-center">
                            {step.label}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* Agent Reasoning & Transparency Rationale */}
                <div className="mt-4 p-3.5 rounded-xl bg-blue-50/50 border border-blue-100 text-xs">
                  <div className="flex items-center gap-2 font-bold text-blue-900">
                    <Sparkles className="w-3.5 h-3.5 text-blue-600" />
                    <span>Autonomous Agent Decision Rationale (Auditable Evidence)</span>
                  </div>
                  <p className="text-slate-600 mt-1 leading-relaxed text-[11px]">{dynamicRationale}</p>
                </div>
              </div>
            </div>

            {/* RIGHT: Selected Supplier Node Drawer & Live Transcript (4 Cols) */}
            <div className="lg:col-span-4 space-y-4">
              <div className="bg-white border border-slate-200/80 rounded-2xl p-4 shadow-2xs flex flex-col h-[650px]">
                {/* Header with Supplier Information & Individual Pause / Step Buttons */}
                <div className="border-b border-slate-100 pb-3">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold tracking-wider text-slate-400 uppercase">
                      Bilateral Session Detail
                    </span>
                    <div className="flex items-center gap-1.5">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                          selectedNodeSession?.status === 'agreed'
                            ? 'bg-emerald-50 text-emerald-700'
                            : selectedNodeSession?.is_paused || selectedNodeSession?.status === 'paused'
                            ? 'bg-amber-100 text-amber-800'
                            : 'bg-blue-50 text-blue-700'
                        }`}
                      >
                        {selectedNodeSession?.status?.toUpperCase()}
                      </span>
                    </div>
                  </div>

                  <h3 className="text-sm font-extrabold text-slate-900 mt-0.5">
                    {selectedNodeSession?.supplier_name || 'Select a Supplier Node'}
                  </h3>

                  <div className="flex items-center justify-between mt-1 text-[11px] text-slate-500">
                    <span>
                      Initial: <strong className="text-slate-700 font-mono">₹{selectedNodeSession?.initial_quote?.toFixed(2)}</strong>
                    </span>
                    <span>→</span>
                    <span>
                      Latest: <strong className="text-blue-700 font-mono">₹{selectedNodeSession?.latest_quote?.toFixed(2)}</strong>
                    </span>
                  </div>

                  {/* Session-Level Action Buttons */}
                  {selectedNodeSession && (
                    <div className="flex items-center gap-1.5 mt-2 pt-2 border-t border-slate-100">
                      <button
                        onClick={() => handleStepSingleSession(selectedNodeSession)}
                        disabled={selectedNodeSession.status === 'agreed'}
                        className="px-2 py-1 rounded-lg bg-blue-50 hover:bg-blue-100 text-blue-700 text-[10px] font-bold transition flex items-center gap-1"
                      >
                        <Play className="w-3 h-3 fill-current" />
                        <span>Step Supplier</span>
                      </button>

                      <button
                        onClick={() => handleToggleSessionPause(selectedNodeSession)}
                        disabled={selectedNodeSession.status === 'agreed'}
                        className={`px-2 py-1 rounded-lg text-[10px] font-bold transition flex items-center gap-1 border ${
                          selectedNodeSession.status === 'agreed'
                            ? 'opacity-40 cursor-not-allowed bg-slate-50 text-slate-400 border-slate-200'
                            : selectedNodeSession.is_paused || selectedNodeSession.status === 'paused'
                            ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                            : 'bg-slate-50 text-slate-700 border-slate-200 hover:bg-slate-100'
                        }`}
                      >
                        <Pause className="w-3 h-3" />
                        <span>
                          {selectedNodeSession.is_paused || selectedNodeSession.status === 'paused' ? 'Resume Session' : 'Pause Session'}
                        </span>
                      </button>

                      <button
                        onClick={() => loadTimelineEvents('session')}
                        className="px-2 py-1 rounded-lg bg-slate-50 hover:bg-slate-100 text-slate-600 text-[10px] font-semibold border border-slate-200 ml-auto"
                        title="View Session Audit Events"
                      >
                        <History className="w-3 h-3" />
                      </button>
                    </div>
                  )}
                </div>

                {/* Message Stream */}
                <div className="flex-1 overflow-y-auto py-3 space-y-2.5 pr-1">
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
                      const isHumanBuyer = msg.sender_type === 'buyer_user';
                      const isBuyerAgent = msg.sender_type === 'buyer_agent';
                      return (
                        <div
                          key={msg.id || mIdx}
                          className={`p-3 rounded-xl text-xs space-y-1.5 ${
                            isHumanBuyer
                              ? 'bg-indigo-50/80 border border-indigo-200 ml-3'
                              : isBuyerAgent
                              ? 'bg-blue-50/70 border border-blue-100 ml-3'
                              : 'bg-slate-50 border border-slate-200/70 mr-3'
                          }`}
                        >
                          <div className="flex items-center justify-between text-[10px]">
                            <div className="flex items-center gap-1.5">
                              <span
                                className={`font-bold flex items-center gap-1 ${
                                  isHumanBuyer ? 'text-indigo-900' : isBuyerAgent ? 'text-blue-800' : 'text-slate-700'
                                }`}
                              >
                                {isHumanBuyer ? (
                                  <>
                                    <UserCheck className="w-3 h-3 text-indigo-600" />
                                    <span>Buyer (Human Intervention)</span>
                                  </>
                                ) : isBuyerAgent ? (
                                  <>
                                    <Bot className="w-3 h-3 text-blue-600" />
                                    <span>Buyer Agent (Autonomous)</span>
                                  </>
                                ) : (
                                  <span>{selectedNodeSession?.supplier_name || 'Supplier'}</span>
                                )}
                              </span>
                              {renderProvenanceBadge(msg)}
                            </div>
                            <span className="text-slate-400 font-mono">R{msg.round_number}</span>
                          </div>

                          <p className="text-slate-700 leading-relaxed text-[11px]">{msg.message_text}</p>

                          {msg.proposed_unit_price && (
                            <div className="text-[11px] font-mono font-bold text-slate-900 pt-1 border-t border-slate-200/40 flex items-center justify-between">
                              <span>Offered: ₹{msg.proposed_unit_price.toFixed(2)}</span>
                              {msg.structured_terms?.lead_time_days && (
                                <span className="text-slate-500 font-normal">Lead: {msg.structured_terms.lead_time_days}d</span>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })
                  )}
                </div>

                {/* Prominent Manual Intervention Button & Quick Counter */}
                <div className="pt-3 border-t border-slate-100 space-y-2">
                  {selectedNodeSession?.status === 'agreed' ? (
                    <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-center space-y-1">
                      <div className="flex items-center justify-center gap-1.5 text-xs font-bold text-emerald-800">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                        <span>Contract Awarded & Finalized</span>
                      </div>
                      <p className="text-[11px] text-emerald-700">
                        Purchase Order issued to {selectedNodeSession.supplier_name}. Negotiation is legally completed.
                      </p>
                    </div>
                  ) : (
                    <>
                      <button
                        onClick={() => {
                          setInterventionError(null);
                          setShowInterventionModal(true);
                        }}
                        className="w-full py-2 rounded-xl bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold shadow-xs flex items-center justify-center gap-2 transition"
                      >
                        <SlidersHorizontal className="w-3.5 h-3.5" />
                        <span>Open Manual Intervention Studio</span>
                      </button>

                      {quickCounterError && (
                        <div className="p-2 rounded-lg bg-red-50 border border-red-200 text-red-700 text-[10px] font-semibold">
                          {quickCounterError}
                        </div>
                      )}

                      <div className="flex items-center gap-2 pt-1">
                        <div className="relative flex-1">
                          <span className="absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400 text-xs">₹</span>
                          <input
                            type="number"
                            step="0.5"
                            value={customCounterPrice}
                            onChange={(e) => {
                              setQuickCounterError(null);
                              setCustomCounterPrice(parseFloat(e.target.value) || 0);
                            }}
                            placeholder="Quick counter..."
                            className="w-full pl-6 pr-2 py-1.5 rounded-lg bg-slate-50 border border-slate-200 text-xs font-mono font-bold text-slate-900 focus:bg-white focus:outline-none"
                          />
                        </div>
                        <button
                          onClick={async () => {
                            if (!selectedNodeSession || !customCounterPrice) return;
                            try {
                              setSubmittingIntervention(true);
                              setQuickCounterError(null);
                              const sId = selectedNodeSession.negotiation_id || selectedNodeSession.id;
                              await api.sendNegotiationCounter(sId, {
                                counter_price: customCounterPrice,
                                resume_option: 'resume_auto',
                              });
                              await loadSessionMessages(sId);
                              if (activeCampaignId) await loadCampaignDetail(activeCampaignId);
                              setActionNotice({
                                type: 'success',
                                text: `Counter ₹${customCounterPrice.toFixed(2)} delivered to ${selectedNodeSession.supplier_name}!`,
                              });
                            } catch (err: any) {
                              const errMsg = err.message || 'Counter failed.';
                              setQuickCounterError(errMsg);
                              setActionNotice({ type: 'error', text: errMsg });
                            } finally {
                              setSubmittingIntervention(false);
                            }
                          }}
                          disabled={submittingIntervention || !customCounterPrice}
                          className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold transition flex items-center gap-1"
                        >
                          <Send className="w-3 h-3" />
                          <span>{submittingIntervention ? '...' : 'Send'}</span>
                        </button>
                      </div>
                    </>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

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
            <div className="flex items-center gap-1.5 text-xs bg-slate-50 p-1 rounded-xl border border-slate-200 flex-wrap">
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
          MODAL: MANUAL INTERVENTION & HUMAN OVERRIDE (PHASE 6)
          ========================================================================= */}
      {showInterventionModal && selectedNodeSession && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-lg w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <span className="text-[10px] font-bold text-blue-600 bg-blue-50 px-2 py-0.5 rounded-full uppercase tracking-wider">
                  Human-in-the-Loop Override
                </span>
                <h3 className="text-base font-extrabold text-slate-900 mt-1">
                  Manual Intervention Studio
                </h3>
                <p className="text-xs text-slate-500">
                  Negotiating directly with: <strong className="text-slate-800">{selectedNodeSession.supplier_name}</strong>
                </p>
              </div>
              <button
                onClick={() => setShowInterventionModal(false)}
                className="w-8 h-8 rounded-lg bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {interventionError && (
              <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs font-semibold rounded-xl">
                {interventionError}
              </div>
            )}

            {selectedNodeSession.status === 'agreed' && (
              <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold rounded-xl">
                Contract Awarded: This negotiation has concluded. Further counteroffers or interventions cannot be dispatched.
              </div>
            )}

            {/* Action Type Selector */}
            <div className="space-y-1">
              <label className="text-xs font-bold text-slate-700 block">Intervention Action Type</label>
              <div className="grid grid-cols-2 gap-2 text-xs">
                {[
                  { id: 'counter' as InterventionActionType, label: 'Counteroffer (Price/Terms)' },
                  { id: 'clarification' as InterventionActionType, label: 'Clarification Request' },
                  { id: 'reject' as InterventionActionType, label: 'Reject Offer (Conclude)' },
                  { id: 'human_review' as InterventionActionType, label: 'Human Review / Escalate' },
                ].map((act) => (
                  <button
                    key={act.id}
                    onClick={() => {
                      setInterventionAction(act.id);
                      if (act.id === 'clarification') {
                        setInterventionMessage(
                          `Technical enquiry: Please verify ISO 9001:2015 certification, RoHS test certificates, and exact dispatch port SLA.`
                        );
                      } else if (act.id === 'reject') {
                        setInterventionMessage(
                          `Commercial rejection: Offered unit price exceeds authorized ceiling and silicon benchmark. Negotiation concluded.`
                        );
                      }
                    }}
                    className={`p-2 rounded-xl text-left font-bold transition border ${
                      interventionAction === act.id
                        ? 'bg-blue-50 border-blue-300 text-blue-800'
                        : 'bg-slate-50 border-slate-200 text-slate-600 hover:bg-slate-100'
                    }`}
                  >
                    {act.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Fields for Counteroffer */}
            {interventionAction === 'counter' && (
              <div className="space-y-3 pt-1 text-xs">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="font-bold text-slate-700 block mb-1">Target Unit Price (₹)</label>
                    <div className="relative">
                      <span className="absolute left-2.5 top-1/2 -translate-y-1/2 text-slate-400 font-bold">₹</span>
                      <input
                        type="number"
                        step="0.5"
                        value={customCounterPrice}
                        onChange={(e) => setCustomCounterPrice(parseFloat(e.target.value) || 0)}
                        className="w-full pl-6 pr-2 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-mono font-bold text-slate-900 focus:bg-white focus:outline-none"
                      />
                    </div>
                  </div>

                  <div>
                    <label className="font-bold text-slate-700 block mb-1">Payment Terms</label>
                    <select
                      value={interventionPaymentTerms}
                      onChange={(e) => setInterventionPaymentTerms(e.target.value)}
                      className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-semibold text-slate-700 focus:bg-white focus:outline-none"
                    >
                      <option value="Net 30">Net 30</option>
                      <option value="Net 45">Net 45</option>
                      <option value="Net 60">Net 60</option>
                      <option value="Advance 15%">Advance 15%</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="font-bold text-slate-700 block mb-1">Transit SLA (Days)</label>
                    <input
                      type="number"
                      value={interventionLeadDays}
                      onChange={(e) => setInterventionLeadDays(parseInt(e.target.value) || 7)}
                      className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-mono font-bold text-slate-900 focus:bg-white focus:outline-none"
                    />
                  </div>

                  {/* Policy Validation Card */}
                  <div className="p-2 rounded-xl bg-slate-50 border border-slate-200 flex flex-col justify-center">
                    <span className="text-[10px] text-slate-400 font-bold">Policy Compliance Check</span>
                    <div className="flex items-center justify-between mt-0.5">
                      <span className="font-mono font-bold text-slate-800">
                        {interventionPolicyCheck.discountPct}% Discount
                      </span>
                      <span
                        className={`px-1.5 py-0.2 rounded text-[10px] font-bold ${
                          interventionPolicyCheck.allowed
                            ? 'bg-emerald-100 text-emerald-800'
                            : 'bg-rose-100 text-rose-800'
                        }`}
                      >
                        {interventionPolicyCheck.allowed ? 'Within Mandate' : 'Exceeds Ceiling'}
                      </span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Custom Human Message Text */}
            <div className="text-xs">
              <label className="font-bold text-slate-700 block mb-1">Human Buyer Message (Preserved in Transcript)</label>
              <textarea
                rows={3}
                value={interventionMessage}
                onChange={(e) => setInterventionMessage(e.target.value)}
                className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs focus:bg-white focus:outline-none leading-relaxed"
                placeholder="Enter customized commercial or technical instructions..."
              />
            </div>

            {/* Action on Submit (Resume Option) */}
            <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 space-y-1.5 text-xs">
              <span className="font-bold text-slate-700 block">Agent Execution Mode After Submit</span>
              <div className="space-y-1">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="radio"
                    name="resume_opt"
                    checked={interventionResumeOption === 'resume_auto'}
                    onChange={() => setInterventionResumeOption('resume_auto')}
                    className="text-blue-600"
                  />
                  <span className="text-slate-800 font-medium">
                    Deliver message & immediately resume multi-agent loop
                  </span>
                </label>
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="radio"
                    name="resume_opt"
                    checked={interventionResumeOption === 'keep_paused'}
                    onChange={() => setInterventionResumeOption('keep_paused')}
                    className="text-blue-600"
                  />
                  <span className="text-slate-800 font-medium">
                    Deliver message & keep automation paused (manual review mode)
                  </span>
                </label>
              </div>
            </div>

            <div className="pt-3 border-t border-slate-100 flex items-center justify-end gap-2.5">
              <button
                onClick={() => setShowInterventionModal(false)}
                className="px-4 py-2 rounded-xl border border-slate-200 text-slate-700 text-xs font-semibold hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                onClick={handleExecuteIntervention}
                disabled={submittingIntervention || selectedNodeSession.status === 'agreed'}
                className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-bold shadow-xs flex items-center gap-1.5"
              >
                <Send className="w-3.5 h-3.5" />
                <span>
                  {submittingIntervention
                    ? 'Dispatching...'
                    : selectedNodeSession.status === 'agreed'
                    ? 'Deal Concluded'
                    : 'Dispatch Intervention'}
                </span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* =========================================================================
          MODAL: AUTHORITATIVE EVENT TIMELINE (PHASE 8)
          ========================================================================= */}
      {showTimelineModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-3xl max-w-2xl w-full p-6 shadow-2xl flex flex-col h-[700px] space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div>
                <span className="text-[10px] font-bold text-blue-600 bg-blue-50 px-2 py-0.5 rounded-full uppercase tracking-wider">
                  PostgreSQL Event Ledger
                </span>
                <h3 className="text-base font-extrabold text-slate-900 mt-1">Authoritative Negotiation Events</h3>
                <p className="text-xs text-slate-500">
                  Chronological, non-simulated lifecycle transitions recorded in Supabase.
                </p>
              </div>
              <button
                onClick={() => setShowTimelineModal(false)}
                className="w-8 h-8 rounded-lg bg-slate-100 hover:bg-slate-200 flex items-center justify-center text-slate-600"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Filter Toggle */}
            <div className="flex items-center gap-2 text-xs">
              <button
                onClick={() => loadTimelineEvents('campaign')}
                className={`px-3 py-1.5 rounded-lg font-bold transition border ${
                  timelineScope === 'campaign'
                    ? 'bg-blue-50 border-blue-300 text-blue-800'
                    : 'bg-white border-slate-200 text-slate-600'
                }`}
              >
                All Campaign Events ({timelineEvents.length})
              </button>
              {selectedNodeSession && (
                <button
                  onClick={() => loadTimelineEvents('session')}
                  className={`px-3 py-1.5 rounded-lg font-bold transition border ${
                    timelineScope === 'session'
                      ? 'bg-blue-50 border-blue-300 text-blue-800'
                      : 'bg-white border-slate-200 text-slate-600'
                  }`}
                >
                  {selectedNodeSession.supplier_name} Session Events
                </button>
              )}
            </div>

            {/* Timeline Stream */}
            <div className="flex-1 overflow-y-auto py-2 space-y-3">
              {loadingTimeline ? (
                <div className="p-12 text-center text-slate-400 text-xs flex flex-col items-center justify-center space-y-2">
                  <RefreshCw className="w-6 h-6 animate-spin text-blue-600" />
                  <span>Querying Supabase Event Ledger...</span>
                </div>
              ) : timelineEvents.length === 0 ? (
                <div className="p-12 text-center text-slate-400 text-xs">
                  No negotiation events recorded yet.
                </div>
              ) : (
                timelineEvents.map((ev, eIdx) => {
                  return (
                    <div
                      key={ev.id || eIdx}
                      className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/50 space-y-1.5 text-xs"
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <span className="px-2 py-0.5 rounded font-mono font-bold text-[10px] bg-blue-100 text-blue-800">
                            {ev.event_type}
                          </span>
                          {ev.round_number && (
                            <span className="text-slate-500 font-mono text-[11px]">Round {ev.round_number}</span>
                          )}
                          <span
                            className={`px-1.5 py-0.5 rounded text-[10px] font-medium border ${
                              ev.provenance === 'authorized_supplier_portal' || ev.actor_type === 'seller_user'
                                ? 'bg-purple-100 text-purple-800 border-purple-200'
                                : ev.provenance === 'verified_connected_channel'
                                ? 'bg-emerald-100 text-emerald-800 border-emerald-200'
                                : ev.provenance === 'human_buyer_override' || ev.actor_type === 'buyer_user'
                                ? 'bg-indigo-100 text-indigo-800 border-indigo-200'
                                : ev.provenance === 'internal_system_event' || ev.actor_type === 'system'
                                ? 'bg-slate-100 text-slate-700 border-slate-200'
                                : 'bg-amber-100 text-amber-800 border-amber-200'
                            }`}
                          >
                            {ev.provenance_label || (ev.is_simulated ? 'Simulated Demo' : 'Live System')}
                          </span>
                        </div>
                        <span className="text-[10px] text-slate-400">
                          {ev.created_at ? new Date(ev.created_at).toLocaleTimeString() : ''}
                        </span>
                      </div>

                      <div className="text-slate-800 font-medium text-[11px]">
                        Actor: <strong className="text-slate-900">{ev.actor}</strong> ({ev.actor_type})
                      </div>

                      {ev.payload && Object.keys(ev.payload).length > 0 && (
                        <div className="bg-white p-2 rounded-lg border border-slate-200/80 font-mono text-[10px] text-slate-700">
                          {Object.entries(ev.payload).map(([k, v]) => (
                            <div key={k} className="truncate">
                              <span className="text-slate-400">{k}:</span>{' '}
                              <span className="font-bold text-slate-900">{String(v)}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>

            <div className="pt-3 border-t border-slate-100 flex items-center justify-end">
              <button
                onClick={() => setShowTimelineModal(false)}
                className="px-4 py-2 rounded-xl bg-slate-900 text-white text-xs font-bold"
              >
                Close Ledger
              </button>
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
              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/70 space-y-2">
                <span className="font-bold text-slate-900 block text-sm">1. Commercial Terms & Pricing</span>
                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div>
                    <span className="text-slate-400">Offered Unit Price:</span>
                    <div className="font-mono font-bold text-sm text-slate-900">
                      ₹{selectedSupplierForDrawer.unit_price.toFixed(2)}
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400">Estimated Landed Cost:</span>
                    <div className="font-mono font-bold text-sm text-blue-700">
                      ₹{selectedSupplierForDrawer.landed_cost_unit.toFixed(2)}
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400">Minimum Order Qty (MOQ):</span>
                    <div className="font-mono text-slate-800">
                      {selectedSupplierForDrawer.moq.toLocaleString()} pcs
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400">Payment Terms:</span>
                    <div className="font-semibold text-slate-800">{selectedSupplierForDrawer.payment_terms}</div>
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/70 space-y-2">
                <span className="font-bold text-slate-900 block text-sm">2. Capacity & Logistics SLA</span>
                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div>
                    <span className="text-slate-400">Stock on Hand:</span>
                    <div className="font-mono text-slate-800">
                      {selectedSupplierForDrawer.stock_on_hand.toLocaleString()} units
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400">Monthly Capacity:</span>
                    <div className="font-mono text-slate-800">
                      {selectedSupplierForDrawer.monthly_capacity.toLocaleString()} units/mo
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400">Transit Duration:</span>
                    <div className="text-slate-800 font-semibold">
                      {selectedSupplierForDrawer.transit_days} business days
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400">Total Lead Time:</span>
                    <div className="text-slate-800 font-semibold">
                      {selectedSupplierForDrawer.total_lead_time_days} days to Chennai Hub
                    </div>
                  </div>
                </div>
              </div>

              <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/70 space-y-2">
                <span className="font-bold text-slate-900 block text-sm">3. Quality Audits & Certifications</span>
                <div className="grid grid-cols-2 gap-3 pt-1">
                  <div>
                    <span className="text-slate-400">Quality Score:</span>
                    <div className="font-bold text-emerald-700">{selectedSupplierForDrawer.quality_rating}% Rating</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Delivery Reliability (OTIF):</span>
                    <div className="font-bold text-emerald-700">
                      {(selectedSupplierForDrawer.reliability_score * 100).toFixed(0)}% OTIF
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-400">Historical Defect Rate:</span>
                    <div className="font-mono text-slate-800">{selectedSupplierForDrawer.defect_rate_ppm} PPM</div>
                  </div>
                  <div>
                    <span className="text-slate-400">Warranty Coverage:</span>
                    <div className="text-slate-800 font-semibold">
                      {selectedSupplierForDrawer.warranty_months} Months Full Replacement
                    </div>
                  </div>
                </div>
                <div className="pt-2">
                  <span className="text-slate-400 block mb-1">Audited Certifications:</span>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedSupplierForDrawer.certifications.map((cert) => (
                      <span
                        key={cert}
                        className="px-2 py-0.5 rounded bg-white border border-slate-200 text-slate-700 text-[11px] font-semibold"
                      >
                        {cert}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 text-[11px] flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-600 shrink-0" />
                <span>Verified Indian MSME / Tier-1 Supplier. All communications audited and logged in Supabase RLS.</span>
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
                    onChange={(e) =>
                      setNewCampaignForm({ ...newCampaignForm, target_quantity: parseInt(e.target.value) || 10000 })
                    }
                    className="w-full px-3 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs font-mono focus:bg-white focus:outline-none"
                  />
                </div>
                <div>
                  <label className="font-bold text-slate-700 block mb-1">Target Unit Price (₹)</label>
                  <input
                    type="number"
                    step="5"
                    value={newCampaignForm.target_unit_price}
                    onChange={(e) =>
                      setNewCampaignForm({ ...newCampaignForm, target_unit_price: parseFloat(e.target.value) || 800 })
                    }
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
                  {selectedNodeSession?.supplier_name || 'Selected Supplier'} • Complete Turn-by-Turn History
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
                .filter((m) => m.message_text?.toLowerCase().includes(transcriptSearch.toLowerCase()))
                .map((msg, idx) => (
                  <div key={idx} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/50 space-y-1.5 text-xs">
                    <div className="flex items-center justify-between font-bold text-slate-800">
                      <div className="flex items-center gap-1.5">
                        <span>
                          {msg.sender_type.toUpperCase()} ({msg.message_type})
                        </span>
                        {renderProvenanceBadge(msg)}
                      </div>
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
