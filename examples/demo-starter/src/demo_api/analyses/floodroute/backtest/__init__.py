"""Backtest: flood-aware road passability vs the September 2024 flood (EMSR756 AOI03, Nysa + Krapkowice).

Run: `uv run --locked python -m demo_api.analyses.floodroute.backtest` (after `... floodroute.fetch`).
Without the prepared data in `data/floodroute/` it prints the fetch command and exits 0.

REAL DATA, one snapshot. Truth = Copernicus EMS observed flood extent from Sentinel-1 at
2024-09-15 05:01 UTC. Unit = OSM road segment between junctions (today's OSM, not the 2024 graph).
A segment is "flooded" if any point every 5 m along it falls in the extent (10 m raster).

Methods (each closes segments; "risky" and "flooded" both close; nothing is ever labelled safe):
- naive: normal routing, everything open.
- static ISOK: any segment in the Q1 % or Q0.2 % hazard zone is closed, whatever the river does.
- gauge as-of-T: IMGW level of the nearest main-river gauge activates ISOK zones
  (< warning none; warning..alarm Q10 %; alarm..alarm+100 cm +Q1 %; above +Q0.2 %). Only the daily
  archive exists for 2024, so the last value known at 05:01 on 15 Sep is the 14 Sep daily mean.
- gauge same-day: the 15 Sep daily mean. LEAKY (includes hours after the image); an optimistic
  stand-in for a live 10-minute reading.
- observed extent: close exactly the satellite extent (the "flood-extent map" upper bound; in
  2024 this product was delivered ~19 h after the image).
Lead time ("hours until flooded") cannot be validated: one satellite snapshot, daily gauges.

Pre-registered Go/No-Go (written before the first run, same commit), on the gauge as-of-T method
pooled over both AOIs:
- G1 safety: false-passable segments <= static ISOK and <= 50 % of naive.
- G2 over-closure: closed-but-dry length <= 10 % of the network length.
- G3 routing: OD routes through flooded segments <= 50 % of naive, and needless cut-offs
  (unreachable although the observed-extent graph connects the pair) <= 10 % of pairs.
- G4 value beyond a static map: closed-but-dry length <= 75 % of static ISOK at G1-level safety.
Go = all four. If only the leaky same-day variant passes, that is reported but is not a go.
"""

import argparse
import json
import random
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from demo_api.analyses.floodroute.fetch import AOIS, prepared_path
from demo_api.analyses.floodroute.model import (
    Closer,
    Gauge,
    PreparedEdge,
    SegmentScore,
    bridges_open,
    build_graph,
    gauge_candidate,
    naive,
    observed_extent,
    score_segments,
    shortest,
    static_isok,
    static_isok_breach,
)

# Warning / alarm levels as published by the IMGW hydro API on 2026-12-05 (may differ from 2024).
GAUGES = {"NYSA": Gauge("Nysa", 380, 450), "KRAPKOWICE": Gauge("Krapkowice", 340, 450)}
AS_OF = "2024-09-14"
SAME_DAY = "2024-09-15"
PAIRS_PER_AOI = 40
RESPONDERS = {"hospital", "clinic", "fire_station", "police", "townhall"}
METHODS = (
    "naive",
    "static ISOK",
    "static ISOK+breach",
    "gauge as-of-T",
    "gauge same-day",
    "observed extent",
    "static ISOK, bridges open",
    "gauge same-day, bridges open",
)


def closers(daily: dict[str, int], gauge: Gauge) -> dict[str, Closer]:
    return {
        "naive": naive(),
        "static ISOK": static_isok(),
        "static ISOK+breach": static_isok_breach(),
        "gauge as-of-T": gauge_candidate(daily.get(AS_OF), gauge),
        "gauge same-day": gauge_candidate(daily.get(SAME_DAY), gauge),
        "observed extent": observed_extent(),
        "static ISOK, bridges open": bridges_open(static_isok()),
        "gauge same-day, bridges open": bridges_open(gauge_candidate(daily.get(SAME_DAY), gauge)),
    }


@dataclass
class RouteScore:
    pairs: int = 0
    wet: int = 0
    unreachable: int = 0
    needless_cut: int = 0
    detours: list[float] | None = None


def od_pairs(pois: Sequence[dict], seed: int) -> list[tuple[int, int]]:
    """Responder (hospital/fire/police/town hall) → shelter (school) pairs, seeded sample."""
    origins = sorted({p["node"] for p in pois if p["kind"] in RESPONDERS})
    shelters = sorted({p["node"] for p in pois if p["kind"] == "school"})
    pairs = [(o, d) for o in origins for d in shelters if o != d]
    rng = random.Random(seed)
    return sorted(rng.sample(pairs, min(PAIRS_PER_AOI, len(pairs))))


def score_routes(
    edges: Sequence[PreparedEdge], close: dict[str, Closer], pairs: Sequence[tuple[int, int]]
) -> dict[str, RouteScore]:
    graphs = {name: build_graph(edges, c) for name, c in close.items()}
    out = {name: RouteScore(detours=[]) for name in close}
    for o, d in pairs:
        base = shortest(graphs["naive"], o, d)
        if base is None:  # not connected even on the full graph: skip the pair
            continue
        truth_ok = shortest(graphs["observed extent"], o, d) is not None
        for name, graph in graphs.items():
            score = out[name]
            score.pairs += 1
            route = shortest(graph, o, d)
            if route is None:
                score.unreachable += 1
                score.needless_cut += truth_ok
                continue
            score.wet += route.flooded_m > 0
            assert score.detours is not None
            score.detours.append(route.length_m / base.length_m - 1 if base.length_m else 0.0)
    return out


