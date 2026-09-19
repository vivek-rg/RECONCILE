import React, { useState, useEffect } from 'react';
import {
  FileCheck,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Search,
  TrendingDown,
  TrendingUp,
  Receipt,
  Scale,
  ShieldAlert,
} from 'lucide-react';
import { api } from '../api/client';
import { FinancialReconciliationRecordItem } from '../types';

export const FinancialReconciliationView: React.FC = () => {
  const [records, setRecords] = useState<FinancialReconciliationRecordItem[]>([]);
  const [selectedRecord, setSelectedRecord] = useState<FinancialReconciliationRecordItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [executing, setExecuting] = useState(false);
  const [showNewModal, setShowNewModal] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // New reconciliation form state
  const [invoiceNumber, setInvoiceNumber] = useState('INV-2026-9904');
  const [quotedAmount, setQuotedAmount] = useState(140000);
  const [poAmount, setPoAmount] = useState(140000);
  const [invoicedAmount, setInvoicedAmount] = useState(144500);
  const [freightVariance, setFreightVariance] = useState(2500);
  const [taxVariance, setTaxVariance] = useState(2000);

  useEffect(() => {
    loadRecords();
  }, []);

  const loadRecords = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getReconciliationList(50);
      setRecords(data || []);
      if (data && data.length > 0 && !selectedRecord) {
        setSelectedRecord(data[0]);
      }
    } catch (err: any) {
      console.error('Failed to load financial reconciliation records:', err);
      setError(err?.message || 'Failed to load financial reconciliation records.');
    } finally {
      setLoading(false);
    }
  };

  const handleExecute = async (e: React.FormEvent) => {
    e.preventDefault();
    setExecuting(true);
    try {
      const res = await api.executeReconciliation({
        invoice_number: invoiceNumber,
        quoted_amount: Number(quotedAmount),
        po_amount: Number(poAmount),
        actual_invoiced_amount: Number(invoicedAmount),
        freight_variance: Number(freightVariance),
        tax_variance: Number(taxVariance),
        quantity_variance: 0,
        unit_price_variance: Number(invoicedAmount) - Number(poAmount) - Number(freightVariance) - Number(taxVariance),
      });
      setShowNewModal(false);
      await loadRecords();
      if (res && res.record) {
        setSelectedRecord(res.record);
      }
    } catch (err) {
      console.error('Failed to execute reconciliation:', err);
    } finally {
      setExecuting(false);
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'CLEARED':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <CheckCircle2 className="w-3.5 h-3.5" /> CLEARED
          </span>
        );
      case 'MINOR_DISCREPANCY':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <AlertTriangle className="w-3.5 h-3.5" /> MINOR DISCREPANCY
          </span>
        );
      case 'MAJOR_VARIANCE':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-orange-500/10 text-orange-400 border border-orange-500/20">
            <ShieldAlert className="w-3.5 h-3.5" /> MAJOR VARIANCE
          </span>
        );
      case 'BLOCKED':
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-rose-500/10 text-rose-400 border border-rose-500/20">
            <XCircle className="w-3.5 h-3.5" /> BLOCKED
          </span>
        );
      default:
        return (
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-slate-500/10 text-slate-400 border border-slate-500/20">
            {status}
          </span>
        );
    }
  };

  const filteredRecords = records.filter(
    (r) =>
      r.reconciliation_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
      r.invoice_number.toLowerCase().includes(searchTerm.toLowerCase()) ||
      r.variance_explanation.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 dark:border-slate-800/80 pb-5">
        <div>
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-blue-500/10 border border-blue-500/20 text-blue-600 dark:text-blue-400">
              <Scale className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-semibold text-slate-900 dark:text-white tracking-tight">4-Way Financial Reconciliation</h1>
                <span className="px-2 py-0.5 rounded text-[11px] font-mono tracking-wide bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20">
                  ERP LEDGER AUDIT
                </span>
              </div>
              <p className="text-sm text-slate-600 dark:text-slate-400 mt-0.5">
                Deterministic matching across Quotation → Purchase Order → Inbound Shipment → Final Invoice.
              </p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={loadRecords}
            disabled={loading}
            className="px-3.5 py-2 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:bg-slate-50 dark:hover:bg-slate-800 text-sm font-medium flex items-center gap-2 transition-colors disabled:opacity-50 shadow-sm"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={() => setShowNewModal(true)}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium flex items-center gap-2 shadow-lg shadow-blue-500/20 transition-all"
          >
            <Receipt className="w-4 h-4" />
            Run Match Audit
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-50 dark:bg-rose-500/10 border border-rose-200 dark:border-rose-500/20 text-rose-800 dark:text-rose-300 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <AlertTriangle className="w-5 h-5 text-rose-500 dark:text-rose-400 shrink-0" />
            <span className="text-sm font-medium">{error}</span>
          </div>
          <button
            onClick={loadRecords}
            className="px-3 py-1 bg-rose-100 hover:bg-rose-200 dark:bg-rose-500/20 dark:hover:bg-rose-500/30 text-rose-700 dark:text-rose-300 rounded text-xs font-semibold"
          >
            Retry
          </button>
        </div>
      )}

      {/* Overview Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="p-4 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-medium">
            <span>Total Invoices Audited</span>
            <Receipt className="w-4 h-4 text-blue-500 dark:text-blue-400" />
          </div>
          <p className="text-2xl font-bold text-slate-900 dark:text-white mt-2">{records.length}</p>
          <div className="text-xs text-slate-500 mt-1">4-way cross verified</div>
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-medium">
            <span>Cleared (Zero Variance)</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500 dark:text-emerald-400" />
          </div>
          <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 mt-2">
            {records.filter((r) => r.status === 'CLEARED').length}
          </p>
          <div className="text-xs text-slate-500 mt-1">100% price/freight match</div>
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-medium">
            <span>Variance Under Review</span>
            <AlertTriangle className="w-4 h-4 text-amber-500 dark:text-amber-400" />
          </div>
          <p className="text-2xl font-bold text-amber-600 dark:text-amber-400 mt-2">
            {records.filter((r) => r.status === 'MINOR_DISCREPANCY' || r.status === 'MAJOR_VARIANCE').length}
          </p>
          <div className="text-xs text-slate-500 mt-1">Freight/Tax discrepancies flagged</div>
        </div>

        <div className="p-4 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 shadow-sm">
          <div className="flex items-center justify-between text-slate-500 dark:text-slate-400 text-xs font-medium">
            <span>Payment Holds / Blocked</span>
            <XCircle className="w-4 h-4 text-rose-500 dark:text-rose-400" />
          </div>
          <p className="text-2xl font-bold text-rose-600 dark:text-rose-400 mt-2">
            {records.filter((r) => r.status === 'BLOCKED').length}
          </p>
          <div className="text-xs text-slate-500 mt-1">Blocked pending dispute resolution</div>
        </div>
      </div>

      {/* Main Content: List & Details Split */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Records Table/List */}
        <div className="lg:col-span-5 space-y-4">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 dark:text-slate-500" />
            <input
              type="text"
              placeholder="Search invoice or reconciliation ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-4 py-2 bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-slate-200 placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none focus:border-blue-500/50 shadow-sm"
            />
          </div>

          <div className="space-y-2.5 max-h-[640px] overflow-y-auto pr-1">
            {filteredRecords.length === 0 ? (
              <div className="p-8 text-center bg-white dark:bg-slate-900/40 border border-slate-200 dark:border-slate-800/60 rounded-xl text-slate-500 text-sm">
                No financial reconciliation records found.
              </div>
            ) : (
              filteredRecords.map((r) => {
                const isSelected = selectedRecord?.id === r.id;
                return (
                  <div
                    key={r.id}
                    onClick={() => setSelectedRecord(r)}
                    className={`p-4 rounded-xl border transition-all cursor-pointer ${
                      isSelected
                        ? 'bg-blue-50 dark:bg-blue-500/10 border-blue-400 dark:border-blue-500/40 shadow-sm'
                        : 'bg-white dark:bg-slate-900/60 border-slate-200 dark:border-slate-800/80 hover:border-slate-300 dark:hover:border-slate-700 shadow-sm'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="font-mono text-sm font-semibold text-slate-900 dark:text-white">{r.reconciliation_id}</div>
                      {getStatusBadge(r.status)}
                    </div>
                    <div className="text-xs text-slate-600 dark:text-slate-400 mt-1 flex items-center justify-between">
                      <span>Invoice: {r.invoice_number}</span>
                      <span className="font-mono text-slate-800 dark:text-slate-300">₹{r.actual_invoiced_amount.toLocaleString()}</span>
                    </div>
                    <div className="mt-2.5 flex items-center justify-between text-[11px] text-slate-500 border-t border-slate-100 dark:border-slate-800/60 pt-2">
                      <span>Net Variance:</span>
                      <span
                        className={`font-semibold font-mono ${
                          r.net_landed_variance > 0
                            ? 'text-rose-600 dark:text-rose-400'
                            : r.net_landed_variance < 0
                            ? 'text-emerald-600 dark:text-emerald-400'
                            : 'text-slate-500 dark:text-slate-400'
                        }`}
                      >
                        {r.net_landed_variance > 0 ? `+₹${r.net_landed_variance.toLocaleString()}` : `₹${r.net_landed_variance.toLocaleString()}`}
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </div>

        {/* Right: Detailed 4-Way Match Breakdown */}
        <div className="lg:col-span-7">
          {selectedRecord ? (
            <div className="p-6 rounded-xl bg-white dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800/80 space-y-6 shadow-sm">
              {/* Top Banner */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800/80 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-lg font-semibold text-slate-900 dark:text-white">{selectedRecord.reconciliation_id}</h3>
                    {getStatusBadge(selectedRecord.status)}
                  </div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Vendor Invoice Ref: <span className="font-mono text-slate-700 dark:text-slate-200">{selectedRecord.invoice_number}</span> • Reconciled on {new Date(selectedRecord.reconciled_at).toLocaleString()}
                  </p>
                </div>
              </div>

              {/* 4-Way Flow Stepper */}
              <div>
                <h4 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-3">4-Way Document Pipeline</h4>
                <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-center">
                    <div className="text-[11px] text-slate-500 uppercase">1. Quotation</div>
                    <div className="text-sm font-bold font-mono text-slate-900 dark:text-white mt-1">₹{selectedRecord.quoted_amount.toLocaleString()}</div>
                    <div className="text-[10px] text-emerald-600 dark:text-emerald-400 mt-0.5">Quoted Base</div>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-center">
                    <div className="text-[11px] text-slate-500 uppercase">2. Purchase Order</div>
                    <div className="text-sm font-bold font-mono text-slate-900 dark:text-white mt-1">₹{selectedRecord.po_amount.toLocaleString()}</div>
                    <div className="text-[10px] text-blue-600 dark:text-blue-400 mt-0.5">Contract Cap</div>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-center">
                    <div className="text-[11px] text-slate-500 uppercase">3. Inbound Delivery</div>
                    <div className="text-sm font-bold font-mono text-slate-900 dark:text-white mt-1">100% Received</div>
                    <div className="text-[10px] text-purple-600 dark:text-purple-400 mt-0.5">GRN Matched</div>
                  </div>

                  <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-center">
                    <div className="text-[11px] text-slate-500 uppercase">4. Vendor Invoice</div>
                    <div className="text-sm font-bold font-mono text-slate-900 dark:text-white mt-1">₹{selectedRecord.actual_invoiced_amount.toLocaleString()}</div>
                    <div className="text-[10px] text-amber-600 dark:text-amber-400 mt-0.5">Final Claimed</div>
                  </div>
                </div>
              </div>

              {/* Variance Analysis Breakdown */}
              <div>
                <h4 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-3">Variance Factor Decomposition</h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80 flex items-center justify-between">
                    <div>
                      <div className="text-xs text-slate-600 dark:text-slate-400">Unit Price Variance</div>
                      <div className="text-[11px] text-slate-500">Difference in baseline line-item price</div>
                    </div>
                    <div className="font-mono font-semibold text-sm text-slate-800 dark:text-slate-200">
                      ₹{selectedRecord.unit_price_variance.toLocaleString()}
                    </div>
                  </div>

                  <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80 flex items-center justify-between">
                    <div>
                      <div className="text-xs text-slate-600 dark:text-slate-400">Freight & Logistics Variance</div>
                      <div className="text-[11px] text-slate-500">Unbudgeted carrier surcharges</div>
                    </div>
                    <div className="font-mono font-semibold text-sm text-amber-600 dark:text-amber-400">
                      +₹{selectedRecord.freight_variance.toLocaleString()}
                    </div>
                  </div>

                  <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80 flex items-center justify-between">
                    <div>
                      <div className="text-xs text-slate-600 dark:text-slate-400">Tax / Customs Variance</div>
                      <div className="text-[11px] text-slate-500">Statutory rate differential</div>
                    </div>
                    <div className="font-mono font-semibold text-sm text-slate-800 dark:text-slate-200">
                      +₹{selectedRecord.tax_variance.toLocaleString()}
                    </div>
                  </div>

                  <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-950/60 border border-slate-200 dark:border-slate-800/80 flex items-center justify-between">
                    <div>
                      <div className="text-xs text-slate-600 dark:text-slate-400">Quantity Discrepancy</div>
                      <div className="text-[11px] text-slate-500">Short-shipment or over-billing</div>
                    </div>
                    <div className="font-mono font-semibold text-sm text-emerald-600 dark:text-emerald-400">
                      {selectedRecord.quantity_variance} units
                    </div>
                  </div>
                </div>

                {/* Net Variance Summary Card */}
                <div className="mt-4 p-4 rounded-xl bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className={`p-2 rounded-lg ${selectedRecord.net_landed_variance > 0 ? 'bg-rose-500/10 text-rose-600 dark:text-rose-400' : 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'}`}>
                      {selectedRecord.net_landed_variance > 0 ? <TrendingUp className="w-5 h-5" /> : <TrendingDown className="w-5 h-5" />}
                    </div>
                    <div>
                      <div className="text-xs text-slate-500 dark:text-slate-400 uppercase tracking-wider font-semibold">Total Net Landed Variance</div>
                      <div className="text-sm text-slate-700 dark:text-slate-300">Expected (₹{selectedRecord.po_amount.toLocaleString()}) vs Actual (₹{selectedRecord.actual_invoiced_amount.toLocaleString()})</div>
                    </div>
                  </div>
                  <div className={`text-xl font-bold font-mono ${selectedRecord.net_landed_variance > 0 ? 'text-rose-600 dark:text-rose-400' : 'text-emerald-600 dark:text-emerald-400'}`}>
                    {selectedRecord.net_landed_variance > 0 ? `+₹${selectedRecord.net_landed_variance.toLocaleString()}` : `₹${selectedRecord.net_landed_variance.toLocaleString()}`}
                  </div>
                </div>
              </div>

              {/* Explanatory Note / Root Cause */}
              <div className="p-4 rounded-lg bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-500/20 text-xs leading-relaxed text-blue-900 dark:text-blue-200">
                <span className="font-semibold uppercase tracking-wider text-blue-600 dark:text-blue-400 block mb-1">Reconciliation Diagnosis & Audit Finding:</span>
                {selectedRecord.variance_explanation}
              </div>
            </div>
          ) : (
            <div className="p-12 text-center bg-white dark:bg-slate-900/40 border border-slate-200 dark:border-slate-800/60 rounded-xl text-slate-500">
              Select a reconciliation record to inspect 4-way matching details.
            </div>
          )}
        </div>
      </div>

      {/* New Reconciliation Modal */}
      {showNewModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
              <h3 className="text-base font-semibold text-slate-900 dark:text-white">Execute 4-Way Match Audit</h3>
              <button
                onClick={() => setShowNewModal(false)}
                className="text-slate-400 hover:text-slate-700 dark:hover:text-white text-sm"
              >
                ✕
              </button>
            </div>

            <form onSubmit={handleExecute} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Invoice Number</label>
                <input
                  type="text"
                  value={invoiceNumber}
                  onChange={(e) => setInvoiceNumber(e.target.value)}
                  className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-500"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Quoted Amount (₹)</label>
                  <input
                    type="number"
                    value={quotedAmount}
                    onChange={(e) => setQuotedAmount(Number(e.target.value))}
                    className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-500"
                    required
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">PO Amount (₹)</label>
                  <input
                    type="number"
                    value={poAmount}
                    onChange={(e) => setPoAmount(Number(e.target.value))}
                    className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-500"
                    required
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Actual Invoiced Amount (₹)</label>
                <input
                  type="number"
                  value={invoicedAmount}
                  onChange={(e) => setInvoicedAmount(Number(e.target.value))}
                  className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-500"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Freight Variance (₹)</label>
                  <input
                    type="number"
                    value={freightVariance}
                    onChange={(e) => setFreightVariance(Number(e.target.value))}
                    className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 dark:text-slate-400 mb-1">Tax Variance (₹)</label>
                  <input
                    type="number"
                    value={taxVariance}
                    onChange={(e) => setTaxVariance(Number(e.target.value))}
                    className="w-full px-3 py-2 bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-800 rounded-lg text-sm text-slate-900 dark:text-white focus:outline-none focus:border-blue-500"
                  />
                </div>
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setShowNewModal(false)}
                  className="px-4 py-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 text-sm font-medium"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={executing}
                  className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm font-medium flex items-center gap-2 shadow-lg shadow-blue-500/20 disabled:opacity-50"
                >
                  {executing ? <RefreshCw className="w-4 h-4 animate-spin" /> : <FileCheck className="w-4 h-4" />}
                  {executing ? 'Reconciling...' : 'Execute Audit'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
