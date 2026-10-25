import React, { useState, useEffect } from 'react';
import {
  Home,
  Cpu,
  MessageSquareCode,
  FileText,
  Users,
  Package,
  BarChart3,
  ShieldAlert,
  IndianRupee,
  Building2,
  Building,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../api/client';

export type TabType =
  | 'dashboard'
  | 'sourcing'
  | 'negotiation'
  | 'purchase-orders'
  | 'suppliers'
  | 'inventory-planning'
  | 'reports'
  | 'risk-disruptions'
  | 'finance-reconciliation'
  | 'company-policies'
  // Sub-tab aliases for deep links
  | 'components'
  | 'rfqs'
  | 'scorecards'
  | 'negotiations'
  | 'agent-activity'
  | 'recommendations'
  | 'simulator'
  | 'risk-graph'
  | 'decision-ledger'
  | 'reconciliation'
  | 'reports-hub'
  | 'control-center'
  | 'buyer-profile'
  | 'governance'
  | 'ai-governance'
  | 'contracts-orders'
  | 'operations'
  | 'audit'
  | 'data-quality'
  | 'executions'
  | 'seller-workspace';

interface NavItem {
  id: TabType;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface SidebarProps {
  activeTab: TabType;
  setActiveTab: (tab: TabType) => void;
  pendingCount?: number;
  activeRfqCount?: number;
  activeNegCount?: number;
  isMobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  setActiveTab,
  isMobileOpen = false,
  onCloseMobile,
}) => {
  const { user } = useAuth();
  const [buyerCity, setBuyerCity] = useState('Bengaluru, Karnataka');

  useEffect(() => {
    api.getBuyerProfile()
      .then((res) => {
        if (res?.registered_office) {
          setBuyerCity(`${res.registered_office.city || 'Bengaluru'}, ${res.registered_office.state || 'Karnataka'}`);
        }
      })
      .catch(() => {});
  }, []);

  // Determine which of the 10 core navigation items is active
  const getActiveNavId = (): TabType => {
    if (activeTab === 'dashboard') return 'dashboard';
    if (['sourcing', 'components', 'rfqs', 'scorecards'].includes(activeTab)) return 'sourcing';
    if (['negotiation', 'negotiations', 'agent-activity'].includes(activeTab)) return 'negotiation';
    if (['purchase-orders', 'contracts-orders'].includes(activeTab)) return 'purchase-orders';
    if (activeTab === 'suppliers') return 'suppliers';
    if (['inventory-planning', 'operations', 'executions'].includes(activeTab)) return 'inventory-planning';
    if (['reports', 'reports-hub', 'recommendations', 'simulator', 'decision-ledger'].includes(activeTab)) return 'reports';
    if (['risk-disruptions', 'risk-graph'].includes(activeTab)) return 'risk-disruptions';
    if (['finance-reconciliation', 'reconciliation'].includes(activeTab)) return 'finance-reconciliation';
    if (['company-policies', 'control-center', 'buyer-profile', 'governance', 'ai-governance', 'audit', 'data-quality'].includes(activeTab)) return 'company-policies';
    return 'dashboard';
  };

  const activeNavId = getActiveNavId();

  // Exactly 10 navigation entries matching reference screenshot in exact order
  const navItems: NavItem[] = [
    { id: 'dashboard', label: 'Dashboard', icon: Home },
    { id: 'sourcing', label: 'Component Sourcing', icon: Cpu },
    { id: 'negotiation', label: 'AI Negotiation', icon: MessageSquareCode },
    { id: 'purchase-orders', label: 'Purchase Orders', icon: FileText },
    { id: 'suppliers', label: 'Suppliers', icon: Users },
    { id: 'inventory-planning', label: 'Inventory & Planning', icon: Package },
    { id: 'reports', label: 'Intelligence Reports', icon: BarChart3 },
    { id: 'risk-disruptions', label: 'Risk & Disruptions', icon: ShieldAlert },
    { id: 'finance-reconciliation', label: 'Finance & Reconciliation', icon: IndianRupee },
    { id: 'company-policies', label: 'Company & Policies', icon: Building2 },
  ];

  const handleNavClick = (id: TabType) => {
    setActiveTab(id);
    if (onCloseMobile) onCloseMobile();
  };

  const sidebarContent = (
    <aside className="w-64 h-full bg-white border-r border-slate-100 flex flex-col justify-between shrink-0 select-none">
      <div className="flex-1 flex flex-col min-h-0">
        {/* Brand Header with 3D Isometric Cube */}
        <div className="p-5 pb-4 flex items-center justify-between border-b border-slate-50">
          <div className="flex items-center gap-3">
            {/* 3D Isometric Blue Cube Logo */}
            <div className="w-8 h-8 shrink-0 flex items-center justify-center">
              <svg className="w-8 h-8" viewBox="0 0 32 32" fill="none">
                <path d="M16 2L2 9.5L16 17L30 9.5L16 2Z" fill="#2563EB" />
                <path d="M2 9.5V22.5L16 30V17L2 9.5Z" fill="#1D4ED8" />
                <path d="M30 9.5V22.5L16 30V17L30 9.5Z" fill="#3B82F6" />
              </svg>
            </div>
            <div>
              <div className="font-extrabold text-base tracking-tight text-slate-900 leading-none">
                RECONCILE
              </div>
              <div className="text-[11px] font-medium text-slate-500 mt-1 leading-none">
                Procurement ERP
              </div>
            </div>
          </div>

          {onCloseMobile && (
            <button
              onClick={onCloseMobile}
              className="md:hidden p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100"
              aria-label="Close menu"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* 10 Navigation Items */}
        <nav className="p-3 pt-4 space-y-1 overflow-y-auto flex-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isSelected = activeNavId === item.id;

            return (
              <button
                key={item.id}
                onClick={() => handleNavClick(item.id)}
                className={`w-full group relative flex items-center gap-3 px-3 py-2.5 rounded-xl text-left transition-all duration-150 cursor-pointer ${
                  isSelected
                    ? 'bg-blue-50/90 text-blue-600 font-semibold'
                    : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
                }`}
              >
                {isSelected && (
                  <span className="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-blue-600" />
                )}
                <Icon
                  className={`w-4 h-4 shrink-0 transition-colors ${
                    isSelected ? 'text-blue-600' : 'text-slate-500 group-hover:text-slate-700'
                  }`}
                />
                <span className="text-xs truncate">{item.label}</span>
              </button>
            );
          })}
        </nav>
      </div>

      {/* Bottom Organization Card */}
      <div className="p-4 border-t border-slate-100 bg-white">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 shrink-0">
            <Building className="w-4 h-4" />
          </div>
          <div className="min-w-0 flex-1">
            <div className="font-bold text-xs text-slate-900 truncate leading-snug">
              {user?.organization_name || 'Apex Mobile Technologies'}
            </div>
            <div className="text-[10.5px] text-slate-500 leading-snug">
              Buyer Organization
            </div>
            <div className="text-[10px] text-slate-400 leading-snug truncate">
              {buyerCity}
            </div>
          </div>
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
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs transition-opacity"
            onClick={onCloseMobile}
          />
          <div className="relative z-10 h-full">{sidebarContent}</div>
        </div>
      )}
    </>
  );
};

export default Sidebar;
