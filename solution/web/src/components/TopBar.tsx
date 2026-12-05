import { RefreshCw, Waves, Wifi, WifiOff } from "lucide-react";
import type { PackIndexEntry } from "@/sdk";
import type { Badge } from "@/lib/network";

export function PackSwitcher({
  packs,
  value,
  onChange,
  disabled,
}: {
  packs: PackIndexEntry[];
  value: string | null;
  onChange: (id: string) => void;
  disabled?: boolean;
}) {
  return (
    <div
      role="group"
      aria-label="Region pack"
      className="flex rounded-md border border-slate-700 bg-slate-900 p-0.5"
    >
      {packs.map((p) => (
        <button
          key={p.id}
          type="button"
          aria-pressed={p.id === value}
          disabled={disabled}
          onClick={() => onChange(p.id)}
          title={`${p.id} • ${Math.round(p.bytes / 1024)} KB`}
          className={`rounded px-3 py-1 text-sm whitespace-nowrap transition-colors disabled:opacity-60 ${
            p.id === value
              ? "bg-slate-200 font-medium text-slate-900"
              : "text-slate-300 hover:bg-slate-800"
          }`}
        >
          {p.name}
        </button>
      ))}
    </div>
  );
}

const TONES: Record<Badge["tone"], string> = {
  ready: "border-emerald-500/50 text-emerald-300",
  neutral: "border-slate-600 text-slate-300",
  warn: "border-amber-500/50 text-amber-300",
};

export function NetworkBadge({ badge, online }: { badge: Badge; online: boolean }) {
  const Icon = online ? Wifi : WifiOff;
  return (
    <span
      title={badge.detail}
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-xs tracking-tight ${TONES[badge.tone]}`}
    >
      <Icon className="size-3.5" aria-hidden />
      {badge.label}
    </span>
  );
}

export function TopBar({
  packs,
  packId,
  onPack,
  loading,
  badge,
  online,
  onImgw,
  imgwBusy,
  imgwNote,
}: {
  packs: PackIndexEntry[];
  packId: string | null;
  onPack: (id: string) => void;
  loading: boolean;
  badge: Badge;
  online: boolean;
  onImgw: () => void;
  imgwBusy: boolean;
  imgwNote: string | null;
}) {
  return (
    <header className="flex flex-wrap items-center gap-3 border-b border-slate-800 bg-slate-950 px-4 py-2">
      <div className="flex items-center gap-2">
        <Waves className="size-5 text-cyan-400" aria-hidden />
        <div className="leading-tight">
          <div className="text-sm font-semibold text-slate-100">Offline Flood Engine SDK</div>
          <div className="text-[11px] text-slate-400">sandbox integracyjny • 100% on-device</div>
        </div>
      </div>
      <PackSwitcher packs={packs} value={packId} onChange={onPack} disabled={loading} />
      <div className="ml-auto flex flex-wrap items-center gap-3">
        {imgwNote && (
          <span className="max-w-80 truncate text-xs text-slate-400" title={imgwNote}>
            {imgwNote}
          </span>
        )}
        <button
          type="button"
          onClick={onImgw}
          disabled={imgwBusy || !packId}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 px-2.5 py-1 text-xs text-slate-200 hover:bg-slate-800 disabled:opacity-50"
          title="Pobiera bieżący stan wody z publicznego API IMGW-PIB (tylko online)"
        >
          <RefreshCw className={`size-3.5 ${imgwBusy ? "animate-spin" : ""}`} aria-hidden />
          Odśwież odczyt IMGW
        </button>
        <NetworkBadge badge={badge} online={online} />
      </div>
    </header>
  );
}
