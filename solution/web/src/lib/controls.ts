import { PROFILES, type FloodInput, type LonLat, type ProfileId, type RegionPack } from "@/sdk";

export type ProfileChoice = ProfileId | "custom";

export const PROFILE_OPTIONS: { id: ProfileChoice; label: string }[] = [
  { id: "car", label: "Osobowy 15 cm" },
  { id: "van", label: "Dostawczy 30 cm" },
  { id: "truck", label: "Ciężarowy 45 cm" },
  { id: "custom", label: "Własny" },
];

export const LIVE_SCENARIO = "imgw-live";

export interface Controls {
  scenarioId: string;
  /** gauge stage H (cm) */
  stageCm: number;
  /** what-if offset added to H (cm) */
  deltaCm: number;
  rateCmH: number;
  dataAgeH: number;
  horizonH: number;
  leveeBreach: boolean;
  useGfm: boolean;
  noReading: boolean;
  upstreamDeltaCm: number;
  upstreamLagH: number;
  profile: ProfileChoice;
  customCm: number;
}

export interface RouteState {
  start: LonLat | null;
  goal: LonLat | null;
  presetId: string | null;
}

export function controlsForScenario(
  pack: RegionPack,
  scenarioId: string,
  prev?: Controls,
): Controls {
  const s = pack.meta.scenarios?.[scenarioId];
  return {
    scenarioId,
    stageCm: s?.stage_cm ?? Number(pack.meta.gauge.ref_cm),
    deltaCm: 0,
    rateCmH: s?.rate_cm_h ?? 0,
    dataAgeH: s?.data_age_h ?? 0,
    horizonH: s?.horizon_h ?? 0,
    leveeBreach: s?.levee_breach ?? false,
    useGfm: false,
    noReading: s ? s.stage_cm === null : false,
    upstreamDeltaCm: 0,
    upstreamLagH: 0,
    profile: prev?.profile ?? "car",
    customCm: prev?.customCm ?? 20,
  };
}

export function defaultControls(pack: RegionPack, prev?: Controls): Controls {
  const id = pack.meta.default_scenario ?? Object.keys(pack.meta.scenarios ?? {})[0] ?? "";
  return controlsForScenario(pack, id, prev);
}

export function toFloodInput(c: Controls, hasGfm: boolean): FloodInput {
  return {
    stage_cm: c.noReading ? null : c.stageCm + c.deltaCm,
    rate_cm_h: c.rateCmH,
    data_age_h: Math.max(0, c.dataAgeH),
    horizon_h: Math.max(0, c.horizonH),
    levee_breach: c.leveeBreach,
    upstream_delta_cm: c.noReading ? 0 : Math.max(0, c.upstreamDeltaCm),
    upstream_lag_h: Math.max(0, c.upstreamLagH),
    use_gfm: hasGfm && c.useGfm,
  };
}

export function dCritM(c: Controls): number {
  return c.profile === "custom"
    ? Math.max(5, Math.min(100, Number.isFinite(c.customCm) ? c.customCm : 15)) / 100
    : PROFILES[c.profile];
}

export function profileLabel(c: Controls): string {
  return c.profile === "custom"
    ? `Własny ${c.customCm} cm`
    : (PROFILE_OPTIONS.find((p) => p.id === c.profile)?.label ?? c.profile);
}

export function presetRoute(pack: RegionPack, presetId: string): RouteState | null {
  const p = pack.meta.presets?.find((x) => x.id === presetId);
  return p ? { start: p.from, goal: p.to, presetId: p.id } : null;
}

export function firstPresetRoute(pack: RegionPack): RouteState {
  const p = pack.meta.presets?.[0];
  return p
    ? { start: p.from, goal: p.to, presetId: p.id }
    : { start: null, goal: null, presetId: null };
}
