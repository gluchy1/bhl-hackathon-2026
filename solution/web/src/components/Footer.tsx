import type { RegionPack } from "@/sdk";

export function Footer({ pack }: { pack: RegionPack | null }) {
  const sources = pack?.meta.sources ?? [];
  return (
    <footer className="border-t border-line bg-surface px-5 py-2 text-xs leading-relaxed text-ink-muted">
      <span className="text-ink">Dane: </span>
      {sources.length ? sources.join(" • ") : "—"}
      {pack?.meta.model_provenance && (
        <>
          <span className="mx-2" aria-hidden>
            |
          </span>
          <span className="text-ink">Model: </span>
          {pack.meta.model_provenance}
        </>
      )}
      <span className="mx-2" aria-hidden>
        |
      </span>
      Mapa: wektory z paczki, bez serwera kafelków. Strefa CLEAR = brak sygnału w naszych danych.
    </footer>
  );
}
