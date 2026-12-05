import type { TarczaPassResult } from "@/api/generated/api.schemas";
import { Footnote, PanelSection } from "@/components/panel-section";
import { Headline, Stat, StatList } from "@/components/stat";

export function TarczaPassResults({ result }: { result: TarczaPassResult }) {
  const accepted = result.pos_events.filter((e) => e.decision === "accepted").length;
  const savings = 100 - (result.total_sync_bytes / Math.max(result.total_json_bytes, 1)) * 100;
  const oversold = result.stock.filter((s) => s.oversold);
  return (
    <>
      <PanelSection>
        <Headline
          value={`${result.merchants_unpaid}`}
          label={`merchants unpaid (naive sync: ${result.baseline_merchants_unpaid})`}
          detail={`${result.double_spends_caught} double spend caught on reconnect · ${result.forgeries_blocked} forgery blocked offline`}
        />
      </PanelSection>

      <PanelSection title="TarczaPay">
        <StatList>
          <Stat label="Offline sales accepted" value={`${accepted}/${result.pos_events.length}`} />
          <Stat label="Bank absorbs" value={`${result.bank_exposure_pln.toFixed(0)} zł`} />
          <Stat
            label="Sync size"
            value={`${result.total_sync_bytes} B vs ${result.total_json_bytes} B JSON (−${savings.toFixed(0)}%)`}
          />
          <Stat label="Revocation push" value={`${result.revocation_packet_bytes} B`} />
          <Stat
            label="CRDT converged"
            value={`${result.merge_converged ? "yes" : "NO"} · ${result.merge_orders_checked} orders`}
          />
          <Stat
            label="Oversold"
            value={oversold.length ? oversold.map((s) => s.item).join(", ") : "none"}
          />
        </StatList>
      </PanelSection>

      <PanelSection title="SafeRoster">
        <StatList>
          {result.rosters.map((r) => (
            <Stat
              key={r.shelter}
              label={r.shelter}
              value={`${r.checked_in} in · ${r.wire_bytes} B QR · FP ${r.measured_fpr_pct}%`}
            />
          ))}
        </StatList>
      </PanelSection>

      <Footnote
        method={`Vouchers are 22 B + 64 B Ed25519 signatures (RFC 8032, pure stdlib) encoded as Base45 (RFC 9285). Receipts merge as a G-Set and stock as a PN-Counter; convergence is checked over every arrival order. Double spends are ordered by (till clock, device, Lamport). SafeRoster inserts SHA-256(tag) into a Bloom filter; entrance filters merge with bitwise OR. Bank key ${result.bank_public_key_hex.slice(0, 16)}… is a fixed demo key. Ledger ${result.ledger_hash}.`}
      >
        {result.cached ? "Served from disk cache." : "Fresh deterministic run."} Pre-crisis: the
        bank app refreshes signed vouchers and the bank public key daily while online.
      </Footnote>
    </>
  );
}
