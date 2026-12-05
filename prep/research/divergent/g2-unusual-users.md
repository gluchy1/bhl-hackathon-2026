# G2 — Unusual users / jobs-to-be-done (idea swarm 2)

Generated 2026-12-05. Lens: people who are not dispatchers or hospitals. Sources were seen via search by subagents; items marked *(snippet)* were not opened in full. Scores are self-scores 0–5 (Innovation / Resilience / Practicality / Design / Completeness).

### Alert Lens — turn a Polish RCB alert into a Ukrainian/English/easy-read action card, offline
- Track: 3 (Weryfikacja zagrożeń, reversed: situational picture for the *recipient*) + 1.
- User & moment of pain: Ukrainian-speaking mother, tourist or foreign worker gets a Polish-only RCB text during a flood. At every alert; today humans translate by hand.
- Evidence: UNHCR, 20 Sep 2024, partner Nomada hand-translating official alerts during the flood — https://www.unhcr.org/europe/node/24843 · NIK audit D/25/507 (Mar 2026): alerts of 11–15 Sep 2024 did not reflect the specifics of the threat — https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,kst~d_25_507_202511281209331764328173~id0~01,typ,kj.pdf
- Build in 24h: (1) airplane mode, paste/scan a real Polish alert; (2) the PWA matches it to a vetted hazard+action template library (flood, evacuation, no water, siren) and shows a UA card with pictogram, ONE action and a one-line why; (3) tap for offline TTS, flip to PL/EN/large-print. Free text falls back to a small on-device MT model, labelled "machine translation".
- Why novel: closest is Firefox Translations/Bergamot (on-device page translation, PL+UA since Jul 2022); it has no hazard templates, pictograms or action extraction. BridgeCue (Devpost) is symbol-based but not alert-driven.
- Resilience: all templates + TTS cached; zero network after install; nothing to transfer.
- Wow: a judge pastes a real alert and sees an actionable Ukrainian card in two seconds, offline. · Risk: TTS/MT voices for Ukrainian offline are heavy or weak; keep the template path as the real feature.
- Self-score: 4 / 5 / 4 / 5 / 3

### Silent Siren — a phone that turns the siren and the "all clear" into flash, vibration and a plain-language screen for deaf users
- Track: 3 (alert verification: real vs test vs cancelled).
- User & moment of pain: deaf or hard-of-hearing person alone at home; a siren test or alarm sounds and nothing says whether it is real, or later whether it was cancelled.
- Evidence: RMF24/PAP, 21 Oct 2026, Fundacja Avalon: alerts are abstract, no follow-up on cancellation, no way to request evacuation help — https://www.rmf24.pl/polska/news-problem-z-alertami-rcb-osoby-z-niepelnosprawnoscia-wyliczaja-przeszkody-i-zawilosci,nIdn,1022758 · RPO (Oct–Nov 2024), flood messages audio-only, no PJM/subtitles — https://bip.brpo.gov.pl/pl/content/rpo-powodz-komunikaty-dostepnosc-ozn-krrit-odpowiedz
- Build in 24h: (1) play a siren from a speaker; (2) the PWA detects the Polish alarm pattern on the mic (FFT + simple matcher), flashes full-screen, vibrates, shows one pictogram + "what to do"; (3) a second tone/button state shows "TEST ENDED / ALL CLEAR". Optional: big "I need help" card that queues a QR/SMS payload.
- Why novel: Apple/Android Sound Recognition detects sirens generically; no Polish signal logic, no action screen, no test/real/cancelled state. UTOG Telegram channels (Ukraine) are network-based.
- Resilience: the siren is the one alert that works without power-grid or cellular; the phone only needs its mic and battery. Detection duty-cycled for energy saving.
- Wow: live audio-to-light demo that the jury can hear and see on stage. · Risk: iOS PWA mic/vibration limits and false positives; test Android first.
- Self-score: 4 / 5 / 3 / 5 / 3

