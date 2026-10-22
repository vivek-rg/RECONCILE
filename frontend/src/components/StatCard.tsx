import React from 'react';
import { LucideIcon, TrendingUp, TrendingDown } from 'lucide-react';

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
    cyan: {
      border: 'border-cyan-500/20 dark:border-cyan-500/30',
      iconBg: 'bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border-cyan-500/20',
      glow: 'shadow-cyan-500/5',
      accentGlow: 'bg-cyan-500/10',
    },
    emerald: {
      border: 'border-emerald-500/20 dark:border-emerald-500/30',
      iconBg: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20',
      glow: 'shadow-emerald-500/5',
      accentGlow: 'bg-emerald-500/10',
    },
    amber: {
      border: 'border-amber-500/20 dark:border-amber-500/30',
      iconBg: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20',
      glow: 'shadow-amber-500/5',
      accentGlow: 'bg-amber-500/10',
    },
    indigo: {
      border: 'border-indigo-500/20 dark:border-indigo-500/30',
      iconBg: 'bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border-indigo-500/20',
      glow: 'shadow-indigo-500/5',
      accentGlow: 'bg-indigo-500/10',
    },
    rose: {
      border: 'border-rose-500/20 dark:border-rose-500/30',
      iconBg: 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20',
      glow: 'shadow-rose-500/5',
      accentGlow: 'bg-rose-500/10',
    },
  };

  const c = colorMap[color];

  return (
    <div
      className={`relative overflow-hidden p-5 rounded-xl border ${c.border} glass-panel glass-panel-hover flex flex-col justify-between group shadow-sm`}
    >
      {/* Ambient top light sheen */}
      <div className={`absolute top-0 right-0 -mr-8 -mt-8 w-24 h-24 rounded-full ${c.accentGlow} blur-2xl pointer-events-none group-hover:scale-125 transition-transform duration-300`} />

      <div className="flex items-center justify-between relative z-10">
        <span className="text-[11px] font-mono font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
          {title}
        </span>
        <div className={`p-2 rounded-lg border ${c.iconBg} shadow-xs`}>
          <Icon className="w-4 h-4" />
        </div>
      </div>

      <div className="mt-4 relative z-10">
        <div className="text-2xl sm:text-3xl font-extrabold tracking-tight tabular-nums text-slate-900 dark:text-white">
          {value}
        </div>
        {subtitle && (
          <div className="text-xs text-slate-500 dark:text-slate-400 mt-1 font-medium">
            {subtitle}
          </div>
        )}
      </div>

      {trend && (
        <div className="mt-3.5 pt-3 border-t border-slate-200/70 dark:border-slate-800/80 flex items-center justify-between text-xs relative z-10">
          <div
            className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-mono text-[11px] font-semibold ${
              trend.isPositive
                ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20'
                : 'bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20'
            }`}
          >
            {trend.isPositive ? (
              <TrendingUp className="w-3 h-3" />
            ) : (
              <TrendingDown className="w-3 h-3" />
            )}
            <span>{trend.value}</span>
          </div>
          <span className="text-[11px] text-slate-400 dark:text-slate-500">vs historical baseline</span>
        </div>
      )}
    </div>
  );
};
