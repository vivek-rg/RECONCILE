import React from 'react';
import { Supplier, DisruptionEvent } from '../lib/api';
import { DataProvenanceBadge } from './DataProvenanceBadge';

interface RiskHeatmapProps {
  suppliers: Supplier[];
  events: DisruptionEvent[];
  onSelectSupplier?: (supplier: Supplier) => void;
}

export const RiskHeatmap: React.FC<RiskHeatmapProps> = ({
  suppliers,
  events: _events,
  onSelectSupplier,
}) => {
  // Cluster suppliers by region/state
  const regions: Record<string, Supplier[]> = {};
  suppliers.forEach((s) => {
    const state = s.location.split(',')[1]?.trim() || 'Other';
    regions[state] = regions[state] || [];
    regions[state].push(s);
  });

  return (
    <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-sm p-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">
            Regional Concentration & Exposure Map
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Geographic supplier clusters and active disruption radius zones
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <span className="flex items-center text-xs text-slate-500 font-medium">
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 mr-1.5" /> Normal
          </span>
          <span className="flex items-center text-xs text-slate-500 font-medium">
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500 mr-1.5" /> High Concentration
          </span>
          <span className="flex items-center text-xs text-slate-500 font-medium">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500 mr-1.5" /> Disruption Zone
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {Object.entries(regions).map(([regionName, suppList]) => {
          const hasDisrupted = suppList.some((s) => s.location.includes('Houston') || s.location.includes('TX'));
          const totalCap = suppList.reduce((acc, s) => acc + s.capacity, 0);

          let borderClass = 'border-slate-200 dark:border-slate-800';
          let badgeColor = 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300';
          if (hasDisrupted) {
            borderClass = 'border-rose-300 dark:border-rose-800 bg-rose-50/20 dark:bg-rose-950/10';
            badgeColor = 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300';
          } else if (suppList.length >= 5) {
            badgeColor = 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300';
          }

          return (
            <div
              key={regionName}
              className={`p-4 rounded-xl border ${borderClass} bg-slate-50/50 dark:bg-slate-800/30 flex flex-col justify-between`}
            >
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-bold text-slate-900 dark:text-slate-100">
                    {regionName} Region
                  </span>
                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${badgeColor}`}>
                    {suppList.length} Supplier{suppList.length > 1 ? 's' : ''}
                  </span>
                </div>
                <div className="text-xs text-slate-500 dark:text-slate-400 mb-3 font-mono">
                  Monthly Capacity: {totalCap.toLocaleString()} units
                </div>

                <div className="space-y-1.5 max-h-36 overflow-y-auto pr-1">
                  {suppList.map((s) => (
                    <button
                      key={s.id}
                      onClick={() => onSelectSupplier && onSelectSupplier(s)}
                      className="w-full text-left p-1.5 rounded hover:bg-white dark:hover:bg-slate-800 border border-transparent hover:border-slate-200 dark:hover:border-slate-700 transition-colors flex items-center justify-between text-xs"
                    >
                      <span className="truncate text-slate-700 dark:text-slate-300 max-w-[140px]">
                        {s.name}
                      </span>
                      <DataProvenanceBadge provenance={s.data_provenance} size="sm" />
                    </button>
                  ))}
                </div>
              </div>

              {hasDisrupted && (
                <div className="mt-3 pt-2 border-t border-rose-200 dark:border-rose-900/50 text-[10px] text-rose-600 dark:text-rose-400 font-semibold flex items-center space-x-1">
                  <span>⚠️</span>
                  <span>Active Weather Disruption Zone</span>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default RiskHeatmap;
