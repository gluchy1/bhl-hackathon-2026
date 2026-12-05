# Idea test: handoff — offline incident-handoff receipt

Test thread, 2026-12-05 (all cited sources and measurements verified 2026-12-05). The job was to try to kill the idea. **Verdict: go with changes, and only as a fallback or a component, not as the headline.** Weighted score: **62/100**.

Run the backtest from `examples/demo-starter` with `uv run --locked python -m demo_api.analyses.handoff.backtest`. Code is in `examples/demo-starter/src/demo_api/analyses/handoff/` and the tests are in `tests/test_handoff.py`.

## A. Can it work? (technical spike)

What was built:

- **`protocol.py`:** binary handoff and ack records, Ed25519 signing (RFC 8032, the stdlib code reused from `tarczapass/crypto.py`), and Base45 encoding for QR alphanumeric mode.
  - The ack is bound to a 16 B SHA-256 digest of the exact signed report. A forged, replayed or misread ack therefore cannot mark a different report as delivered.
- **`ledger.py`:** a grow-only set of signed records (a G-Set CRDT).
  - The status (pending / acked / overdue / conflict) is computed from the records plus a clock, not stored.
  - Because nothing is stored, "overdue" survives a reload: a JSON round-trip reproduces it exactly.
  - Merge is set union. An ack that arrives before its report binds later.
  - The same sender and sequence number with different content is flagged as `conflict`.

Measured with `[verified in code/data]`:

| Payload | Bytes | Base45 chars | QR version (M) |
|---|---|---|---|
| handoff, 55 B Polish text | 139 | 209 | 8 |
| handoff, 175 B text (dam-breach example) | 259 | 389 | 12 |
| handoff, 254 B text (max) | 338 | 507 | 14 |
| signed ack | 88 | 132 | 6 |

- **Ed25519 timing:** 2.5–7 ms per sign or verify in pure Python, depending on machine load.
- **Merge convergence:** 40/40 random partition and gossip schedules, including replays, ended with identical state hashes and identical status boards.
- **Every report fits in one static QR of version 14 or lower.** The receipt fits in version 6. No animated QR is needed.

Browser side in late 2026 (from the prior-art and feasibility agent):

- **Web Crypto Ed25519** ships in Safari/iOS 17+, Chrome 137+ and Firefox 129+ `[confirmed in source: caniuse mdn-api_subtlecrypto_sign_ed25519]`.
- **IndexedDB on iOS:** Safari tabs lose script-written storage after 7 days. Home Screen web apps are effectively exempt, and `storage.persist()` is granted by heuristic, not guaranteed `[confirmed in source: webkit.org/?p=14403]`. Mitigation: install to the Home Screen and offer a log export.
- **QR scanning:**
  - `BarcodeDetector` works on Chrome Android.
  - On iOS Safari it is behind a flag and reportedly broken `[confirmed in source: caniuse, Apple dev forum 767761]`.
  - So iOS needs the ZXing-WASM `barcode-detector` polyfill or jsQR.
  - `getUserMedia` in Home Screen web apps has worked since iOS 13.4, with per-version regressions, so test on a real iPhone.

Constraints:

- Keys must be provisioned before the crisis.
- A lost device is a lost key, and every ack it held is lost with it.
- Courier transfer of a printed QR works.

**Can it work? Yes.** Nothing technical blocks it.

## B. Backtest

**The data is synthetic.** No public dataset of inter-staff handoffs with delivery truth exists.

How the cases are generated:

- A seeded *channel simulator* decides, independently of every method:
  - whether each report arrives, and when;
  - whether its ack gets back;
  - whether adversarial events happen: replays, forged "przyjęto" (received) for lost reports, or loss of the receiver's device before sync.
- There are 3 channels × 12 variants, so **n = 36 cases** and 1,040 reports.
- Channel loss rates are hypothesis values: QR 3%, radio 10%, courier 15%.

How it is kept fair:

- All methods see the same random draws.
- The candidate is the real `Ledger` running real signatures.
- The strongest baseline, **B2-diligent**, is a paper log that records verbal or radio acks, is reviewed every 15 minutes, never overlooks a line, never mis-copies a number and always spots a replay. It is a human doing our protocol perfectly.
- After the network returns, every method phones the receiver about each still-unconfirmed overdue item, at 3 operator-minutes per call (a hypothesis value).

