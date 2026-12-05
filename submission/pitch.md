# Pitch Outline

- **Deck link:** TBD (submit via email to `katarzyna.kowalska@best.pw.edu.pl` by `Sun 2026-12-06, 11:45`)
- **Time limit:** **5 min presentation + 3 min Q&A** in Polish (preeliminations `Sun 12:00–13:00` on code + deck; finals `13:30` — see [event.md](../prep/event.md#judging))

Flagship narrative: **LifeClock Pro → PulseGrid** (*Land* in hospitals via NIS2/energy ROI, *Expand* to municipal crisis dispatch via OLiOC). Every external figure traces to [brief.md](../prep/brief.md#approved-claims).

## 5-Minute Script & Slide Plan

### 1. Hook (`0:00–0:35` — 30% Innovation / Problem Urgency)
- **Visual:** Split screen: *28.04.2025 Blackout w Hiszpanii* vs *15.09.2024 Powódź w Nysie*.
- **Script:** „Kiedy 28 kwietnia 2025 zgasł prąd w Hiszpanii i Portugalii, w ciągu pierwszych 48 godzin odnotowano ok. **167 nadmiarowych zgonów** — bo jak wykazała analiza naukowa, szpitale nie miały konkretnego planu na tak duży blackout. Kilka miesięcy wcześniej w polskiej **Nysie** zalało szpitalny SOR i tomograf, stacje BTS padły po 2–4 godzinach, a zalane drogi odcięły dowóz paliwa. Raport **NIK** pokazał też paraliż łączności i błędne alerty RCB w **11 województwach**. Kiedy pada chmura i GSM, systemy kryzysowe gasną jako pierwsze.”

### 2. Problem & Pilny Kupujący (`0:35–1:10` — 20% Practicality)
- **Visual:** `888 szpitali` | `3 kwietnia 2027 (deadline NIS2)` | `90% PDF + WhatsApp`.
- **Script:** „W Polsce mamy **888 szpitali ogólnych** i prawie **160 tysięcy łóżek**. I mamy tykający zegar: dokładnie za **4 miesiące — 3 kwietnia 2027** — mija ustawowy termin pełnej gotowości ciągłości działania wg **KSC/NIS2**, z **osobistą odpowiedzialnością dyrektorów szpitali**. Do tego energia pochłania średnio **500–1000 MWh rocznie** (nawet **7% budżetu szpitala**). A jak dziś wygląda plan na blackout? Segregator PDF w piwnicy i grupa na WhatsAppie, która umiera z pierwszą padniętą baterią masztu.”

### 3. Rozwiązanie w 1 zdaniu (`1:10–1:40` — 20% Resilience)
- **Visual:** Logo **LifeClock Pro / PulseGrid** + „Offline-First • Zero-Hardware Day 1 • PN-HD 60364-7-710”.
- **Script:** „Stworzyliśmy **LifeClock Pro** — offline-first autopilota przetrwania dla szpitali i obiektów krytycznych, który łączy wewnętrzny **solver ratowania OIOM-u** z zewnętrzną **weryfikacją zagrożeń drogowych (Convoy Link)**. Działa w 100% bez internetu i bez drogich czujników IoT na start: od pierwszego dnia na istniejących tabletach i telefonach personelu.”

### 4. Live Demo — 90 s (`1:40–3:10` — 20% UX + 20% Practicality + 10% Sync)
- **Setup:** Aplikacja w **Trybie Samolotowym** (OLED High-Contrast Stress UI) na scenariuszu sąsiedniego **Szpitala Solec (ul. Solec 93)** tuż obok The Tides.
- **Krok 1 (Zewnętrzny Convoy Link + Anty-Fejk):** Wpływają zgłoszenia z terenu — **Trust Engine** odrzuca falę duplikatów/spamów, a jedno zweryfikowane zalanie mostu przesuwa czas dojazdu cysterny z paliwem z `8h` na `11h`.
- **Krok 2 (Time-to-Zero Alert):** Główny zegar przetrwania spada na czerwono (`6h 40m < 11h ETA`) — OIOM zgaśnie przed dostawą.
- **Krok 3 (1-Tap Load-Shedding Solver):** Klikamy `[Optymalizuj plan przetrwania]`. Solver chroni obwody Grupy 2 (OIOM/respiratory wg normy **PN-HD 60364-7-710**) i sugeruje zrzut wind oraz HVAC w skrzydle B — czas przetrwania skacze na zielone `14h 15m`.
- **Krok 4 (QR Courier + Konflikt CRDT):** Dwa tablety offline (Maszynownia i OIOM) jednocześnie rezerwują ostatnie litry paliwa. Skanujemy kod QR między urządzeniami (*zero sieci, docelowo `<100 B` delta zamiast KB JSON-a* — **do zmierzenia w `solution/`**). Silnik **Semantic Priority CRDT** wykrywa konflikt i automatycznie przyznaje paliwo OIOM-owi z czytelnym audytem decyzji.

### 5. Przewaga Techniczna (`3:10–3:50` — 30% Innovation + 10% Completeness)
- **Visual:** 4 filary: `VoLL Solver` | `Semantic Priority CRDT` | `Compact Delta + QR` | `1-Click NIS2 Report`.
- **Script:** „To nie jest kolejny dashboard ani mapa z pinezkami. Po pierwsze: matematyczny solver hierarchii obciążeń — badanie w *Scientific Reports* (styczeń 2026) pokazało, że takie priorytetyzowanie redukuje niedostarczoną energię o **55–63%**, utrzymując **>95% ciągłości** dla oddziałów ratujących życie. Po drugie: własny **Semantic Priority CRDT** — odpowiadamy na lukę wskazaną w literaturze z 2026 r. (*MDPI*), gdzie zwykłe bazy offline nie umieją rozstrzygać konfliktów krytycznych medycznie. Po trzecie: ultrakompaktowe pakiety delta i transport QR bez sieci. Po czwarte: 1 klik generuje gotowy raport z ćwiczeń pod audyt NIS2.”

### 6. Model Biznesowy & Land-and-Expand (`3:50–4:25` — VC / Commercial Viability)
- **Visual:** `Faza 1: Szpitale (NIS2 + Peak-Shaving)` → `Faza 2: Gminy/PCZK (33,9 mld zł OLiOC)`.
- **Script:** „Nikt nie kupi oprogramowania wyłącznie na koniec świata. Dlatego nasz model daje **ROI w zwykły wtorek**: szpitale płacą abonament B2B SaaS, bo muszą zrobić obowiązkowe ćwiczenia ciągłości przed kwietniem 2027 bez wyłączania prądu w budynku, a codzienny moduł peak-shavingu tnie szczyty zużycia energii. Gdy mamy już wdrożenie w szpitalach (Land), wpinamy w ten sam protokół lokalne sztaby kryzysowe gmin (Expand) — gdzie rządowy program **OLiOC** przeznaczył **33,9 mld zł** na lata 2025–2026.”

### 7. Roadmapa (`4:25–4:45` — 10% Deployment Value)
- **Script:** „W pierwszym miesiącu po BHL ruszamy z bezsprzętowym pilotażem w 1–2 szpitalach powiatowych i generatorem raportów NIS2. W miesiącach 2–3 dodajemy konektory Modbus/MQTT do istniejących agregatów i BMS. W miesiącach 4–6 uruchamiamy warstwę koordynacji powiatowej dla samorządów.”

### 8. Zespół (`4:45–5:00`)
- **Team (`Startup Tesla`):** Michał Słonowski (`@gluchy1`), Jakub Polak (`@JakupBee`), Mateusz Drabik (`@dondoggo`) — z [team.md](team.md) *(uzupełnić role przed oddaniem decku w niedzielę o 11:45)*.
- **Closing line:** „**LifeClock Pro** — żeby podczas następnego blackoutu żaden OIOM nie liczył czasu na kartce papieru. Dziękujemy!”

---

## Moduł zamienny (gdyby zespół wybrał czysty `AegisDispatch` zamiast `LifeClock Pro`)

- **Slajd 2 (Kupujący):** 2 477 gmin + powiaty pod ustawą OLiOC (**33,9 mld zł** w 2025–2026) + raport NIK z powodzi 2024 + **>100 incydentów** fałszywych alertów i oszustw powodziowych.
- **Slajd 3–4 (Demo):** Od zgłoszenia obywatela offline → **Byzantine Trust Engine** (odsiew burstów botów) → odcięcie krawędzi na pre-ekstraktowanym grafie Powiśla (`<200 KB` OSM) → offline A\* do Szpitala Solec + 70-bajtowy QR Courier Bridge.

## Moduł zamienny (gdyby zespół wybrał `TarczaPass`)

- **Slajd 1–2 (Problem & Kupujący):** Blackout Hiszpania 2025 (terminale kartowe i BLIK stanęły w minuty mimo pieniędzy na kontach) + Powódź Nysa 2024 (padły BTS, rodziny zablokowały 112, ryzyko wycieku RODO z list w schronach). Kupujący: sieci retail/apteki/stacje + banki/BLIK (White-Label SDK) + samorządy (OLiOC **33,9 mld zł**).
- **Slajd 3–4 (Demo w Trybie Samolotowym):** (1) 2-tap zakup insuliny/paliwa przez podpisany `Ed25519` kod QR → offline POS weryfikuje podpis i limit bez internetu; (2) atakujący wydaje ten sam voucher w drugim sklepie → po syncu silnik wykrywa `double-spend` i chroni uczciwych sprzedawców (*docelowo `<100 B` delta* — dokładne metryki z `solution/` do zmierzenia i zatwierdzenia w [brief.md](../prep/brief.md#approved-claims) przed oddaniem decku; wstępny backtest prototypu w [tarczapass.md](../prep/tarczapass.md#3-wyniki-backtestu-i-uczciwe-ograniczenia)); (3) ten sam QR melduje obywatela w schronie w Filtrze Blooma (`1–4 KB`, bitowe `OR` jako CRDT, zero jawnego RODO).
- **Q&A (2 kluczowe odpowiedzi):** (a) *Skąd aplikacja i limit w blackoucie?* — White-Label w apce bankowej / mObywatelu odświeżany raz dziennie w tle; (b) *Co z false positives w Filtrze Blooma?* — rozmiar filtra skalujemy adaptacyjnie (`1–4 KB`) w zależności od pojemności schronu, a dokładny zapis może dodatkowo potwierdzać wynik przy synchronizacji.

---

## 3-Minute Q&A Battlecard (Jury & Kogito Ventures)

1. **„Skąd szpital bez drogiego IoT weźmie dane o paliwie i mocy na Dzień 1?”**
   *Odpowiedź:* Z 15-minutowego onboardingu „Zero-Hardware”: dyrektor techniczny wybiera szablon oddziałów wg PN-HD 60364-7-710, wpisuje pojemność zbiornika paliwa z tabliczki znamionowej i standardową moc z audytu energetycznego — od pierwszej minuty aplikacja działa jako symulator i rejestrator CRDT, a integracja z BMS/Modbus (MQTT) jest opcjonalnym etapem 2.
2. **„Dlaczego szpital zapłaci w czasie pokoju, skoro blackout zdarza się raz na kilka lat?”**
   *Odpowiedź:* Dwa twarde powody tu i teraz: (1) do **3 kwietnia 2027** wszystkie szpitale >=50 osób muszą wdrożyć BCP pod KSC/NIS2 z osobistą odpowiedzialnością dyrektorów — nasz 1-klik eksport raportu ćwiczeń rozwiązuje ten ból bez wyłączania prądu; (2) ten sam model hierarchii obciążeń robi codzienny peak-shaving przy budżetach energii sięgających ~7% kosztów szpitala.
3. **„Co dokładnie jest w Waszym CRDT i jak rozwiązuje konflikty?”**
   *Odpowiedź:* Mamy `PN-Counter` dla zasobów (litry paliwa, respiratory, woda) i `LWW-Element-Set` dla statusu obwodów/dróg, ale zwykły *Last-Write-Wins* zabiłby pacjenta w kryzysie. Dlatego dodaliśmy **Semantic Priority Resolver**: przy równoczesnym przydziale paliwa z dwóch urządzeń offline wygrywa odbiornik o najwyższym Value-of-Lost-Load (Grupa 2 / OIOM), a operator widzi jawny log konfliktu.
4. **„Czy nie wystarczy Meshtastic, Ushahidi albo Everbridge?”**
   *Odpowiedź:* *Meshtastic* wymaga rozdania ludziom i szpitalom dedykowanego radia LoRa; *Everbridge* bazuje na działającej sieci i tylko wysyła alerty; *Ushahidi* wymaga chmury i nie ma priorytetyzacji zasobów ani semantycznego CRDT. My działamy na zwykłych telefonach w trybie samolotowym przez PWA + kody QR.
5. **„Jak wygląda cykl sprzedaży do szpitali i gmin?”**
   *Odpowiedź:* Dlatego stosujemy **Land-and-Expand**: zaczynamy od średnich/powiatowych szpitali i prywatnych klinik/centrów danych (mniejsze pakiety SaaS poniżej progów ciężkiego PZP, pilny deadline NIS2 `2027-04-03`), a dopiero z referencjami z placówek wchodzimy do gmin po budżety OLiOC (`33,9 mld zł`).
6. **„Co dokładnie powstało podczas 24h BHL, a co jest roadmapą?”**
   *Odpowiedź:* *(Dopasować przed `11:45` w niedzielę dokładnie do zaimplementowanego kodu w `solution/` i testów — nigdy nie deklarować niezmierzonych liczb jako zmierzonych.)*

## Traceability Checklist

- Every external number/date above is registered in [brief.md](../prep/brief.md#approved-claims).
- Runtime benchmark numbers from `solution/` (exact packet byte count, A\* latency, passing offline unit tests) must be measured and added to [brief.md](../prep/brief.md#approved-claims) before the `Sun 11:45` deck deadline.

## Pitch & Q&A Readiness Checklist

- **Team slide included:** Never cut the team slide from the 5-min deck; fill [team.md](team.md) by hand before Feature Freeze (`Sun 09:30`).
- **Operational value + concrete pilot pricing:** Lead with the operational decision and peacetime drill ROI (plus an explicit pilot price), not regulatory fear — Polish CER fines are `15,000–150,000 zł` and `art. 6zt ust. 11` allows reusing existing Excel assessments.
- **Interactive QR on closing slide:** Leave a large QR code to the public HTTPS PWA on the final slide throughout the 3-min Q&A so Jury members can test Airplane Mode on their own phones.
- **Backup demo & claim-drift gate:** Record a `60 s` two-phone Airplane Mode backup video before Feature Freeze (`Sun 09:30`), and grep all deck figures against [brief.md](../prep/brief.md#approved-claims) before sending at `Sun 11:45`.
- **Crisp numeric typography:** Use tabular monospace numerals (`IBM Plex Mono` / `tabular-nums`) for live counters and tables; Markdown-driven decks (e.g., `Slidev` exporting PDF/PPTX) work well for fast pre-deadline edits.
