# Werdykt sędziego: testy 5 pomysłów (2026-12-05, ok. 19:10)

Ocena niezależna. Każdą gałąź `test/idea-*` sprawdziłem w osobnym, odłączonym worktree. Backtest uruchomiłem sam (`uv run --locked python -m demo_api.analyses.<slug>.backtest`), a wyniki porównałem liczba po liczbie z raportem `prep/research/idea-tests/<slug>.md`. Testy `handoff` (8) i `lifeclock_drill` (9) przechodzą. Wszystkie dane w backtestach są **syntetyczne** i żadna liczba z nich nie jest zatwierdzonym claimem.

## Tabela statusu

| Pomysł | Werdykt deklarowany | Mój werdykt | Wynik deklar. | Mój wynik | Backtest odtworzony | Główny powód |
|---|---|---|---|---|---|---|
| **handoff** | go with changes (jako komponent) | **GO z warunkami (budować)** | 62 | **59** | **tak**, co do liczby | Najmocniejsze dowody problemu (NIK D/25/507 zgadza się co do strony). Przewaga nad starannym papierem w normalnych warunkach jest jednak mała, a brakuje baseline'u „zwykła cyfrowa lista bez podpisów”. |
| pieczec | no-go | no-go (jako moduł: tak) | 66 | **64** | **tak** | Krypto działa, ale nie ma udokumentowanego sfałszowanego komunikatu gminy. Realne wektory ataku to fałszywy żołnierz na żywo i SMS-y. |
| lifeclock_drill | go with changes (słabe) | **no-go samodzielnie** | 61 | **56** | **tak** (różni się tylko czas Ed25519: 2,7/4,2 ms zamiast 4,0/6,5 ms, to obciążenie maszyny) | Oblane G1 i G2. G3 jest prawdziwe z konstrukcji (jeden zapisujący), a baseline „lokalny licznik” to chochoł. Bramki zdefiniowano po uruchomieniu. |
| pukpuk | no-go | no-go | 61 | **60** | **tak** | Oblana bramka zarejestrowana przed testem: +5,9 pp przy wymaganych +10, do tego o 61% więcej fałszywych eskalacji. Jeden wolontariusz więcej bije oprogramowanie. |
| reachcheck | no-go | no-go | 52 | **52** | **tak** | 1046 vs 1051 nieostrzeżonych gospodarstw (zysk 0,5%). Formularz online daje 1042, czyli tryb offline nic nie wnosi. 28 fałszywych „dotarło”. |

## Co sprawdziłem i co znalazłem (per pomysł)

### handoff (59/100, deklarowane 62)

**Odtworzenie.** Wszystkie tabele zgadzają się co do liczby:
- 36 przypadków, 109 utraconych meldunków;
- silent 14/0/0/0;
- false delivered 13/13/14/0;
- op-min 414/414/474/231;
- przypadki łagodne: 243 → 114;
- QR v8/v12/v14, ack v6;
- scalanie 40/40.

**Uczciwość.** Raport sam przyznaje rzeczy, które zwykle się ukrywa:
- wszystkie 13 fałszywych „doręczono” u B2 to fałszerstwa **wstrzyknięte przez autora**;
- w przypadkach łagodnych przewaga w bezpieczeństwie wynosi 0;
- metryka „not yet due” została poprawiona po pierwszym przebiegu, a próg zostawiono bez zmian.

Baseline B2-diligent jest naprawdę mocny (człowiek wykonujący protokół perfekcyjnie). Model kanału jest niezależny od metod.

**Zastrzeżenia (obniżam Innovation z 2,5 do 2):**
1. **Brakuje baseline'u „cyfrowy dziennik bez podpisów, z synchronizacją”** (np. arkusz współdzielony po odzyskaniu sieci). Spadek op-min o 44–53% bierze się głównie stąd, że kandydat przy reconnect *scala logi odbiorców*, a papier dzwoni w sprawie każdej pozycji osobno (`run_paper`: `recon_min += CALL_MIN`). Każda cyfrowa synchronizacja dałaby ten sam efekt. Podpis ma znaczenie tylko przy fałszerstwach i replayach.
2. Opóźnienie wykrycia zależy od założenia: alarm z opóźnieniem uwagi 0–5 min kontra przegląd papieru co 15 min. To uczciwe, ale wynika z modelu.
3. Model „3 min na telefon” i stopy strat kanałów to hipotezy.

