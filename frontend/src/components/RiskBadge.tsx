import React from 'react';

interface RiskBadgeProps {
  score?: number;
  severity?: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
}

export const RiskBadge: React.FC<RiskBadgeProps> = ({ score, severity }) => {
  let level = severity;
  if (score !== undefined) {
    if (score >= 70) level = 'CRITICAL';
    else if (score >= 45) level = 'HIGH';
    else if (score >= 20) level = 'MEDIUM';
    else level = 'LOW';
  }

  const styles = {
    LOW: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
    MEDIUM: 'bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 border-cyan-500/30',
    HIGH: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
    CRITICAL: 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border-rose-500/30 animate-pulse',
  };

  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold font-mono border ${
        styles[level || 'LOW']
      }`}
    >
      {score !== undefined ? `Risk: ${score.toFixed(1)}` : level}
    </span>
  );
};
