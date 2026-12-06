# Ściąga przed jury (wersja „wytłumacz mi jak pięciolatkowi”)

Wszystkie liczby: [approved claims](../prep/brief.md#approved-claims) i [data.md](../solution/docs/data.md). Nie wymyślaj innych.

## 1. Co to jest — w jednym zdaniu

> **Silnik (SDK), który na telefonie/laptopie, bez internetu, przewiduje, które drogi zaleje w najbliższych godzinach, i wyznacza trasę omijającą wodę dla konkretnego pojazdu.**

- **Nie** jesteśmy aplikacją dla ludzi. Sprzedajemy klocek, który firmy od nawigacji/flot (Sygic, HERE, NaviExpert, Inelo/FireTMS, Abakus) wkładają do swoich produktów. Stąd **B2B2B**: my → platforma → flota (kierowca, dyspozytor).
- Pytanie, na które odpowiadamy: **„Którą trasą wysłać TEN pojazd w ciągu 0–24 h, skoro osobówka przejedzie 15 cm wody, a ciężarówka 45 cm — i nie ma zasięgu?”**

## 2. Dane — co, skąd i po co

| Dane | Co to jest (po ludzku) | Po co nam |
|---|---|---|
| **Copernicus DEM (30 m)** | Mapa wysokości terenu, kratka 30×30 m | Wiemy, które miejsca leżą nisko względem rzeki |
| **ISOK** (mapy zagrożenia powodziowego) | Oficjalne strefy „tu zalewa raz na 10/100/500 lat” + strefy przerwania wału | Podpowiedź (prior), **nigdy** sama nie blokuje drogi |
| **IMGW** (wodowskazy) | Aktualny poziom rzeki w cm, progi ostrzegawczy/alarmowy | Główne wejście: ile wody jest teraz i czy rośnie |
| **OSM** | Sieć dróg z mostami i prędkościami | Graf, po którym jeździ A\* |
| **Sentinel-1 GFM** | Zdjęcie radarowe z satelity, gdzie była woda | Opcjonalne; może tylko **podnieść** ryzyko, nigdy obniżyć |
| **EMSR756** (Copernicus EMS) | Mapa faktycznie zalanych terenów z powodzi 09.2024 | **Tylko do sprawdzania** (prawda). Silnik nie może jej czytać — pilnuje tego test |

Wszystko zapakowane w **RegionPack** — jeden plik na region, **0,81–2,32 MB** (limit 5 MB). Mamy 3 regiony: **Nysa 2024**, **Krapkowice 2024** (prawdziwa powódź, z prawdą EMS) i **Warszawa Powiśle** (bez historii — pokaz, że działa na nowym miejscu).

## 3. Jak działa aplikacja (to, co widać na demo)

1. Raz otwierasz stronę z internetem → Service Worker zapisuje wszystko.
2. Wyłączasz internet (tryb samolotowy), odświeżasz → **działa dalej**. Zero serwerów map, zero zapytań w tle.
3. Wybierasz region i korytarz (start → cel), profil pojazdu, poziom wody, horyzont czasu (T+0…T+24 h).
4. Widzisz dwie trasy:
   - **szara kropkowana** = zwykłe najkrótsze A\* (jak każda nawigacja) — wjeżdża w wodę,
   - **czarna ciągła** = nasza, omija wodę (bursztynowe przerywanie = odcinek CAUTION).
5. Karta telemetrii pokazuje czas obliczeń w ms — dowód, że liczy na urządzeniu.

## 4. Algorytm w 4 krokach (wersja „dla babci”)

**Krok 1 — Teren: „jak wysoko nad rzeką jest ta kratka?”**
Od wysokości terenu odejmujemy poziom rzeki → **REM** (wysokość względna). Potem liczymy **spill level**: na jakim poziomie wody kratka *faktycznie połączy się z rzeką*. Dzięki temu dołek za wałem nie „zalewa się” magicznie, jeśli woda nie ma jak tam dojść (to nie jest „wanna” — liczy się łączność).
👉 Liczone raz, offline, siedzi w paczce.

**Krok 2 — Prognoza poziomu wody: „ile będzie wody za X godzin?”**
Bierzemy odczyt z wodowskazu, tempo wzrostu i wiek odczytu. Trend jest **tłumiony** (żeby za 24 h nie wyszło 10 metrów). Im starszy odczyt i dalszy horyzont, tym **szersze pasmo niepewności** → dostajemy 3 scenariusze: **P10 / P50 / P90** (optymistyczny / środkowy / pesymistyczny).
Stary, brakujący lub poza zakresem odczyt → status **UNCERTAIN** (uczciwie mówimy „nie wiemy”).

**Krok 3 — Mapa zalania: „która kratka pod wodą i jak głęboko?”**
Kratka jest zalana, jeśli prognozowana woda ≥ jej spill level; głębokość = woda − wysokość kratki. Do tego mała regresja logistyczna (`p_flood`) łączy: nadwyżkę wody, strefy ISOK, nachylenie, scenariusz przerwania wału, opcjonalnie satelitę. Wagi to malutki JSON w paczce.

**Krok 4 — Trasa: A\* z trzema strefami, świadome czasu**
Każdy odcinek drogi oceniamy **w momencie, gdy pojazd tam dojedzie** (nie teraz!), dla jego głębokości brodzenia (osobowy 15 cm / van 30 cm / ciężarowy 45 cm):

| Strefa | Kiedy | Co robi router |
|---|---|---|
| 🔴 **BLOCKED** | środkowa prognoza głębokości ≥ limit pojazdu (lub wysokie p_flood) | Odcinek wykluczony |
| 🟠 **CAUTION** | pesymistyczna prognoza ≥ limit (lub średnie p_flood) | Odcinek kosztuje **×4** czasu |
| ⚪ **CLEAR** | brak sygnału | Normalny koszt |

Jeśli nie da się dojechać → **NO_SAFE_ROUTE** (jawna odmowa zamiast zgadywania). Mosty: ignorujemy wodę pod przęsłem, dopóki woda nie przekroczy 5 m zapasu; przy niepewnych danych most idzie w CAUTION.

**Bonus, który warto powiedzieć:** silnik jest napisany 2× — w Pythonie (referencja) i w TypeScript (przeglądarka) — i test „golden vectors” pilnuje, że oba dają **identyczne** trasy.

## 5. Liczby do wykucia (tylko te!)

- **0/120** testowych tras nasz silnik wysłał w obserwowaną wodę. Zwykłe A\*: **39/120**. Statyczne ISOK: **1/120**.
- **62 vs 75** — tyle tras niepotrzebnie odcinamy my vs statyczne ISOK (−17%).
- **39/40 (98%)** zalanych odcinków dróg oznaczyliśmy, mając tylko dane z 5:01 rano. Reguła „sam wodowskaz + progi”: **0/40**.
- **< 10 ms** na obliczenie mapy + obu tras w przeglądarce, offline (limit 20 ms).
- **0,81–2,32 MB** na region.

**Jak to sprawdzaliśmy (backtest):** progi i reguły zapisane w gicie **przed** pierwszym uruchomieniem (pre-rejestracja). Wagi uczymy na Nysie → testujemy na Krapkowicach, i odwrotnie (walidacja krzyżowa — model nie widzi odpowiedzi). Liczymy tylko wewnątrz obszaru, który EMS faktycznie zmapował, bez stałej wody (rzeki).

## 6. Słabe strony — powiedz je SAM, zanim jury zapyta

- **Mapa komórkowa jest słaba** (CSI 0,021 vs 0,241 dla ISOK). Produktem jest **trasa**, nie ładna mapa.
- **Za dużo zamykamy:** 14,6% ocenianej sieci dróg. Wolimy fałszywy alarm niż wysłać auto w wodę.
- **Jedna powódź, dwie zlewnie** — mało danych. Niezależny test na trzeciej powodzi = roadmapa.
- **Nie twierdzimy, ile godzin wcześniej ostrzegamy** — tego nie dało się zwalidować na jednym zdjęciu satelitarnym.
- **Jedyny przeoczony odcinek** (Krapkowice #419) to lokalne podtopienie poza strefami ISOK — model rzeczny tego nie widzi.
- DEM 30 m to model powierzchni (budynki, drzewa zawyżają teren). Roadmapa: LiDAR w miastach.

## 7. Trudne pytania — odpowiedź w 1 zdaniu

- **„Satelity już to robią (Copernicus, ICEYE)?”** → Satelity pokazują, co *już* zalało, z opóźnieniem godzin i online. My przewidujemy *zanim* i *bez sieci*.
- **„FloodMapp + Waze / Google Flood Hub?”** → Chmura. Pada GSM — znikają. My działamy na urządzeniu.
- **„Czemu Sygic nie napisze tego sam?”** → Oni robią nawigację, nie hydrologię (DEM + ISOK + IMGW + walidacja). Dla nich jesteśmy modułem, nie konkurencją.
- **„Kto płaci, skoro powódź raz na kilka lat?”** → Dodatek do istniejącego abonamentu flotowego + floty infrastruktury krytycznej (energetyka pod CER/NIS2) + służby (program OLiOC, 33,9 mld zł na 2025–2026).
- **„Co jak wodowskaz padnie?”** → Pasmo niepewności rośnie z wiekiem odczytu, status UNCERTAIN, bez odczytu nic nie jest twardo blokowane — ryzykowne odcinki idą w CAUTION.
- **„Skąd wiecie, że działa?”** → Pre-rejestrowany backtest na prawdziwej powodzi 2024, walidacja krzyżowa Nysa ↔ Krapkowice, zero przecieku prawdy (test to pilnuje).
- **„Czemu A\*, a nie Dijkstra?”** → A\* to Dijkstra z podpowiedzią kierunku (odległość w linii prostej / max prędkość) — ta podpowiedź nigdy nie przeszacowuje, więc wynik jest ten sam, tylko szybciej.

## 8. Czego NIGDY nie mówić

- ❌ **„bezpieczna trasa”** → ✅ „brak sygnału zagrożenia w naszych danych”. To wspomaganie decyzji, nie autopilot.
- ❌ „nasza mapa jest dokładniejsza niż ISOK” — **nie jest**.
- ❌ „ostrzegamy X godzin wcześniej” — niezwalidowane.
- ❌ „AI / deep learning” — to fizyka terenu + mała regresja logistyczna (i to jest zaleta: działa w kilka ms i da się wytłumaczyć).
- ❌ Żadnych liczb spoza sekcji 5.

## Słowniczek na szybko

- **A\*** — algorytm najkrótszej ścieżki w grafie dróg.
- **REM** — wysokość terenu nad lustrem rzeki.
- **Spill level** — poziom wody, przy którym kratka łączy się z rzeką.
- **P10/P50/P90** — optymistyczna / środkowa / pesymistyczna prognoza.
- **ISOK** — państwowe mapy zagrożenia powodziowego.
- **EMSR756** — zdjęcie satelitarne zalania z 2024, nasza „prawda” do testów.
- **CSI** — miara trafności mapy (0 = beznadziejnie, 1 = idealnie).
- **Golden vectors** — zestaw testów, który gwarantuje, że Python i przeglądarka liczą identycznie.
- **Service Worker / PWA** — mechanizm przeglądarki, który pozwala stronie działać offline.
