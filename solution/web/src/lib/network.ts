import { useEffect, useState } from "react";
import type { PackSource } from "@/sdk";

export type SwState = "unsupported" | "none" | "installing" | "active";

export interface NetworkState {
  online: boolean;
  sw: SwState;
}

export interface Badge {
  label: string;
  detail: string;
  tone: "ready" | "neutral" | "warn";
}

/** Vite dev server: no Service Worker is ever registered, so `sw === "none"` means "dev", not "first visit". */
const DEV_BUILD = (import.meta as { env?: { DEV?: boolean } }).env?.DEV ?? false;

/**
 * Truthful network badge: claims "0 B network" only when offline AND the Service Worker serves the app.
 * `dev` separates the dev server (never a Service Worker) from a production first visit (not registered yet).
 */
export function networkBadge(
  state: NetworkState,
  packSource: PackSource | null,
  dev: boolean = DEV_BUILD,
): Badge {
  const { online, sw } = state;
  if (!online && sw === "active") {
    return {
      label: "OFFLINE READY • 0 B network",
      detail:
        "Brak sieci; aplikacja i paczki serwowane przez Service Worker, obliczenia na urządzeniu.",
      tone: "ready",
    };
  }
  if (!online) {
    return packSource === "cache"
      ? {
          label: "OFFLINE • paczka z IndexedDB",
          detail: "Brak sieci i brak aktywnego Service Workera; paczka odczytana z IndexedDB.",
          tone: "warn",
        }
      : {
          label: "OFFLINE • brak Service Workera",
          detail: dev
            ? "Brak sieci; Service Worker nieaktywny (tryb dev) — przeładowanie może się nie udać."
            : "Brak sieci, a Service Worker nie zdążył zapisać aplikacji — przeładowanie może się nie udać.",
          tone: "warn",
        };
  }
  if (sw === "active") {
    return {
      label: "ONLINE • packs cached",
      detail:
        "Service Worker aktywny: aplikacja i paczki w precache. Można przejść w tryb samolotowy.",
      tone: "ready",
    };
  }
  if (sw === "installing") {
    return {
      label: "ONLINE • SW: instalacja…",
      detail: "Service Worker pobiera precache (aplikacja + paczki). Po chwili działa offline.",
      tone: "neutral",
    };
  }
  if (sw === "unsupported") {
    return {
      label: "ONLINE • brak Service Workera",
      detail: "Przeglądarka nie obsługuje Service Workera; paczki są cache'owane w IndexedDB.",
      tone: "neutral",
    };
  }
  if (dev) {
    return {
      label: "ONLINE • dev (bez SW)",
      detail:
        "Service Worker nieaktywny (dev server). Paczki są cache'owane w IndexedDB; pełny offline: `mise run preview`.",
      tone: "neutral",
    };
  }
  return {
    label: "ONLINE • SW: rejestracja…",
    detail:
      "Pierwsza wizyta: Service Worker się rejestruje. Po chwili aplikacja i paczki działają offline.",
    tone: "neutral",
  };
}

export function useNetworkState(): NetworkState {
  const [online, setOnline] = useState(() =>
    typeof navigator === "undefined" ? true : navigator.onLine,
  );
  const [sw, setSw] = useState<SwState>(() => currentSw());

  useEffect(() => {
    const on = () => setOnline(true);
    const off = () => setOnline(false);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    const container = typeof navigator !== "undefined" ? navigator.serviceWorker : undefined;
    const refresh = () => {
      if (!container) return setSw("unsupported");
      if (container.controller) return setSw("active");
      void container
        .getRegistration()
        .then((reg) =>
          setSw(reg && (reg.installing || reg.waiting || reg.active) ? "installing" : "none"),
        )
        .catch(() => setSw("none"));
    };
    container?.addEventListener("controllerchange", refresh);
    refresh();
    const timer = window.setInterval(refresh, 3000);
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
      container?.removeEventListener("controllerchange", refresh);
      window.clearInterval(timer);
    };
  }, []);

  return { online, sw };
}

function currentSw(): SwState {
  if (typeof navigator === "undefined" || !("serviceWorker" in navigator)) return "unsupported";
  return navigator.serviceWorker.controller ? "active" : "none";
}
