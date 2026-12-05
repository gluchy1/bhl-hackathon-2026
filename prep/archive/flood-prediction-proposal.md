# Propozycja implementacji MVP: Offline-First Predykcja Powodziowa i Ekspozycja CER

> **Status:** Propozycja architektury i specyfikacji implementacyjnej (ustalona w `/grill-me`, 2026-12-05) — gotowa do akceptacji zespołu i równoległej implementacji przez ludzi oraz agentów w `solution/`.
>
> **Powiązane dokumenty (nie duplikować faktów — linkować):** [event.md](../event.md#judging) (kryteria `30/20/20/20/10` i deadline'y), [brief.md](../brief.md#approved-claims) (zatwierdzone fakty i niezmienniki), [methods.md](../methods.md) (wspólne wzorce odpornościowe), [validation.md](../validation.md) (standard backtestu), [data-sources.md](../data-sources.md), [plan.md](../plan.md#hackathon-schedule), [research/07-cer-prior-art-and-pitch-notes.md](../research/07-cer-prior-art-and-pitch-notes.md) (CER, prior art, `EMSR756`), [research/idea-tests/blockchain.md](../research/idea-tests/blockchain.md) (wariant krypto bez konsensusu), [research/idea-tests/pieczec.md](../research/idea-tests/pieczec.md) i [research/idea-tests/handoff.md](../research/idea-tests/handoff.md) (limity QR / iOS Safari), [data-ledger.md](../../submission/data-ledger.md).

---

## 1. Zakres i twarde decyzje projektowe

**Cel w 1 zdaniu:** Uniwersalne, w 100% offline narzędzie predykcji powodziowej dla sztabów kryzysowych (PCZK/gmina), hydrologów dyżurnych i operatorów infrastruktury krytycznej (CER), które łączy pre-bundlowane **Paczki Regionu** (`HAND` + `ISOK` + historyczny ślad satelitarny `Copernicus EMSR756` + obiekty `CER`) z rozproszoną **asymilacją podpisanych (Ed25519) obserwacji terenowych** przez QR / CRDT, prognozując zasięg i głębokość wody na `T+0 / +6h / +12h / +24h` z pasmem niepewności `P10/P50/P90` oraz kaskadowe okno zagrożenia obiektów krytycznych.

### Co JEST w zakresie (In-Scope — P0)

- **100% skupienia na predykcji powodziowej offline** (głębia merytoryczna i naukowa zamiast rozmytego zakresu).
- **Uniwersalny silnik + architektura „Paczek Regionu” (`< 5 MB` / region):** silnik nie ma zakodowanego na sztywno żadnego miasta; na hackathon dostarczamy **2 gotowe paczki offline**:
  1. `nysa-2024` (Dolny Śląsk / Nysa–Kłodzko, wrzesień 2024) — **naukowy benchmark, kalibracja i twardy hindcast** wobec realnych wektorów satelitarnych `Copernicus EMSR756`.
  2. `warszawa-powisle` (Warszawa / Wisła — okolice The Tides i Szpitala Solec) — **dowód przenośności silnika** (przełączanie w UI bez hardcodingu) + lokalny kontekst demo.
- **Interaktywna mapa offline na osi czasu (`T+0 / +6h / +12h / +24h`)** z pasmem niepewności (`P10 / P50 / P90`), porównywarką warstw (*ISOK bazowy* vs *Satelita 2024* vs *Prognoza skorygowana*), suwakami **„What-If”** (tempo przyrostu wody, wymuszenie opadu, przerwanie wału) i jawnym stanem **`NIEPEWNE / BRAK DANYCH`**.
- **Pełna asymilacja danych terenowych offline + rozwiązywanie konfliktów:** 2 urządzenia w trybie samolotowym wprowadzają podpisane (Ed25519) obserwacje (`< 150 B` w Base45 QR lub sync przez lokalny relay po powrocie sieci) → CRDT + filtr anomalii fizycznych scalają odczyty i wyświetlają **Conflict Audit Diff** na mapie prognozy.
- **Minimalna warstwa krypto:** wyłącznie podpisy **Ed25519** (`RFC 8032`, reużycie [crypto.py](../../examples/demo-starter/src/demo_api/analyses/tarczapass/crypto.py) `[verified in code/data]`) + wbudowany klucz główny w paczce PWA + krótki `TTL` (≤ 6h) i numer sekwencji `seq` — **bez łańcucha hashy, bez pokwitowań i bez buzzwordu „blockchain”** (zgodnie z [blockchain.md](../research/idea-tests/blockchain.md) `[confirmed in source]`).
- **Warstwa CER (Dz.U. 2026 poz. 815 / Dyrektywa 2022/2557 Art. 12(2)):** katalog obiektów krytycznych (`hospital`, `substation`, `waterworks`, `bridge`) z `Time-to-Inundation`, prosty graf zależności międzysektorowych (np. `Podstacja -> Szpital`) oraz 1-klikowy eksport raportu A4 (`@media print`) jako wsad do oceny ryzyka art. 6zt `[confirmed in source]`.

### Czego świadomie NIE robimy w MVP (Out-of-Scope)

- **Żadnych planów ucieczki ani aplikacji B2C dla „szarego człowieka”** (zero routingu ewakuacyjnego A\* w tym MVP — może wejść w kolejnym etapie roadmapy).
- **Żadnego konsensusu blockchain / P2P tokenów / IPFS** (psują się przy partycji sieci).
- **Żadnego „live satellite feed” w trybie samolotowym** — mówimy wprost, że satelity mają `17–19h` opóźnienia ([07 §4](../research/07-cer-prior-art-and-pitch-notes.md#4-evidence-usable-in-the-pitch) `[confirmed in source]`) i służą jako historyczna baza kalibracyjno-walidacyjna, a w kryzysie model aktualizują lokalne obserwacje.
- **Żadnych zewnętrznych kafelków mapowych (OSM/Mapbox tiles) w runtime** — mapa działa w 100% z pre-bundlowanych wektorów i siatki.

---

## 2. Architektura naukowa silnika predykcji (4 warstwy, `< 20 ms` offline)

Zamiast nieobronnego na 1 powodzi „AI black-box” albo ciężkich 2D równań Saint-Venanta (godziny obliczeń na klastrze), implementujemy **fizycznie ugruntowany model hybrydowy** (klasa metod operacyjnych pokrewna NOAA *National Water Model* HAND flood mapping), rozbity na 4 deterministyczne warstwy o identycznym wyniku w Pythonie i TypeScript (`|h_py - h_ts| < 1e-4 m`).

### Warstwa 1: Statyczna geometria `HAND` + priory `ISOK` i `EMSR756` (pre-komputowane w Paczce Regionu)

- **Siatka `HAND` (*Height Above Nearest Drainage*):** dla siatki komórek regionu (zalecane `120×120` do `160×160`, rozdzielczość ok. `30–50 m`, zakodowana jako `Uint16` w centymetrach → `< 50 KB` po gzip) wyliczamy w Pythonie raz dla regionu wysokość każdej komórki względem najbliższego punktu koryta rzeki (`Copernicus DEM 30m` / `GUGiK NMT`).
- **Maski `ISOK` (Wody Polskie):** per komórka przypisujemy przynależność do stref `Q10%`, `Q1%`, `Q0.2%` oraz flagę strefy chronionej wałem / scenariusza przerwania wału (`levee_protected`, `breach_zone`).
- **Kalibracja o historyczny ślad satelitarny (`EMSR756`):** czysty HAND na DEM 30 m nie odwzorowuje wąskich wałów i lokalnych przepustów. W pipeline'ie wyliczamy statyczny offset kalibracyjny per komórka $\delta_{\text{cal}}(x, y)$ z nałożenia `ISOK` i historycznego poligonu `EMSR756` (dla regionów z historią; `0` dla regionów bez historii, co jest jawnie oznaczone w metadanych paczki).

### Warstwa 2: Propagacja fali i niepewność (`T+0 / +6h / +12h / +24h`, kwantyle `P10 / P50 / P90`)

Dla każdej stacji wodowskazowej $i$ estymujemy poziom zwierciadła wody $\hat{W}_i(t + \Delta t)$ na podstawie:

- aktualnego poziomu $H_i(t)$,
- wygładzonego tempa przyrostu $\dot{H}_i(t)$ z tłumieniem wykładniczym $e^{-\lambda s}$ (zapobiega nierealistycznej ucieczce ekstrapolacji przy `+24h`),
- opóźnionego dopływu ze stacji w górze rzeki $H_{\text{up}}(t + \Delta t - \tau_{u \to i})$ z czasem dolotu fali $\tau_{u \to i}$,
- parametru scenariusza `What-If` (modyfikator przyrostu/opadu oraz przełącznik przerwania wału w zdefiniowanym sektorze znoszący barierę `levee_protected`):

```text
W_hat_i(t + dt) = H_i(t)
                + integral_0^dt [ H_dot_i(t) * exp(-lambda * s) ] ds
                + alpha_u * delta_H_up(t + dt - tau_u)
                + delta_whatif(dt)
```

Niepewność rośnie z horyzontem prognozy i wiekiem ostatniego pomiaru:

```text
sigma(dt, age) = sqrt(sigma_dem^2 + sigma_trend^2 * (dt / 6h) + sigma_age^2 * (age / 6h))

W_P10 = W_hat - 1.28 * sigma   (pewny zalew / wariant optymistyczny)
W_P50 = W_hat                  (wariant bazowy)
W_P90 = W_hat + 1.28 * sigma   (pasmo ostrożności dla obiektów CER)
```

- **Jawny stan wstrzymania (`ABSTAIN / UNCERTAIN`):** gdy `age > TTL` (domyślnie `6h`) lub `sigma > sigma_max` (np. `1.5 m`), UI wyświetla wyraźny baner `NIEPEWNE / BRAK ŚWIEŻYCH POMIARÓW` zamiast udawać precyzyjną linię wody (wymóg [methods.md](../methods.md)).

### Warstwa 3: Asymilacja obserwacji offline, Ed25519 i rozwiązywanie konfliktów

Gdy padają automatyczne stacje IMGW/LSOP (udokumentowane w audycie NIK D/25/507 `[confirmed in source]`), urządzenia w terenie wprowadzają lokalne pomiary:

- **Typy obserwacji:** `gauge_reading` (ręczny odczyt wodowskazu w cm), `water_depth` (zaobserwowana głębokość wody w punkcie `(lat, lon)`), `levee_breach` (potwierdzone przelanie/przerwanie wału w sektorze), `sensor_fault` (oznaczenie uszkodzonej stacji).
- **Weryfikacja kryptograficzna offline:** każdy rekord podpisany jest `Ed25519` (klucz główny wbudowany w kod PWA — mitygacja czyszczenia `IndexedDB` przez iOS Safari wg [pieczec.md](../research/idea-tests/pieczec.md) `[confirmed in source]`). Niepoprawny podpis → natychmiastowe odrzucenie (`REJECTED_INVALID_SIG`), nigdy nie wpływa na mapę.
- **Bramka fizyczna i rozwiązywanie konfliktów (CRDT + Plausibility Gate):**
  1. Rejestr obserwacji to **G-Set CRDT** (unia zbiorów po unikalnym `obs_id = hash(issuer_id, seq)` — deterministyczna zbieżność dla dowolnej kolejności synchronizacji).
  2. **Plausibility Gate:** odczyt łamiący fizyczne maksimum przyrostu cieku (`|dH/dt| > v_max`, np. `> 120 cm/h` bez potwierdzonego zdarzenia `levee_breach`) zostaje oznaczony jako `CONFLICT_ANOMALY` i wykluczony z korekty pola wody.
  3. **Priorytet ról przy sprzecznych odczytach dla tej samej stacji/okna czasu:** `duty_hydrologist (3) > field_patrol (2) > automated_gauge (1)`; przy równej roli wygrywa nowszy `ts` (z tie-breakerem po `obs_id`).
  4. **Conflict Audit Diff:** po każdym merge (QR lub reconnect) UI pokazuje listę rozwiązanych konfliktów oraz **różnicę na mapie** (`delta_area_km2`, przesunięcie `TTI` obiektów CER przed vs po scaleniu).
- **Lokalna korekta pola wody:** zaakceptowane obserwacje generują płynną poprawkę `delta_W_assim(x, y)` jądrem Gaussa (IDW z promieniem wpływu `R_km`, ważoną wiarygodnością roli). Finalna głębokość w komórce `(x, y)` dla kwantyla `q in {P10, P50, P90}`:

```text
h_q(x, y, dt) = max(0, W_q(x, y, dt) + delta_W_assim(x, y) + delta_cal(x, y) - HAND(x, y) - levee_barrier(x, y))
```

### Warstwa 4: Kaskada obiektów krytycznych CER (Art. 12(2))

Dla każdego obiektu `v` w katalogu CER paczki regionu (`hospital`, `substation`, `waterworks`, `bridge`):

1. **Bezpośrednie `Time-to-Inundation` (`TTI_direct`):** najwcześniejszy krok `dt in {0, 6, 12, 24}h`, w którym `h_P50(v) >= d_crit(v)` (oraz analogicznie pasmo ostrożności `TTI_P90`).
2. **Propagacja po grafie zależności `G_CER = (V, E_dep)`:** jeśli obiekt `u` (np. `GPZ / Podstacja`) ma `TTI(u) < infinity`, a istnieje krawędź `(u -> v, type="power" | "water" | "access")`, obiekt `v` (np. `Szpital`) otrzymuje status **`INDIRECT_RISK`** z czasem `TTI_indirect(v) = min(TTI_direct(v), TTI(u))` i jawnym powodem (np. *„utrata zasilania z podstacji X za ~6h”*).
3. **Artefakt wdrożeniowy:** przycisk `Drukuj raport CER (A4)` (`@media print`, zero zewnętrznych zasobów) generuje zwięzły dokument oceny ekspozycji pod Art. 6zt / 12(2) ustawy CER.

---

## 3. Kontrakty danych i struktura `solution/` (dla równoległych agentów)

Aby 3 strumienie (ludzie lub agenci) mogły pracować równolegle bez konfliktów w Git, poniższe kontrakty są **wspólnym interfejsem** — nie zmieniać ich bez uzgodnienia i aktualizacji złotych testów.

### Układ katalogów `solution/`

```text
solution/
├── AGENTS.md                        # Krótkie reguły lokalne (<= 12 linii!)
├── mise.toml                        # Zadania: dev, test (extends py:test), fmt, backtest, build-packs
├── pyproject.toml                   # Zależności Python (uv)
├── data/                            # [Git-ignored] Surowe pobrane pliki GIS (DEM, ISOK, EMSR756)
├── demo-data/                       # [Git LFS / repo] Lekkie spakowane paczki offline (< 5 MB)
├── docs/
│   └── data.md                      # Jedyne źródło zweryfikowanych liczb z backtestu
├── data_pipeline/                   # [Strumień 1] Pobieranie i budowa RegionPack
│   ├── build_pack.py                # CLI: generuje paczkę JSON/bin dla dowolnego bboxa
│   ├── hand.py                      # Obliczanie siatki HAND z DEM
│   └── sources/                     # Parsery EMSR756, ISOK, IMGW, OSM CER
├── engine/                          # [Strumień 1] Referencyjny silnik Python + backtest
│   ├── model.py                     # Warstwy 1–4 (identyczna matematyka jak TS)
│   ├── assimilation.py              # G-Set CRDT, Plausibility Gate, konflikt/diff
│   ├── crypto.py                    # Ed25519 + Base45 (z tarczapass/crypto.py)
│   └── backtest.py                  # Hindcast 2024: B0/B1/B2 vs Kandydat
├── relay/                           # [Strumień 2] Lekki FastAPI sync relay (CRDT delta)
│   └── app.py
├── tests/                           # [Strumień 1 + 2] pytest + złote wektory dla TS
│   ├── fixtures/
│   │   └── golden_vectors.json      # Wspólny kontrakt Python <-> TypeScript
│   ├── test_engine.py
│   ├── test_assimilation.py
│   └── test_backtest.py
└── web/                             # [Strumień 2 + 3] React + Vite + vite-plugin-pwa
    ├── public/packs/                # Pre-bundlowane paczki (kopia z demo-data/): nysa-2024.json, warszawa-powisle.json
    └── src/
        ├── core/                    # [Strumień 2] Port TS silnika, WebCrypto Ed25519, CRDT, QR, IndexedDB
        ├── map/                     # [Strumień 3] Leaflet bez kafelków + Canvas depth overlay
        └── ui/                      # [Strumień 3] Timeline, What-If, CER table, Audit Diff, @media print
```

### Kluczowe kontrakty JSON / binarny (v1)

#### 1. `RegionPack` (`web/public/packs/<region_id>.json`, `< 5 MB` przed gzip, `< 1.5 MB` po gzip)

```json
{
  "schema_version": 1,
  "region_id": "nysa-2024",
  "name": "Nysa / Kłodzko (benchmark 2024)",
  "bbox": [17.28, 50.44, 17.39, 50.51],
  "grid": {
    "rows": 140,
    "cols": 140,
    "cell_size_m": 40,
    "hand_cm_b64": "<base64 Uint16Array>",
    "cal_offset_cm_b64": "<base64 Int16Array>",
    "isok_mask_b64": "<base64 Uint8Array: bit0=Q10, bit1=Q1, bit2=Q02, bit3=levee, bit4=breach>",
    "ems_2024_mask_b64": "<base64 Uint8Array: 0|1 (optional, null if no historical flood)>"
  },
  "gauges": [
    {
      "id": "imgw-nysa",
      "name": "Nysa (Nysa Kłodzka)",
      "lat": 50.473,
      "lon": 17.334,
      "alarm_cm": 310,
      "baseline_cm": 180,
      "upstream_id": "imgw-klodzko",
      "lag_hours": 4.5,
      "alpha_upstream": 0.65,
      "initial_level_cm": 295,
      "initial_rate_cm_h": 18.0,
      "initial_ts": 1726336800
    }
  ],
  "cer_assets": [
    {
      "id": "cer-gpz-nysa",
      "name": "GPZ Nysa (Podstacja 110kV)",
      "kind": "substation",
      "lat": 50.475,
      "lon": 17.338,
      "d_crit_cm": 30,
      "depends_on": []
    },
    {
      "id": "cer-hosp-nysa",
      "name": "Szpital Powiatowy w Nysie",
      "kind": "hospital",
      "lat": 50.471,
      "lon": 17.332,
      "d_crit_cm": 25,
      "depends_on": [{ "asset_id": "cer-gpz-nysa", "edge_type": "power" }]
    }
  ],
  "vectors": {
    "rivers": { "type": "FeatureCollection", "features": [] },
    "roads": { "type": "FeatureCollection", "features": [] },
    "levees": { "type": "FeatureCollection", "features": [] }
  },
  "provenance": {
    "sources": ["Copernicus DEM 30m", "ISOK Wody Polskie", "Copernicus EMSR756", "OSM"],
    "built_at": "2026-12-05T22:00:00Z",
    "has_satellite_calibration": true
  }
}
```

#### 2. `ObservationPacket` (pakiet binarny + Base45 do QR, cel: **`<= 150 B`** przed Base45 → statyczny QR ≤ v11)

- **Pola w payloadzie binarnym (big-endian, 46–64 B przed podpisem + 64 B Ed25519 = `110–128 B`):**
  - `version` (1 B) | `kind` (1 B: `gauge_reading=1`, `water_depth=2`, `levee_breach=3`, `sensor_fault=4`) | `role` (1 B: `1=gauge`, `2=patrol`, `3=hydrologist`) | `flags` (1 B)
  - `issuer_id` (4 B) | `seq` (4 B) | `ts` (4 B unix s) | `ttl_s` (2 B, max `21600` = 6h)
  - `lat_e5` (4 B signed int) | `lon_e5` (4 B signed int) | `value_cm` (2 B signed int) | `target_idx` (2 B: indeks wodowskazu lub sektora)
  - `signature` (64 B Ed25519)
- **Kodowanie QR:** `Base45` (`RFC 9285`, tryb alfanumeryczny QR).
- **Weryfikacja iOS/Android ([handoff.md](../research/idea-tests/handoff.md) `[confirmed in source]`):**
  - `Web Crypto Ed25519` (Chrome 137+, Safari 17+, Firefox 129+) z automatycznym fallbackiem na `@noble/ed25519`.
  - Skaner QR: `ZXing-WASM` / `jsQR` (bo `BarcodeDetector` jest wyłączony na iOS Safari) + **fallback ręcznego krótkiego kodu** (kopiuj/wklej Base45) na wypadek słabego oświetlenia na scenie.
  - Klucz publiczny root jest **wbudowany w bundlu JS** (nie tylko w `IndexedDB`, by uniknąć eksmisji Safari).

---

## 4. Wymagania mapy offline i UX (20% oceny)

1. **Mapa bez tile-serverów:** Leaflet z `L.CRS.EPSG3857` (bez `L.tileLayer`!) renderujący:
   - warstwę bazową: pre-bundlowane wektory `OSM` (rzeki, główne drogi, granice, wały) z `RegionPack.vectors`,
   - warstwę głębokości wody: pojedynczy `<canvas>` (`L.imageOverlay` lub `CanvasLayer`) rysowany w `< 16 ms` przy każdym ruchu suwaka czasu / `What-If`:
     - ciemny niebieski: `P10` (pewny zalew),
     - średni cyjan/niebieski: `P50` (prognoza bazowa),
     - półprzezroczysty bursztyn/kreskowanie: `P90` (pasmo niepewności),
   - warstwę porównawczą (toggle): kontur `ISOK Q1%` vs historyczny ślad satelitarny `EMSR756` (2024) vs bieżąca prognoza,
   - markery obiektów **CER** (zielony = bezpieczny, żółty = ryzyko pośrednie/P90, czerwony = bezpośrednie zalanie z licznikiem `TTI`).
2. **Układ ekranu pod stres (OLED Dark Mode, kontrast AAA):**
   - **Góra:** przełącznik `Paczki Regionu` (`Nysa 2024` / `Warszawa Powiśle`), badge stanu sieci (`OFFLINE — TRYB SAMOLOTOWY`), wskaźnik wieku danych i przycisk `Drukuj raport CER (A4)`.
   - **Środek (65%):** mapa + suwak osi czasu (`T+0`, `+6h`, `+12h`, `+24h`) + przełącznik warstw (`Prognoza` / `ISOK` / `Satelita 2024`).
   - **Panel prawy (35%, zakładki):**
     1. **Obiekty CER:** posortowane po najkrótszym `TTI`, z widocznym łańcuchem kaskady (`Podstacja → Szpital`).
     2. **What-If & Asymilacja:** suwaki (`tempo przyrostu cm/h`, `przerwanie wału`), formularz dodania podpisanej obserwacji terenowej, `Pokaż QR / Skanuj QR`, przycisk `Sync` + **Conflict Audit Diff** + licznik transferu (`B` vs JSON).
3. **Twardy test użyteczności:** pełna ścieżka (odświeżenie w trybie samolotowym → zmiana czasu → dodanie obserwacji → przekazanie QR na 2. urządzenie → wykrycie konfliktu/anomalii → zaktualizowany `TTI` na mapie) działa w `<= 3` tapnięciach bez instrukcji.

---

## 5. Plan falsyfikacji i Backtest (Hindcast 2024)

Wszystkie liczby w prezentacji muszą pochodzić z `solution/docs/data.md` (wygenerowanego przez `mise run backtest`) lub z [brief.md](../brief.md#approved-claims).

### 3 uczciwe baseline'y vs Kandydat

| Metoda | Opis |
|---|---|
| **B0 — Satelita EMS (status quo)** | Oczekiwanie na oficjalną mapę `Copernicus EMSR756` (`17–19h` po przelocie `[confirmed in source]`) |
| **B1 — Statyczny ISOK (`Q1%`)** | Stała mapa strefy powodzi stuletniej bez uwzględnienia bieżącego poziomu wody ani obserwacji terenowych |
| **B2 — Prosta ekstrapolacja LWW** | Liniowa ekstrapolacja poziomu bez `HAND`/kalibracji i bez bramki anomalii (ostatni odczyt zawsze wygrywa) |
| **Kandydat** | `HAND` + `ISOK` + kalibracja + tłumiona propagacja `P10/P50/P90` + asymilacja `Ed25519` + `Plausibility Gate` + `G-Set CRDT` |

### Pre-rejestrowane bramki Go/No-Go `[hypothesis]` (do zweryfikowania w kodzie)

1. **Zasięg przestrzenny (Hindcast `nysa-2024` vs `EMSR756`):** `CSI / F1` Kandydata (P50) wyższe niż `B1` i `B2` w przekroju scenariuszy fal (mniejsza fala, fala 2024, przerwanie wału) oraz `Lead Time >= 12h` względem `B0`.
2. **Bramka bezpieczeństwa CER:** `Recall >= 0.90` w paśmie `P90` dla obiektów faktycznie zagrożonych w 2024 (brak fałszywego uspokajania operatora).
3. **Bramka krypto i anomalii:** `0` zaakceptowanych niepodpisanych/sfałszowanych obserwacji `Ed25519`; `0` zepsutych prognoz po wstrzyknięciu anomalii czujnika (`+400 cm` skok) w porównaniu z `B2`.
4. **Bramka CRDT i wydajności:** `100/100` zbieżnych stanów końcowych dla losowych kolejności partycji/merge; pakiet obserwacji QR `<= 150 B`; czas przeliczenia siatki w przeglądarce `< 50 ms`; rozmiar `RegionPack < 5 MB`.

### Uczciwe ograniczenia (Honest Misses — do jawnego podania jury)

- Model `HAND` jest modelem quasi-statycznym (wysokościowym), **nie zastępuje pełnej hydrodynamiki 2D** w wąskich kanałach, przepustach burzowych i przy cofce kanalizacji.
- Bez aktualizacji lokalnych (brak nowych pomiarów przez `> 6h`) szerokość pasma `P10–P90` rośnie aż do jawnego stanu `NIEPEWNE` — aplikacja celowo odmawia udawania pewności.
- Skradziony klucz `Ed25519` pozostaje ważny offline do momentu dotarcia komunikatu `REVOKE` (ograniczenie strukturalne kryptografii offline udokumentowane w [pieczec.md](../research/idea-tests/pieczec.md) `[confirmed in source]`).
- Na terenach bez historycznego śladu satelitarnego (np. paczka `warszawa-powisle`) kalibracja `EMSR` jest wyłączona (`delta_cal = 0`), o czym informuje interfejs (`provenance.has_satellite_calibration = false`).

---

## 6. Podział na 3 równoległe strumienie i kamienie milowe

> **Zasada repo ([AGENTS.md](../../AGENTS.md)):** Przed startem prac każdy strumień wpisuje swój zakres do [plan.md](../plan.md#active-ownership) i pracuje wyłącznie na swoich plikach/katalogach (na osobnym branchu lub worktree). Każde zewnętrzne źródło danych/API użyte w `solution/` trafia w tym samym PR do [data-ledger.md](../../submission/data-ledger.md).

| Strumień | Własność plików | Kamień milowy 1 (`~02:30`) | Kamień milowy 2 (`~08:30`, przed freeze `09:30`) |
|---|---|---|---|
| **Strumień 1 — Dane GIS + Silnik Python + Backtest** | `solution/data_pipeline/`, `solution/engine/`, `solution/tests/`, `solution/docs/data.md`, `submission/data-ledger.md` | Zbudowane 2 realne paczki (`nysa-2024.json`, `warszawa-powisle.json`) z bezkluczowych źródeł + działający silnik Python + `golden_vectors.json` | Pełny backtest `B0/B1/B2` vs Kandydat (`mise run backtest` green), zweryfikowane liczby wpisane do `solution/docs/data.md` i zaktualizowany `data-ledger.md` |
| **Strumień 2 — Core TS + Krypto/CRDT/QR + Sync Relay** | `solution/web/src/core/`, `solution/relay/` | Port 1:1 silnika w TS przechodzący `golden_vectors.json` (`< 1e-4 m`), `IndexedDB`, `WebCrypto Ed25519` (+ `@noble/ed25519`), `G-Set CRDT` + `Plausibility Gate` | Kodowanie/skanowanie QR (`Base45` + `ZXing-WASM`/`jsQR` + fallback tekstowy), FastAPI sync relay + test na 2 telefonach (Android + iPhone) w trybie samolotowym |
| **Strumień 3 — Mapa offline + UI/UX + Raport CER** | `solution/web/src/map/`, `solution/web/src/ui/`, `solution/web/public/` | Leaflet bez zewnętrznych kafelków + Canvas overlay `P10/P50/P90`, suwak osi czasu (`T+0..+24h`), przełącznik 2 paczek regionów, działający Service Worker PWA | Porównywarka warstw (`Prognoza / ISOK / Satelita 2024`), panel `What-If`, tabela obiektów CER z kaskadą, widok `Conflict Audit Diff`, wydruk A4 `@media print`, OLED dark mode |

### Check-lista integracji przed Feature Freeze (`Nd 09:30`)

1. `mise run fmt && mise run check` oraz `cd solution && mise run backtest` przechodzą na zielono na `main`.
2. Pełny przepływ działa w **trybie samolotowym** na publicznym HTTPS (Cloudflare Pages / GitHub Pages dla kamery QR i WebCrypto) po odświeżeniu strony (`Ctrl+R`).
3. Nagrane zapasowe wideo demo (90 s) i zsynchronizowane liczby między `solution/docs/data.md`, [brief.md](../brief.md#approved-claims) i prezentacją (deadline mailowy prezentacji: **`Nd 11:45`**, [event.md](../event.md#schedule)).
