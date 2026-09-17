import React, { useState } from 'react';
import { Dashboard } from './pages/Dashboard';
import { Suppliers } from './pages/Suppliers';
import { Recommendations } from './pages/Recommendations';
import { WhatIf } from './pages/WhatIf';
import { AuditTrail } from './pages/AuditTrail';
import { DataProvenanceBadge } from './components/DataProvenanceBadge';

export type NavigationTab = 'dashboard' | 'suppliers' | 'recommendations' | 'whatif' | 'audit';

export const App: React.FC = () => {
  const [activeTab, setActiveTab] = useState<NavigationTab>('dashboard');
  const [darkMode, setDarkMode] = useState<boolean>(true);

  return (
    <div className={darkMode ? 'dark' : ''}>
      <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 flex flex-col font-sans transition-colors duration-150">
        {/* Top Navbar */}
        <header className="sticky top-0 z-50 bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border-b border-slate-200 dark:border-slate-800">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
            {/* Brand Logo & Title */}
            <div className="flex items-center space-x-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-violet-500 flex items-center justify-center text-white font-black text-lg shadow-md shadow-indigo-500/20">
                R
              </div>
              <div>
                <div className="flex items-center space-x-2">
                  <span className="font-extrabold text-base tracking-tight bg-gradient-to-r from-slate-900 to-slate-700 dark:from-white dark:to-slate-300 bg-clip-text text-transparent">
                    RECONCILE
                  </span>
                  <span className="px-1.5 py-0.5 rounded text-[10px] font-mono font-bold bg-indigo-100 text-indigo-800 dark:bg-indigo-950 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                    v3.0
                  </span>
                </div>
                <div className="text-[10px] text-slate-400 font-medium">
                  Policy-Governed Procurement Engine
                </div>
              </div>
            </div>

            {/* Navigation Tabs */}
            <nav className="flex items-center space-x-1 bg-slate-100 dark:bg-slate-800/60 p-1 rounded-xl border border-slate-200 dark:border-slate-700/60 text-xs font-semibold">
              <button
                onClick={() => setActiveTab('dashboard')}
                className={`px-3.5 py-1.5 rounded-lg transition-all ${
                  activeTab === 'dashboard'
                    ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                }`}
              >
                📊 Dashboard
              </button>
              <button
                onClick={() => setActiveTab('recommendations')}
                className={`px-3.5 py-1.5 rounded-lg transition-all ${
                  activeTab === 'recommendations'
                    ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                }`}
              >
                ⚡ Recommendations
              </button>
              <button
                onClick={() => setActiveTab('suppliers')}
                className={`px-3.5 py-1.5 rounded-lg transition-all ${
                  activeTab === 'suppliers'
                    ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                }`}
              >
                🏭 Suppliers
              </button>
              <button
                onClick={() => setActiveTab('whatif')}
                className={`px-3.5 py-1.5 rounded-lg transition-all ${
                  activeTab === 'whatif'
                    ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                }`}
              >
                🧪 What-If
              </button>
              <button
                onClick={() => setActiveTab('audit')}
                className={`px-3.5 py-1.5 rounded-lg transition-all ${
                  activeTab === 'audit'
                    ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                }`}
              >
                📜 Audit Trail
              </button>
            </nav>

            {/* Right Controls */}
            <div className="flex items-center space-x-3">
              <DataProvenanceBadge provenance="real" size="sm" />
              <button
                onClick={() => setDarkMode(!darkMode)}
                className="p-2 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 text-sm transition-colors"
                title="Toggle Light/Dark Theme"
              >
                {darkMode ? '☀️' : '🌙'}
              </button>
            </div>
          </div>
        </header>

        {/* Main Content Viewport */}
        <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {activeTab === 'dashboard' && <Dashboard onNavigate={(t) => setActiveTab(t as NavigationTab)} />}
          {activeTab === 'recommendations' && <Recommendations />}
          {activeTab === 'suppliers' && <Suppliers />}
          {activeTab === 'whatif' && <WhatIf />}
          {activeTab === 'audit' && <AuditTrail />}
        </main>

        {/* Footer with Transparency Notes */}
        <footer className="border-t border-slate-200 dark:border-slate-800 py-4 bg-white dark:bg-slate-900/50 text-center text-xs text-slate-400">
          Reconcile Decision Layer • Single source of truth: PostgreSQL • OR-Tools Constrained Solver • Deterministic Governance
        </footer>
      </div>
    </div>
  );
};

export default App;
