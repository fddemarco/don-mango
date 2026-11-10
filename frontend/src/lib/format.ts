/** Human-readable duration between two ISO timestamps (or until now). */
export function formatDuration(start: string, end?: string | null): string {
  const ms = (end ? Date.parse(end) : Date.now()) - Date.parse(start);
  if (Number.isNaN(ms) || ms < 0) return "—";
  const s = ms / 1000;
  if (s < 60) return `${s.toFixed(1)}s`;
  const m = Math.floor(s / 60);
  if (m < 60) return `${m}m ${Math.round(s % 60)}s`;
  return `${Math.floor(m / 60)}h ${m % 60}m`;
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "—";
  return new Date(iso).toLocaleString();
}

/** Render a table cell value for display. */
export function formatCell(value: unknown): string {
  if (value === null || value === undefined) return "∅";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

/** Whole-unit money, e.g. "$ 12.500" for ARS. */
export function formatMoney(amount: number | null | undefined, currency = "ARS"): string {
  if (amount === null || amount === undefined) return "—";
  return new Intl.NumberFormat("es-AR", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(amount);
}

/** "Banco Norte · visa · credit"; unset fields mean "any". */
export function formatPaymentMethod(pm: {
  issuer?: string | null;
  network?: string | null;
  kind?: string | null;
}): string {
  return [pm.issuer ?? "Any bank", pm.network, pm.kind].filter(Boolean).join(" · ");
}

/** 0=Monday..6=Sunday; empty means every day. */
export function formatDays(days: number[]): string {
  return days.length ? days.map((d) => WEEKDAYS[d]).join(", ") : "Every day";
}

/** Headline of a promotion's benefit, e.g. "20% off · up to $ 5.000". */
export function formatBenefit(p: {
  benefit_type: string;
  discount_pct: number | null;
  discount_amount: number | null;
  cap_amount: number | null;
  installments: number | null;
  currency: string;
}): string {
  const cap = p.cap_amount ? ` · up to ${formatMoney(p.cap_amount, p.currency)}` : "";
  switch (p.benefit_type) {
    case "percent_off":
      return `${p.discount_pct}% off${cap}`;
    case "cashback":
      return `${p.discount_pct}% cashback${cap}`;
    case "fixed_amount":
      return `${formatMoney(p.discount_amount, p.currency)} off`;
    case "installments":
      return `${p.installments} interest-free installments`;
    default:
      return p.benefit_type;
  }
}

export function capitalize(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}
