# Dane i prognozy powodziowe do nawigacji — czy warto? (BHL 2026, Cyfrowa Tarcza)

Stan: 2026-12-05, wieczór. Tylko research (bez zmian w repo). Źródła sondowane na żywo `curl`-em; liczby oznaczone *(własny pomiar)* trzeba odtworzyć skryptem i wpisać do `solution/docs/data.md`, zanim trafią do prezentacji (reguła „Claims").

## TL;DR

- **Rekomendacja: (b)** — dane powodziowe tylko jako **warstwa priorytetyzacji/kontekstu** dla wybranego pomysłu. **Nie (a)-lite „przewidujemy przejezdność"** i na pewno nie (c) osobny produkt.
- **Nawigacja z predykcją odpada:** (1) realne alternatywy dla użytkownika już istnieją — OsmAnd, Google Maps/Waze (zgłaszanie zamkniętych dróg), Google Flood Hub, mObywatel „Alert powodziowy”; (2) nie da się uczciwie zwalidować „czasu do zalania" (brak ciągłej prawdy terenowej); (3) fałszywe „bezpiecznie" = błąd *safety-negative*, a AegisDispatch już raz nas na tym przyłapał (3 niebezpieczne trasy vs 0).
- **Dane są i są darmowe**, ale: IMGW archiwum jest **tylko dobowe**, a EMS ma **po jednym-dwóch snapshotach**, nie ciągły przebieg. Backtest „kto był zalany" da się odpalić dziś; backtest „lead time" — nie.
- **Najlepsze wzmocnienie:** Reach-Check i Puk-Puk (tag „strefa zalewowa ISOK" jako mnożnik priorytetu). Pieczęć: umiarkowanie (podpisane ostrzeżenie wyzwolone stanem wodowskazu — ale podpisujemy *nasz* odczyt, nie komunikat IMGW). LifeClock/tankowiec: nie dotykać trasą.

## 1. Dostępne dane (Polska/UE)

| Źródło | Dostęp / licencja | Opóźnienie, rozdzielczość | Wycinek offline (1 powiat) |
|---|---|---|---|
| **IMGW hydro API** `danepubliczne.imgw.pl/api/data/hydro` | bez klucza, CORS `*`; swobodne użycie z atrybucją, część zastosowań (np. obrona, żegluga) wymaga umowy ([apiinfo](https://danepubliczne.imgw.pl/apiinfo)) | świeże odczyty (~10–30 min), 913 stacji; pola `stan_wody`, `stan_ostrzegawczy`, `stan_alarmowy` (cm) — progi są dla ~600/913 stacji (Paczków: null). Kłodzko 160/240, Nysa 380/450, Opole 500/600 *(własny pomiar)*. `/hydro2` zwraca puste 200 | ~20 stacji, <20 KB JSON |
| **IMGW archiwum** `…/dane_hydrologiczne/dobowe/2024/codz_2024.zip` | j.w. | **tylko dobowe** (1,7 MB zip), cp1250, rok hydrologiczny (wrzesień = miesiąc „11"). Brak archiwum godzinnego (404) | kilka KB po filtrze |
| **ISOK / MZP–MRP** (INSPIRE WFS/WMS `wody.isok.gov.pl/wss/INSPIRE/INSPIRE_NZ_HY_MZPMRP_WFS`; SHP na [dane.gov.pl 2178](https://dane.gov.pl/pl/dataset/2178,mapa-zagrozenia-powodziowego-mzp)) | CC BY 4.0; bez klucza | statyczne (cykl 2020–22), p=10%/1%/0,2%, rozdzielczość <5 m (nie weryfikowane); WFS bbox ~15×20 km = 31 s, 4,7 MB GeoJSON; SHP krajowe 320+ MB/warstwa | ~3–10 MB uproszczony GeoJSON (szacunek) |
| **Copernicus EMS EMSR756** (API `rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations/?code=EMSR756`) | bez klucza; licencji nie znalazłem na stronie (do sprawdzenia, atrybucja „© European Union, Copernicus EMS") | 20 AOI, 35 produktów; Nysa: Sentinel-1 15.09 05:01, dostawa 15.09 23:58; Nysa AOI ZIP 22,8 MB, 655 poligonów zalania + pasma głębokości | 22,8 MB → ~2 MB po wycięciu |
| **GloFAS/EFAS** (EWDS) | darmowe konto + token (nie testowane) | ~5 km, dobowe | nieprzydatne dla Białej Lądeckiej — pomijamy |
| **GFM Sentinel-1** (STAC `stac.eodc.eu/api/v1`, kolekcja `GFM`) | bez klucza; licencji nie znalazłem | 20 m, dostawa ≤8 h; słabo w zabudowie | kafelki dziesiątki–setki KB |
| **OSM** (Geofabrik: dolnośląskie 183 MB, opolskie 55 MB) | ODbL | codziennie; do backtestu potrzebny snapshot z 09.2024 (archiwum, nietestowane) | 5–15 MB PBF (szacunek) |
| **GDDKiA** | KPD wymaga rejestracji i certyfikatu; stary `utrdane.xml` martwy; brak otwartego feedu | tylko krajowe, tekst/mapa | **niedostępne dziś** |

Pułapki: wartości IMGW to stringi; WFS wolny → prefetch + clip, nie live; public API pada pod obciążeniem.

## 2. Predykcja dla nawigacji — realia

- **HAND/progi vs hydraulika:** HAND zaniża zasięg (bias 0,84–0,87 vs MIKE+ w jednej dolinie, recall ~0,70; [Springer 2025](https://link.springer.com/article/10.1007/s00477-025-02988-0)); względem obserwowanych zasięgów satelitarnych trafność jest niska (CSI-podobny wynik ~19–25 %, [Johnson 2019](https://nhess.copernicus.org/articles/19/2405/2019/)). HEC-RAS/LISFLOOD wymaga geometrii i godzin kalibracji — poza 24 h.
- **Wrzesień 2024 pokazał, gdzie prognoza zawodzi:** IMGW wydał ostrzeżenia 3. stopnia 11.09, ale szczytu nie przewidziano (Kłodzko 798 cm, ~550 cm ponad stan alarmowy; czujnik uszkodzony — [rp.pl](https://www.rp.pl/kleski-zywiolowe/art41133291-powodz-w-polsce-nysa-w-klodzku-miala-prawie-8-metrow-czujnik-sie-zepsul)). Czujniki padały w szczycie (Żelazno 14.09 23:45, Stronie/Lądek 15.09 07:35; [NIK](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,lop~d_25_507_202511281209331764328173~id0~01,typ,kj.pdf)). Zapora w Stroniu: przesączanie 10:15, fala w mieście od ~14:30 — **awaria zapory nie wynika z żadnego progu ani HAND**.
- **Wniosek:** wiarygodne jest co najwyżej grube „sygnał powodziowy: brak / ostrzeżenie / alarm + wiek danych" i statyczna „strefa ISOK". „Czas do zalania odcinka" — **nie** (wzrost w godzinach, brak ciągłej prawdy).
- **Backtest, który da się uruchomić dziś:**
  - *Wejścia:* IMGW dobowe 12–19.09.2024 (Kłodzko: 98→190→417→**669**→409 cm, próg alarmowy 240; Nysa: 316→595→616 vs alarm 450; Opole-Groszowice 531→660 vs alarm 600 *(własny pomiar z codz_2024.csv)*). Dobowa wartość (669) < szczyt (798) — dane niedoszacowują.
  - *Prawda:* EMSR756 AOI Nysa (obserwowane poligony), Racibórz, Świdnica, Wrocław. **Kłodzko/Lądek/Stronie mają tylko produkty GRA z 23–25.09 (po szczycie)** — dokładnie tam, gdzie woda przyszła w godzinach, brak prawdy w szczycie.
  - *Metryki:* odcinki OSM / budynki przecinane z poligonami EMS; **false-safe rate** (zalane, a oznaczone „brak sygnału") jako metryka nr 1, recall, odsetek „abstain". Bazy: (a) statyczna strefa ISOK 1 %/0,2 %, (b) „zamknięte gdy wodowskaz > alarm", (c) losowo.
  - *Czego nie wolno raportować:* lead time, głębokość, czas do zalania. Przy dobowych danych wodowskazy będą wypadać słabo z powodów danych, nie modelu — nie ogłaszać „wygrywamy z baseline".
- **Zasady konserwatywne:** nigdy „bezpiecznie/przejezdne" → „brak sygnału w naszych danych (stan z hh:mm)"; asymetryczny koszt (pominięcie zalanego ≫ zbędny objazd); abstain przy: nieaktualnym/brakującym wodowskazie (brak odczytu ≠ niski stan), poniżej zapór/wałów, w górskich dopływach bez wodowskazu, zalaniu opadowym, mostach/przepustach, stanie ponad rekordem.

## 3. Prior art — co zostaje

- **Google Flood Hub:** Polska objęta od 2023, prognozy wodowskazowe do 5 dni ([Nature 2024](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10954541/), [Spider's Web](https://spidersweb.pl/2024/09/google-flood-hub-powodz-polska.html)); API za waitlistą, licencja niespójna (CC BY vs „głównie niekomercyjnie"), online, ID wodowskazów zmienione 30.11.2026 — nie dla offline.
- **Google Maps/Waze:** przycisk „zamknięta droga", ikona powodzi ([Chip.pl](https://www.chip.pl/2024/09/mapy-google-informacje-o-powodziach), [Auto Świat](https://www.auto-swiat.pl/wiadomosci/aktualnosci/nowa-funkcja-darmowej-nawigacji-waze-na-burzliwe-czasy-czyli-na-dzis/177xhj2)) — wymagają sieci.
- **Państwo:** mObywatel „Alert powodziowy" (ostrzeżenia IMGW na mapie, online; [gov.pl](https://www.gov.pl/web/cyfryzacja/alert-powodziowy-dostepny-w-mobywatelu--nowa-usluga-juz-w-aplikacji)), Alert RCB (SMS, bez linków), RSO. NIK: alerty z 11–15.09.2024 „nie odzwierciedlały specyfiki zagrożenia" ([podatki.biz](https://www.podatki.biz/artykuly/nik-zarzadzanie-kryzysowe-w-czasie-powodzi-do-poprawy_16_63491.htm)).
- **Komercja:** ICEYE, Fathom, Previsico, Floodbase — płatne, insurance/gov; FloodMapp (Norfolk) to jedyny realny precedens routingu ([ArcNews](https://www.esri.com/about/newsroom/arcnews/real-time-flood-intelligence-helps-coastal-city-build-resilience)).
- **Nie zrobione (wniosek, nie dowód nieistnienia):** (1) offline'owy, podpisany pakiet „ostatni stan wodowskazu + wiek"; (2) łączenie stref zagrożenia z listą *nieosiągniętych* osób; (3) ryzyko dla ciężkiego pojazdu (cysterna); (4) brak otwartego feedu zamknięć GDDKiA.

## 4. Lepsze użycie — pięć pomysłów

| Pomysł | Wartość dodana | Koszt | Ryzyko |
|---|---|---|---|
| **Reach-Check** (priorytet nieosiągniętych adresów) | **Wysoka:** „strefa Q1% / Q0,2% / poza" jako mnożnik; zamienia kolejkę w uzasadnioną decyzję; backtest EMS (Nysa) daje realną liczbę | 2–3 h (tag strefy) + 2–3 h backtest | strefy z 2020–22 starzeją się; ISOK ≠ zasięg 2024 — mówić „kontekst", nie „prognoza" |
| **Puk-Puk** (osoby samotne w strefach) | **Wysoka:** ten sam tag; narracja „kogo odwiedzić najpierw" | 2 h (reuse tagu) | wrażliwe dane osobowe → dane syntetyczne |
| **Pieczęć** (podpisane biuletyny) | **Średnia:** wyzwalacz „wodowskaz ≥ stan ostrzegawczy → podpisany biuletyn z wiekiem danych"; realne dane IMGW w demo | 3–4 h | podpisujemy *nasz* odczyt — nie sugerować, że to komunikat IMGW; licencja IMGW (atrybucja); nieaktualny wodowskaz = abstain |
| **LifeClock + paliwo** (ETA cysterny) | Niska: ryzyko trasy wymaga routingu → ścieżka safety-negative | 6+ h | powtórka AegisDispatch; **odradzam** (najwyżej stały „+X h bufora" jako parametr scenariusza) |
| **Offline receipt** | Niska–średnia: znacznik „zgłoszenie w strefie zalewowej" w pokwitowaniu | 1 h | marginalne dla oceny |

## 5. Rekomendacja i szkic budowy (opcja b)

**Wybieramy (b)** — tylko jeśli finalny pomysł to Reach-Check lub Puk-Puk (dla Pieczęci opcjonalnie). Argumenty: kryterium „praktyczne zastosowanie" 20 % i „innowacyjność" 30 % zyskują na realnych danych państwowych; „offline" 20 % — wycinek jest statyczny i mały; unikamy tłoku nawigacyjnego i ryzyka safety-negative.

**Szkic 2–4 h (jedna osoba):**
1. *(1 h)* Skrypt prefetch (Python, `mise` task): WFS ISOK bbox powiatu kłodzkiego/Nysy (p=1 % i 0,2 %) → uproszczony GeoJSON (cel <5 MB); IMGW snapshot ~20 stacji z `stan_*`, znacznik czasu; OSM budynki/adresy z wycinka PBF.
2. *(1–2 h)* Funkcja `zone(lat,lon)` (point-in-polygon po stronie klienta, np. turf/ray casting) → `Q1% | Q0,2% | poza | brak danych`; wodowskaz: `brak sygnału | ostrzegawczy | alarmowy | STARE DANE`, zawsze z wiekiem.
3. *(1 h)* Wpięcie w ranking: `priorytet = bazowy × (zona? 1,5–2 : 1)`; UI pokazuje powód („w strefie 0,2 %, wodowskaz Kłodzko: alarm, dane sprzed 40 min"). Nigdy etykiety „bezpieczne".

**Plan wycinka offline:** ISOK GeoJSON + IMGW JSON + (opcjonalnie) wybrane poligony EMS Nysa jako „sprawdzian historyczny" ≈ 5–15 MB, w repo jako artefakt; wpis do [data ledger](../../../submission/data-ledger.md) (IMGW, ISOK, EMS, OSM).

**Backtest do odpalenia (≈2–3 h):** „Czy strefy ISOK wskazują, gdzie naprawdę było zalane?" — dla AOI Nysa: odsetek budynków/adresów w poligonach EMSR756 (15.09 05:01), które leżą w ISOK p=1 % / p=0,2 %, vs odsetek w całej gminie (lift) i vs losowy baseline; raportować **false-safe** (zalane poza strefą) obok recall. Drugi, lekki: dobowe progi IMGW 12–19.09 — dzień przekroczenia stanu alarmowego vs dzień snapshotu EMS (rozdzielczość doby, bez lead time). Ostrzeżenie: wyniki dla Kłodzka bez prawdy w szczycie.

## Do rozstrzygnięcia

- Licencje: EMS i GFM nie znalezione wprost; IMGW zastrzega umowy dla części zastosowań — sprawdzić przed publikacją.
- Odtworzyć liczby (progi, szczyty, 22,8 MB) skryptem przed użyciem w pitchu; nie są jeszcze w [approved claims](../../../prep/brief.md#approved-claims).
- Jedna rozbieżność w agentach (miesiąc w archiwum dobowym) rozstrzygnięta ręcznie: wrzesień = pole „11" (rok hydrologiczny), wartości jak wyżej.
