import type { LifeClockResult } from "@/api/generated/api.schemas";
import { Footnote, PanelSection } from "@/components/panel-section";
import { Headline, Stat, StatList } from "@/components/stat";
import { hm } from "./format";

export function LifeClockResults({ result }: { result: LifeClockResult }) {
  const { plan, optimized, baseline, alert, sync, payload } = result;
  return (
    <>
      <PanelSection>
        <Headline value={hm(optimized.ttz_min)} label="OIOM Time-to-Zero" detail={result.summary} />
      </PanelSection>

      <PanelSection title="Survival">
        <StatList>
          <Stat label="Beacon before" value={hm(baseline.ttz_min)} />
          <Stat label="Convoy ETA now" value={hm(alert.eta_after_min)} />
          <Stat label="Plan target" value={hm(plan.target_min)} />
          <Stat label="Extension" value={`+${hm(plan.extension_min)}`} />
          <Stat
            label="Loads shed"
            value={`${plan.shed.length} (${plan.load_before_kw - plan.load_after_kw} kW)`}
          />
          <Stat label="Utility kept" value={`${plan.utility_retained_pct.toFixed(0)}%`} />
          <Stat label="Group 2 intact" value={plan.group2_intact ? "Yes" : "NO"} />
          <Stat label="Plan feasible" value={plan.feasible ? "Yes" : "No: ETA out of reach"} />
        </StatList>
      </PanelSection>

      <PanelSection title="Sync">
        <StatList>
          <Stat label="OIOM fuel" value={sync.oiom_protected ? "Protected" : "Short"} />
          <Stat label="Naive LWW" value={sync.lww_oiom_protected ? "Protected" : "OIOM short"} />
          <Stat label="Merge order" value={sync.order_independent ? "Independent" : "DIVERGED"} />
          <Stat
            label="Payload"
            value={`${payload.size_bytes} B (JSON ${payload.json_equivalent_bytes} B)`}
          />
          <Stat
            label="QR"
            value={payload.qr_version ? `v${payload.qr_version}, ${payload.qr_modules}²` : "> v10"}
          />
        </StatList>
      </PanelSection>

      <Footnote method="Time-to-Zero = diesel runtime on the datasheet fuel curve (15-min horizon, interpolated) plus UPS runtime on Group 2 loads. The solver tests all 2^8 subsets of sheddable loads, never Group 2, and keeps the least utility lost that clears ETA + margin. Fuel claims merge as a PN-Counter + LWW set, then a priority rule serves Group 2 first.">
        Deterministic and offline. Synthetic hospital model, not field data.
      </Footnote>
    </>
  );
}
