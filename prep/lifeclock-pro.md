# LifeClock Pro + Convoy Link — Specyfikacja Pomysłu (BHL 2026 — Software)

Pełna specyfikacja kandydata #2 z [ideas.md](ideas.md#scoring). Źródła rynkowe, prawne i normatywne są utrzymywane w [data-sources.md](data-sources.md#domain--regulatory-evidence) oraz [brief.md](brief.md#approved-claims); wspólny rdzeń techniczny w [methods.md](methods.md#shared-resilience-architecture); pełny skrypt wystąpienia w [submission/pitch.md](../submission/pitch.md). Tagi twierdzeń zgodne z [ideas.md](ideas.md#claim-tagging).

> **W dwóch zdaniach:** Aplikacja działa w pełni offline na zwykłych telefonach i tabletach personelu: na podstawie wpisanych obwodów budynku, zapasu paliwa oraz opóźnień dostawy z zewnątrz liczy dokładny czas do wyczerpania zasilania i podpowiada technikowi, które niekrytyczne bezpieczniki (np. windy, klimatyzację) wyłączyć ręcznie w rozdzielni, żeby uratować OIOM. Gdy w budynku nie ma internetu ani zasięgu, pracownicy synchronizują swoje zmiany skanując sobie nawzajem malutkie kody QR, a system sam rozstrzyga konflikty zawsze na korzyść najważniejszych oddziałów.

---

## 1. Jaki problem rozwiązujemy?

Kiedy w szpitalu (lub innym obiekcie krytycznym: centrum danych, magazynie chłodniczym, kampusie, schronie) gaśnie prąd i znika internet:

1. **Nikt nie wie dokładnie, ile czasu zostało:** agregaty spalają paliwo nieliniowo, baterie UPS się rozładowują, a zużycie skacze (np. na OIOM-ie podpięto więcej respiratorów lub padł jeden z dwóch agregatów).
2. **Nikt nie wie, co wyłączyć, żeby zyskać najwięcej czasu:** w stresie łatwo odciąć zły obwód albo za późno wyłączyć klimatyzację i windy — przez co paliwo kończy się zanim dojedzie cysterna.
3. **Dostawa paliwa się spóźnia, a budynek o tym nie wie na czas:** na mieście zalało most lub zablokowało ulicę, więc cysterna nie przyjedzie za 8h, tylko za 11h — a obecny plan wystarcza tylko na 7h.
4. **Działy w budynku wchodzą sobie w drogę bez internetu:** maszynownia i OIOM pracują offline, zapisują sprzeczne decyzje (np. obie rezerwują ostatnie 200 L paliwa), a zwykła aplikacja po powrocie sieci nadpisuje cudze dane („kto ostatni, ten wygrywa”).

