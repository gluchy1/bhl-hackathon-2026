# Product Brief

## Goals

- Define the target user, input, and core decision/output once the hackathon challenge is selected.

## Invariants

| Priority | Invariant | Verification |
|---|---|---|
| P0 | End-to-end demo path works reliably on local laptops without manual patching | Offline tests + smoke run |

## Approved claims

| Claim | Source / Command | Verified date |
|---|---|---|
| Poland has `888` general hospitals (`159,900` beds) + `231` day hospitals (as of 31.12.2024) | GUS via [BazyB2B](https://www.bazyb2b.pl/baza-szpitali) | 2026-12-05 |
| Avg Polish hospital uses `500–1,000 MWh/yr` (large up to `3,000 MWh/yr`); electricity reaches ~`7%` of hospital budget | [RodoDlaPacjenta](https://rododlapacjenta.pl/odnawialne-zrodla-energii-w-sluzbie-zdrowia-jak-szpitale-moga-zredukowac-koszty-energii), [UN GCNP](https://ungc.org.pl/wp-content/uploads/2023/05/Raport_UN_GCNP_Zielone_szpitale.pdf), [Money.pl](https://www.money.pl/gospodarka/maksymalna-cena-pradu-nie-uratuje-czesci-szpitali-sa-skazane-na-gest-sprzedawcow-energii-6822199579495232a.html) | 2026-12-05 |
| Poland KSC/NIS2 amendment sets `2027-04-03` deadline for hospital SZBI & BCP compliance, with personal director liability | [data-sources.md](data-sources.md#domain--regulatory-evidence) | 2026-12-05 |
| Program OLiOC allocates `16.7 mld zł` (2025) + `17.2 mld zł` (2026) = `33.9 mld zł` (`>= 0.3%` PKB/yr) | [Gov.pl KGPSP](https://www.gov.pl/web/kgpsp/rzad-przyjal-program-ochrony-ludnosci-i-obrony-cywilnej-na-lata-2025-2026) | 2026-12-05 |
| Iberian Blackout (2025-04-28): ~`167` excess deaths in Spain in 2 days (preprint); peer-reviewed finding of no large-scale contingency plan | [Medica Tradefair](https://www.medica-tradefair.com/en/media-news/spheres-of-medica-magazine/medtech-devices/power-security-hospitals) | 2026-12-05 |
| Value-of-Lost-Load hospital hierarchy reduces Energy Not Supplied by `55–63%` while keeping critical loads `> 95%` (*Scientific Reports*, Jan 2026) | [NexCap Energy](https://nexcapenergy.com/hospital-microgrid-battery-storage-diesel-generators) | 2026-12-05 |
| NIK 2024 flood audit: identical RCB alerts across `11` voivodeships, LSOP shutdowns, >`100` flood fraud/fake-RCB incidents | [NIK](https://www.nik.gov.pl/aktualnosci/zarzadzanie-kryzysowe-w-czasie-powodzi-do-poprawy.html), [Interia](https://wydarzenia.interia.pl/kraj/news-ponad-100-incydentow-wazne-ostrzezenie-dla-powodzian,nId,7820847) | 2026-12-05 |
| Offline-first frameworks lack semantic/context-aware conflict reconciliation; emergency P2P broadcasts require extreme payload compactness | [MDPI 2026](https://www.mdpi.com/1999-5903/18/4/180), [IETF OEPB 2026](https://datatracker.ietf.org/doc/draft-sharma-oepb/00) | 2026-12-05 |
| Kogito Ventures invests `0.5–2M PLN` (up to `4M PLN` follow-on) in early-stage B2B SaaS / Enterprise / Industry 4.0 | [Startup Poland](https://startuppoland.org/fundusz/kogito-ventures) | 2026-12-05 |

## Decisions

| Date | Decision | Rationale / Dropped alternative |
|---|---|---|
