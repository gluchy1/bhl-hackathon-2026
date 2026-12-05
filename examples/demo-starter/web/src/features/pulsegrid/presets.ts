import type { PulseGridRequestScenario } from "@/api/generated/api.schemas";

export interface PulseGridPreset {
  name: string;
  caption: string;
  scenario: PulseGridRequestScenario;
  fuelL: number;
  dispatchDelayMin: number;
  safetyMarginMin: number;
  trustThreshold: number;
}

const STORY = {
  scenario: "blackout_90s",
  fuelL: 440,
  dispatchDelayMin: 300,
  safetyMarginMin: 60,
  trustThreshold: 1,
} as const;

export const PULSEGRID_PRESETS: readonly PulseGridPreset[] = [
  {
    name: "90 s story: Szpital Solec blackout",
    caption: "5 h of diesel, flooded underpass, bot spam, two offline tablets",
    ...STORY,
  },
  {
    name: "Spam wave on two bridges",
    caption: "Bot bursts on Świętokrzyski and Łazienkowski",
    ...STORY,
    scenario: "spam_wave",
  },
  {
    name: "Honest miss: citizen-only flood",
    caption: "3 citizens report a real flood; the trust filter rejects it",
    ...STORY,
    scenario: "citizen_only_flood",
  },
  {
    name: "Quiet night, full tank",
    caption: "No incidents and 900 L: nothing needs shedding",
    ...STORY,
    scenario: "quiet_night",
    fuelL: 900,
  },
  {
    name: "Convoy delayed 10 h",
    caption: "Deficit: even maximum shedding falls short",
    ...STORY,
    dispatchDelayMin: 600,
  },
];
