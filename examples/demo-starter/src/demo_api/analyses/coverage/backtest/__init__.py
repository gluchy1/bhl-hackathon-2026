"""Coverage idea test: terrain-aware link check + greedy relay planner, powiat kłodzki.

Run: `uv run --locked python -m demo_api.analyses.coverage.backtest`
Fetch first: `uv run --locked python -m demo_api.analyses.coverage.fetch` (raw files land in
gitignored `data/coverage/`; without them this backtest prints the command and exits 0 after the
synthetic section).

(A package with `__main__.py` like the other idea tests; integration must add it to
`backtest_all.SUITES` and the pinned set in `tests/test_backtest_all.py`.)

GROUND TRUTH: none. No public dataset of measured radio link success/failure with coordinates
exists for the study area (see report §C). So this backtest can only measure (a) whether terrain
changes the decision compared with what people do today (a rated-range radius), (b) how stable
the terrain verdict is to DEM resolution and site-position error, and (c) relay counts of the
planner vs naive placement *under the same model*. None of this proves real-world accuracy.

Scenarios (parameters are [hypothesis], typical datasheet values, not measurements):
- LoRa/Meshtastic 869 MHz, 10 m mast at each site, 15 m relay mast, budget 130 dB
  (SF9-ish sensitivity, +4 dBi gains, ~15 dB clutter/fade margin); rated-range baseline R = 10 km.
- PMR446 handheld 446 MHz, 1.5 m at sites, 15 m relay mast, budget 125 dB; R = 3 km.

Baselines: (B1) rated-range radius ("LoRa does 10 km") = what people plan with today;
(B2) relays at the highest candidate hills first (the obvious manual heuristic).

Pre-registered Go/No-Go (written before the first run, same commit):
- G0 ground truth: >= 30 measured links with coordinates and an open licence in hilly terrain are
  available and the terrain model beats B1 on them. Otherwise accuracy is NOT EVALUATED and the
  idea cannot be "go" standalone.
- G1 decision value: terrain model and B1 disagree on >= 20% of site pairs within 2R (LoRa).
- G2 robustness: link verdict agrees on >= 85% of pairs between the ~25 m grid and a 2x coarser
  grid, and between exact and 1-cell-jittered site positions.
- G3 planner: greedy connects all gmina town halls with >= 25% fewer relays than B2.
"""

import argparse
import json
import random
import sys
import time
from array import array
from collections.abc import Sequence
from pathlib import Path

from demo_api.analyses.coverage.terrain import (
    Grid,
    Radio,
    distance_m,
    greedy_relays,
    link,
    ordered_relays,
)

DATA = Path("data/coverage")
FETCH_CMD = "uv run --locked python -m demo_api.analyses.coverage.fetch"
LORA = Radio("LoRa 869 MHz", 869.0, 130.0, 10.0, 15.0)
PMR = Radio("PMR446 handheld", 446.0, 125.0, 1.5, 15.0)
RATED_KM = {LORA.name: 10.0, PMR.name: 3.0}
MAX_PAIRS = 1500
CAND_BLOCK = 0.03  # degrees; one relay candidate (highest cell) per block
MAX_RELAYS = 25


def synthetic_honest_miss() -> dict[str, float]:
    """Flat 2 km strip with a 20 m forest belt that a bare-earth DEM does not contain."""
    n = 101
    bare = array("f", [300.0] * (n * 3))
    forest = array("f", bare)
    for r in range(3):
        for c in range(48, 53):
            forest[r * n + c] = 320.0
    kw = {"lat0": 50.001, "lon0": 16.0, "dlat": 0.001, "dlon": 0.0003, "nrows": 3, "ncols": n}
    a, b = (50.0, 16.0), (50.0, 16.03)
    model = link(Grid(z=bare, **kw), a, b, 1.5, 1.5, PMR)
    truth = link(Grid(z=forest, **kw), a, b, 1.5, 1.5, PMR)
    return {
        "model_los": model.los_clear,
        "truth_los": truth.los_clear,
        "model_loss_db": round(model.loss_db, 1),
        "truth_loss_db": round(truth.loss_db, 1),
        "model_up": model.up,
        "truth_up": truth.up,
    }


