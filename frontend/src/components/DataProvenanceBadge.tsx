import React from 'react';

interface DataProvenanceBadgeProps {
  provenance: string;
  size?: 'sm' | 'md';
}

export const DataProvenanceBadge: React.FC<DataProvenanceBadgeProps> = ({
  provenance,
  size = 'sm',
}) => {
  const normalized = (provenance || 'synthetic').toLowerCase();

  let label = 'SYNTHETIC';
  let badgeClasses = 'bg-amber-100 text-amber-800 border-amber-300 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800';

  if (normalized.includes('real_pilot') || normalized === 'real') {
    label = 'REAL';
    badgeClasses = 'bg-emerald-100 text-emerald-800 border-emerald-300 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800';
  } else if (normalized.includes('real_directory')) {
    label = 'DIRECTORY';
    badgeClasses = 'bg-blue-100 text-blue-800 border-blue-300 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800';
  } else if (normalized.includes('simulated')) {
    label = 'SIMULATED';
    badgeClasses = 'bg-purple-100 text-purple-800 border-purple-300 dark:bg-purple-950/60 dark:text-purple-300 dark:border-purple-800';
  }

  const sizeClasses = size === 'sm' ? 'text-[10px] px-1.5 py-0.5' : 'text-xs px-2 py-1';

  return (
    <span
      className={`inline-flex items-center font-mono font-semibold uppercase tracking-wider rounded border ${badgeClasses} ${sizeClasses}`}
      title={`Data Provenance: ${provenance}`}
    >
      <span className="w-1.5 h-1.5 rounded-full bg-current mr-1 opacity-70 animate-pulse" />
      {label}
    </span>
  );
};

export default DataProvenanceBadge;
