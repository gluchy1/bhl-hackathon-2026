import type { TarczaPassRequestScenario } from "@/api/generated/api.schemas";

export interface TarczaPassPreset {
  name: string;
  caption: string;
  scenario: TarczaPassRequestScenario;
  insulinStock: number;
  floorLimit: number;
  evacSzkola: number;
  evacHala: number;
  bloomBytes: number;
  bloomHashes: number;
}

const BASE = {
  scenario: "blackout_90s",
  insulinStock: 20,
  floorLimit: 300,
  evacSzkola: 600,
  evacHala: 300,
  bloomBytes: 1024,
  bloomHashes: 6,
} as const;

export const TARCZAPASS_PRESETS: readonly TarczaPassPreset[] = [
  {
    ...BASE,
    name: "90 s blackout story",
    caption: "Insulin offline, copied voucher, forged voucher, Mama in Szkoła nr 4",
  },
  {
    ...BASE,
    scenario: "double_spend_burst",
    name: "Double-spend burst",
    caption: "One screenshot of a voucher spent at 5 tills",
  },
  {
    ...BASE,
    insulinStock: 1,
    name: "Last insulin vial",
    caption: "Two offline tills both sell the last vial",
  },
  {
    ...BASE,
    evacSzkola: 3000,
    name: "Overloaded shelter",
    caption: "3000 evacuees in a 1 KB Bloom filter (honest failure)",
  },
];
