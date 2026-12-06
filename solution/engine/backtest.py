"""Pre-registered, leak-free backtest: B0/B1/B2 baselines vs the flood engine (2024, EMSR756 AOI03).

    cd solution && uv run python -m engine.backtest [--write-docs]

PRE-REGISTRATION (written and committed before the first run; never edit thresholds, add rows):

Truth: Copernicus EMS EMSR756 AOI03 `observedEventA` (Sentinel-1, 2024-09-15 05:01 UTC), scored
only inside `areaOfInterestA`, permanent water excluded. Truth is a SAR lower bound (misses towns).

Protocol (cross-validation, out-of-sample only):
- Fold 1: fit on krapkowice-2024 → score nysa-2024. Fold 2: fit on nysa-2024 → score krapkowice-2024.
- Fitting uses only the training region's labels (`engine.calibrate.fit`); results are pooled over
  the two test folds. Zero-shot regions never enter the backtest.
- PRIMARY input regime `asof_trend` (leak-free): last daily mean known at 05:01 UTC (14.09) +
  damped 13→14 trend, data age 19 h. Reported for sensitivity, NOT gated: `asof_strict` (no trend),
  `proxy_live` (interpolated with the 15.09 mean: leaky, stands in for a 10-min feed) and `sameday`
  (15.09 mean: leaky).
- Vehicle profile `car` (d_crit 15 cm); CAUTION penalty ×4; decision horizon T+0.

Methods:
- B0 naive shortest A* (no flood information).
- B1 static ISOK: close every edge touching a Q1 % or Q0.2 % zone (the floodroute baseline).
- B2 floodroute gauge-only rule: < warning none; warning..alarm Q10 %; alarm..alarm+100 cm +Q1 %;
  above → +Q0.2 %; hard closure. Fed the same regime stage.
- CANDIDATE: REM + spill + ISOK priors + calibration, 3-zone time-aware A*.
- Ablations (info): no terrain (ISOK priors only, can never BLOCK), no connectivity (spill := REM),
  + GFM (same Sentinel-1 scene as the truth: NOT independent, available ~T+3.1 h), + EGMS (only
  if open data covers the region).
- ORACLE: close exactly the EMS-observed edges (upper bound; arrived ~19 h late in 2024).

Metrics (raw counts and n): cells (CSI, F1, false-dry); road edges (blocked, caution, false-clear =
flooded edge left CLEAR, recall of BLOCKED∪CAUTION, precision of BLOCKED, over-closure km);
routes over 60 seeded POI pairs per region (through-flooded, unreachable, needless cut-off =
unreachable for the method but connected in the oracle graph, mean detour vs naive).

Go/No-Go gates on the pooled PRIMARY regime (go needs all; G1 is the safety gate and, per
prep/validation.md, failing it caps the verdict at `go with changes`):
- G1 safety:  candidate routes through flooded edges ≤ B1's count.
- G2 value:   candidate needless cut-offs ≤ 50 % of B1's.
- G3 precision: candidate BLOCKED-edge precision ≥ 2 × B1 closure precision.
- G4 beats gauge-only: candidate edge recall (BLOCKED ∪ CAUTION) ≥ B2 recall + 0.50.
- G5 map:     candidate cell CSI ≥ B1 (ISOK Q1 ∪ Q0.2 map) cell CSI.
"""

from __future__ import annotations

import argparse
import heapq
import math
import random
import sys
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from engine.calibrate import fit, labels, regimes
from engine.flood import FloodInput, Model, Terrain, predict_field, stage_at
from engine.pack import ISOK_Q02, ISOK_Q1, ISOK_Q10, PACK_DIR, Pack, available_packs, load_pack
from engine.router import BLOCKED, CAUTION, EdgeJudge, RouteRequest, haversine, route, snap

