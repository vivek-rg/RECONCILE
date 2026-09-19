import React from 'react';
import {
  LayoutDashboard,
  Cpu,
  Sparkles,
  ShieldCheck,
  Zap,
  History,
  Building2,
  Boxes,
  Layers,
  Send,
  MessageSquare,
  Activity,
  Package,
  Target,
  FileCheck,
  BookOpen,
  Network,
  Server,
  Bot,
  Receipt,
  Database,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export type TabType =
  | 'components'
  | 'rfqs'
  | 'negotiations'
  | 'agent-activity'
  | 'dashboard'
  | 'simulator'
  | 'recommendations'
  | 'governance'
  | 'executions'
  | 'audit'
  | 'suppliers'
  | 'seller-workspace'
  | 'scorecards'
  | 'contracts-orders'
  | 'decision-ledger'
  | 'risk-graph'
  | 'operations'
  | 'ai-governance'
  | 'reconciliation'
  | 'data-quality';

interface NavItem {
  id: TabType;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: number;
}

interface NavSection {
  title: string;
  items: NavItem[];
}

interface SidebarProps {
  activeTab: TabType;
  setActiveTab: (tab: TabType) => void;
  pendingCount: number;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab, pendingCount }) => {
  const { isBuyer, isSeller, user } = useAuth();

  const buyerNavSections: NavSection[] = [
    {
      title: 'Executive & Sourcing',
      items: [
        { id: 'dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
        { id: 'components', label: 'Component Intelligence', icon: Layers },
        { id: 'rfqs', label: 'RFQ & Quote Matrix', icon: Send },
        { id: 'scorecards', label: 'Scorecards & MCDA', icon: Target },
        { id: 'suppliers', label: 'Supplier 360°', icon: Building2 },
      ],
    },
    {
      title: 'Decision & Risk Engine',
      items: [
        { id: 'decision-ledger', label: 'Decision Ledger', icon: BookOpen },
        { id: 'simulator', label: 'Scenario Simulator', icon: Cpu },
        { id: 'risk-graph', label: 'Risk Dependency Graph', icon: Network },
        { id: 'recommendations', label: 'AI Recommendations', icon: Sparkles },
      ],
    },
    {
      title: 'Commerce & Execution',
      items: [
        { id: 'negotiations', label: 'Negotiation Center', icon: MessageSquare },
        { id: 'contracts-orders', label: 'Contracts & Operations', icon: FileCheck },
        { id: 'reconciliation', label: '4-Way Reconciliation', icon: Receipt },
        { id: 'executions', label: 'Execution Log', icon: Zap },
      ],
    },
    {
      title: 'Governance & Infrastructure',
      items: [
        {
          id: 'governance',
          label: 'Policy & Approvals',
          icon: ShieldCheck,
          badge: pendingCount > 0 ? pendingCount : undefined,
        },
        { id: 'ai-governance', label: 'AI Governance', icon: Bot },
        { id: 'data-quality', label: 'Data Quality', icon: Database },
        { id: 'agent-activity', label: 'Agent Activity', icon: Activity },
        { id: 'operations', label: 'Operations & Traces', icon: Server },
        { id: 'audit', label: 'Audit Trail', icon: History },
      ],
    },
  ];

  const sellerNavSections: NavSection[] = [
    {
      title: 'Commercial Operations',
      items: [
        { id: 'seller-workspace', label: 'Catalog & Inventory', icon: Package },
        { id: 'rfqs', label: 'Incoming RFQs & Quotes', icon: Send },
        { id: 'contracts-orders', label: 'Contracts & Consignments', icon: FileCheck },
        { id: 'negotiations', label: 'Negotiation Center', icon: MessageSquare },
      ],
    },
    {
      title: 'Performance & Audit',
      items: [
        { id: 'scorecards', label: 'Performance Scorecard', icon: Target },
        { id: 'agent-activity', label: 'Seller Agent Activity', icon: Activity },
        { id: 'operations', label: 'Operations & Telemetry', icon: Server },
        { id: 'audit', label: 'Governance & Audit', icon: History },
      ],
    },
  ];

  const sections = isSeller ? sellerNavSections : buyerNavSections;

  return (
    <aside className="w-64 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 flex flex-col justify-between shrink-0 select-none transition-colors duration-200">
      <div className="flex-1 flex flex-col min-h-0">
        {/* Brand Logo */}
        <div className="p-5 border-b border-slate-200 dark:border-slate-800/80 flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-cyan-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <Boxes className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="font-bold text-base tracking-wider bg-gradient-to-r from-slate-900 via-slate-700 to-cyan-600 dark:from-white dark:via-slate-200 dark:to-cyan-400 bg-clip-text text-transparent">
              RECONCILE
            </div>
            <div className="text-[10px] uppercase font-mono tracking-widest text-cyan-600 dark:text-cyan-400 font-bold">
              {isBuyer ? 'Buyer Platform' : 'Supplier Platform'}
            </div>
          </div>
        </div>

        {/* Role Scope Badge */}
        <div className="px-4 pt-3 pb-1">
          <div className="px-3 py-1.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 text-xs">
            <span className="text-slate-400 text-[10px] font-mono uppercase block">Active Scope:</span>
            <span className="font-bold text-slate-800 dark:text-slate-200 truncate block">
              {user?.organization_name || (isBuyer ? 'Apex Mobile Technologies' : 'Supplier Partner')}
            </span>
          </div>
        </div>

        {/* Navigation with Grouped Sections */}
        <nav className="p-3 space-y-4 overflow-y-auto flex-1 custom-scrollbar">
          {sections.map((sec, secIdx) => (
            <div key={secIdx} className="space-y-1">
              <div className="px-3 text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                {sec.title}
              </div>
              {sec.items.map((item) => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => setActiveTab(item.id)}
                    className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium transition-all cursor-pointer ${
                      isActive
                        ? 'bg-cyan-500/10 dark:bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30 shadow-sm font-semibold'
                        : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/60'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 truncate">
                      <Icon
                        className={`w-4 h-4 shrink-0 ${
                          isActive ? 'text-cyan-600 dark:text-cyan-400' : 'text-slate-500 dark:text-slate-400'
                        }`}
                      />
                      <span className="truncate">{item.label}</span>
                    </div>
                    {item.badge !== undefined && (
                      <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30 shrink-0">
                        {item.badge}
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          ))}
        </nav>
      </div>

      {/* Engine Status Footer */}
      <div className="p-3.5 border-t border-slate-200 dark:border-slate-800/80 bg-slate-50 dark:bg-slate-950/40">
        <div className="flex items-center gap-2">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
          </span>
          <div className="text-[11px] font-mono text-slate-700 dark:text-slate-300 truncate">
            <span className="text-emerald-600 dark:text-emerald-400 font-semibold">Decision Engine</span> Operational
          </div>
        </div>
      </div>
    </aside>
  );
};
