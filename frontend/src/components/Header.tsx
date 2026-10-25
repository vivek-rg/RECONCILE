import React, { useState, useRef, useEffect } from 'react';
import {
  RefreshCw,
  Sun,
  Moon,
  Sparkles,
  ChevronDown,
  Check,
  Search,
  Zap,
  Activity,
  Menu,
} from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';

interface HeaderProps {
  onRefresh: () => void;
  isRefreshing: boolean;
  onOpenCommandPalette?: () => void;
  onOpenCopilot?: () => void;
  onOpenBulkOps?: () => void;
  onOpenMobileMenu?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  onRefresh,
  isRefreshing,
  onOpenCommandPalette,
  onOpenCopilot,
  onOpenBulkOps,
  onOpenMobileMenu,
}) => {
  const { theme, toggleTheme } = useTheme();
  const { user, switchAccount, isBuyer, loading } = useAuth();
  const [accountMenuOpen, setAccountMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  const demoAccounts = [
    { email: 'buyer@gmail.com', label: 'Apex Mobile Technologies', role: 'Buyer (OEM)', type: 'buyer' },
    { email: 'seller1@gmail.com', label: 'Micronix Semiconductor', role: 'Seller (RAM / Memory)', type: 'seller' },
    { email: 'seller2@gmail.com', label: 'Lumina Optronics', role: 'Seller (Display Modules)', type: 'seller' },
    { email: 'seller3@gmail.com', label: 'OptiCore Sensor Labs', role: 'Seller (Camera Sensors)', type: 'seller' },
  ];

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setAccountMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  return (
    <header className="h-16 bg-white/90 dark:bg-[#0b1120]/90 border-b border-slate-200/80 dark:border-slate-800/80 px-6 flex items-center justify-between backdrop-blur-md sticky top-0 z-30 transition-colors duration-200">
      {/* Left: Environment Indicator & Global Quick-Actions */}
      <div className="flex items-center gap-3">
        {onOpenMobileMenu && (
          <button
            onClick={onOpenMobileMenu}
            className="md:hidden p-2 rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-800 transition"
            aria-label="Open navigation menu"
          >
            <Menu className="w-4 h-4" />
          </button>
        )}

        {/* Enterprise Evaluation Environment Badge */}
        <div className="flex items-center gap-2 px-3 py-1 rounded-full bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-[11px] font-semibold text-slate-700 dark:text-slate-300 shadow-sm">
          <span className="relative flex h-2 w-2">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-cyan-500"></span>
          </span>
          <span className="font-mono uppercase text-[10px] tracking-wider text-cyan-600 dark:text-cyan-400 font-bold">
            Evaluation Cluster
          </span>
          <span className="hidden lg:inline text-slate-400 dark:text-slate-600 text-[10px]">• Isolated Tenancy</span>
        </div>

        {/* Global Search / Command Palette Trigger */}
        {onOpenCommandPalette && (
          <button
            onClick={onOpenCommandPalette}
            className="group flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-100/90 dark:bg-slate-900/90 hover:bg-slate-200/80 dark:hover:bg-slate-800/90 border border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 text-xs transition-all shadow-sm cursor-pointer"
            title="Open Command Palette (Ctrl+K)"
          >
            <Search className="w-3.5 h-3.5 text-slate-400 group-hover:text-cyan-500 transition-colors" />
            <span className="hidden md:inline text-slate-600 dark:text-slate-300">Quick search...</span>
            <kbd className="px-1.5 py-0.5 rounded bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-[10px] font-mono font-bold text-slate-600 dark:text-slate-300 shadow-xs">
              Ctrl+K
            </kbd>
          </button>
        )}

        {/* AI Copilot Trigger */}
        {onOpenCopilot && (
          <button
            onClick={onOpenCopilot}
            className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-gradient-to-r from-indigo-500/10 via-cyan-500/10 to-indigo-500/10 hover:from-indigo-500/20 hover:to-cyan-500/20 border border-indigo-500/30 text-indigo-600 dark:text-indigo-400 text-xs font-semibold transition-all shadow-sm cursor-pointer"
          >
            <Sparkles className="w-3.5 h-3.5 text-indigo-500 dark:text-indigo-400" />
            <span>AI Copilot</span>
          </button>
        )}

        {/* Bulk Operations Trigger */}
        {onOpenBulkOps && (
          <button
            onClick={onOpenBulkOps}
            className="hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-100/80 dark:bg-slate-900/80 hover:bg-slate-200/80 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-300 text-xs font-medium transition shadow-sm cursor-pointer"
          >
            <Zap className="w-3.5 h-3.5 text-amber-500" />
            <span>Bulk CSV & Reports</span>
          </button>
        )}
      </div>

      {/* Right: Controls & User Profile with Role Switcher Dropdown */}
      <div className="flex items-center gap-3">
        {/* Live Status indicator */}
        <div className="hidden xl:flex items-center gap-1.5 text-[11px] font-mono text-emerald-600 dark:text-emerald-400 font-medium px-2 py-1 rounded-md bg-emerald-500/10 border border-emerald-500/20">
          <Activity className="w-3.5 h-3.5" />
          <span>Live Sync</span>
        </div>

        {/* Light / Dark Mode Switcher */}
        <button
          onClick={toggleTheme}
          title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
          className="p-2 rounded-xl bg-slate-100 dark:bg-slate-900 hover:bg-slate-200 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-200 transition-all shadow-sm cursor-pointer"
        >
          {theme === 'dark' ? (
            <Sun className="w-4 h-4 text-amber-400" />
          ) : (
            <Moon className="w-4 h-4 text-indigo-600" />
          )}
        </button>

        {/* Refresh / State Sync */}
        <button
          onClick={onRefresh}
          disabled={isRefreshing}
          className="p-2 rounded-xl bg-slate-100 dark:bg-slate-900 hover:bg-slate-200 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-200 transition-all disabled:opacity-50 shadow-sm cursor-pointer"
          title="Synchronize Live Enterprise State"
        >
          <RefreshCw className={`w-4 h-4 text-cyan-600 dark:text-cyan-400 ${isRefreshing ? 'animate-spin' : ''}`} />
        </button>

        {/* Authenticated Tenant Profile with Switcher Dropdown */}
        <div className="relative" ref={menuRef}>
          <button
            onClick={() => setAccountMenuOpen(!accountMenuOpen)}
            className="flex items-center gap-2.5 pl-2.5 pr-2 py-1 rounded-xl bg-slate-100/60 dark:bg-slate-900/60 border border-slate-200/90 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800/80 transition-all cursor-pointer shadow-sm"
          >
            <div
              className={`w-7 h-7 rounded-lg flex items-center justify-center text-xs font-bold text-white shadow-sm shrink-0 ${
                isBuyer
                  ? 'bg-gradient-to-tr from-cyan-600 to-indigo-600'
                  : 'bg-gradient-to-tr from-purple-600 to-pink-600'
              }`}
            >
              {isBuyer ? 'BY' : 'SL'}
            </div>
            <div className="text-left text-xs hidden sm:block">
              <div className="text-slate-900 dark:text-slate-200 font-bold leading-none truncate max-w-[140px]">
                {user?.organization_name || (isBuyer ? 'Apex Mobile' : 'Supplier')}
              </div>
              <div className="text-[10px] text-slate-500 dark:text-slate-400 mt-0.5 capitalize font-medium">
                {user?.role?.replace('_', ' ') || 'Procurement Director'}
              </div>
            </div>
            <ChevronDown className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 ${accountMenuOpen ? 'rotate-180' : ''}`} />
          </button>

          {/* Account & Role Switcher Popup */}
          {accountMenuOpen && (
            <div className="absolute right-0 mt-2 w-76 rounded-2xl bg-white dark:bg-[#0d1424] border border-slate-200/90 dark:border-slate-800 shadow-2xl p-2.5 z-50 animate-in fade-in slide-in-from-top-2 duration-150">
              <div className="px-3 py-2 border-b border-slate-100 dark:border-slate-800/80 mb-2">
                <div className="text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400">
                  Current Enterprise Tenant
                </div>
                <div className="font-bold text-sm text-slate-900 dark:text-white truncate mt-0.5">
                  {user?.organization_name}
                </div>
                <div className="text-xs text-slate-500 capitalize">{user?.email}</div>
              </div>

              <div className="px-3 py-1 text-[10px] font-mono font-bold uppercase tracking-wider text-slate-400 mb-1">
                Switch Tenant Workspace
              </div>

              <div className="space-y-1">
                {demoAccounts.map((account) => {
                  const isActive = user?.email === account.email;
                  return (
                    <button
                      key={account.email}
                      onClick={() => {
                        switchAccount(account.email);
                        setAccountMenuOpen(false);
                      }}
                      disabled={loading || isActive}
                      className={`w-full flex items-center justify-between p-2 rounded-xl text-xs transition cursor-pointer text-left ${
                        isActive
                          ? 'bg-cyan-500/10 border border-cyan-500/30 text-cyan-700 dark:text-cyan-300 font-semibold shadow-xs'
                          : 'hover:bg-slate-100 dark:hover:bg-slate-800/60 text-slate-700 dark:text-slate-300'
                      }`}
                    >
                      <div className="flex items-center gap-2.5 truncate">
                        <div
                          className={`w-6 h-6 rounded-md flex items-center justify-center text-[10px] font-bold text-white shrink-0 ${
                            account.type === 'buyer'
                              ? 'bg-gradient-to-tr from-cyan-600 to-indigo-600'
                              : 'bg-gradient-to-tr from-purple-600 to-pink-600'
                          }`}
                        >
                          {account.type === 'buyer' ? 'BY' : 'SL'}
                        </div>
                        <div className="truncate">
                          <div className="font-medium truncate">{account.label}</div>
                          <div className="text-[10px] text-slate-400">{account.role}</div>
                        </div>
                      </div>
                      {isActive && <Check className="w-4 h-4 text-cyan-600 dark:text-cyan-400 shrink-0" />}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
