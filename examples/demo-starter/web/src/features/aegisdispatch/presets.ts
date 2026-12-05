import type { AegisDispatchRequestScenario } from "@/api/generated/api.schemas";

interface DispatchPreset {
  name: string;
  caption: string;
  scenario: AegisDispatchRequestScenario;
  burst: number;
}

export const DISPATCH_PRESETS: readonly [DispatchPreset, ...DispatchPreset[]] = [
  {
    name: "Powódź na Powiślu",
    caption: "Potwierdzona blokada Solca, spam o objeździe i wymiana danych bez sieci.",
    scenario: "flood",
    burst: 24,
  },
  {
    name: "Dwa zamknięte korytarze",
    caption: "Drugi patrol potwierdza blokadę objazdu. Sprawdź, co widzi dyspozytor bez trasy.",
    scenario: "no_detour",
    burst: 24,
  },
];
