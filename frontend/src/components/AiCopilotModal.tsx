import React, { useState } from 'react';
import {
  Sparkles,
  Send,
  ShieldCheck,
  AlertTriangle,
  ShieldAlert,
  Database,
  CheckCircle2,
  X,
  Bot,
  RefreshCw,
} from 'lucide-react';
import { api } from '../api/client';
import { CopilotQueryResponse } from '../types';

interface AiCopilotModalProps {
  isOpen: boolean;
  onClose: () => void;
  currentOrgId: string;
}

export const AiCopilotModal: React.FC<AiCopilotModalProps> = ({
  isOpen,
  onClose,
  currentOrgId,
}) => {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [history, setHistory] = useState<{ query: string; response: CopilotQueryResponse }[]>([]);

  const promptChips = [
    'Why did Lumina Optronics become our primary Display supplier?',
    'Why is RAM sourcing concentrated with Micronix Semiconductor?',
    'Which OLED display suppliers offer the lowest landed cost?',
    'Show all suppliers with OTIF reliability above 95%',
    'What happens if Lumina Optronics increases prices by 15%?',
  ];

  const handleAsk = async (textToAsk?: string) => {
    const q = textToAsk || query;
    if (!q.trim() || loading) return;

    setLoading(true);
    try {
      const res = await api.queryCopilot({
        query: q,
        org_id: currentOrgId,
        context_type: 'buyer',
      });
      setHistory((prev) => [{ query: q, response: res }, ...prev]);
      if (!textToAsk) setQuery('');
    } catch (err: any) {
      console.error('Copilot query failed:', err);
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  const renderGovernanceBadge = (mode: string) => {
    switch (mode) {
      case 'AUTONOMOUS':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-400 border border-emerald-500/30">
            <ShieldCheck className="w-3.5 h-3.5" />
            AUTONOMOUS (Informational Analysis)
          </span>
        );
      case 'REQUIRES APPROVAL':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-amber-500/15 text-amber-400 border border-amber-500/30">
            <AlertTriangle className="w-3.5 h-3.5" />
            REQUIRES APPROVAL (Human Sign-off)
          </span>
        );
      case 'BLOCKED':
        return (
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-rose-500/15 text-rose-400 border border-rose-500/30">
            <ShieldAlert className="w-3.5 h-3.5" />
            BLOCKED (Governance Restriction)
          </span>
        );
      default:
        return null;
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
      <div className="w-full max-w-3xl bg-slate-900 border border-slate-700/80 rounded-2xl shadow-2xl shadow-cyan-950/40 flex flex-col max-h-[85vh] overflow-hidden text-slate-200">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-800 bg-slate-900/90">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-gradient-to-tr from-cyan-600 to-blue-600 text-white shadow-lg shadow-cyan-500/20">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-semibold text-white">RECONCILE Enterprise AI Copilot</h3>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
                  GROQ MULTI-KEY ROTATION
                </span>
              </div>
              <p className="text-xs text-slate-400">Grounded strictly in verified enterprise sourcing and catalog records</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content Area */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6 divide-y divide-slate-800/60">
          {/* Query Chips */}
          <div className="space-y-2">
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-cyan-400" />
              Frequently Asked Intelligence Queries
            </div>
            <div className="flex flex-wrap gap-2">
              {promptChips.map((chip, idx) => (
                <button
                  key={idx}
                  onClick={() => handleAsk(chip)}
                  disabled={loading}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-800/80 hover:bg-cyan-500/15 hover:text-cyan-200 border border-slate-700 hover:border-cyan-500/40 text-slate-300 transition-all text-left"
                >
                  {chip}
                </button>
              ))}
            </div>
          </div>

          {/* Conversation Stream */}
          <div className="pt-4 space-y-4">
            {loading && (
              <div className="p-4 rounded-xl bg-slate-800/50 border border-slate-700/60 flex items-center gap-3">
                <RefreshCw className="w-4 h-4 text-cyan-400 animate-spin" />
                <span className="text-xs text-slate-300 font-medium">
                  Querying live database BOM, supplier performance scorecards, and pricing tiers...
                </span>
              </div>
            )}

            {history.length === 0 && !loading && (
              <div className="p-10 text-center text-slate-400">
                <Bot className="w-10 h-10 mx-auto mb-3 text-slate-600" />
                <p className="text-sm font-medium text-slate-300">Ask any question regarding your supply chain</p>
                <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
                  Answers are guaranteed 100% grounded in your stored catalog prices, supplier performance logs, and contract boundaries.
                </p>
              </div>
            )}

            {history.map((item, idx) => (
              <div key={idx} className="p-4 rounded-xl bg-slate-800/40 border border-slate-700/80 space-y-3">
                {/* User Prompt */}
                <div className="flex items-start gap-2.5">
                  <div className="w-6 h-6 rounded-full bg-slate-700 flex items-center justify-center text-[11px] font-bold text-slate-300 shrink-0 mt-0.5">
                    U
                  </div>
                  <div className="text-sm font-medium text-slate-100">{item.query}</div>
                </div>

                {/* Copilot Answer */}
                <div className="pl-8 space-y-3">
                  <div className="flex items-center gap-2">
                    {renderGovernanceBadge(item.response.governance_mode)}
                    <span className="text-[11px] text-slate-400">{item.response.boundary_explanation}</span>
                  </div>

                  <div className="p-3.5 rounded-lg bg-slate-900/90 border border-slate-800 text-sm text-slate-200 leading-relaxed whitespace-pre-line font-sans">
                    {item.response.answer}
                  </div>

                  {/* Citations */}
                  {item.response.data_citations && item.response.data_citations.length > 0 && (
                    <div className="flex items-center gap-3 text-[11px] text-slate-400 pt-1">
                      <span className="flex items-center gap-1 text-cyan-400">
                        <Database className="w-3 h-3" /> Grounded In:
                      </span>
                      {item.response.data_citations.map((c, cIdx) => (
                        <span key={cIdx} className="flex items-center gap-1 font-mono">
                          <CheckCircle2 className="w-3 h-3 text-emerald-400" />
                          {c.count} {c.type.replace(/_/g, ' ')}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Input Footer */}
        <div className="p-4 border-t border-slate-800 bg-slate-900/95 flex items-center gap-3">
          <input
            type="text"
            placeholder="Ask a question about components, supplier reliability, or pricing scenarios..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAsk()}
            className="flex-1 bg-slate-800/80 border border-slate-700 focus:border-cyan-500 rounded-xl px-4 py-2.5 text-sm text-slate-100 placeholder-slate-500 outline-none transition-all"
          />
          <button
            onClick={() => handleAsk()}
            disabled={!query.trim() || loading}
            className="px-4 py-2.5 rounded-xl bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 text-white font-medium text-sm flex items-center gap-2 shadow-lg shadow-cyan-900/30 transition-all shrink-0"
          >
            <Send className="w-4 h-4" />
            <span>Ask AI</span>
          </button>
        </div>
      </div>
    </div>
  );
};
