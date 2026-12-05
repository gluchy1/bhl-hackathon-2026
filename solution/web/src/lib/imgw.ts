/**
 * Optional live gauge refresh. The ONLY external host the app may contact at runtime, and only
 * when the user presses the refresh button while online (registered in submission/data-ledger.md).
 * Attribution: "Źródłem pochodzenia danych jest IMGW-PIB".
 */
export const IMGW_HYDRO_STATION_URL = "https://danepubliczne.imgw.pl/api/data/hydro/id/";

export interface ImgwReading {
  stationId: string;
  station: string;
  stageCm: number;
  /** local Polish time as published, e.g. "2026-12-05 21:50:00" */
  measured: string;
  ageH: number;
}

interface ImgwRow {
  id_stacji?: string;
  stacja?: string;
  stan_wody?: string | number | null;
  stan_wody_data_pomiaru?: string | null;
}

/** UTC epoch ms of a "YYYY-MM-DD HH:MM:SS" wall-clock time in Europe/Warsaw. */
export function warsawTimeToUtcMs(text: string): number | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})(?::(\d{2}))?/.exec(text);
  if (!m) return null;
  const [, y, mo, d, h, mi, s] = m.map(Number);
  const wall = Date.UTC(y, mo - 1, d, h, mi, s || 0);
  let offsetMin = 60; // CET fallback
  try {
    const part = new Intl.DateTimeFormat("en-US", {
      timeZone: "Europe/Warsaw",
      timeZoneName: "shortOffset",
    })
      .formatToParts(new Date(wall - offsetMin * 60_000))
      .find((p) => p.type === "timeZoneName")?.value;
    const off = part ? /GMT([+-]\d{1,2})(?::(\d{2}))?/.exec(part) : null;
    if (off) offsetMin = Number(off[1]) * 60 + Math.sign(Number(off[1])) * Number(off[2] ?? 0);
  } catch {
    // keep the CET fallback
  }
  return wall - offsetMin * 60_000;
}

/** Parse the IMGW hydro API answer (object or one-element array) into a reading. */
export function parseImgwReading(
  json: unknown,
  stationId: string,
  nowMs: number = Date.now(),
): ImgwReading | null {
  const rows = (Array.isArray(json) ? json : [json]) as ImgwRow[];
  const row = rows.find((r) => r && String(r.id_stacji) === stationId) ?? rows[0];
  if (!row || row.stan_wody === null || row.stan_wody === undefined) return null;
  const stageCm = Number(row.stan_wody);
  const measured = row.stan_wody_data_pomiaru ?? "";
  const t = warsawTimeToUtcMs(measured);
  if (!Number.isFinite(stageCm) || t === null) return null;
  return {
    stationId,
    station: row.stacja ?? stationId,
    stageCm,
    measured,
    ageH: Math.max(0, Math.round(((nowMs - t) / 3_600_000) * 10) / 10),
  };
}

export async function fetchImgwReading(
  stationId: string,
  signal?: AbortSignal,
): Promise<ImgwReading> {
  const res = await fetch(`${IMGW_HYDRO_STATION_URL}${encodeURIComponent(stationId)}`, {
    signal,
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`IMGW HTTP ${res.status}`);
  const reading = parseImgwReading(await res.json(), stationId);
  if (!reading) throw new Error("IMGW: brak stanu wody w odpowiedzi");
  return reading;
}
