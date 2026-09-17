import React from 'react';
import { LucideIcon } from 'lucide-react';

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  trend?: {
    value: string;
    isPositive: boolean;
  };
  color?: 'cyan' | 'emerald' | 'amber' | 'indigo' | 'rose';
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  color = 'cyan',
}) => {
  const colorMap = {
    cyan: 'from-cyan-500/10 to-blue-500/5 text-cyan-600 dark:text-cyan-400 border-cyan-500/20 shadow-cyan-500/5',
    emerald: 'from-emerald-500/10 to-teal-500/5 text-emerald-600 dark:text-emerald-400 border-emerald-500/20 shadow-emerald-500/5',
    amber: 'from-amber-500/10 to-orange-500/5 text-amber-600 dark:text-amber-400 border-amber-500/20 shadow-amber-500/5',
    indigo: 'from-indigo-500/10 to-purple-500/5 text-indigo-600 dark:text-indigo-400 border-indigo-500/20 shadow-indigo-500/5',
    rose: 'from-rose-500/10 to-red-500/5 text-rose-600 dark:text-rose-400 border-rose-500/20 shadow-rose-500/5',
  };

  return (
    <div className={`p-5 rounded-xl bg-gradient-to-br ${colorMap[color]} border glass-panel glass-panel-hover flex flex-col justify-between`}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">{title}</span>
        <div className="p-2 rounded-lg bg-slate-100 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700/50">
          <Icon className="w-4 h-4" />
        </div>
      </div>

      <div className="mt-4">
        <div className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">{value}</div>
        {subtitle && <div className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{subtitle}</div>}
      </div>

      {trend && (
        <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-800/60 flex items-center text-xs">
          <span
            className={`font-semibold ${
              trend.isPositive ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-600 dark:text-rose-400'
            }`}
          >
            {trend.value}
          </span>
          <span className="text-slate-500 dark:text-slate-400 ml-1.5">vs baseline</span>
        </div>
      )}
    </div>
  );
};
