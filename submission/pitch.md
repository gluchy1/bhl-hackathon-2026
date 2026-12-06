# Pitch Outline

- **Deck link:** TBD (PDF or .pptx, not HTML; email to `katarzyna.kowalska@best.pw.edu.pl` by `Sun 2026-12-06, 12:00`, target 11:45, with the demo video also attached or linked; see [event.md](../prep/event.md#logistics))
- **Time limit:** **5 min presentation + 3 min Q&A** in Polish (preeliminations `Sun 12:00–13:00` judge only the deck + repo, with no table visits; finals `13:30`, see [event.md](../prep/event.md#judging))

Flagship narrative: **B2B2B Offline Flood Engine SDK + 3-zone A\*** ([decision](../prep/brief.md#decisions)). Every number traces to [approved claims](../prep/brief.md#approved-claims) or [data.md](../solution/docs/data.md).

## 5-Minute Script & Slide Plan

### 1. Hook (`0:00–0:35`, Innovation / problem)

- **Visual:** Nysa, 15.09.2024: the EMSR756 flood polygons over the road network.
- **Script:** „15 września 2024, Nysa. Satelita widzi zalane ulice o 5:01, ale mapa Copernicus trafia do ludzi dopiero przed północą. W tym czasie flota kurierska, serwis energetyczny czy karetka jedzie według zwykłej nawigacji, a zasięg GSM pada razem z prądem. Statyczna mapa zagrożenia ISOK odcięłaby z kolei 75 ze 120 testowych tras wewnątrz obszaru EMS, które w rzeczywistości były przejezdne.”

### 2. Problem & kupujący (`0:35–1:10`, Practicality)

- **Visual:** B2 → B3: platforma nawigacyjna / TMS / telematyka → floty logistyczne, kurierskie, serwis terenowy.
- **Script:** „Nie budujemy kolejnej aplikacji alarmowej. Sprzedajemy silnik, który platformy nawigacyjne i systemy flotowe wbudowują u siebie. Dyspozytor floty potrzebuje jednej odpowiedzi: którą trasą wysłać ten konkretny pojazd w najbliższych godzinach, skoro osobówka przejedzie 15 cm wody, a ciężarówka 45 cm. I potrzebuje jej także wtedy, gdy nie ma sieci.”

### 3. Rozwiązanie w 1 zdaniu (`1:10–1:40`, Resilience)

- **Visual:** `RegionPack < 5 MB` → `predictFloodField` → `routeFloodAwareAStar`, z plakietką „0 B network”.
- **Script:** „Offline Flood Engine SDK: paczka regionu poniżej 5 MB z terenem (Copernicus DEM), strefami ISOK i siecią dróg. Na urządzeniu, w trybie samolotowym, liczy prognozę zalania P10/P50/P90 na 24 godziny i trasę A\* świadomą czasu dojazdu, w mniej niż 10 milisekund na laptopie (pomiar w przeglądarce, offline).”

### 4. Live demo, 90 s (`1:40–3:10`, UX + Practicality)

- **Setup:** `mise run preview`, DevTools offline, twarde odświeżenie: aplikacja działa dalej.
- **Krok 1:** Paczka `Nysa 2024`, preset korytarza flotowego. Szara kropkowana linia z czerwonymi segmentami `BLOCKED` (krzyżyki `✕`) to zwykłe najkrótsze A\*: w hipotetycznym scenariuszu demo (`p1`, T+2 h) wjeżdża w odcinki oznaczone `CAUTION` lub `BLOCKED` (metry na karcie wyniku i telemetrii — demo, nie wynik backtestu).
- **Krok 2:** Suwak `+ΔH` i horyzont `T+6h`. Pole prognozy rośnie, a czarna ciągła linia Flood-Aware A\* (z bursztynowym przerywaniem na `CAUTION`) omija wodę kosztem czasu pokazanego na karcie telemetrii (demo, nie wynik backtestu).
- **Krok 3:** Zmiana profilu `Osobowy 15 cm → Ciężarowy 45 cm` zmniejsza odcinki `CAUTION`/`BLOCKED`, a dalsze podniesienie `+ΔH` daje `NO_SAFE_ROUTE` (start lub cel odcięty), czyli jawną odmowę zamiast zgadywania.
- **Krok 4:** Warstwa porównawcza `Satelita EMSR756` (prawda z 2024) na prognozie SDK oraz `Warszawa Powiśle` bez historii powodzi, czyli ten sam silnik na nowym regionie.

### 5. Dowód (`3:10–3:50`, Innovation + Completeness)

- **Visual:** tabela backtestu z `solution/docs/data.md`: B0 naiwne A\* / B1 statyczne ISOK / B2 sam wodowskaz / SDK (walidacja krzyżowa Nysa ↔ Krapkowice).
- **Script:** „Progi zapisaliśmy przed pierwszym uruchomieniem. Wagi uczymy na Nysie i sprawdzamy na Krapkowicach, i odwrotnie — wyłącznie wewnątrz obszaru obserwacji EMS, bez stałej wody. Na 120 testowych trasach nasz silnik ani razu nie wysłał pojazdu w obserwowaną wodę; zwykłe A\* zrobiło to 39 razy. Statyczne ISOK niepotrzebnie odcina 75 tras, my 62. Mając tylko dane dostępne o 5:01, reguła progów wodowskazu nie widzi żadnego z 40 zalanych odcinków, a my oznaczamy 39 (98%). Uczciwe ograniczenia: mapa komórkowa jest słabsza od ISOK (CSI 0,021 wobec 0,241), zamykamy 14,6% ocenianej sieci, a jedyny przeoczony odcinek to lokalne podtopienie poza strefami ISOK w Krapkowicach.”

### 6. Model biznesowy (`3:50–4:25`, VC)

- **Script:** „Licencja SDK per pojazd lub per region dla platform B2, paczki regionów aktualizowane po każdej zmianie map ISOK lub sieci dróg. Wartość w zwykły dzień: planowanie tras serwisowych w strefach zalewowych, a w kryzysie: działanie bez chmury.”

### 7. Roadmapa (`4:25–4:45`)

- Godzinowy feed IMGW i kalibracja opóźnienia fali z górnego biegu na większej liczbie powodzi; numeryczny model terenu LiDAR DTM w miastach; niezależny zbiór walidacyjny (Etap 3) na kolejnym zdarzeniu EMS; natywne SDK mobilne (WASM/Kotlin/Swift) współdzielące te same wektory golden.

### 8. Zespół (`4:45–5:00`)

- **Zespół (`Startup Tesla`):** imiona i role z [team.md](team.md) (uzupełniane ręcznie przed `Sun 09:30`).

## 3-Minute Q&A Battlecard

1. **„Czym to się różni od FloodMapp / Google Flood Hub / mapy EMS?”** Tamte rozwiązania to usługi online albo statyczne mapy. My dostarczamy silnik routingu działający offline na urządzeniu, z jawną niepewnością (`UNCERTAIN`) i stanem odmowy (`NO_SAFE_ROUTE`), gotowy do wbudowania w systemy flotowe i TMS.
2. **„Skąd wiecie, że prognoza działa?”** Z wcześniej zarejestrowanego backtestu na realnych danych z powodzi 2024 z walidacją krzyżową między zlewniami (Nysa ↔ Krapkowice, maska `EMS_AOI` bez stałej wody; szczegóły i ograniczenia w [data.md](../solution/docs/data.md)). Nigdy nie mówimy „bezpiecznie” — wyłącznie „brak sygnału w naszych danych”.
3. **„A jeśli wodowskaz padnie?”** Rosnący wiek odczytu poszerza pasmo niepewności; powyżej progu lub przy braku odczytu status przechodzi w `UNCERTAIN`, krawędzie nigdy nie są twardo blokowane bez pozytywnego przyrostu P50, a cała strefa prawdopodobnego zalania (w tym mosty) trafia do `CAUTION`.
4. **„DEM 30 m przy wałach?”** To model pokrycia terenu (DSM): korony wałów działają jak bariery w algorytmie `spill level`, a scenariusz przerwania wału wyłącza je w strefach `ISOK BREACH`. W miastach budynki zawyżają teren — to znane ograniczenie: w reżimie głównym mapa komórkowa Nysy ma 415 trafień przy 2 330 fałszywie mokrych komórkach, a jedyny przeoczony zalany odcinek drogowy (`krapkowice-2024` #419) leży poza strefami ISOK i prawdopodobnie wynika z lokalnych podtopień ([data.md](../solution/docs/data.md)).
5. **„Co powstało w 24 h?”** Całe `solution/`: pipeline danych dla 3 realnych regionów, referencyjny silnik w Pythonie, backtest walidacji krzyżowej, SDK w TypeScript weryfikowane wektorami golden, offline PWA z Service Workerem oraz automatyczny workflow wydań (pełna historia w Git).
6. **„Czy klient może sam wybrać dowolną lokalizację?”** Dziś: z katalogu paczek. Sandbox przełącza regiony z `packs/index.json`, a nowy region to wpis w `data_pipeline/regions.py` (obszar, wodowskaz IMGW, kafel DEM) i jedno uruchomienie `mise run build-packs` z tych samych otwartych źródeł. Docelowo: **region na żądanie** — platforma B2 zamawia obszar, serwer buduje paczkę (< 5 MB), urządzenie pobiera ją raz i dalej działa w pełni offline. Uczciwie: region bez historycznej powodzi jest „zero-shot” jak Warszawa (kalibracja przejęta z Nysy i Krapkowic, bez lokalnej walidacji).

## Traceability Checklist

- Każda zewnętrzna liczba powyżej znajduje się w [brief.md](../prep/brief.md#approved-claims) lub [data.md](../solution/docs/data.md).
- Nagrać 60-sekundowe zapasowe wideo w trybie samolotowym przed feature freeze (`Sun 09:30`).
