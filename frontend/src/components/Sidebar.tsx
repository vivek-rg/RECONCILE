import React from 'react';
import {
  LayoutDashboard,
  Layers,
  MessageSquare,
  FileText,
  ShieldCheck,
  Package,
  Send,
  FileCheck,
  Target,
  Boxes,
  Terminal,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export type PrimaryWorkspace =
  | 'dashboard'
  | 'sourcing'
  | 'negotiation'
  | 'reports'
  | 'company-policies'
  | 'seller-workspace';

export type TabType =
  | 'dashboard'
  | 'sourcing'
  | 'negotiation'
  | 'reports'
  | 'company-policies'
  | 'components'
  | 'rfqs'
  | 'scorecards'
  | 'suppliers'
  | 'negotiations'
  | 'agent-activity'
  | 'recommendations'
  | 'simulator'
  | 'risk-graph'
  | 'decision-ledger'
  | 'reconciliation'
  | 'reports-hub'
  | 'governance'
  | 'ai-governance'
  | 'contracts-orders'
  | 'operations'
  | 'audit'
  | 'data-quality'
  | 'executions'
  | 'seller-workspace';

interface PrimaryNavItem {
  id: PrimaryWorkspace | TabType;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  description: string;
  badge?: number;
}

interface SidebarProps {
  activeTab: TabType;
  setActiveTab: (tab: TabType) => void;
  pendingCount: number;
  activeRfqCount?: number;
  activeNegCount?: number;
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  setActiveTab,
  pendingCount,
  activeRfqCount = 4,
  activeNegCount = 1,
  isMobileOpen = false,
  onCloseMobile,
}) => {
  const { isBuyer, isSeller, user } = useAuth();

  // Determine current active primary workspace from activeTab
  const getActiveWorkspace = (): string => {
    if (activeTab === 'dashboard') return 'dashboard';
    if (['sourcing', 'components', 'rfqs', 'scorecards', 'suppliers'].includes(activeTab)) return 'sourcing';
    if (['negotiation', 'negotiations', 'agent-activity'].includes(activeTab)) return 'negotiation';
    if (['reports', 'reports-hub', 'recommendations', 'simulator', 'risk-graph', 'decision-ledger', 'reconciliation'].includes(activeTab)) return 'reports';
    if (['company-policies', 'buyer-profile', 'governance', 'ai-governance', 'contracts-orders', 'operations', 'audit', 'data-quality', 'executions'].includes(activeTab)) return 'company-policies';
    if (activeTab === 'seller-workspace') return 'seller-workspace';
    return 'dashboard';
  };

  const currentWorkspace = getActiveWorkspace();

  // Exactly 5 Primary Destinations for Buyer OEM
  const buyerPrimaryNav: PrimaryNavItem[] = [
    {
      id: 'dashboard',
      label: 'Dashboard',
      icon: LayoutDashboard,
      description: 'Intelligence & Disruption Overview',
    },
    {
      id: 'sourcing',
      label: 'Component Sourcing',
      icon: Layers,
      description: 'Suppliers, RFQs, BOM & Inventory',
      badge: activeRfqCount > 0 ? activeRfqCount : undefined,
    },
    {
      id: 'negotiation',
      label: 'AI Negotiation',
      icon: MessageSquare,
      description: 'Autonomous Buyer Agent & Traces',
      badge: activeNegCount > 0 ? activeNegCount : undefined,
    },
    {
      id: 'reports',
      label: 'Intelligence Reports',
      icon: FileText,
      description: 'Recommendations, Risk & Simulation',
    },
    {
      id: 'company-policies',
      label: 'Company & Policies',
      icon: ShieldCheck,
      description: 'Governance, Orders & Operations',
      badge: pendingCount > 0 ? pendingCount : undefined,
    },
  ];

  // Exactly 5 Role-Aware Primary Destinations for Seller Hub
  const sellerPrimaryNav: PrimaryNavItem[] = [
    {
      id: 'seller-workspace',
      label: 'Catalog & Inventory',
      icon: Package,
      description: 'Private Catalog & Factory Capacity',
    },
    {
      id: 'rfqs',
      label: 'Incoming RFQs',
      icon: Send,
      description: 'Buyer Requests & Bid Submissions',
    },
    {
      id: 'negotiations',
      label: 'AI Negotiation',
      icon: MessageSquare,
      description: 'Seller Counteroffers & agreed terms',
    },
    {
      id: 'contracts-orders',
      label: 'Contracts & Orders',
      icon: FileCheck,
      description: 'Confirmed POs & Logistics Tracking',
    },
    {
      id: 'scorecards',
      label: 'Scorecard & Audit',
      icon: Target,
      description: 'Delivery Performance & Governance',
    },
  ];

  const primaryNavItems = isSeller ? sellerPrimaryNav : buyerPrimaryNav;

  const handleNavClick = (id: string) => {
    setActiveTab(id as TabType);
    if (onCloseMobile) onCloseMobile();
  };

  const sidebarContent = (
    <aside className="w-64 h-full bg-white dark:bg-[#0b1120] border-r border-slate-200/90 dark:border-slate-800/80 flex flex-col justify-between shrink-0 select-none transition-colors duration-200 backdrop-blur-md">
      <div className="flex-1 flex flex-col min-h-0">
        {/* Brand Header */}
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
                  ERP
                </span>
              </div>
              <div className="text-[10px] font-mono tracking-wider text-slate-500 dark:text-slate-400 font-medium">
                {isBuyer ? 'OEM Procurement Platform' : 'Tier-1 Supplier Hub'}
              </div>
            </div>
          </div>
          {onCloseMobile && (
            <button
              onClick={onCloseMobile}
              className="md:hidden p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800"
              aria-label="Close menu"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* Tenant Scope Card */}
        <div className="px-3 pt-3 pb-2">
          <div className="px-3 py-2.5 rounded-xl bg-slate-100/90 dark:bg-slate-900/90 border border-slate-200/90 dark:border-slate-800/90 shadow-xs flex items-center justify-between">
            <div className="min-w-0 pr-2">
              <div className="text-[9px] font-mono font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
                Active Organization
              </div>
              <div className="font-semibold text-xs text-slate-900 dark:text-slate-200 truncate mt-0.5">
                {user?.organization_name || (isBuyer ? 'Apex Mobile Technologies' : 'Supplier Partner')}
              </div>
            </div>
            <span className="px-2 py-0.5 rounded-full text-[9px] font-mono font-bold bg-indigo-500/10 dark:bg-indigo-400/15 text-indigo-700 dark:text-indigo-300 border border-indigo-500/20 shrink-0">
              {isBuyer ? 'BUYER' : 'SELLER'}
            </span>
          </div>
        </div>

        {/* Primary 5-Workspace Navigation */}
        <div className="px-3 py-1 text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
          Core Workspaces
        </div>
        <nav className="p-3 pt-1 space-y-1.5 overflow-y-auto flex-1 custom-scrollbar">
          {primaryNavItems.map((item) => {
            const Icon = item.icon;
            const isSelected = isSeller
              ? activeTab === item.id
              : currentWorkspace === item.id;

            return (
              <button
                key={item.id}
                onClick={() => handleNavClick(item.id)}
                className={`w-full group relative flex items-center justify-between px-3 py-2.5 rounded-xl text-left transition-all duration-150 cursor-pointer ${
                  isSelected
                    ? 'bg-gradient-to-r from-cyan-500/15 via-indigo-500/10 to-transparent text-cyan-700 dark:text-cyan-300 font-semibold shadow-xs border border-cyan-500/30'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100/80 dark:hover:bg-slate-800/60'
                }`}
              >
                {isSelected && (
                  <span className="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-gradient-to-b from-cyan-400 to-indigo-500" />
                )}
                <div className="flex items-start gap-2.5 min-w-0 pr-1">
                  <Icon
                    className={`w-4 h-4 shrink-0 mt-0.5 transition-colors ${
                      isSelected
                        ? 'text-cyan-600 dark:text-cyan-400'
                        : 'text-slate-400 dark:text-slate-500 group-hover:text-slate-700 dark:group-hover:text-slate-300'
                    }`}
                  />
                  <div className="min-w-0">
                    <div className="text-xs font-semibold truncate leading-tight">{item.label}</div>
                    <div className="text-[10px] text-slate-400 dark:text-slate-500 truncate leading-normal mt-0.5 font-normal">
                      {item.description}
                    </div>
                  </div>
                </div>

                {item.badge !== undefined && (
                  <span className="relative flex items-center justify-center shrink-0">
                    <span className="px-2 py-0.5 text-[10px] font-bold rounded-full bg-amber-500/20 text-amber-600 dark:text-amber-400 border border-amber-500/30 font-mono">
                      {item.badge}
                    </span>
                  </span>
                )}
              </button>
            );
          })}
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

  return (
    <>
      {/* Desktop Persistent Sidebar */}
      <div className="hidden md:block h-screen">{sidebarContent}</div>

      {/* Mobile Drawer Overlay */}
      {isMobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/60 backdrop-blur-xs transition-opacity"
            onClick={onCloseMobile}
          />
          <div className="relative z-10 h-full">{sidebarContent}</div>
        </div>
      )}
    </>
  );
};

export default Sidebar;
