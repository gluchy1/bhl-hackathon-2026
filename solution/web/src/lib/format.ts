import type { Zone } from "@/sdk";

const nf = new Map<string, Intl.NumberFormat>();

export function num(value: number, digits = 0): string {
  const key = String(digits);
  let f = nf.get(key);
  if (!f) {
    f = new Intl.NumberFormat("pl-PL", {
      minimumFractionDigits: digits,
      maximumFractionDigits: digits,
    });
    nf.set(key, f);
  }
  return f.format(value);
}

export function ms(value: number): string {
  return `${num(value, value < 10 ? 2 : 1)} ms`;
}

export function km(metres: number): string {
  return metres < 1000 ? `${num(metres, 0)} m` : `${num(metres / 1000, 2)} km`;
}

export function minutes(seconds: number): string {
  return `${num(seconds / 60, 1)} min`;
}

export function signed(text: string, value: number): string {
  return value > 0 ? `+${text}` : value < 0 ? `−${text.replace(/^-|^−/, "")}` : text;
}

export function kb(bytes: number): string {
  return `${num(bytes / 1024, 0)} KB`;
}

/** CLEAR is "no signal in our data", never "safe". */
export const ZONE_LABELS: Record<Zone, string> = {
  0: "brak sygnału",
  1: "ostrożnie",
  2: "zablokowane",
};

const REASONS: Record<string, string> = {
  "stale gauge reading": "nieaktualny odczyt wodowskazu",
  "beyond calibrated range": "poza zakresem kalibracji",
  "no gauge reading": "brak odczytu wodowskazu",
};

export function reasonLabel(reason: string): string {
  return REASONS[reason] ?? reason;
}