def load() -> tuple[Grid, list[dict]] | None:
    if not (DATA / "dem.f32").exists() or not (DATA / "sites.json").exists():
        return None
    meta = json.loads((DATA / "dem.json").read_text())
    z = array("f")
    z.frombytes((DATA / "dem.f32").read_bytes())
    sites = [s for s in json.loads((DATA / "sites.json").read_text())]
    grid = Grid(z=z, **meta)
    return grid, [s for s in sites if grid.contains(s["lat"], s["lon"])]


def candidates(grid: Grid) -> list[tuple[float, float, float]]:
    out = []
    step = max(1, int(CAND_BLOCK / grid.dlat))
    cstep = max(1, int(CAND_BLOCK / grid.dlon))
    for r0 in range(0, grid.nrows - 1, step):
        for c0 in range(0, grid.ncols - 1, cstep):
            best = (-1e9, 0, 0)
            for r in range(r0, min(r0 + step, grid.nrows), 4):
                for c in range(c0, min(c0 + cstep, grid.ncols), 4):
                    h = grid.z[r * grid.ncols + c]
                    if h > best[0]:
                        best = (h, r, c)
            h, r, c = best
            out.append((grid.lat0 - r * grid.dlat, grid.lon0 + c * grid.dlon, h))
    return out


def pair_section(grid: Grid, sites: list[dict], radio: Radio) -> dict[str, float]:
    rated = RATED_KM[radio.name] * 1000
    pts = [(s["lat"], s["lon"]) for s in sites]
    pairs = [
        (i, j)
        for i in range(len(pts))
        for j in range(i + 1, len(pts))
        if 300 < distance_m(pts[i], pts[j]) <= 2 * rated
    ]
    rng = random.Random(7)
    if len(pairs) > MAX_PAIRS:
        pairs = sorted(rng.sample(pairs, MAX_PAIRS))
    coarse = grid.coarsen(2)
    agl = radio.site_agl_m
    tally = dict.fromkeys(("pairs", "disagree", "b1_up_terrain_down", "b1_down_terrain_up"), 0)
    tally |= dict.fromkeys(("terrain_up", "los_clear", "res_agree", "jit_agree"), 0)
    for i, j in pairs:
        a, b = pts[i], pts[j]
        res = link(grid, a, b, agl, agl, radio)
        b1 = res.distance_m <= rated
        tally["pairs"] += 1
        tally["terrain_up"] += res.up
        tally["los_clear"] += res.los_clear
        tally["disagree"] += b1 != res.up
        tally["b1_up_terrain_down"] += b1 and not res.up
        tally["b1_down_terrain_up"] += res.up and not b1
        tally["res_agree"] += link(coarse, a, b, agl, agl, radio).up == res.up
        ja = (a[0] + grid.dlat * rng.choice((-1, 1)), a[1] + grid.dlon * rng.choice((-1, 1)))
        jb = (b[0] + grid.dlat * rng.choice((-1, 1)), b[1] + grid.dlon * rng.choice((-1, 1)))
        tally["jit_agree"] += link(grid, ja, jb, agl, agl, radio).up == res.up
    return {k: float(v) for k, v in tally.items()}