**Źródła (spot-check, 2 z 2):** pobrałem PDF-y NIK i wyciągnąłem z nich tekst.
- **Wystąpienie do Starosty Kłodzkiego (LOP.411.1.1.2025):**
  - s. 15: „Po wpisie nr 2631.3 dnia 15 września z godz. 00:50 … PCZK zaprzestało…”;
  - s. 16: „W PCZK nie otrzymano informacji zwrotnej z potwierdzeniem odbioru komunikatu od jakiegokolwiek odbiorcy”;
  - s. 24: „Zasadne było także udokumentowanie przekazania informacji np. w dzienniku zdarzeń lub w formie pisemnej”.

  Wszystko **potwierdzone**. Dokładnej frazy „niezwłoczne potwierdzenie otrzymania” nie znalazłem w tej formie, więc w pitchu cytujemy tylko zdania powyżej.
- **Wystąpienie do Wojewody (LWR):** „Wojewoda Dolnośląski nie przekazał Dyrektorowi RCB informacji o przerwaniu zapory w Stroniu Śląskim” jest **potwierdzone**.
- **Dodatkowe znalezisko, mocne na demo:** na s. 15–16 starosta poleca pracownikowi przekazać informację do PCZK. Pracownik idzie piętro wyżej, po drodze spotyka dziennikarkę i „informacja nie dotarła jednak do PCZK”. To dokładnie przypadek „meldunek wysłany, brak pokwitowania, nikt nie wie”.

### pieczec (64/100, deklarowane 66)

**Odtworzenie.** Liczby zgadzają się:
- B0 24 fałszywych akceptacji, B1 0 akceptacji i 17 nierozstrzygniętych;
- Pieczęć: 6 fałszywych akceptacji / 5 nierozstrzygniętych, w blackoucie 2/5;
- F1 plotek 0,64 vs 0,04;
- G-Set 200/200;
- 280 znaków z certyfikatem mieści się w QR v17.

**Zastrzeżenia:**
- Bramka T1 (porównanie z B1, który *wstrzymuje się od decyzji*) jest wobec kandydata **zbyt surowa**. Raport sam to zauważa: realistycznie ludzie wracają do B0, a wtedy jest 2 vs 10 w blackoucie. Gdyby problem był udowodniony, Pieczęć wypadłaby lepiej.
- Odejmuję punkty z Practicality, bo cytaty dowodowe są lekko zawyżone:
  - **USENIX 2023 (Gerhardt i in.)** to badanie jakościowe na 17 osobach. Strona mówi o „inadequate reliance on visual cues”, a nie wprost o tym, że kontrolerzy tylko patrzyli, czy jest kod QR. Kierunek się zgadza, sformułowanie jest za mocne.
  - **arXiv 2607.08383 (Jonderko & Wodo)** istnieje i ma właściwy temat. Abstrakt uzasadnia hybrydowy rejestr głównie skalowalnością i brakiem natychmiastowej revokacji. Twierdzenie jest więc **potwierdzone z niuansem**.
- Artykuł Interii o fałszywym żołnierzu jest **potwierdzony** i nie podaje miejscowości, więc autor słusznie odrzucił „Nysę”.

### lifeclock_drill (56/100, deklarowane 61)

**Odtworzenie.** Wszystkie tabele zgadzają się co do liczby:
- niebezpieczne prognozy 14/45 vs 10/45 (nameplate);
- konwój 29/45 vs 36/45;
- 0/42 vs 42/42;
- 115 cofniętych obietnic;
- 2/11 żądań od zbuntowanego tabletu.

**Zastrzeżenia:**
1. „Zero podwójnych obietnic” to **tautologia jednego zapisującego**, co raport uczciwie mówi. Baseline „każdy tablet zatwierdza z lokalnego licznika” to chochoł: w realu paliwo przydziela jedna osoba przez telefon.
2. Bramki G1–G3 **zdefiniowano po uruchomieniu**. Oblane są dwie z trzech.
3. Nie ma żadnego dowodu, że podwójne obiecywanie paliwa zdarza się w praktyce.
4. Pasma wybrane post-hoc nie mogą być liczone na plus, co raport sam zaznacza.

**Źródła:**
- **NIK P/25/057** jest **potwierdzony**: 15 szpitali, „wszystkie skontrolowane szpitale (15) dysponowały rezerwowym…”, dwa bez funkcji autostartu.
- **Río Hortega** jest **potwierdzone** (18 000 L, 31 h, spalone 2500 L, dowiezione 5000 L tego samego dnia), z niuansem: 18 000 L to stan zapasu, a nie pojemność zbiornika.

