import React, { useState } from 'react';
import { api } from '../api/client';
import { BulkImportPreviewResponse } from '../types';

interface BulkOperationsModalProps {
  isOpen: boolean;
  onClose: () => void;
  orgId: string;
  onImportSuccess?: () => void;
}

const TEMPLATES: Record<string, { filename: string; header: string; example: string }> = {
  components: {
    filename: 'components_template.csv',
    header: 'sku,name,category,target_price,target_lead_time_days,safety_stock,reorder_point,moq,specs_json',
    example: 'DISP-OLED-67,6.7" 120Hz LTPO AMOLED,Display,820,7,15000,10000,1000,"{""resolution"":""2796x1290"",""brightness"":""2000 nits""}"\nRAM-LPDDR5-16,16GB LPDDR5X Memory,Memory,450,10,25000,15000,2500,"{""speed"":""8533 Mbps"",""voltage"":""1.05V""}"',
  },
  seller_catalog: {
    filename: 'seller_catalog_template.csv',
    header: 'component_sku,unit_price,monthly_capacity,lead_time_days,min_order_qty,logistics_cost_per_unit,payment_terms,quality_grade',
    example: 'DISP-OLED-67,805,120000,9,1000,18,Net 45,Tier-1 Prime\nRAM-LPDDR5-16,440,250000,8,2000,12,Net 30,Automotive Grade A',
  },
  inventory: {
    filename: 'inventory_update_template.csv',
    header: 'sku,on_hand,reserved,incoming',
    example: 'DISP-OLED-67,22000,5000,30000\nRAM-LPDDR5-16,48000,12000,25000',
  },
};