FOLDS = (("krapkowice-2024", "nysa-2024"), ("nysa-2024", "krapkowice-2024"))
PRIMARY = "asof_trend"
METHOD_VERSION = "v1 (pre-registered; shipped)"
REGIMES = ("asof_strict", "asof_trend", "proxy_live", "sameday")
PAIRS_PER_REGION = 60
SEED = 2024
DOCS = Path(__file__).resolve().parents[1] / "docs" / "data.md"
BEGIN, END = "<!-- backtest:begin -->", "<!-- backtest:end -->"


# ---------------------------------------------------------------- truth on edges


def edge_scored(pack: Pack, aoi_mask: bool = True) -> np.ndarray:
    """Edges with at least one sample inside the scored truth mask (EMS_AOI, excluding water)."""
    g = pack.graph
    if not aoi_mask:
        return np.ones(g.n_edges, dtype=bool)
    lab = labels(pack)
    out = np.zeros(g.n_edges, dtype=bool)
    for e in range(g.n_edges):
        cells = g.samples[g.sample_off[e] : g.sample_off[e + 1]]
        out[e] = bool(lab.mask[cells].any())
    return out


def edge_truth(pack: Pack, aoi_mask: bool = True) -> np.ndarray:
    """Edges touching observed EMS flood (restricted to EMS_AOI & non-water when `aoi_mask`)."""
    lab = labels(pack)
    cell_truth = (lab.truth & lab.mask) if aoi_mask else lab.truth
    g = pack.graph
    out = np.zeros(g.n_edges, dtype=bool)
    for e in range(g.n_edges):
        cells = g.samples[g.sample_off[e] : g.sample_off[e + 1]]
        out[e] = bool(cell_truth[cells].any())
    return out


def edge_any_bits(pack: Pack, bits: int) -> np.ndarray:
    g = pack.graph
    isok = pack.arrays["isok"]
    out = np.zeros(g.n_edges, dtype=bool)
    for e in range(g.n_edges):
        cells = g.samples[g.sample_off[e] : g.sample_off[e + 1]]
        out[e] = bool((isok[cells] & bits).any())
    return out


def gauge_zone_bits(stage_cm: float, warning: float, alarm: float) -> int:
    if stage_cm < warning:
        return 0
    if stage_cm < alarm:
        return ISOK_Q10
    if stage_cm < alarm + 100:
        return ISOK_Q10 | ISOK_Q1
    return ISOK_Q10 | ISOK_Q1 | ISOK_Q02


# ---------------------------------------------------------------- static-closure routing


def static_route(pack: Pack, closed: np.ndarray, start: int, goal: int) -> list[int] | None:
    """A* on travel time over edges not in `closed` (same heuristic and tie rule as the SDK)."""
    g = pack.graph
    v_max = float(g.speed_kmh.max()) / 3.6
    glon, glat = float(g.lon[goal]), float(g.lat[goal])
    best = {start: 0.0}
    prev: dict[int, tuple[int, int]] = {}
    heap = [(0.0, start)]
    done: set[int] = set()
    while heap:
        _, n = heapq.heappop(heap)
        if n in done:
            continue
        done.add(n)
        if n == goal:
            edges = []
            while n != start:
                n, e = prev[n]
                edges.append(e)
            return edges[::-1]
        for k in range(int(g.adj_off[n]), int(g.adj_off[n + 1])):
            e = int(g.adj[k])
            if closed[e]:
                continue
            m = int(g.v[e]) if int(g.u[e]) == n else int(g.u[e])
            c = best[n] + float(g.length_m[e]) / (float(g.speed_kmh[e]) / 3.6)
            if c < best.get(m, math.inf):
                best[m] = c
                prev[m] = (n, e)
                hm = haversine(float(g.lon[m]), float(g.lat[m]), glon, glat) / v_max
                heapq.heappush(heap, (c + hm, m))
    return None


