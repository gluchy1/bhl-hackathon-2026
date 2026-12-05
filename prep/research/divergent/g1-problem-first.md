# G1 — Problem-first field evidence (idea cards)

Researched 2026-12-05. Sources are mostly press plus NIK letters. Items marked (snippet) were read only from search excerpts, so verify them before putting them on a slide. Novelty verdicts come from shallow searches: "open" means no match found, not proven empty.

### Reach-Check — did the alert and the siren actually reach the village?
- Track: 3 Threat verification (own variant: verify that warnings arrived, not that reports are true).
- User & moment of pain: the sołtys, an OSP member or a gmina crisis officer during every alert or siren test, and again in a real event. NIK audit D/25/507 on the Sept 2024 flood found RCB learned the send time of alerts only after the closing report, up to 8 hours later. Only one operator re-sent to people who entered the area mid-campaign, and the texts did not reflect the specific threat. Residents near the border say alerts arrive at 3-4 a.m. with no local explanation.
- Evidence: [NIK D/25/507 letter, 28 Nov 2025](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,kst~d_25_507_202511281209331764328173~id0~01,typ,kj.pdf); [RMF24, 13 Sep 2026](https://www.rmf24.pl/regiony/lublin/news-mieszkancy-przygranicza-skarza-sie/alerty-rcb-nie-mamy-in,nIdn,1017519).
- What we build in 24h: (1) Gmina starts an "alert campaign" and a village head's phone caches it offline. (2) Residents tap "heard it / did not hear it" and the village head taps "door-to-door done" per street, offline, each with a local timestamp. (3) On reconnect the records merge (CRDT/last-write by device) into a gmina map with a heard/not-heard layer and a time-to-reach curve. The demo injects a 10-minute drop and shows the gap list, "these 14 addresses never heard it".
- Why it's novel: closest is Kaua'i's [siren-test reporting form](https://www.kauai.gov/County-Press-Releases/Kaua‘i-Emergency-Management-Agency-launches-online-reporting-tool-for-monthly-siren-tests). It is an online-only form for monthly tests. Ours is offline, has a village-head role, covers real alerts, and gives a per-gmina map and curve. Verdict: open to partially covered.
- Resilience angle: it is built for the case where cell broadcast is delayed or the network is down. Observations queue on the device and sync later.
- Wow factor: it turns a NIK finding into a live "who was never reached" map.
- Biggest risk: the heard/not-heard counts may look thin with only jury phones in the demo, so we need a seeded simulation.
- Self-score: Innovation 4 / Resilience 4 / Practicality 4 / Design 4 / Completeness 4

### Wave Relay — "your street is N hours out", with no network
- Track: 3 / 1 (own variant: upstream-to-address warning).
- User & moment of pain: residents downstream of a dam or river when it fails. On 15 Sep 2024 the Stronie Śląskie dam gave way around 10:35. The Kłodzko mayor learned of it from a journalist after 12:00, and official word came about 14:30, when water was already in town. The Kłodzko gauge was destroyed, so level data was unreliable. NIK flagged missing reservoir comms fallback.
- Evidence: [OKO.press, 16 Sep 2024](https://oko.press/dlaczego-burmistrz-klodzka-o-powodzi-dowiedzial-sie-od-dziennikarki); [Rzeczpospolita, 16 Sep 2024](https://www.rp.pl/kleski-zywiolowe/art41133291-powodz-w-polsce-nysa-w-klodzku-miala-prawie-8-metrow-czujnik-sie-zepsul).
- What we build in 24h: (1) A sentinel at an upstream bridge logs "water at mark X" plus a photo, offline. (2) The app cross-checks it against other sentinels and agency gauge snapshots, and flags a broken gauge when readings disagree. (3) It computes a travel-time ETA per downstream address from a simple reach model (public hazard-map geometry) and pushes cached "your street is N hours out" cards over local mesh/BLE or a handed-out QR sheet.
- Why it's novel: closest is HydroCrowd ([Giessen](https://www.uni-giessen.de/de/fbz/zentren/zeu/activities/researchprojects/HydroCrowd/join?set_language=de)), which has virtual staff gauges and offline drafts but is science-oriented. It has no agency cross-check, no per-address ETA and no delivery cards. Crowd level capture is crowded; the ETA and card layer is open.
- Resilience angle: it works when the gauge is destroyed, power is out and BTS sites are dead.
- Wow factor: a visible clock that tells a street how much time it has.
- Biggest risk: a credible travel-time model in 24h. We need a clearly labelled simplified model and no precision claims.
- Self-score: Innovation 4 / Resilience 5 / Practicality 3 / Design 4 / Completeness 3

### Proof Pocket — evidence of where and when you were, when GPS lies
- Track: own problem (continuity of logistics/field work under GNSS interference); touches track 2 users.
- User & moment of pain: drivers, farmers, carshare users and field crews in northern and eastern Poland. Tachographs use GNSS mainly for time sync, and drivers were blocked or at risk of fines when "time no longer matched". Carshare cars appeared in Puck Bay or Russia, so users could not end rentals and billing was wrong. Italian hauliers were fined for GNSS gaps.
- Evidence: [INT/gov.pl, 23 Jan 2026](https://www.gov.pl/web/national-institute-of-telecommunications/when-gps-lies-how-satellite-positioning-interference-is-increasingly-disrupting-our-lives); [trans.info](https://trans.info/en/lack-of-gnss-signal-439806).
- What we build in 24h: (1) A PWA/Android app compares GNSS fix, network location and system clock and flags jumps and inconsistencies. (2) It keeps a hash-chained, monotonic-clock event log. (3) One tap exports a signed evidence sheet (QR + PDF: "interference 14:02–14:19, last trusted fix, tachograph print advice"), and anonymised interference events merge into a map on reconnect. The demo injects a fake spoofing signal.
- Why it's novel: closest is Google GnssLogger's [spoof/jam tab](https://developer.android.com/develop/sensors-and-location/sensors/gnss-spoof-jam), plus CU Boulder's GNSSAlarm and JRC's CrowdShield. They detect and display. I found no tamper-evident log, signed evidence export or dispute angle. Verdict: partially covered; novelty is the evidence layer.
- Resilience angle: it needs no network and no GNSS to keep a trustworthy timeline, and it syncs the map later.
- Wow factor: a live "your GPS is being spoofed" alarm followed by a document that wins an argument with an inspector.
- Biggest risk: the detection logic is well trodden, so the pitch must lead with the evidence export.
- Self-score: Innovation 3 / Resilience 4 / Practicality 4 / Design 4 / Completeness 4

### PowerCard — a household survival clock for people on home oxygen or ventilators
- Track: 4 (survival-time simulation) at household scale, plus 1.
- User & moment of pain: people on home oxygen, ventilators or insulin fridges, and the volunteer or OSP crew who must decide whom to visit first in an outage. Poland has no registry: Sejm interpellation 17319 (22 May 2026) says social workers lack automatically updated registers and that the GDPR basis for sharing is unclear. In Spain's 28 Apr 2025 blackout, patient groups demanded a registry. Spain's draft decree (24 Jul 2026) tiers risk by survival time without the device.
- Evidence: [Sejm interpellation 17319](https://api.sejm.gov.pl/sejm/term10/interpellations/17319/body); [Redacción Médica, 29 Apr 2025](https://www.redaccionmedica.com/secciones/neumologia/apagon-electrico-registro-pacientes-electrodependientes-protocolo-6155); [Sanidad](https://www.sanidad.gob.es/gabinete/notasPrensa.do?id=6970).
- What we build in 24h: (1) The patient or carer fills a consent-based card: device, battery hours, fridge. Data stays on their phone. (2) A QR on the door or fridge shows responders "hours of margin left" computed from the outage start time, with no server. (3) A volunteer scans the cards on a street and gets a list sorted by hours left, matched to nearby generators.
- Why it's novel: closest is the [HHS emPOWER Map](https://empowerprogram.hhs.gov/empowermap), which is US, claims-based and only aggregate. Ours is household-held, offline and operational. Verdict: partially covered; no open-source operational equivalent found.
- Resilience angle: no central database, a clock that runs offline, and sharing only when the patient shows the QR.
- Wow factor: a scan turns a stranger's door into "4 h of oxygen left, nearest generator 300 m".
- Biggest risk: it sits next to the team's survival-time calculators, so we must stress the per-person consent model and the QR hand-off.
- Self-score: Innovation 4 / Resilience 5 / Practicality 4 / Design 4 / Completeness 3

### Analog Mode Kit — run the municipality or water plant when IT is dead
- Track: 4 (continuity of an isolated facility), own variant (cyber outage).
- User & moment of pain: staff at a gmina, water utility or hospital in the first hours of a ransomware or SCADA incident. Tolkmicko staff read anomalous values as a station glitch. In the Südwestfalen-IT ransomware (Oct 2023, 72 municipalities), address data was unavailable, retired fax machines were revived and offline work had to be re-entered later. On 30 Nov 2026 the ministry told water utilities to prepare to run without the central control system.
- Evidence: [Defence24, 2025](https://defence24.com/other/polish-water-and-sewage-sector-under-pro-russian-attacks-what-does-this-mean); [KommunalWiki](https://kommunalwiki.boell.de/index.php/Cyberangriff_auf_die_S%C3%BCdwestfalen-IT_2023); [Spider's Web, 1 Dec 2026](https://spidersweb.pl/2026/12/cyberataki-polskie-wodociagi-nowe-rekomendacje.html).
- What we build in 24h: (1) Describe a site in one YAML: contacts, roles, valves, rounds. (2) The generator builds a PWA plus a printable PDF binder, with a contact tree that tracks staleness per number, role cards and an "is this an attack?" triage card. (3) A drill mode times a manual-mode run and logs it. Pre-numbered QR paper forms flag missing sequence numbers and record the suspect window for later re-entry.
- Why it's novel: closest is the [CISA/MS-ISAC ransomware guide](https://www.cisa.gov/sites/default/files/2023-01/CISA_MS-ISAC_Ransomware%20Guide_S508C.pdf), a static fill-in template. I found no generator with staleness tracking, drills or OT focus. Verdict: partially covered; tooling is open.
- Resilience angle: offline by design, copies on phones and USB sticks, nothing depends on the compromised network.
- Wow factor: pull the network cable on stage and the plant keeps running from the kit.
- Biggest risk: it can read as a document generator rather than a live system, so the drill timer and sync of paper re-entry must be demoable.
- Self-score: Innovation 3 / Resilience 5 / Practicality 4 / Design 3 / Completeness 4

### Assist-Drill — the evacuation gap report for people who cannot walk out
- Track: 1 (local coordination), own variant (evacuation preparedness).
- User & moment of pain: a school, DPS or office building manager before and during an evacuation. NIK P/25/050 found that some units treated an outdoor assembly point as compliance, with no equipment, procedure or training for people with special needs, and four units reported evacuation data that did not match reality. NIK R/25/004 (Mar 2026) found a school evacuation ignored the needs of students with disabilities. In Paiporta, staff counted six of 115 residents missing only after moving them upstairs.
- Evidence: [NIK P/25/050 report](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,lby~p_25_050_202508181221551755512515~01,typ,kk.pdf); [NIK R/25/004 letter](https://bip.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,dki~r_25_004_202603161632381773675158~id2~01,typ,kj.pdf); [Ara, 1 Nov 2024](https://es.ara.cat/valencia/impotencia-no-salvarlos-obstaculos_1_5188206.html).
- What we build in 24h: (1) A local-only register per floor: who needs help, the assigned helper and equipment (evacuation chair). (2) A drill mode times each person from alarm to safe. (3) It outputs a gap report: unassigned people, missing equipment, untrained helpers, and the helper-to-person ratio per floor. During a real event the same screen shows who is still inside.
- Why it's novel: closest are DrillReady ([App Store](https://apps.apple.com/us/app/drillready/id6760840066)), a school drill roll call, and PEEP templates. None link a needs register to a helper, equipment and a timed drill with a gap report. Verdict: partially covered. Caution: the roll-call part sits near the shelter-roster idea, so lead with the plan and gap report.
- Resilience angle: data stays on the device, which also fits health-data privacy, and it works with no network.
- Wow factor: a drill ends with a printable "7 people have no assigned helper" report.
- Biggest risk: jury may see it as a roster. The gap report must be the hero screen.
- Self-score: Innovation 3 / Resilience 4 / Practicality 5 / Design 4 / Completeness 4

### AlertGap — a decision clock for the local crisis cell
- Track: 3 (clear picture for HQ), own variant (decision-to-send latency).
- User & moment of pain: the duty officer in a gmina or county crisis centre deciding whether to ask for an alert. In Valencia (29 Oct 2024) the ES-Alert was approved at 20:08 and sent at 20:11, while a deputy director testified he first considered sending it at 18:36. The message omitted "go to an upper floor". In Poland, NIK found alert text did not reflect the specific threat and that Nysa's evacuation was late.
- Evidence: [Olive Press, 15 May 2025](https://www.theolivepress.es/spain-news/2025/05/15/emergency-services-considered-sending-dana-alert-an-hour-and-a-half-before-it-was-sent-court-reveals); [NIK D/25/507](https://www.nik.gov.pl/kontrole/wyniki-kontroli-nik/pobierz,kst~d_25_507_202511281209331764328173~id0~01,typ,kj.pdf).
- What we build in 24h: (1) Pre-approved hazard-by-area alert templates with the protective action built in. (2) Threshold triggers (a gauge or water-level value) start a visible timer, and a second person approves. (3) It exports CAP XML plus plain text as a request package, and a timestamped log shows decision-to-send delay.
- Why it's novel: closest are [WMO CAP Composer](https://github.com/wmo-raf/cap-composer) and [CAPCreator](https://github.com/CAPTools/CAPCreator), online tools for national weather services. This is local, offline and built around the decision clock and audit trail. Verdict: partially covered.
- Resilience angle: an offline PWA on the duty officer's laptop, with the log synced later.
- Wow factor: a countdown that makes the cost of hesitation visible.
- Biggest risk: a gmina cannot send an Alert RCB directly, so the output is a request to the voivode, and that needs checking before we claim it.
- Self-score: Innovation 3 / Resilience 3 / Practicality 3 / Design 4 / Completeness 4

## Discarded ideas and why
- **Signal Pocket (BLE data-mule "I'm safe" messaging + signal map):** crowded. Briar, Serval, Bridgefy and several Devpost near-clones exist ([Dream Factory](https://devpost.com/software/dream-factory), [MeshNet](https://devpost.com/software/meshnet)).
- **Evidence Locker (claim-grade flood damage dossier):** real gap (claims only at the OPS in person, no assessment standard), but it is slow-burn recovery rather than crisis continuity, and Ulat and Damage Tracker already exist.
- **Schron-Audit (field verification of shelters vs the PSP registry):** NIK P/23/061 documents incomplete registers, but it is a data-collection checklist with low wow and sits next to the shelter-roster category.
- **HeatWatch (indoor temperature plus SMS escalation):** weakest novelty and close to a check-in roster. I found no documented Polish heat-death case, so the gap is structural.
- **Baltic cable sabotage tools:** I found no citizen-level operational failure, so it is a motivation slide only.
- **Border-area peer-corroborated sighting feed:** a disinformation risk, and the gov.pl issued warnings on drone-related disinformation.
- **Water-priority queue (drought):** overlaps the needs board, and I found no published priority rules to anchor it.
- **Crisis-plan linter:** useful but a document tool with low demo value.
