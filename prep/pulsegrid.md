# PulseGrid — Specyfikacja Projektu (BHL 2026 — Software)

> **W dwóch zdaniach:** Wewnątrz szpitala (bez internetu i bez czujników IoT) aplikacja liczy, na ile godzin wystarczy paliwa i prądu, oraz podpowiada technikowi, które niekrytyczne obwody wyłączyć, żeby utrzymać OIOM przy życiu. Na zewnątrz ten sam system — synchronizowany przez szczątkową sieć albo skanowanie kodów QR między telefonami — odsiewa fałszywe zgłoszenia o zablokowanych ulicach i wyznacza na wgranej offline mapie najkrótszą trasę dla cystern do szpitala, któremu czas kończy się najszybciej.

Powiązane źródła prawdy w repo (bez duplikacji): [event.md](event.md#judging) (kryteria i deadline'y), [brief.md](brief.md#approved-claims) (zatwierdzone liczby), [data-sources.md](data-sources.md#domain--regulatory-evidence) (regulacje, incydenty i źródła danych), [methods.md](methods.md#shared-resilience-architecture) (wspólny rdzeń odpornościowy), [pitch.md](../submission/pitch.md) (skrypt 5-min i Q&A).

---

## 1. Problem i kontekst

Podczas blackoutu lub klęski żywiołowej zawodzą jednocześnie **dwa światy, które są wobec siebie kompletnie ślepe**:

1. **Wewnątrz obiektu krytycznego (szpital, schron, stacja uzdatniania wody):**
   - Agregaty palą paliwo, baterie UPS się rozładowują, a zużycie skacze po podpięciu respiratorów lub awarii jednego generatora.
   - Zapas w zbiorniku dziennym wystarcza typowo na `8–12 h` (łączny zapas projektowy `24–48 h`), a norma **PN-HD 60364-7-710** (Grupa 2: OIOM / blok operacyjny) wymaga bezprzerwowego zasilania (UPS `<= 0,5 s`, agregat `<= 15 s`; §42 Rozporządzenia MZ: min. `30%` mocy szczytowej) `[confirmed in source]` ([data-sources.md](data-sources.md#domain--regulatory-evidence)).
   - Personel w stresie nie wie, które niekrytyczne obwody odciąć w pierwszej kolejności ani jak zsynchronizować rezerwacje paliwa między maszynownią a oddziałami bez sieci.
2. **Na zewnątrz (sztab kryzysowy, cysterny z paliwem, służby):**
   - Baterie stacji bazowych GSM (BTS) wytrzymują średnio `2–4 h` (w szczycie paniki padają w kilkadziesiąt minut) `[confirmed in source]`. Chmura i Google Maps przestają działać.
   - Sztab ma ograniczoną liczbę cystern/ekip, dostaje lawinę duplikatów i fałszywych alarmów (w powodzi 2024: >`100` incydentów fałszywych alertów i oszustw, raport NIK wykazał błędy alertów RCB w `11` województwach `[confirmed in source]`), i nie wie, **który szpital gaśnie jako pierwszy** ani którą przejezdną drogą do niego dojechać.

---

## 2. Jak działa PulseGrid — 3 role w jednej aplikacji PWA

Jedna lekka aplikacja **Offline-First PWA** (Service Worker + `IndexedDB`), działająca na zwykłym telefonie/tablecie nawet w pełnym **Trybie Samolotowym**, w wysokokontrastowym trybie ciemnym OLED oszczędzającym baterię.

| Rola / Widok | Kto używa | Zakres akcji (max 2–3 kliknięcia) |
|---|---|---|
| **1. Obiekt (mini-LifeClock)** | Technik w maszynowni, koordynator OIOM, dyrektor techniczny | Widzi wielki zegar **Time-to-Zero** (np. `4h 30m` paliwa), listę obwodów z priorytetami (OIOM zablokowany), klika `[Optymalizuj plan]`, potwierdza fizyczne wyłączenie bezpiecznika i generuje kompaktowy **beacon statusu** (cel: `<100 B` `[hypothesis]`). |
| **2. Teren (Zgłaszający / Kurier)** | Wolontariusz, strażak OSP, kierowca karetki, mieszkaniec | W 2 dużych kliknięciach zgłasza blokadę drogi / zalanie offline. Przy 0% zasięgu działa jako **kurier QR**: skanuje kod ze szpitala i przenosi go na ekran dyspozytora w sztabie. |
| **3. Sztab (Dyspozytor)** | Powiatowe Centrum Zarządzania Kryzysowego (PCZK), operatorzy flot | Widzi **kolejkę obiektów posortowaną po najkrótszym czasie przetrwania** (Szpital Solec `6h 30m` -> **#1 PILNE**), przefiltrowane przez **Trust Engine** zgłoszenia blokad oraz **lokalną mapę offline** z trasą **A\*** omijającą zalane ulice. |

### Scenariusz 90-sekundowego demo na żywo (okolice The Tides i Szpitala Solec, ul. Solec 93)

1. **Tryb Samolotowy ON:** Szpital Solec (`ul. Solec 93`) ma `4h 30m` paliwa. Klikamy `[Optymalizuj]` — wyłączenie wind i HVAC biur wydłuża przeżycie OIOM do `6h 30m`, ale cysterna wciąż jest potrzebna.
2. **Zgłoszenia + Anty-Fejk:** Wpada 5 fałszywych zgłoszeń (spam burst z jednego źródła) i 2 niezależne zgłoszenia zalania ul. Wioślarskiej. **Trust Engine** odrzuca spam i blokuje wyłącznie potwierdzoną krawędź na lokalnym grafie Powiśla.
3. **Offline Routing A\*:** Dyspozytor wysyła cysternę do obiektu #1 (Szpital Solec) — lokalny **A\*** (cel: `<20 ms` `[hypothesis]`) wyznacza objazd całkowicie bez internetu.
4. **QR Courier + Konflikt CRDT:** Dwie osoby offline rezerwują ostatnie `200 L` paliwa (ogrzewanie vs OIOM) lub przypisują tę samą cysternę do dwóch miejsc. Skanujemy **kod QR** między dwoma ekranami (cel: `<100 B` delta zamiast KB JSON-a `[hypothesis]`). **Semantic Priority CRDT** deterministycznie rozwiązuje konflikt na korzyść OIOM / krótszego zegara przetrwania i wyświetla czytelny audyt decyzji.

---

## 3. Architektura techniczna „Zero Fugazi” (wdrożenie w każdym budynku)

PulseGrid nie zakłada inteligentnego budynku, drogiego IoT ani specjalnego radia — **100% funkcji działa od Dnia 1 w dowolnym budynku z 1975 roku i dowolnej z 2 477 gmin w Polsce**:

1. **Stopniowa dojrzałość danych (Poziom 0 bez sprzętu):**
   - **Poziom 0 (Dzień 1, 0 zł w sprzęt):** 15-minutowa konfiguracja z dokumentacji elektrycznej budynku (pojemność zbiornika, tabela spalania agregatu w `L/h` przy 25/50/75/100% obciążenia, 8–12 głównych obwodów z mocą i priorytetem). System odlicza zużycie z modelu fizycznego, a technik koryguje stan zbiornika w 2 kliknięcia po spojrzeniu na wskaźnik.
   - **Poziom 1 (opcjonalnie później):** odczyt ze sterowników agregatów (ComAp / Deep Sea) przez standardowy **Modbus TCP/RTU** i bramkę MQTT.
   - **Poziom 2:** integracja z istniejącym BMS/SCADA (BACnet/Modbus).
2. **Human-in-the-Loop zamiast zdalnego wyłączania bezpieczników:**
   - Przeglądarka nigdy nie odcina fizycznie prądu. Pokazuje konkretne zlecenie: *„Wyłącz obwód B-3 (Windy — rozdzielnia RG-2, pole 4) -> +1h 20m”*. Technik fizycznie przekręca wyłącznik i klika `[Wyłączono]`, co aktualizuje zegar i zapisuje audytowalny wpis.
3. **4 warstwy transportu Store-and-Forward na jednym formacie (`<100 B`):**
   - **Warstwa 1 (szczątkowe 2G / LTE / Starlink):** automatyczny delta-sync po `~60–90 B` (CBOR / bit-pack; kierunek zgodny z IETF Draft OEPB 2026 `[confirmed in source]`).
   - **Warstwa 2 (lokalne Wi-Fi / LAN na UPS, brak internetu):** synchronizacja między urządzeniami w budynku przez cienki lokalny serwer na laptopie/Raspberry Pi.
   - **Warstwa 3 (0% GSM, 0% Wi-Fi -> `QR Courier`):** zwykły kod QR (wersja 10–15 mieści 200–400 B i skanuje się w 0,5 s kamerą telefonu) przenoszony fizycznie między szpitalem a sztabem.
   - **Warstwa 4 (przyszłość):** ten sam pakiet `<100 B` mieści się 1:1 w **1 SMS-ie (160 znaków)** albo **1 ramce LoRa/Meshtastic (237 B)**.
4. **Prawdziwe mapy offline dla dowolnej gminy:**
   - Skrypt pobiera raz wybrany prostokąt (`bbox`) z **OpenStreetMap (Overpass API, licencja ODbL `© OpenStreetMap contributors`)** do statycznego grafu JSON (`<200 KB` dla Powiśla, kilka MB dla całego powiatu). Zero zapytań do sieci w trakcie pracy.
5. **Semantic Priority CRDT:**
   - Append-only log zdarzeń (`PN-Counter` dla zasobów + `LWW` z wagą zaufania dla dróg + **priorytetowy resolver konfliktów**, gdzie OIOM / najkrótszy czas wygrywa zamiast ślepego Last-Write-Wins — adresuje lukę z *MDPI Future Internet 2026* `[confirmed in source]`).

### Proponowany stack na 22h i podział prac na 3 osoby

- **Stack:** `React + TypeScript + Vite + vite-plugin-pwa` (`IndexedDB`, Service Worker, Canvas/SVG do mapy, biblioteka QR) + lekki serwer syncu (`FastAPI` lub `Node/Fastify`) wdrożony na darmowym hostingu (Regulamin BHL §4 ust. 3).
- **Osoba 1 — Mapa offline, A\* i Trust Engine:** skrypt ekstraktora OSM (Powiśle: The Tides + Szpital Solec), algorytm A\* z blokowaniem krawędzi, filtr spamu/duplikatów.
- **Osoba 2 — Mini-LifeClock + Silnik Offline / CRDT / QR:** symulator `Time-to-Zero` + solver wyłączania obwodów, `IndexedDB`, Semantic Priority CRDT, kompresja paczek z licznikiem bajtów, generator i skaner QR.
- **Osoba 3 — Stress UI/UX + Demo + Dokumentacja i Deck:** ciemny interfejs OLED (przełącznik Sztab / Obiekt / Teren), panel logu konfliktów i bajtów, eksport raportu ćwiczeń, hosting publiczny i prezentacja (deadline **niedziela 11:45**).

---

## 4. Rynek, sprzedaż (Land-and-Expand) i porównanie z konkurencją

Wszystkie liczby rynkowe i prawne są zatwierdzone w [brief.md](brief.md#approved-claims) i udokumentowane w [data-sources.md](data-sources.md#domain--regulatory-evidence):

- **Faza 1 — LAND (B2B SaaS dla szpitali):** `888` szpitali ogólnych (`159,9 tys.` łóżek) + `231` dziennych, deadline KSC/NIS2 **3 kwietnia 2027** z osobistą odpowiedzialnością dyrektorów, zużycie `500–3000 MWh/rok` (~`7%` budżetu), redukcja Energy Not Supplied o `55–63%` przy `>95%` ciągłości krytycznej (*Scientific Reports* 01.2026) `[confirmed in source]`. Sprzedaż na wirtualne ćwiczenia + raport 1 klik + peak-shaving.
- **Faza 2 — EXPAND (gminy i PCZK):** gdy 2–3 szpitale w powiecie nadają status przetrwania, gmina dokupuje panel dyspozytorski z budżetu **Programu OLiOC (`33,9 mld zł` w latach 2025–2026)** `[confirmed in source]`.

| Rozwiązanie | Czego mu brakuje w blackoucie | Przewaga PulseGrid |
|---|---|---|
| **PDF w segregatorze + WhatsApp** | Pada po rozładowaniu BTS; brak obliczeń i audytu. | Działa w Trybie Samolotowym, liczy czas i generuje raport. |
| **Ushahidi** | Zależne od chmury; brak routingu offline i semantycznego CRDT. | 100% offline PWA + offline A\* + Semantic Priority CRDT. |
| **Meshtastic (LoRa)** | Wymaga zakupu i rozdania dedykowanego sprzętu radiowego. | Działa na zwykłych telefonach/tabletach (QR Courier), LoRa jako opcja. |
| **Everbridge** | Jednokierunkowe alerty wymagające działającej telekomunikacji. | Dwukierunkowa koordynacja operacyjna obiekt <-> sztab bez sieci. |