export const BulkOperationsModal: React.FC<BulkOperationsModalProps> = ({
  isOpen,
  onClose,
  orgId,
  onImportSuccess,
}) => {
  const [activeTab, setActiveTab] = useState<'import' | 'export'>('import');
  const [importType, setImportType] = useState<'components' | 'seller_catalog' | 'inventory'>('components');
  const [csvContent, setCsvContent] = useState<string>('');
  const [loading, setLoading] = useState<boolean>(false);
  const [committing, setCommitting] = useState<boolean>(false);
  const [previewResult, setPreviewResult] = useState<BulkImportPreviewResponse | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleDownloadTemplate = (typeKey: string) => {
    const tpl = TEMPLATES[typeKey];
    if (!tpl) return;
    const fullContent = `${tpl.header}\n${tpl.example}`;
    const blob = new Blob([fullContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.setAttribute('href', url);
    link.setAttribute('download', tpl.filename);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (evt) => {
      const text = evt.target?.result as string;
      setCsvContent(text);
      setPreviewResult(null);
      setErrorMessage(null);
      setSuccessMessage(null);
    };
    reader.readAsText(file);
  };

  const handlePreview = async () => {
    if (!csvContent.trim()) {
      setErrorMessage('Please paste or upload CSV data first.');
      return;
    }
    setLoading(true);
    setErrorMessage(null);
    setSuccessMessage(null);
    try {
      const res = await api.previewBulkCsv({
        import_type: importType,
        csv_content: csvContent,
        org_id: orgId,
      });
      setPreviewResult(res);
      if (res.has_errors) {
        setErrorMessage(`Validation failed with ${res.errors.length} error(s). Review errors below.`);
      }
    } catch (err: any) {
      setErrorMessage(err.message || 'Validation error occurred.');
    } finally {
      setLoading(false);
    }
  };

  const handleCommit = async () => {
    if (!previewResult || previewResult.has_errors || !previewResult.preview_rows.length) {
      setErrorMessage('Cannot commit: resolve errors or generate a valid preview first.');
      return;
    }
    setCommitting(true);
    setErrorMessage(null);
    try {
      const res = await api.commitBulkCsv({
        import_type: importType,
        org_id: orgId,
        rows: previewResult.preview_rows,
      });
      setSuccessMessage(`Successfully imported ${res.committed_count || previewResult.valid_rows_count} records into the catalog/inventory.`);
      setPreviewResult(null);
      setCsvContent('');
      if (onImportSuccess) onImportSuccess();
    } catch (err: any) {
      setErrorMessage(err.message || 'Failed to commit import records.');
    } finally {
      setCommitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
      <div className="bg-slate-900 border border-slate-700/80 rounded-2xl w-full max-w-4xl max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
        
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/90">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-amber-500/20 to-orange-500/20 border border-amber-500/30 flex items-center justify-center text-amber-400 font-bold">
              ⚡
            </div>
            <div>
              <h2 className="text-lg font-bold text-white tracking-tight flex items-center gap-2">
                Enterprise Bulk Operations & Exports
                <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 font-mono">
                  PRODUCTION ENGINE
                </span>
              </h2>
              <p className="text-xs text-slate-400">
                Deterministic CSV validation, catalog ingestion, and audited report generation
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <div className="flex bg-slate-800/80 p-1 rounded-lg border border-slate-700/60 text-xs">
              <button
                onClick={() => setActiveTab('import')}
                className={`px-3 py-1 rounded-md font-medium transition-all ${
                  activeTab === 'import'
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                Bulk Import
              </button>
              <button
                onClick={() => setActiveTab('export')}
                className={`px-3 py-1 rounded-md font-medium transition-all ${
                  activeTab === 'export'
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                Reports Export
              </button>
            </div>
            <button
              onClick={onClose}
              className="p-1.5 text-slate-400 hover:text-white hover:bg-slate-800 rounded-lg transition"
            >
              ✕
            </button>
          </div>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto space-y-6 flex-1 text-sm text-slate-300">
          {errorMessage && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 flex items-start gap-3">
              <span className="text-lg">⚠️</span>
              <div>
                <p className="font-semibold text-rose-200">Validation Notice</p>
                <p className="text-xs mt-0.5">{errorMessage}</p>
              </div>
            </div>
          )}

          {successMessage && (
            <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 flex items-start gap-3">
              <span className="text-lg">✅</span>
              <div>
                <p className="font-semibold text-emerald-200">Import Committed</p>
                <p className="text-xs mt-0.5">{successMessage}</p>
              </div>
            </div>
          )}

          {activeTab === 'import' && (
            <div className="space-y-5">
              {/* Step 1: Select Type & Template */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="col-span-2 space-y-2">
                  <label className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
                    1. Select Ingestion Schema
                  </label>
                  <div className="grid grid-cols-3 gap-2">
                    {[
                      { id: 'components', label: 'BOM Components', desc: 'SKUs, target pricing, specs' },
                      { id: 'seller_catalog', label: 'Seller Catalog', desc: 'Unit price, MOQ, terms' },
                      { id: 'inventory', label: 'Inventory Sync', desc: 'On-hand, reserved, incoming' },
                    ].map((opt) => (
                      <button
                        key={opt.id}
                        onClick={() => {
                          setImportType(opt.id as any);
                          setPreviewResult(null);
                        }}
                        className={`p-3 rounded-xl text-left border transition-all ${
                          importType === opt.id
                            ? 'bg-indigo-600/10 border-indigo-500 text-white ring-1 ring-indigo-500/50'
                            : 'bg-slate-800/40 border-slate-700/60 text-slate-400 hover:border-slate-600 hover:text-slate-200'
                        }`}
                      >
                        <div className="font-semibold text-xs">{opt.label}</div>
                        <div className="text-[10px] text-slate-400 mt-1 leading-tight">{opt.desc}</div>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="space-y-2">
                  <label className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
                    Template & Guidance
                  </label>
                  <div className="bg-slate-800/30 border border-slate-700/60 rounded-xl p-3.5 flex flex-col justify-between h-[82px]">
                    <div className="text-xs text-slate-400">
                      Download RFC-4180 compliant CSV structure:
                    </div>
                    <button
                      onClick={() => handleDownloadTemplate(importType)}
                      className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-indigo-300 hover:text-white border border-slate-700 flex items-center justify-center gap-1.5 transition"
                    >
                      <span>📥</span> Download {importType}.csv
                    </button>
                  </div>
                </div>
              </div>

              {/* Step 2: Input CSV */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="text-xs font-semibold text-slate-300 uppercase tracking-wider">
                    2. Upload or Paste CSV Records
                  </label>
                  <div className="flex items-center gap-2">
                    <label className="cursor-pointer px-2.5 py-1 rounded-md bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-medium text-slate-300 transition">
                      <span>📁 Browse CSV File</span>
                      <input
                        type="file"
                        accept=".csv,text/csv"
                        className="hidden"
                        onChange={handleFileUpload}
                      />
                    </label>
                    {csvContent && (
                      <button
                        onClick={() => {
                          setCsvContent('');
                          setPreviewResult(null);
                        }}
                        className="text-xs text-slate-400 hover:text-rose-400 underline"
                      >
                        Clear
                      </button>
                    )}
                  </div>
                </div>

                <textarea
                  value={csvContent}
                  onChange={(e) => {
                    setCsvContent(e.target.value);
                    setPreviewResult(null);
                  }}
                  placeholder={`Paste CSV content here...\n\nExample:\n${TEMPLATES[importType]?.header}\n${TEMPLATES[importType]?.example}`}
                  rows={6}
                  className="w-full bg-slate-950/70 border border-slate-800 focus:border-indigo-500 rounded-xl p-3 font-mono text-xs text-slate-200 placeholder:text-slate-600 focus:outline-none focus:ring-1 focus:ring-indigo-500 resize-none"
                />
              </div>

              {/* Action Buttons */}
              <div className="flex items-center justify-between pt-2">
                <div className="text-xs text-slate-400">
                  {previewResult ? (
                    <span>
                      Parsed <strong className="text-white">{previewResult.total_rows}</strong> row(s):{' '}
                      <strong className="text-emerald-400">{previewResult.valid_rows_count} valid</strong>,{' '}
                      <strong className="text-rose-400">{previewResult.errors.length} errors</strong>
                    </span>
                  ) : (
                    <span>No unvalidated data committed to database.</span>
                  )}
                </div>

                <div className="flex items-center gap-3">
                  <button
                    onClick={handlePreview}
                    disabled={loading || !csvContent.trim()}
                    className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-xs font-semibold text-slate-200 transition"
                  >
                    {loading ? 'Validating...' : '🔍 Validate & Preview'}
                  </button>

                  <button
                    onClick={handleCommit}
                    disabled={
                      committing ||
                      !previewResult ||
                      previewResult.has_errors ||
                      previewResult.valid_rows_count === 0
                    }
                    className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 text-xs font-semibold text-white shadow-lg shadow-indigo-600/20 transition flex items-center gap-2"
                  >
                    {committing ? 'Committing...' : '🚀 Commit to Production'}
                  </button>
                </div>
              </div>

              {/* Step 3: Preview Table & Errors */}
              {previewResult && (
                <div className="mt-4 border border-slate-800 rounded-xl overflow-hidden bg-slate-950/50">
                  {previewResult.errors.length > 0 && (
                    <div className="p-3 bg-rose-950/40 border-b border-rose-900/40">
                      <p className="text-xs font-semibold text-rose-300 mb-1">
                        Row-Level Validation Errors:
                      </p>
                      <ul className="text-xs text-rose-400/90 list-disc list-inside space-y-0.5 max-h-28 overflow-y-auto">
                        {previewResult.errors.map((err, i) => (
                          <li key={i}>{err}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {previewResult.preview_rows.length > 0 && (
                    <div className="max-h-56 overflow-auto">
                      <table className="w-full text-left text-xs border-collapse font-mono">
                        <thead className="bg-slate-900/80 sticky top-0 border-b border-slate-800 text-slate-400 uppercase text-[10px]">
                          <tr>
                            {Object.keys(previewResult.preview_rows[0]).map((col) => (
                              <th key={col} className="py-2.5 px-3 whitespace-nowrap">
                                {col}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-800/60">
                          {previewResult.preview_rows.map((row, idx) => (
                            <tr key={idx} className="hover:bg-slate-800/20">
                              {Object.values(row).map((val: any, cIdx) => (
                                <td key={cIdx} className="py-2 px-3 text-slate-300 whitespace-nowrap">
                                  {typeof val === 'object' ? JSON.stringify(val) : String(val ?? '')}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {activeTab === 'export' && (
            <div className="space-y-4">
              <div className="border border-slate-800 rounded-xl p-4 bg-slate-900/40">
                <h3 className="text-sm font-semibold text-white">Enterprise Report Data Hub</h3>
                <p className="text-xs text-slate-400 mt-1">
                  Export deterministic, live datasets for governance, audit, and ERP integration (SAP/Oracle).
                </p>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {[
                  {
                    id: 'spend',
                    title: 'Procurement Spend & PO Ledger',
                    desc: 'Total awarded amounts, purchase order statuses, component breakdowns, and delivery timelines.',
                    icon: '💳',
                    badge: 'FINANCIAL LEDGER',
                  },
                  {
                    id: 'scorecards',
                    title: 'Supplier Performance Scorecards',
                    desc: 'OTIF percentages, quality defect rates, historical delay days, and health risk tiers.',
                    icon: '🎯',
                    badge: 'VENDOR INTELLIGENCE',
                  },
                  {
                    id: 'savings',
                    title: 'Savings & Landed Cost Variance',
                    desc: 'Baseline vs. negotiated landed costs, volume tier benefits, and realized savings.',
                    icon: '💰',
                    badge: 'EXECUTIVE AUDIT',
                  },
                  {
                    id: 'concentration',
                    title: 'Supplier Spend Concentration',
                    desc: 'Single-source exposure metrics, Herfindahl concentration index, and category risk.',
                    icon: '🛡️',
                    badge: 'RISK MITIGATION',
                  },
                ].map((rep) => (
                  <div
                    key={rep.id}
                    className="p-4 rounded-xl bg-slate-800/30 border border-slate-700/60 hover:border-slate-600 transition flex flex-col justify-between"
                  >
                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-2xl">{rep.icon}</span>
                        <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                          {rep.badge}
                        </span>
                      </div>
                      <h4 className="text-sm font-semibold text-white">{rep.title}</h4>
                      <p className="text-xs text-slate-400 mt-1">{rep.desc}</p>
                    </div>

                    <div className="mt-4 pt-3 border-t border-slate-800 flex justify-end">
                      <a
                        href={api.getReportExportUrl(rep.id, orgId)}
                        download
                        className="px-3 py-1.5 rounded-lg bg-indigo-600/20 hover:bg-indigo-600/30 text-indigo-300 hover:text-white border border-indigo-500/30 text-xs font-semibold flex items-center gap-1.5 transition"
                      >
                        <span>📥</span> Export CSV
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3 border-t border-slate-800 bg-slate-900/90 flex items-center justify-between text-xs text-slate-400">
          <div>Tenant Isolation: <span className="font-mono text-slate-300">{orgId.slice(0, 8)}...</span></div>
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-medium transition"
          >
            Close
          </button>
        </div>

      </div>
    </div>
  );
};
