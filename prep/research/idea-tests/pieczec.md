# Idea test: Pieczęć (signed offline bulletins + rumour loop)

Kill-test run on 2026-12-05. Code: `examples/demo-starter/src/demo_api/analyses/pieczec/`. Run with `uv run --locked python -m demo_api.analyses.pieczec.backtest`, from `examples/demo-starter`. **All backtest cases are synthetic.**

**Verdict: no-go as a standalone product.** The crypto works, but the problem evidence and the safety gate do not hold up. The signed-rebuttal QR is worth keeping as a 4–6 h module inside whichever product we lock.

## A. Can it work (technical spike)

- **Wire format** (`wire.py`) `[verified in code/data]`:
  - The 22-byte header holds kind, TERYT issuer, key id, topic, seq, issued, expires and flags.
  - Then come an optional 110-byte delegation cert, the UTF-8 text, and an Ed25519 signature (reusing `tarczapass/crypto.py`, RFC 8032).
  - Base45 encoding maps onto QR alphanumeric mode. This matters because `BarcodeDetector.rawValue` is a string, so raw binary is risky.
- **Key bootstrapping answer** `[verified in code/data]`:
  - The phone pins **one root key** (voivode/RCB) at install time.
  - Each bulletin carries its gmina's root-signed cert inline, so a phone verifies a gmina it has never seen (`neighbour-blackout` → verified).
  - A self-made cert claiming the gmina is refused (`self_cert-*`).
  - Revocation is a root-signed REVOKE bulletin that relays like any other (`stolen-revoked` → revoked). A phone that never receives it cannot know.
