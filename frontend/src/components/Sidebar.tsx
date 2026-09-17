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
} from 'lucide-react';

export type TabType =
  | 'dashboard'
  | 'simulator'
  | 'recommendations'
  | 'governance'
  | 'executions'
  | 'audit'
  | 'suppliers';

interface SidebarProps {
  activeTab: TabType;
  setActiveTab: (tab: TabType) => void;
  pendingCount: number;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab, pendingCount }) => {
  const navItems = [
    { id: 'dashboard' as TabType, label: 'Executive Dashboard', icon: LayoutDashboard },
    { id: 'simulator' as TabType, label: 'Scenario Simulator', icon: Cpu },
    { id: 'recommendations' as TabType, label: 'AI Recommendations', icon: Sparkles },
    {
      id: 'governance' as TabType,
      label: 'Policy & Approvals',
      icon: ShieldCheck,
      badge: pendingCount > 0 ? pendingCount : undefined,
    },
    { id: 'executions' as TabType, label: 'Simulated Execution', icon: Zap },
    { id: 'audit' as TabType, label: 'Audit & Outcomes', icon: History },
    { id: 'suppliers' as TabType, label: 'Supplier 360°', icon: Building2 },
  ];

  return (
    <aside className="w-64 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 flex flex-col justify-between shrink-0 select-none transition-colors duration-200">
      <div>
        {/* Brand Logo */}
        <div className="p-6 border-b border-slate-200 dark:border-slate-800/80 flex items-center gap-3">
          <div className="w-9 h-9 rounded-lg bg-gradient-to-tr from-cyan-500 to-indigo-600 flex items-center justify-center shadow-lg shadow-cyan-500/20">
            <Boxes className="w-5 h-5 text-white" />
          </div>
          <div>
            <div className="font-bold text-lg tracking-wider bg-gradient-to-r from-slate-900 via-slate-700 to-cyan-600 dark:from-white dark:via-slate-200 dark:to-cyan-400 bg-clip-text text-transparent">
              RECONCILE
            </div>
            <div className="text-[10px] uppercase font-mono tracking-widest text-cyan-600 dark:text-cyan-400 font-bold">
              Autonomous Intel
            </div>
          </div>
        </div>

        {/* Navigation */}
        <nav className="p-4 space-y-1.5">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-lg text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-cyan-500/10 dark:bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30 shadow-sm shadow-cyan-500/5 font-semibold'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/60'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-cyan-600 dark:text-cyan-400' : 'text-slate-500 dark:text-slate-400'}`} />
                  <span>{item.label}</span>
                </div>
                {item.badge !== undefined && (
                  <span className="px-2 py-0.5 text-xs font-semibold rounded-full bg-amber-500/15 dark:bg-amber-500/20 text-amber-600 dark:text-amber-400 border border-amber-500/30">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Engine Status Footer */}
      <div className="p-4 border-t border-slate-200 dark:border-slate-800/80 bg-slate-50 dark:bg-slate-950/40">
        <div className="flex items-center gap-2.5">
          <span className="relative flex h-2.5 w-2.5">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
          </span>
          <div className="text-xs font-mono text-slate-700 dark:text-slate-300">
            <span className="text-emerald-600 dark:text-emerald-400 font-semibold">OR-Tools MILP</span> Online
          </div>
        </div>
        <div className="mt-1 text-[11px] text-slate-500">
          65% Cap • Deterministic Grounding
        </div>
      </div>
    </aside>
  );
};
