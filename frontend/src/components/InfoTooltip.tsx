import React, { useState, useRef, useEffect } from 'react';
import { Info } from 'lucide-react';

export interface InfoTooltipProps {
  title?: string;
  description?: string;
  content?: string;
  calculation?: string;
  formula?: string;
  dataSource?: string;
  source?: string;
  provenance?: 'actual' | 'estimated' | 'synthetic' | 'simulated' | string;
  assumptions?: string;
  side?: 'top' | 'bottom' | 'left' | 'right';
  className?: string;
  iconClassName?: string;
}

export const InfoTooltip: React.FC<InfoTooltipProps> = ({
  title,
  description,
  content,
  calculation,
  formula,
  dataSource,
  source,
  provenance = 'actual',
  assumptions,
  side = 'top',
  className = '',
  iconClassName = '',
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  // Close on outside click
  useEffect(() => {
    const handleOutsideClick = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false);
      }
    };
    if (isOpen) {
      document.addEventListener('mousedown', handleOutsideClick);
    }
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, [isOpen]);

  const badgeMap: Record<string, { bg: string; label: string }> = {
    actual: { bg: 'bg-emerald-50 text-emerald-700 border-emerald-200', label: 'Verified Operational Data' },
    estimated: { bg: 'bg-cyan-50 text-cyan-700 border-cyan-200', label: 'Algorithmic Corridor Estimate' },
    synthetic: { bg: 'bg-amber-50 text-amber-700 border-amber-200', label: 'Synthetic Demo Baseline' },
    simulated: { bg: 'bg-purple-50 text-purple-700 border-purple-200', label: 'Scenario Simulation' },
  };

  const provenanceKey = typeof provenance === 'string' ? provenance.toLowerCase() : 'actual';
  const provenanceBadge = badgeMap[provenanceKey] || {
    bg: 'bg-slate-100 text-slate-700 border-slate-200',
    label: provenance || 'Operational',
  };

  // Tooltip positioning
  const positionClasses = {
    top: 'bottom-full left-1/2 -translate-x-1/2 mb-2',
    bottom: 'top-full left-1/2 -translate-x-1/2 mt-2',
    left: 'right-full top-1/2 -translate-y-1/2 mr-2',
    right: 'left-full top-1/2 -translate-y-1/2 ml-2',
  }[side];

  const descText = description || content || '';
  const calcText = calculation || formula;
  const sourceText = dataSource || source;

  return (
    <div
      ref={containerRef}
      className={`relative inline-flex items-center align-middle ${className}`}
      onMouseEnter={() => setIsOpen(true)}
      onMouseLeave={() => setIsOpen(false)}
    >
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        onFocus={() => setIsOpen(true)}
        onBlur={() => setIsOpen(false)}
        className="p-0.5 rounded-full text-slate-400 hover:text-slate-600 focus:outline-none focus:ring-2 focus:ring-cyan-500/40 transition-colors cursor-help inline-flex items-center justify-center"
        aria-label={title ? `Information about ${title}` : 'More information'}
      >
        <Info className={`w-3.5 h-3.5 ${iconClassName}`} />
      </button>

      {isOpen && (
        <div
          role="tooltip"
          className={`absolute ${positionClasses} z-50 w-72 p-3.5 bg-white text-slate-800 rounded-xl shadow-xl border border-slate-200/90 text-left text-xs pointer-events-none transition-all duration-150 animate-in fade-in zoom-in-95`}
          style={{ filter: 'drop-shadow(0 10px 15px rgba(0,0,0,0.08))' }}
        >
          {title && (
            <div className="font-semibold text-slate-900 text-[13px] tracking-tight mb-1 flex items-center justify-between">
              <span>{title}</span>
              <span className={`text-[9px] font-mono font-bold uppercase tracking-wider px-1.5 py-0.5 rounded border ${provenanceBadge.bg}`}>
                {provenanceBadge.label || provenance}
              </span>
            </div>
          )}

          {descText && (
            <p className="text-slate-600 text-[11.5px] leading-relaxed mb-2">
              {descText}
            </p>
          )}

          {calcText && (
            <div className="pt-2 border-t border-slate-100 text-[10.5px]">
              <span className="font-semibold text-slate-700">Formula: </span>
              <span className="font-mono text-slate-600">{calcText}</span>
            </div>
          )}

          {sourceText && (
            <div className="pt-1 text-[10.5px] text-slate-500">
              <span className="font-semibold text-slate-700">Source: </span>
              <span>{sourceText}</span>
            </div>
          )}

          {assumptions && (
            <div className="pt-1 text-[10px] text-slate-400 italic">
              Note: {assumptions}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
