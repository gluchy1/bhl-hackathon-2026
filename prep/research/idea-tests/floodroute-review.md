# Review: test FloodRoute (gałąź `test/idea-floodroute`, commit 09c6dc6)

Data: 2026-12-05. Recenzent niezależny; repo nietknięte (tymczasowy worktree usunięty).

## 1. Reprodukcja: TAK

- Dane pobrałem od zera (`floodroute.fetch`). Na macOS z Pythonem z python.org musiałem ustawić `SSL_CERT_FILE=/etc/ssl/cert.pem`, bo inaczej `CERTIFICATE_VERIFY_FAILED`. Poza tym fetch trwał ok. 8 min (Overpass 502 + retry), a nie "~4 s". 4 s to tylko etap prepare.
- `backtest` dał **identyczne** liczby jak raport. Sprawdziłem wszystkie tabele i bramki:
  - 5 610 segmentów, 43 zalane (Nysa 17, Krapkowice 26).
  - static ISOK: 383 zamknięte, 8 false-passable, 9,1 % precision, 55,7 km (5,8 %).
  - gauge as-of-T: 0 zamkniętych, 43 false-passable (100 %).
  - same-day: 335 zamkniętych, 11 false-passable.
  - observed extent: 0 false-passable.
  - Trasy (80 par): naive 15 przez wodę; static 48 nieosiągalnych / 45 niepotrzebnych odcięć; observed 3 nieosiągalne.
  - Bramki as-of-T: G1 FAIL, G2 PASS, G3 FAIL, G4 FAIL.
- Odczyty IMGW (316/595, 278/520) zgadzają się z surowym `codz_2024.csv`.
- Rozmiar surowych danych to ok. 155 MB (GML ISOK ma 131 MB), nie "~80 MB". To drobna nieścisłość.
- `mise run check`: **154 testy przeszły** (w tym 8 `test_floodroute`), a format jest OK.
- Źródła: wszystkie 15 URL-i odpowiada (Esri 403 dla curl, to bot-block). Wyrywkowo potwierdziłem: 74 utrudnienia na 40 odcinkach i Skorogoszcz w stenogramie Sejmu, 798 cm w rp.pl, śmierć lekarza z Nysy w se.pl.

## 2. Problemy (od najważniejszych)

1. **Gauge as-of-T jest "ślepe" głównie przez ziarnistość danych.**
   - Użyto średniej dobowej z 14.09 (środek doby = ok. 17 h przed zdjęciem).
   - Rzeka rosła gwałtownie (Nysa 316 → 595 cm w średniej). Odczyt 10-min o 05:01 prawdopodobnie byłby wyraźnie wyższy.
   - "43/43 false-passable" to więc artefakt danych, a nie własność podejścia. Raport to ujawnia (sekcja "Time mismatch"), ale w "Kill reasons" #1 podaje to jak twardy fakt.
   - Wariant same-day (leaky) też oblewa G1 (11 vs 8), więc werdykt się trzyma.
2. **Bramka G1/G4 jest strukturalnie nie do wygrania.**
   - Kandydat tylko włącza podzbiór stref ISOK (Q10 ⊂ Q1 ⊂ Q0,2 kumulatywnie).
   - Jego zbiór zamknięć ⊆ static ISOK, więc false-passable kandydata ≥ static. G1 przechodzi tylko wtedy, gdy kandydat = static. G4 wymaga G1.
   - To nie jest zamierzone oszustwo, ale bramka testowała "czy bramkowanie nie szkodzi", nie "czy kandydat daje wartość". Zgadza się to z werdyktem, ale G4 nie niesie niezależnej informacji.
3. **Prawda terenowa jest dolną granicą, a część siatki nie była analizowana.**
   - EMS `observedEventA` to półautomatyczny SAR Sentinel-1 (20 m), który w zabudowie niedoszacowuje zalania.
   - Polygon `areaOfInterest` AOI03 pokrywa tylko ok. 75 % bboxa Nysy i ok. 63 % bboxa Krapkowic (po krawędziach: 88 % i 53 %). Drogi poza polygonem liczą się jako "suche".
   - Zrobiłem własną analizę wrażliwości, ograniczoną do krawędzi wewnątrz polygonu. Wszystkie 43 zalane segmenty są w środku, więc false-passable się nie zmienia. Static ISOK: 300 zamkniętych, precision 11,7 % (zamiast 9,1 %), over-closure 6,5 % (zamiast 5,8 %).
   - "9 z 10 zamknięć było suchych" zostaje bliskie prawdy (ok. 88 %), ale to dolna granica precyzji. Trasy nie były przeliczone w tym wariancie.
4. **Błędne przypisanie liczby ze źródła.**
   - Raport: "7 odcinków i 3 mosty 17 IX" (conadrogach).
   - Cytowana strona (czwartek 19 IX) mówi: 4 zablokowane odcinki i 2 zamknięte mosty. Liczby 7/3 i daty 17.09 tam nie znalazłem.
   - Nie wpływa na werdykt, ale trzeba poprawić albo usunąć.
5. **Nie zweryfikowałem** negatywnego twierdzenia o raporcie NIK ("nic o przejezdności"; PDF bez ekstrakcji tekstu) ani progów ostrzegawczych/alarmowych z 2024 (użyto API z 2026, co raport ujawnia).
6. **"Pre-registered" nie da się potwierdzić z historii gita.** Jest jeden commit, a raport sam przyznaje poprawki po pierwszym runie: klasy stref ISOK i dwa dodatkowe wiersze. Treść bramki w kodzie zgadza się z raportem. Ryzyko jest niskie, bo werdykt jest no-go i nie zależy od wyboru progów.
7. Drobiazgi: OSM z 2026, tylko 2 AOI w jednym polygonie (przyznane), 43 zalane segmenty to mała próba (przyznane). Liczenie punktacji 47/100 poprawne (2,35 × 20).

Nie znalazłem: wycieku prawdy do kandydata (bit TRUTH używa tylko `observed_extent` i metryka `flooded_m`), słomianego baseline'u (static ISOK jest uczciwie silny), pominiętych par OD (80/80), zaniżonych false-passable ani wybierania AOI pod wynik.

## 3. Werdykt

- **Samodzielny pomysł: no-go.** Zgadzam się. Najmocniejsze argumenty to: static ISOK zamyka 45/80 par niepotrzebnie, mapa zasięgu obserwowanego już istnieje (a przyszła ok. 18,5 h po zdjęciu), a nie ma dowodu na brak informacji o drogach jako przyczynę strat.
- **Add-on do Handoff: no-go.** Zgadzam się. Zostawić tylko ręcznie zgłoszone zamknięcie drogi jako scenariusz demo Handoff (bez predykcji).
- Ograniczenie: liczby (47/100, 9 %, 43/43) to **materiał badawczy, nie zatwierdzone twierdzenia**. Przed użyciem w pitchu trzeba je skopiować do `solution/docs/data.md`. Sformułowania typu "bramka była ślepa" lepiej zmienić na "na dobowej średniej 14.09 bramka była poniżej ostrzegawczego".

