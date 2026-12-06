# Data Ledger

Update this table in the same PR whenever `solution/` starts using an external dataset, API, or hosted model (`examples/` stay out of it).

| Dataset / API / Model & version | Category | Source URL | Licence & attribution | Used for | Why the solution needs it |
|---|---|---|---|---|---|
| Copernicus DEM GLO-30 (2021 release, COG) | Dataset (raster DSM) | `https://copernicus-dem-30m.s3.amazonaws.com/` (AWS Open Data) | © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the EU and ESA; free with attribution | REM + spill level, slope in every RegionPack | Terrain decides where a given water stage spreads |
| Copernicus GFM (Sentinel-1 ensemble flood extent, exclusion mask, reference water mask; scenes 2024-09-15 05:0x UTC) | Dataset (STAC/COG) | `https://stac.eodc.eu/api/v1/collections/GFM`, `https://data.eodc.eu/` | Copernicus Emergency Management Service, free and open (Copernicus data policy) | Permanent-water seeds, SAR-blind mask, flagged "+GFM" ablation | Drainage network and an optional observation layer |
| Copernicus EMS EMSR756 AOI03 DEL product v1 | Dataset (vector) | `https://rapidmapping.emergency.copernicus.eu/backend/EMSR756/AOI03/DEL_PRODUCT/EMSR756_AOI03_DEL_PRODUCT_v1.zip` | © European Union, Copernicus Emergency Management Service | Ground truth for calibration and backtest; "Satelita EMSR756" layer | The only near-peak delineation for Nysa/Krapkowice |
| ISOK MZP/MRP hazard zones (INSPIRE WFS 1.1.0) | API (WFS) | `https://wody.isok.gov.pl/wss/INSPIRE/INSPIRE_NZ_HY_MZPMRP_WFS` | Państwowe Gospodarstwo Wodne Wody Polskie, CC BY 4.0 | Q10/Q1/Q0.2/breach priors and B1 baseline | Official hazard prior; strong honest baseline |
| IMGW-PIB hydro daily archive 2024 and live hydro API | Dataset + API | `https://danepubliczne.imgw.pl/` | IMGW-PIB public data, attribution "Źródłem pochodzenia danych jest IMGW-PIB" | Gauge stage, trend, warning/alarm thresholds; optional live refresh in the PWA | Drives the stage forecast |
| OpenStreetMap (Overpass API extract, 2026-12-05) | Dataset (vector) | `https://overpass-api.de/api/interpreter` | ODbL 1.0, © OpenStreetMap contributors | Road graph, bridges, rivers, dykes, POIs in RegionPacks | Routing network and offline basemap |
| EGMS mirror probe (Cloud-Native Parquet, source.coop) | Dataset (probe only) | `https://data.source.coop/youssef-harby/egms-copernicus/` | Copernicus Land Monitoring Service, free with attribution | Coverage probe only (no Polish data found) | Optional subsidence feature; recorded as unavailable |
