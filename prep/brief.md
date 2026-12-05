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
| Poland KSC/NIS2 amendment sets `2027-04-03` implementation deadline for key/important entities (incl. healthcare) on cybersecurity obligations (SZBI, incident reporting); manager fines (capped at `100%–300%` pay) apply from ~`2028-04` | [gov.pl Cyfryzacja](https://www.gov.pl/web/cyfryzacja/nowelizacja-ustawy-o-krajowym-systemie-cyberbezpieczenstwa-ksc---obowiazki-podmiotow-kluczowych-i-waznych), [Lege Artis](https://czasopismo.legeartis.org/2026/04/odpowiedzialnosc-kierownika-podmiotu-kluczowego-waznego-nis2-ustawa-krajowym-systemie-cyberbezpieczenstwa/) | 2026-12-05 |
| Program OLiOC allocates `16.7 mld zł` (2025) + `17.2 mld zł` (2026) = `33.9 mld zł` (`>= 0.3%` PKB/yr) | [Gov.pl KGPSP](https://www.gov.pl/web/kgpsp/rzad-przyjal-program-ochrony-ludnosci-i-obrony-cywilnej-na-lata-2025-2026) | 2026-12-05 |
| Iberian Blackout (2025-04-28): peer-reviewed finding of no large-scale hospital contingency plan (excess-death figure removed: 95% CI includes 0) | [Medica Tradefair](https://www.medica-tradefair.com/en/media-news/spheres-of-medica-magazine/medtech-devices/power-security-hospitals), [Eurosurveillance](https://www.eurosurveillance.org/content/10.2807/1560-7917.ES.2025.30.26.2500405) | 2026-12-05 |
| NIK 2024 flood audit (`D/25/507`): identical RCB alerts across `11` voivodeships (11–15.09.2024), premature LSOP shutdowns, Stronie Śląskie breach not forwarded to RCB | [NIK](https://www.nik.gov.pl/aktualnosci/zarzadzanie-kryzysowe-w-czasie-powodzi-do-poprawy.html) | 2026-12-05 |
| MSWiA / CBZC 2024 flood fraud & disinfo: `117` fake fundraisers + `34` disinformation accounts | [TVN24](https://tvn24.pl/polska/nie-dajmy-sie-oszukac-apel-sluzb-st8102309) | 2026-12-05 |
| NIK hospital power audit (`P/25/057`): `15` hospitals all had generators (`13` with UPS), `8` lacked written equipment operating instructions, `7` had generator capacity above total demand | [NIK](https://www.nik.gov.pl/plik/id,31798,vp,35005.pdf), [Bankier](https://www.bankier.pl/wiadomosc/Szpitale-maja-agregaty-ale-czy-maja-procedury-NIK-wytyka-bledy-9104642.html) | 2026-12-05 |
| USK Wrocław (2026-03): flooded transformer kept hospital on emergency power + `3` RARS reserve generators for ~`2` weeks | [RMF24](https://www.rmf24.pl/regiony/wroclaw/news-wroclawski-szpital-dwa-tygodnie-po-awarii-wraca-normalne-zas,nId,8072545) | 2026-12-05 |
| Mastercard Europe offline card rollout: bank-set caps up to `€200`/tx (new cards from Feb 2027, terminals from May 2027) | [The Paypers](https://thepaypers.com/payments/news/mastercard-expands-offline-payments-across-europe) | 2026-12-05 |
| Offline-first frameworks lack semantic/context-aware conflict reconciliation; emergency P2P broadcasts require extreme payload compactness | [MDPI 2026](https://www.mdpi.com/1999-5903/18/4/180), [IETF OEPB 2026](https://datatracker.ietf.org/doc/draft-sharma-oepb/00) | 2026-12-05 |
| Polish CER act (Dz.U. 2026 poz. 815) transposes Directive 2022/2557: critical entities incl. healthcare do a risk assessment within `9` months of listing, measures within `3` months, audit every `3` years; fines `15,000–150,000 zł` | [Dziennik Ustaw PDF](https://dziennikustaw.gov.pl/D2026000081501.pdf) (art. 6zt, 6zz, 6zzr) | 2026-12-05 |
| Kogito Ventures invests `0.5–2M PLN` (up to `4M PLN` follow-on) in early-stage B2B SaaS / Enterprise / Industry 4.0 | [Startup Poland](https://startuppoland.org/fundusz/kogito-ventures) | 2026-12-05 |

## Decisions

| Date | Decision | Rationale / Dropped alternative |
|---|---|---|
