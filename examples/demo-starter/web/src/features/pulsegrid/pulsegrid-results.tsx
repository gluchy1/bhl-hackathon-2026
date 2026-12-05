import type { PulseGridResult } from "@/api/generated/api.schemas";
import { Footnote, PanelSection } from "@/components/panel-section";
import { Headline, Stat, StatList } from "@/components/stat";
import { cn } from "@/lib/utils";
import { BEACON, hm } from "./format";

export function PulseGridResults({ result }: { result: PulseGridResult }) {
  const before = BEACON[result.beacon_before];
  const after = BEACON[result.beacon_after];
  const savedPct = result.total_json_bytes
    ? 100 - (result.total_packet_bytes / result.total_json_bytes) * 100
    : 0;
  const shed = result.loads.filter((l) => !l.on_replan).map((l) => l.name);
  return (
    <>
      <PanelSection>
        <Headline
          value={hm(result.ttz_replan_min)}
          label={`fuel left vs ETA ${hm(result.eta_min)}`}
          detail={result.summary}
        />
        <div className="flex items-center gap-2 text-xs font-semibold">
          <span className={cn("rounded px-2 py-1", before.tone)}>{before.label}</span>
          <span aria-hidden>→</span>
          <span className={cn("rounded px-2 py-1", after.tone)}>{after.label}</span>
        </div>
      </PanelSection>

      <PanelSection title="Survival">
        <StatList>
          <Stat label="Time-to-Zero, no action" value={hm(result.ttz_before_min)} />
          <Stat label="After shedding plan" value={hm(result.ttz_plan_min)} />
          <Stat label="After tablet merge" value={hm(result.ttz_merged_min)} />
          <Stat label="After re-plan" value={hm(result.ttz_replan_min)} />
          <Stat
            label="Convoy ETA (+margin)"
            value={`${hm(result.eta_min)} (${hm(result.target_min)})`}
          />
          <Stat label="Load" value={`${result.load_kw_before} → ${result.load_kw_replan} kW`} />
          <Stat label="Shed" value={shed.length ? shed.join(", ") : "nothing"} />
        </StatList>
      </PanelSection>

      <PanelSection title="Dispatch">
        <StatList>
          <Stat
            label="Reports filtered"
            value={`${result.reports_filtered} / ${result.reports_total}`}
          />
          <Stat label="Route" value={`${result.route.km} km · ${result.route.drive_min} min`} />
          <Stat label="Naive (≥3 reports) ETA" value={hm(result.naive_eta_min)} />
          <Stat label="A* nodes expanded" value={result.route.nodes_expanded} />
        </StatList>
      </PanelSection>

      <PanelSection title="Sync">
        <StatList>
          <Stat
            label="Packets"
            value={`${result.total_packet_bytes} B vs ${result.total_json_bytes} B JSON`}
          />
          <Stat label="Saved" value={`${savedPct.toFixed(0)}%`} />
          <Stat
            label="Merge orders"
            value={`${result.merge_orders_checked} · ${result.converged ? "converged" : "DIVERGED"}`}
          />
          <Stat label="State hash" value={<code>{result.state_hash}</code>} />
          <Stat label="Cache" value={result.cached ? "Disk cache hit" : "Fresh compute"} />
        </StatList>
      </PanelSection>

      <Footnote method="Diesel burn follows an affine Willans line (0.07 L/kWh × rated kW idle + 0.20 L/kWh × load). The solver sheds group 0 before group 1, largest first, never group 2 (PN-HD 60364-7-710), then restores what the target no longer needs. Alerts cluster within 250 m / 30 min; score = sum of the best role weight per distinct device, and an all-citizen burst (≥5 reports in 120 s) is capped at 0.5. Packets: 1-byte op header (3-bit kind, 5-bit target), varint time deltas, CRC-16, Base45 for QR alphanumeric mode.">
        Deterministic, offline, stdlib-only engine. The map is an approximate hand-placed Powiśle
        extract, not surveyed OSM data.
      </Footnote>
    </>
  );
}
