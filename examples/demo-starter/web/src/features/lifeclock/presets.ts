export interface LifeClockValues {
  fuelL: number;
  batteryKwh: number;
  convoyEtaMin: number;
  alertDelayMin: number;
  alertSources: number;
  safetyMarginMin: number;
  poolL: number;
  oiomReserveL: number;
  machineReserveL: number;
  machineWrittenAfterS: number;
}

export interface LifeClockPreset {
  name: string;
  caption: string;
  values: LifeClockValues;
}

/** The 90 s hospital story: 6h40m of power, 8h convoy, flood adds 3h, two tablets collide. */
export const SCENARIO_90S: LifeClockValues = {
  fuelL: 399,
  batteryKwh: 25,
  convoyEtaMin: 480,
  alertDelayMin: 180,
  alertSources: 3,
  safetyMarginMin: 180,
  poolL: 1200,
  oiomReserveL: 800,
  machineReserveL: 900,
  machineWrittenAfterS: 12,
};

export const LIFECLOCK_PRESETS: readonly LifeClockPreset[] = [
  {
    name: "90 s hospital blackout",
    caption: "6h 40m of power, convoy 8h, flood adds 3h, two tablets collide",
    values: SCENARIO_90S,
  },
  {
    name: "Unverified road alert",
    caption: "Only 1 report: convoy ETA must not move",
    values: { ...SCENARIO_90S, alertSources: 1 },
  },
  {
    name: "Plenty of diesel",
    caption: "1 200 L on site: little or no shedding needed",
    values: { ...SCENARIO_90S, fuelL: 1200 },
  },
  {
    name: "Impossible: 40 h convoy",
    caption: "No plan can bridge it; the beacon says so early",
    values: { ...SCENARIO_90S, convoyEtaMin: 2400, alertDelayMin: 0 },
  },
];
