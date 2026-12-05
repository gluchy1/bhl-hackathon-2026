# 00: Synteza roju badawczego (BHL 2026, „Cyfrowa Tarcza”)

Stan na 2026-12-05 (źródła zweryfikowane 2026-12-05 / verified 2026-12-05). Wersja 2, po uwzględnieniu red-teamu ([`98-redteam.md`](98-redteam.md)). Wszystkie 6 gałęzi (01–06) dotarło. Zweryfikowałem 4 źródła kluczowe dla decyzji oraz repo (§4.1). Liczby z backtestów są **syntetyczne (n=10–12)**, nie należą do [`prep/brief.md#approved-claims`](../brief.md#approved-claims) i nie trafiają do decku.

## 1. TL;DR

- **Żadne z 4 dem nie działa offline w przeglądarce.** Brak SW, IndexedDB i QR, polling `/api` co 800 ms (`examples/demo-starter/web/package.json`, `web/src/lib/use-job.ts:44`). Odporność (20%) i Kompletność (10%) nie są dziś udowodnione.
- **Problem autonomii szpitala ma najlepsze polskie źródła.** NIK: w 8 z 15 szpitali brak instrukcji eksploatacji urządzeń. USK Wrocław działał 2 tygodnie na zasilaniu awaryjnym. Oba źródła potwierdzone (§4.1). Żadne z nich nie dowodzi jednak, że czasu pracy na paliwie „nikt nie zna” (§6).
- **Rdzeń produktu to jeden prymityw offline:** zgłoszenie lub prośba trafia do drugiego urządzenia, odbiorca potwierdza odbiór, a brak potwierdzenia pozostaje widoczny także po przeładowaniu strony i po ponownym połączeniu. Prymityw działa przez PWA, IndexedDB i statyczny QR.
- **Bez LLM i bez LP w ścieżce decyzji.** Jury ma zapamiętać jeden mechanizm (03 §2, 06 §3A).
- **Część `approved claims` jest błędna** i musi zostać poprawiona przed tekstem publicznym: fraudy podane jako ustalenie NIK pochodzą od MSWiA, odpowiedzialność dyrektora z NIS2 jest przesadzona, wątek śmiertelności w Iberii i liczba VoLL z bloga do usunięcia (02 §0, 03 §1, 06 §3C).

**Rekomendacja:** **LifeClock jako „Ćwiczenie blackoutu + przekazanie prośby o paliwo”.** Pokazujemy konserwatywny zakres czasu pracy (opublikowana krzywa paliwa), plan zrzutu zatwierdzany przez personel i prośbę o paliwo, która ma status „oczekuje” do czasu potwierdzenia przez jednego wystawcę.

**Fallback (ta sama warstwa, inna skórka):** **offline potwierdzenie przekazania zgłoszenia** dla dyżurnych centrów zarządzania kryzysowego.

Odpadają: AegisDispatch/routing, PulseGrid, TarczaPay, SafeRoster oparty na filtrze Blooma.

## 2. Drzewo decyzji

- **Metoda (01):** konwergencja w skróconej formie, 30 minut. Najpierw cicha indywidualna ocena, potem pre-mortem i kill-filter. Do tego red-team jako niezależny przegląd (98).
  - **Źródła problemów (02, 98):** audyty NIK (P/25/057 szpitale, D/25/507 powódź), raporty z powodzi 2024 (HumanDOC, OKO.press), Portugalia 2025 (Frontiers), otwarte dane (OSM, IMGW, Copernicus).
    - **Kandydaci:**
      - **Autonomia i paliwo szpitala.**
        - Rozwiązanie: konserwatywny zakres czasu do wyczerpania paliwa (TTZ), sugestia zrzutu obciążeń zatwierdzana przez człowieka, prośba o paliwo z potwierdzeniem odbioru.
        - Stack: PWA, IndexedDB, rezerwacje z jednym wystawcą, statyczny QR.
        - Dowód: dwa telefony w trybie samolotowym, prośba ma status „oczekuje”, a podwójna obietnica tego samego paliwa jest niemożliwa.
      - **Przekazanie zgłoszenia między sztabami** (NIK: informacja o przerwaniu zapory w Stroniu Śląskim nie trafiła do RCB).
        - Rozwiązanie: potwierdzenie odbioru offline plus licznik zaległości.
        - Stack: ta sama warstwa, czyli log podpisany Ed25519 i QR.
        - Dowód: brak potwierdzenia jest nadal widoczny jako zaległy po przeładowaniu, zestawiony z porównaniem do papierowego dziennika lub łączności radiowej.
      - **Przejezdność dróg:** odrzucone (§3, §6).
      - **Tablica pomocy:** odrzucona, bo Mapuj Pomoc i Sahana już istnieją.
      - **Schronienia:** odrzucone, ponieważ filtr Blooma daje fałszywe trafienia przy potwierdzaniu obecności osoby.

## 3. Pomysły (rubryka z 06 §4, wersja po red-teamie)

Skala 0–5, wynik ważony ×20, maksimum 100. Kolumna „dziś” to stan obecny, „cel” to prognoza na niedzielę 09:30, a nie dowód. **Różnica ±0,5 w Innowacji to ±3 pkt**, więc wyniki 1 i 2 leżą w granicach szumu. O wyborze decydują ponowne użycie istniejącego kodu i dostępne źródła.

| # | Pomysł | Innowacja .30 | Motyw .20 | Praktyczność .20 | Design .20 | Kompletność .10 | **Dziś** | **Cel** |
|---|---|---|---|---|---|---|---|---|
| 1 | LifeClock: ćwiczenie + przekazanie paliwa | 3→3 | 1→4 | 3→4 | 3→4 | 2→3.5 | 50 | **73** |
| 2 | Offline potwierdzenie przekazania zgłoszenia (nowy, z 98) | 0→3 | 0→4.5 | 1→4 | 0→4 | 0→3.5 | 6 | 75 |
| 3 | Tablica pomocy offline | 1→2 | 0→4 | 2→3 | 1→4 | 0→3 | 18 | 66 |
| 4 | SafeRoster z dokładnymi potwierdzeniami (bez Blooma) | 2→2.5 | 1→4 | 2→2.5 | 2.5→3.5 | 2→3 | 40 | 63 |
| 5 | Drogi przejezdne (AegisDispatch) | 2.5→2.5 | 1.5→3.5 | 2.5→2.5 | 3.5→3.5 | 2.5→2.5 | 50 | 58 |

PulseGrid odpada: cztery symulowane etapy to cztery punkty awarii na żywo, a blokady konwoju rosną z 0/10 do 3/10 (98 §3). Dziś żaden pomysł nie przechodzi bramki offline z 06.

**1. LifeClock: ćwiczenie blackoutu i przekazanie prośby o paliwo (zalecany)**
- **Problem i dowód:**
  - NIK P/25/057: w 8 z 15 szpitali brak instrukcji eksploatacji urządzeń, testów obciążeniowych się nie robi, bo wymagają odcięcia sieci (https://www.nik.gov.pl/plik/id,31798,vp,35005.pdf; https://www.bankier.pl/wiadomosc/Szpitale-maja-agregaty-ale-czy-maja-procedury-NIK-wytyka-bledy-9104642.html). Ćwiczenie w oprogramowaniu nie wymaga odcinania zasilania.
  - Portugalia: zebranie obrazu paliwa i autonomii w całej sieci szpitali zajęło prawie 5 h (https://www.frontiersin.org/journals/public-health/articles/10.3389/fpubh.2025.1630933/full).
- **Dlaczego teraz:** USK Wrocław działał 2 tygodnie na zasilaniu awaryjnym i dostał agregaty z RARS (RMF24, 16.03.2026). Przyczyną było zalanie transformatora, a nie błąd planowania paliwa, więc źródło mówi o skali problemu, a nie o tym, że paliwa zabrakło.
- **Minimalne demo:**
  1. Scenariusz z konserwatywnym zakresem TTZ, np. „5h50–6h40” przy ETA dostawy 11h.
  2. Sugestia zrzutu, którą technik zatwierdza.
  3. Prośba o paliwo wysłana przez statyczny QR, status „oczekuje”.
  4. Dyspozytor potwierdza odbiór.
  5. Drugi tablet próbuje zarezerwować te same litry, co jest zablokowane do czasu finalizacji przez wystawcę.
  6. Przeładowanie strony w trybie samolotowym: stan przetrwał.
- **Stack:** PWA (SW i IndexedDB), append-only log, rezerwacje z jednym wystawcą zamiast PN-counter, statyczny QR z deltą. Animowany QR z kodem fontannowym tylko jeśli zostanie czas.
- **Reuse (04):** `lifeclock/survival.py` (z zakresem zamiast punktu), wyczerpujący optymalizator zrzutu 2^8 jako *sugestia*, `survival-chart.tsx`, harness backtestu.
- **Ryzyka:**
  - Konkurencją jest arkusz kalkulacyjny: kalkulator paliwa ASPR (https://asprtracie.hhs.gov/technical-resources/resource/13543/fuel-load-calculator) i podręcznik niedoboru paliwa PA (98 §1).
  - Wygrywamy w momencie przekazania prośby, a nie na samym kalkulatorze.
- **Metryka:**
  - 0 podwójnych obietnic w N losowych partycjach.
  - 0 przeszacowań powyżej górnej granicy zakresu. Uczciwie pokazujemy, że model punktowy daje dziś 2/12 niebezpiecznych przeszacowań.
  - Bajty pełnego transferu zmierzone skryptem.
  - Osoba spoza zespołu kończy zadanie bez podpowiedzi.

**2. Offline potwierdzenie przekazania zgłoszenia (fallback)**
- **Problem:** NIK D/25/507, informacja o przerwaniu zapory nie trafiła dalej (https://www.nik.gov.pl/aktualnosci/zarzadzanie-kryzysowe-w-czasie-powodzi-do-poprawy.html).
- **Konkurencja:** Everbridge ma eskalacje czasowe, ale w chmurze.
- **Demo:** zgłoszenie przekazane, brak potwierdzenia, przeładowanie strony, status nadal „zaległe”, potwierdzenie przez QR, potem scalenie logu.
- **Reuse:** Ed25519 z `tarczapass/crypto.py` (przepisane na Web Crypto), kodek z `aegisdispatch/courier.py`, `offline.ts`.
- **Ryzyko:** zerowa ilość istniejącego kodu domenowego, a innowacja może wyglądać na „zwykłą listę zadań”.
- **Metryka:** 0 zgubionych potwierdzeń przy zgubionym i ponownie odtworzonym przekazaniu, w porównaniu z dziennikiem papierowym.

**3–5 (nie budujemy):**
- **Tablica pomocy:** mapowanie potrzeb, ofert i magazynów już istnieje (Mapuj Pomoc, Sahana Eden).
- **SafeRoster:** fałszywe trafienia Blooma, czyli 3,13% w syntetycznych przypadkach i ~25% przy 3000 osób w 1 KB, wykluczają go jako dowód obecności. Rejestracja offline już istnieje (CommCare, Eden).
- **Drogi:** filtr daje 3 niebezpieczne trasy wobec 0 w baseline. OsmAnd już omija ręcznie oznaczone drogi offline. Graf z 11 węzłów to nie jest sieć drogowa dla ciężarówek.

## 4. Konflikty między gałęziami i rozstrzygnięcia

| Konflikt | Rozstrzygnięcie |
|---|---|
| 06 twierdzi, że kod demo powstał przed 12:00; 04 twierdzi, że po. | Commity dem: 12-05 15:09 i 15:56. Scaffold (tooling i dokumentacja) powstał 12-04 o 22:55. Wymaga jawnego ujawnienia w README i zgłoszeniu (98 słusznie zauważa, że sam timestamp nie rozstrzyga pochodzenia). |
| 04: rama PulseGrid; 03: LifeClock Pro. | LifeClock, ale w zawężonej wersji (§6). PulseGrid odpada. |
| 05: innowacje (ggwave, Bielik, MCP, LP, animowany QR); 03 i 06: bez LLM, jeden mechanizm. | Tylko PWA, statyczny QR i symulacja partycji. Reszta trafia do roadmapy. |
| 01: protokół 75 min wobec pory dnia i 4 gotowych dem. | Wersja 30-minutowa. |
| 02: trzy problemy z wynikiem 15/15. | Decydują reuse i źródła, a pomysł musi przejść red-team. |
| `approved claims` (02, 03, 06, 98). | Fraudy przypisać MSWiA/CBZC, nie NIK. KSC: termin 2027-04-03 dotyczy obowiązków cyberbezpieczeństwa, a nie czasu pracy agregatów. **Iberia usunięta z decku** (przedział ufności obejmuje zero). VoLL i „<100 B” wycofać. |
| Liczba nieuzasadnionych zgłoszeń na 112: 37% czy 69%. | Nie używać. |

### 4.1 Co zweryfikowałem (subagent, otwarte URL-e)

- **Bankier/NIK (26.03.2026):** 15 szpitali, 13 z UPS, 8 bez instrukcji, 7 z mocą agregatów powyżej zapotrzebowania. Potwierdzone.
- **RMF24 Wrocław (16.03.2026):** potwierdzone.
- **The Paypers / Mastercard (09.10.2026):** potwierdzone, w tekście „mandates”.
- **GSMonline poz. 1461:** potwierdzone częściowo. Normy 1 h + 6 h dotyczą tylko stacji pokryciowych z agregatem na miejscu i tylko nowych lub przebudowanych.
- **Repo:** brak SW, IndexedDB i QR, polling co 800 ms, daty commitów zgodne z powyższym.
- **Niezweryfikowane przeze mnie:** URL-e wprowadzone przez red-team (ASPR, Mapuj Pomoc, Sahana, OsmAnd, EMResource, Everbridge). Przyjmuję je jako tezy do sprawdzenia przed użyciem w pitchu.

## 5. Następne 3 kroki

1. **Lider/pitch (teraz, 30 min):**
   - Ciche ocenianie kandydatów 1 i 2, kill-filter z 01 §4, wpis decyzji w [`prep/plan.md`](../plan.md).
   - Poprawka `approved claims` według §4.
   - Wieczorem rozmowa z mentorem (skrypt z 03 §4) z pytaniem: „jak dziś przekazujecie prośbę o paliwo i skąd wiecie, że dotarła?”.
   - Bramka: mentor wskazuje decyzję lub przekazanie, które narzędzie zmienia.
2. **Inżynier offline/frontend:**
   - **Do 20:00:** PWA w `solution/`, czyli przeładowanie offline, zapis do IndexedDB, wymiana statycznym QR między dwoma telefonami (w tym iPhone), Ed25519 w Web Crypto.
   - **Do 23:00:** scalanie po ponownym połączeniu i plakietka stanu online/offline/sync.
   - **Jeśli o 23:00 pętla na 2 urządzeniach nie działa,** przechodzimy na skórkę „potwierdzenie przekazania zgłoszenia”, bo ma mniejszy zakres.
3. **Inżynier solver/dane (do niedzieli 02:00):**
   - Migracja `survival.py` do zakresów opartych na opublikowanej krzywej paliwa, z wpisem w [`submission/data-ledger.md`](../../submission/data-ledger.md).
   - Model rezerwacji z jednym wystawcą.
   - Symulacja partycji w `mise run backtest`, licząca podwójne obietnice i bajty, z zapisem do [`solution/docs/data.md`](../../solution/docs/data.md).
   - Test interfejsu po polsku na osobie spoza zespołu.
   - Zamrożenie funkcji o 09:30 i wcześniej nagranie zapasowego wideo (60 s).

## 6. Po red-teamie: co się zmieniło

**Przyjęte (98 ma rację):**
- **Framing problemu.** Dane z NIK nie dowodzą, że czasu pracy na paliwie „nikt nie zna”. Moja teza, że wąskim gardłem jest wiedza, a nie sprzęt, była nadinterpretacją. Wrocław to awaria transformatora, a nie paliwa. Problem przeformułowany na **ćwiczenie bez odcinania zasilania i przekazanie prośby o paliwo**.
- **Zła miara sukcesu.** Model punktowy ma 2/12 niebezpiecznych przeszacowań wobec 1/12 w baseline i 10/11 wobec 11/11 planów docierających do konwoju. „Zielona linia” nie może być główną tezą, więc zastępuje ją konserwatywny zakres.
- **PN-counter nie zapobiega podwójnej obietnicy paliwa.** Prośby pozostają tymczasowe do finalizacji przez jednego wystawcę. To zmiana modelu danych.
- **LP i automatyczny zrzut odpadają.** Animowany QR spada do kategorii „jeśli zostanie czas”, statyczny QR jest priorytetem.
- **AegisDispatch nie jest już fallbackiem.** Jego filtr daje więcej niebezpiecznych tras niż baseline, a OsmAnd już istnieje. Nowy fallback to potwierdzenie przekazania zgłoszenia, czyli pomysł spoza roju, z tą samą warstwą offline.
- **Wynik „18→71” był prognozą, a nie dowodem.** Margines między pomysłami jest w granicach szumu, co teraz piszę wprost w §3.
- **Pozostałe korekty:**
  - Iberia znika z decku.
  - Pochodzenie scaffoldu trzeba ujawnić, a nie tylko pokazać timestamp.
  - GDDKiA: ponad 200 obiektów mostowych w całym obszarze powodzi, a nie tylko w Opolu.

**Odrzucone lub doprecyzowane:**
- **„Wytnij automatyczny zrzut” przyjmuję tylko częściowo.** Optymalizator 2^8 już istnieje i jest testowany (04), więc zostaje jako *sugestia* zatwierdzana przez człowieka, co jest zgodne z human-in-the-loop (03 §2). Usuwam tylko LP i automatyzm.
- **Portugalia:** już w wersji 1 pisałem o *zebraniu obrazu* paliwa, a nie o wysłaniu cysterny. Treść bez zmian.
- **Rekomendacja nadal brzmi LifeClock, a nie pomysł z 98, mimo wyższego „celu” (75 wobec 73).** Różnica mieści się w szumie, LifeClock ma działający silnik i wykres (04), a fallback korzysta z tej samej warstwy, więc koszt zmiany jest niski.

**Zmiana ocen:**
- LifeClock: 76 → 73 (Innowacja 3,5 → 3).
- Drogi: 73 → 58.
- PulseGrid: odrzucony.
- Tablica pomocy: 71 → 66.
- SafeRoster: 67 → 63.
- Nowy pomysł, potwierdzenie przekazania zgłoszenia: 75.
