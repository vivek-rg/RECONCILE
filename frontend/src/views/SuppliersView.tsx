import React, { useState } from 'react';
import {
  CheckCircle2,
  MapPin,
} from 'lucide-react';
import { Supplier } from '../types';
import { RiskBadge } from '../components/RiskBadge';

interface SuppliersViewProps {
  suppliers: Supplier[];
}

export const SuppliersView: React.FC<SuppliersViewProps> = ({ suppliers }) => {
  const [selectedTier, setSelectedTier] = useState<string>('ALL');
  const [selectedRegion, setSelectedRegion] = useState<string>('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  const filtered = suppliers.filter((s) => {
    if (selectedTier !== 'ALL' && s.tier !== selectedTier) return false;
    if (selectedRegion !== 'ALL' && s.region !== selectedRegion) return false;
    if (
      searchQuery &&
      !s.name.toLowerCase().includes(searchQuery.toLowerCase()) &&
      !s.code.toLowerCase().includes(searchQuery.toLowerCase()) &&
      !s.country.toLowerCase().includes(searchQuery.toLowerCase())
    ) {
      return false;
    }
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">Supplier 360° Intelligence & Network Knowledge Base</h1>
          <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">
            22 multi-tier global suppliers with 360° risk, reliability, capacity, and lead-time profiles.
          </p>
        </div>

        {/* Filters */}
        <div className="flex items-center gap-2 flex-wrap">
          <input
            type="text"
            placeholder="Search suppliers, SKUs, countries..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 text-xs text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-cyan-500 w-48 shadow-sm"
          />

          <select
            value={selectedTier}
            onChange={(e) => setSelectedTier(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 text-xs text-slate-700 dark:text-slate-300 focus:outline-none shadow-sm"
          >
            <option value="ALL">All Tiers</option>
            <option value="STRATEGIC">Strategic</option>
            <option value="PREFERRED">Preferred</option>
            <option value="STANDARD">Standard</option>
            <option value="BACKUP">Backup</option>
          </select>

          <select
            value={selectedRegion}
            onChange={(e) => setSelectedRegion(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-800 text-xs text-slate-700 dark:text-slate-300 focus:outline-none shadow-sm"
          >
            <option value="ALL">All Regions</option>
            <option value="APAC">APAC</option>
            <option value="EMEA">EMEA</option>
            <option value="NA">North America</option>
          </select>
        </div>
      </div>

      {/* Suppliers Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map((s) => {
          const prof = s.profile;
          return (
            <div
              key={s.id}
              className="p-5 rounded-xl bg-white dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 glass-panel glass-panel-hover flex flex-col justify-between space-y-4 shadow-sm"
            >
              <div>
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono px-2 py-0.5 rounded font-bold bg-slate-100 dark:bg-slate-800 text-cyan-700 dark:text-cyan-400 border border-slate-200 dark:border-slate-700">
                    {s.code}
                  </span>
                  <RiskBadge score={prof?.overall_risk_score} />
                </div>

                <h3 className="text-sm font-bold text-slate-900 dark:text-white mt-2.5 line-clamp-1">{s.name}</h3>

                <div className="flex items-center gap-3 text-xs text-slate-500 dark:text-slate-400 mt-1">
                  <span className="flex items-center gap-1">
                    <MapPin className="w-3 h-3 text-slate-400" />
                    {s.country} ({s.region})
                  </span>
                  <span>•</span>
                  <span className="text-indigo-600 dark:text-indigo-400 font-medium">{s.tier}</span>
                </div>

                {/* Score Indicators Grid */}
                <div className="grid grid-cols-3 gap-2 mt-3.5 pt-3 border-t border-slate-100 dark:border-slate-800/80 text-[11px] font-mono">
                  <div className="bg-slate-50 dark:bg-slate-950/60 p-2 rounded border border-slate-200 dark:border-slate-800">
                    <div className="text-[9px] text-slate-500 uppercase">Reliability</div>
                    <div className="text-xs font-bold text-emerald-600 dark:text-emerald-400 mt-0.5">
                      {prof?.operational_reliability || 95}%
                    </div>
                  </div>
                  <div className="bg-slate-50 dark:bg-slate-950/60 p-2 rounded border border-slate-200 dark:border-slate-800">
                    <div className="text-[9px] text-slate-500 uppercase">Lead Time</div>
                    <div className="text-xs font-bold text-cyan-600 dark:text-cyan-400 mt-0.5">
                      {prof?.average_lead_time_days || 14}d
                    </div>
                  </div>
                  <div className="bg-slate-50 dark:bg-slate-950/60 p-2 rounded border border-slate-200 dark:border-slate-800">
                    <div className="text-[9px] text-slate-500 uppercase">ESG Score</div>
                    <div className="text-xs font-bold text-indigo-600 dark:text-indigo-300 mt-0.5">
                      {prof?.esg_score || 85}
                    </div>
                  </div>
                </div>
              </div>

              {/* Monthly Capacity & Single Source Capability */}
              <div className="pt-3 border-t border-slate-100 dark:border-slate-800/80 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
                <span className="font-mono">
                  Cap: <span className="text-slate-900 dark:text-white font-semibold">{((prof?.available_monthly_capacity_units || 0) / 1000).toFixed(0)}k</span> / {((prof?.max_monthly_capacity_units || 0) / 1000).toFixed(0)}k mo
                </span>
                {prof?.is_single_source_capable ? (
                  <span className="flex items-center gap-1 text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Single-Source Capable
                  </span>
                ) : (
                  <span className="text-[11px] text-slate-400">Multi-source only</span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