def _add(a: SegmentScore, b: SegmentScore) -> SegmentScore:
    return SegmentScore(
        *(x + y for x, y in zip(a.__dict__.values(), b.__dict__.values(), strict=True))
    )


def run(data_dir: Path | None = None) -> dict | None:
    loaded = {}
    for aoi in AOIS:
        path = prepared_path(aoi) if data_dir is None else data_dir / prepared_path(aoi).name
        if not path.exists():
            return None
        loaded[aoi] = json.loads(path.read_text())
    seg: dict[str, SegmentScore] = {}
    routes: dict[str, RouteScore] = {m: RouteScore(detours=[]) for m in METHODS}
    per_aoi = {}
    for i, (aoi, d) in enumerate(loaded.items()):
        edges = [PreparedEdge(*e) for e in d["edges"]]
        gauge = GAUGES[d["gauge"]["station"]]
        close = closers(d["gauge"]["daily_cm"], gauge)
        scores = {m: score_segments(edges, close[m]) for m in METHODS}
        per_aoi[aoi] = {"daily": d["gauge"]["daily_cm"], "gauge": gauge, "scores": scores}
        for m in METHODS:
            seg[m] = scores[m] if m not in seg else _add(seg[m], scores[m])
        for m, r in score_routes(edges, close, od_pairs(d["pois"], seed=2024 + i)).items():
            acc = routes[m]
            acc.pairs += r.pairs
            acc.wet += r.wet
            acc.unreachable += r.unreachable
            acc.needless_cut += r.needless_cut
            assert acc.detours is not None and r.detours is not None
            acc.detours += r.detours
    return {"segments": seg, "routes": routes, "per_aoi": per_aoi}


def gate(result: dict, method: str = "gauge as-of-T") -> dict[str, bool]:
    s, r = result["segments"], result["routes"]
    c, base, naive_s = s[method], s["static ISOK"], s["naive"]
    g1 = (
        c.false_passable <= base.false_passable and c.false_passable <= 0.5 * naive_s.false_passable
    )
    return {
        "G1 safety": g1,
        "G2 over-closure <= 10%": c.over_closure <= 0.10,
        "G3 routing": r[method].wet <= 0.5 * r["naive"].wet
        and r[method].needless_cut <= 0.10 * r[method].pairs,
        "G4 beyond static map": g1 and c.over_closed_km <= 0.75 * base.over_closed_km,
    }


def report(result: dict) -> list[str]:
    lines = ["Per AOI: gauge daily mean (cm) 13–16 Sep; image 15 Sep 05:01 UTC"]
    for aoi, info in result["per_aoi"].items():
        g = info["gauge"]
        days = ", ".join(
            f"{k[-2:]}: {v}" for k, v in info["daily"].items() if "13" <= k[-2:] <= "16"
        )
        n = info["scores"]["naive"]
        lines.append(
            f"  {aoi}: {g.name} warn {g.warning_cm} / alarm {g.alarm_cm}; {days}; "
            f"{n.segments} segments, {n.flooded} flooded"
        )
    lines += [
        "",
        "Segments (pooled) | flooded | closed | FALSE-PASSABLE | recall | precision | over-closure (km, % network)",
        "---|---|---|---|---|---|---",
    ]
    for m, s in result["segments"].items():
        lines.append(
            f"{m} | {s.flooded} | {s.closed} | {s.false_passable} ({s.false_passable_rate:.0%}) | "
            f"{s.recall:.0%} | {s.precision:.1%} | {s.over_closed_km:.1f} km ({s.over_closure:.1%})"
        )
    lines += [
        "",
        "OD routes (responder → school) | pairs | through flooded | unreachable | needless cut-off | mean detour (reached)",
        "---|---|---|---|---|---",
    ]
    for m, r in result["routes"].items():
        med = statistics.fmean(r.detours) if r.detours else 0.0
        lines.append(f"{m} | {r.pairs} | {r.wet} | {r.unreachable} | {r.needless_cut} | {med:+.1%}")
    lines.append("")
    for method in ("gauge as-of-T", "gauge same-day"):
        verdict = gate(result, method)
        marks = ", ".join(f"{k}: {'PASS' if v else 'FAIL'}" for k, v in verdict.items())
        lines.append(f"Gate ({method}{', leaky, info only' if 'same' in method else ''}): {marks}")
    return lines


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Flood passability backtest (EMSR756, Sep 2024)")
    parser.add_argument("--data", type=Path, default=None, help="folder with prepared_<aoi>.json")
    args = parser.parse_args(argv)
    result = run(args.data)
    if result is None:
        print(
            "SKIPPED: prepared data missing. Fetch it (~80 MB into ignored data/floodroute/):\n"
            "  uv run --locked python -m demo_api.analyses.floodroute.fetch"
        )
        return
    print("\n".join(report(result)))
