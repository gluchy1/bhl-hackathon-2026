# TarczaPass (`TarczaPay + SafeRoster`) — Specyfikacja Pomysłu (BHL 2026 — Software)

Pełna specyfikacja kandydata #7 z [ideas.md](../ideas.md#scoring) (**proponowany przez: Jakub Polak**). Źródła rynkowe, prawne i incydentowe są utrzymywane w [data-sources.md](../data-sources.md#domain--regulatory-evidence) oraz [brief.md](../brief.md#approved-claims); wspólny rdzeń techniczny w [methods.md](../methods.md); skrypt wystąpienia w [submission/pitch.md](../../submission/pitch.md). Tagi twierdzeń zgodne z [ideas.md](../ideas.md#claim-tagging).

> **W dwóch zdaniach:** Aplikacja działa w pełni offline w Trybie Samolotowym jako Paszport Kryzysowy Obywatela (PWA), w którym jeden kod QR pozwala jednocześnie kupować wodę, paliwo i leki w aptece bez internetu i gotówki (`TarczaPay` z podpisem kryptograficznym i wykrywaniem konfliktów `double-spend` po powrocie sieci) oraz meldować się w schronach tak, by rodzina mogła potwierdzić bezpieczeństwo bliskiego bez wycieku danych osobowych RODO (`SafeRoster` na Filtrach Blooma).

---

## 1. Jaki problem rozwiązujemy?

Kiedy w mieście gaśnie prąd i po 2–4 godzinach padają stacje bazowe GSM, zwykły mieszkaniec i lokalne punkty zderzają się jednocześnie z dwoma problemami:

1. **Paraliż płatności, aptek i stacji paliw (`TarczaPay`):** terminale kartowe, BLIK i e-Recepta wymagają połączenia z chmurą. Towar stoi na półce, ludzie mają pieniądze na koncie, ale nie noszą gotówki — a kasjer bez sieci nie sprawdzi salda ani nie uchroni się przed wielokrotnym wydaniem tego samego vouchera.
2. **Chaos ewakuacji, zapchane 112 i ryzyko RODO (`SafeRoster`):** bliscy nie wiedzą, w którym schronie lub szpitalu jest ewakuowana rodzina. Zapisywanie na papierze gubi dane, a trzymanie jawnych list z nazwiskami i PESEL-ami na telefonach wolontariuszy stwarza ryzyko wycieku danych osobowych.

