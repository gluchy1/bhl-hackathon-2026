/** 400 -> "6h 40m" (minutes are always two digits). */
export function hm(minutes: number): string {
  const sign = minutes < 0 ? "-" : "";
  const abs = Math.abs(Math.round(minutes));
  return `${sign}${Math.floor(abs / 60)}h ${String(abs % 60).padStart(2, "0")}m`;
}

export const STATUS_STYLE = {
  ok: { text: "text-emerald-400", box: "border-emerald-500/50 bg-emerald-500/10", label: "OK" },
  tight: { text: "text-amber-300", box: "border-amber-400/50 bg-amber-400/10", label: "TIGHT" },
  critical: { text: "text-red-400", box: "border-red-500/60 bg-red-500/10", label: "CRITICAL" },
} as const;
