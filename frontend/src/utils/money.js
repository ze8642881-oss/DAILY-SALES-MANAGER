const wholeFormatter = new Intl.NumberFormat('en-IN', {
  maximumFractionDigits: 0,
});

const decimalFormatter = new Intl.NumberFormat('en-IN', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

/**
 * Format integer paise into Indian Rupee display (e.g. ₹1,23,456.50 or ₹5,000).
 */
export function formatPaise(paise) {
  const safe = Number.isFinite(paise) ? Math.round(paise) : 0;
  const rupees = safe / 100;
  if (safe % 100 === 0) {
    return `₹${wholeFormatter.format(rupees)}`;
  }
  return `₹${decimalFormatter.format(rupees)}`;
}

/**
 * Return today's date formatted as DD-MM-YYYY in Asia/Kolkata.
 */
export function getTodayDDMMYYYY() {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Kolkata',
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  }).formatToParts(new Date());

  const day = parts.find((p) => p.type === 'day')?.value || '01';
  const month = parts.find((p) => p.type === 'month')?.value || '01';
  const year = parts.find((p) => p.type === 'year')?.value || '2026';
  return `${day}-${month}-${year}`;
}

/**
 * Convert YYYY-MM-DD string to DD-MM-YYYY.
 */
export function formatDateDDMMYYYY(isoDate) {
  if (!isoDate || typeof isoDate !== 'string') return getTodayDDMMYYYY();
  const match = isoDate.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (!match) return isoDate;
  return `${match[3]}-${match[2]}-${match[1]}`;
}

/**
 * Parse a rupee string (up to 2 decimals, >= 0) into integer paise, or return null if invalid/empty.
 */
export function parseRupeesToPaiseClient(raw) {
  if (raw === null || raw === undefined) return null;
  const text = String(raw).trim();
  if (!text || !/^\d+(\.\d{1,2})?$/.test(text)) return null;
  const [whole, frac = ''] = text.split('.');
  const paise = Number(whole) * 100 + Number(frac.padEnd(2, '0'));
  if (!Number.isSafeInteger(paise) || paise < 0) return null;
  return paise;
}

