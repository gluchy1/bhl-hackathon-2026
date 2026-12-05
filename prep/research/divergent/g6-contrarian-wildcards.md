# G6 — Contrarian & Wildcards

Generator g6, 2026-12-05. Sources: prep/event.md and prep/challenges.md, plus web research by 4 subagents. Every number below is quoted from a linked source.

## Clichés the jury has already seen

1. One-tap SOS button that sends GPS by SMS ([devpost/sos](https://devpost.com/software/sos-i7lyho)).
2. Bluetooth or Wi-Fi Direct mesh chat ([devpost/crisisnet](https://devpost.com/software/crisisnet)).
3. Crowdsourced pin map where the reports are never verified ([devpost/reliefhub](https://devpost.com/software/reliefhub)).
4. LLM "DisasterGPT" chatbot ([devpost/disaster-gpt](https://devpost.com/software/disaster-gpt)).
5. Volunteer or resource matching board, AI triage dashboard, safe-route finder.
6. LoRa demos where the hardware is only simulated, and "ResQ…" names.

At TechCrunch Disrupt SF 2017, roughly 30 of 102 hacks were disaster-themed, and none of them won ([lifeboat.com, Sep 2017](https://lifeboat.com/blog/2017/09/disaster-relief-hacks-dominate-the-stage-at-the-disrupt-sf-2017-hackathon)). The winners that did stand out had three things in common:

- **One specific disaster.** Project OWL was built around Hurricane Maria ([LF, 2018](https://www.linuxfoundation.org/press-release/the-linux-foundation-open-sources-hardware-of-disaster-relief-project-that-won-first-call-for-code-global-challenge-led-by-ibm/)).
- **One narrow user.** Prometeo was built for firefighters ([TechCrunch, 2019-10-12](https://techcrunch.com/2019/10/12/ai-based-firefighter-safety-startup-prometeo-wins-ibm-call-for-code-challenge/amp/)).
- **Physical artefacts in the demo.**

**Rule for this lens:** every idea below is tied to a real Polish case, serves a narrow and overlooked user, and has a physical demo moment.

---

### 1. Pieczęć — official messages you can verify offline, plus a rumour tracker
- **Track:** 3 (Weryfikacja zagrożeń).
- **User & moment of pain:** Residents and the gmina (municipal) crisis team in the first hours of a blackout or flood. False rumours arrive with a fake source attached. In Sept 2024 a fake soldier went round Nysa saying the flood banks would be blown up ([Interia](https://wydarzenia.interia.pl/kraj/news-udawal-zolnierza-i-mowil-o-wysadzaniu-walow-zostal-zatrzyman,nId,7818927)). During the Iberian blackout a fake "von der Leyen confirms cyberattack" story spread ([Maldita, 2025-04-29](https://maldita.es/malditobulo/20250429/bulos-apagon-peninsula-iberica-en-abril-de-2025/)).
- **Evidence:** 60% of Spaniards said official information during the blackout was insufficient ([Ara/CIS, 2025](https://en.ara.cat/politics/cis-verdict-the-blackout-60-of-spaniards-believe-official-information-was-insufficient_1_5366777.html)).
- **What we build in 24h:**
  1. HQ types a short bulletin. It is signed with Ed25519 and comes out as a QR code and a printable A4 poster.
  2. A phone with no network scans the poster or a neighbour's screen. It shows a large green "GMINA X — VERIFIED 14:05", or a red "UNSIGNED / TAMPERED" if one character has been changed.
  3. A resident logs the rumour they heard ("dikes will be blown") on their phone. When the phone next syncs, HQ sees the rumour clustered with others as "heard 23×". HQ replies with a signed FALSE verdict, which spreads from phone to phone.
- **Why it's novel:** The closest things are the IETF drafts OEPB and WARN (2026). They are individual drafts and nothing deploys them ([draft-sharma-oepb-00](https://datatracker.ietf.org/doc/html/draft-sharma-oepb-00)). Internews rumour tracking does the rumour side by hand, on spreadsheets. We put both into a product that works offline, and the posters work as a sneakernet.
- **Resilience angle:** Keys are pinned while the phone is still online. A bulletin is about 200 bytes. Verification works with no network, relays don't need to be trusted, and paper posters need no power.
- **Wow factor · Biggest risk:** A jury member edits one word on a printed poster and the phone turns it red on stage. · Key distribution and revoking keys are hard to answer convincingly in Q&A.
- **Self-score:** Innovation 5 / Resilience 5 / Practicality 4 / Design 4 / Completeness 4

### 2. Fala — data hidden in local radio broadcasts *(MOONSHOT)*
- **Track:** 3, plus resource coordination (track 1).
- **User & moment of pain:** Everyone in a blackout. Radio is the medium people trust most: about half of Spaniards used a battery radio on 28 Apr 2025 ([Ara/CIS](https://en.ara.cat/politics/cis-verdict-the-blackout-60-of-spaniards-believe-official-information-was-insufficient_1_5366777.html)). But radio is one-way and leaves nothing on the phone to check later.
- **Evidence:** ggwave is an MIT-licensed data-over-sound library with a JS binding, at about 8–16 bytes/s with error correction ([GitHub](https://github.com/ggerganov/ggwave)).
- **What we build in 24h:**
  1. A local radio station, played from a laptop speaker, airs a 10-second chirp after each spoken announcement.
  2. Any phone hears the chirp through its microphone, with no pairing. It decodes a signed bulletin: water point list, curfew, rumour verdict.
  3. The phone stores the bulletin and can re-chirp it to the next flat, so the stairwell itself becomes the relay.
- **Why it's novel:** DAB+ Emergency Warning Functionality and US NOAA SAME tones carry alert headers to dedicated receivers. Fala turns any radio plus any phone into a channel for structured, verifiable data. Mesh apps fail when nobody nearby has the app ([Xataka, 2025](https://www.xatakandroid.com/aplicaciones-android/apagon-dejo-claro-que-no-podemos-depender-whatsapp-estas-apps-mensajeria-funcionan-incluso-internet)).
- **Resilience angle:** It works with no cell network, no Bluetooth pairing and no internet. Transfer is kept minimal (bytes per bulletin), and it can reuse the signatures from idea 1.
- **Wow factor · Biggest risk:** The jury hears a radio chirp and their own phones fill with verified data. · Reliability through a real FM receiver over the air is unproven, so we may have to demo over a speaker.
- **Self-score:** Innovation 5 / Resilience 5 / Practicality 3 / Design 3 / Completeness 3

### 3. Ogon — evacuation passport and offline reunion for pets
- **Track:** 1 (offline-first coordination).
- **User & moment of pain:** Pet owners and animal shelters during a flood evacuation. A Polish report found:
  - crisis plans assume owners will evacuate their own animals;
  - only 13% of the 228 institutions that replied had any crisis plan;
  - chipping is not mandatory.

  ([OKO.press, 2025-07-10](https://oko.press/zwierzeta-ewakuacja-raport)). The Kłodzko animal shelter flooded in 2024 ([wroclaw.pl](https://www.wroclaw.pl/dla-mieszkanca/psy-ze-schroniska-w-klodzku-sa-we-wroclawiu-ratowalo-je-schronisko-dla-bezdomnych-zwierzat)).
- **Evidence:** In a study cited by the Florida Bar, 44% of people who stayed behind for Katrina did so because of their pets ([Florida Bar](https://www.floridabar.org/the-florida-bar-journal/a-look-at-the-pets-act-and-related-florida-law-in-the-wake-of-hurricane-ian/)).
- **What we build in 24h:**
  1. The owner makes a printable QR collar tag before any crisis, holding photo, needs and contact. It works with no chip.
  2. A rescuer who finds the animal scans the tag offline, or takes a photo and logs where it was found. Records queue on the phone.
  3. On reconnect, the system matches found animals to "missing" reports by tag or image similarity, resolves duplicate records, and shows the owner: "Burek — shelter Wrocław, 14:20".
- **Why it's novel:** Petco Love Lost matches pets by photo, but only in the US and only online. Our version is offline, works in Polish, and starts from a paper tag.
- **Resilience angle:** The paper QR needs no power. The finder's phone stores records and forwards them later. Sync merges duplicate found-records.
- **Wow factor · Biggest risk:** We photograph a real dog toy found on stage, and it is reunited in the demo. · The jury may see pets as a side topic compared with saving people.
- **Self-score:** Innovation 4 / Resilience 4 / Practicality 4 / Design 5 / Completeness 4

### 4. Alarm 19:00 — a household blackout drill game
- **Track:** 4, applied to a household rather than a facility. This is not a fuel calculator.
- **User & moment of pain:** Families who received the government's "Poradnik bezpieczeństwa" (safety guide) by post from Dec 2025. Its tagline is "przeczytaj, przećwicz, zachowaj" (read, practise, keep), but it is a static PDF ([MSWiA](https://www.gov.pl/web/poradnikbezpieczenstwa)).
- **Evidence:** Sweden mailed its 5th-edition crisis brochure in Nov 2024 ([MCF](https://www.mcf.se/en/advice-for-individuals/the-brochure-in-case-of-crisis-or-war/download-and-order-the-brochure-in-case-of-crisis-or-war/)). Tokyo's preparedness app gamifies the same kind of guidance, but only for Japan ([App Store](https://apps.apple.com/us/app/id1290558619)).
- **What we build in 24h:**
  1. A parent schedules a surprise drill. At 19:00 every family phone switches to "blackout mode": dark screen and a countdown.
  2. Each member gets role cards ("find the torch", "turn off the gas", "fill water"), timed and confirmed by a photo or a chirp.
  3. The family gets a readiness score with gaps highlighted ("no radio"). Anonymous scores sync to a gmina heatmap of the most prepared blocks.
- **Why it's novel:** Prepare with Pedro is paper and aimed at ages 5–8. Tokyo's app is a quiz. Nobody runs live, timed, multi-phone family drills based on the Polish guide.
- **Resilience angle:** The drill runs fully offline with peer-to-peer sync between family phones. Only the aggregate is uploaded. The drill itself trains people to cope without power.
- **Wow factor · Biggest risk:** The jury's phones go dark and they have 90 s to "find the torch". · The jury may see a game as preparation rather than "operation during a crisis".
- **Self-score:** Innovation 4 / Resilience 3 / Practicality 4 / Design 5 / Completeness 4

### 5. Puk-Puk — absence alerts for seniors living alone
- **Track:** 1.
- **User & moment of pain:** Older people living alone in high-rise blocks during multi-day blackouts. Ukrainian Red Cross says they face the greatest difficulties, and that help is found through neighbours' word of mouth ([URCS, 2026-02-07](https://redcross.org.ua/en/news/2026/02/139427/)). People were trapped in lifts on 28 Apr 2025 ([Reuters/The Star](https://www.thestar.com.my/news/world/2025/04/29/outage-leaves-spaniards-and-portuguese-trapped-unable-to-pay-and-feeling-powerless)).
- **Evidence:** As above. The official guide has a chapter on people who need special help ([gov.pl](https://www.gov.pl/web/poradnikbezpieczenstwa)).
- **What we build in 24h:**
  1. Each opted-in flat gets a sticker on the door with a QR code and a three-colour paper card: OK, NEED, NO ANSWER.
  2. A neighbour on a stairwell round scans the sticker in one tap and records the card colour. The phone works fully offline.
  3. The block view shows how long since each flat was last seen. Flats not seen for a long time go red ("flat 12 — 18 h") and rise to the top. Rounds merge across neighbours' phones, last-seen wins.
- **Why it's novel:** The URCS home-based care programme is a human service, and Nextdoor needs the cloud. Here the signal is the absence of a check-in, not a request for help. It is not a needs board and not a shelter roster.
- **Resilience angle:** Built for paper first. Two phones reconcile by Bluetooth or QR, and nothing depends on a server.
- **Wow factor · Biggest risk:** The jury watches a grey flat turn red as the hours pass with no knock. · Privacy and consent, and opt-in uptake.
- **Self-score:** Innovation 4 / Resilience 4 / Practicality 5 / Design 4 / Completeness 4

### 6. Archiwum 48h — volunteer triage for wet heritage *(MOONSHOT)*
- **Track:** Our own resilience problem (cultural continuity), close to track 4.
- **User & moment of pain:** Volunteers at flooded parishes, libraries and family archives. Wet paper and textiles start to mould within days. Decisions in 2024 were made ad hoc by each director, and losses were still being tallied in 2025 ([NIMOZ CBU, Nov 2024](https://cennebezcenne.pl/wp-content/uploads/2024/11/CBU_78-81_251124.pdf); [wroclaw.pl](https://www.wroclaw.pl/dla-mieszkanca/powodz-w-kotlinie-klodzkiej-zniszczyla-setki-zabytkow-koszty-remontow-wyniosa-miliony-zlotych)).
- **Evidence:** As above. Professionals use the ICCROM-FAR assessment app ([EU CPKN](https://civil-protection-knowledge-network.europa.eu/media/assessing-damages-and-risks-heritage-post-emergencies-now-enabled-web-and-mobile-based-app)).
- **What we build in 24h:**
  1. A volunteer photographs an item and taps its material and wetness. A rules engine assigns an action: "freeze within 48 h" or "air-dry".
  2. A queue of every item, ordered by mould clock, with a printed label on each crate.
  3. Several volunteers' offline logs merge into one inventory, which the insurer or conservator receives.
- **Why it's novel:** ICCROM-FAR is for professionals and is not in Polish. There is no offline triage tool for lay volunteers.
- **Resilience angle:** Offline capture, photos compressed before transfer, and conflict-free merges on reconnect.
- **Wow factor · Biggest risk:** "We saved the parish birth registers of 1890" makes for an emotional pitch. · The jury may find it too far from the crisis-response theme.
- **Self-score:** Innovation 5 / Resilience 3 / Practicality 3 / Design 4 / Completeness 4

### 7. Bajka po Ciemku — offline calm-down and ID kit for children
- **Track:** 1, focused on human safety.
- **User & moment of pain:** Parents of children aged 3–10 during a blackout or evacuation. Explaining what is happening in simple words reduces fear ([Sesame Workshop](https://sesameworkshop.org/topics/emergencies/)). The Polish guide asks for paper ID tags for children, and reunification is often done on paper ([CDC](https://www.cdc.gov/children-and-school-preparedness/before-during-after/reunification.html)).
- **Evidence:** As above. The closest app is UCLA's Help Kids Cope, which is for parents, English-only, and gives scripts only.
- **What we build in 24h:**
  1. A night mode on a black screen using very little power. A narrated story explains "why the lights are off" and suggests torch games.
  2. A wristband QR holds the child's details and the guardian's signed contact. A rescuer can scan it offline.
  3. The parent gets a script of what to say, by child's age.
- **Why it's novel:** It combines calming the child and identifying the child in one offline kit.
- **Resilience angle:** About 5 MB, preloaded, uses a dark OLED screen, and needs no network.
- **Wow factor · Biggest risk:** Emotional. · The thinnest technically; it is weak on sync and coordination, which costs points.
- **Self-score:** Innovation 3 / Resilience 3 / Practicality 3 / Design 5 / Completeness 3

---

## Discarded ideas and why
- **Building skills and equipment registry**, along the lines of Seattle's SNAP form: drifts into an aid or needs board.
- **Flashlight Morse messenger:** a gimmick with too little bandwidth; Fala does the same job better.
- **LLM rumour-detection chatbot:** a cliché, and needs the cloud.
- **Generic mesh chat built on Briar or Bridgefy:** a cliché, and Bridgefy has known forgery attacks ([USENIX'22](https://www.usenix.org/conference/usenixsecurity22/presentation/albrecht)).
- **Family reunification registry for adults:** too close to shelter check-in rosters.
- **Drone or LoRa hardware:** the hardware would only be simulated, which is a cliché, and the risk is high.
