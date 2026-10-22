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
  Terminal,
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
    <aside className="w-64 bg-white/95 dark:bg-[#0b1120] border-r border-slate-200/90 dark:border-slate-800/80 flex flex-col justify-between shrink-0 select-none transition-colors duration-200 backdrop-blur-md z-20">
      <div className="flex-1 flex flex-col min-h-0">
        {/* Enterprise Brand Header */}
        <div className="p-4 border-b border-slate-200/80 dark:border-slate-800/80 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="relative">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-cyan-600 via-indigo-600 to-cyan-400 flex items-center justify-center shadow-md shadow-cyan-500/25 ring-1 ring-white/20">
                <Boxes className="w-5 h-5 text-white" />
              </div>
              <span className="absolute -bottom-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-emerald-500 ring-2 ring-white dark:ring-[#0b1120]" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-extrabold text-sm tracking-wider bg-gradient-to-r from-slate-950 via-slate-800 to-cyan-600 dark:from-white dark:via-slate-200 dark:to-cyan-400 bg-clip-text text-transparent">
                  RECONCILE
                </span>
                <span className="px-1.5 py-0.2 rounded text-[9px] font-mono font-bold bg-cyan-500/10 dark:bg-cyan-400/10 text-cyan-700 dark:text-cyan-300 border border-cyan-500/20">
                  v3.2
                </span>
              </div>
              <div className="text-[10px] font-mono tracking-wider text-slate-500 dark:text-slate-400 font-medium">
                {isBuyer ? 'OEM Buyer Platform' : 'Tier-1 Supplier Hub'}
              </div>
            </div>
          </div>
        </div>

        {/* Tenant Scope Card */}
        <div className="px-3 pt-3 pb-1">
          <div className="px-3 py-2 rounded-xl bg-slate-100/80 dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-800/90 shadow-sm flex items-center justify-between">
            <div className="min-w-0 pr-2">
              <div className="text-[9px] font-mono font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                Active Tenant
              </div>
              <div className="font-semibold text-xs text-slate-900 dark:text-slate-200 truncate mt-0.5">
                {user?.organization_name || (isBuyer ? 'Apex Mobile Tech' : 'Supplier Partner')}
              </div>
            </div>
            <span className="px-2 py-0.5 rounded-full text-[9px] font-mono font-bold bg-indigo-500/10 dark:bg-indigo-400/15 text-indigo-700 dark:text-indigo-300 border border-indigo-500/20 shrink-0">
              {isBuyer ? 'OEM' : 'SELLER'}
            </span>
          </div>
        </div>

        {/* Navigation Groups */}
        <nav className="p-3 space-y-4 overflow-y-auto flex-1 custom-scrollbar">
          {sections.map((sec, secIdx) => (
            <div key={secIdx} className="space-y-0.5">
              <div className="px-3 py-1 text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500 flex items-center justify-between">
                <span>{sec.title}</span>
              </div>
              {sec.items.map((item) => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => setActiveTab(item.id)}
                    className={`w-full group relative flex items-center justify-between px-3 py-2 rounded-xl text-xs font-medium transition-all duration-150 cursor-pointer ${
                      isActive
                        ? 'bg-gradient-to-r from-cyan-500/15 via-indigo-500/10 to-transparent text-cyan-600 dark:text-cyan-400 font-semibold shadow-sm border border-cyan-500/25'
                        : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100/80 dark:hover:bg-slate-800/50'
                    }`}
                  >
                    {isActive && (
                      <span className="absolute left-0 top-1.5 bottom-1.5 w-1 rounded-r-full bg-gradient-to-b from-cyan-400 to-indigo-500" />
                    )}
                    <div className="flex items-center gap-2.5 truncate">
                      <Icon
                        className={`w-4 h-4 shrink-0 transition-colors ${
                          isActive
                            ? 'text-cyan-600 dark:text-cyan-400'
                            : 'text-slate-400 dark:text-slate-500 group-hover:text-slate-700 dark:group-hover:text-slate-300'
                        }`}
                      />
                      <span className="truncate">{item.label}</span>
                    </div>
                    {item.badge !== undefined && (
                      <span className="relative flex items-center justify-center">
                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-60"></span>
                        <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-amber-500/20 text-amber-600 dark:text-amber-400 border border-amber-500/30 shrink-0 font-mono">
                          {item.badge}
                        </span>
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
          ))}
        </nav>
      </div>

      {/* Enterprise System Telemetry Footer */}
      <div className="p-3 border-t border-slate-200/80 dark:border-slate-800/80 bg-slate-50/80 dark:bg-[#070c18] space-y-2">
        <div className="flex items-center justify-between text-[11px] font-mono">
          <div className="flex items-center gap-1.5">
            <span className="relative flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
            <span className="text-slate-700 dark:text-slate-300 font-medium">OR-Tools MILP</span>
          </div>
          <span className="text-[10px] font-bold text-emerald-600 dark:text-emerald-400">ONLINE</span>
        </div>
        <div className="flex items-center justify-between text-[10px] text-slate-500 dark:text-slate-400 font-mono pt-1 border-t border-slate-200/50 dark:border-slate-800/60">
          <span>HA Cluster • 99.99%</span>
          <span className="flex items-center gap-1 text-[9px] bg-slate-200/60 dark:bg-slate-800 px-1.5 py-0.5 rounded">
            <Terminal className="w-2.5 h-2.5" />
            Ctrl+K
          </span>
        </div>
      </div>
    </aside>
  );
};