def od_pairs(pack: Pack, aoi_mask: bool = True) -> list[tuple[int, int]]:
    g = pack.graph
    lab = labels(pack) if aoi_mask else None
    snapped: set[int] = set()
    for p in pack.meta["pois"]:
        n = snap(pack, p["lon"], p["lat"])
        if n < 0:
            continue
        if lab is not None:
            c = pack.cell_of(float(g.lon[n]), float(g.lat[n]))
            if c is None or not lab.mask[c]:
                continue
        snapped.add(n)
    nodes = sorted(snapped)
    rng = random.Random(SEED)
    pairs: list[tuple[int, int]] = []
    tries = 0
    while len(pairs) < PAIRS_PER_REGION and tries < 100_000 and len(nodes) >= 2:
        tries += 1
        a, b = rng.sample(nodes, 2)
        if haversine(g.lon[a], g.lat[a], g.lon[b], g.lat[b]) >= 1000 and (a, b) not in pairs:
            pairs.append((a, b))
    return pairs


# ---------------------------------------------------------------- scoring


@dataclass
class Score:
    cells_tp: int = 0
    cells_fp: int = 0
    cells_fn: int = 0
    edges: int = 0
    flooded: int = 0
    blocked: int = 0
    caution: int = 0
    blocked_true: int = 0
    false_clear: int = 0
    flagged_true: int = 0
    over_km: float = 0.0
    net_km: float = 0.0
    pairs: int = 0
    through: int = 0
    unreachable: int = 0
    needless: int = 0
    detours: list[float] = field(default_factory=list)
    route_ms: list[float] = field(default_factory=list)
    field_ms: list[float] = field(default_factory=list)

    def add(self, o: Score) -> None:
        for k, v in vars(o).items():
            if isinstance(v, list):
                getattr(self, k).extend(v)
            else:
                setattr(self, k, getattr(self, k) + v)

    @property
    def csi(self) -> float:
        d = self.cells_tp + self.cells_fp + self.cells_fn
        return self.cells_tp / d if d else 0.0

    @property
    def f1(self) -> float:
        d = 2 * self.cells_tp + self.cells_fp + self.cells_fn
        return 2 * self.cells_tp / d if d else 0.0

    @property
    def false_dry(self) -> float:
        d = self.cells_tp + self.cells_fn
        return self.cells_fn / d if d else 0.0

    @property
    def precision(self) -> float:
        return self.blocked_true / self.blocked if self.blocked else 0.0

    @property
    def recall(self) -> float:
        return self.flagged_true / self.flooded if self.flooded else 0.0


@dataclass
class Context:
    pack: Pack
    terrain: Terrain
    scored_e: np.ndarray
    truth_e: np.ndarray
    pairs: list[tuple[int, int]]
    naive_time: dict[tuple[int, int], float]
    oracle_ok: dict[tuple[int, int], bool]


def route_time(pack: Pack, edges: list[int]) -> float:
    g = pack.graph
    return sum(float(g.length_m[e]) / (float(g.speed_kmh[e]) / 3.6) for e in edges)


def context(pack: Pack, aoi_mask: bool = True) -> Context:
    scored_e = edge_scored(pack, aoi_mask=aoi_mask)
    truth_e = edge_truth(pack, aoi_mask=aoi_mask)
    pairs = od_pairs(pack, aoi_mask=aoi_mask)
    none = np.zeros(pack.graph.n_edges, dtype=bool)
    naive_time, oracle_ok = {}, {}
    for a, b in pairs:
        r = static_route(pack, none, a, b)
        naive_time[(a, b)] = route_time(pack, r) if r is not None else math.inf
        oracle_ok[(a, b)] = static_route(pack, truth_e, a, b) is not None
    return Context(pack, Terrain(pack), scored_e, truth_e, pairs, naive_time, oracle_ok)