- **QR capacity** `[verified in code/data]`:

  | Text | Bulletin only | With inline cert |
  |---|---|---|
  | 140 Polish chars | 231 B, QR v11 | 341 B, QR v14 |
  | 280 chars | 375 B, QR v15 | 485 B, QR v17 |
  | 500 chars | — | 712 B, QR v22 |

  All at EC level M. A useful bulletin fits in one static QR. A v17 code needs to be printed about ≥ 4–5 cm wide; the "1 cm per 10 cm distance" rule of thumb is a vendor heuristic ([scanova](https://scanova.io/blog/qr-code-scanning-distance/)), not a measurement of ours.
- **Merge:**
  - Rumour reports form a G-Set keyed by (phone, counter).
  - 200/200 random partitioned gossip runs with duplicate delivery converged to identical sets and identical clusters `[verified in code/data]`.
  - This is correct by construction (set union), so it proves little.
- **Timing:** pure-Python verify takes median ≈ 7 ms. That is not representative of the browser; Web Crypto was not measured.
- **Browser, late 2026** `[confirmed in source]`:
  - Web Crypto Ed25519 verify: Chrome 137+, Safari/iOS 17+, Firefox 129+, about 90% global ([caniuse](https://caniuse.com/mdn-api_subtlecrypto_verify_ed25519)).
  - BarcodeDetector: Chrome Android only. iOS Safari has it behind a flag that is off by default ([caniuse](https://caniuse.com/mdn-api_barcodedetector)). iPhones therefore need a JS decoder (jsQR/zxing via qr-scanner), and iOS freezing issues are reported. Camera in a home-screen PWA was fixed in iOS 13.4 ([WebKit 185448](https://bugs.webkit.org/show_bug.cgi?id=185448)).
  - **Risk:** Safari storage is best-effort and LRU-evicted, and `persist()` is granted heuristically ([WebKit, 2023](https://webkit.org/blog/14403/updates-to-storage-policy/)). The pinned root key can be lost unless the app is installed to the home screen, so the key should also ship inside the app bundle.
  - Fully offline camera scanning from the service-worker cache: no source found `[hypothesis]`.

## B. Backtest

**Truth model.** A message is authentic if the gmina issued it, it is the current version, and the key is not compromised. Truth is set by origin, never by the verifier. The case set includes attacks we knew the candidate cannot beat (stolen key, replay to a phone that never saw the newer bulletin, printed text edited next to an intact QR) and cases where the baselines are fine (online, broadcast up). The grid is 12 origins × 3 network states, plus 5 phone-state cases, for n = 41.

**Baselines.**
- **B0, "looks official":** this is how the fake-soldier rumour worked.
- **B1, "cross-check":** check the gmina website or RCB/radio. In a blackout this leaves the case unresolved.
- **Pieczęć:** phone verdict, falling back to B1 when the verdict is unknown or malformed. Variants: "glance" (the user looks only at the green badge) and "live channel wins".

| Method | scope | n | correct | false accept | false reject | unresolved |
|---|---|---|---|---|---|---|
| B0 looks official | all | 41 | 17 | 24 | 0 | 0 |
| B1 cross-check channel | all | 41 | 24 | 0 | 0 | 17 |
| Pieczęć (reads signed text) | all | 41 | 30 | 6 | 0 | 5 |
| Pieczęć (glance at green) | all | 41 | 27 | 9 | 0 | 5 |
| Pieczęć + live channel wins | all | 41 | 34 | 2 | 0 | 5 |
| B0 looks official | blackout only | 17 | 7 | 10 | 0 | 0 |
| B1 cross-check channel | blackout only | 17 | 0 | 0 | 0 | 17 |
| Pieczęć (reads signed text) | blackout only | 17 | 10 | 2 | 0 | 5 |
| Pieczęć (glance at green) | blackout only | 17 | 9 | 3 | 0 | 5 |
| Pieczęć + live channel wins | blackout only | 17 | 10 | 2 | 0 | 5 |

**Adoption.** Blackout fakes only; non-adopters fall back to B0. The probability of acting on a fake is 0.96 at 5% adoption, 0.84 at 20%, 0.60 at 50% and 0.20 at 100%.

**Rumour loop.** 36 synthetic reports covering 6 true rumours.

| Method | precision | recall | pairwise F1 | clusters |
|---|---|---|---|---|
| Exact wording (spreadsheet) | 1.00 | 0.02 | 0.04 | 34 |
| Stems + Jaccard 0.3 (threshold fixed before the run) | 0.93 | 0.49 | 0.64 | 14 |

**Thresholds.**
- **Pass:**
  - T2: 0 false rejects of authentic bulletins.
  - T4: 280 chars + cert fit in QR ≤ v20.
  - T5: rumour F1 +0.60 over the baseline.
  - T6: merge converged in 200/200 runs.
- **Fail:**
  - T1: false accepts 2 vs B1 0.
  - T1b: phone-only false accepts 6 vs 0.
  - T3: blackout unresolved 5/17 = 29% > 25%.

**Limits / honest misses**
- `replay-*`: a superseded but unexpired genuine bulletin verifies on any phone that never saw the newer one. Signatures cannot prove a message is still the current version.
- `stolen_key-*`: a stolen key verifies until the REVOKE reaches the phone. Offline, that can be never.
- `poster_text_edit-*`: if the user glances at "green" instead of reading the signed text the phone shows, the edited printed text wins. This is a design problem.
- `lookalike-blackout`, `lookalike-noapp`: a fake with **no QR** stays unresolved. We can only reject it if *every* genuine notice carries a seal, which is untrue during rollout.
- `genuine-noapp`, `rebuttal-noapp`, `damaged_qr-blackout`: no root key or an unreadable QR means no help.
- `wrong_fact-*`: accepted by design. A signature proves origin, not truth.
- Rumours:
  - The Ukrainian and English reports become singletons, because there is no cross-language lexicon.
  - Recall is 0.49 on our own hand-written paraphrases.
  - The same author wrote the cases and the method, so a blind red-team set is still owed.
- The B1 "0 false accepts" figure in a blackout only means B1 abstains. Realistically, those residents fall back to B0 (10/17 fakes accepted).

## C. Evidence & usefulness

- **Interia fake-soldier story** `[confirmed in source]`:
  - [nId 7818927](https://wydarzenia.interia.pl/kraj/news-udawal-zolnierza-i-mowil-o-wysadzaniu-walow-zostal-zatrzyman,nId,7818927): a man posing as a soldier told people the flood banks would be blown up, and ABW detained him. The town is unnamed ("near Wrocław"); **g6's "Nysa" is unsupported**.
  - [The earlier article](https://wydarzenia.interia.pl/kraj/news-falszywy-wojskowy-straszy-wysadzeniem-walow-szuka-go-abw,nId,7818576): he spread it **in person** in several places, plus on social media. A QR code does nothing against a man in uniform talking.
- **RCB fake-SMS warning, 16 Sep 2024** `[confirmed in source]` ([money.pl](https://www.money.pl/gospodarka/rcb-ostrzega-uwaga-na-falszywe-alerty-7071934919044000a.html), [tvp.info](https://www.tvp.info/82415541/powodz-w-polsce-i-oszusci-falszywe-zbiorki-alerty-rcb-dezinformacja)):
  - RCB warned that SMS messages impersonating its alerts were circulating with links.
  - Police counted 117–150 fake fundraisers.
  - This is the documented impersonation vector, and it is SMS, not paper.
- **Forged gmina posters or notices in Poland:** none found `[hypothesis that it happens]`. The closest case is a **real** official's error: the Wrocław mayor's false report about the Mietków reservoir ([wprost](https://www.wprost.pl/11812567)). A signature would have *verified* that message.
- **Iberian blackout 2025** `[confirmed in source]`:
  - [Maldita](https://maldita.es/malditobulo/20250429/bulos-apagon-peninsula-iberica-en-abril-de-2025/) records hoaxes misattributed to von der Leyen, REN and the government, spread through WhatsApp text chains and Telegram/X.
  - CIS found 59.6% judged official information insufficient. The ara.cat page failed to load; the figure is confirmed through es.ara.cat and El Independiente.
  - The pain there was *too little* official information, not forged official information.
- **Do people check signatures?** In USENIX Security 2023 ([Gerhardt et al.](https://www.usenix.org/conference/usenixsecurity23/presentation/gerhardt)), professional EU COVID certificate checkers often only looked to see whether a QR code was present and never scanned it `[confirmed in source, abstract/snippets]`. That is a direct hit on the core assumption.
- **Real user and decision:**
  - The **resident** decides whether to act on a message. That happens rarely: a few times per crisis.
  - The **gmina crisis team** decides which rumour to rebut. Today they do this by phone, Facebook posts and loudspeaker vans `[hypothesis]`.
  - The payer (gmina, through OLiOC) is a `[hypothesis]`; no user has been contacted.

## D. Novelty / prior art

**The closest three:**
1. **EU Digital COVID Certificate.** The same architecture: a signed QR, an offline verifier, and a trust list refreshed over the network ([EC trust list](https://health.ec.europa.eu/ehealth-digital-health-and-care/ehealth-and-covid-19/eu-dcc-trust-list_en)). The difference: it certifies people, not public messages. It also shows that the hard part is distributing the trust list, not the crypto.
2. **IETF draft-sharma-oepb (June 2026).** Ed25519, root keys installed out-of-band, delegated authority keys, signed CANCEL, phone relay over BLE ([datatracker](https://datatracker.ietf.org/doc/html/draft-sharma-oepb-00)). The difference: no paper/QR channel and no third-party rumour rebuttal. Our delegation design is essentially theirs.
3. **arXiv 2607.08383 (Jonderko & Wodo, July 2026).** Ed25519 + CBOR in an offline-verifiable QR, ending in a hybrid online registry *because offline revocation fails*. That is exactly our honest miss, and it comes from likely Polish authors whom a local jury may know ([arXiv](https://arxiv.org/abs/2607.08383)).

**Also relevant:**
- EchoSign (hackathon): Ed25519 over audio, with no pinned authority.
- 3GPP TR 33.969 §10: cell-broadcast signing was studied and not standardised ([ETSI](https://www.etsi.org/deliver/etsi_tr/133900_133999/133969/17.01.00_60/tr_133969v170100p.pdf)). This is a strong pitch fact.
- ICAO VDS-NC and France 2D-Doc: signed seals on paper.
- mObywatel QR check, which needs internet on both phones ([gov.pl](https://www.gov.pl/web/cyfryzacja/kod-qr--skuteczna-metoda-weryfikacji-mdowodu)).
- Internews rumour tracking: a manual method.
- Veriti (HackPSU 2026): crowd reports scored against official alerts, server-based.

**What is new:** only the combination of a paper/poster channel with a *signed rumour rebuttal*.

## E. Scores (rubric 06 §4)

| Criterion | Score | Evidence |
|---|---|---|
| Innovation (30%) | 3 | EU DCC, OEPB and arXiv 2607.08383 cover the core; only poster + rebuttal is new |
| Resilience (20%) | 4 | Verifies with zero network; paper needs no power; G-Set 200/200; but replay and stolen key pass offline, and iOS may evict the key |
| Practicality (20%) | 2.5 | No documented forged official notice in PL; the real vectors are in-person talk and SMS; checkers skip scanning (USENIX 2023); 20% adoption cuts P(act on fake) only 1.00→0.84 |
| Design/UX (20%) | 4 | One-word poster edit turns red is a strong stage moment; the glance failure and the missing iOS BarcodeDetector cost points |
| Completeness (10%) | 3 | Python core plus backtest works; no browser code yet |

**Weighted total:** 0.3·3 + 0.2·4 + 0.2·2.5 + 0.2·4 + 0.1·3 = **3.30 → 66/100**. The card estimate was 77.

**Falsification Go/No-Go.** The card's safety gate is "false verified on tampered/forged/replayed input = 0 and no worse than baseline".
- **Result:** fail. 6/41 false accepts phone-only and 2/17 in a blackout with live-channel precedence, against B1's 0 (B1 abstains).
- It does beat B0 by a wide margin: 2 vs 10 blackout false accepts.
- The 20-second Q&A answer now exists (root pin + inline cert + REVOKE + expiry/seq), but it honestly concedes replay and key theft.

## F. Verdict: no-go as the product; salvage as a module

**Why it dies:**
1. The pain it solves, a forged *official* notice, has no documented Polish case. The documented cases are in-person rumour, SMS phishing, and official errors that a signature would happily verify.
2. The users-don't-scan evidence (USENIX 2023) and the adoption math mean little population-level effect.
3. The core is already covered by EU DCC, OEPB and a July 2026 Polish arXiv paper.
4. The safety gate fails structurally on replay and key theft.

**If the team still wants it (go with changes):**
- Mandatory short expiry: ≤ 6 h for ALERT.
- Seq gossip between phones.
- Live channel overrides the phone.
- Dual signature (gmina + root countersign) for ALERT-class bulletins, so one stolen gmina key cannot issue an evacuation.
- The phone shows the signed text full-screen, with no green-only badge.
- Ship the root key in the app bundle.
- Rerun on a blind red-team set.

**24 h plan, as a module in the locked product:**
- **4 h:** port `wire.py` to TypeScript on Web Crypto, plus a qr-scanner verifier page.
- **2 h:** HQ "issue a rebuttal" form that prints an A4 poster.
- **1 h:** demo the edit-a-word → red moment, rehearsed on both iOS and Android.

**Open items:**
- `pieczec/backtest` is a package, not `backtest.py`, so the shared `test_backtest_all` glob keeps passing without touching `backtest_all.py`. At integration, register it and flatten it back to `backtest.py`.
- No dependencies were added.
