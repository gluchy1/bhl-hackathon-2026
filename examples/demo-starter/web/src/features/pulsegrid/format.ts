/** Minutes -> "5h 07m". */
export function hm(minutes: number | null | undefined): string {
  if (minutes == null || !Number.isFinite(minutes)) return "—";
  const total = Math.round(minutes);
  return `${Math.floor(total / 60)}h ${String(total % 60).padStart(2, "0")}m`;
}

export const BEACON = {
  safe: { label: "SAFE", tone: "bg-emerald-500 text-black", text: "text-emerald-400" },
  thin: { label: "THIN MARGIN", tone: "bg-amber-400 text-black", text: "text-amber-300" },
  critical: { label: "CRITICAL", tone: "bg-red-600 text-white", text: "text-red-400" },
  no_route: { label: "NO ROUTE", tone: "bg-red-600 text-white", text: "text-red-400" },
} as const;

export const REPLICA_LABEL: Record<string, string> = {
  hq: "HQ dispatcher",
  maszynownia: "Maszynownia tablet",
  oiom: "OIOM tablet",
};
