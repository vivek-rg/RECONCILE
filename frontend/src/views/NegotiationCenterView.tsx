import React, { useState, useEffect } from 'react';
import {
  CheckCircle2,
  ShieldCheck,
  Send,
  AlertCircle,
  Calendar,
  Layers,
  Plus,
  RefreshCw,
  Lock,
  Building,
  Check,
  X,
} from 'lucide-react';
import { api } from '../api/client';
import {
  NegotiationCampaign,
  CampaignOverviewData,
  NegotiationSummaryItem,
  NegotiationMessageItem,
  ScheduledSourcingReviewItem,
  CreateCampaignPayload,
} from '../types';
import { InfoTooltip } from '../components/InfoTooltip';

interface NegotiationCenterViewProps {
  initialQuotationId?: string | null;
}

export const NegotiationCenterView: React.FC<NegotiationCenterViewProps> = () => {
  // Campaign State
  const [campaigns, setCampaigns] = useState<NegotiationCampaign[]>([]);
  const [selectedCampaignId, setSelectedCampaignId] = useState<string | null>(null);
  const [campaignDetail, setCampaignDetail] = useState<CampaignOverviewData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [approving, setApproving] = useState<boolean>(false);

  // Selected Supplier & Conversation Drawer
  const [activeSession, setActiveSession] = useState<NegotiationSummaryItem | null>(null);
  const [messages, setMessages] = useState<NegotiationMessageItem[]>([]);
  const [loadingMessages, setLoadingMessages] = useState<boolean>(false);
  const [counterPrice, setCounterPrice] = useState<number>(0);
  const [counterText, setCounterText] = useState<string>('');
  const [submittingCounter, setSubmittingCounter] = useState<boolean>(false);
  const [actionNotice, setActionNotice] = useState<{ type: 'success' | 'error' | 'warning'; text: string } | null>(null);

  // Modals
  const [showNewCampaignModal, setShowNewCampaignModal] = useState<boolean>(false);
  const [showScheduleModal, setShowScheduleModal] = useState<boolean>(false);

  // Sourcing Components for Campaign Creation
  const [componentsList, setComponentsList] = useState<any[]>([]);
  const [destinationsList, setDestinationsList] = useState<any[]>([]);
  const [newCampaignForm, setNewCampaignForm] = useState<CreateCampaignPayload>({
    name: 'Q4 2026 Smartphone AMOLED Display Campaign',
    component_id: '',
    target_quantity: 25000,
    destination_hub: 'Chennai Logistics Park & Sriperumbudur Facility',
    target_unit_price: 3500.0,
    max_acceptable_landed_cost: 4100.0,
    permitted_negotiation_range_pct: 15.0,
    allow_supplier_splitting: false,
    selected_supplier_ids: [],
  });
  const [eligibleSuppliers, setEligibleSuppliers] = useState<any[]>([]);
  const [creatingCampaign, setCreatingCampaign] = useState<boolean>(false);

  // Scheduled Reviews State
  const [scheduledReviews, setScheduledReviews] = useState<ScheduledSourcingReviewItem[]>([]);
  const [newReviewCadence, setNewReviewCadence] = useState<'monthly' | 'quarterly'>('monthly');
  const [newReviewName, setNewReviewName] = useState<string>('Monthly AMOLED Display Market Refresh');
  const [creatingReview, setCreatingReview] = useState<boolean>(false);

  useEffect(() => {
    loadInitialData();
  }, []);

  useEffect(() => {
    if (selectedCampaignId) {
      loadCampaignDetail(selectedCampaignId);
    }
  }, [selectedCampaignId]);

  useEffect(() => {
    if (activeSession) {
      loadSessionMessages(activeSession.negotiation_id || activeSession.id);
      setCounterPrice(Math.round((activeSession.latest_quote || activeSession.initial_quote) * 0.96 * 100) / 100);
      setCounterText(
        `Apex Mobile requests volume pricing consideration for batch size ${campaignDetail?.campaign?.target_quantity || 25000} units. Target delivery window: 14 business days to ${campaignDetail?.campaign?.destination_hub || 'Chennai Hub'}.`
      );
    }
  }, [activeSession]);

  const loadInitialData = async () => {
    try {
      setLoading(true);
      const [comps, dests, campRes, schedRes] = await Promise.all([
        api.getSourcingComponents().catch(() => []),
        api.getSourcingDestinations().catch(() => []),
        api.getCampaigns().catch(() => ({ campaigns: [] })),
        api.getScheduledReviews().catch(() => []),
      ]);

      setComponentsList(comps || []);
      setDestinationsList(dests || []);
      setScheduledReviews(schedRes || []);

      const list = campRes.campaigns || [];
      setCampaigns(list);

      if (list.length > 0) {
        setSelectedCampaignId(list[0].id);
      } else if (comps.length > 0) {
        // Pre-fill form if no campaigns exist
        setNewCampaignForm((prev) => ({
          ...prev,
          component_id: comps[0].id,
          target_unit_price: comps[0].target_unit_price,
          max_acceptable_landed_cost: comps[0].target_unit_price * 1.2,
        }));
      }
    } catch (err) {
      console.error('Error loading initial negotiation data:', err);
    } finally {
      setLoading(false);
    }
  };

  const loadCampaignDetail = async (campaignId: string) => {
    try {
      const data = await api.getCampaignDetail(campaignId);
      setCampaignDetail(data);
      if (data.suppliers && data.suppliers.length > 0) {
        if (!activeSession || !data.suppliers.some((s) => s.id === activeSession.id)) {
          setActiveSession(data.suppliers[0]);
        }
      } else {
        setActiveSession(null);
      }
    } catch (err) {
      console.error('Failed to load campaign detail:', err);
    }
  };

  const loadSessionMessages = async (negotiationId: string) => {
    try {
      setLoadingMessages(true);
      const res = await api.getNegotiationMessages(negotiationId);
      setMessages(res.messages || []);
    } catch (err) {
      console.error('Failed to load negotiation messages:', err);
    } finally {
      setLoadingMessages(false);
    }
  };

  const handleApproveCampaign = async () => {
    if (!selectedCampaignId) return;
    try {
      setApproving(true);
      setActionNotice(null);
      const res = await api.approveCampaign(selectedCampaignId);
      setActionNotice({
        type: 'success',
        text: `Campaign Approved! External quotation requests and initial agent quotes dispatched across ${res.created_sessions?.length || 5} competing suppliers.`,
      });
      await loadCampaignDetail(selectedCampaignId);
      const campRes = await api.getCampaigns();
      setCampaigns(campRes.campaigns || []);
    } catch (err: any) {
      setActionNotice({ type: 'error', text: `Approval failed: ${err.message || 'Unknown error'}` });
    } finally {
      setApproving(false);
    }
  };

  const handleSendCounter = async () => {
    if (!activeSession) return;
    try {
      setSubmittingCounter(true);
      setActionNotice(null);
      const res = await api.sendNegotiationCounter(activeSession.negotiation_id || activeSession.id, {
        counter_price: Number(counterPrice),
        message_text: counterText,
      });

      if (res.status === 'escalated_to_human') {
        setActionNotice({
          type: 'warning',
          text: `Policy Limit Reached: ${res.message || 'Exceeds authorized buyer concession threshold.'}`,
        });
      } else {
        setActionNotice({
          type: 'success',
          text: `Round ${res.round_number} complete! ${activeSession.supplier_name} responded (${res.response_type || 'COUNTER'}). New Quote: ₹${(res.supplier_offered_price || counterPrice).toFixed(2)}/unit.`,
        });
      }

      await Promise.all([
        loadSessionMessages(activeSession.negotiation_id || activeSession.id),
        loadCampaignDetail(selectedCampaignId!),
      ]);
    } catch (err: any) {
      setActionNotice({ type: 'error', text: `Counteroffer failed: ${err.message}` });
    } finally {
      setSubmittingCounter(false);
    }
  };

  const handleAcceptDeal = async (supplier: NegotiationSummaryItem) => {
    const confirm = window.confirm(
      `Confirm final contract award to ${supplier.supplier_name} at ₹${supplier.latest_quote || supplier.initial_quote}/unit? This will generate Purchase Order draft and record auditable Decision Ledger trace.`
    );
    if (!confirm) return;

    try {
      setActionNotice(null);
      const res = await api.acceptNegotiationDeal(supplier.negotiation_id || supplier.id, {
        agreed_price: supplier.latest_quote || supplier.initial_quote,
        quantity: campaignDetail?.campaign?.target_quantity || 25000,
        delivery_days: supplier.lead_time_days || 7,
      });

      setActionNotice({
        type: 'success',
        text: `Deal Accepted! Purchase Order #${res.po_number} generated for total ₹${res.total_amount?.toLocaleString('en-IN')}. Immutable decision hash logged to Supabase.`,
      });

      await Promise.all([
        loadSessionMessages(supplier.negotiation_id || supplier.id),
        loadCampaignDetail(selectedCampaignId!),
      ]);
    } catch (err: any) {
      setActionNotice({ type: 'error', text: `Deal acceptance failed: ${err.message}` });
    }
  };

  const handleComponentSelectForNewCampaign = async (compId: string) => {
    const comp = componentsList.find((c) => c.id === compId);
    if (!comp) return;

    setNewCampaignForm((prev) => ({
      ...prev,
      component_id: compId,
      name: `Q4 2026 ${comp.name} Strategic Sourcing Campaign`,
      target_unit_price: comp.target_unit_price,
      max_acceptable_landed_cost: Math.round(comp.target_unit_price * 1.25 * 100) / 100,
    }));

    try {
      const searchRes = await api.searchSourcingSuppliers({
        component_id: compId,
        quantity: 25000,
        destination_hub: newCampaignForm.destination_hub,
      });
      const eligible = (searchRes.suppliers || []).filter((r: any) => r.is_eligible);
      setEligibleSuppliers(eligible);
      setNewCampaignForm((prev) => ({
        ...prev,
        selected_supplier_ids: eligible.slice(0, 5).map((e: any) => e.supplier.id),
      }));
    } catch (err) {
      console.error('Failed to fetch eligible suppliers:', err);
    }
  };

  const handleCreateCampaignSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCampaignForm.component_id || newCampaignForm.selected_supplier_ids.length === 0) {
      alert('Please select a component and at least one competing supplier organization.');
      return;
    }

    try {
      setCreatingCampaign(true);
      const res = await api.createCampaign(newCampaignForm);
      setShowNewCampaignModal(false);
      setActionNotice({
        type: 'success',
        text: `Campaign '${res.name}' created in Supabase! Review and approve recipient list to launch multi-agent negotiation.`,
      });

      const campRes = await api.getCampaigns();
      setCampaigns(campRes.campaigns || []);
      setSelectedCampaignId(res.id || res.campaign_id);
    } catch (err: any) {
      alert(`Campaign creation failed: ${err.message}`);
    } finally {
      setCreatingCampaign(false);
    }
  };

  const handleCreateScheduledReviewSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      setCreatingReview(true);
      await api.createScheduledReview({
        name: newReviewName,
        cadence: newReviewCadence,
        component_id: campaignDetail?.campaign?.component_id || null,
        baseline_unit_price: campaignDetail?.campaign?.target_unit_price || 3500.0,
        target_quantity: campaignDetail?.campaign?.target_quantity || 25000,
      });

      setShowScheduleModal(false);
      setActionNotice({
        type: 'success',
        text: `Automated ${newReviewCadence} sourcing refresh review configured successfully in Supabase.`,
      });

      const updatedReviews = await api.getScheduledReviews();
      setScheduledReviews(updatedReviews || []);
    } catch (err: any) {
      alert(`Scheduled review creation failed: ${err.message}`);
    } finally {
      setCreatingReview(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center p-24 text-slate-500 font-sans text-sm space-y-4">
        <RefreshCw className="w-8 h-8 animate-spin text-sky-600" />
        <p className="font-medium text-slate-600">Connecting to authoritative Supabase multi-agent negotiation workspace...</p>
      </div>
    );
  }

  const currentCampaign = campaignDetail?.campaign;
  const metrics = campaignDetail?.overview_metrics;
  const supplierRows = campaignDetail?.suppliers || [];

  return (
    <div className="space-y-6">
      {/* Top Controls: Campaign Selector & Actions */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white p-4 rounded-2xl border border-slate-200/80 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-xl bg-sky-50 border border-sky-100 text-sky-600">
            <Layers className="w-5 h-5" />
          </div>
          <div>
            <div className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider">Active Sourcing Campaign</div>
            <select
              value={selectedCampaignId || ''}
              onChange={(e) => setSelectedCampaignId(e.target.value)}
              className="bg-slate-50 border border-slate-200 rounded-lg px-3 py-1.5 text-sm font-semibold text-slate-800 focus:outline-none focus:border-sky-500 focus:bg-white mt-0.5 cursor-pointer"
            >
              {campaigns.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.status.toUpperCase()})
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            onClick={() => setShowScheduleModal(true)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-50 hover:bg-slate-100 text-slate-700 border border-slate-200 text-xs font-semibold transition shadow-xs"
          >
            <Calendar className="w-4 h-4 text-sky-600" />
            Scheduled Reviews ({scheduledReviews.length})
          </button>
          <button
            onClick={() => {
              if (componentsList.length > 0) {
                handleComponentSelectForNewCampaign(componentsList[0].id);
              }
              setShowNewCampaignModal(true);
            }}
            className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold shadow-xs transition"
          >
            <Plus className="w-4 h-4" />
            New Sourcing Campaign
          </button>
        </div>
      </div>

      {actionNotice && (
        <div
          className={`p-4 rounded-xl flex items-center justify-between gap-3 text-sm font-medium border ${
            actionNotice.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : actionNotice.type === 'warning'
              ? 'bg-amber-50 border-amber-200 text-amber-800'
              : 'bg-rose-50 border-rose-200 text-rose-800'
          }`}
        >
          <div className="flex items-center gap-3">
            {actionNotice.type === 'success' ? (
              <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0" />
            ) : (
              <AlertCircle className="w-5 h-5 text-amber-600 shrink-0" />
            )}
            <span>{actionNotice.text}</span>
          </div>
          <button onClick={() => setActionNotice(null)} className="text-slate-400 hover:text-slate-600 p-1">
            <X className="w-4 h-4" />
          </button>
        </div>
      )}

      {/* Human Approval Gate Alert if Campaign in Draft */}
      {currentCampaign && currentCampaign.status === 'draft' && (
        <div className="p-5 rounded-2xl bg-amber-50 border border-amber-200 shadow-xs flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start gap-3.5">
            <div className="p-2.5 rounded-xl bg-amber-100 text-amber-800 border border-amber-200">
              <Lock className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-amber-950 text-base">Campaign Approval Gate Required</h3>
              <p className="text-amber-800 text-xs mt-1 max-w-2xl leading-relaxed">
                Procurement policy requires explicit human buyer sign-off before RFQ quotation requests and autonomous
                negotiation sessions are dispatched to the selected {metrics?.total_suppliers_targeted || 5} supplier
                organizations.
              </p>
            </div>
          </div>
          <button
            onClick={handleApproveCampaign}
            disabled={approving}
            className="px-5 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-semibold text-xs tracking-wide shadow-xs flex items-center justify-center gap-2 shrink-0 transition"
          >
            {approving ? (
              <RefreshCw className="w-4 h-4 animate-spin" />
            ) : (
              <Check className="w-4 h-4" />
            )}
            Approve & Dispatch Campaign
          </button>
        </div>
      )}

      {/* Campaign Overview Banner */}
      {currentCampaign && (
        <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-sm">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6 pb-6 border-b border-slate-100">
            <div>
              <div className="flex items-center gap-2.5 mb-2">
                <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-sky-50 text-sky-700 border border-sky-100">
                  {currentCampaign.component_category || 'Hardware'}
                </span>
                <span className="text-xs text-slate-500 font-mono">
                  Target: {currentCampaign.target_quantity?.toLocaleString('en-IN')} units • Hub: {currentCampaign.destination_hub}
                </span>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider ${
                    currentCampaign.status === 'active'
                      ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                      : currentCampaign.status === 'completed'
                      ? 'bg-sky-50 text-sky-700 border border-sky-200'
                      : 'bg-amber-50 text-amber-700 border border-amber-200'
                  }`}
                >
                  {currentCampaign.status}
                </span>
              </div>
              <h1 className="text-2xl font-bold text-slate-900 tracking-tight">{currentCampaign.name}</h1>
              <p className="text-slate-500 text-xs mt-1">
                Authoritative Supabase database state. Groq LLM assists commercial phrasing while margins and landed costs
                are governed deterministically in INR (₹).
              </p>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-slate-500">Target Unit Price</span>
                  <InfoTooltip
                    title="Target Unit Price"
                    content="Pre-approved target unit purchase price (INR) set by the procurement mandate."
                    formula="Mandate Target = Baseline Cost - Negotiated Stretch Target"
                    source="Procurement Strategy Settings"
                  />
                </div>
                <div className="text-lg font-mono font-bold text-slate-900 mt-1">
                  ₹{currentCampaign.target_unit_price?.toFixed(2)}
                </div>
              </div>
              <div className="p-3.5 rounded-xl bg-slate-50 border border-slate-200/80">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-slate-500">Max Landed Cost</span>
                  <InfoTooltip
                    title="Max Acceptable Landed Cost"
                    content="Ceiling unit landed cost (INR) including freight, packaging, and 18% GST beyond which agent will reject or escalate."
                    formula="Ex-Factory Ceiling + Freight + Tax Buffer"
                    source="Company Risk & Cost Policy"
                  />
                </div>
                <div className="text-lg font-mono font-bold text-slate-700 mt-1">
                  ₹{currentCampaign.max_acceptable_landed_cost?.toFixed(2)}
                </div>
              </div>
              <div className="p-3.5 rounded-xl bg-emerald-50/70 border border-emerald-200">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-emerald-800">Best Landed Cost</span>
                  <InfoTooltip
                    title="Best Landed Cost"
                    content="Lowest verified unit landed cost (INR) attained across all competing supplier rounds in this campaign."
                    formula="Min(Ex-Factory Quote + National Highway Freight + 18% GST)"
                    source="Live Supabase Negotiation Quotes"
                  />
                </div>
                <div className="text-lg font-mono font-bold text-emerald-700 mt-1">
                  ₹{metrics?.best_landed_cost?.toFixed(2) || '0.00'}
                </div>
              </div>
              <div className="p-3.5 rounded-xl bg-sky-50/70 border border-sky-200">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold text-sky-800">Projected Savings</span>
                  <InfoTooltip
                    title="Projected Savings"
                    content="Total cost reduction (INR) achieved compared to baseline unit price across the entire batch."
                    formula="(Baseline Unit Price - Best Landed Cost) × Target Quantity"
                    source="Financial Sourcing Audit Model"
                  />
                </div>
                <div className="text-lg font-mono font-bold text-sky-700 mt-1">
                  ₹{(metrics?.total_savings_identified || 0).toLocaleString('en-IN')}
                </div>
              </div>
            </div>
          </div>

          {/* Operational Progress Counts */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-4 pt-4 text-xs font-mono">
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-slate-400" />
              <span className="text-slate-500">Targeted:</span>
              <span className="text-slate-900 font-bold">{metrics?.total_suppliers_targeted || 0}</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-sky-500" />
              <span className="text-slate-500">RFQs Dispatched:</span>
              <span className="text-slate-900 font-bold">{metrics?.requests_sent || 0}</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-cyan-600" />
              <span className="text-slate-500">Quotes Received:</span>
              <span className="text-slate-900 font-bold">{metrics?.responses_received || 0}</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-amber-500" />
              <span className="text-slate-500">Active Counters:</span>
              <span className="text-slate-900 font-bold">{metrics?.counteroffers_pending || 0}</span>
            </div>
            <div className="flex items-center gap-2">
              <div className="w-2.5 h-2.5 rounded-full bg-emerald-500" />
              <span className="text-slate-500">Deals Finalized:</span>
              <span className="text-slate-900 font-bold">{metrics?.agreed_deals || 0}</span>
            </div>
          </div>
        </div>
      )}

      {/* Main Workspace: Competing Suppliers Table + Focus Conversation Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Table: Competing Suppliers */}
        <div className="lg:col-span-7 space-y-4">
          <div className="bg-white border border-slate-200/80 rounded-2xl overflow-hidden shadow-sm">
            <div className="p-4 border-b border-slate-100 flex items-center justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <Building className="w-4 h-4 text-sky-600" />
                  Competing Supplier Offers ({supplierRows.length})
                </h2>
                <p className="text-slate-500 text-xs">
                  Real-time quotes, landed costs, and deterministic rankings from Supabase.
                </p>
              </div>
              <span className="text-[11px] font-mono text-slate-400">
                Sorted by lowest landed cost
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50/80 text-slate-600 font-semibold text-[11px] border-b border-slate-200/80">
                  <tr>
                    <th className="p-3">Supplier Organization</th>
                    <th className="p-3">Initial Quote</th>
                    <th className="p-3">Latest Offer</th>
                    <th className="p-3">Landed Cost</th>
                    <th className="p-3">Round</th>
                    <th className="p-3">Status</th>
                    <th className="p-3 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {supplierRows.map((s) => {
                    const isSelected = activeSession && (activeSession.id === s.id || activeSession.negotiation_id === s.negotiation_id);
                    return (
                      <tr
                        key={s.id || s.negotiation_id}
                        onClick={() => setActiveSession(s)}
                        className={`cursor-pointer transition ${
                          isSelected
                            ? 'bg-sky-50/50 border-l-4 border-sky-600'
                            : 'hover:bg-slate-50/80'
                        }`}
                      >
                        <td className="p-3">
                          <div className="font-bold text-slate-900 flex items-center gap-1.5">
                            {s.supplier_name}
                            {s.is_simulated ? (
                              <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 text-slate-600 border border-slate-200">
                                Simulated Agent
                              </span>
                            ) : (
                              <span className="px-1.5 py-0.5 rounded text-[10px] bg-emerald-50 text-emerald-700 border border-emerald-200">
                                Verified Channel
                              </span>
                            )}
                          </div>
                          <div className="text-[11px] text-slate-500 mt-0.5">
                            {s.city ? `${s.city}, ${s.country}` : s.country} • Quality: {s.quality_rating}% • OTIF: {s.otif_percent}%
                          </div>
                        </td>
                        <td className="p-3 font-mono text-slate-500">
                          ₹{s.initial_quote?.toFixed(2)}
                        </td>
                        <td className="p-3 font-mono font-bold text-slate-900">
                          ₹{s.latest_quote?.toFixed(2)}
                          {s.discount_percent > 0 && (
                            <span className="text-emerald-600 text-[10px] ml-1 font-semibold">
                              (-{s.discount_percent}%)
                            </span>
                          )}
                        </td>
                        <td className="p-3 font-mono font-bold text-sky-700">
                          ₹{s.landed_cost?.toFixed(2)}
                        </td>
                        <td className="p-3 font-mono text-slate-600">
                          R{s.current_round}/{s.max_rounds}
                        </td>
                        <td className="p-3">
                          <span
                            className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                              s.status === 'agreed'
                                ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                : s.status === 'escalated_to_human'
                                ? 'bg-amber-50 text-amber-700 border border-amber-200'
                                : s.status === 'rejected'
                                ? 'bg-rose-50 text-rose-700 border border-rose-200'
                                : 'bg-sky-50 text-sky-700 border border-sky-200'
                            }`}
                          >
                            {s.status.replace(/_/g, ' ')}
                          </span>
                        </td>
                        <td className="p-3 text-right">
                          {s.status === 'agreed' ? (
                            <span className="text-emerald-700 text-xs font-semibold flex items-center justify-end gap-1">
                              <CheckCircle2 className="w-4 h-4" /> Awarded
                            </span>
                          ) : (
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                handleAcceptDeal(s);
                              }}
                              className="px-2.5 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-semibold shadow-xs transition"
                            >
                              Award Deal
                            </button>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                  {supplierRows.length === 0 && (
                    <tr>
                      <td colSpan={7} className="p-8 text-center text-slate-400">
                        No competing suppliers found for this campaign.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Right Panel: Focused Conversation & Counteroffer Drawer */}
        <div className="lg:col-span-5 space-y-4">
          {activeSession ? (
            <div className="bg-white border border-slate-200/80 rounded-2xl p-5 shadow-sm space-y-4">
              <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-slate-900 text-base">{activeSession.supplier_name}</h3>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                      Round {activeSession.current_round} of {activeSession.max_rounds}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500 mt-0.5">
                    Lead time: {activeSession.lead_time_days} days • Payment: {activeSession.payment_terms}
                  </div>
                </div>

                <div className="text-right">
                  <div className="text-[11px] text-slate-400">Current Quote</div>
                  <div className="text-lg font-mono font-bold text-emerald-700">
                    ₹{activeSession.latest_quote?.toFixed(2)}
                  </div>
                </div>
              </div>

              {/* Confidential Supplier Policy Defense Notice */}
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-600 flex items-start gap-2.5">
                <ShieldCheck className="w-4 h-4 text-sky-600 shrink-0 mt-0.5" />
                <div className="text-[11px] leading-relaxed">
                  <strong className="text-slate-800">Strict Tenant Isolation:</strong> Supplier Agent autonomously defends its seller
                  organization's confidential cost floor (₹2,200-₹3,100/unit) and minimum target margins. Private seller floors
                  are never shared with buyer agents or displayed on this interface.
                </div>
              </div>

              {/* Chronological Messages Timeline */}
              <div className="space-y-3 max-h-[360px] overflow-y-auto pr-1">
                {loadingMessages ? (
                  <div className="text-center p-8 text-slate-400 font-mono text-xs">
                    Loading chronological conversation transcript...
                  </div>
                ) : messages.length === 0 ? (
                  <div className="text-center p-8 text-slate-400 text-xs">
                    No messages recorded yet. Approve campaign to dispatch initial RFQ.
                  </div>
                ) : (
                  messages.map((m) => {
                    const isBuyer = m.sender_type.startsWith('buyer');
                    return (
                      <div
                        key={m.id}
                        className={`p-3.5 rounded-xl border text-xs leading-relaxed ${
                          isBuyer
                            ? 'bg-slate-50 border-slate-200 text-slate-800 ml-4'
                            : 'bg-sky-50/50 border-sky-100 text-slate-800 mr-4'
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1.5">
                          <span
                            className={`font-semibold font-mono text-[10px] px-2 py-0.5 rounded uppercase tracking-wider ${
                              m.sender_type === 'buyer_agent'
                                ? 'bg-blue-100 text-blue-800 border border-blue-200'
                                : m.sender_type === 'supplier_agent'
                                ? 'bg-amber-100 text-amber-800 border border-amber-200'
                                : 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                            }`}
                          >
                            {m.sender_type.replace(/_/g, ' ')}
                          </span>
                          <span className="text-[10px] text-slate-400 font-mono">
                            {new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                          </span>
                        </div>
                        <p>{m.message_text}</p>
                        {m.proposed_unit_price && (
                          <div className="mt-2 pt-2 border-t border-slate-200/60 flex items-center justify-between text-[11px] font-mono">
                            <span className="text-slate-500">Proposed Price:</span>
                            <span className="font-bold text-slate-900">₹{m.proposed_unit_price?.toFixed(2)}</span>
                          </div>
                        )}
                      </div>
                    );
                  })
                )}
              </div>

              {/* Counteroffer Round Composer */}
              {activeSession.status !== 'agreed' && (
                <div className="pt-3 border-t border-slate-100 space-y-3">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-semibold text-slate-700">Submit Buyer Counteroffer</label>
                    <span className="text-[11px] text-slate-500 font-mono">
                      Max Mandate: ₹{currentCampaign?.target_unit_price}
                    </span>
                  </div>

                  <div className="grid grid-cols-3 gap-2">
                    <div className="col-span-1">
                      <div className="relative">
                        <span className="absolute left-3 top-2 text-xs text-slate-400">₹</span>
                        <input
                          type="number"
                          step="0.10"
                          value={counterPrice}
                          onChange={(e) => setCounterPrice(Number(e.target.value))}
                          className="w-full pl-7 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs font-mono font-bold text-slate-900 focus:outline-none focus:border-sky-500 focus:bg-white"
                        />
                      </div>
                    </div>
                    <div className="col-span-2">
                      <input
                        type="text"
                        value={counterText}
                        onChange={(e) => setCounterText(e.target.value)}
                        placeholder="Negotiation reasoning..."
                        className="w-full px-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-800 focus:outline-none focus:border-sky-500 focus:bg-white"
                      />
                    </div>
                  </div>

                  <div className="flex items-center justify-between gap-2 pt-1">
                    <button
                      onClick={handleSendCounter}
                      disabled={submittingCounter}
                      className="flex-1 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white font-semibold text-xs flex items-center justify-center gap-2 shadow-xs transition"
                    >
                      {submittingCounter ? (
                        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      ) : (
                        <Send className="w-3.5 h-3.5" />
                      )}
                      Dispatch Counter Round
                    </button>
                    <button
                      onClick={() => handleAcceptDeal(activeSession)}
                      className="py-2 px-3.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs flex items-center gap-1.5 shadow-xs transition"
                    >
                      <Check className="w-3.5 h-3.5" />
                      Award Deal
                    </button>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="p-12 text-center text-slate-400 border border-dashed border-slate-200 rounded-2xl bg-white">
              Select a competing supplier from the table to view conversation history and conduct counteroffer rounds.
            </div>
          )}
        </div>
      </div>

      {/* New Sourcing Campaign Modal */}
      {showNewCampaignModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-sm p-4">
          <div className="bg-white border border-slate-200 rounded-2xl max-w-2xl w-full p-6 shadow-xl space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                <Plus className="w-5 h-5 text-sky-600" />
                Create New Sourcing Campaign
              </h2>
              <button onClick={() => setShowNewCampaignModal(false)} className="text-slate-400 hover:text-slate-600 p-1">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateCampaignSubmit} className="space-y-4 text-xs">
              <div>
                <label className="block text-slate-700 font-semibold mb-1">Campaign Name</label>
                <input
                  type="text"
                  required
                  value={newCampaignForm.name}
                  onChange={(e) => setNewCampaignForm({ ...newCampaignForm, name: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-slate-900 text-xs focus:bg-white focus:border-sky-500"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Smartphone Component</label>
                  <select
                    value={newCampaignForm.component_id}
                    onChange={(e) => handleComponentSelectForNewCampaign(e.target.value)}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-slate-900 text-xs focus:bg-white focus:border-sky-500"
                  >
                    {componentsList.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name} ({c.category})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Target Batch Quantity</label>
                  <input
                    type="number"
                    min="1000"
                    step="1000"
                    value={newCampaignForm.target_quantity}
                    onChange={(e) => setNewCampaignForm({ ...newCampaignForm, target_quantity: Number(e.target.value) })}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-slate-900 text-xs font-mono focus:bg-white focus:border-sky-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Target Unit Price (₹)</label>
                  <input
                    type="number"
                    step="0.10"
                    value={newCampaignForm.target_unit_price}
                    onChange={(e) => setNewCampaignForm({ ...newCampaignForm, target_unit_price: Number(e.target.value) })}
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-slate-900 text-xs font-mono focus:bg-white focus:border-sky-500"
                  />
                </div>
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Max Acceptable Landed Cost (₹)</label>
                  <input
                    type="number"
                    step="0.10"
                    value={newCampaignForm.max_acceptable_landed_cost}
                    onChange={(e) =>
                      setNewCampaignForm({ ...newCampaignForm, max_acceptable_landed_cost: Number(e.target.value) })
                    }
                    className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-slate-900 text-xs font-mono focus:bg-white focus:border-sky-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">Destination Logistics Hub</label>
                <select
                  value={newCampaignForm.destination_hub}
                  onChange={(e) => setNewCampaignForm({ ...newCampaignForm, destination_hub: e.target.value })}
                  className="w-full px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-slate-900 text-xs focus:bg-white focus:border-sky-500"
                >
                  {destinationsList.map((d) => (
                    <option key={d.name} value={d.name}>
                      {d.name} ({d.state}, {d.country})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  Select Competing Supplier Recipients ({newCampaignForm.selected_supplier_ids.length} selected)
                </label>
                <div className="max-h-40 overflow-y-auto border border-slate-200 rounded-lg p-2 space-y-1.5 bg-slate-50">
                  {eligibleSuppliers.map((s) => {
                    const isChecked = newCampaignForm.selected_supplier_ids.includes(s.supplier.id);
                    return (
                      <label
                        key={s.supplier.id}
                        className="flex items-center justify-between p-2 rounded-lg bg-white border border-slate-100 hover:bg-slate-50 cursor-pointer shadow-2xs"
                      >
                        <div className="flex items-center gap-2">
                          <input
                            type="checkbox"
                            checked={isChecked}
                            onChange={(e) => {
                              if (e.target.checked) {
                                setNewCampaignForm((prev) => ({
                                  ...prev,
                                  selected_supplier_ids: [...prev.selected_supplier_ids, s.supplier.id],
                                }));
                              } else {
                                setNewCampaignForm((prev) => ({
                                  ...prev,
                                  selected_supplier_ids: prev.selected_supplier_ids.filter((id) => id !== s.supplier.id),
                                }));
                              }
                            }}
                            className="rounded border-slate-300 text-sky-600 focus:ring-sky-500"
                          />
                          <span className="font-semibold text-slate-900">{s.supplier.name}</span>
                          <span className="text-slate-500">({s.supplier.country})</span>
                        </div>
                        <span className="font-mono text-sky-700 font-bold">₹{s.landed_cost?.unit_landed_cost?.toFixed(2)}</span>
                      </label>
                    );
                  })}
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowNewCampaignModal(false)}
                  className="px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold transition"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creatingCampaign}
                  className="px-5 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white font-semibold flex items-center gap-2 shadow-xs transition"
                >
                  {creatingCampaign && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
                  Create Campaign Draft
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Scheduled Sourcing Refresh Reviews Modal */}
      {showScheduleModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 backdrop-blur-sm p-4">
          <div className="bg-white border border-slate-200 rounded-2xl max-w-xl w-full p-6 shadow-xl space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100">
              <h2 className="text-lg font-bold text-slate-900 flex items-center gap-2">
                <Calendar className="w-5 h-5 text-sky-600" />
                Scheduled Sourcing Refresh (Section 9)
              </h2>
              <button onClick={() => setShowScheduleModal(false)} className="text-slate-400 hover:text-slate-600 p-1">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4 text-xs">
              <p className="text-slate-600">
                Configure recurring background market evaluations to detect meaningful price, lead-time, or risk
                shifts without claiming false live supplier quotes when unverified.
              </p>

              <form onSubmit={handleCreateScheduledReviewSubmit} className="space-y-3 p-4 rounded-xl bg-slate-50 border border-slate-200/80">
                <h3 className="font-bold text-slate-900">Add Recurring Review Schedule</h3>
                <div>
                  <label className="block text-slate-700 font-semibold mb-1">Review Name</label>
                  <input
                    type="text"
                    required
                    value={newReviewName}
                    onChange={(e) => setNewReviewName(e.target.value)}
                    className="w-full px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-slate-900"
                  />
                </div>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-slate-700 font-semibold mb-1">Frequency Cadence</label>
                    <select
                      value={newReviewCadence}
                      onChange={(e: any) => setNewReviewCadence(e.target.value)}
                      className="w-full px-3 py-1.5 bg-white border border-slate-200 rounded-lg text-slate-900"
                    >
                      <option value="monthly">Monthly Refresh (30 days)</option>
                      <option value="quarterly">Quarterly Review (90 days)</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-slate-700 font-semibold mb-1">Price Delta Alert</label>
                    <input
                      type="text"
                      readOnly
                      value="±5.0% price shift"
                      className="w-full px-3 py-1.5 bg-slate-100 border border-slate-200 rounded-lg text-slate-500"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={creatingReview}
                  className="w-full py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white font-semibold transition flex items-center justify-center gap-2 shadow-xs"
                >
                  {creatingReview && <RefreshCw className="w-3.5 h-3.5 animate-spin" />}
                  Schedule Periodic Sourcing Review
                </button>
              </form>

              <div>
                <h4 className="font-bold text-slate-900 mb-2">Active Schedules in Supabase</h4>
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {scheduledReviews.map((r) => (
                    <div
                      key={r.id}
                      className="p-3 rounded-xl bg-slate-50 border border-slate-200/80 flex items-center justify-between"
                    >
                      <div>
                        <div className="font-bold text-slate-900">{r.name}</div>
                        <div className="text-[11px] text-slate-500">
                          Cadence: {r.cadence || r.frequency} • Next run: {r.next_run_at ? new Date(r.next_run_at).toLocaleDateString() : 'Scheduled'}
                        </div>
                      </div>
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">
                        Active
                      </span>
                    </div>
                  ))}
                  {scheduledReviews.length === 0 && (
                    <div className="text-center p-4 text-slate-400">No scheduled reviews configured.</div>
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
