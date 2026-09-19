import React from 'react';
import { RefreshCw, Sun, Moon, Sparkles } from 'lucide-react';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';

interface HeaderProps {
  onRefresh: () => void;
  isRefreshing: boolean;
  onOpenCommandPalette?: () => void;
  onOpenCopilot?: () => void;
  onOpenBulkOps?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  onRefresh,
  isRefreshing,
  onOpenCommandPalette,
  onOpenCopilot,
  onOpenBulkOps,
}) => {
  const { theme, toggleTheme } = useTheme();
  const { user, switchAccount, isBuyer, loading } = useAuth();

  const demoButtons = [
    { email: 'buyer@gmail.com', label: 'Buyer (Mobile OEM)', type: 'buyer' },
    { email: 'seller1@gmail.com', label: 'Seller 1 (RAM)', type: 'seller' },
    { email: 'seller2@gmail.com', label: 'Seller 2 (Display)', type: 'seller' },
    { email: 'seller3@gmail.com', label: 'Seller 3 (Camera)', type: 'seller' },
  ];

  return (
    <header className="h-16 bg-white/95 dark:bg-slate-900/95 border-b border-slate-200 dark:border-slate-800/80 px-6 flex items-center justify-between backdrop-blur-md sticky top-0 z-30 transition-colors duration-200">
      {/* Left: Simulation & Status Badges */}
      <div className="flex items-center gap-2">
        {/* Transparent Demo/Simulation Badge (Requirement 36 & 8) */}
        <div className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-[11px] font-bold text-amber-600 dark:text-amber-400">
          <span className="w-2 h-2 rounded-full bg-amber-500 animate-pulse" />
          <span>DEMO DATA / SIMULATION</span>
        </div>

        {/* Global Search / Command Palette Trigger */}
        {onOpenCommandPalette && (
          <button
            onClick={onOpenCommandPalette}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800/80 hover:bg-slate-200 dark:hover:bg-slate-700/80 border border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-400 text-xs transition shadow-sm"
          >
            <span>🔍</span>
            <span className="hidden xl:inline">Search everything...</span>
            <kbd className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-[10px] font-mono font-bold text-slate-600 dark:text-slate-300">
              Ctrl+K
            </kbd>
          </button>
        )}

        {/* AI Copilot Trigger */}
        {onOpenCopilot && (
          <button
            onClick={onOpenCopilot}
            className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-indigo-500/10 hover:bg-indigo-500/20 border border-indigo-500/30 text-indigo-600 dark:text-indigo-400 text-xs font-semibold transition shadow-sm"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI Copilot</span>
          </button>
        )}

        {/* Bulk Operations Trigger */}
        {onOpenBulkOps && (
          <button
            onClick={onOpenBulkOps}
            className="hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-100 dark:bg-slate-800/80 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 text-xs font-medium transition shadow-sm"
          >
            <span>⚡</span>
            <span>Bulk CSV & Reports</span>
          </button>
        )}
      </div>

      {/* Center: 1-Click Quick Demo Account Switcher (Requirement 8) */}
      <div className="hidden md:flex items-center gap-1 bg-slate-100 dark:bg-slate-800/90 p-1 rounded-xl border border-slate-200 dark:border-slate-700/60">
        <span className="text-[10px] font-mono uppercase text-slate-400 px-2 font-bold">Switch Demo:</span>
        {demoButtons.map((btn) => {
          const isActive = user?.email === btn.email;
          return (
            <button
              key={btn.email}
              onClick={() => switchAccount(btn.email)}
              disabled={loading}
              className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition-all cursor-pointer ${
                isActive
                  ? 'bg-white dark:bg-slate-700 text-slate-900 dark:text-white shadow-sm font-bold border border-slate-200 dark:border-slate-600'
                  : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
              }`}
            >
              {btn.label}
            </button>
          );
        })}
      </div>

      {/* Right: User / Org Profile & Controls */}
      <div className="flex items-center gap-3">
        {/* Light / Dark Mode Switcher */}
        <button
          onClick={toggleTheme}
          title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
          className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 transition-all shadow-sm cursor-pointer"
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
          className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-200 transition-all disabled:opacity-50 shadow-sm cursor-pointer"
          title="Synchronize Live State"
        >
          <RefreshCw className={`w-4 h-4 text-cyan-600 dark:text-cyan-400 ${isRefreshing ? 'animate-spin' : ''}`} />
        </button>

        {/* Authenticated Tenant Profile Pill */}
        <div className="flex items-center gap-2.5 pl-3 border-l border-slate-200 dark:border-slate-800">
          <div
            className={`w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold text-white shadow-sm ${
              isBuyer
                ? 'bg-gradient-to-tr from-cyan-600 to-indigo-600'
                : 'bg-gradient-to-tr from-purple-600 to-pink-600'
            }`}
          >
            {isBuyer ? 'BY' : 'SL'}
          </div>
          <div className="text-left text-xs hidden sm:block">
            <div className="text-slate-900 dark:text-slate-200 font-bold leading-none truncate max-w-[150px]">
              {user?.organization_name || 'Apex Mobile'}
            </div>
            <div className="text-[10px] text-slate-500 dark:text-slate-400 mt-0.5 capitalize">
              {user?.role?.replace('_', ' ') || 'Procurement Director'}
            </div>
          </div>
        </div>
      </div>
    </header>
  );
};
