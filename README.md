# Waterly

Waterly helps a fleet dispatcher pick a road during a flood, when the river is rising and the internet is down. It's an SDK for navigation, TMS and fleet-telematics platforms. It forecasts the flood on the device and routes each vehicle around the water it would meet by the time it gets there.

We built it in 24 hours at BHL Hackathon 2026 as team Startup Tesla (Software track, "Cyfrowa Tarcza").

**Try it:** [gluchy1.github.io/bhl-hackathon-2026](https://gluchy1.github.io/bhl-hackathon-2026/). Open it once, then switch your phone to airplane mode and it keeps working.

![Nysa, September 2024: the shortest route crosses the forecast flood, Waterly's detour goes around it to the east](submission/deck/app-nysa-p1.png)

*Nysa, September 2024, car profile. The dotted grey line is the shortest route and the red crosses are road segments a car can't get through. The solid black line is Waterly's detour. This is a demo scenario, not a backtest result.*

## The problem

In the September 2024 flood, courier, logistics and service fleets still had to get vehicles through Lower Silesia and Opole. The tools they had didn't help much. Satellite flood maps show where the water already is, not where it will be in six hours, and they only arrive some time after the satellite pass. The static ISOK hazard maps close far more roads than actually go under. And mobile coverage tends to drop in exactly the places where crews need to re-route.

Waterly works the other way round: the forecast and the routing run on the phone or laptop, from data downloaded before the flood, so there's still an answer when the network is gone.

## How it works

Each area ships as one file, a `RegionPack` under 5 MB. It holds terrain from Copernicus DEM, the ISOK flood-hazard zones and the OSM road network. Give the engine a river gauge reading and it:

1. forecasts the river level for the next 24 hours as a range (P10/P50/P90);
2. turns that into a flood depth map, where a cell floods only if water can actually reach it from the river;
3. checks every road segment at the moment the vehicle would get there, against how deep that vehicle can drive (car 0.15 m, van 0.30 m, truck 0.45 m), and marks it blocked, caution or clear.

When there's no dry way through, it returns `NO_SAFE_ROUTE` instead of a route through water. When the gauge data is stale, missing or out of range, it returns `UNCERTAIN` instead of guessing.

Everything runs in the browser. After the first visit the app needs no network at all, even after a hard reload: no tile servers and no background requests.

## Tech stack

- **Engine (reference):** Python 3.14 with numpy. The pack pipeline also uses rasterio and scipy, but only at build time. uv manages the packages, and pytest and ty handle tests and type checks.
- **SDK and app:** TypeScript and React 19 on Vite+ (Vite, Vitest), with Tailwind CSS. The map is drawn on a plain canvas, so there's no tile server.
- **Offline:** a PWA with a Service Worker (vite-plugin-pwa) plus IndexedDB for the region packs.
- **Data:** Copernicus DEM, ISOK flood-hazard zones, OpenStreetMap roads (via Overpass), IMGW-PIB river gauges, and Copernicus EMS EMSR756 as ground truth for the backtest. Sources and licences are in the [data ledger](submission/data-ledger.md).
- **Tooling:** mise pins every tool version and runs every task. Ruff, lefthook and GitHub Actions run CI and the release builds.

## Does it work?

We checked it against the real September 2024 flood (Copernicus EMS activation EMSR756). The backtest was written and committed before we ran it: calibrate on Nysa and score on Krapkowice, then the other way round. Out of sample, inside the area EMS mapped:

- **0 of 120** test trips were routed through observed water. Plain shortest-path A\* sent 39 through, and routing around the static ISOK zones sent 1.
- With only the data available at 05:01 UTC, the engine flagged **39 of 40** flooded road segments. A simple gauge-threshold rule flagged none.
- It cut trips off needlessly 62 times out of 120, against 75 for the static ISOK zones.

It also gets things wrong, and we'd rather say so up front:

- The flood map itself is weak: cell CSI 0.021, against 0.241 for ISOK.
- It's too cautious: 14.6% of the scored road network (by length) got closed even though it stayed dry.
- It missed one flooded segment (`krapkowice-2024` #419), most likely local drainage outside the ISOK zones.
- All of this comes from one flood event in two basins. Testing on a third, unseen basin comes after the hackathon.

Region packs are 0.81 to 2.32 MB. In the browser, offline, one update (flood map plus both routes) takes about 10 ms on a laptop. The TypeScript SDK gives the same results as the Python reference engine on all 20 test cases.

Full numbers, the method and the limits are in [solution/docs/data.md](solution/docs/data.md). Every data source and its licence is in the [data ledger](submission/data-ledger.md).

## Running it locally

You need [mise](https://mise.jdx.dev/getting-started.html), with shell activation or shims on your `PATH` so the Git hooks can find `git-lfs`. Then, from the repo root:

```sh
mise trust --all && mise install && mise exec -- git lfs install && mise exec -- git lfs pull && mise run hooks && mise run doctor
```

Start the map:

```sh
cd solution
mise run dev
```

To try the offline mode, run `mise run preview` instead, load the page once, turn the network off in DevTools and reload. [solution/README.md](solution/README.md) covers the rest: the backtest, the tests and rebuilding the packs.

## What's in the repo

| Path | What's there |
|---|---|
| [`solution/`](solution/README.md) | The product: Python reference engine, TypeScript SDK, the offline map app and the `RegionPack` pipeline |
| [`submission/`](submission/) | Pitch deck, demo video, submission form and data ledger |
| [`prep/`](prep/) | Our notes from the weekend: event rules, the challenge, ideas we dropped, methods and the plan |
| [`examples/`](examples/) | Early prototypes from before we settled on the idea; frozen and not part of the product |
| [`scripts/`](scripts/) | Repo maintenance: environment check, doc and link checks, commit message check |

## Team

[Michał Słonowski](https://github.com/gluchy1), [Jakub Polak](https://github.com/JakupBee), [Mateusz Drabik](https://github.com/dondoggo).

## Working on the repo

Branch off `main` as `<type>/<topic>`, run `mise run fmt && mise run check` before opening a PR, and use a Conventional Commit title. We squash-merge once CI is green. Releases are built from SemVer tags. [CONTRIBUTING.md](CONTRIBUTING.md) has the details, and [AGENTS.md](AGENTS.md) is the entry point for coding agents.
