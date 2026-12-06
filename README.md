<a id="readme-top"></a>

[![Contributors][contributors-shield]][contributors-url]
[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]

<br />
<div align="center">
  <a href="https://github.com/gluchy1/bhl-hackathon-2026">
    <img src="submission/deck/waterly-logo.png" alt="Waterly" width="320">
  </a>

  <h3 align="center">Waterly</h3>

  <p align="center">
    Flood-aware routing for fleets that keeps working when the network doesn't.
    <br />
    <a href="solution/README.md"><strong>Explore the code »</strong></a>
    <br />
    <br />
    <a href="https://gluchy1.github.io/bhl-hackathon-2026/">Live demo</a>
    &middot;
    <a href="submission/deck/deck.pdf">Pitch deck (PDF)</a>
    &middot;
    <a href="solution/docs/data.md">Backtest results</a>
    &middot;
    <a href="https://github.com/gluchy1/bhl-hackathon-2026/issues">Report a bug</a>
  </p>
</div>

<details>
  <summary>Table of contents</summary>
  <ol>
    <li>
      <a href="#about-the-project">About the project</a>
      <ul>
        <li><a href="#the-problem">The problem</a></li>
        <li><a href="#how-it-works">How it works</a></li>
        <li><a href="#built-with">Built with</a></li>
      </ul>
    </li>
    <li><a href="#does-it-work">Does it work?</a></li>
    <li>
      <a href="#getting-started">Getting started</a>
      <ul>
        <li><a href="#prerequisites">Prerequisites</a></li>
        <li><a href="#installation">Installation</a></li>
      </ul>
    </li>
    <li><a href="#usage">Usage</a></li>
    <li><a href="#roadmap">Roadmap</a></li>
    <li><a href="#contributing">Contributing</a></li>
    <li><a href="#license">License</a></li>
    <li><a href="#contact">Contact</a></li>
    <li><a href="#acknowledgments">Acknowledgments</a></li>
  </ol>
</details>

## About the project