Baselines:

- **B1:** "wysłano" (sent) is written in the log and nothing more.
- **B2-typical:** the same paper log with hypothesis parameters — review every 60 minutes, 10% of unacked lines overlooked, 3% of acks mis-copied, 50% of replays logged as new.

All 36 cases:

| Method | n cases | Lost reports | Lost, not yet due | Silent losses | Mean detect delay (min) | False 'delivered' | Replays logged as new | False overdue at 6 h | Reconcile op-min |
|---|---|---|---|---|---|---|---|---|---|
| B1 send-and-forget log | 36 | 109 | 18 | 14 | 93.7 | 13 | 22 | 0 | 414 |
| B2 paper log, diligent | 36 | 109 | 18 | 0 | 7.2 | 13 | 0 | 12 | 414 |
| B2 paper log, typical [hyp.] | 36 | 109 | 18 | 0 | 32.5 | 14 | 19 | 14 | 474 |
| Candidate: signed handoff receipt | 36 | 109 | 18 | 0 | 2.5 | 0 | 0 | 11 | 231 |

Benign cases only (no replay, forgery or device loss), n = 18:

| Method | n cases | Lost reports | Lost, not yet due | Silent losses | Mean detect delay (min) | False 'delivered' | Replays logged as new | False overdue at 6 h | Reconcile op-min |
|---|---|---|---|---|---|---|---|---|---|
| B1 send-and-forget log | 18 | 58 | 10 | 10 | 70.3 | 0 | 0 | 0 | 243 |
| B2 paper log, diligent | 18 | 58 | 10 | 0 | 7.0 | 0 | 0 | 6 | 243 |
| B2 paper log, typical [hyp.] | 18 | 58 | 10 | 0 | 30.4 | 1 | 0 | 7 | 273 |
| Candidate: signed handoff receipt | 18 | 58 | 10 | 0 | 2.4 | 0 | 0 | 6 | 114 |

By channel, B2-diligent vs candidate:

| Channel | Silent + false-delivered | Mean delay (min) | Reconcile op-min |
|---|---|---|---|
| in-person QR | 2 / 0 | 9.5 / 2.2 | 57 / 18 |
| radio relay | 6 / 0 | 7.2 / 2.3 | 177 / 105 |
| courier | 5 / 0 | 6.8 / 2.8 | 180 / 108 |

### Limits and honest misses

- **Against a diligent paper log in benign cases, the candidate has zero safety advantage.**
  - Silent losses are 0 vs 0, and false "delivered" is 0 vs 0.
  - What is left is about 5 minutes earlier detection and 53% fewer reconciliation phone-minutes. That 53% rests on the hypothesis of 3 minutes per call.
  - Every false "delivered" the candidate avoids comes from forged acks that **I injected**, aimed at lost reports as the worst case.
- **Without a reconnect, a delivered report whose ack was lost stays "overdue":** 11 such reports vs 12 for B2-diligent. The receipt cannot recover an ack that was lost.
- **If the receiver's device is lost before sync, its acks die with it.** Phone calls are still needed for those items, and a paper log at the receiver would survive the same event.
- **The candidate's detection delay was worse in 1/36 cases** (qr-replay2): the 0–5 minute attention lag beat a 15-minute review tick. The model also assumes someone is looking at the screen.
- **The receipt proves that a device acknowledged, not that anyone acted.**
  - A report the receiver never forwards (the NIK pattern below) is invisible to everyone upstream. Forward obligations are not modelled, so both methods detect 0.
- **Lost reports are detected, never delivered.**
- **Metric fix after the first run:** the first run counted lost reports that were *not yet due* at 6 h as "silent". That made G1 fail for every method, at 18. I split them out into "not yet due" rather than changing the threshold. Disclosed here.
- **Registry workaround:** `backtest` is a package with `__main__.py`, not `backtest.py`. `tests/test_backtest_all.py` pins the suite list and this thread may not edit shared files. On integration, register it in `SUITES` and flatten it back to `backtest.py`.

