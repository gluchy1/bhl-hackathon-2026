# Propozycja MVP do decyzji zespołu: Wyprzedzająca Ewakuacja Powodziowa Offline (**„Polski Offline FloodMapp + Genasys EVAC”**)

> **Status (2026-12-05):** propozycja czeka na decyzję zespołu, razem z [rekomendacją sędziego (Handoff)](../ideas.md#current-status-2026-12-05-2100). Jej rdzeń, czyli prognoza „za ile godzin woda dojdzie do tej drogi” z `EMSR756 + DEM + OSM`, **nie był backtestowany bezpośrednio**. Pokrewne testy na prawdziwych danych z powodzi 2024 wypadły tak:
> - [floodroute](../research/idea-tests/floodroute.md): przejezdność dróg na podstawie wodowskazów, **no-go**, 47/100; wynik powtórzony w [niezależnym review](../research/idea-tests/floodroute-review.md);
> - [floodmap](../research/idea-tests/floodmap.md): mapa zalewu z Sentinel-1, **no-go**, 31/100;
> - [floods-navigation](../research/idea-tests/floods-navigation.md): research, wniosek „nie przewidujemy przejezdności”, bo czasu dojścia wody nie da się uczciwie zwalidować, a HAND/DEM zaniża zasięg zalewu;
> - podobny pomysł „Water-to-Door Clock” leży w [backlogu](../ideas.md#divergent-swarm-backlog-2026-12-05) z powodem odrzucenia.
>
> Wybór tej propozycji oznacza świadome pójście wbrew tym wynikom. Ograniczenia i warunki są wtedy w [ideas.md](../ideas.md#current-status-2026-12-05-2100).

> **Koncepcja w 1 zdaniu:** Aplikacja działająca w **Trybie Samolotowym**, która łączy spakowane offline dane satelitarno-terenowe (**Copernicus `EMSR756` + wysokości terenu `DEM` + graf dróg `OSM`**) z szybkimi lokalnymi aktualizacjami poziomu wody/blokad (`QR / SMS`), aby powiedzieć użytkownikowi **ile czasu zostało zanim jedyna sucha droga zniknie pod wodą** i poprowadzić go bezpieczną trasą ewakuacji.

Powiązane dokumenty w repo: [event.md](../event.md#judging) (kryteria `30/20/20/20/10` i deadline'y), [brief.md](../brief.md#approved-claims) (zatwierdzone fakty), [data-sources.md](../data-sources.md#domain--regulatory-evidence) (źródła danych), [research/07-cer-prior-art-and-pitch-notes.md](../research/07-cer-prior-art-and-pitch-notes.md) (desk research: CER, prior art i `EMSR756`), [plan.md](../plan.md#hackathon-schedule) (harmonogram).

---

## 1. Dlaczego akurat ten pomysł? (Benchmark startupów + przewaga na BHL)

Na świecie ten problem rozwiązują już dochodowe startupy, ale **wszystkie mają jedną wspólną lukę** pod wymagania *Cyfrowej Tarczy*:

| Startup / System | Co robi świetnie | Czego mu brakuje (nasza przewaga) |
|---|---|---|
| **ICEYE** (PL/FI) & **SENSORBITE** (PL, projekt *TURIA*) | Satelitarny radar (SAR) mapuje zalania przez chmury; CBK PAN ma z ICEYE umowę na monitoring powodziowy. | Działa dla sztabów i ubezpieczycieli **w chmurze** — nie prowadzi mieszkańca ani kierowcy offline. |
| **FloodMapp** (AU/US) & **Previsico** (UK) | Prognozują zalewanie konkretnych ulic zanim nadejdzie szczyt fali i ostrzegają kierowców (np. w Waze). | Wymagają **internetu i sieci GSM** — po zalaniu lub wyłączeniu stacji bazowych przestają działać. |
| **Genasys EVAC** (US) | Zamiast jednego alarmu na pół kraju zarządza ewakuacją po konkretnych strefach i korytarzach. | Chmurowy system telekomunikacyjny. |
| **OsmAnd / Organic Maps / GdzieSięUkryć.pl** | Działają offline lub mają punkty schronień w Polsce (`88 218` punktów). | Widzą mapę „na teraz”, **nie przewidują które ulice zaleje za 1–3 godziny**. |

- **Przewaga na sali BHL:** Płatności offline robią już `2` zespoły, „blockchain / przesyłanie map offline” robi niemal każdy, a tablice zgłoszeń i zwykłe mapy schronień są zatłoczone. **Czasowego routingu powodziowego offline nie robi nikt.**
- **Uczciwa lekcja z `EMSR756` ([07-cer-prior-art-and-pitch-notes.md](../research/07-cer-prior-art-and-pitch-notes.md)):** Wiemy, że same mapy satelitarne z orbity potrafią mieć wielogodzinne opóźnienie (w powodzi 2024 PKP PLK otwierało tory `8h 49m` przed mapą EMS), a bez internetu telefon nie łączy się z satelitą na żywo. Dlatego **dane satelitarno-terenowe dają offline'ową bazę wysokościowo-zalewową, a szybkie lokalne delty z terenu/wodowskazu (`QR` / `1× SMS`) korygują stan fali bez czekania na kolejnego satelitę**.

---

## 2. Co dokładnie robi aplikacja? (Przepływ krok po kroku)

Jedna lekka aplikacja **Offline-First PWA** (`Service Worker` + lokalna baza w przeglądarce), spakowana dla konkretnego regionu powodziowego (np. **Nysa / Kłodzko** z prawdziwego śladu **Copernicus `EMSR756`** lub **Warszawa Powiśle**). Działa w pełnym **Trybie Samolotowym** w czytelnym trybie wysokiego kontrastu (max `2–3` kliknięcia na akcję).

1. **Suwak czasu i poziomu fali offline (`Teraz → +2h → +4h`):**
   - Spakowany z góry model łączy historyczny ślad satelitarny (`EMSR756`), ukształtowanie terenu (`DEM`) oraz sieć dróg (`OSM`).
   - Użytkownik (lub sztab) może przesuwać prognozowany przybór wody w czasie całkowicie bez internetu i od razu widzi, które drogi znikają pod wodą jako pierwsze.
2. **Licznik czasu ewakuacji z GPS (`Kiedy musisz wyjść?`):**
   - Na podstawie pozycji **GPS** użytkownika aplikacja wylicza nie tylko najkrótszą drogę, ale **czy zdążysz przejechać lub przejść daną ulicę zanim osiągnie ją prognozowana woda**.
   - Wyświetla jeden prosty, spokojny komunikat stresowy (zero „poczucia winy” i zero ujawniania danych sąsiadów):
     - **Stan ucieczki:** *„Masz ok. 50 min na wyjazd suchą drogą — kieruj się trasą na wyższy teren do [Punkt bezpieczny]”*.
     - **Jawny stan odmowy (gdy wyjazd jest odcięty):** *„Brak bezpiecznej trasy kołowej — nie wjeżdżaj w wodę, przejdź na wyższe piętro / punkt zbiorczy”* (twarde blokowanie zalanych dróg zamiast ryzykownych tras).
3. **Lekka aktualizacja bez internetu (gdy „nie zaktualizowałem danych przed awarią”):**
   - Zamiast nierealnego przesyłania całych map przez Bluetooth/blockchain, zaktualizowany graf ładuje się raz w PWA, a między urządzeniami (ratownik ↔ mieszkaniec ↔ punkt zbiorczy) przesyłamy **tylko malutką deltę zmian (`<100 B` przez kod QR lub 1 SMS)**: nowy stan poziomu rzeki lub nowo zablokowaną ulicę.
   - Po odzyskaniu internetu zmiany synchronizują się z sztabem, z jawnym oznaczeniem danych niepotwierdzonych vs potwierdzonych przez służby.

---

## 3. Czego świadomie **NIE** robimy w MVP (żeby dowieźć przed Nd `09:30`)

- **Nie udajemy odbioru satelity „na żywo” w trybie samolotowym** — mówimy wprost, co jest spakowane z góry (`Copernicus EMSR756 + DEM + OSM`), a co jest aktualizowane lokalnie (`QR / SMS / powrót sieci`).
- **Nie robimy „blockchaina” ani płatności krypto** — oszczędzamy czas i unikamy zatłoczonych, nieprzekonujących tematów.
- **Nie robimy wykrywania seniorów obok ani UX grającego na poczuciu winy** — ze względu na RODO, bezpieczeństwo fizyczne i przejrzystość pod stresem (`20% UX`).
- **Nie stosujemy miękkich kar w routingu** — droga zagrożona przy danym poziomie wody jest **twardo wyłączona** z trasy (nigdy nie kierujemy auta w wodę).

---

## 4. Dopasowanie do kryteriów Jury (`30/20/20/20/10`) i model biznesowy

| Kryterium | Dlaczego ten MVP zbiera punkty |
|---|---|
| **Pomysłowość i innowacyjność (`30%`)** | Czasowe wyznaczanie trasy ewakuacji przed nadchodzącą falą (połączenie danych satelitarno-wysokościowych z GPS) — wyróżnia się na tle zwykłych map schronień i komunikatorów. |
| **Odporność / Offline (`20%`)** | 100% działania w Trybie Samolotowym (przeładowanie strony bez sieci, zapis stanu lokalnie, aktualizacja poziomu fali i blokad przez mikro-pakiet QR `<100 B`). |
| **Praktyczne zastosowanie (`20%`)** | Realna pętla od ostrzeżenia przez decyzję (*kiedy wyjść i którędy*) aż po synchronizację ze sztabem; czytelny stan „brak bezpiecznej trasy”. |
| **Design i UX (`20%`)** | Wysoki kontrast, jeden główny ekran z licznikiem czasu i trasą, 2 kliknięcia bez instrukcji. |
| **Kompletność i wdrożenie (`10%`)** | Mierzalne testy offline (0 tras przez zalane drogi przy danym poziomie fali), działający deploy na publicznym hostingu, jasny model biznesowy. |

**Kto za to płaci w Polsce (Peacetime ROI):**
1. **Ubezpieczyciele (PZU, Warta, ERGO):** powiadomienia wyprzedzające dla klientów i firm (*„przeparkuj flotę / zabezpiecz magazyn, za 3h woda odetnie dojazd”* — dokładnie model **FloodMapp** i **Previsico**).
2. **Samorządy (`OLiOC` `33,9 mld zł` w latach 2025–2026) i floty ratunkowe/logistyczne:** strefowa ewakuacja zamiast jednego ogólnego Alertu RCB na całe województwa.

---

## 5. Pierwsze kroki po akceptacji w `solution/`

1. Wybrać jeden wycinek testowy (rekomendacja: **Nysa / Kłodzko** pod prawdziwy ślad **Copernicus `EMSR756`** lub **Warszawa Powiśle**) i wpisać wszystkie użyte zbiory (`OSM`, `EMSR756`, `DEM`) do [data-ledger.md](../../submission/data-ledger.md).
2. Zbudować lekki offline'owy graf dróg z przypisanymi progami wysokościowymi zalania + deterministyczny router czasowy z testem bezpieczeństwa (`0` tras przez odcięte krawędzie).
3. Zbudować PWA z trybem samolotowym, suwakiem fali, licznikiem czasu ewakuacji z GPS oraz skanerem/generatorem małego QR z aktualizacją poziomu wody/blokady.
