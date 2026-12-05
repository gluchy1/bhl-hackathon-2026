# Blockchain / DLT a Cyfrowa Tarcza — hype czy wartość? (verified 2026-12-05)

## TL;DR

- **Rekomendacja: (b)** — używamy wyłącznie prymitywów „blockchain-like" (podpis Ed25519 + łańcuch haszy / drzewo Merkle'a) tam, gdzie i tak są potrzebne, i **mówimy to uczciwie**. **Nie** mówimy „blockchain". Opcjonalnie (c) jako jedno zdanie w roadmapie, nie w demo.
- Konsensus (PoW/PoS/BFT) wymaga łączności; w partycji węzeł albo staje, albo się rozwidla. Nasz problem (offline, partycje, merge) rozwiązują CRDT + podpisy, nie blockchain.
- Wszystkie źródła o jury (głównie z imprez crypto) mówią: „uzasadnij albo wyrzuć". Żadnego źródła, że „blockchain" punktuje w 2025–26, nie znaleziono.
- Wartość realna: **tamper-evidence i non-repudiation** dla Pieczęci i potwierdzeń przekazania; dla reszty pomysłów to tylko złożoność.
- Nie jest to rdzeń żadnego z 5 pomysłów (d = odrzucone).

## 1. Gdzie DLT naprawdę coś dało (a gdzie nie)

**Zadziałało / działa**
- **WFP Building Blocks** — prywatny, permissioned Ethereum (Parity, PoA); wartość to back-end: uzgadnianie rozliczeń między agencjami, audyt. WFP podaje oszczędności kosztów rozliczeń 98% (**dane własne, bez niezależnej ewaluacji**). Nie znalazłem dowodu, że WFP porzuciło Ethereum. https://www.wfp.org/building-blocks, https://odihpn.org/blog/blockchain-for-humanity/
- **Estonia KSI** — de facto „blockchain bez ledgera": opublikowane drzewo haszy, integralność rejestrów państwowych. Odporność (data embassy w Luksemburgu) wynika z kopii zapasowej, nie z KSI. https://e-estonia.com/service/e-governance/data-embassy/ (źródło promocyjne; krytyka: https://davidgerard.co.uk/blockchain/2017/09/06/estonias-smartcard-security-problem-is-probably-not-blockchain-related-but-what-is-estonias-blockchain)

