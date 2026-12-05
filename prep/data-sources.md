# Data Sources

Record each external API, dataset, or hosted model **once** here (auth, limits, quirks, and verification date).

| Source | Endpoint / Location | Auth | Limits & gotchas | Verified date |
|---|---|---|---|---|
| OpenStreetMap / Overpass API (static pre-extract) | `https://overpass-api.de/api/interpreter` | None | ODbL licence (`© OpenStreetMap contributors`, Share-Alike). Shared public servers rate-limit/timeout on large bbox queries — extract **once** pre-demo for Powiśle/Śródmieście (`The Tides ul. Wioślarska 8` + `Szpital Solec ul. Solec 93`) and bundle offline (`<200 KB` JSON); never call live at runtime. | 2026-12-05 |
| Hospital Resilience Norm Fixtures (synthetic) | Local repo fixtures (derived from Polish Rozporządzenie MZ §42 & PN-HD 60364-7-710) | None | Zero external API dependency; deterministic offline parameters for Group 2 medical loads (OIOM/OR), SZR generators, UPS buffers, and fuel tanks. | 2026-12-05 |

## Domain & regulatory evidence

Verified `2026-12-05` — market, legal, and real-incident facts for judging & VC pitch:

- **Ustawa o ochronie ludności i obronie cywilnej (5.12.2024, in force 2025-01-01):** guarantees state funding `>= 0.3% PKB/year` (Program OLiOC 2025–2026, ~kilkanaście mld PLN/rok, major share as municipal grants). Municipalities must maintain warning systems, evacuation plans, shelter registries, and `>= 7-day` water/food continuity; hospitals adopt casualty-flow coordination software.
- **KSC amendment / NIS2 (Poland, in force 2026-04-03) & CER Directive:** healthcare is critical sector (important entity `>= 50` staff, essential `>= 250` staff in SP ZOZ). Registration deadline passed `2026-10-03`; **full SZBI & Business Continuity (BCP) readiness deadline is `2027-04-03`** (4 months away), with **personal liability for hospital directors**; first mandatory audit `2028-04-03`. Sector CSIRT: CSIRT CeZ. CER adds physical continuity (power, water, disaster resilience).
- **Polish hospital backup power norms:** Rozporządzenie MZ §42 requires autostart SZR generator + UPS covering `>= 30%` peak hospital load; **PN-HD 60364-7-710** (Group 2 medical areas: OIOM, operating rooms) mandates UPS switchover `<= 0.5 s` (0 ms for life support) and generator takeover `<= 15 s`. Standard onsite fuel reserve: `8–12h` day tank + `24–48h` total autonomy.
- **Incident benchmark — Powódź w Nysie (2024-09-15):** floodwater knocked out Szpital Powiatowy (SOR, labs, CT) and city power; standard cellular BTS batteries last `2–4h` (dropping to tens of minutes under panic call spikes), and flooded roads blocked generator refueling — isolating the hospital from GSM/mobile internet and forcing full evacuation.
- **Incident benchmark — Iberian Blackout (2025-04-28):** ~60M people across Spain/Portugal lost power for 12–30+ hours; BTS batteries died in 1–2h, 112 jammed, and hospitals operated in informational darkness without cross-facility fuel/capacity visibility (prompting Spain to mandate `>= 4h` BTS backup).
- **Local geography hook (Warsaw):** nearest hospital to venue (`The Tides, ul. Wioślarska 8`) is **Szpital Solec** (`ul. Solec 93, 00-382 Warszawa`).
- **Existing tool gaps:** *Ushahidi* (cloud-dependent mapping, weak anti-disinfo/routing/CRDT), *Meshtastic* (requires dedicated LoRa hardware), *Everbridge* (cloud/telecom mass alerts, no offline operations), *status quo* (PDF binders + WhatsApp groups failing in minute 1 of blackout).

## Rejected sources

| Source | Why rejected | Date |
|---|---|---|
| Live Google Maps / Mapbox Directions API | Cloud-dependent; breaks offline-first 20% resilience requirement | 2026-12-05 |
| Live Overpass API calls at runtime | Rate-limited and requires internet; replaced by pre-extracted static Powiśle graph | 2026-12-05 |
