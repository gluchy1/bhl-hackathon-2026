# 00: Synteza roju dywergentnego (idea-swarm-2)

Stan na 2026-12-05, około 17:40. Dane wejściowe to g1, g2, g3 i g5. **g4 i g6 nie dotarły**: oba wątki zakończyły się błędem „Connection stalled repeatedly” (`runs/g4.err`, `runs/g6.err`), więc ich perspektyw brakuje. Oceny wystawiłem według [rubryki 06 §4](../06-judging-fit.md#4-scoring-rubric-for-any-idea-apply-before-and-after-building) bez zmian. Wynik = Σ(waga × ocena) × 20, gdzie wagi to I .30 / T .20 / P .20 / D .20 / C .10. Przy niepewności stawiam połówki. **Różnica ±3 pkt to szum.** Wszystkie wyniki to prognozy na niedzielę, nie dowód. Kroki 1–3 napisałem przed otwarciem [00-synthesis](../00-synthesis.md) i [04-demo-fit](../04-demo-fit.md).

## 1. Inwentarz (29 pomysłów → 24 po scaleniu)

| # | Pomysł | Gen. | Tor | Jedno zdanie |
|---|---|---|---|---|
| A | **Reach-Check** + Siren Gap Map | g1+g3 | 3 | Kto nie usłyszał alertu lub syreny: offline „słyszałem / nie”, sołtys odhacza ulice, scalenie w mapę luk |
| B | **Wave Relay** + Water-to-Door Clock | g1+g5 | 3/1 | „Do twojej ulicy woda dojdzie za N h”, replay powodzi 2024 offline |
| C | Proof Pocket + GNSS Trust Meter | g1+g5 | own/2 | Wykrycie zagłuszania GNSS, podpisany log jako dowód |
| D | **PowerCard** | g1 | 4/1 | QR na drzwiach: „ile godzin pracy tlenu lub respiratora zostało”, wolontariusz sortuje ulicę |
| E | Analog Mode Kit | g1 | 4 | Generator trybu ręcznego dla gminy lub wodociągu po ataku IT |
| F | Assist-Drill | g1 | 1 | Ćwiczenie ewakuacji osób z niepełnosprawnościami, raport luk |
| G | AlertGap | g1 | 3 | Zegar decyzji o wysłaniu alertu, eksport CAP |
| H | Alert Lens | g2 | 3 | Alert RCB jako karta UA/EN/łatwy tekst, offline |
| I | Silent Siren | g2 | 3 | Mikrofon wykrywa polską syrenę, błysk i ekran dla głuchych |
| J | Barn Guardian | g2 | 4 | Zegar ryzyka dla budynków inwentarskich po utracie zasilania |
| K | Boil Notice Desk | g2 | 4 | Reguły „gotuj wodę”, gotowy komunikat, pętla zwolnienia |
| L | Voice Codec | g2 | 3/1 | Sitrep w ~10 słowach z sumą kontrolną, czytany przez radio |
| M | Pharmacy Passport | g2 | 1 | Podpisana karta pacjenta (QR) i księga wydań CRDT, wykrycie podwójnego wydania |
| N | Tanker Passport | g2 | 1 | Podpisana etykieta QR pochodzenia wody z beczkowozu |
| O | Blackout Sentinel | g3 | 3 | Ładowane telefony jako czujniki zaniku sieci, kworum |
| P | Glass Drop | g3 | 1 | Podpisany biuletyn przez animowany QR i dźwięk, z retransmisją |
| Q | Sky Ear | g3 | 3 | Akustyczna sieć wykrywania dronów z kart przeglądarki |
| R | Mówię-Raport | g3 | 3 | Głos w dowolnym języku → strukturalny raport, na urządzeniu |
| S | Pendrive Courier | g3 | own | Synchronizacja delt CRDT przez pendrive |
| T | Battery-Budget Radio | g3 | 4 | Konsola Meshtastic racjonująca łącze według baterii |
| U | **Hours of Safety** | g5 | 4 | Za ile godzin mieszkanie wychłodzi się w blackoucie, kalibracja termometrem |
| V | Time to Silence | g5 | own | Kiedy padną BTS-y i gdzie postawić przekaźnik |
| W | Door-Knock Priority Map | g5 | 1 | Siatka 65+ i bloki z windą jako mapa priorytetu odwiedzin |
| X | Grid Stress Compass | g5 | 4 | Rezerwy PSE jako „przygotuj się do czwartku” |
| Y | Water-Gap Map | g5 | 1 | Komórki bez źródła wody w zasięgu, przeciąganie beczkowozu |
| Z | Corroboration Lens | g5 | 3 | Zgłoszenia oznaczane wg wodowskazów |

**Sygnały konwergencji:**
- **Zasięg ostrzeżeń** (A): g1 i g3 niezależnie, a g2 odrzucił wariant „alert do sołtysa z mapą potwierdzeń”. To najsilniejszy sygnał. Ten sam audyt NIK D/25/507 cytują g1 i g2.
- **ETA wody per adres** (B): g1 i g5.
- **GNSS** (C): g1 i g5.
- **Osoby zależne od prądu**: D, W oraz odrzucona kolejka wizyt z g2. Trzy generatory opisują tę samą lukę: brak rejestru (interpelacja 17319).
- **Wodociąg w trybie awaryjnym**: E i K.
- **Czas przetrwania gospodarstwa**: U, D i J.

## 2. Oceny (rubryka 06 §4, ściśle)

Po kontroli nowości (§2.1) obniżyłem I dla O, I, A i B.

| Pomysł | I | T | P | D | C | **Wynik** | Główna niepewność |
|---|---|---|---|---|---|---|---|
| U Hours of Safety | 4 | 3.5 | 4 | 4 | 4 | **78** | parametry budynków PL niezweryfikowane |
| D PowerCard | 4 | 3.5 | 4 | 4 | 3 | **76** | dane medyczne, brak rejestru źródłowego |
| A Reach-Check | 3.5 | 4 | 4 | 4 | 3 | **75** | ankieta BBK „Warntag” istnieje |
| M Pharmacy Passport | 3.5 | 4.5 | 3 | 4 | 4 | **75** | ryzyko prawne, karta samopodpisana |
| P Glass Drop | 4 | 4 | 3 | 4 | 3 | **74** | słaby dowód problemu, przepustowość kamery |
| H Alert Lens | 3 | 3 | 4 | 4.5 | 4 | **72** | japońska aplikacja „Safety tips” to precedens |
| B Water-to-Door | 3.5 | 3.5 | 3.5 | 4 | 3 | **71** | wiarygodność modelu, NWS w USA to robi |
| F Assist-Drill | 3 | 3 | 4 | 4 | 4 | 70 | wygląda jak lista obecności |
| N Tanker Passport | 3 | 4 | 3 | 4 | 4 | 70 | brak dowodu praktyki w PL |
| R Mówię-Raport | 3 | 4 | 4 | 4 | 2 | 70 | rozmiar modelu i WebGPU na telefonie |
| L Voice Codec | 3.5 | 4 | 3 | 3 | 4 | 69 | abstrakcyjny, istnieje PGP word list |

Reszta (I/T/P/D/C → wynik): C GNSS 3/4/3/4/3 → 68; E Analog Mode 3/4/4/3/3 → 68; J Barn 3/4/3/4/3 → 68; K Boil 3/4/4/3/3 → 68; V Time to Silence 4/3/3/4/2 → 68; W Door-Knock 3/3/4/4/3 → 68; Q Sky Ear 3.5/4/2/4/3 → 67; I Silent Siren 3/3/3/4.5/3 → 66; S Pendrive 3/5/2/3/4 → 66; Y Water-Gap 3/3/3/4/3 → 64; O Blackout Sentinel 2.5/4/2.5/4/3 → 63 (pokryty przez GridWatch); X Grid Stress 2/3/3/4/4 → 60; Z Corroboration 3/3/3/3/3 → 60; G AlertGap 2/3/3/4/3 → 58; T Radio Console 3/4/2/3/2 → 58.

Bramka 06: każdy z top-7 da się pokazać w trybie samolotowym na laptopie. Żaden nie ma dziś działającego kodu, więc nigdzie nie dałem 5.

### 2.1 Kontrola nowości (3 subagenty, 2–4 wyszukiwania na pomysł)

- **PowerCard: otwarte.** Karty QR MedicAlert są statyczne. W Saitamie godziny baterii respiratora sumuje się w papierowym podręczniku. Licznika na drzwiach z sortowaniem ulicy nie znaleziono.
- **Hours of Safety: otwarte.** Są tylko badania (RMI, SINTEF, Lund, Phius). Narzędzia konsumenckiego brak.
- **Glass Drop: otwarte jako kombinacja.** Najbliżej są blastQR (bez podpisu) i specyfikacja IETF OEPB (06.2026, sam tekst).
- **Voice Codec: otwarte w opakowaniu.** Sama technika to PGP word list i Bytewords z CRC.
- **Reach-Check: częściowo.** Ankieta BBK Warntag miała ok. 833 tys. odpowiedzi, mapy słyszalności robi NoiseCapture. Nie ma trybu offline, sołtysa ani listy „nigdy nieosiągnięci”.
- **Water-to-Door: częściowo.** NWS i FloodMapp robią to w USA. Dla Polski i dla replayu 2024 nic nie znaleziono.
- **Alert Lens: częściowo.** Japońska „Safety tips” ma szablony w 15 językach, ale online.
- **Pharmacy Passport: częściowo.** Karta jest pokryta przez SMART Health Cards i IPS. Wykrywanie podwójnego wydania między dwiema aptekami offline jest otwarte.
- **Silent Siren: częściowo.** auris (Devpost) to PWA z mikrofonem i błyskiem. Otwarte jest rozpoznanie polskiego sygnału „odwołanie alarmu”.
- **Blackout Sentinel: pokryte.** GridWatch/DumsorWatch używa identycznej metody, a ta jest opatentowana (US10566835).

## 3. Top 7 i 3 wildcardy

**1. Hours of Safety (78)**
- **Problem:** w blackoucie zimą nikt nie wie, czy zostać, czy iść do punktu ogrzewania. Dowód: [SINTEF 2023](https://sintef.no/en/latest-news/2023/for-how-long-can-you-keep-warm-during-a-power-outage).
- **Demo:** pasek „bezpiecznie do 03:40” skraca się, gdy prognoza spada o 5 °C. Potem wpisujemy dwa odczyty termometru i model dopasowuje się na scenie.
- **Nowość:** pierwsze narzędzie konsumenckie oparte na prognozie i kalibracji.
- **Odporność:** model RC i cache prognozy lokalnie.
- **Plan 24 h:** presety budynków, cache Open-Meteo, model RC z dopasowaniem, karta „wyjdź o HH:MM” z punktem ogrzewania, tryb lodówki z lekami.
- **Ryzyko:** brak synchronizacji (T 3.5), a parametry TABULA są niezweryfikowane.
- **Metryka:** błąd prognozy przy powtórzeniu opublikowanego testu wychładzania, podany jako zakres.

**2. PowerCard (76)**
- **Problem:** brak rejestru osób zależnych od prądu ([interpelacja 17319](https://api.sejm.gov.pl/sejm/term10/interpellations/17319/body)).
- **Demo:** skan drzwi pokazuje „4 h tlenu, agregat 300 m”, a ulica sortuje się według pozostałych godzin.
- **Nowość:** licznik na drzwiach i zgoda posiadacza zamiast centralnej bazy.
- **Odporność:** zero serwera, zegar działa offline.
- **Plan 24 h:** formularz karty, QR z czasem startu awarii, skaner wolontariusza, lista posortowana, scalanie list dwóch wolontariuszy.
- **Ryzyko:** wrażliwość danych medycznych, więc tylko dane syntetyczne.
- **Metryka:** czas od skanu ulicy do posortowanej listy jest krótszy niż przy kartce.

**3. Reach-Check (75)**
- **Problem:** RCB poznawało godzinę wysłania alertów nawet 8 h później ([NIK D/25/507](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,kst~d_25_507_202511281209331764328173~id0~01,typ,kj.pdf)).
- **Demo:** wstrzykujemy 10-minutowy zanik sieci i pojawia się lista „14 adresów nigdy nie usłyszało”.
- **Nowość:** tryb offline, rola sołtysa i lista nigdy nieosiągniętych.
- **Odporność:** kolejka obserwacji na urządzeniu, scalenie po połączeniu.
- **Plan 24 h:** kampania w cache, przyciski słyszałem/nie i „ulica obeszła”, CRDT, mapa luk i krzywa czasu dotarcia, symulowany zasiedlony scenariusz.
- **Ryzyko:** cienkie dane z samych telefonów jury.
- **Metryka:** 0 zgubionych potwierdzeń w N losowych partycjach.

**4. Pharmacy Passport (75)**
- **Problem:** żadne hiszpańskie pogotowie nie miało planu na blackout ([PDM 2025](https://www.cambridge.org/core/product/1182A90851E5F153DBBD4F366A41C776/core-reader)).
- **Demo:** sfałszowany QR zostaje odrzucony, a po scaleniu wychodzi podwójne wydanie leku.
- **Nowość:** wykrywanie podwójnego wydania między aptekami offline.
- **Odporność:** podpis i księga w pełni lokalnie.
- **Plan 24 h:** karta w formacie zbliżonym do SMART/IPS, Ed25519, wydanie leku offline, CRDT, ostrzeżenie.
- **Ryzyko:** prawo farmaceutyczne i słaba karta samopodpisana.
- **Metryka:** 0 niewykrytych podwójnych wydań w partycjach.

**5. Glass Drop (74)**
- **Problem:** brak autentycznego kanału informacji bez sieci. Dowód jest słaby; [OEPB](https://datatracker.ietf.org/doc/html/draft-sharma-oepb-00) potwierdza tylko, że otwartej specyfikacji brak.
- **Demo:** telefon w trybie samolotowym w 5 s dostaje ze ekranu zweryfikowaną mapę.
- **Nowość:** podpis, retransmisja i dwa kanały bez parowania.
- **Odporność:** kody fontannowe tolerują zgubione klatki.
- **Plan 24 h:** pakiet biuletynu, animowany QR, weryfikacja, tryb retransmisji, opcjonalnie ggwave.
- **Ryzyko:** tanie kamery i słabe światło. To raczej warstwa transportu niż produkt.
- **Metryka:** liczba sekund i bajtów na pakiet.

**6. Alert Lens (72)**
- **Problem:** NGO tłumaczyły alerty ręcznie w czasie powodzi ([UNHCR](https://www.unhcr.org/europe/node/24843)).
- **Demo:** wklejony prawdziwy alert w 2 s zamienia się w kartę UA z piktogramem.
- **Nowość:** dla polskich alertów nie ma nic; precedens to Safety tips.
- **Odporność:** szablony i TTS w cache.
- **Plan 24 h:** biblioteka szablonów, dopasowanie, karty PL/UA/EN i łatwy tekst, TTS.
- **Ryzyko:** T 3, bo nic się nie synchronizuje, a SOiA może dodać języki.
- **Metryka:** trafność dopasowania na zbiorze archiwalnych alertów RCB.

**7. Water-to-Door (71)**
- **Problem:** burmistrz Kłodzka dowiedział się o przerwaniu zapory od dziennikarki ([OKO.press](https://oko.press/dlaczego-burmistrz-klodzka-o-powodzi-dowiedzial-sie-od-dziennikarki)).
- **Demo:** w replayu 14.09.2024 domy zapalają się godziny przed kulminacją.
- **Nowość:** pierwsze takie narzędzie dla PL i offline.
- **Odporność:** statyczny wycinek danych.
- **Plan 24 h:** archiwum IMGW, poligony MZP, budynki OSM, ekstrapolacja trendu, lista do wydruku.
- **Ryzyko:** heurystyka zamiast hydrologii.
- **Metryka:** wyprzedzenie w godzinach na danych 2024, jako zakres.

**Wildcardy (wysoka wariancja):**
- **Voice Codec (69).** Szeptamy 12 słów przez scenę, a pełny raport odtwarza się po drugiej stronie. Twardy test: odsetek wykrytych przekłamań. Ryzyko: abstrakcja. [Dowód](https://wartowiedziec.pl/serwis-glowny/aktualnosci/77284-sluzby-mswia-wciaz-w-epoce-analogowej-potrzeba-pilnej-modernizacji).
- **Silent Siren (66).** Jury słyszy syrenę i widzi błysk, potem „ALARM ODWOŁANY”. Otwarte jest tylko rozpoznanie polskiego wzoru. Ryzyko: mikrofon i wibracje na iOS. [Dowód](https://www.rmf24.pl/polska/news-problem-z-alertami-rcb-osoby-z-niepelnosprawnoscia-wyliczaja-przeszkody-i-zawilosci,nIdn,1022758).
- **Analog Mode Kit (68).** Na scenie wyciągamy kabel, a wodociąg działa dalej z zestawu. Pomysł jest bardzo na czasie: zalecenie ministerstwa z 30.11.2026 ([Spider's Web](https://spidersweb.pl/2026/12/cyberataki-polskie-wodociagi-nowe-rekomendacje.html)). Ryzyko: wygląda jak generator dokumentów.

Pominąłem Sky Ear (dwuznaczność wojskowa) i Blackout Sentinel (pokryty przez GridWatch).

## 4. Porównanie z obecnym kierunkiem

Obecny kierunek ([00-synthesis](../00-synthesis.md), ta sama rubryka, cel na niedzielę) ma dwie opcje:
- LifeClock (ćwiczenie blackoutu i prośba o paliwo): **73**.
- Offline potwierdzenie przekazania zgłoszenia: **75**.

| Nowy pomysł | Wynik vs 73/75 | Reuse istniejącego kodu | Kombinacja |
|---|---|---|---|
| Hours of Safety 78 | +5/+3, na granicy szumu | `survival.py` (zakres zamiast punktu), `survival-chart.tsx` | ten sam silnik „czasu do zera” w skali mieszkania, tylko dla budynku zamiast agregatu |
| PowerCard 76 | +3/+1, szum | zegar `survival.py`, statyczny QR, `offline.ts` | **mocna:** prośba o wizytę lub agregat działa jak prośba o paliwo („oczekuje” do potwierdzenia) |
| Reach-Check 75 | 0/+2, szum | Ed25519, kodek QR, CRDT, warstwa PWA, czyli ~cały fallback | **najmocniejsza:** to fallback z lepszym użytkownikiem (sołtys) i tym samym audytem NIK D/25/507 |
| Pharmacy Passport 75 | szum | Ed25519, CRDT, QR, wszystkie trzy | osobna domena, niskie ryzyko techniczne |
| Glass Drop 74 | szum | Ed25519; animowany QR był już na liście „jeśli zostanie czas” | warstwa transportu dla każdej opcji |
| Alert Lens / Water-to-Door | poniżej | PWA | moduł dodatkowy do Reach-Check |

**Wniosek:** żaden nowy pomysł nie bije obecnego kierunku poza szumem. Bije go w dwóch miejscach. Pierwsze to **dowód problemu**: dla LifeClock red-team podważył tezę, że „nikt nie zna” czasu pracy na paliwie. Drugie to **użytkownik**: sołtys i wolontariusz są konkretniejsi niż dyżurny abstrakcyjnego sztabu. Warstwa offline (PWA, IndexedDB, QR, Ed25519, CRDT) i tak trzeba zbudować, a przenosi się 1:1 do A, D, M i P.

## 5. Rekomendacja (ranking)

1. **Reach-Check zbudowany na prymitywie potwierdzenia.** Gmina wysyła kampanię, sołtys ją potwierdza, mieszkańcy zgłaszają, sołtys obchodzi ulice, a po scaleniu widać mapę luk. Fallback zostaje rdzeniem, Reach-Check daje mu dowód i scenę. Najniższy koszt zmiany i pełna pętla od raportu do reakcji.
2. **PowerCard na silniku LifeClock.** Zamiast agregatu szpitala liczymy godziny pracy urządzenia w domu, a prośba o agregat ma status „oczekuje” do potwierdzenia. Daje 30% Innowacji przy otwartej niszy. Wymaga ostrożności z danymi.
3. **LifeClock bez zmian**, jeśli zespół ceni ciągłość wyżej niż nowość.
4. **Hours of Safety** jako moduł lub druga karta w opcji 2, a nie osobny produkt, bo nie ma w nim synchronizacji.
5. **Glass Drop** jako warstwa transportu do opcji 1 lub 2, tylko gdy pętla na dwóch urządzeniach działa przed 23:00.

### Ćwiczenie decyzyjne (30 min, przed 19:00)

- **0–5 min:** każdy czyta §3 dla kandydatów 1–3 i LifeClock (4 karty).
- **5–12 min:** cicha ocena. Każdy osobno wystawia I, T, P, D i C według 06 §4. Liczy się mediana, nie dyskusja.
- **12–20 min:** pre-mortem. Zakładamy, że jest niedziela 13:15 i nie weszliśmy do finału. Każdy pisze najbardziej prawdopodobną przyczynę dla każdego kandydata. Odpada kandydat z przyczyną, której nie da się naprawić w 12 h.
- **20–25 min:** kill-filter z trzech pytań. Czy w 60 s pokażemy w trybie samolotowym moment „wow”? Czy pętla na dwóch telefonach powstanie do 23:00? Czy mamy jedno zweryfikowane polskie źródło problemu? Każde „nie” eliminuje kandydata.
- **25–30 min:** wybór wygrywa najwyższa mediana spośród ocalałych. Remis rozstrzyga większy reuse. Decyzję i właścicieli zapisujemy w `prep/plan.md`.

## 6. Ograniczenia

- Brak g4 i g6.
- Nowość sprawdzana płytko, 2–4 wyszukiwania na pomysł.
- Żadna liczba z tego pliku nie należy do `approved claims`.
- Oceny to prognozy i nie zmieniłem ich po kroku 4.