Dowody wspierają tezę „procedury są słabe”, a nie tezę „szpitalom kończy się paliwo”.

### pukpuk (60/100, deklarowane 61)

**Odtworzenie.** Liczby zgadzają się: 1660 vs 1381 (35% vs 29%), 611 vs 973, 1450 vs 898, 42 502 vs 0, wynik FAIL.

Ten test jest najuczciwszy: bramka była zarejestrowana przed testem, a lista porażek jest długa (32 pozycje).

**Źródła:**
- **HowAreYou** to *zgłoszenie* do programu Build for Good 2024, a nie wdrożony program, i zespół potem zmienił kierunek. Prior art jest więc słabszy, niż twierdzi raport. Nie zmienia to werdyktu, bo bramka i tak jest oblana.
- **caniuse Ed25519** (Chrome 137, Firefox 129, Safari 17) jest **potwierdzone**.

### reachcheck (52/100, zgadzam się)

**Odtworzenie.** Liczby zgadzają się co do przypadku:
- 40 wsi;
- 1046/1051/1042/669 (oracle);
- 28 fałszywych „dotarło”;
- 0 zgubionych z 16 220.

**Źródła:**
- **RAND RRA2451-1** istnieje, ale strona raportu mówi tylko o „variations tied to age and community demographics”. Teza, że starsi i mieszkańcy terenów wiejskich częściej nie dostają alertu, jest **niezweryfikowana** (PDF był nieczytelny).
- Liczba ~1% z Warntag jest oznaczona jako [snippet]. To nie zmienia werdyktu.

## Wspólne obserwacje

- Wszystkie 5 backtestów odtworzyło się deterministycznie. Nie znalazłem przypadku, w którym model „prawdy” byłby kandydatem.
- Każdy raport ma sekcję porażek, a trzy z pięciu mówią o sobie „no-go”. To dobry znak, że nikt nie pompował wyników.
- Wszystkie pięć pomysłów zbiega się do tego samego rdzenia technicznego: **podpisany rekord Ed25519 w statycznym QR, G-Set i scalanie po partycji**. Ten rdzeń działa wszędzie. Różnią się tylko tym, *czy rozwiązują udokumentowany problem*. Tylko handoff ma dowód na poziomie „NIK pisze to niemal słowo w słowo”.
- Wspólne ryzyko techniczne: **skanowanie QR na iOS** (BarcodeDetector jest wyłączony) i eksmisja danych z pamięci w Safari. Trzeba to przetestować na prawdziwym iPhonie w pierwszych godzinach.

## Ranking końcowy

1. **handoff** — budować
2. **pieczec** — plan B / moduł
3. **lifeclock_drill** — tylko jako scenariusz demo „żądanie paliwa” w ramach handoff, nie jako osobny produkt
4. **pukpuk**
5. **reachcheck**

## Rekomendacja: budujemy „Pokwitowanie” (handoff)

To offline'owe, podpisane pokwitowanie przekazania meldunku w łańcuchu gmina → powiat → województwo. Ma status „zaległe”, który przeżywa przeładowanie strony, ack przez QR lub kuriera i scalanie po powrocie sieci.

**Haczyk innowacyjny, bez którego to jest „lista zadań”:** zobowiązania przekazania dalej (`forward_to`). Pokwitowanie u źródła jest „kompletne” dopiero wtedy, gdy wróci pokwitowanie od następnego ogniwa. Tylko to dotyka wzorca NIK „otrzymał, ale nie przekazał” (Wojewoda → RCB). Papier tego nie umie.

**Demo:** dwa telefony w trybie samolotowym, odtwarzające historię z s. 15–16:
1. Wysłanie meldunku.
2. Przeładowanie strony; meldunek nadal jest „zaległy”.
3. Ack przez QR.
4. Przekazanie dalej bez ack, które robi się czerwone u źródła.
5. Reconnect i scalenie.

Opcjonalnie drugi typ meldunku: „żądanie paliwa” z lifeclock_drill. Tylko gdy czas pozwoli.

