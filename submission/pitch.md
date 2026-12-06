# Pitch Outline

- **Deck link:** TBD (PDF or .pptx, not HTML; email to `katarzyna.kowalska@best.pw.edu.pl` by `Sun 2026-12-06, 12:00`, target 11:45, with the demo video also attached or linked; see [event.md](../prep/event.md#logistics))
- **Time limit:** **5 min presentation + 3 min Q&A** in Polish (preeliminations `Sun 12:00–13:00` judge only the deck + repo, with no table visits; finals `13:30`, see [event.md](../prep/event.md#judging))

Flagship narrative: **B2B2B Offline Flood Engine SDK + 3-zone A\*** ([decision](../prep/brief.md#decisions)). Every number traces to [approved claims](../prep/brief.md#approved-claims) or `solution/docs/data.md`. Slots marked `TBD(data.md)` are filled only from the backtest output, never estimated.

## 5-Minute Script & Slide Plan

### 1. Hook (`0:00–0:35`, Innovation / problem)

- **Visual:** Nysa, 15.09.2024: the EMSR756 flood polygons over the road network.
- **Script:** „15 września 2024, Nysa. Satelita widzi zalane ulice o 5:01, ale mapa Copernicus trafia do ludzi dopiero przed północą. W tym czasie flota kurierska, serwis energetyczny czy karetka jedzie według zwykłej nawigacji, a zasięg GSM pada razem z prądem. Statyczna mapa zagrożenia ISOK odcięłaby z kolei 98 ze 120 testowych tras, które w rzeczywistości były przejezdne.”

### 2. Problem & kupujący (`0:35–1:10`, Practicality)

- **Visual:** B2 → B3: platforma nawigacyjna / TMS / telematyka → floty logistyczne, kurierskie, serwis terenowy.
- **Script:** „Nie budujemy kolejnej aplikacji alarmowej. Sprzedajemy silnik, który platformy nawigacyjne i systemy flotowe wbudowują u siebie. Dyspozytor floty potrzebuje jednej odpowiedzi: którą trasą wysłać ten konkretny pojazd w najbliższych godzinach, skoro osobówka przejedzie 15 cm wody, a ciężarówka 45 cm. I potrzebuje jej także wtedy, gdy nie ma sieci.”

### 3. Rozwiązanie w 1 zdaniu (`1:10–1:40`, Resilience)

- **Visual:** `RegionPack < 5 MB` → `predictFloodField` → `routeFloodAwareAStar`, z plakietką „0 B network”.
- **Script:** „Offline Flood Engine SDK: paczka regionu poniżej 5 MB z terenem (Copernicus DEM), strefami ISOK i siecią dróg. Na urządzeniu, w trybie samolotowym, liczy prognozę zalania P10/P50/P90 na 24 godziny i trasę A\* świadomą czasu dojazdu, w mniej niż 10 milisekund na laptopie (pomiar w przeglądarce, offline).”

### 4. Live demo, 90 s (`1:40–3:10`, UX + Practicality)

- **Setup:** `mise run preview`, DevTools offline, twarde odświeżenie: aplikacja działa dalej.
- **Krok 1:** Paczka `Nysa 2024`, preset korytarza flotowego. Czerwona przerywana linia to zwykłe najkrótsze A\*: w hipotetycznym scenariuszu demo (T+2 h, preset `p1`) przejeżdża ok. 9,4 km odcinków oznaczonych CAUTION lub BLOCKED (liczba z karty telemetrii, nie z backtestu).
- **Krok 2:** Suwak `+ΔH` i horyzont `T+6h`. Pole prognozy rośnie, a zielona trasa Flood-Aware A\* omija wodę kosztem czasu pokazanego na karcie telemetrii (demo, nie wynik backtestu).
- **Krok 3:** Przy `+ΔH 20 cm` zmiana profilu `Osobowy 15 cm → Ciężarowy 45 cm`: ta sama trasa, ale odcinków CAUTION ubywa z 1,48 km do 326 m. Przy `+ΔH 40 cm` → `NO_SAFE_ROUTE` (start lub cel odcięty), czyli jawna odmowa zamiast zgadywania (liczby z sandboxa, preset `p1`, T+0 h).
- **Krok 4:** Warstwa porównawcza `Satelita EMSR756` (prawda z 2024) na prognozie SDK oraz `Warszawa Powiśle` bez historii powodzi, czyli ten sam silnik na nowym regionie.

### 5. Dowód (`3:10–3:50`, Innovation + Completeness)

- **Visual:** tabela backtestu z `solution/docs/data.md`: B0 naiwne A\* / B1 statyczne ISOK / B2 sam wodowskaz / SDK (walidacja krzyżowa Nysa ↔ Krapkowice).
- **Script:** „Progi zapisaliśmy przed pierwszym uruchomieniem. Wagi uczymy na Nysie i sprawdzamy na Krapkowicach, i odwrotnie. Na 120 testowych trasach nasz silnik ani razu nie wysłał pojazdu w obserwowaną wodę; zwykłe A\* zrobiło to 28 razy. Statyczne ISOK niepotrzebnie odcina 98 tras, my 72. Mając tylko dane dostępne o 5:01, reguła progów wodowskazu nie widzi żadnego z 44 zalanych odcinków, a my oznaczamy 36. Gdzie przegrywamy: mapa komórkowa jest dużo słabsza od ISOK (CSI 0,025 wobec 0,241), zamykamy 19% sieci, a 7 z 8 przeoczonych odcinków to mosty.”

### 6. Model biznesowy (`3:50–4:25`, VC)

- **Script:** „Licencja SDK per pojazd lub per region dla platform B2, paczki regionów aktualizowane po każdej zmianie map ISOK lub sieci dróg. Wartość w zwykły dzień: planowanie tras serwisowych w strefach zalewowych, a w kryzysie: działanie bez chmury.”

### 7. Roadmapa (`4:25–4:45`)

- Hourly IMGW feed and upstream wave lag calibrated on more events; LIDAR DTM in towns; more EMS events for calibration; a native mobile SDK (WASM/Kotlin/Swift) sharing the same golden vectors.

### 8. Zespół (`4:45–5:00`)

- **Team (`Startup Tesla`):** names and roles from [team.md](team.md) (filled by hand before `Sun 09:30`).

## 3-Minute Q&A Battlecard

1. **„Czym to się różni od FloodMapp / Google Flood Hub / mapy EMS?”** Those are online services or maps. We ship an offline, embeddable routing engine with explicit uncertainty and a refusal state, which runs on the device.
2. **„Skąd wiecie, że prognoza działa?”** From the pre-registered backtest on real 2024 data with cross-validation between rivers. Numbers and misses: `solution/docs/data.md`. We never say "safe", only "no signal in our data".
3. **„A jeśli wodowskaz padnie?”** Data age widens the uncertainty band; above the limit the status is `UNCERTAIN`, and the router treats the whole P90 band as CAUTION.
4. **„DEM 30 m przy wałach?”** It is a surface model: levee crests act as barriers (spill level), and the breach scenario turns them off inside ISOK breach zones. In towns buildings raise the terrain, which is a known miss: in the primary regime the Nysa cell map has 609 hits vs 7,140 false wet cells, and 7 of the 8 missed flooded edges are bridges (`solution/docs/data.md`).
5. **„Co powstało w 24 h?”** The whole `solution/`: data pipeline, Python engine, backtest, TS SDK, PWA and releases (git history).

## Traceability Checklist

- Every external number above is in [brief.md](../prep/brief.md#approved-claims) or `solution/docs/data.md`.
- Replace every `TBD(data.md)` from the final `mise run backtest` output before `Sun 11:45`; delete a slide line rather than estimate.
- Record a 60 s airplane-mode backup video before the feature freeze (`Sun 09:30`).
