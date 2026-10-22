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
    LOW: {
      badge: 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 border-emerald-500/25',
      dot: 'bg-emerald-500',
      ping: false,
    },
    MEDIUM: {
      badge: 'bg-cyan-500/10 text-cyan-700 dark:text-cyan-400 border-cyan-500/25',
      dot: 'bg-cyan-500',
      ping: false,
    },
    HIGH: {
      badge: 'bg-amber-500/10 text-amber-700 dark:text-amber-400 border-amber-500/25',
      dot: 'bg-amber-500',
      ping: true,
    },
    CRITICAL: {
      badge: 'bg-rose-500/10 text-rose-700 dark:text-rose-400 border-rose-500/30',
      dot: 'bg-rose-500',
      ping: true,
    },
  };

  const current = styles[level || 'LOW'];

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold font-mono border ${current.badge} shadow-xs`}
    >
      <span className="relative flex h-1.5 w-1.5">
        {current.ping && (
          <span className={`animate-ping absolute inline-flex h-full w-full rounded-full ${current.dot} opacity-75`} />
        )}
        <span className={`relative inline-flex rounded-full h-1.5 w-1.5 ${current.dot}`} />
      </span>
      <span>{score !== undefined ? `Risk ${score.toFixed(1)}` : level}</span>
    </span>
  );
};