[![Nysa, September 2024: the shortest route crosses the forecast flood, Waterly's detour goes around it to the east](submission/deck/app-nysa-p1.png)](https://gluchy1.github.io/bhl-hackathon-2026/)

*Nysa, September 2024, car profile. The dotted grey line is the shortest route and the red crosses are road segments a car can't get through. The solid black line is Waterly's detour. This is a demo scenario, not a backtest result.*

Waterly helps a fleet dispatcher pick a road during a flood, when the river is rising and the internet is down. It's an SDK for navigation, TMS and fleet-telematics platforms. It forecasts the flood on the device and routes each vehicle around the water it would meet by the time it gets there.

We built it in 24 hours at BHL Hackathon 2026 as team Startup Tesla (Software track, "Cyfrowa Tarcza").

**Try it:** open [the live demo](https://gluchy1.github.io/bhl-hackathon-2026/) once, then switch your phone to airplane mode. It keeps working.

### The problem

In the September 2024 flood, courier, logistics and service fleets still had to get vehicles through Lower Silesia and Opole. The tools they had didn't help much. Satellite flood maps show where the water already is, not where it will be in six hours, and they only arrive some time after the satellite pass. The static ISOK hazard maps close far more roads than actually go under. And mobile coverage tends to drop in exactly the places where crews need to re-route.

Waterly works the other way round: the forecast and the routing run on the phone or laptop, from data downloaded before the flood, so there's still an answer when the network is gone.

### How it works

Each area ships as one file, a `RegionPack` under 5 MB. It holds terrain from Copernicus DEM, the ISOK flood-hazard zones and the OSM road network. Give the engine a river gauge reading and it:

1. forecasts the river level for the next 24 hours as a range (P10/P50/P90);
2. turns that into a flood depth map, where a cell floods only if water can actually reach it from the river;
3. checks every road segment at the moment the vehicle would get there, against how deep that vehicle can drive (car 0.15 m, van 0.30 m, truck 0.45 m), and marks it blocked, caution or clear.

When there's no dry way through, it returns `NO_SAFE_ROUTE` instead of a route through water. When the gauge data is stale, missing or out of range, it returns `UNCERTAIN` instead of guessing.

Everything runs in the browser. After the first visit the app needs no network at all, even after a hard reload: no tile servers and no background requests.

### Built with

[![Python][Python-shield]][Python-url]
[![NumPy][NumPy-shield]][NumPy-url]
[![TypeScript][TypeScript-shield]][TypeScript-url]
[![React][React-shield]][React-url]
[![Vite][Vite-shield]][Vite-url]
[![Tailwind CSS][Tailwind-shield]][Tailwind-url]
[![PWA][PWA-shield]][PWA-url]

- **Engine (reference):** Python 3.14 with numpy. The pack pipeline also uses rasterio and scipy, but only at build time. uv manages the packages, and pytest and ty handle tests and type checks.
- **SDK and app:** TypeScript and React 19 on Vite+ (Vite, Vitest), with Tailwind CSS. The map is drawn on a plain canvas, so there's no tile server.
- **Offline:** a PWA with a Service Worker (vite-plugin-pwa) plus IndexedDB for the region packs.
- **Data:** Copernicus DEM, ISOK flood-hazard zones, OpenStreetMap roads (via Overpass), IMGW-PIB river gauges, and Copernicus EMS EMSR756 as ground truth for the backtest. Sources and licences are in the [data ledger](submission/data-ledger.md).
- **Tooling:** mise pins every tool version and runs every task. Ruff, lefthook and GitHub Actions run CI and the release builds.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Does it work?

We checked it against the real September 2024 flood (Copernicus EMS activation EMSR756). The backtest was written and committed before we ran it: calibrate on Nysa and score on Krapkowice, then the other way round. Out of sample, inside the area EMS mapped:

| | Waterly | Shortest-path A\* | Static ISOK zones |
|---|---|---|---|
| Test trips routed through observed water (of 120) | **0** | 39 | 1 |
| Trips cut off needlessly (of 120) | **62** | – | 75 |

With only the data available at 05:01 UTC, the engine flagged **39 of 40** flooded road segments. A simple gauge-threshold rule flagged none.

It also gets things wrong, and we'd rather say so up front:

- The flood map itself is weak: cell CSI 0.021, against 0.241 for ISOK.
- It's too cautious: 14.6% of the scored road network (by length) got closed even though it stayed dry.
- It missed one flooded segment (`krapkowice-2024` #419), most likely local drainage outside the ISOK zones.
- All of this comes from one flood event in two basins. Testing on a third, unseen basin comes after the hackathon.

Region packs are 0.81 to 2.32 MB. In the browser, offline, one update (flood map plus both routes) takes about 10 ms on a laptop. The TypeScript SDK gives the same results as the Python reference engine on all 20 test cases.

Full numbers, the method and the limits are in [solution/docs/data.md](solution/docs/data.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Getting started

You don't need to install anything to see it: the [live demo](https://gluchy1.github.io/bhl-hackathon-2026/) is the same app. To run it yourself:

### Prerequisites

- [mise](https://mise.jdx.dev/getting-started.html), with shell activation or shims on your `PATH` so the Git hooks can find `git-lfs`. mise installs the rest (Python, uv, Node, pnpm, Vite+, Git LFS) at the pinned versions.

### Installation

1. Clone the repo.
   ```sh
   git clone https://github.com/gluchy1/bhl-hackathon-2026.git
   cd bhl-hackathon-2026
   ```
2. Install the tools, pull the region packs from Git LFS and check that everything is in place.
   ```sh
   mise trust --all && mise install && mise exec -- git lfs install && mise exec -- git lfs pull && mise run hooks && mise run doctor
   ```
3. Start the map.
   ```sh
   cd solution
   mise run dev
   ```

No API keys are needed.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Usage

From `solution/`:

```sh
mise run dev           # map app on http://localhost:5173
mise run preview       # production build with the Service Worker, for the offline test
mise run backtest      # rerun the pre-registered backtest (offline, deterministic)
mise run test          # Python + TypeScript tests, including the Python/TS parity check
```

To see the offline mode, run `mise run preview`, load the page once, turn the network off in DevTools and reload. In the app, pick a region and a vehicle, move the horizon slider and watch the route get recalculated. Warszawa Powiśle shows the same engine on an area with no flood history.

[solution/README.md](solution/README.md) covers the rest, including rebuilding the packs. The repo is laid out like this:

| Path | What's there |
|---|---|
| [`solution/`](solution/README.md) | The product: Python reference engine, TypeScript SDK, the offline map app and the `RegionPack` pipeline |
| [`submission/`](submission/) | Pitch deck, demo video, submission form and data ledger |
| [`prep/`](prep/) | Our notes from the weekend: event rules, the challenge, ideas we dropped, methods and the plan |
| [`examples/`](examples/) | Early prototypes from before we settled on the idea; frozen and not part of the product |
| [`scripts/`](scripts/) | Repo maintenance: environment check, doc and link checks, commit message check |

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Roadmap

- [x] Flood forecast and vehicle-aware A\* running offline in the browser
- [x] Three region packs: Nysa 2024, Krapkowice 2024, Warszawa Powiśle
- [x] Pre-registered backtest on the September 2024 flood
- [x] TypeScript SDK checked against the Python reference engine
- [ ] Blind test on a third flood basin
- [ ] Hourly gauge feeds and more flood events for calibration
- [ ] Lidar terrain model for towns
- [ ] Native mobile SDK

See the [open issues](https://github.com/gluchy1/bhl-hackathon-2026/issues) for known problems.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Contributing

Branch off `main` as `<type>/<topic>`, run `mise run fmt && mise run check` before opening a PR, and use a Conventional Commit title. We squash-merge once CI is green. Releases are built from SemVer tags. [CONTRIBUTING.md](CONTRIBUTING.md) has the details, and [AGENTS.md](AGENTS.md) is the entry point for coding agents.

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## License

We haven't picked a licence yet. Until there is one, ask us before reusing the code. The data has its own licences, listed in the [data ledger](submission/data-ledger.md).

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Contact

Team Startup Tesla:

- Michał Słonowski, [@gluchy1](https://github.com/gluchy1)
- Jakub Polak, [@JakupBee](https://github.com/JakupBee)
- Mateusz Drabik, [@dondoggo](https://github.com/dondoggo)

Project link: [github.com/gluchy1/bhl-hackathon-2026](https://github.com/gluchy1/bhl-hackathon-2026)

<p align="right">(<a href="#readme-top">back to top</a>)</p>

## Acknowledgments

- [Copernicus](https://www.copernicus.eu/) for the DEM terrain model and the EMS EMSR756 flood maps
- [ISOK](https://wody.isok.gov.pl/) (Państwowe Gospodarstwo Wodne Wody Polskie) for the flood-hazard zones
- [IMGW-PIB](https://danepubliczne.imgw.pl/) for the river gauge data
- [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) for the road network
- [BEST Hacking League](https://besthackingleague.pl/) for the weekend
- [Best-README-Template](https://github.com/othneildrew/Best-README-Template) for the layout of this file

<p align="right">(<a href="#readme-top">back to top</a>)</p>

<!-- MARKDOWN LINKS & IMAGES -->
[contributors-shield]: https://img.shields.io/github/contributors/gluchy1/bhl-hackathon-2026.svg?style=for-the-badge
[contributors-url]: https://github.com/gluchy1/bhl-hackathon-2026/graphs/contributors
[forks-shield]: https://img.shields.io/github/forks/gluchy1/bhl-hackathon-2026.svg?style=for-the-badge
[forks-url]: https://github.com/gluchy1/bhl-hackathon-2026/network/members
[stars-shield]: https://img.shields.io/github/stars/gluchy1/bhl-hackathon-2026.svg?style=for-the-badge
[stars-url]: https://github.com/gluchy1/bhl-hackathon-2026/stargazers
[issues-shield]: https://img.shields.io/github/issues/gluchy1/bhl-hackathon-2026.svg?style=for-the-badge
[issues-url]: https://github.com/gluchy1/bhl-hackathon-2026/issues
[Python-shield]: https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white
[Python-url]: https://www.python.org/
[NumPy-shield]: https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white
[NumPy-url]: https://numpy.org/
[TypeScript-shield]: https://img.shields.io/badge/TypeScript-3178C6?style=for-the-badge&logo=typescript&logoColor=white
[TypeScript-url]: https://www.typescriptlang.org/
[React-shield]: https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB
[React-url]: https://react.dev/
[Vite-shield]: https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white
[Vite-url]: https://vite.dev/
[Tailwind-shield]: https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white
[Tailwind-url]: https://tailwindcss.com/
[PWA-shield]: https://img.shields.io/badge/PWA-5A0FC8?style=for-the-badge&logo=pwa&logoColor=white
[PWA-url]: https://web.dev/explore/progressive-web-apps
