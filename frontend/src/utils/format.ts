/**
 * RECONCILE — Centralized Formatting Utilities
 * 
 * All business-value formatting must go through these functions.
 * No component should implement its own currency/percentage/number conversion.
 * 
 * Conventions:
 *   - Currency: INR (₹) is the canonical business currency.
 *   - Percentages: Stored as 0–1 ratios internally, converted to % at display boundary.
 *   - Scores: Displayed as X / 100 (not as percentages).
 *   - Numbers: Indian numbering system (lakhs/crores).
 *   - Dates: DD MMM YYYY format.
 */

// ─── Currency ────────────────────────────────────────────────────────────────

/**
 * Format a monetary amount in INR.
 * @param amount  The numeric value in INR.
 * @param compact If true, use compact notation (₹1.25L, ₹1.25Cr).
 */
export function formatCurrency(amount: number | null | undefined, compact = false): string {
  if (amount == null || isNaN(amount)) return '—';
  if (compact) {
    const abs = Math.abs(amount);
    const sign = amount < 0 ? '-' : '';
    if (abs >= 1_00_00_000) {
      return `${sign}₹${(amount / 1_00_00_000).toFixed(2)}Cr`;
    }
    if (abs >= 1_00_000) {
      return `${sign}₹${(amount / 1_00_000).toFixed(2)}L`;
    }
    if (abs >= 1_000) {
      return `${sign}₹${formatIndianNumber(Math.round(amount))}`;
    }
    return `${sign}₹${amount.toFixed(2)}`;
  }
  return `₹${formatIndianNumber(amount, 2)}`;
}

/**
 * Format a monetary amount in compact form suitable for KPI cards.
 * ₹820 → ₹820, ₹82000 → ₹82,000, ₹8200000 → ₹82.00L, ₹820000000 → ₹82.00Cr
 */
export function formatCurrencyCompact(amount: number | null | undefined): string {
  return formatCurrency(amount, true);
}

// ─── Percentages ─────────────────────────────────────────────────────────────

/**
 * Format a 0–1 ratio as a percentage string.
 * @param ratio  A value between 0 and 1 (e.g., 0.97).
 * @param decimals Number of decimal places (default: 0).
 * @returns "97%" or "—" if invalid.
 */
export function formatPercentage(ratio: number | null | undefined, decimals = 0): string {
  if (ratio == null || isNaN(ratio)) return '—';
  return `${(ratio * 100).toFixed(decimals)}%`;
}

/**
 * Format a value that is ALREADY a percentage (stored as 0–100).
 * Use this for fields like quality_rating, financial_stability_score, otif_rate_percent.
 * @param value  A value between 0 and 100.
 * @param decimals Number of decimal places (default: 1).
 */
export function formatPercentageValue(value: number | null | undefined, decimals = 1): string {
  if (value == null || isNaN(value)) return '—';
  return `${value.toFixed(decimals)}%`;
}

// ─── Scores ──────────────────────────────────────────────────────────────────

/**
 * Format a score out of a maximum (e.g., 72.5 / 100).
 * @param value The score value.
 * @param max   The maximum value (default: 100).
 * @param decimals Number of decimal places (default: 1).
 */
export function formatScore(value: number | null | undefined, max = 100, decimals = 1): string {
  if (value == null || isNaN(value)) return '—';
  return `${value.toFixed(decimals)} / ${max}`;
}

// ─── Numbers ─────────────────────────────────────────────────────────────────

/**
 * Format a number using Indian numbering system.
 * 1000 → 1,000
 * 100000 → 1,00,000
 * 10000000 → 1,00,00,000
 */
export function formatIndianNumber(value: number, decimals?: number): string {
  if (value == null || isNaN(value)) return '—';
  
  const fixed = decimals != null ? value.toFixed(decimals) : String(value);
  const [intPart, decPart] = fixed.split('.');
  
  // Indian numbering: last 3 digits, then groups of 2
  const absInt = intPart.replace('-', '');
  const sign = value < 0 ? '-' : '';
  
  if (absInt.length <= 3) {
    return decPart ? `${sign}${absInt}.${decPart}` : `${sign}${absInt}`;
  }
  
  const last3 = absInt.slice(-3);
  const remaining = absInt.slice(0, -3);
  const formatted = remaining.replace(/\B(?=(\d{2})+(?!\d))/g, ',') + ',' + last3;
  
  return decPart ? `${sign}${formatted}.${decPart}` : `${sign}${formatted}`;
}

/**
 * Format a large number in compact form.
 * 220000 → "220K", 1500000 → "15L"
 */
export function formatNumberCompact(value: number | null | undefined): string {
  if (value == null || isNaN(value)) return '—';
  const abs = Math.abs(value);
  const sign = value < 0 ? '-' : '';
  if (abs >= 1_00_00_000) return `${sign}${(value / 1_00_00_000).toFixed(1)}Cr`;
  if (abs >= 1_00_000) return `${sign}${(value / 1_00_000).toFixed(1)}L`;
  if (abs >= 1_000) return `${sign}${(value / 1_000).toFixed(0)}K`;
  return `${sign}${value}`;
}

// ─── Capacity ────────────────────────────────────────────────────────────────

/**
 * Format capacity with units.
 * @param value Monthly capacity in units.
 */
export function formatCapacity(value: number | null | undefined): string {
  if (value == null || isNaN(value)) return '—';
  return `${formatNumberCompact(value)} units/mo`;
}

// ─── Dates ───────────────────────────────────────────────────────────────────

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/**
 * Format a date string as "DD MMM YYYY".
 * @param dateStr ISO date string or Date object.
 */
export function formatDate(dateStr: string | Date | null | undefined): string {
  if (!dateStr) return '—';
  const d = typeof dateStr === 'string' ? new Date(dateStr) : dateStr;
  if (isNaN(d.getTime())) return '—';
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`;
}

/**
 * Format a date string as "DD MMM YYYY, HH:MM".
 */
export function formatDateTime(dateStr: string | Date | null | undefined): string {
  if (!dateStr) return '—';
  const d = typeof dateStr === 'string' ? new Date(dateStr) : dateStr;
  if (isNaN(d.getTime())) return '—';
  const hours = String(d.getHours()).padStart(2, '0');
  const mins = String(d.getMinutes()).padStart(2, '0');
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}, ${hours}:${mins}`;
}

// ─── Utility ─────────────────────────────────────────────────────────────────

/**
 * Safely display a value or "—" if null/undefined.
 */
export function displayValue(value: any, suffix = ''): string {
  if (value == null || (typeof value === 'number' && isNaN(value))) return '—';
  return `${value}${suffix}`;
}

/**
 * Clamp a percentage value to valid range and warn if outside bounds.
 * Returns the clamped value and a flag indicating if it was out of range.
 */
export function validatePercentage(value: number, fieldName?: string): { value: number; outOfRange: boolean } {
  if (value < 0 || value > 100) {
    if (fieldName) {
      console.warn(`[RECONCILE] ${fieldName}: percentage value ${value} is out of 0–100 range`);
    }
    return { value: Math.max(0, Math.min(100, value)), outOfRange: true };
  }
  return { value, outOfRange: false };
}
