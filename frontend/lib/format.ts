export function formatPrice(val?: number | null, currency = "USD"): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "-";
  const symbol = currency === "USD" ? "$" : `${currency} `;
  return `${symbol}${val.toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function formatMarketCap(val?: number | null): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "-";
  if (val >= 1e12) return `$${(val / 1e12).toFixed(2)}T`;
  if (val >= 1e9) return `$${(val / 1e9).toFixed(1)}B`;
  if (val >= 1e6) return `$${(val / 1e6).toFixed(0)}M`;
  return `$${val.toLocaleString("en-US")}`;
}

export function formatMillions(val?: number | null): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "-";
  return `$${val.toLocaleString("en-US", {
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  })}M`;
}

export function formatBillionsFromMillions(val?: number | null): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "-";
  return `$${(val / 1000).toLocaleString("en-US", {
    minimumFractionDigits: 1,
    maximumFractionDigits: 1,
  })}B`;
}

export function formatPct(val?: number | null, signed = false): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "-";
  const prefix = signed && val > 0 ? "+" : "";
  return `${prefix}${val.toFixed(2)}%`;
}

export function formatMultiple(val?: number | null): string {
  if (val === null || val === undefined || Number.isNaN(val)) return "-";
  return `${val.toFixed(2)}x`;
}

export function upsideBadgeClass(val?: number | null): string {
  if (val === null || val === undefined) return "bg-slate-100 text-slate-700";
  if (val >= 5) return "bg-emerald-50 text-emerald-700 border border-emerald-200";
  if (val <= -5) return "bg-rose-50 text-rose-700 border border-rose-200";
  return "bg-amber-50 text-amber-700 border border-amber-200";
}
