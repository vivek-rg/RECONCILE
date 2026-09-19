import React, { useState, useEffect } from 'react';
import {
  IndianRupee,
  History,
  Plus,
  Trash2,
  AlertCircle,
  X,
  FileCheck,
  Percent,
  Layers,
} from 'lucide-react';
import { api } from '../api/client';
import { VolumeTier, QuotationVersion, LandedCostBreakdown } from '../types';

interface QuotationEditorModalProps {
  isOpen: boolean;
  onClose: () => void;
  quotationId: string;
  quoteNumber: string;
  currentUserId?: string;
  currentUserName?: string;
  onSuccess?: () => void;
}

export const QuotationEditorModal: React.FC<QuotationEditorModalProps> = ({
  isOpen,
  onClose,
  quotationId,
  quoteNumber,
  currentUserId,
  currentUserName,
  onSuccess,
}) => {
  const [activeTab, setActiveTab] = useState<'editor' | 'versions'>('editor');
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Editable fields
  const [unitPrice, setUnitPrice] = useState<number>(820.0);
  const [availableQty, setAvailableQty] = useState<number>(100000);
  const [leadTimeDays, setLeadTimeDays] = useState<number>(7);
  const [minOrderQty, setMinOrderQty] = useState<number>(1000);
  const [logisticsCost, setLogisticsCost] = useState<number>(15.0);
  const [packagingCost, setPackagingCost] = useState<number>(8.0);
  const [taxRatePercent, setTaxRatePercent] = useState<number>(18.0);
  const [discountPercent, setDiscountPercent] = useState<number>(0.0);
  const [paymentTerms, setPaymentTerms] = useState<string>('Net 30');
  const [deliveryTerms, setDeliveryTerms] = useState<string>('FOB Origin');
  const [warrantyMonths, setWarrantyMonths] = useState<number>(12);
  const [changeReason, setChangeReason] = useState<string>('');
  const [notes, setNotes] = useState<string>('');

  // Volume Tiers
  const [volumeTiers, setVolumeTiers] = useState<VolumeTier[]>([
    { min_quantity: 100, max_quantity: 999, unit_price: 850.0 },
    { min_quantity: 1000, max_quantity: 9999, unit_price: 820.0 },
    { min_quantity: 10000, max_quantity: null, unit_price: 790.0 },
  ]);

  // Landed Cost Preview
  const [preview, setPreview] = useState<LandedCostBreakdown | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  // Version History
  const [versions, setVersions] = useState<QuotationVersion[]>([]);
  const [currentVersionNumber, setCurrentVersionNumber] = useState(1);

  // Load versions on open
  useEffect(() => {
    if (isOpen && quotationId) {
      loadVersionData();
    }
  }, [isOpen, quotationId]);

  const loadVersionData = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getQuotationVersions(quotationId);
      setVersions(res.versions || []);
      setCurrentVersionNumber(res.current_version_number || 1);

      if (res.versions && res.versions.length > 0) {
        const curr = res.versions[0];
        setUnitPrice(curr.unit_price);
        setLeadTimeDays(curr.lead_time_days);
        setMinOrderQty(curr.min_order_qty);
        setLogisticsCost(curr.logistics_cost || 0);
        setPackagingCost(curr.packaging_cost || 0);
        setTaxRatePercent(curr.tax_rate_percent || 18.0);
        setPaymentTerms(curr.payment_terms || 'Net 30');
        setDeliveryTerms(curr.delivery_terms || 'FOB Origin');
        if (curr.volume_tiers && curr.volume_tiers.length > 0) {
          setVolumeTiers(curr.volume_tiers);
        }
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load quotation details');
    } finally {
      setLoading(false);
    }
  };

  // Re-calculate preview whenever price, quantity, or volume tiers change
  useEffect(() => {
    const fetchPreview = async () => {
      setPreviewLoading(true);
      try {
        const res = await api.calculateLandedCost({
          quantity: availableQty,
          base_unit_price: unitPrice,
          volume_tiers: volumeTiers,
          discount_percent: discountPercent,
          logistics_per_unit: logisticsCost,
          packaging_per_unit: packagingCost,
          tax_rate_percent: taxRatePercent,
        });
        setPreview(res.breakdown);
      } catch (err) {
        console.error('Landed cost preview failed:', err);
      } finally {
        setPreviewLoading(false);
      }
    };
    const timer = setTimeout(fetchPreview, 300);
    return () => clearTimeout(timer);
  }, [unitPrice, availableQty, volumeTiers, discountPercent, logisticsCost, packagingCost, taxRatePercent]);

  const handleAddTier = () => {
    setVolumeTiers([
      ...volumeTiers,
      { min_quantity: 50000, max_quantity: null, unit_price: unitPrice * 0.95 },
    ]);
  };

  const handleRemoveTier = (idx: number) => {
    setVolumeTiers(volumeTiers.filter((_, i) => i !== idx));
  };

  const handleTierChange = (index: number, field: keyof VolumeTier, val: any) => {
    const next = [...volumeTiers];
    next[index] = { ...next[index], [field]: val };
    setVolumeTiers(next);
  };

  const handleSubmitUpdate = async () => {
    if (!changeReason.trim()) {
      setError('Please provide a change reason for the audit trail.');
      return;
    }

    setSaving(true);
    setError(null);
    try {
      await api.updateQuotationManual(quotationId, {
        user_id: currentUserId,
        user_name: currentUserName || 'Procurement Specialist',
        unit_price: unitPrice,
        available_quantity: availableQty,
        lead_time_days: leadTimeDays,
        min_order_qty: minOrderQty,
        logistics_cost: logisticsCost,
        packaging_cost: packagingCost,
        tax_rate_percent: taxRatePercent,
        discount_percent: discountPercent,
        payment_terms: paymentTerms,
        delivery_terms: deliveryTerms,
        warranty_months: warrantyMonths,
        volume_tiers: volumeTiers,
        change_reason: changeReason,
        notes,
      });
      setChangeReason('');
      onSuccess?.();
      onClose();
    } catch (err: any) {
      setError(err.message || 'Failed to update quotation');
    } finally {
      setSaving(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-sm animate-fade-in">
      <div className="w-full max-w-4xl bg-slate-900 border border-slate-700/80 rounded-2xl shadow-2xl shadow-cyan-950/40 flex flex-col max-h-[90vh] overflow-hidden text-slate-200">
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/90">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-cyan-600/20 text-cyan-400 border border-cyan-500/30">
              <IndianRupee className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-semibold text-white">Quotation #{quoteNumber}</h3>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                  VERSION {currentVersionNumber}
                </span>
              </div>
              <p className="text-xs text-slate-400">Manual terms management, volume tiers & immutable audit versions</p>
            </div>
          </div>

          {/* Tab Switcher */}
          <div className="flex items-center gap-2 bg-slate-950/60 p-1 rounded-xl border border-slate-800">
            <button
              onClick={() => setActiveTab('editor')}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                activeTab === 'editor'
                  ? 'bg-cyan-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Commercial Editor
            </button>
            <button
              onClick={() => setActiveTab('versions')}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium flex items-center gap-1.5 transition-all ${
                activeTab === 'versions'
                  ? 'bg-cyan-600 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <History className="w-3.5 h-3.5" />
              Version Diff ({versions.length})
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 ml-2"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Modal Body */}
        <div className="flex-1 overflow-y-auto p-6">
          {error && (
            <div className="mb-4 p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center gap-3 text-rose-300 text-sm">
              <AlertCircle className="w-5 h-5 text-rose-400 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {loading ? (
            <div className="p-16 text-center text-slate-400 font-mono text-sm">
              <div className="animate-spin w-8 h-8 border-2 border-cyan-500 border-t-transparent rounded-full mx-auto mb-3" />
              Loading quotation data & version history...
            </div>
          ) : activeTab === 'editor' ? (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {/* Left 2 Cols: Form */}
              <div className="lg:col-span-2 space-y-5">
                {/* Core Commercial Inputs */}
                <div className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/60 space-y-4">
                  <div className="text-xs font-semibold text-cyan-400 uppercase tracking-wider flex items-center gap-1.5">
                    <IndianRupee className="w-3.5 h-3.5" /> Core Unit Pricing & Volume
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Base Unit Price (₹)</label>
                      <input
                        type="number"
                        value={unitPrice}
                        onChange={(e) => setUnitPrice(parseFloat(e.target.value) || 0)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none focus:border-cyan-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Available Quantity</label>
                      <input
                        type="number"
                        value={availableQty}
                        onChange={(e) => setAvailableQty(parseFloat(e.target.value) || 0)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none focus:border-cyan-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Lead Time (Days)</label>
                      <input
                        type="number"
                        value={leadTimeDays}
                        onChange={(e) => setLeadTimeDays(parseInt(e.target.value) || 1)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none focus:border-cyan-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Min Order Qty (MOQ)</label>
                      <input
                        type="number"
                        value={minOrderQty}
                        onChange={(e) => setMinOrderQty(parseFloat(e.target.value) || 0)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none focus:border-cyan-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Commercial Discount (%)</label>
                      <input
                        type="number"
                        value={discountPercent}
                        onChange={(e) => setDiscountPercent(parseFloat(e.target.value) || 0)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none focus:border-cyan-500"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">GST Tax Rate (%)</label>
                      <input
                        type="number"
                        value={taxRatePercent}
                        onChange={(e) => setTaxRatePercent(parseFloat(e.target.value) || 0)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none focus:border-cyan-500"
                      />
                    </div>
                  </div>
                </div>

                {/* Volume Discount Tiers */}
                <div className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/60 space-y-3">
                  <div className="flex items-center justify-between">
                    <div className="text-xs font-semibold text-cyan-400 uppercase tracking-wider flex items-center gap-1.5">
                      <Percent className="w-3.5 h-3.5" /> Tiered Volume Discounts
                    </div>
                    <button
                      type="button"
                      onClick={handleAddTier}
                      className="px-2.5 py-1 rounded-lg bg-cyan-600/20 hover:bg-cyan-600/30 text-cyan-300 text-xs font-medium flex items-center gap-1 border border-cyan-500/30 transition-colors"
                    >
                      <Plus className="w-3 h-3" /> Add Tier
                    </button>
                  </div>

                  <div className="space-y-2">
                    {volumeTiers.map((tier, idx) => (
                      <div key={idx} className="flex items-center gap-2 bg-slate-900/80 p-2 rounded-lg border border-slate-800 text-xs">
                        <span className="text-slate-500 font-mono w-6">#{idx + 1}</span>
                        <div className="flex-1 grid grid-cols-3 gap-2">
                          <div>
                            <span className="text-[10px] text-slate-400 block">Min Units</span>
                            <input
                              type="number"
                              value={tier.min_quantity}
                              onChange={(e) => handleTierChange(idx, 'min_quantity', parseFloat(e.target.value) || 0)}
                              className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 font-mono text-slate-100"
                            />
                          </div>
                          <div>
                            <span className="text-[10px] text-slate-400 block">Max Units (blank=unlimited)</span>
                            <input
                              type="number"
                              value={tier.max_quantity ?? ''}
                              placeholder="Unlimited"
                              onChange={(e) =>
                                handleTierChange(
                                  idx,
                                  'max_quantity',
                                  e.target.value ? parseFloat(e.target.value) : null
                                )
                              }
                              className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 font-mono text-slate-100"
                            />
                          </div>
                          <div>
                            <span className="text-[10px] text-slate-400 block">Tier Unit Price (₹)</span>
                            <input
                              type="number"
                              value={tier.unit_price}
                              onChange={(e) => handleTierChange(idx, 'unit_price', parseFloat(e.target.value) || 0)}
                              className="w-full bg-slate-800 border border-slate-700 rounded px-2 py-1 font-mono text-cyan-300 font-bold"
                            />
                          </div>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleRemoveTier(idx)}
                          className="p-1.5 rounded hover:bg-rose-500/20 text-slate-500 hover:text-rose-400 transition-colors"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Logistics, Packaging & Terms */}
                <div className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/60 space-y-4">
                  <div className="text-xs font-semibold text-cyan-400 uppercase tracking-wider flex items-center gap-1.5">
                    <Layers className="w-3.5 h-3.5" /> Delivery & Payment Terms
                  </div>

                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Freight (₹/unit)</label>
                      <input
                        type="number"
                        value={logisticsCost}
                        onChange={(e) => setLogisticsCost(parseFloat(e.target.value) || 0)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Packaging (₹/unit)</label>
                      <input
                        type="number"
                        value={packagingCost}
                        onChange={(e) => setPackagingCost(parseFloat(e.target.value) || 0)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Payment Terms</label>
                      <select
                        value={paymentTerms}
                        onChange={(e) => setPaymentTerms(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 outline-none"
                      >
                        <option value="Net 30">Net 30</option>
                        <option value="Net 45">Net 45</option>
                        <option value="Net 60">Net 60</option>
                        <option value="Letter of Credit">Letter of Credit</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Delivery Terms</label>
                      <select
                        value={deliveryTerms}
                        onChange={(e) => setDeliveryTerms(e.target.value)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 outline-none"
                      >
                        <option value="FOB Origin">FOB Origin</option>
                        <option value="CIF Destination">CIF Destination</option>
                        <option value="DDP">DDP (Delivered Duty Paid)</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Warranty (Months)</label>
                      <input
                        type="number"
                        value={warrantyMonths}
                        onChange={(e) => setWarrantyMonths(parseInt(e.target.value) || 12)}
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 font-mono outline-none"
                      />
                    </div>
                    <div>
                      <label className="block text-xs font-medium text-slate-400 mb-1">Commercial Notes</label>
                      <input
                        type="text"
                        value={notes}
                        onChange={(e) => setNotes(e.target.value)}
                        placeholder="e.g. Volume tier terms"
                        className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-100 outline-none"
                      />
                    </div>
                  </div>
                </div>

                {/* Audit Change Reason */}
                <div>
                  <label className="block text-xs font-semibold text-amber-400 uppercase tracking-wider mb-1">
                    Mandatory Change Reason (Immutable Audit Trail) *
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Applied volume tier discounts following Q3 bilateral negotiation."
                    value={changeReason}
                    onChange={(e) => setChangeReason(e.target.value)}
                    className="w-full bg-slate-900 border border-amber-500/40 rounded-xl px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none focus:border-amber-400"
                  />
                </div>
              </div>

              {/* Right Col: Deterministic Landed Cost Card */}
              <div className="space-y-4">
                <div className="p-5 rounded-2xl bg-gradient-to-b from-slate-800 to-slate-900 border border-slate-700 shadow-xl space-y-4">
                  <div className="flex items-center justify-between pb-3 border-b border-slate-700">
                    <span className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                      Deterministic Landed Cost
                    </span>
                    {previewLoading && (
                      <div className="w-3.5 h-3.5 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin" />
                    )}
                  </div>

                  {preview ? (
                    <div className="space-y-3 text-xs">
                      {preview.applied_tier_label && (
                        <div className="p-2 rounded bg-cyan-500/10 border border-cyan-500/20 text-cyan-300 font-mono text-[11px]">
                          {preview.applied_tier_label}
                        </div>
                      )}

                      <div className="flex justify-between text-slate-300">
                        <span>Effective Unit Price:</span>
                        <span className="font-mono font-semibold">₹{preview.effective_unit_price.toFixed(2)}</span>
                      </div>
                      <div className="flex justify-between text-slate-300">
                        <span>Evaluated Quantity:</span>
                        <span className="font-mono">{preview.quantity.toLocaleString()} units</span>
                      </div>
                      <div className="flex justify-between text-slate-300">
                        <span>Subtotal:</span>
                        <span className="font-mono">₹{preview.subtotal.toLocaleString()}</span>
                      </div>
                      {preview.discount_amount > 0 && (
                        <div className="flex justify-between text-emerald-400">
                          <span>Discount Applied:</span>
                          <span className="font-mono">-₹{preview.discount_amount.toLocaleString()}</span>
                        </div>
                      )}
                      <div className="flex justify-between text-slate-400">
                        <span>Freight Total:</span>
                        <span className="font-mono">₹{preview.logistics_total.toLocaleString()}</span>
                      </div>
                      <div className="flex justify-between text-slate-400">
                        <span>Packaging Total:</span>
                        <span className="font-mono">₹{preview.packaging_total.toLocaleString()}</span>
                      </div>
                      <div className="flex justify-between text-slate-400">
                        <span>GST Tax ({preview.tax_rate_percent}%):</span>
                        <span className="font-mono">₹{preview.tax_amount.toLocaleString()}</span>
                      </div>

                      <div className="pt-3 border-t border-slate-700 flex justify-between items-baseline">
                        <span className="text-sm font-bold text-white">Total Landed:</span>
                        <span className="text-base font-bold text-cyan-400 font-mono">
                          ₹{preview.total_landed_cost.toLocaleString()}
                        </span>
                      </div>
                      <div className="flex justify-between items-center text-slate-300 text-[11px]">
                        <span>Effective Landed / Unit:</span>
                        <span className="font-bold text-emerald-400 font-mono">
                          ₹{preview.effective_landed_unit_cost.toFixed(2)}
                        </span>
                      </div>
                    </div>
                  ) : (
                    <div className="text-xs text-slate-500 py-6 text-center">Calculating landed cost breakdown...</div>
                  )}
                </div>

                {/* Submit button */}
                <button
                  onClick={handleSubmitUpdate}
                  disabled={saving || !changeReason.trim()}
                  className="w-full py-3 rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white font-semibold text-sm flex items-center justify-center gap-2 shadow-lg shadow-cyan-900/30 transition-all"
                >
                  <FileCheck className="w-4 h-4" />
                  <span>{saving ? 'Creating Version...' : 'Save & Publish New Version'}</span>
                </button>
              </div>
            </div>
          ) : (
            /* Version Diff History View */
            <div className="space-y-4">
              <div className="text-xs font-semibold text-cyan-400 uppercase tracking-wider flex items-center gap-2">
                <History className="w-4 h-4" /> Quotation Chronological Version Progression
              </div>

              <div className="overflow-x-auto rounded-xl border border-slate-800">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="bg-slate-800/80 text-slate-400 font-mono uppercase tracking-wider">
                    <tr>
                      <th className="p-3 border-b border-slate-700">Version</th>
                      <th className="p-3 border-b border-slate-700">Unit Price</th>
                      <th className="p-3 border-b border-slate-700">Landed / Unit</th>
                      <th className="p-3 border-b border-slate-700">Lead Time</th>
                      <th className="p-3 border-b border-slate-700">Freight</th>
                      <th className="p-3 border-b border-slate-700">Terms</th>
                      <th className="p-3 border-b border-slate-700">Changed By</th>
                      <th className="p-3 border-b border-slate-700">Audit Change Reason</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/80 text-slate-200 font-medium">
                    {versions.map((ver, idx) => (
                      <tr
                        key={idx}
                        className={ver.is_current ? 'bg-cyan-500/10 hover:bg-cyan-500/15' : 'hover:bg-slate-800/40'}
                      >
                        <td className="p-3 font-mono">
                          <div className="flex items-center gap-1.5">
                            <span className="font-bold text-white">v{ver.version_number}</span>
                            {ver.is_current && (
                              <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold uppercase bg-emerald-500/20 text-emerald-400">
                                Active
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="p-3 font-mono text-cyan-300 font-bold">₹{ver.unit_price.toFixed(2)}</td>
                        <td className="p-3 font-mono text-emerald-400">₹{ver.landed_unit_cost.toFixed(2)}</td>
                        <td className="p-3">{ver.lead_time_days} days</td>
                        <td className="p-3 font-mono">₹{ver.logistics_cost.toFixed(2)}</td>
                        <td className="p-3">{ver.payment_terms}</td>
                        <td className="p-3 text-slate-400">{ver.changed_by}</td>
                        <td className="p-3 text-slate-300 max-w-xs truncate">{ver.change_reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
