import { RefreshCw, Waves, Wifi, WifiOff } from "lucide-react";
import type { PackIndexEntry } from "@/sdk";
import type { Badge } from "@/lib/network";
import { buttonSecondary, pressable } from "./styles";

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
    <div role="group" aria-label="Region pack" className="flex flex-wrap gap-2">
      {packs.map((p) => (
        <button
          key={p.id}
          type="button"
          aria-pressed={p.id === value}
          disabled={disabled}
          onClick={() => onChange(p.id)}
          title={`${p.id} • ${Math.round(p.bytes / 1024)} KB`}
          className={`${pressable(p.id === value)} whitespace-nowrap`}
        >
          {p.name}
        </button>
      ))}
    </div>
  );
}

const TONES: Record<Badge["tone"], string> = {
  ready: "border-ink text-ink",
  neutral: "border-control-border text-ink-muted",
  warn: "border-caution text-caution",
};

export function NetworkBadge({ badge, online }: { badge: Badge; online: boolean }) {
  const Icon = online ? Wifi : WifiOff;
  return (
    <span
      title={badge.detail}
      className={`inline-flex min-h-10 items-center gap-2 rounded-control border bg-surface px-4 text-sm tabular-nums ${TONES[badge.tone]}`}
    >
      <Icon className="size-4" aria-hidden />
      {badge.label}
    </span>
  );
}

export function TopBar({
  badge,
  online,
  onImgw,
  imgwBusy,
  imgwDisabled,
  imgwNote,
}: {
  badge: Badge;
  online: boolean;
  onImgw: () => void;
  imgwBusy: boolean;
  imgwDisabled: boolean;
  imgwNote: string | null;
}) {
  return (
    <header className="flex flex-wrap items-center gap-x-6 gap-y-3 border-b border-line bg-surface px-5 py-3">
      <div className="flex items-center gap-3">
        <span className="grid size-10 shrink-0 place-items-center rounded-full bg-ink text-surface">
          <Waves className="size-5" aria-hidden />
        </span>
        <div>
          <h1 className="text-2xl leading-tight">Offline Flood Engine SDK</h1>
          <p className="text-sm text-ink-muted">Sandbox integracyjny • 100% on-device</p>
        </div>
      </div>
      <div className="flex flex-wrap items-center gap-3 split:ml-auto">
        {imgwNote && (
          <span className="max-w-96 truncate text-sm text-ink-muted" title={imgwNote}>
            {imgwNote}
          </span>
        )}
        <button
          type="button"
          onClick={onImgw}
          disabled={imgwBusy || imgwDisabled}
          className={buttonSecondary}
          title="Pobiera bieżący stan wody z publicznego API IMGW-PIB (tylko online)"
        >
          <RefreshCw
            className={`size-4 ${imgwBusy ? "motion-safe:animate-spin" : ""}`}
            aria-hidden
          />
          Odśwież odczyt IMGW
        </button>
        <NetworkBadge badge={badge} online={online} />
      </div>
    </header>
  );
}
