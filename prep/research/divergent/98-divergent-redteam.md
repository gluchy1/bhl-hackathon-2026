# 98: Red team of the divergent synthesis (idea-swarm-2)

2026-12-05, about 18:40. Inputs: 00, g1–g6, and the URLs below. **Opened:** SINTEF, the Kaua'i bulletin, EchoSign and Lantern. **Not decoded:** the NIK D/25/507 PDF downloaded, but it uses hex glyph encoding and was not readable without tools. "Not found" does not mean "does not exist". This file replaces the 18:26 draft and keeps its conclusions where they still held.

## Verdict

1. The top 7 (78→71) sit inside the synthesis's own "±3 is noise" band, so its ranking carries little information.
2. **g4 and g6 change the answer.** **Pieczęć** came up independently in g4 #3 and g6 #1. That is stronger convergence than Reach-Check (g1+g3), and the synthesis never saw it.
3. **Puk-Puk** (g6 #5) is a safer PowerCard.

## Top 7 and wildcards

**1. Hours of Safety (78): downgrade to a module.**
- I opened [SINTEF](https://sintef.no/en/latest-news/2023/for-how-long-can-you-keep-warm-during-a-power-outage). It describes Oslo houses in January: a TEK17 house falls below 18 °C "after a few hours" and below 15 °C after about 48 h; a passive house lasts over 24 h. There is no tool.
- So the evidence supports the physics but not a Polish user need. It is also Norwegian stock, not Polish flats.
- [RMI "Hours of Safety"](https://rmi.org/resources/hours-of-safety-in-cold-weather/) already frames the same metric.
- There is no sync, no conflict and no second device, so T (3.5) and C (4) are inflated. A realistic T is 3.
- "Safe until 03:40" from a two-point fit repeats the single-number trap the red team flagged in LifeClock. The output has to be a conservative range.

**2. PowerCard (76): downgrade.**
- [Lantern: Power Outage Chat](https://apps.apple.com/app/id6821855530) (iOS, opened) is an offline Bluetooth neighbour app. It has check-ins, help requests, signed messages and a "Practice an outage" drill.
- Utility medical-baseline registries exist, e.g. Austin Energy. Sorting a street by remaining device hours was not found, so that niche stays open.
- **Blocker:** a door QR that anyone can read and that encodes "oxygen, 4 h left" is GDPR Art. 9 health data, and it also says "vulnerable person inside". It will be the first Q&A question. P 4 → 3.

**3. Reach-Check (75): keep, but fix the evidence.**
- I opened the [Kaua'i bulletin, 2025-03-25](https://content.govdelivery.com/accounts/HIKAUAICOUNTY/bulletins/3d8afa9). It is a live online "did you hear the siren test?" form. Together with BBK Warntag, the "heard or not" survey is prior art. Only the offline and sołtys walk-the-street layer is new.
- NIK D/25/507 is cited for two different claims. 00 says RCB learned send times up to 8 h late, a logging gap. `prep/mvp-proposal.md` says a Stronie Śląskie request never reached RCB. Neither claim is about residents not hearing alerts. **Unverified**, so open the PDF in a browser before quoting it.
- The demo is circular: "14 addresses never heard" comes from data we inject.
- Timing risk: the new SOiA app and Cell Broadcast are planned. Pitch it as a reach audit for any channel.

**4. Pharmacy Passport (75): kill.**
- The cited evidence ([PDM 2025](https://www.cambridge.org/core/product/1182A90851E5F153DBBD4F366A41C776/core-reader), Spanish emergency services) is about ambulances, not pharmacies. That is a misread.
- The card is self-signed, so anyone can issue one. Poland already has central e-recepta.
- Finding a double-dispense after a merge is an after-the-fact detection with a weak demo moment.
- SMART Health Cards and IPS already cover the card. I 3.5 → 2.5.

**5. Glass Drop (74): kill as a product; keep as Pieczęć's transport.**
- [EchoSign](https://github.com/TruVortex/echosign) (opened, CXC 2026 hackathon, MIT) sends Ed25519-signed 120-byte frames as FSK audio, offline.
- Animated-QR fountain codes exist in txqr and Blockchain Commons UR.
- What is left is a pairing of two existing techniques, and 00 itself calls the problem evidence weak.

**6. Alert Lens (72): downgrade.**
- It is a template matcher with nothing to sync, so D 4.5 and C 4 are generous.
- Japan's Safety tips already exists, and the SOiA roadmap includes accessibility and languages.
- Module, not product.

**7. Water-to-Door (71): kill for 22 h.**
- Novelty is real, since ISOK/Hydroportal has only static scenario maps.
- The build is too big for 22 h: IMGW archive, MZP polygons, OSM buildings and a heuristic.
- "Water reaches your door in N h" is a life-safety claim we cannot back.
- Fallback: show gauge-to-gauge lag measured on 2024 data. That is a different and smaller product.

**Wildcards**
- **Voice Codec:** the technique already exists as the PGP word list and Bytewords, and it is abstract on stage.
- **Silent Siren:** auris (Devpost) covers microphone plus flash. iOS background microphone access and vibration limits make a live demo risky.
- **Analog Mode Kit:** the timeliest (2026-11-30 recommendation), but a document generator, with I ≤ 3.

## Score inflation

- C ≥ 3 is given for ideas with zero code. D ≥ 4 is given for untested UIs.
- P 4 is given to Reach-Check and PowerCard with no user contacted.
- Hours of Safety and Alert Lens get T ≥ 3 with no sync at all.
- The "beats LifeClock" comparison uses the same rubric author and the same anchoring. Read 73–78 as a tie.

## g4 and g6: strongest ideas, missed by the synthesis

**Pieczęć (g4 #3, g6 #1): strongest candidate.**
- It is an explicit challenge item: false-alarm filtering in track 3.
- Demo: change one character on a printed poster and the phone turns red.
- It reuses most of the existing Ed25519 + QR stack.
- Prior art is partial: offline signed-barcode verifiers such as ICAO VDS / DigSig, EchoSign, and the IETF OEPB draft. A rumour tracker bound to signed bulletins was not found.
- Q&A must-haves: key pinning, sequence number and expiry against replay, and revocation.
- The Polish incident sources in g6 (Nysa, Iberian hoax) were **not opened**. Verify them before using them.

**Puk-Puk (g6 #5): replaces PowerCard.**
- It carries no health data, only a colour and a last-seen time, and merges last-seen-wins.
- It is feasible in 22 h.
- Lantern is the threat: it has neighbour check-ins. The difference has to be the absence alert ("no knock in X h → red"), not the check-in itself.

**KARTKA (g4 #1): use as the sync core, not as a product.**
- A CRDT delta on paper or screen is a good offline story.
- QR throughput is the risk.

**Mgła (g4 #4): a map-layer module.**
- Per-type half-lives on reports. Novelty is low.

**Wrongly dropped or underweighted:**
- **Pieczęć.** The synthesis kept the transport (Glass Drop, #5) and missed the product.
- **Ogon** (g6 #3, pet evacuation passport). An emotional, memorable demo that is buildable as tag-only.
- **The "tribal knowledge" / hand-over angle in g4 #8 (NIE-DWA-RAZY):** it duplicates the current direction, so no new value.
- **Not worth pursuing:**
  - Fala/ETER: FM data broadcast is unproven, and EchoSign exists.
  - Alarm 19:00: Lantern already has a drill.
  - Archiwum 48h and Bajka po Ciemku: off-theme.
  - Fault Bisect: needs a synthetic network.
  - Ile jeszcze nie wiemy: statistics without a wow moment.

## Not buildable or demoable in about 22 h for 3 people

- Water-to-Door, at the full scope described.
- Fala/ETER over FM.
- Sky Ear: also ethically ambiguous.
- Silent Siren on iOS.
- Mówię-Raport: on-device speech recognition on a phone through WebGPU.
- Hours of Safety, if it needs validated Polish building presets. Use labelled synthetic presets instead.

## Revised shortlist for 19:00

1. **Pieczęć, with Glass Drop as optional transport.**
2. **Reach-Check on the existing fallback.** Best reuse, evidence still unverified.
3. **Puk-Puk.** Add the PowerCard clock only if time allows.
4. **LifeClock unchanged**, for continuity.

Add two kill-filter questions:
- "Can we explain key distribution in 20 s?"
- "Does every number on screen have a defensible range?"