**Kluczowe dowody rynkowe i prawne (`[confirmed in source]`, pełne linki w [data-sources.md](data-sources.md#domain--regulatory-evidence)):**

- **888 szpitali ogólnych** (`159,9 tys.` łóżek) w Polsce, zużycie energii `500–3000 MWh/rok` (~`7%` budżetu).
- **Deadline KSC/NIS2 (`2027-04-03`):** obowiązek wdrożenia BCP i SZBI dla szpitali `>= 50` osób z osobistą odpowiedzialnością dyrektorów.
- **Iberia Blackout (`2025-04-28`):** ~`167` nadmiarowych zgonów w 48h, brak planu awaryjnego na dużą skalę; **Nysa (`2024-09-15`):** baterie BTS padły w `2–4h`, zalane drogi odcięły paliwo → ewakuacja szpitala; raport **NIK** wykazał identyczne alerty RCB w `11` województwach i `>100` incydentów fałszywych alertów/oszustw.
- **Normy PL:** Rozporządzenie MZ §42 (SZR + UPS `>= 30%` mocy szczytowej), **PN-HD 60364-7-710** (Grupa 2 — OIOM/blok operacyjny: UPS `<= 0,5 s`, agregat `<= 15 s`), zapas paliwa `8–12h` zbiornik dzienny + `24–48h` magazyn.
- **Skuteczność optymalizacji (*Scientific Reports*, 01.2026):** hierarchizacja *Value of Lost Load* zmniejsza Energy Not Supplied o `55–63%`, utrzymując `>95%` ciągłości dla obciążeń krytycznych.

---

## 2. Jak to działa krok po kroku (User Flow)

Aplikacja to lekka **strona webowa PWA** — otwierasz raz na laptopie/tablecie/telefonie, potem działa w **Trybie Samolotowym** bez Wi-Fi i GSM.

### Krok A: Start Zero-Hardware (profil obiektu — np. Szpital Solec, ul. Solec 93 obok The Tides)
- Wgrany profil obiektu (w realnym wdrożeniu wpisywany raz w 15 min z dokumentacji rozdzielni / CSV):
  - **Zasoby:** Paliwo (`1200 L`), Baterie UPS (`80 kWh`), Woda (`5000 L`), Tlen (`400 m³`).
  - **Źródła:** Agregat #1 (sprawny), Agregat #2 (sprawny), UPS.
  - **Obwody z priorytetem (wg PN-HD 60364-7-710):**
    - *Krytyczne (Grupa 2 — zablokowane przed wyłączeniem):* OIOM / Respiratory, Blok Operacyjny, Bank Krwi.
    - *Ważne (można ograniczyć):* Oświetlenie korytarzy, Kuchnia / Sterylizacja.
    - *Niekrytyczne (można wyłączyć od razu):* Windy dla gości, HVAC (klimatyzacja) w biurach, Administracja.
- Ekran pokazuje wielki zegar: **`PRZETRWANIE: 8h 20m`** vs **`DOSTAWA PALIWA ZA: 8h 00m`** (status: **ZIELONY**).

### Krok B: Zdarzenie z zewnątrz (`Convoy Link` — 20% aplikacji)
- Na pasku zdarzeń zewnętrznych wpadają zgłoszenia z trasy cysterny:
  - 3 zduplikowane / fałszywe spamy z jednego niezweryfikowanego źródła → **Trust Engine** odrzuca je jako *Spam / Niewiarygodne*.
  - 1 zweryfikowane zgłoszenie (służby / min. 3 niezależne źródła): *„Zalany most — objazd +3h”* → **Convoy ETA przesuwa się z `8h` na `11h`**.
- Główny zegar zmienia kolor na **CZERWONY**: `Zostało: 8h 20m` vs `Dostawa: 11h 00m` → **Brakuje 2h 40m (OIOM zgaśnie przed dostawą!)**.

### Krok C: Optymalizacja jednym kliknięciem + symulator „Co jeśli”
- Operator klika duży przycisk **`[ZAPROPONUJ PLAN PRZETRWANIA]`**.
- **Load-Shedding Solver** wylicza konkretną checklistę wykonawczą:
  1. Rozdzielnia RG-2 → wyłącz *HVAC skrzydło B* (`+2h 10m`)
  2. Rozdzielnia RG-1 → wyłącz *Windy dla gości* (`+1h 20m`)
  3. Ogranicz *Oświetlenie korytarzy do 50%* (`+1h 05m`)
- Po zatwierdzeniu zegar przeskakuje z `8h 20m` na **ZIELONE `12h 55m`** (`+1h 55m` bezpiecznego zapasu po ETA cysterny).
- Przyciski **„Co jeśli”** (np. *„Padł Agregat #2”*, *„+5 respiratorów na OIOM”*) pozwalają przetestować awarię na żywo w 1 sekundę.

### Krok D: Praca wielu osób offline + QR Courier + Semantic Priority CRDT
- Dwie osoby w budynku (**Maszynownia** na tablecie A i **OIOM** na tablecie B) pracują **bez internetu** (dwa okna lub dwa telefony w Trybie Samolotowym).
- Obie jednocześnie rezerwują ostatnie `200 L` paliwa (Maszynownia: dogrzewanie; OIOM: dodatkowy agregat dla respiratorów).
- Synchronizacja odbywa się po powrocie sieci **albo przez zeskanowanie kodu QR z ekranu na ekran** (cel wydajnościowy `[hypothesis]` do zmierzenia w `solution/`: pakiet delta `<100 B` zamiast kilku KB JSON).
- **Semantic Priority CRDT** wykrywa konflikt (*„Próba wydania 400 L przy stanie 200 L”*), **automatycznie przyznaje paliwo OIOM-owi** (wyższy priorytet *Value-of-Lost-Load*), odrzuca dogrzewanie i zapisuje jawny wpis w logu audytowym obu urządzeń.

---

## 3. Architektura techniczna — zero „fugazi” (działa w KAŻDYM budynku)

Szczegóły wspólnej warstwy odpornościowej i metryk bazowych: [methods.md](methods.md#shared-resilience-architecture).

### A. Model 3 poziomów danych (bez drogiego IoT na start)
- **Poziom 0 — „Zero-Hardware” (działa w 100% budynków od Dnia 1, cel prototypu BHL):** każdy szpital ma schemat jednokreskowy rozdzielni, wykaz obwodów Grupy 2, tabliczkę znamionową agregatu (moc i spalanie w L/h z karty katalogowej producenta) oraz pojemność zbiornika. Wpisuje się to raz przy wdrożeniu (lub import z CSV). W awarii technik wklepuje odczyt ze wskaźnika paliwa/kW co 30–60 min w 2 tapnięciach.
- **Poziom 1 — „Read-Only” Modbus / BACnet (etap 2 po hackathonie):** przemysłowe agregaty (Caterpillar, Perkins, Fogo, SDMO) i UPS-y mają port Modbus. Lokalny agent (np. Raspberry Pi za ~300 zł) **tylko czyta** (read-only — zero ryzyka wyłączenia prądu przez błąd w sofcie) poziom paliwa i obciążenie po lokalnym LAN-ie.
- **Poziom 2 — Pełny BMS:** opcjonalnie dla nowych obiektów, nigdy jako warunek działania produktu.

### B. Kto fizycznie wyłącza bezpieczniki? („Human-in-the-Loop”)
Żaden szpital ani ubezpieczyciel nie pozwoli obcej aplikacji zdalnie odcinać rozdzielni głównej. System działa jako **cyfrowy runbook i wspomaganie decyzji**: wskazuje konkretny wyłącznik (np. `RG-2 / Q14`), technik fizycznie go zrzuca i klika **`[WYKONANO]`**, co zapisuje audytowalny log (kto, kiedy, jaki zysk czasowy).

### C. 3 warstwy łączności bez internetu i GSM
1. **Lokalny LAN / Wi-Fi na małym UPS-ie (~200 zł):** działa wewnątrz budynku przez kilkanaście godzin mimo awarii światłowodu i masztów GSM.
2. **QR Courier Bridge (gdy padnie nawet Wi-Fi / w piwnicy bez zasięgu):** kompaktowa paczka zmian wyświetlana jako kod QR i skanowana kamerą w przeglądarce — działa na każdym Androidzie i iPhonie bez instalacji aplikacji i bez dodatkowego sprzętu (LoRa/Bluetooth).
3. **Słabe łącze 2G/EDGE:** kilkudziesięciobajtowe delty przechodzą nawet przez przeciążoną sieć po chwilowym powrocie sygnału.

---

## 4. Wyniki wstępnego backtestu i uczciwe ograniczenia

Prototyp i deterministyczny backtest działają w `examples/demo-starter` (`uv run --locked python -m demo_api.analyses.lifeclock.backtest`, `n = 12` syntetycznych scenariuszy, zweryfikowane `2026-12-05`). Są to deterministyczne testy prototypu (`[verified in code/data]`), a nie dane terenowe ani zatwierdzone twierdzenia w [brief.md](brief.md#approved-claims). Baseline to liniowe skalowanie spalania, reguła zrzutu wszystkiego poza Grupą 2 oraz rozstrzyganie konfliktów *Last-Write-Wins*:

| Metryka | `n` | Baseline | **LifeClock** |
|---|---:|---:|---:|
| MAE prognozy `Time-to-Zero` vs symulacja 1-min (min) | 12 | 14.9 | **9.8** |
| Niebezpieczne zawyżenia `Time-to-Zero` (`> +15 min`) | 12 | 1/12 | **2/12** |
| Plany dotrzymujące do przyjazdu konwoju (przypadki wykonalne) | 11 | 11/11 | **10/11** |
| Utrzymana użyteczność niekrytyczna (przypadki wykonalne, śr.) | 11 | 9.1% | **51.6%** |
| Rezerwacje paliwa Grupy 2 spełnione w pełni (pule sporne) | 4 | 2/5 (`40%`) | **4/5 (`80%`)** |

### Uczciwe ograniczenia (Honest misses — `[verified in code/data]`)

- **`worn-engine`:** prognoza TTZ zawyżona o `+33 min` (vs `27 min` baseline), bo krzywa katalogowa nie uwzględnia `10%` zużycia wtryskiwaczy agregatu.
- **`zero-margin`:** prognoza TTZ zawyżona o `+20 min` (vs `14 min` baseline) i plan spóźnia się na konwój w symulacji 1-min o `23 min` (`0 min` zapasu przy `6%` starzeniu silnika).
- **`oversized-genset`:** dwie równoczesne rezerwacje Grupy 2 przekraczają pulę paliwa; OIOM dostaje za mało mimo priorytetyzacji.
- **`small-clinic`:** resolver priorytetowy głodzi `machine_room` do `0 L`, gdzie LWW przydzieliłoby jej paliwo.
- **`impossible`:** scenariusz fizycznie niewykonalny (`1342 min` maks. przy zrzucie wszystkiego vs konwój `2400 min`) — obie metody nie dowożą obiektu, LifeClock sygnalizuje deficyt wcześniej.

---

## 5. Podział prac na 3 osoby (gdy ten kandydat wejdzie do `solution/`)

| Rola | Zakres w kodzie (`solution/`) | Główne dostarczalne elementy |
|---|---|---|
| **Osoba 1 — Silnik obliczeniowy + Filtr** | Model zasobów, symulator `Time-to-Zero` (krok 15 min), Load-Shedding Solver (ochrona Grupy 2), filtr `Convoy Link` | Deterministyczne funkcje + testy jednostkowe offline |
| **Osoba 2 — Warstwa Offline, CRDT i QR** | Service Worker, `IndexedDB`, `PN-Counter` + `LWW-Element-Set` + Semantic Priority Resolver, kompresja delt + licznik bajtów, kodowanie/skanowanie QR + lekki sync endpoint | Działający tryb samolotowy, testy zbieżności i konfliktów CRDT, działający transfer QR |
| **Osoba 3 — UI Kryzysowy, Demo i Raport** | Wysokokontrastowy tryb OLED (AAA, mało kliknięć), ekran główny (Zegar + Wykres + Obwody + Convoy Link + Log konfliktów), 1-klik eksport raportu audytowego, deploy na darmowy hosting, deck przed `11:45` | Dopracowane demo pod 20% UX, hosting publiczny (§4 ust. 3), gotowa prezentacja |

---

## 6. Model biznesowy, sprzedaż i dopasowanie do Jury

- **Użytkownik:** dyrektor techniczny, technik w maszynowni, oddziałowa / koordynator OIOM-u.
- **Kupujący:** `888` szpitali ogólnych w Polsce (`[confirmed in source]`), prywatne kliniki, małe centra danych, magazyny chłodnicze.
- **Peacetime ROI (dlaczego płacą w zwykły wtorek):**
  1. Wdrożenie w 15 min bez sprzętu (*Zero-Hardware*).
  2. Twardy deadline **KSC/NIS2 (`2027-04-03`)** — 1 klik generuje raport z ćwiczeń bez wyłączania prądu w szpitalu.
  3. Etap 2 (*peak-shaving*): przy rachunkach za prąd sięgających ~`7%` budżetu szpitala (`[confirmed in source]`), ten sam model obciążeń obniża koszty energii przed jakimkolwiek kryzysem (`[hypothesis]` do walidacji w pilotażu).
- **Land-and-Expand:** Faza 1 — B2B SaaS dla szpitali/klinik/data center (`3 000–6 000 zł/mies.` `[hypothesis]`); Faza 2 — ekspansja na powiatowe sztaby kryzysowe (`PulseGrid`) w oparciu o budżet OLiOC (`33,9 mld zł` `[confirmed in source]`).
- **Kryteria BHL 2026 ([event.md](event.md#judging)):**
  - *Innowacyjność (30%):* Solver PN-HD 60364-7-710 + Semantic Priority CRDT + Trust Engine w Convoy Link.
  - *Inżynieria odpornościowa (20%):* 100% offline PWA, QR Courier, licznik bajtów, OLED Battery Saver.
  - *Praktyczne zastosowanie (20%):* Pełna pętla od alertu/odczytu po akcję technika i 1-klik raport NIS2.
  - *Design i UX (20%):* Kontrast AAA, wielki zegar przetrwania, 1-klik optymalizacja bez instrukcji.
  - *Kompletność (10%):* Deterministyczne konflikty CRDT, darmowy hosting, Zero-Hardware onboarding.

---

## 7. Szybki test falsyfikacji (Go/No-Go < 60 min)

Zgodnie z [ideas.md](ideas.md#falsification-standard-candidate-card-template):
- **Status:** **`hypothesis`** — wstępny backtest prototypu w `examples/demo-starter` (`uv run --locked python -m demo_api.analyses.lifeclock.backtest`, `n=12`, `[verified in code/data]`) wyraźnie poprawia MAE prognozy (`9.8` vs `14.9 min`), użyteczność niekrytyczną (`51.6%` vs `9.1%`) i ochronę paliwa Grupy 2 (`4/5` vs `2/5`), ale gubi `1/11` wykonalnych przypadków przez brak konserwatywnego marginesu zużycia silnika.
- **Test przed wejściem do `solution/` (< 60 min):** Dodać konserwatywny derating spalania / margines bezpieczeństwa oraz kalibrację na bieżąco w solverze i powtórzyć `uv run --locked python -m demo_api.analyses.lifeclock.backtest` — próg zaliczenia: plany dotrzymujące do konwoju `11/11`, niebezpieczne zawyżenia `<= 1/12`, stosunek MAE `<= 0.70`, deterministyczne scalanie CRDT konfliktu `200 L` na korzyść OIOM z paczką `< 100 B` oraz fizyczny odczyt kodu QR `< 2 s` w Trybie Samolotowym.