### Barn Guardian — power-failure risk clock and manual-takeover plan for farmers with livestock
- Track: 4 (survival-time simulation, autonomous facility) + 1.
- User & moment of pain: farmer with several poultry/pig/dairy buildings when ventilation, feeding and milking stop; which barn first, what by hand, how long until trouble. Rare but catastrophic.
- Evidence: FreshFruitPortal, 30 Apr 2025, Spanish blackout: ventilation and auto-feeding stopped, farms switched to manual tasks — https://www.freshfruitportal.com/archive/2025/04/30/blackout-in-spain-leaves-consequences-in-valencias-countryside/ · The Local, 16 Aug 2011, no-alarm power cut reportedly killed 117,000 chickens — https://www.thelocal.com/20110816/36985/
- Build in 24h: (1) enter barns, species, head count, generator and fuel; (2) tap "power lost": per-barn risk clock (explicit, editable assumptions, not claimed lethal limits) and ordered task list (open curtains, hand-feed, start generator, call neighbours); (3) a cheap ESP32/Meshtastic node or a phone-as-sensor pings family phones when mains drops, task completion syncs between phones.
- Why novel: UBiBot and plug-in flock alarms alert on outage but need an internet/cellular hub and have no multi-barn triage or procedures.
- Resilience: LoRa/Bluetooth/QR transport, local-only data, phone sleeps until trigger.
- Wow: unplug a "mains" cable, the phone screams and re-sorts the barn list. · Risk: domain thresholds; label every number as an editable assumption.
- Self-score: 4 / 4 / 4 / 4 / 3

### Boil Notice Desk — rules-driven boil-water decision, notice and clearance loop for small waterworks operators
- Track: 4 (isolated facility reserves) with a public-safety output.
- User & moment of pain: operator of a small gmina waterworks on generator power with failing pressure/chlorination; must decide whether to issue a notice, log rounds on paper, and track clearance sampling.
- Evidence: Texas Tribune, 19 Feb 2021, treatment/pump failures — https://texastribune.org/2021/02/19/texas-water-power-outages · Sejm interpellation, Sept 2024: four treatment plants in Kłodzko County flooded, some in emergency mode — https://api.sejm.gov.pl/sejm/term10/interpellations/attachment/ATTDC2HS8/i06212-o1.pdf
- Build in 24h: (1) log pressure, chlorine, tank level, generator status; (2) a transparent rules engine (thresholds editable, must be sourced from PIS) flags "notice required" and prints or QR-shares a Polish/UA notice; (3) two operators' logs merge and "clearance sampling due" appears; export tamper-evident log.
- Why novel: closest are Oxmaint and GoCanvas water-rounds checklists: plain forms, no decision, notice or clearance loop (offline support not checked).
- Resilience: local data, QR/Wi-Fi-direct merge, print fallback.
- Wow: reading drops below threshold and a ready-to-post notice appears. · Risk: Polish thresholds are not verified; present as configurable.
- Self-score: 3 / 4 / 5 / 4 / 4

### Voice Codec — pronounceable, checksummed sitrep codes for OSP crews on analog radio
- Track: 3 / 1 (transfer minimization).
- User & moment of pain: OSP crew or sołtys reading a structured report (who, where, need, count) over voice radio or a bad phone line; readbacks drift, numbers swap.
- Evidence: NIK summary (wartowiedziec.pl) that MSWiA radio is outdated, citing the Kłodzko flood — https://wartowiedziec.pl/serwis-glowny/aktualnosci/77284-sluzby-mswia-wciaz-w-epoce-analogowej-potrzeba-pilnej-modernizacji *(NIK original not opened)* · ARRL on Winlink congestion in Hurricane Milton — https://www.arrl.org/news/hurricane-milton-storm-updates
- Build in 24h: (1) pick a form, the app compresses it to ~10 spoken words from a Polish phonetic wordlist plus a check word; (2) read it over a real speaker/phone line; (3) the receiver types or speaks it, the app decodes, flags a mistyped word and restores the full form.
- Why novel: closest is Winlink/flmsg, which needs a licensed ham station and a data modem, not voice, and desktop software. No voice-readable error-detecting codec found in one search.
- Resilience: works on any voice channel; zero data transfer by design.
- Wow: whisper twelve words across the stage and a full structured report reappears. · Risk: if too abstract, it needs a crisp story (a village on a dead network with a single radio).
- Self-score: 5 / 5 / 3 / 3 / 3

