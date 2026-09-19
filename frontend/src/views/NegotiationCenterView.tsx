import React, { useState, useEffect } from 'react';
import {
  MessageSquare,
  Sparkles,
  CheckCircle2,
  ShieldCheck,
  Send,
} from 'lucide-react';
import { api } from '../api/client';
import { NegotiationDetail } from '../types';

interface NegotiationCenterViewProps {
  initialQuotationId?: string | null;
}

export const NegotiationCenterView: React.FC<NegotiationCenterViewProps> = ({ initialQuotationId }) => {
  const [negotiation, setNegotiation] = useState<NegotiationDetail | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState<boolean>(false);

  // Editable Draft State
  const [draftPrice, setDraftPrice] = useState<number>(0);
  const [draftMessage, setDraftMessage] = useState<string>('');
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  useEffect(() => {
    if (initialQuotationId) {
      initiateWithQuote(initialQuotationId);
    } else {
      loadLatestOrDemo();
    }
  }, [initialQuotationId]);

  const initiateWithQuote = async (quotationId: string) => {
    try {
      setLoading(true);
      const res = await api.initiateNegotiation({ quotation_id: quotationId });
      loadDetail(res.negotiation_id);
    } catch (err: any) {
      console.error('Failed to initiate negotiation:', err);
      setLoading(false);
    }
  };

  const loadLatestOrDemo = async () => {
    try {
      setLoading(true);
      // Look up existing RFQs and quotes to initialize demo negotiation
      const rfqs = await api.getRfqs();
      if (rfqs.length > 0) {
        const quotesRes = await api.getRfqQuotes(rfqs[0].id);
        if (quotesRes.quotes.length > 0) {
          const initRes = await api.initiateNegotiation({ quotation_id: quotesRes.quotes[0].id });
          await loadDetail(initRes.negotiation_id);
          return;
        }
      }
      setLoading(false);
    } catch (err) {
      console.error('Failed to auto-initiate negotiation:', err);
      setLoading(false);
    }
  };

  const loadDetail = async (id: string) => {
    try {
      setLoading(true);
      const detail = await api.getNegotiation(id);
      setNegotiation(detail);

      // Pre-populate AI suggested counteroffer
      if (detail.suggested_buyer_counter) {
        setDraftPrice(detail.suggested_buyer_counter.counter_price);
        setDraftMessage(detail.suggested_buyer_counter.proposed_message);
      } else {
        setDraftPrice(detail.target_price);
        setDraftMessage(
          `We value our partnership. Could you meet us at ₹${detail.target_price} for this volume?`
        );
      }
    } catch (err) {
      console.error('Failed to load negotiation detail:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSendCounter = async () => {
    if (!negotiation) return;
    try {
      setSubmitting(true);
      setActionSuccess(null);
      const res = await api.executeNegotiationRound(negotiation.id, {
        action: 'counter',
        counter_price: Number(draftPrice),
        message_text: draftMessage,
      });

      setActionSuccess(`Round ${res.round_number} completed. Seller responded!`);
      await loadDetail(negotiation.id);
    } catch (err: any) {
      alert(`Negotiation round failed: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  const handleAcceptOffer = async () => {
    if (!negotiation) return;
    const confirm = window.confirm(`Accept supplier's offer at ₹${negotiation.current_seller_offer} and issue PO?`);
    if (!confirm) return;

    try {
      setSubmitting(true);
      const res = await api.acceptNegotiationOffer(negotiation.id);
      setActionSuccess(`Agreement finalized! ${res.purchase_order_number || 'PO'} created. Status: ${res.status}`);
      await loadDetail(negotiation.id);
    } catch (err: any) {
      alert(`Accept failed: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="p-16 text-center text-slate-500 font-mono text-sm animate-pulse">
        Initializing Agent-to-Agent negotiation channel...
      </div>
    );
  }

  if (!negotiation) {
    return (
      <div className="p-12 text-center text-slate-500 border border-dashed rounded-xl">
        No active negotiation found. Launch a negotiation from Quotation Comparison.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-indigo-950 p-6 rounded-2xl border border-slate-700/60 shadow-xl text-white">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-500/20 text-indigo-400 border border-indigo-500/30">
                Agent-to-Agent Commerce
              </span>
              <span className="text-xs text-slate-400 font-mono">
                {negotiation.negotiation_number} • Round {negotiation.current_round} of {negotiation.max_rounds}
              </span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight">Autonomous Commercial Negotiation Center</h1>
            <p className="text-slate-300 text-sm mt-1 max-w-2xl">
              Buyer Agent and Seller Agent exchange deterministic counteroffers governed by enterprise pricing boundaries.
              Natural-language messaging is drafted by Groq (gpt-oss-120b) with human-in-the-loop review.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <span
              className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                negotiation.status === 'agreed'
                  ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                  : 'bg-amber-500/20 text-amber-400 border border-amber-500/40'
              }`}
            >
              Status: {negotiation.status}
            </span>
          </div>
        </div>
      </div>

      {actionSuccess && (
        <div className="p-4 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-700 dark:text-emerald-300 flex items-center gap-3 text-sm font-semibold">
          <CheckCircle2 className="w-5 h-5 text-emerald-500 shrink-0" />
          <span>{actionSuccess}</span>
        </div>
      )}

      {/* Main Grid: Parameters & Chat Timeline */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Commercial Bounds & KPIs */}
        <div className="lg:col-span-4 space-y-4">
          <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">
              Commercial Governance Bounds
            </h3>

            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
                <div className="text-slate-500">Negotiating Entity</div>
                <div className="font-bold text-sm text-slate-900 dark:text-white mt-0.5">
                  {negotiation.supplier_name}
                </div>
                <div className="text-[11px] text-cyan-600 dark:text-cyan-400 mt-0.5">
                  Component: {negotiation.component_name}
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
                  <div className="text-slate-500">Initial Quote</div>
                  <div className="font-mono font-bold text-slate-900 dark:text-white mt-0.5">
                    ₹{negotiation.initial_quoted_price}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
                  <div className="text-slate-500">Buyer Target</div>
                  <div className="font-mono font-bold text-emerald-600 dark:text-emerald-400 mt-0.5">
                    ₹{negotiation.target_price}
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
                  <div className="text-slate-500">Buyer Max Bound</div>
                  <div className="font-mono font-bold text-slate-900 dark:text-white mt-0.5">
                    ₹{negotiation.buyer_policy_bound}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60">
                  <div className="text-slate-500">Current Seller Offer</div>
                  <div className="font-mono font-bold text-indigo-600 dark:text-indigo-400 mt-0.5">
                    ₹{negotiation.current_seller_offer}
                  </div>
                </div>
              </div>

              <div className="p-3 rounded-lg bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800 text-[11px] text-indigo-800 dark:text-indigo-300">
                <ShieldCheck className="w-4 h-4 inline mr-1 text-indigo-600" />
                <strong>Deterministic Constraint:</strong> Neither agent can offer values outside authorized margin policies. The LLM only handles conversational phrasing.
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Negotiation Timeline & Interactive Action Box */}
        <div className="lg:col-span-8 space-y-4">
          {/* Messages Stream */}
          <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="font-bold text-sm text-slate-900 dark:text-white flex items-center gap-2">
                <MessageSquare className="w-4 h-4 text-indigo-500" />
                Negotiation Exchange Log
              </h3>
              <span className="text-xs font-mono text-slate-400">
                {negotiation.messages?.length || 0} Exchanged Messages
              </span>
            </div>

            <div className="space-y-4 max-h-96 overflow-y-auto pr-2">
              {negotiation.messages?.map((msg) => {
                const isBuyer = msg.sender_role.includes('buyer');

                return (
                  <div
                    key={msg.id}
                    className={`flex flex-col ${isBuyer ? 'items-end' : 'items-start'}`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-[10px] font-mono font-bold uppercase text-slate-400">
                        {isBuyer ? 'Buyer Procurement Agent' : `${negotiation.supplier_name} Seller Agent`}
                      </span>
                      <span className="text-[10px] text-slate-400">Round {msg.round_number}</span>
                    </div>

                    <div
                      className={`p-4 rounded-2xl max-w-lg text-xs leading-relaxed shadow-sm ${
                        isBuyer
                          ? 'bg-gradient-to-r from-cyan-600 to-indigo-600 text-white rounded-br-none'
                          : 'bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 rounded-bl-none border border-slate-200 dark:border-slate-700'
                      }`}
                    >
                      <p>{msg.message_text}</p>
                      <div className="mt-2 pt-2 border-t border-white/20 dark:border-slate-700 flex items-center justify-between font-mono text-[11px]">
                        <span>Price Offered:</span>
                        <span className="font-bold">₹{msg.proposed_price}</span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Interactive Action & Draft Editor (Only if active) */}
          {negotiation.status === 'active' && (
            <div className="p-5 rounded-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
              <div className="flex items-center justify-between">
                <h4 className="font-bold text-sm text-slate-900 dark:text-white flex items-center gap-2">
                  <Sparkles className="w-4 h-4 text-cyan-500" />
                  Buyer Agent Proposal Editor (Human-in-the-Loop)
                </h4>
                <span className="text-xs text-slate-500">
                  Round {negotiation.current_round + 1} of {negotiation.max_rounds}
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 text-xs">
                <div>
                  <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Proposed Price (₹)
                  </label>
                  <input
                    type="number"
                    value={draftPrice}
                    onChange={(e) => setDraftPrice(Number(e.target.value))}
                    className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-cyan-500"
                  />
                </div>

                <div className="sm:col-span-3">
                  <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Negotiation Message (Editable before dispatch)
                  </label>
                  <input
                    type="text"
                    value={draftMessage}
                    onChange={(e) => setDraftMessage(e.target.value)}
                    className="w-full px-3 py-2 rounded-lg bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs focus:outline-none focus:ring-2 focus:ring-cyan-500"
                  />
                </div>
              </div>

              <div className="flex items-center justify-between pt-2">
                <button
                  onClick={handleAcceptOffer}
                  disabled={submitting}
                  className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-600 text-white text-xs font-semibold flex items-center gap-2 cursor-pointer shadow-md disabled:opacity-50"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  Accept Supplier's Current Offer (₹{negotiation.current_seller_offer})
                </button>

                <button
                  onClick={handleSendCounter}
                  disabled={submitting}
                  className="px-5 py-2 rounded-lg bg-gradient-to-r from-cyan-500 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 text-white text-xs font-semibold flex items-center gap-2 cursor-pointer shadow-md disabled:opacity-50"
                >
                  <Send className={`w-3.5 h-3.5 ${submitting ? 'animate-spin' : ''}`} />
                  {submitting ? 'Agent Transmitting...' : 'Dispatch Counter Offer'}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
