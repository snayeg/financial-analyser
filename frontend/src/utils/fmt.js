/**
 * Shared currency formatter — South African Rand (ZAR).
 * Output: R 1 234,56  (en-ZA locale)
 */

const _nf = new Intl.NumberFormat("en-ZA", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const _nf0 = new Intl.NumberFormat("en-ZA", {
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
});

/** Format an absolute value: R 1 234,56 */
export function fmtCurrency(v, decimals = 2) {
  const fmt = decimals === 0 ? _nf0 : _nf;
  return `R\u00a0${fmt.format(Math.abs(v))}`;
}

/** Format a compact value for axis ticks: R 1,2k / R 4,5k */
export function fmtCompact(v) {
  const abs = Math.abs(v);
  if (abs >= 1_000_000) return `R ${(abs / 1_000_000).toFixed(1)}m`;
  if (abs >= 1_000)     return `R ${(abs / 1_000).toFixed(1)}k`;
  return `R ${abs.toFixed(0)}`;
}