def relay_section(grid: Grid, sites: list[dict], radio: Radio) -> dict[str, object]:
    halls = [s for s in sites if s["kind"] == "townhall"]
    pts = [(s["lat"], s["lon"]) for s in halls]
    cands = candidates(grid)
    nodes = pts + [(c[0], c[1]) for c in cands]
    n_sites = len(pts)
    agl = [radio.site_agl_m] * n_sites + [radio.relay_agl_m] * len(cands)
    edges: dict[int, set[int]] = {}
    dist_edges: dict[int, set[int]] = {}
    rated = RATED_KM[radio.name] * 1000
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            if i >= n_sites and j >= n_sites and distance_m(nodes[i], nodes[j]) > 12_000:
                continue
            d = distance_m(nodes[i], nodes[j])
            if d > 25_000:
                continue
            if d <= rated:
                dist_edges.setdefault(i, set()).add(j)
                dist_edges.setdefault(j, set()).add(i)
            if link(grid, nodes[i], nodes[j], agl[i], agl[j], radio, step_m=45.0).up:
                edges.setdefault(i, set()).add(j)
                edges.setdefault(j, set()).add(i)
    direct = sum(1 for i in range(n_sites) for j in edges.get(i, ()) if j < n_sites) // 2
    greedy = greedy_relays(n_sites, len(cands), edges, MAX_RELAYS)
    by_height = sorted(range(len(cands)), key=lambda k: (-cands[k][2], k))
    b2 = ordered_relays(n_sites, by_height, edges, MAX_RELAYS)
    # B1 planner: plan with rated-range edges, then check its hops under the terrain model.
    b1 = greedy_relays(n_sites, len(cands), dist_edges, MAX_RELAYS)
    active = set(range(n_sites)) | {n_sites + c for c in b1.relays}
    hops = [(i, j) for i in active for j in dist_edges.get(i, ()) if j in active and i < j]
    broken = sum(1 for i, j in hops if j not in edges.get(i, set()))
    return {
        "townhalls": n_sites,
        "candidates": len(cands),
        "direct_hall_links": direct,
        "greedy": (len(greedy.relays), greedy.connected),
        "b2_highest_first": (len(b2.relays), b2.connected),
        "b1_plan": (len(b1.relays), b1.connected),
        "b1_hops_broken": f"{broken}/{len(hops)}",
    }


def pct(a: float, b: float) -> str:
    return f"{100 * a / b:.0f}%" if b else "n/a"


def main(argv: Sequence[str] = ()) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(list(argv))
    t0 = time.perf_counter()
    miss = synthetic_honest_miss()
    print("## Synthetic honest miss (20 m forest belt absent from bare-earth DEM, PMR 2.1 km)")
    print(" ".join(f"{k}={v}" for k, v in miss.items()))
    print("(knife-edge treats the canopy as a thin opaque edge; real foliage absorbs more)")
    loaded = load()
    if loaded is None:
        print(f"\nReal-data section skipped: data/coverage/ missing. Fetch with:\n  {FETCH_CMD}")
        print("G0 ground truth: FAIL (no measured links)  -> verdict cannot be go")
        return
    grid, sites = loaded
    kinds = {k: sum(s["kind"] == k for s in sites) for k in ("townhall", "fire_station", "hospital")}
    print(f"\nDEM {grid.nrows}x{grid.ncols}, sites {len(sites)} {kinds}")
    gates: dict[str, bool] = {"G0 ground truth (>=30 measured links)": False}
    for radio in (LORA, PMR):
        t = pair_section(grid, sites, radio)
        n = t["pairs"]
        print(f"\n## Site pairs within 2R, {radio.name} (R={RATED_KM[radio.name]:.0f} km)")
        print("| pairs | terrain up | LOS clear | B1 vs terrain disagree | B1 up/terrain down "
              "| B1 down/terrain up | 2x coarse agree | 1-cell jitter agree |")
        print("|---|---|---|---|---|---|---|---|")
        print(f"| {n:.0f} | {pct(t['terrain_up'], n)} | {pct(t['los_clear'], n)} "
              f"| {pct(t['disagree'], n)} | {t['b1_up_terrain_down']:.0f} "
              f"| {t['b1_down_terrain_up']:.0f} | {pct(t['res_agree'], n)} "
              f"| {pct(t['jit_agree'], n)} |")
        if radio is LORA:
            gates["G1 B1 disagreement >= 20%"] = n > 0 and t["disagree"] / n >= 0.20
            gates["G2 robustness >= 85%"] = (
                n > 0 and t["res_agree"] / n >= 0.85 and t["jit_agree"] / n >= 0.85
            )
    for radio in (LORA, PMR):
        r = relay_section(grid, sites, radio)
        print(f"\n## Relay planning, {radio.name}: connect all gmina town halls")
        for k, v in r.items():
            print(f"- {k}: {v}")
        if radio is LORA:
            g, b2 = r["greedy"], r["b2_highest_first"]
            assert isinstance(g, tuple) and isinstance(b2, tuple)
            gates["G3 greedy >= 25% fewer relays than B2"] = bool(
                g[1] and (not b2[1] or g[0] <= 0.75 * b2[0])
            )
    print("\n## Gates")
    for k, ok in gates.items():
        print(f"- {k}: {'PASS' if ok else 'FAIL'}")
    print(f"\nruntime {time.perf_counter() - t0:.1f} s", file=sys.stderr)
