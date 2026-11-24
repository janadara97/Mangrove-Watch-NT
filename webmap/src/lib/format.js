export const MINUS = '−';

// 5720.9 -> "5,720.9"
export function ha(n) {
  if (n == null || Number.isNaN(n)) return '—';
  return n.toLocaleString('en-AU', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
}

// 19.1 -> "+19.1", -14.5 -> "−14.5"
export function signedHa(n) {
  if (n == null || Number.isNaN(n)) return '—';
  return (n >= 0 ? '+' : MINUS) + ha(Math.abs(n));
}

// 0.334 -> "+0.33%"
export function signedPct(n) {
  if (n == null || Number.isNaN(n)) return '—';
  return (n >= 0 ? '+' : MINUS) + Math.abs(n).toFixed(2) + '%';
}

// Change below this share of the previous year's area is treated as edge noise.
export const NOISE_PCT = 0.5;
