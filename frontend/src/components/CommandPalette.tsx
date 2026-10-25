import React, { useState, useEffect, useRef } from 'react';
import {
  Search,
  Cpu,
  Building2,
  FileText,
  Truck,
  Sparkles,
  Layers,
  ArrowRight,
  Sliders,
  UploadCloud,
  X,
  Command,
  LayoutDashboard,
  Bot,
  ShieldCheck,
} from 'lucide-react';
import { api } from '../api/client';
import { SearchResultItem } from '../types';

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (view: string) => void;
  onOpenCopilot: () => void;
  onOpenBulk: () => void;
  currentOrgId?: string;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  isOpen,
  onClose,
  onNavigate,
  onOpenCopilot,
  onOpenBulk,
  currentOrgId,
}) => {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [selectedIndex, setSelectedIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 50);
      setQuery('');
      setResults([]);
      setSelectedIndex(0);
    }
  }, [isOpen]);

  // Keyboard shortcut listener for Ctrl+K / Cmd+K
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        if (isOpen) {
          onClose();
        } else {
          // Open palette
          (window as any).__openCommandPalette?.();
        }
      }
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  // Debounced search
  useEffect(() => {
    if (!query.trim()) {
      setResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await api.globalSearch(query, currentOrgId);
        setResults(res.results || []);
        setSelectedIndex(0);
      } catch (err) {
        console.error('Command palette search error:', err);
      } finally {
        setLoading(false);
      }
    }, 200);
    return () => clearTimeout(timer);
  }, [query, currentOrgId]);

  const quickActions = [
    {
      id: 'action-dashboard',
      title: 'Executive Intelligence Dashboard',
      subtitle: 'Company-wide procurement KPIs, category spend & disruption overview',
      icon: LayoutDashboard,
      badge: 'WORKSPACE',
      action: () => {
        onNavigate('dashboard');
        onClose();
      },
    },
    {
      id: 'action-sourcing',
      title: 'Component Sourcing & Smartphone BOM',
      subtitle: 'Hardware bills of materials, RFQ matrix, supplier directory & scorecards',
      icon: Layers,
      badge: 'SOURCING',
      action: () => {
        onNavigate('sourcing');
        onClose();
      },
    },
    {
      id: 'action-negotiations',
      title: 'AI Negotiation Center',
      subtitle: 'Autonomous buyer-supplier negotiation sessions, price concessions & transcripts',
      icon: Bot,
      badge: 'AI NEGOTIATOR',
      action: () => {
        onNavigate('negotiation');
        onClose();
      },
    },
    {
      id: 'action-reports',
      title: 'Intelligence Reports & Scenario Simulator',
      subtitle: 'MILP solver recommendations, Monte Carlo simulations & 4-way reconciliation',
      icon: Sliders,
      badge: 'INTELLIGENCE',
      action: () => {
        onNavigate('reports');
        onClose();
      },
    },
    {
      id: 'action-governance',
      title: 'Company Policies & AI Fleet Governance',
      subtitle: 'Procurement policy guardrails, human approvals, contracts & audit logs',
      icon: ShieldCheck,
      badge: 'GOVERNANCE',
      action: () => {
        onNavigate('company-policies');
        onClose();
      },
    },
    {
      id: 'action-copilot',
      title: 'Ask RECONCILE AI Copilot',
      subtitle: 'Ask about sourcing concentration, pricing volatility, or supplier risks',
      icon: Sparkles,
      badge: 'AI ASSISTANT',
      action: () => {
        onClose();
        onOpenCopilot();
      },
    },
    {
      id: 'action-bulk',
      title: 'Bulk CSV Import & Report Exports',
      subtitle: 'Validate and commit catalog items or export spend reports',
      icon: UploadCloud,
      badge: 'BULK OPS',
      action: () => {
        onClose();
        onOpenBulk();
      },
    },
  ];

  if (!isOpen) return null;

  const getItemIcon = (type: string) => {
    switch (type) {
      case 'component':
        return <Cpu className="w-4 h-4 text-sky-400" />;
      case 'supplier':
        return <Building2 className="w-4 h-4 text-emerald-400" />;
      case 'rfq':
        return <FileText className="w-4 h-4 text-amber-400" />;
      case 'purchase_order':
        return <Truck className="w-4 h-4 text-purple-400" />;
      case 'contract':
        return <Layers className="w-4 h-4 text-indigo-400" />;
      default:
        return <Search className="w-4 h-4 text-slate-400" />;
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-20 px-4 bg-slate-950/80 backdrop-blur-sm animate-fade-in">
      <div className="w-full max-w-2xl bg-slate-900 border border-slate-700/80 rounded-2xl shadow-2xl shadow-cyan-950/30 overflow-hidden text-slate-200">
        {/* Search Input */}
        <div className="flex items-center px-4 py-3.5 border-b border-slate-800 gap-3 bg-slate-900/90">
          <Search className="w-5 h-5 text-cyan-400 shrink-0" />
          <input
            ref={inputRef}
            type="text"
            placeholder="Type a component, supplier, PO, contract, or action... (Esc to close)"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="flex-1 bg-transparent border-none outline-none text-slate-100 placeholder-slate-500 text-sm font-medium"
          />
          {loading && (
            <div className="w-4 h-4 border-2 border-cyan-500 border-t-transparent rounded-full animate-spin shrink-0" />
          )}
          <button
            onClick={onClose}
            className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Results / Quick Actions */}
        <div className="max-h-[60vh] overflow-y-auto divide-y divide-slate-800/60 p-2">
          {query.trim() && results.length > 0 ? (
            <div>
              <div className="px-3 py-1.5 text-[11px] font-semibold text-cyan-400 uppercase tracking-wider">
                Database Search Results ({results.length})
              </div>
              <div className="space-y-1 mt-1">
                {results.map((item, idx) => (
                  <button
                    key={item.id}
                    onClick={() => {
                      onNavigate(item.action_view);
                      onClose();
                    }}
                    className={`w-full flex items-center justify-between p-2.5 rounded-xl text-left transition-all ${
                      selectedIndex === idx
                        ? 'bg-cyan-500/15 border border-cyan-500/40 text-cyan-100'
                        : 'hover:bg-slate-800/70 border border-transparent'
                    }`}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="p-2 rounded-lg bg-slate-800 border border-slate-700">
                        {getItemIcon(item.type)}
                      </div>
                      <div className="truncate">
                        <div className="text-sm font-medium text-slate-200 truncate">{item.title}</div>
                        <div className="text-xs text-slate-400 truncate">{item.subtitle}</div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold tracking-wider uppercase bg-slate-800 text-slate-300 border border-slate-700">
                        {item.badge}
                      </span>
                      <ArrowRight className="w-4 h-4 text-slate-500" />
                    </div>
                  </button>
                ))}
              </div>
            </div>
          ) : query.trim() && !loading && results.length === 0 ? (
            <div className="p-8 text-center text-slate-400">
              <Search className="w-8 h-8 mx-auto mb-2 text-slate-600" />
              <p className="text-sm font-medium">No matching records found for "{query}"</p>
              <p className="text-xs text-slate-500 mt-1">Try searching by component name, supplier, SKU, or PO number.</p>
            </div>
          ) : (
            <div>
              <div className="px-3 py-1.5 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
                Quick Actions & Enterprise Workspaces
              </div>
              <div className="space-y-1 mt-1">
                {quickActions.map((qa) => {
                  const Icon = qa.icon;
                  return (
                    <button
                      key={qa.id}
                      onClick={qa.action}
                      className="w-full flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-800/80 transition-all border border-transparent hover:border-slate-700 text-left"
                    >
                      <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-cyan-500/10 border border-cyan-500/20 text-cyan-400">
                          <Icon className="w-4 h-4" />
                        </div>
                        <div>
                          <div className="text-sm font-medium text-slate-200">{qa.title}</div>
                          <div className="text-xs text-slate-400">{qa.subtitle}</div>
                        </div>
                      </div>
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold tracking-wider uppercase bg-slate-800 text-slate-400 border border-slate-700">
                        {qa.badge}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* Footer Navigation Hints */}
        <div className="px-4 py-2.5 bg-slate-950/60 border-t border-slate-800/80 flex items-center justify-between text-xs text-slate-500">
          <div className="flex items-center gap-4">
            <span className="flex items-center gap-1">
              <kbd className="px-1.5 py-0.5 bg-slate-800 rounded border border-slate-700 font-mono text-[10px] text-slate-300">↑↓</kbd> navigate
            </span>
            <span className="flex items-center gap-1">
              <kbd className="px-1.5 py-0.5 bg-slate-800 rounded border border-slate-700 font-mono text-[10px] text-slate-300">↵</kbd> select
            </span>
            <span className="flex items-center gap-1">
              <kbd className="px-1.5 py-0.5 bg-slate-800 rounded border border-slate-700 font-mono text-[10px] text-slate-300">esc</kbd> close
            </span>
          </div>
          <div className="flex items-center gap-1.5 text-cyan-400 font-mono text-[11px]">
            <Command className="w-3 h-3" />
            <span>RECONCILE COMMAND PALETTE</span>
          </div>
        </div>
      </div>
    </div>
  );
};