def score_closures(ctx: Context, closed: np.ndarray, cell_pred: np.ndarray | None) -> Score:
    s = Score()
    pack, g = ctx.pack, ctx.pack.graph
    if cell_pred is not None:
        lab = labels(pack)
        pred, t = cell_pred[lab.mask], lab.truth[lab.mask]
        s.cells_tp, s.cells_fp, s.cells_fn = (
            int((pred & t).sum()),
            int((pred & ~t).sum()),
            int((~pred & t).sum()),
        )
    scored = ctx.scored_e
    s.edges = int(scored.sum())
    s.flooded = int(ctx.truth_e.sum())
    s.blocked = int((closed & scored).sum())
    s.blocked_true = int((closed & ctx.truth_e).sum())
    s.flagged_true = s.blocked_true
    s.false_clear = int((~closed & ctx.truth_e).sum())
    s.net_km = float(g.length_m[scored].sum()) / 1000
    s.over_km = float(g.length_m[closed & scored & ~ctx.truth_e].sum()) / 1000
    for a, b in ctx.pairs:
        s.pairs += 1
        r = static_route(pack, closed, a, b)
        if r is None:
            s.unreachable += 1
            s.needless += int(ctx.oracle_ok[(a, b)])
            continue
        if any(ctx.truth_e[e] for e in r):
            s.through += 1
        s.detours.append(route_time(pack, r) / ctx.naive_time[(a, b)] - 1.0)
    return s


def score_candidate(ctx: Context, model: Model, inp: FloodInput) -> Score:
    s = Score()
    pack, g = ctx.pack, ctx.pack.graph
    t0 = time.perf_counter()
    fld = predict_field(ctx.terrain, model, inp)
    s.field_ms.append((time.perf_counter() - t0) * 1000)
    lab = labels(pack)
    pred = fld.prob >= model.p_block
    if model.use_terrain:
        pred &= fld.depth90 > 0.0
    p, t = pred[lab.mask], lab.truth[lab.mask]
    s.cells_tp, s.cells_fp, s.cells_fn = (
        int((p & t).sum()),
        int((p & ~t).sum()),
        int((~p & t).sum()),
    )
    req = RouteRequest(start=(0.0, 0.0), goal=(0.0, 0.0))
    judge = EdgeJudge(pack, ctx.terrain, model, inp)
    zones = np.array([judge.edge(e, inp.horizon_h, req)[0] for e in range(g.n_edges)])
    blocked, caution = zones == BLOCKED, zones == CAUTION
    scored = ctx.scored_e
    s.edges, s.flooded = int(scored.sum()), int(ctx.truth_e.sum())
    s.blocked, s.caution = int((blocked & scored).sum()), int((caution & scored).sum())
    s.blocked_true = int((blocked & ctx.truth_e).sum())
    s.flagged_true = int(((blocked | caution) & ctx.truth_e).sum())
    s.false_clear = int((~(blocked | caution) & ctx.truth_e).sum())
    s.net_km = float(g.length_m[scored].sum()) / 1000
    s.over_km = float(g.length_m[blocked & scored & ~ctx.truth_e].sum()) / 1000
    for a, b in ctx.pairs:
        s.pairs += 1
        req = RouteRequest(
            start=(float(g.lon[a]), float(g.lat[a])), goal=(float(g.lon[b]), float(g.lat[b]))
        )
        r = route(pack, ctx.terrain, model, inp, req)
        s.route_ms.append(r.compute_ms)
        if r.status != "OK":
            s.unreachable += 1
            s.needless += int(ctx.oracle_ok[(a, b)])
            continue
        if any(ctx.truth_e[e] for e in r.edges):
            s.through += 1
        s.detours.append(r.time_s / ctx.naive_time[(a, b)] - 1.0)
    return s


# ---------------------------------------------------------------- report


def row(name: str, s: Score, cells: bool = True) -> str:
    mean_det = float(np.mean(s.detours)) if s.detours else 0.0
    if abs(mean_det) < 1e-9:
        mean_det = 0.0
    det = f"{100 * mean_det:+.1f}%" if s.detours else "—"
    cell = (
        f"{s.csi:.3f} | {s.f1:.3f} | {100 * s.false_dry:.0f}% ({s.cells_fn}/{s.cells_tp + s.cells_fn})"
        if cells
        else "— | — | —"
    )
    prec = f"{100 * s.precision:.1f}% ({s.blocked_true}/{s.blocked})" if s.blocked else "—"
    return (
        f"| {name} | {cell} | {s.blocked} / {s.caution} | {s.false_clear}/{s.flooded} | "
        f"{100 * s.recall:.0f}% | {prec} | {s.over_km:.1f} km ({100 * s.over_km / s.net_km:.1f}%) | "
        f"{s.through}/{s.pairs} | {s.unreachable} | {s.needless} | {det} |"
    )