## C. Evidence and usefulness

**NIK audit D/25/507.** We read three post-audit statements (the Dolnośląskie voivode, the Kłodzko county starosta, and the mayor of Stronie Śląskie) `[confirmed in source]`:

- **Voivode statement, p. 3:** the voivode "nie przekazał Dyrektorowi RCB informacji o przerwaniu zapory w Stroniu Śląskim" (did not pass the dam-breach information to the RCB director), contrary to art. 21a(1) of the crisis-management act. "W rezultacie informacja… nie dotarła do RCB" (as a result the information did not reach RCB), and the population was not warned.
- **Voivode statement, p. 26:** the voivode learned of it at 10:35 from a local journalist. PSP Kłodzko (the fire service) heard at 12:07 and passed it to PSP Wrocław at 13:30.
- **Voivode statement, p. 36:** the WCZK (voivodeship crisis centre) shift report for 07:00–19:00 does not mention the dam.
- **County statement, pp. 15–16:**
  - The starosta heard at 12:13, but "informacja nie dotarła jednak do PCZK" (the information did not reach the county crisis centre).
  - Phones to the gminas failed because the mobile network was overloaded, so PCZK broadcast twice on an open radio channel.
  - "W PCZK nie otrzymano informacji zwrotnej z potwierdzeniem odbioru komunikatu od jakiegokolwiek odbiorcy" (PCZK received no confirmation of receipt from any recipient).
  - The event log had no entries between 00:50 and 13:25.
- **County statement, p. 24:** NIK expects "niezwłoczne potwierdzenie otrzymania informacji" (immediate confirmation of receipt), recorded "w dzienniku zdarzeń lub w formie pisemnej" (in the event log or in writing). It also says a messenger should have been sent to offices 100 m and 400 m away (pp. 4 and 26).
- **Stronie statement, p. 13:** the gmina crisis team was evacuated and lost radio contact with PCZK. The mayor "nie był pewien, czy udało się tą informację przekazać" (was not sure the information got through).

What this means for the idea:

- **For it:** the receipt-and-log gap is documented almost word for word.
- **Against it:** the headline failure, information not reaching RCB, was a **human decision not to forward** at the voivode level. The voivode "nie wie dlaczego" (does not know why, p. 35). A receipt does not fix a handoff nobody starts.

Who uses it and how often:

- **User:** the PCZK/GCZK/WCZK duty officer (dyżurny) `[confirmed in source as role]`.
- **Decision it changes:** "do I re-send this report by another channel or a messenger *now*?" `[hypothesis]`.
- **How often:** a few times per major flood or blackout per staff; rare, but high-stakes `[hypothesis]`.
- **What they do today:** a paper or electronic dziennik zdarzeń (event log), plus phone or radio `[confirmed in source]`.
- **Parliamentary question 5430 (Stożek, 2024):** telecom outages "uniemożliwiły skuteczne zarządzanie kryzysowe" (made effective crisis management impossible) in Stronie, Bystrzyca and Lądek `[confirmed in source]`.

## D. Novelty

The closest three:

1. **ACP 127 / STANAG 4406 military messaging** (e.g. the XOmail gateway). It generates automatic receipts and **raises an alarm when a receipt is missing**, which is our "overdue". The difference is that it needs a network and gateways. It has no offline QR or courier path, and civil gminas have no access.
2. **DisasterMesh** (open-source Android app). It has Ed25519 keys exchanged by QR and signed delivery receipts sent back to the sender. The difference is transport (a BLE mesh), the lack of a chain of command or overdue state, and that it is native, not a PWA. We saw only its README.
3. **PASAbi** (a Devpost hackathon project). It does offline phone-to-phone QR transfer of flood reports with a receipt. The difference is that it carries citizen data, not inter-staff reports. We could not confirm signing, and it has no overdue state.

Also checked:

- DTN custody-transfer receipts (an IETF draft) are conceptually identical.
- Everbridge escalates on confirmations, but needs a network.
- Winlink with the ICS-213 general message form and the ICS-309 communications log has no signed receipts.
- Briar can move data by USB, but has no receipt workflow.
- We found no public Polish crisis-management tool with offline receipts.