**Kiedy wybrać #2 (Pieczęć) zamiast handoff.** Wystarczy spełnienie **jednego** z warunków:
- do ~21:00 nie da się zaprojektować pokazu zobowiązań przekazania tak, żeby różnił się od arkusza w Excelu (czyli nie ma ekranu „łańcuch zerwany na ogniwie X”);
- ktoś znajdzie *źródłowy* polski przypadek sfałszowanego komunikatu urzędowego (plakat, komunikat gminy, fałszywy post gminy w powodzi 2024), co usuwa główną słabość Pieczęci;
- mentorzy lub jury w feedbacku wprost premiują „odporność na dezinformację” ponad „ciągłość dowodzenia”.

Pieczęć ma lepszy moment sceniczny (jedno słowo zmienione na plakacie i ekran robi się czerwony), ale słabsze dowody problemu.

### Co musi być prawdą w niedzielę rano (przed freeze o 09:30)

1. **O 03:00 działa pełny przebieg na dwóch prawdziwych telefonach, w tym jednym iPhonie, w trybie samolotowym:** meldunek → QR → ack → stan „zaległe” przeżywa przeładowanie → scalenie. Jeśli to nie działa, zostaje fallback z ręcznie wpisywanym krótkim kodem.
2. **Zobowiązania przekazania są zbudowane i pokazane,** a backtest został puszczony ponownie z dwoma dodatkami:
   - przypadek odbiorcy, który nie przekazuje dalej;
   - nowy baseline „cyfrowy dziennik bez podpisów, z synchronizacją”.

   Publicznie podajemy tylko liczby z `solution/docs/data.md` albo z approved claims.
3. **Pitch cytuje wyłącznie zweryfikowane zdania NIK** (s. 15, 16 i 24 wystąpienia do Starosty Kłodzkiego oraz zdanie o Wojewodzie z wystąpienia LWR). Nie twierdzimy, że narzędzie „zapobiega utracie”. Mówimy, że „ujawnia brak pokwitowania w minutach, offline”.
4. **Test z osobą spoza zespołu** (ack w ≤ 2 tapnięciach, czytelna tablica czerwone/żółte/zielone) i nagrane wideo zapasowe.
5. **Biblioteki QR i Ed25519 są przypięte, a `data-ledger.md` uzupełniony,** jeśli `solution/` użyje jakiegokolwiek zewnętrznego zbioru danych lub API (sam kod bibliotek tam nie trafia).

Uwaga dyscyplinarna: cutoff researchu minął o 19:00. Od teraz tylko `solution/`, bez nowych spike'ów w `examples/`.

## Blockchain: czy i gdzie

Zgadzam się z `blockchain.md`, wariant (b).

**Nie używamy słowa „blockchain” ani konsensusu.** Konsensus wymaga łączności, a nasz problem to partycje, które rozwiązuje G-Set i podpisy, już działające w spike'u.

**Dla handoff warto dodać jeden prymityw: łańcuch haszy per nadawca.** Każdy meldunek niesie `prev_hash` i `seq`. Daje to dwie rzeczy:
- wykrywanie *usuniętego lub ukrytego* meldunku, czyli luki w `seq`;
- wykrywanie „dwóch wersji tego samego meldunku”, które spike już oznacza jako `conflict`.

Koszt to około 1–2 h i 32 B na meldunek (nadal QR ≤ v14 przy krótkich tekstach). To trzeba zmierzyć ponownie, zanim padnie jakakolwiek liczba.

Kotwiczenie w publicznym łańcuchu (OpenTimestamps) najwyżej jako jedno zdanie w roadmapie, poza demo.

**Odpowiedź na pytanie jury:** „Nie potrzebujemy konsensusu, tylko dowodu. Jeden podpisujący na ogniwo plus łańcuch haszy daje wykrywanie fałszerstwa offline.”

## Dane powodziowe / nawigacja: czy i gdzie

Plik `floods-navigation.md` **nie istniał** w chwili oceny. `runs/floods.json` i `floods.err` są puste, więc research albo nie skończył się, albo padł. Wobec tego **nie opieram rekomendacji na tych danych**.

Mój werdykt dla handoff: dane powodziowe (np. ostrzeżenia hydrologiczne IMGW) mogą być najwyżej **treścią** przykładowego meldunku w demo, np. „przekroczony stan alarmowy na wodowskazie X”. Nie mogą być funkcją ani źródłem predykcji. Nawigacja lub predykcja tras nie dotyka problemu pokwitowania i rozmywa zakres. Do tego cutoff researchu już minął.

Jeśli zespół użyje prawdziwych danych IMGW choćby w demo, trzeba je wpisać do `submission/data-ledger.md` w tym samym PR.
