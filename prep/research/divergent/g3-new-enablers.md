# g3 — New enablers: what just became possible (late 2026)

Lens: tech-first. Research 2026-12-05 by 4 parallel web-research subagents (on-device AI, phone-to-phone transport, phone sensors, local-first/agents/hardware). Browser constraints we must respect: no barometer in browsers; no Battery Status / Generic Sensor on iOS Safari; Web Bluetooth cannot do phone↔phone; Web NFC Android-only; Chrome built-in Gemini Nano is desktop-only (16 GB RAM, ~22 GB disk); WebGPU now on Chrome Android 12+ and Safari 26 ([web.dev, Nov 2025](https://web.dev/blog/webgpu-supported-major-browsers)). Satellite direct-to-cell is **not** live in Poland ([android.com.pl 2026](https://android.com.pl/tech/1023047-starlink-mobile-wkracza-do-polski/)), so we drop it as a demo enabler.

---

### 1. Blackout Sentinel — every plugged-in phone/laptop becomes a grid-power probe that maps outages and restorations street by street
- **Track:** 3 (Weryfikacja zagrożeń) — sensor-verified reports instead of "my power is out" posts.
- **User & moment of pain:** Crisis HQ / energy operator in the first hour of a blackout: they don't know *which* blocks are dark and when power returns. Residents with a phone on a charger.
- **Evidence:** GridWatch (Berkeley, charge-state + mic 50 Hz hum + motion veto) [paper](https://www.eecs.berkeley.edu/~prabal/pubs/papers/klugman14gridwatch.pdf); Iberian blackout Apr 2025, GSMA used crowd "no service" reports [GSMA 2025](https://www.gsma.com/get-involved/gsma-membership/gsma_resources/how-spains-mobile-networks-performed-during-the-iberian-grid-collapse/).
- **24h demo:** (1) Open PWA on 3 phones/laptops on chargers, Wake Lock on. (2) Unplug a power strip → devices detect charge-loss, veto by DeviceMotion (not just unplugged by hand), confirm by absence of 50 Hz hum → signed 60-byte event queued offline. (3) Reconnect → HQ map shows outage polygon + restore timeline, duplicates merged, single-device unplugs rejected as false alarms.
- **Why novel:** GridWatch was a native Android research app (2014–19, Ghana); ours is zero-install web, includes laptops, tracks *restoration*, and does quorum-based false-alarm filtering.
- **Resilience:** detection is fully local; events are tiny and queued; works over any later link (hotspot, QR, mesh).
- **Wow:** jury watches the map go dark the second we pull the plug on stage. · **Risk:** Battery Status API absent on iOS/Firefox — demo on Android Chrome + laptops.
- **Self-score:** Innovation 5 / Resilience 4 / Practicality 4 / Design 4 / Completeness 4

### 2. Glass Drop — official bulletins travel phone-to-phone through glass and sound: animated QR + audio chirps, signed and re-broadcastable
- **Track:** 1 (local coordination) / own: information continuity when mobile data is dead.
- **User & moment of pain:** Gmina crisis team needs to push a map/PDF/instructions to residents with no network; residents need to know a message is genuine (anti-disinformation).
- **Evidence:** libcimbar/animated-QR in WASM, ~100s KB/s [github](https://github.com/sz3/libcimbar); ggwave data-over-sound with Web Audio build [repo](https://github.com/ggerganov/ggwave), [HN 2025-02-25](https://news.ycombinator.com/item?id=43162793).
- **24h demo:** (1) Laptop "town hall window" loops a fountain-coded animated QR of a signed bulletin pack (map tile + text). (2) Phone scans for seconds, verifies Ed25519 signature → green "authentic, gmina X". (3) That phone becomes a re-broadcaster; a short alert code is also played over a speaker (simulating FM/PA) and decoded by a 3rd phone.
- **Why novel:** Decimen/TXQR move files but have no provenance or relay; Chirp (dead) had no crisis/authenticity layer. Combining signature + relay + two zero-pairing channels is new.
- **Resilience:** zero infrastructure, no pairing, works with screen + speaker only; transfer-minimal (fountain codes tolerate missed frames).
- **Wow:** a phone with airplane mode on receives a verified map from a screen in 5 seconds. · **Risk:** QR throughput on cheap cameras/bad light; keep packs small.
- **Self-score:** Innovation 5 / Resilience 5 / Practicality 3 / Design 4 / Completeness 4

### 3. Sky Ear — a self-assembling civilian acoustic net that turns open browser tabs into drone/explosion detectors
- **Track:** 3 — structured, geolocated, cross-confirmed reports instead of panicked 112 calls.
- **User & moment of pain:** Residents/municipal guards in eastern Poland during incursions (Sept 2025: 21 drones, public told to call 112 [Arms Control](https://www.armscontrol.org/act/2025-10/news/nato-downs-russian-drones-over-poland)).
- **Evidence:** Ukraine's Sky Fortress (~14,000 phone-based pole sensors per NATO JALLC, Jan 2026) [NATO PDF](https://nllp.jallc.nato.int/iks/sharing%20public/20260109_(nu)_%20uas_acoustic_sensor_systems_for_artillery_and_drone_threat_detection.pdf); Lithuanian open-source phone Shahed detector, 2026-06-19 [LRT](https://www.lrt.lt/en/news-in-english/19/2965205/lithuanian-startup-launches-open-source-network-to-detect-shahed-type-drones).
- **24h demo:** (1) 3 phones open the page; mic → FFT + YAMNet (TF.js) on-device. (2) Speaker plays a drone recording → each phone flags it; only ≥2 phones agreeing produce an event (false-alarm filter). (3) HQ map shows loudness-weighted bearing cone + timeline.
- **Why novel:** Sky Fortress is military fixed infra; Lithuanian app is a native app. Ours is zero-install, quorum-verified, and outputs a situational picture for civil HQ.
- **Resilience:** inference on-device; only ~50-byte detections transmitted.
- **Wow:** playing a sound makes three phones light up and a cone appear on the map. · **Risk:** security-sensitive framing and false positives; position as "acoustic event verification", not targeting.
- **Self-score:** Innovation 5 / Resilience 4 / Practicality 3 / Design 4 / Completeness 3

### 4. Siren Gap Map — crowd-audit where the civil-defence sirens can't actually be heard
- **Track:** 3 / own (warning-system resilience).
- **User & moment of pain:** Powiat crisis office before the next test siren (monthly/annual drills): no data on coverage holes, esp. new housing estates and indoors with double glazing.
- **Evidence:** no civilian siren-coverage crowd tool found by our search; nearest relative RedVox infrasound recorder. Poland moving RCB SMS → Cell Broadcast ~2027 [spidersweb 2026-08](https://spidersweb.pl/2026/08/alert-rcb-niezadowolenie.html), so sirens remain the no-network fallback.
- **24h demo:** (1) Residents arm the PWA before a scheduled test. (2) Mic detects rising/falling wail pattern; logs heard/not-heard + dB + indoor/outdoor. (3) Map shows silent zones; "not heard" + location is itself the report.
- **Why novel:** sirens are audited by engineering models, not by measuring what people hear.
- **Resilience:** fully offline capture; batch upload later.
- **Wow:** a heat map of "who would have slept through the alarm". · **Risk:** demo relies on a recorded siren; impact story > live data.
- **Self-score:** Innovation 4 / Resilience 3 / Practicality 4 / Design 4 / Completeness 4

### 5. Mówię-Raport — speak in any language, get a structured situation report, fully on-device
- **Track:** 3 — feeds HQ with clean, de-duplicated structured reports.
- **User & moment of pain:** Volunteer firefighters (OSP), foreign rescue teams, Ukrainian-speaking residents reporting a hazard with no network and no time to fill forms.
- **Evidence:** Transformers.js v4 Whisper on WebGPU, offline-cached [HF blog](https://huggingface.co/blog/transformersjs-v4); Gemma 4 Good winners (2026-08-24) did flood warning & sign language, none field reports [Google blog](https://blog.google/innovation-and-ai/technology/developers-tools/winning-entries-gemma-4-good-challenge/).
- **24h demo:** (1) Press-and-hold, say in UA/PL/EN "drzewo na linii, ul. Lipowa, iskrzy". (2) On-device Whisper → small model extracts {hazard, location, severity, people} → big-button confirm card in Polish. (3) Offline queue; on sync HQ merges near-duplicate reports.
- **Why novel:** AI Edge Gallery Audio Scribe only transcribes; offline translators translate text. Nobody ships voice→schema extraction in a zero-install browser app.
- **Resilience:** zero cloud inference; transmits ~200 bytes of JSON instead of audio.
- **Wow:** speak Ukrainian with Wi-Fi off, a Polish structured card appears. · **Risk:** model download size and mobile WebGPU speed; pre-cache, use whisper-tiny + rule/regex fallback for extraction.
- **Self-score:** Innovation 4 / Resilience 4 / Practicality 4 / Design 4 / Completeness 3

### 6. Pendrive Courier — sneakernet CRDT sync: carry a USB stick, sites merge automatically
- **Track:** own / any (directly hits "sync & conflict resolution on reconnect" + transfer minimization).
- **User & moment of pain:** Several cut-off sites (gmina office, fire station, school) whose staff physically move between them; today they copy whole Excel files and overwrite each other.
- **Evidence:** Automerge 3 (Aug 2025), >10× lower memory [automerge.org](https://automerge.org/blog/automerge-3/); File System Access API for direct read/write of the stick.
- **24h demo:** (1) Two laptops edit the same dataset offline, conflicting. (2) "Export to stick" writes only the delta (UI shows bytes vs full copy). (3) Plug into laptop B → auto-merge, conflict panel shows what was resolved and why; stick carries multi-hop provenance.
- **Why novel:** Automerge docs mention USB transfer conceptually, Briar syncs contacts over BT; no tool does multi-hop stick couriering with delta accounting.
- **Resilience:** zero network at all; tiny deltas; works on any laptop.
- **Wow:** a USB stick as a "network packet" — the jury sees conflicts resolved live. · **Risk:** looks like infrastructure, not a crisis use case — must be wrapped in a concrete domain.
- **Self-score:** Innovation 3 / Resilience 5 / Practicality 4 / Design 3 / Completeness 5

### 7. Battery-Budget Radio Console — a browser console for a €30 LoRa radio that rations sync by remaining energy
- **Track:** 4 / own — energy-saving as a first-class policy.
- **User & moment of pain:** Village sołtys or OSP station on a power bank/power station during a multi-day outage, using Meshtastic.
- **Evidence:** Firefox 151 shipped Web Serial 2026-05-21 [Mozilla](https://hacks.mozilla.org/2026/05/web-serial-support-in-firefox/); Meshtastic web client has offline issues [issue #1000](https://gh.r-mj.com/meshtastic/web/issues/1000); Polish preset split [awesome-meshtastic](https://github.com/ShakataGaNai/awesome-meshtastic/).
- **24h demo:** (1) Laptop connects via Web Serial/Bluetooth to a Meshtastic node. (2) Slider simulates battery 80%→15%: console switches from full sync to urgent-only, compresses messages into priority classes. (3) Show airtime/energy saved.
- **Why novel:** Meshtastic clients ignore host energy; NUT reads UPS but isn't in a browser.
- **Resilience:** maximal — LoRa, offline PWA, energy policy.
- **Wow:** a real radio sending a message across the hall with no network. · **Risk:** needs 2 Meshtastic boards on site (Farnell sponsor might help); without them, demo is simulated.
- **Self-score:** Innovation 3 / Resilience 5 / Practicality 3 / Design 3 / Completeness 3

---

## Discarded ideas and why
- **Satellite SMS mesh digest** — direct-to-cell not live in Poland; can't demo for real.
- **Barometric flood/floor sensing** — barometer not exposed to browsers; native only.
- **BLE phone-to-phone mesh (Bitchat-style)** — Web Bluetooth can't advertise; native only.
- **Wi-Fi Aware map-shard swarm sync** — native only, iOS↔Android broken.
- **Insulin cold-chain sentinel** — drifts into survival-time calculators; phones have no temp sensor.
- **Offline medicine-label reader** — medical liability, Polish drug DB missing.
- **Offline computer-use agent on legacy systems** — small models unreliable at tool calling; hard to demo safely in 24h.
- **Alert Echo (RCB SMS rebroadcast)** — needs native SMS access.
- **Offline translation desk for refugees** — drifts into shelter check-in.
- **Mine-tremor shake map** — too niche for this jury.