### Pharmacy Passport — signed patient QR plus a mergeable emergency-dispense ledger
- Track: 1 (medicines) + 3.
- User & moment of pain: rural pharmacist or night-shift DPS nurse when e-prescriptions/EHR are down; nobody knows the patient's meds or allergies, and emergency dispenses get doubled.
- Evidence: La Comarca, Apr 2025, Spanish pharmacies and hospital during the blackout, conflicting accounts — https://www.lacomarca.net/hospital-suspende-operaciones-no-urgentes-residencias-subsisten-gracias-grupos-electrogenos/amp/ · Prehospital & Disaster Medicine, 12 Dec 2025: no Spanish EMS had a blackout contingency, recommends identifying home-device patients — https://www.cambridge.org/core/product/1182A90851E5F153DBBD4F366A41C776/core-reader
- Build in 24h: (1) the family shows an Ed25519-signed QR card (meds, allergies, devices, ICE); (2) the pharmacist scans it offline and records an emergency dispense; (3) two pharmacies sync later, the ledger merges (CRDT) and a double-dispense warning appears.
- Why novel: Apple Medical ID/MedicAlert are static, unsigned and have no dispensing record; EU Patient Summary needs connectivity.
- Resilience: signature verification and ledger are fully local.
- Wow: forged QR rejected live, then double-dispense caught after merge. · Risk: medical-data and legal sensitivity; use synthetic data and say "prototype".
- Self-score: 3 / 4 / 4 / 4 / 5

### Tanker Passport — QR provenance label for each water-tanker load
- Track: 1 (water points) + 3.
- User & moment of pain: tanker driver and receiving point after a flood; no way to tell where a load came from, when it was tested or chlorinated, or whether it is safe to feed into a network.
- Evidence: TVP, Sept 2024, tanker water pumped into the Głuchołazy network — https://www.tvp.info/82445385/powodz-2024-sytuacja-po-powodzi-w-glucholazach-brak-walow-na-bialej-glucholaskiej-od-glucholaz-do-nysy · GIS water-quality status after the flood — https://www.gov.pl/web/gis/powodz-w-poludniowej-polsce--aktualna-sytuacja-i-dzialania-panstwowej-inspekcji-sanitarnej
- Build in 24h: (1) at loading scan/log source, test date, chlorine and sign it; (2) the driver gets a QR label; (3) at the drop point a scan shows source, age, "safe until" and warns on anything unsigned or expired; discrepancies sync later.
- Why novel: no existing product found (one search); closest are generic cold-chain/asset-tracking QR labels.
- Resilience: signed, self-contained QR; no server to verify.
- Wow: one scan flips a tank from green to red on a stale test. · Risk: thin Polish evidence of how this is done today; may be perceived as logistics-adjacent.
- Self-score: 3 / 4 / 3 / 4 / 4

## Discarded ideas and why
- Sołtys house sweep / 100-metre canvass (coverage map): too close to shelter rosters and aid boards.
- Electro-dependent visit queue (nurse/telecare): drifts to time-to-zero and dispatch.
- Oxygen switch-over / CO coach: drifts to time-to-zero calculators.
- School stand-down and release desk: becomes a check-in roster; US competitors exist.
- Cold-chain excursion ledger: no authoritative hour limits found; fold into Pharmacy Passport only as an editable module.
- Alert relay with acknowledgement gap map (gmina to sołtys): near incident-handoff receipts.
- Radiogram Scribe (ham NTS forms): near receipts; folded into Voice Codec.
- OSP crew roster, dead-man check-in, buddy check-in for scouts: near dispatch/roster ideas.
- Parish priest / KGW ideas: no evidence found.
