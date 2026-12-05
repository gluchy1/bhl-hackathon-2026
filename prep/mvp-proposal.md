# Propozycja MVP do decyzji zespołu: **LifeClock + Asygnat Paliwa**

> **Decyzja na teraz (`Sobota 17:00 → Feature Freeze Niedziela 09:30`, zostało ~`16,5 h`):**
> Budujemy **jedną, spójną aplikację Offline-First PWA**, która łączy najmocniejsze, zwalidowane elementy wszystkich trzech kandydatów (`LifeClock Pro` + podpisany `Ed25519` QR z `TarczaPass` + widok kolejki obiektów dla sztabu z `PulseGrid`) i jednocześnie **odcina wszystko, co oblało red-team**.

Powiązane dokumenty w repo: [brief.md](brief.md#approved-claims) (zatwierdzone fakty), [event.md](event.md#judging) (kryteria oceny i deadline'y), [data-sources.md](data-sources.md#domain--regulatory-evidence) (źródła prawne i techniczne), [methods.md](methods.md#shared-resilience-architecture) (warstwa offline), [plan.md](plan.md#hackathon-schedule) (harmonogram).

---

## 1. Co to jest w dwóch zdaniach?

Kiedy w szpitalu gaśnie prąd i po kilku godzinach siadają sieci komórkowe, nasza aplikacja (działająca w pełni w **Trybie Samolotowym**) wylicza **bezpieczny zakres czasu do wyczerpania paliwa**, podpowiada technikowi które niekrytyczne bezpieczniki wyłączyć ręcznie, aby ochronić OIOM, a następnie generuje **podpisany kryptograficznie bilet zapotrzebowania na paliwo (`<= 92 B`) jako kod QR albo pojedynczy SMS (`1× SMS / 3GPP NTN`)**. Dyspozytor w sztabie lub magazyn paliwa `OLiOC` skanuje ten kod drugim telefonem offline, potwierdza przydział i **matematycznie blokuje podwójną rezerwację tych samych litrów paliwa** — a po teście generuje gotowy raport ćwiczenia.

---

## 2. Jaki konkretny problem rozwiązuje?

W blackoucie lub powodzi szpital i lokalny sztab zderzają się jednocześnie z trzema problemami potwierdzonymi w polskich i międzynarodowych źródłach:

1. **Brak przećwiczonych procedur i wiedzy o oknie przetrwania:** Audyt **NIK `P/25/057`** wykazał, że choć wszystkie `15` skontrolowanych szpitali miało agregaty (a `7` miało moc powyżej zapotrzebowania), to **`8` z `15` nie miało pisemnych instrukcji eksploatacji urządzeń**, a prób pod pełnym obciążeniem nie robi się często, bo wymagają odcięcia zasilania. Z kolei **USK Wrocław (03.2026)** po zalaniu transformatora działał ok. `2` tygodnie na zasilaniu awaryjnym i `3` agregatach z RARS.
2. **Nieliniowe spalanie diesla i ryzyko przeszacowania:** Według normy **ISO 8528** agregat przy niskim obciążeniu (`25%`) spala jednostkowo znacznie więcej paliwa (~`300 g/kWh` vs ~`210 g/kWh` przy `100%`), a zużycie mechaniczne i temperatura podnoszą spalanie o kolejne `5–15%`. Pojedyncza optymistyczna liczba („starczy na `7h`”) w stresie prowadzi do niebezpiecznych błędów (co oblało testy bezpieczeństwa w red-teamie).
3. **Przekazanie prośby o paliwo i konflikty alokacji bez internetu:** Gdy padnie GSM i chmura, prośby o paliwo idą przez papier, radio albo giną między jednostkami (jak w powodzi 2024 w raporcie **NIK `D/25/507`**, gdzie kluczowe zgłoszenie ze Stronia Śląskiego nie dotarło do RCB). Jednocześnie dwa rozłączone oddziały lub dwa szpitale mogą obiecać lub zająć tę samą pulę paliwa.

---

## 3. Co dokładnie robi aplikacja? (Przepływ użytkownika krok po kroku)

Jedna lekka aplikacja **PWA** (`Service Worker` + `IndexedDB`), instalowana lub otwierana raz w przeglądarce, działająca w pełnym **Trybie Samolotowym** w wysokokontrastowym trybie ciemnym OLED (czytelna w ciemnej maszynowni, max 2–3 kliknięcia na akcję).

### Widok 1: **Szpital / Obiekt Krytyczny** (Technik w maszynowni / Koordynator OIOM)

1. **Start bez drogiego sprzętu (`Zero-Hardware`):**
   - Na start wczytany gotowy profil obiektu (np. **Szpital Solec, ul. Solec 93** — tuż obok miejsca hackathonu) albo szybki import z tabeli: pojemność zbiornika paliwa, bateria UPS, krzywa spalania agregatu (`25/50/75/100%`) i lista głównych obwodów z priorytetami.
   - Rozporządzenie Ministra Zdrowia **§ 42** (Dz.U. 2019 poz. 595) wymaga agregatu pokrywającego min. **`30%` mocy szczytowej** i UPS; obwody podtrzymania życia (**Grupa 2 wg `PN-HD 60364-7-710`**: OIOM, blok operacyjny) są w aplikacji **twardo zablokowane przed wyłączeniem**.
2. **Konserwatywny zegar przetrwania (`Zakres TTZ`):**
   - Zamiast zgadywania jednej liczby, aplikacja pokazuje bezpieczny przedział czasu pracy na obecnym paliwie (uwzględniający krzywą obciążenia i korektę starzenia `+15%`), np. **`5h 50m – 6h 40m`**, zestawiony z czasem dojazdu cysterny (`ETA dostawy: 11h 00m`, np. po opóźnieniu z powodu zalanej drogi).
   - Gdy dolna granica zakresu spada poniżej `ETA`, ekran przechodzi w stan ostrzegawczy: **OIOM zgaśnie przed dostawą paliwa**.
3. **Wspomaganie decyzji + `Human-in-the-Loop`:**
   - Technik klika **`[Zasugeruj plan oszczędzania]`** — silnik wylicza bezpieczny wariant zrzutu obciążeń niekrytycznych (np. *wyłącz windy gości + klimatyzację biur → zysk `+3h 10m`*, OIOM pozostaje nietknięty).
   - Aplikacja **nie wyłącza prądu zdalnie**. Pokazuje konkretną instrukcję rozdzielni (np. *„Wyłącz pole RG-2 / Windy”*), technik fizycznie przekręca wyłącznik i klika **`[Potwierdzam wyłączenie]`**, co aktualizuje zegar i dopisuje podpisany wpis do lokalnego logu.
4. **Wystawienie Asygnatu Paliwa offline (`QR` + `1× SMS / NTN`):**
   - Jeśli mimo redukcji obciążeń nadal brakuje paliwa do przyjazdu wsparcia, technik w 2 kliknięciach wystawia **podpisany cyfrowo (`Ed25519`) Asygnat Paliwa** (np. `Szpital Solec • 400 L ON • TTZ 5h50–6h40 • Priorytet OIOM`).
   - Pakiet ma **`<= 92 B`** danych binarnych. Wyświetla się jako **statyczny kod QR** (z opisem statusu **`OCZEKUJE NA POTWIERDZENIE`**) oraz ma przycisk **`[Wyślij jako 1× SMS / NTN]`**, który otwiera systemową aplikację wiadomości z pakietem zakodowanym w **`<= 124` znakach Base64** (mieści się w **jednym pojedynczym SMS-ie** lub **1 wiadomości satelitarnej `3GPP NTN Direct-to-Cell`**, gdzie limit to `160` znaków GSM-7 / `140 B`).

### Widok 2: **Dyspozytor Sztabu / Magazyn Paliwa `OLiOC`** (Drugi telefon w Trybie Samolotowym)

1. **Odbiór i kolejka priorytetów:**
   - Kurier (strażak OSP / kierowca) lub dyspozytor w `PCZK` skanuje kod QR kamerą bezpośrednio w przeglądarce (bez internetu i bez instalacji natywnej aplikacji).
   - Lista obiektów w widoku sztabu automatycznie sortuje placówki od tej, której paliwo kończy się najszybciej (**najkrótszy dolny próg `TTZ` na górze**).
2. **Potwierdzenie przydziału i blokada `double-claim` (jeden wystawca):**
   - Dyspozytor klika **`[Potwierdź przydział 400 L]`** — tworzy **podpisany kryptograficznie dowód rezerwacji** (zwrotny QR lub synchronizacja delty przy powrocie zasięgu).
   - **Test konfliktu na żywo:** jeśli drugi tablet offline spróbuje równocześnie zarezerwować lub przydzielić te same `400 L` ze zbiornika innemu obiektowi, zasada **jednego wystawcy** zatrzymuje podwójną obietnicę i wyświetla jawny alert konfliktu (0 podwójnych przydziałów).
3. **Odporność po przeładowaniu i raport audytowy:**
   - Przeładowanie strony w pełnym Trybie Samolotowym zachowuje 100% danych w `IndexedDB`, a każdy wpis w dzienniku jest spięty łańcuchem hashy `SHA-256` (`prev_hash`) oraz podpisem `Ed25519`.
   - 1 kliknięcie generuje **raport z ćwiczenia / audytu** (kto, kiedy, ile paliwa, jakie bezpieczniki wyłączono, pełna ścieżka przekazania prośby), gotowy pod wewnętrzne ćwiczenia ciągłości i przegląd zgodności (`KSC/NIS2` z terminem `2027-04-03`, `NIK`).

---

## 4. Czego w tym MVP **NIE** robimy (świadome cięcia po red-teamie)

Aby mieć **100% pewności**, że działająca aplikacja i testy offline będą gotowe przed feature freeze w niedzielę o `09:30`, celowo odrzucamy elementy, które oblały testy lub grożą awarią na scenie:

- **Brak Filtra Blooma (`SafeRoster`)** — w ślepym red-teamie dawał `13,3%` fałszywych potwierdzeń „bezpieczny” (do `25,15%` przy przepełnieniu). Każde potwierdzenie u nas ma dokładny podpisany rekord.
- **Brak automatycznego routingu `A*` i automatycznego filtra blokad dróg (`PulseGrid` / `AegisDispatch`)** — w red-teamie wysyłały konwoje na zablokowane drogi częściej niż baseline (`3/14 vs 2/14`). Jeśli użytkownik wpisze opóźnienie dostawy z drogi, aplikacja pokazuje je jawnie i przelicza `TTZ`, ale decyzja o trasie zostaje po stronie kierowcy/sztabu.
- **Brak „blockchaina” sieciowego i brak symulacji odbioru `Galileo EWSS` w przeglądarce** — przeglądarka nie ma dostępu do surowych ramek GNSS, a łańcuch sieciowy w blackoucie nie ma sensu. Używamy wyłącznie uczciwego lokalnego dziennika `SHA-256 + Ed25519` oraz matematycznie policzonego rozmiaru `<= 92 B` (`1× QR` = `1× SMS`).
- **Brak `LLM` i brak zdalnego sterowania rozdzielnią** — 100% deterministycznych obliczeń + człowiek zatwierdzający każdą czynność fizyczną.

---

## 5. Jak to wygrywa u Jury BHL 2026 (`30 / 20 / 20 / 20 / 10`) i u klientów?

| Kryterium BHL | Jak ten MVP zdobywa punkty |
|---|---|
| **Pomysłowość i innowacyjność (`30%`)** | Połączenie fizyki przetrwania (`ISO 8528` + zakres `TTZ`) z jednym `<= 92 B` podpisanym `Ed25519` asygnatem pasującym jednocześnie do `QR` i pojedynczego `SMS / 3GPP NTN` oraz detekcją `double-claim`. |
| **Związek z tematyką / odporność (`20%`)** | Prawdziwy **Tryb Samolotowy**: `Service Worker` + `IndexedDB` + pełny reload bez sieci + lokalny skaner QR + licznik bajtów na ekranie (każdy pakiet `< 100 B`). |
| **Praktyczne zastosowanie (`20%`)** | Rozwiązuje realną lukę z polskich raportów `NIK P/25/057` i `D/25/507` oraz wspiera infrastrukturę `OLiOC` (`33,9 mld zł` — kontenerowe stacje paliw, agregaty, szpitale). |
| **Design i łatwość interakcji (`20%`)** | Tryb ciemny OLED o wysokim kontraście, wielki zegar `TTZ`, max 2–3 kliknięcia, interfejs po polsku przetestowany na osobie spoza zespołu. |
| **Kompletność i wdrożenie (`10%`)** | Deterministyczne testy jednostkowe + symulacja partycji (`0` podwójnych obietnic, `0` przeszacowań powyżej zakresu), publiczny hosting (§4 ust. 3) i jasny model biznesowy. |

**Kto płaci w zwykły wtorek (Peacetime ROI):** Szpitale i kliniki (`888` szpitali ogólnych w Polsce) jako narzędzie do **cyfrowych ćwiczeń blackoutowych bez wyłączania prądu** (brak instrukcji i testów wskazany przez `NIK`) oraz dokumentacji pod audyty ciągłości (`KSC/NIS2`), z naturalnym rozszerzeniem na samorządy (`OLiOC`) zarządzające mobilnymi stacjami paliw i agregatami.

---

## 6. Podział prac na 3 osoby (plan na ~`16,5 h` do Nd `09:30`)

| Rola | Zakres w `solution/` | Co ma być gotowe |
|---|---|---|
| **Osoba 1 — Silnik `LifeClock` & Kryptografia** | Konserwatywny symulator zakresu `TTZ` (`ISO 8528` + derating), sugestia zrzutu (Grupa 2 chroniona), generator i weryfikator `Ed25519` (`Web Crypto API` + kodowanie binarne `<= 92 B` / `Base45` / `Base64`), silnik wykrywania `double-claim` | Testy jednostkowe + skrypt backtestu mierzący: `0` podwójnych obietnic, `0` niebezpiecznych przeszacowań i dokładny rozmiar paczki w bajtach |
| **Osoba 2 — Warstwa Offline, `IndexedDB` & Skaner QR** | `Vite PWA` (`Service Worker` z pełnym reloadem offline), magazyn zdarzeń w `IndexedDB` (`prev_hash` `SHA-256`), wbudowany lokalnie skaner QR (`jsQR` / `@zxing/browser` — działający na iOS/Androidzie bez CDN), eksport `sms:?body=...`, synchronizacja po powrocie sieci | Działająca wymiana QR między 2 prawdziwymi telefonami w Trybie Samolotowym (bramka sprawdzenia: **dzisiaj `23:00`**) |
| **Osoba 3 — Stress UI (PL), Testy UX, Hosting & Pitch** | Dwa przejrzyste widoki OLED (*Szpital* i *Dyspozytor OLiOC*), 1-klik eksport raportu ćwiczenia, test interfejsu na osobie spoza zespołu, deploy na darmowy hosting `HTTPS` (wymagane dla `Web Crypto`), nagranie `60 s` wideo zapasowego i deck przed `Nd 11:45` | Przećwiczone `5-min` wystąpienie po polsku + gotowy backup demo |

### Plan awaryjny na wypadek poślizgu (`bramka 23:00`)
Jeśli do **`23:00`** pętla kalkulatora paliwa i 2-telefonowego QR nie będzie jeszcze stabilna na żywych urządzeniach, wycinamy kalkulator zużycia i dostarczamy samą, dopracowaną do perfekcji pętlę **„Offline potwierdzenie przekazania zgłoszenia/asygnatu między sztabami (`NIK D/25/507`)”** na dokładnie tej samej warstwie `PWA + IndexedDB + Ed25519 QR`.