HEADER = (
    "| Method | cell CSI | cell F1 | false-dry (cells) | edges blocked / caution | false-clear edges | "
    "edge recall | blocked precision | over-closure | routes through water | unreachable | "
    "needless cut-off | mean detour |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|"
)


def _honest_misses(
    ctxs: dict[str, Context],
    fold_models: dict[str, Model],
    fold_scores: dict[str, Score],
) -> list[str]:
    """Summarise concrete false-clear flooded edges and cell false-dry misses per fold."""
    req = RouteRequest(start=(0.0, 0.0), goal=(0.0, 0.0))
    bridge_parts: list[str] = []
    other_lines: list[str] = []
    total_bridges = 0
    total_false_clear = 0
    for _, test in FOLDS:
        ctx = ctxs[test]
        pack, g = ctx.pack, ctx.pack.graph
        model = fold_models[test]
        inp = regimes(pack)[PRIMARY]
        judge = EdgeJudge(pack, ctx.terrain, model, inp)
        isok = pack.arrays["isok"]
        bridges: list[int] = []
        for e in np.flatnonzero(ctx.truth_e).tolist():
            zone = judge.edge(e, inp.horizon_h, req)[0]
            if zone in (BLOCKED, CAUTION):
                continue
            total_false_clear += 1
            if g.bridge[e]:
                bridges.append(e)
                total_bridges += 1
                continue
            u, v = int(g.u[e]), int(g.v[e])
            mid_lon = 0.5 * (float(g.lon[u]) + float(g.lon[v]))
            mid_lat = 0.5 * (float(g.lat[u]) + float(g.lat[v]))
            cells = g.samples[g.sample_off[e] : g.sample_off[e + 1]]
            min_spill = float(ctx.terrain.spill[cells].min())
            in_isok = bool((isok[cells] & (ISOK_Q10 | ISOK_Q1 | ISOK_Q02)).any())
            other_lines.append(
                f"- `{test}` edge {e} (midpoint {mid_lon:.3f} E {mid_lat:.3f} N, "
                f"{g.length_m[e]:.0f} m): false-clear (min spill {min_spill:.2f} m, "
                f"{'in ISOK' if in_isok else 'outside ISOK'} — likely local drainage or DSM height bias)."
            )
        if bridges:
            bridge_parts.append(f"`{test}` edges {', '.join(str(e) for e in bridges)}")
    lines: list[str] = []
    if bridge_parts:
        lines.append(
            f"- Bridges ({total_bridges}/{total_false_clear} false-clear edges): "
            + "; ".join(bridge_parts)
            + " — deck kept CLEAR while P50 rise ≤ bridge_reserve_m."
        )
    lines.extend(other_lines)
    cell_parts = [
        f"`{test}` CSI {fold_scores[test].csi:.3f} "
        f"(TP {fold_scores[test].cells_tp}, FP {fold_scores[test].cells_fp}, FN {fold_scores[test].cells_fn})"
        for _, test in FOLDS
    ]
    lines.append("- Cell false-dry / map calibration: " + "; ".join(cell_parts) + ".")
    return lines


