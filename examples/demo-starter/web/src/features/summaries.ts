import type { ComponentType } from "react";
import { AegisDispatchSummary } from "./aegisdispatch/aegisdispatch-summary";
import { LifeClockSummary } from "./lifeclock/lifeclock-summary";
import { PulseGridSummary } from "./pulsegrid/pulsegrid-summary";
import { TarczaPassSummary } from "./tarczapass/tarczapass-summary";

/**
 * Overview tiles on `/`, keyed by demo route path. A summary auto-starts its demo's default job
 * and renders progress, then a compact result. Demos without an entry (e.g. `/sample`) stay
 * reachable through the switcher but are left out of the grid.
 */
export const DEMO_SUMMARIES: Readonly<Record<string, ComponentType>> = {
  "/tarczapass": TarczaPassSummary,
  "/lifeclock": LifeClockSummary,
  "/pulsegrid": PulseGridSummary,
  "/aegisdispatch": AegisDispatchSummary,
};