**Kluczowe dowody rynkowe i incydentowe (`[confirmed in source]`, pełne linki w [data-sources.md](../data-sources.md#domain--regulatory-evidence)):**

- **Iberia Blackout (`2025-04-28`):** ~`60 mln` ludzi bez prądu przez `12–30+` godzin; padły sieci komórkowe (`1–2h`), terminale płatnicze i łączność alarmowa.
- **Powódź w Nysie (`2024-09-15`) i raport NIK:** baterie BTS wytrzymują `2–4h` (krócej pod lawiną połączeń), doszło do pełnej ewakuacji szpitala, a raport NIK wykazał paraliż łączności i błędne alerty RCB w `11` województwach.
- **Program OLiOC (`2025–2026`):** `33,9 mld zł` (`16,7 mld` + `17,2 mld`) finansuje m.in. ewidencję punktów schronienia, ewakuację i bezpieczeństwo ludności w samorządach.
- **Luka techniczna 2026 (*MDPI* & *IETF OEPB*):** istniejące systemy offline-first skupiają się na surowym syncu bez semantycznego rozstrzygania konfliktów, a transmisje awaryjne wymagają ekstremalnej kompaktowości pakietów.

---

## 2. Jak to działa krok po kroku (User Flow)

Aplikacja to lekka **strona webowa PWA** (`Service Worker` + `IndexedDB`) działająca w pełnym **Trybie Samolotowym**. Ma **3 proste widoki** (w demo przełączane 1 kliknięciem lub otwarte na 2–3 ekranach): **Obywatel (Portfel)**, **Kasjer / Schron (Skaner POS)** oraz **Centrum Rozliczeń (Sync & Konflikty)**.

### Krok A: Przygotowanie w tle (zanim zgaśnie prąd)
- Raz dziennie (gdy jest internet) moduł w aplikacji bankowej / mObywatelu zapisuje lokalnie w urządzeniu:
  1. **Podpisany cyfrowo limit kryzysowy** (np. `500 zł` / `30 L paliwa` / `1 realizacja leku stałego`) oraz klucz publiczny wystawcy (`Ed25519` / `Web Crypto API`).
  2. **Lokalny token tożsamości** (hash `SHA-256` z znormalizowanych danych `Imię + Nazwisko + Rok urodzenia` — nigdzie niewysyłany w jawnej postaci).

### Krok B: Zakup wody, paliwa lub leku bez sieci (`TarczaPay`)
1. **Obywatel** w 2 dużych kliknięciach wybiera kategorię i kwotę (np. *Apteka — Insulina, 80 zł* lub *Stacja — Paliwo, 150 zł*).
2. Telefon generuje **jednorazowy podpisany pakiet binarny** z numerem seryjnym transakcji (nonce) i wyświetla go jako **kod QR** (obsługa identyczna jak BLIK).
3. **Kasjer / Aptekarz (POS offline)** skanuje QR kamerą → bez żadnego dostępu do sieci weryfikuje podpis kluczem publicznym wystawcy i sprawdza limit kasowy (*floor limit*) → widzi zielone **„Zweryfikowano — gwarancja rozliczenia”**, odejmuje sztukę towaru z lokalnego magazynu (**CRDT `PN-Counter`**) i wydaje towar.

### Krok C: Wykrywanie konfliktu po powrocie sieci (`double-spend`)
- W demo nieuczciwy użytkownik wydaje **ten sam skopiowany voucher offline** w wielu kasach (np. Sklep A i Sklep B), zanim wróci internet.
- Po powrocie łączności **deterministyczny silnik rozliczeń** wykrywa wszystkie konflikty `double-spend`, blokuje klucz oszusta, **wypłaca należność każdemu uczciwemu sklepowi** (którego paragon przeszedł lokalną weryfikację podpisu i limitu) i pokazuje jawny audyt ekspozycji banku oraz zbieżny stan magazynu (`PN-Counter` bez ukrytego oversellu).

### Krok D: Meldunek w schronie i szukanie rodziny bez RODO (`SafeRoster`)
1. Obywatel podchodzi do punktu ewakuacyjnego / schronu i pokazuje **ten sam kod QR** (lub podaje imię, nazwisko i rok urodzenia).
2. Tablet schronu **nie przechowuje jawnych danych osobowych** — liczy `SHA-256` i ustawia bity w **Filtrze Blooma** stałego rozmiaru (`1–4 KB` w zależności od pojemności schronu).
3. **Bezkonfliktowy CRDT stałego rozmiaru:** scalenie list z wielu schronów (przez kod **QR** lub chwilowe 2G) to po prostu **bitowe `OR`** dwóch Filtrów Blooma (operacja przemienna, łączna, idempotentna — rozmiar nigdy nie rośnie).
4. **Bliski (tryb „Szukam rodziny”)** wpisuje offline `Janina Kowalska, 1954` → sprawdza hash w lokalnie zsynchronizowanych filtrach i dostaje natychmiastowe potwierdzenie punktu ewakuacyjnego bez ujawniania danych innych osób.

---

## 3. Wyniki backtestu i uczciwe ograniczenia

Prototyp i deterministyczny backtest działają w `examples/demo-starter` (`uv run --locked python -m demo_api.analyses.tarczapass.backtest`, `n = 10` syntetycznych scenariuszy blackoutu, zweryfikowane `2026-12-05`). Są to deterministyczne testy prototypu (`[verified in code/data]`), a nie dane terenowe ani zatwierdzone twierdzenia w [brief.md](../brief.md#approved-claims). Baseline to naiwna synchronizacja offline z tymi samymi podpisami Ed25519, ale bez limitu kasowego, ze stanem magazynu LWW, rozliczeniem *first-arrival-wins*, JSON-em oraz jawną listą 8-bajtowych tagów zamiast Filtra Blooma:

| Metoda | `n` | Wykryte `double-spend` | Odmowy uczciwym | Nieopłaceni sprzedawcy | Ekspozycja banku (zł) | Błąd stanu magazynu (szt.) | Ukryty oversell | Fałszywe „bezpieczny” | Bajty syncu (łącznie) | Bajty listy schronów (łącznie) |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline: naive offline sync | 10 | 10/10 | 2 | 16 | 0 | 11 | 1 | 0/80030 (`0.00%`) | 7 411 B | 103 840 B |
| **TarczaPass** | **10** | **9/9** | **6** | **0** | **650** | **0** | **0** | **2502/80030 (`3.13%`)** | **984 B** | **20 084 B** |

Kluczowe przypadki z backtestu (`[verified in code/data]`):
- **`blackout_90s` (domyślne demo 90 s):** `0` nieopłaconych sprzedawców (vs `1`), błąd magazynu `0` (vs `1`), sync **`96 B`** (vs `680 B` JSON — **7.1x mniej**), roster **`1 866 B`** (vs `7 216 B` — **3.9x mniej**), false positives Blooma `11/8003` (`0.14%`), ekspozycja banku `50 zł`.
- **`double_spend_burst` (1 voucher w 5 kasach):** `0` nieopłaconych sprzedawców (vs `4`), sync **`150 B`** (vs `1 064 B`), ekspozycja banku `200 zł` (lub `100 zł` w `burst_tight_limit` przy limicie kasowym `100 zł`).
- **`overloaded_shelter` vs `overloaded_big_filter` (`3 000` osób):** filtr `1 KB` daje `25.15%` false positives (`2013/8003`), natomiast skalowany filtr `4 KB` (`k=7`) obniża je do **`0.27%`** (`22/8003`) przy **`5 935 B`** (vs `26 416 B` w baseline).

### Uczciwe ograniczenia (Honest misses — `[verified in code/data]`)
- **Ekspozycja banku przy `double-spend`:** gwarancja wypłaty uczciwym sklepom przenosi stratę z kasjera na wystawcę (`50–200 zł` w testowanych scenariuszach); limit per-kasa nie zatrzymuje atakującego odwiedzającego wiele różnych kas offline, ale twardo ogranicza ryzyko do ustalonego limitu awaryjnego.
- **Fałszywe trafienia Filtra Blooma:** przy przepełnionym schronie (`3 000` osób w `1 KB`) odsetek rośnie do `25.15%` — dlatego w `solution/` schron musi dobierać rozmiar filtra (`1 KB` do ~1000 osób, `4 KB` dla dużych hal).
- **Małe schrony (`60` osób):** stały rozmiar Filtra Blooma (`550 B`) bywa minimalnie większy niż lista 8-bajtowych tagów (`496 B`).
- **Ostatnia sztuka towaru (`last_insulin_vial`):** `PN-Counter` bezbłędnie raportuje stan `-1` po połączeniu (zero ukrytego oversellu), ale fizycznie nie może powstrzymać dwóch rozłączonych kas przed jednoczesną sprzedażą ostatniej fiolki offline.
- **Zbyt niski limit kasowy (`tight_floor_limit`, `100 zł`):** odrzuca `2` legalne zakupy offline powyżej limitu, które baseline przepuszcza.

---

## 4. Podział prac na 3 osoby

| Rola | Zakres w kodzie (`solution/`) | Główne dostarczalne elementy |
|---|---|---|
| **Osoba 1 — `TarczaPay` Core (Kryptografia & Rozliczenia)** | Podpisy `Ed25519` / `Web Crypto API`, binarny pakiet wydatku (`<100 B`), weryfikacja offline w POS, silnik rozliczeń z detekcją `double-spend` i `PN-Counter` CRDT dla magazynu | Deterministyczny silnik + testy jednostkowe i backtest (`0` nieopłaconych sprzedawców, błąd magazynu `0`) |
| **Osoba 2 — `SafeRoster` & Warstwa Offline/QR** | Filtr Blooma (`Uint8Array` + `SHA-256` + adaptacyjny rozmiar `1 KB`/`4 KB` + łączenie bitowym `OR`), `IndexedDB`, `Service Worker` (Tryb Samolotowy), generowanie i skanowanie QR | Działający tryb samolotowy, testy przemienności/idempotentności `OR` i false positive rate `<1%` |
| **Osoba 3 — UI Kryzysowy (OLED), Demo & Prezentacja** | 3 kontrastowe ekrany OLED (AAA, 2-tap): *Obywatel* (QR + Szukam bliskiego), *Kasjer/Schron* (skaner QR + magazyn), *Centrum Rozliczeń* (audyt `double-spend` + licznik bajtów). Hosting + deck przed `11:45` | Dopracowane demo 90 s pod 20% UX, publiczny hosting (§4 ust. 3), gotowa prezentacja |

---

## 5. Model biznesowy, sprzedaż i dopasowanie do Jury

- **Użytkownicy:** mieszkańcy (paszport QR), kasjerzy w sklepach/aptekach/stacjach (POS offline), wolontariusze w schronach.
- **Kupujący & Peacetime ROI (dlaczego płacą w zwykły piątek, nie tylko w wojnie):**
  1. **Sieci retail, apteki i stacje paliw (B2B SaaS — „Ubezpieczenie od awarii terminali”):** każda godzina awarii operatora płatności lub chmury oznacza realną utratę przychodu (`[hypothesis]` do walidacji w pilotażu); prosty abonament za punkt POS lub mikro-prowizja od transakcji awaryjnych.
  2. **Banki i operatorzy płatności (White-Label SDK):** wpinają moduł do istniejącej aplikacji mobilnej / mObywatela, co usuwa problem dystrybucji aplikacji podczas blackoutu (bezpośrednie dopasowanie do tezy **Fintech + B2B SaaS** funduszu **Kogito Ventures**, `[confirmed in source]`).
  3. **Samorządy i imprezy masowe (`SafeRoster`):** finansowanie modułu schronów z programu **OLiOC (`33,9 mld zł` `[confirmed in source]`)** oraz w czasie pokoju RODO-bezpieczny check-in na festiwalach/maratonach.
- **Kryteria BHL 2026 ([event.md](../event.md#judging)):**
  - *Innowacyjność (30%):* Kryptografia offline + detekcja `double-spend` + Filtry Blooma (`OR`-CRDT) bez RODO.
  - *Inżynieria odpornościowa (20%):* 100% Tryb Samolotowy, pakiety `96 B` (sync) / `1.8 KB` (roster) (`[verified in code/data]`), OLED Battery Saver.
  - *Praktyczne zastosowanie (20%):* Pełna pętla od wydania paszportu przez zakup/meldunek po rozliczenie i odnalezienie rodziny.
  - *Design i UX (20%):* 2 kliknięcia jak w BLIK-u, kontrast AAA, brak instrukcji.
  - *Kompletność (10%):* Zmierzony backtest, deterministyczne rozwiązywanie konfliktów, darmowy hosting.

---

## 6. Szybki test falsyfikacji (Go/No-Go < 60 min)

Zgodnie z [ideas.md](../ideas.md#falsification-standard-candidate-card-template):
- **Status:** **`hypothesis`** — wstępny backtest prototypu w `examples/demo-starter` (`uv run --locked python -m demo_api.analyses.tarczapass.backtest`, `n=10`, `[verified in code/data]`) potwierdza mechanizm `TarczaPay` (`0` nieopłaconych sprzedawców, `0` błędów stanu magazynu, `96 B` sync w `blackout_90s`), ale wymaga ograniczenia fałszywych trafień `SafeRoster` oraz wypełnienia pełnej karty kandydata w [ideas.md](../ideas.md#falsification-standard-candidate-card-template) przed zespołową promocją do `go` / `go with changes`.
- **Ostatni test przed `solution/` (< 30 min):** Zweryfikować skanowanie kodu QR (`96 B` voucher oraz `1–4 KB` Filtr Blooma) z ekranu na kamerę smartfona w rzeczywistym oświetleniu sali The Tides przy włączonym Trybie Samolotowym — próg zaliczenia: odczyt `< 2 s` w `10/10` prób.
