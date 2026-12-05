// Monochrome chrome (frontend-design.md#komponenty): pills, black primary, black-outline secondary.
const BUTTON =
  "inline-flex min-h-10 items-center justify-center gap-2 rounded-control border px-4 text-sm font-medium transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-45";

export const buttonPrimary = `${BUTTON} border-ink bg-ink text-surface enabled:hover:bg-ink/80`;
export const buttonSecondary = `${BUTTON} border-ink bg-surface text-ink enabled:hover:bg-page`;

/** Toggle buttons (`aria-pressed`): the active one becomes primary. */
export function pressable(on: boolean): string {
  return on ? buttonPrimary : buttonSecondary;
}

export const card = "rounded-card border border-line bg-surface";

export const field =
  "min-h-10 rounded-control border border-control-border bg-surface px-4 text-sm text-ink disabled:cursor-not-allowed disabled:opacity-45";