**Porzucone / krytykowane**
- **TradeLens (IBM/Maersk)** zamknięty 2022–23: brak adopcji branży, nieopłacalność. https://www.theregister.com/2022/11/30/ibm_and_maersk_tradelens_shutdown
- **Walmart/IBM Food Trust** wstrzymany (dec 2022): wolny onboarding dostawców, koszt, niejasny ROI; technologia działała, ekonomia nie. https://www.pymnts.com/blockchain/2022/walmart-puts-pricey-blockchain-food-tracking-platform-on-ice/
- **EU Digital Identity Wallet nie używa blockchaina** (przeszukano ARF 1.7.0 pod kątem blockchain/DLT/EBSI — brak trafień; pośrednie podsumowania narzędzia, więc „prawie pewne"). Zaufanie = trusted lists + certyfikaty. https://eudi.dev/1.7.0/architecture-and-reference-framework-main. EBSI przechodzi do EDIC EUROPEUM (państwa członkowskie), Komisja kończy utrzymanie w 2026. https://ec.europa.eu/digital-building-blocks/sites/display/EBSI/EBSI+will+evolve+with+EUROPEUM%3A+an+EDIC+under+the+control+of+member+states
- **Ewaluacje humanitarne** (ODI/GAHI 2019): korzyści głównie dla organizacji, nie dla poszkodowanych; prywatne łańcuchy powielają silosy; konflikt GDPR (prawo do usunięcia) z niezmiennością; kryzysowe obszary często bez prądu i internetu. https://alnap.org/commentary-multimedia/index/humanitarians-are-using-blockchain-but-its-not-yet-as-transformative-as-we-thought-commentary/, https://cdn.odi.org/media/documents/12605.pdf

Wniosek: DLT broni się tam, gdzie **wiele nieufających sobie organizacji** wspólnie utrzymuje rejestr. U nas jedna drużyna/jeden wydawca — to nie ten przypadek.

## 2. Co offline da się dostać bez blockchaina

| Właściwość | Prymityw offline | Czego NIE daje |
|---|---|---|
| Autorstwo, non-repudiation | Ed25519 (Python `cryptography`/PyNaCl; TS `@noble/ed25519` lub WebCrypto — Safari 17, Firefox 129, Chrome ≥137 wg bloga IPFS, sprawdzić feature-detect) https://blog.ipfs.tech/2025-08-ed25519/ | dystrybucji kluczy (out-of-band), unieważniania, czasu podpisu |
| Tamper-evidence historii | łańcuch haszy (jak SSB) https://cdn.jsdelivr.net/npm/secure-scuttlebutt@18.6.0/README.md | obcięcia ogona, forka (dwa wpisy o tym samym seq) |
| Dowody inkluzji | drzewo Merkle'a, RFC 9162 https://datatracker.ietf.org/doc/html/rfc9162 | wiedzy, czy inni widzą to samo drzewo |
| Anty-equivocation | cosigning checkpointów przez świadków (C2SP) https://github.com/C2SP/C2SP/blob/main/tlog-cosignature.md; u nas: urządzenia wzajemnie podpisują swoje „głowy" przy spotkaniu (wariant P2P — moja propozycja) | wymaga przynajmniej sporadycznego kontaktu |
| Zbieżność po partycji | CRDT nad podpisanym DAG-iem, Kleppmann https://arxiv.org/abs/2012.00472 | globalnego porządku i niezmienników typu „unikalność" (potrzebny wydawca/koordynator) |
| Zaufany czas | OpenTimestamps po powrocie sieci (dowód „pending" do upgrade; ~1–2 h wg źródła zewn., nieweryfikowane) lub kwalifikowany znacznik eIDAS/RFC 3161 https://en.wikipedia.org/wiki/OpenTimestamps | dowodzi „istniało przed", nie „utworzono o"; TSA kosztuje |

Pragmatyka: gotowe narzędzia transparency-log (Trillian/Tessera, sumdb/tlog) są w Go — za ciężkie na hackathon; 60–100 linii własnego kodu wystarczy. Rekor: nie zweryfikowano dokumentacji.

## 3. Dopasowanie do 5 pomysłów

| Pomysł | Wartość ledgera/łańcucha | Werdykt |
|---|---|---|
| **Pieczęć** (podpisane komunikaty + sprostowania) | Podpis Ed25519 = weryfikacja offline autorstwa (to jest rdzeń pomysłu). Łańcuch haszy biuletynów = nie da się po cichu usunąć/zmienić wcześniejszego komunikatu; sprostowanie wskazuje hasz fałszywki. Mierzalne: test „zmień 1 bajt → weryfikacja FAIL", „usuń wpis z środka → luka wykryta". | **Tak (hash chain)** — jedyny pomysł z realną korzyścią |
| **Reach-Check** (CRDT niedoszacowanych adresów) | Podpis operacji = kto oznaczył adres (audyt). Reszta to czysty CRDT; łańcuch haszy nic nie dodaje do zbieżności. | Tylko podpis ops, ew. skip |
| **Puk-Puk** (alerty o braku kontaktu) | Wrażliwe dane osób samotnych — niezmienny ledger wręcz **szkodzi** (GDPR, prawo do usunięcia). | **Nie** |
| **LifeClock + zlecenie paliwa** (rezerwacje jednego wydawcy) | Jeden wydawca = zwykła baza + podpis; blockchain nie rozwiązuje „podwójnej rezerwacji" w partycji bez koordynatora. | **Nie** (podpis kuponu wystarczy) |
| **Offline potwierdzenie przekazania** (podpisane pokwitowania, zaległe ack) | Non-repudiation „odebrałem X o T" = podpisane pokwitowanie, łańcuch na urządzeniu wykrywa wyrzucenie wpisu; ew. kotwiczenie hasza po powrocie sieci daje czas. | **Tak (podpis + łańcuch)**, kotwiczenie opcjonalne |

Zasada: dodajemy łańcuch tylko tam, gdzie możemy pokazać test „manipulacja wykryta". Uczciwe ograniczenie do powiedzenia: łańcuch bez świadków nie wykrywa obcięcia ogona ani forka.

## 4. Percepcja jury (Innowacyjność 30%)

- Dowody: sędziowie hackathonów (głównie crypto) konsekwentnie ostrzegają przed „solution looking for a problem" i pytają „czy bez blockchaina nie byłoby lepiej?": https://solanacompass.com/learn/Superteam/5-pro-tips-to-win-the-solana-hackathon, https://chain.link/blog/blockchain-hackathon-tips, https://beincrypto.com/wchl-2025-national-round-judges-takeaways. Jeśli tak jest u crypto-sędziów, niekrypto jury (BHL: Netcompany, JetBrains, możliwy VC) jest prawdopodobnie ostrzejsze (**wnioskowanie**).
- Polska administracja: mObywatel + EU wallet, brak śladów blockchaina (https://android.com.pl/tech/1020656-mobywatel-nie-znika-i-bedzie-rozwijany/); HackNation nagradza narzędzia wdrażalne w administracji (https://www.gov.pl/web/cyfryzacja/tysiace-pomyslow-24-godziny-i-jeden-cel--usprawnic-panstwo-w-bydgoszczy-zakonczyl-sie-hacknation-2025). Nie znaleziono zwycięzców BHL/HackYeah/HackNation opartych o blockchain (słaby dowód — niepełne listy).
- Gartner: dolina rozczarowania już w 2019: https://www.gartner.com/en/newsroom/press-releases/2019-10-08-gartner-2019-hype-cycle-shows-most-blockchain-technologies-are-still-five-to-10-years-away-from-transformational-impact. Hype zastąpiło AI — **wnioskowanie**.
- Prawdopodobne pytania: „A po co tu blockchain?", „Czy to nie da się zwykłą bazą?", „Czy to wdrażalne w administracji?".
- Wniosek: słowo „blockchain" niesie ryzyko (pytanie w Q&A), ~zerowy zysk. Konkretne „weryfikowalne offline, wykrywa fałszerstwo" punktuje w Theme fit/Practical.

## 5. Rekomendacja i szkic budowy (b, opcjonalnie c)

**Zakres 2–3 h** (Python + TS), tylko dla Pieczęci i/lub pokwitowania przekazania; nic nowego do `submission/data-ledger.md` poza bibliotekami krypto (sprawdzić zasady ledgera).
1. **Python (wydawca/CLI)**, ~60 min: `seal.py` — wpis = `{seq, prev_hash, payload, ts}`; `hash = SHA-256(canonical JSON)`; podpis Ed25519 z `cryptography`. `verify_chain()` zwraca pierwszą nieprawidłową pozycję lub lukę w `seq`.
2. **TS (PWA)**, ~60 min: weryfikacja w przeglądarce (WebCrypto Ed25519 z fallbackiem `@noble/ed25519`), klucz publiczny w QR/zapisany offline; czerwony/zielony stan „Zweryfikowano offline" ze znaną datą ostatniego wpisu.
3. **Testy + demo**, ~45 min: pytest/vitest „zmiana 1 bajtu → FAIL", „usunięcie wpisu → luka", „fork → alarm przy wymianie głów". Demo w trybie samolotowym: 2 urządzenia, wymiana „głowy" (hasz + seq, podpisana) — rozbieżność sygnalizowana.
4. **Opcjonalnie (c), ~30 min, tylko jeśli zostanie czas:** po powrocie sieci `ots stamp` na haszu korzenia (OpenTimestamps); pokazać jako „pending → potwierdzone". Nie w ścieżce demo (P0 invariant: offline). Nie mierzymy ani nie podajemy czasów potwierdzenia bez własnego pomiaru.

**Dokładne zdanie na pitch (PL):** „Każdy komunikat jest podpisany i połączony łańcuchem haszy, więc telefon **bez internetu** sam wykryje fałszerstwo lub usunięty wpis — bez blockchaina, bo nie potrzebujemy konsensusu, tylko dowodu."

**Odpowiedź na pytanie jury:** „Blockchain wymaga łączności i konsensusu, a u nas jest jeden wydawca i zero zasięgu; podpis i łańcuch haszy dają tamper-evidence offline, a zakotwiczenie hasha w publicznym łańcuchu to opcjonalny krok po powrocie sieci." Uczciwe ograniczenie: łańcuch bez świadków nie wykrywa obcięcia ogona.

## Luki / niepewność
- WFP: brak niezależnej ewaluacji Building Blocks; 98% i liczby beneficjentów — dane własne.
- Rekor, czas potwierdzeń OTS, dokumentacja Python `cryptography` — nie zweryfikowano w sieci.
- Skład jury BHL nieznany; brak danych o zwycięzcach BHL.
- Nie cytować w pitchu liczb WFP/Gartner bez dopisania do `prep/brief.md#approved-claims`.
