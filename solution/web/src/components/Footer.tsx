import type { RegionPack } from "@/sdk";

export function Footer({ pack }: { pack: RegionPack | null }) {
  const sources = pack?.meta.sources ?? [];
  return (
    <footer className="border-t border-slate-800 bg-slate-950 px-4 py-1.5 text-[10.5px] leading-relaxed text-slate-500">
      <span className="text-slate-400">Dane: </span>
      {sources.length ? sources.join(" • ") : "—"}
      {pack?.meta.model_provenance && (
        <>
          <span className="mx-1.5 text-slate-700">|</span>
          <span className="text-slate-400">Model: </span>
          {pack.meta.model_provenance}
        </>
      )}
      <span className="mx-1.5 text-slate-700">|</span>
      Mapa: wektory z paczki, bez serwera kafelków. Strefa CLEAR = brak sygnału w danych.
    </footer>
  );
}
