import { z } from "zod";
import { SCENARIO_90S } from "./presets";

const D = SCENARIO_90S;
const num = (fallback: number, min: number, max: number) =>
  z.coerce.number().min(min).max(max).catch(fallback).default(fallback);
const int = (fallback: number, min: number, max: number) =>
  z.coerce.number().int().min(min).max(max).catch(fallback).default(fallback);

export const lifeclockSearchSchema = z.object({
  fuelL: num(D.fuelL, 20, 20000),
  batteryKwh: num(D.batteryKwh, 1, 2000),
  convoyEtaMin: int(D.convoyEtaMin, 30, 4320),
  alertDelayMin: int(D.alertDelayMin, 0, 2880),
  alertSources: int(D.alertSources, 0, 10),
  safetyMarginMin: int(D.safetyMarginMin, 0, 1440),
  poolL: int(D.poolL, 0, 60000),
  oiomReserveL: int(D.oiomReserveL, 0, 60000),
  machineReserveL: int(D.machineReserveL, 0, 60000),
  machineWrittenAfterS: int(D.machineWrittenAfterS, 0, 600),
  run: z.boolean().catch(false).default(false),
});

export type LifeClockSearch = z.infer<typeof lifeclockSearchSchema>;