def run(*, aoi_mask: bool = True, include_latency: bool = True) -> tuple[str, dict[str, bool]]:
    have = set(available_packs())
    if not {"nysa-2024", "krapkowice-2024"} <= have:
        return f"SKIPPED: packs missing in {PACK_DIR}; run `mise run build-packs`.", {}
    packs = {rid: load_pack(rid) for rid in ("nysa-2024", "krapkowice-2024")}
    ctxs = {rid: context(p, aoi_mask=aoi_mask) for rid, p in packs.items()}
    pooled: dict[str, Score] = {}
    fold_models: dict[str, Model] = {}
    fold_primary_scores: dict[str, Score] = {}
    lines: list[str] = []

    def acc(name: str, s: Score) -> None:
        pooled.setdefault(name, Score()).add(s)

    for train, test in FOLDS:
        ctx = ctxs[test]
        pack = packs[test]
        base = fit(packs[train])
        fold_models[test] = base
        no_terrain = fit(packs[train], Model(use_terrain=False))
        no_conn = fit(packs[train], Model(use_connectivity=False))
        with_gfm = fit(packs[train], use_gfm=True)
        gauge = pack.meta["gauge"]
        isok = pack.arrays["isok"]
        regs = regimes(pack)
        acc(
            "B0 naive A*",
            score_closures(
                ctx, np.zeros(pack.graph.n_edges, dtype=bool), np.zeros_like(isok, dtype=bool)
            ),
        )
        isok_closed = edge_any_bits(pack, ISOK_Q1 | ISOK_Q02)
        acc(
            "B1 static ISOK (Q1 %+Q0.2 %)",
            score_closures(ctx, isok_closed, (isok & (ISOK_Q1 | ISOK_Q02)) != 0),
        )
        acc("Oracle: observed EMSR756", score_closures(ctx, ctx.truth_e, labels(pack).truth))
        for reg in REGIMES:
            inp = regs[reg]
            st = stage_at(inp, base, ctx.terrain.gauge, 0.0)
            bits = gauge_zone_bits(st.h50_cm, gauge["warning_cm"], gauge["alarm_cm"])
            acc(
                f"B2 gauge-only [{reg}]",
                score_closures(
                    ctx,
                    edge_any_bits(pack, bits) if bits else np.zeros(pack.graph.n_edges, dtype=bool),
                    ((isok & bits) != 0) if bits else np.zeros_like(isok, dtype=bool),
                ),
            )
            cand_score = score_candidate(ctx, base, inp)
            if reg == PRIMARY:
                fold_primary_scores[test] = cand_score
            acc(f"CANDIDATE [{reg}]", cand_score)
        prim = regs[PRIMARY]
        acc("ablation: no terrain (ISOK priors as penalty)", score_candidate(ctx, no_terrain, prim))
        acc("ablation: no connectivity (spill = REM)", score_candidate(ctx, no_conn, prim))
        acc(
            "ablation: + GFM (same scene, T+3.1 h, not independent)",
            score_candidate(ctx, with_gfm, replace(prim, use_gfm=True)),
        )
        lines.append(
            f"- Fold → `{test}` (fit on `{train}`): k = {base.k:.2f}, p_block = {base.p_block:.3f}, "
            f"p_warn = {base.p_warn:.3f}, weights = "
            + ", ".join(f"{k} {v:+.2f}" for k, v in vars(base.weights).items())
            + "; test forecast h50 (cm) "
            + ", ".join(
                f"{r} {stage_at(regs[r], base, ctx.terrain.gauge, 0.0).h50_cm:.0f}" for r in REGIMES
            )
            + f" (ref {gauge['ref_cm']:.0f}, warning {gauge['warning_cm']}, alarm {gauge['alarm_cm']})."
        )

    c = pooled[f"CANDIDATE [{PRIMARY}]"]
    b1 = pooled["B1 static ISOK (Q1 %+Q0.2 %)"]
    b2 = pooled[f"B2 gauge-only [{PRIMARY}]"]
    gates = {
        "G1 safety: routes through water ≤ B1": c.through <= b1.through,
        "G2 value: needless cut-offs ≤ 50 % of B1": c.needless <= 0.5 * b1.needless,
        "G3 precision: blocked precision ≥ 2 × B1": c.precision >= 2 * b1.precision,
        "G4 beats gauge-only: edge recall ≥ B2 + 0.50": c.recall >= b2.recall + 0.5,
        "G5 map: cell CSI ≥ B1": c.csi >= b1.csi,
    }
    order = [
        "B0 naive A*",
        "B1 static ISOK (Q1 %+Q0.2 %)",
        *[f"B2 gauge-only [{r}]" for r in REGIMES],
        *[f"CANDIDATE [{r}]" for r in REGIMES],
        "ablation: no terrain (ISOK priors as penalty)",
        "ablation: no connectivity (spill = REM)",
        "ablation: + GFM (same scene, T+3.1 h, not independent)",
        "Oracle: observed EMSR756",
    ]
    table = [HEADER]
    for name in order:
        table.append(row(name if PRIMARY not in name else f"**{name}**", pooled[name]))
    table.append(
        "| ablation: + EGMS | n/a: the open EGMS mirror covers only Cyprus (probe 2026-12-05); no Polish data | | | | | | | | | | | |"
    )
    ms_f = [x for name in pooled for x in pooled[name].field_ms]
    ms_r = [x for name in pooled for x in pooled[name].route_ms]
    ctx_n = {
        rid: (
            int(ctxs[rid].scored_e.sum()),
            int(ctxs[rid].truth_e.sum()),
            int(labels(ctxs[rid].pack).mask.sum()),
            int(labels(ctxs[rid].pack).truth[labels(ctxs[rid].pack).mask].sum()),
        )
        for rid in ctxs
    }
    mask_note = "EMS_AOI (permanent water excluded)" if aoi_mask else "unmasked (legacy Run 1)"
    misses = _honest_misses(ctxs, fold_models, fold_primary_scores)
    latency_line = (
        f"- Python reference latency (this machine): field median {np.median(ms_f):.0f} ms "
        f"(numpy, full grid), route median {np.median(ms_r):.1f} ms, p95 {np.percentile(ms_r, 95):.1f} ms. "
        "Browser SDK latency is measured separately (see SDK telemetry)."
        if include_latency
        else "- Python reference & browser SDK latency are measured separately (see [Latency and size](#latency-and-size))."
    )
    out = [
        (
            f"Method {METHOD_VERSION}; edge/OD mask: **{mask_note}**. Pooled out-of-sample over both folds. "
            f"n: scored edges {sum(v[0] for v in ctx_n.values())} ({sum(v[1] for v in ctx_n.values())} flooded), "
            f"scored cells {sum(v[2] for v in ctx_n.values())} ({sum(v[3] for v in ctx_n.values())} flooded), "
            f"route pairs {c.pairs}. Primary regime **{PRIMARY}** in bold."
        ),
        "",
        *table,
        "",
        *lines,
        latency_line,
        "",
        "Honest misses (primary regime):",
        "",
        *misses,
        "",
        "Gates (primary regime, pooled):",
        "",
        *[f"- {'PASS' if ok else 'FAIL'} — {name}" for name, ok in gates.items()],
    ]
    return "\n".join(out), gates


def write_docs(report: str) -> None:
    text = DOCS.read_text(encoding="utf-8")
    if BEGIN not in text:
        raise SystemExit(f"{DOCS} lacks {BEGIN} / {END} markers")
    head, rest = text.split(BEGIN, 1)
    _, tail = rest.split(END, 1)
    DOCS.write_text(f"{head}{BEGIN}\n{report}\n{END}{tail}", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--mask",
        choices=("aoi", "none"),
        default="aoi",
        help="edge & OD mask: 'aoi' restricts to EMS_AOI excluding permanent water (default); 'none' reproduces legacy unmasked Run 1",
    )
    ap.add_argument(
        "--write-docs",
        action="store_true",
        help="replace the marked AOI-masked block in docs/data.md (deterministic, omits machine wall-clock latency)",
    )
    args = ap.parse_args(argv)
    t0 = time.time()
    aoi_mask = args.mask == "aoi"
    report, gates = run(aoi_mask=aoi_mask, include_latency=not args.write_docs)
    print(report)
    print(f"\n(backtest ran in {time.time() - t0:.0f} s)", file=sys.stderr)
    if args.write_docs and gates:
        write_docs(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
