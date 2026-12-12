/** 0.0155 -> "+1.55%" */
export function pct(x: number | null | undefined, digits = 2, sign = true): string {
  if (x === null || x === undefined || Number.isNaN(x)) return "n/a";
  const s = (x * 100).toFixed(digits);
  return (sign && x > 0 ? "+" : "") + s + "%";
}
export function num(x: number | null | undefined, digits = 2): string {
  if (x === null || x === undefined || Number.isNaN(x)) return "n/a";
  return x.toFixed(digits);
}
export function usd(x: number | null | undefined, digits = 2, sign = true): string {
  if (x === null || x === undefined || Number.isNaN(x)) return "n/a";
  const s = Math.abs(x).toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  return (x < 0 ? "−$" : sign && x > 0 ? "+$" : "$") + s;
}
export function tone(x: number | null | undefined): string {
  if (x === null || x === undefined || Math.abs(x) < 1e-12) return "text-muted";
  return x > 0 ? "text-pos" : "text-neg";
}
export function fmtDate(d: string, opts: Intl.DateTimeFormatOptions = { day: "numeric", month: "short", year: "numeric" }) {
  return new Date(d + "T00:00:00Z").toLocaleDateString("en-GB", { ...opts, timeZone: "UTC" });
}