**Honest difference:** the combination — signed receipt, offline static QR or courier, and overdue state derived from the log — applied to the gmina → powiat → województwo chain. Each part has a named substitute, which hurts the Innovation score.

## E. Score

Rubric from 06 §4. Each score reflects what exists today plus what is realistically buildable.

| Criterion | Weight | Score | Evidence |
|---|---|---|---|
| Innovation | 0.30 | 2.5 | Known parts in a new combination. Against diligent paper, the measured gain in benign cases is minutes, not safety. Military receipt alarms and DTN custody receipts exist. |
| Resilience | 0.20 | 3.5 | Offline write, single-QR exchange, merge with 40/40 convergence and byte counts are proven in Python. Nothing runs in the browser or on two phones yet. |
| Practicality | 0.20 | 3.5 | NIK names the exact gap: no confirmation of receipt and an empty event log. The decision is a re-send, and the root cause (non-forwarding) is not covered. |
| Design/UX | 0.20 | 3.5 | A red/amber/green board with two taps to acknowledge is simple. iOS scanning needs a polyfill. No user test yet. |
| Completeness | 0.10 | 2.5 | Spike plus 8 green tests and a backtest. No UI. |

**Weighted:** (0.75 + 0.70 + 0.70 + 0.70 + 0.25) × 20 = **62/100**.

**Falsification test.** Thresholds were pre-registered in the module docstring, written before the first run and committed in the same commit.

- **G1 — candidate silent losses + false "delivered" = 0: PASS** (0, after the "not yet due" fix disclosed in B).
- **G2 — against B2-diligent, at least a 50% cut in failures or in reconcile minutes, with detection delay no worse: PASS.**
  - Failures went from 13 to 0 (100%), but all 13 are injected forgeries.
  - Operator-minutes went from 414 to 231 (44%).
  - Delay went from 7.2 to 2.5 minutes.
  - On benign cases only, failures are 0 → 0, and G2 passes on operator-minutes alone (243 → 114, 53%), which rests on the hypothesis of 3 minutes per call.
  - **This pass is narrow and resting on assumptions.**

## F. Verdict

**Go with changes. Use it as a fallback or a component, not as the standalone headline.**

**Why not a go:**
- Innovation is 2.5, and the "it's just a to-do list" risk is confirmed by the numbers.
- A disciplined paper log matches it on safety in benign conditions.

**Why not a no-go:**
- The mechanism works, with every report in one QR of version 14 or lower.
- NIK's text names the exact gap.
- It is cheap to build, and it reuses tarczapass crypto and lifeclock code.

**Required changes:**

1. **Track forward obligations.** A report with a `forward_to` field creates a child obligation. The origin's ack is only "complete" when a receipt for the forwarded report merges back. This is the only feature that touches the NIK pattern of "received but not forwarded", and it is the innovation hook paper cannot match. It is not yet built or measured, so re-run the backtest with a non-forwarding receiver as an explicit case.
2. **Pitch it as the NIK p. 24 recommendation made automatic,** not as "delivery".
   - Never claim it prevents loss.
   - Quote only the NIK lines above.
3. **Prefer embedding it as the handoff layer of the main idea** (for example LifeClock's fuel request) rather than a separate product.

**24-hour build plan** (if chosen):

- **By 23:00:** port `protocol` and `ledger` to TypeScript.
  - Web Crypto Ed25519.
  - IndexedDB with a JSON export.
  - A static QR rendered with a QR library.
  - Scanning with BarcodeDetector plus the ZXing-WASM polyfill.
  - Test on an iPhone **and** an Android phone. If iOS scanning fails, fall back to typing a short code.
- **By 03:00:**
  - An overdue board derived from the log, kept across reloads.
  - Two-tap acknowledgement.
  - The conflict badge.
  - Merge on reconnect, including file or USB import for the courier path.
- **By 07:00:** forward obligations, and a backtest case for a non-forwarding receiver.
- **By 09:30:**
  - A demo script: send → reload in airplane mode, still overdue → QR ack → reconnect and merge.
  - A test with someone outside the team.
  - Freeze.
