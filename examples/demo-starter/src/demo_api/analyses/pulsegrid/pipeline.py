"""PulseGrid pipeline: survival beacon -> trust-filtered alerts -> A* convoy route -> shedding plan
-> per-tablet binary packets -> CRDT merge with conflict audit -> re-plan around overrides."""

import hashlib
import json
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from demo_api.analyses.pulsegrid import engine as E
from demo_api.analyses.pulsegrid.models import (
    AlertCluster,
    Allocation,
    BeaconStatus,
    ConflictEntry,
    EdgeState,
    FuelPoint,
    GraphEdge,
    GraphNode,
    Load,
    LoadState,
    Packet,
    PulseGridRequest,
    PulseGridResult,
    RouteInfo,
    TabletAction,
)
from demo_api.analyses.pulsegrid.scenarios import (
    DEFAULT_LOADS,
    DEPOT,
    EDGES,
    HOSPITAL,
    NODES,
    PLAN_T_S,
    scenario_actions,
    scenario_reports,
)

MAX_LOADS = 32
TIMELINE_STEP_MIN = 15
TIMELINE_MAX_MIN = 48 * 60


def beacon(ttz: float, eta: float | None, margin: float) -> BeaconStatus:
    if eta is None:
        return "no_route"
    if ttz >= eta + margin:
        return "safe"
    return "thin" if ttz >= eta else "critical"


def resolve_loads(loads: Sequence[Load] | None) -> list[Load]:
    out = list(loads) if loads is not None else list(DEFAULT_LOADS)
    names = [ld.name for ld in out]
    if not out or len(out) > MAX_LOADS or len(set(names)) != len(names):
        raise ValueError(f"Provide 1–{MAX_LOADS} loads with unique names.")
    return out


@dataclass(frozen=True)
class Dispatch:
    """Believed road state, convoy route and ETA derived from field reports."""

    clusters: list[E.Cluster]
    blocked: set[int]
    route: E.Route
    eta_min: float | None


def dispatch(request: PulseGridRequest, blocked: set[int], clusters: list[E.Cluster]) -> Dispatch:
    route = E.astar(DEPOT, HOSPITAL, blocked)
    eta = (
        round(request.dispatch_delay_min + E.drive_minutes(route.km, request.convoy_speed_kmh), 1)
        if route.found
        else None
    )
    return Dispatch(clusters, blocked, route, eta)


def build_ops(
    loads: Sequence[Load],
    shed: Sequence[str],
    disp: Dispatch,
    actions: Sequence[TabletAction],
) -> dict[int, list[E.Op]]:
    """Per-replica op logs: HQ publishes verified blocks + ETA + route, Maszynownia applies the
    shedding plan, and every tablet appends its own offline actions."""
    index = {ld.name: i for i, ld in enumerate(loads)}
    pending: dict[int, list[tuple[int, str, int, int, tuple[int, ...]]]] = {0: [], 1: [], 2: []}
    for e in sorted(disp.blocked):
        pending[0].append((PLAN_T_S, "edge_block", e, 0, ()))
    if disp.eta_min is not None:
        pending[0].append((PLAN_T_S, "eta", 0, round(disp.eta_min), ()))
        pending[0].append((PLAN_T_S, "route", 0, 0, tuple(disp.route.nodes)))
    for name in shed:
        pending[1].append((PLAN_T_S, "load_off", index[name], 0, ()))
    for act in actions:
        replica = E.REPLICAS.index(act.replica)
        if act.action == "stock":
            pending[replica].append((act.t_s, "stock", 0, act.liters, ()))
            continue
        if act.target not in index:
            raise ValueError(f"Tablet action targets unknown load {act.target!r}.")
        if act.action == "reserve" and act.liters < 0:
            raise ValueError("Fuel reservations must be non-negative.")
        value = act.liters if act.action == "reserve" else 0
        pending[replica].append((act.t_s, act.action, index[act.target], value, ()))

    out: dict[int, list[E.Op]] = {}
    for replica, rows in pending.items():
        rows = sorted(enumerate(rows), key=lambda r: (r[1][0], r[0]))
        out[replica] = [
            E.Op(t, replica, seq, kind, target, value, path)
            for seq, (_, (t, kind, target, value, path)) in enumerate(rows, start=1)
        ]
    return {r: ops for r, ops in out.items() if ops}


def route_info(route: E.Route, eta: float | None, speed: float) -> RouteInfo:
    return RouteInfo(
        found=route.found,
        nodes=route.nodes,
        labels=[NODES[n][0] for n in route.nodes],
        km=round(route.km, 2),
        drive_min=round(E.drive_minutes(route.km, speed), 1),
        eta_min=eta,
        nodes_expanded=route.expanded,
    )


def analyze(request: PulseGridRequest) -> PulseGridResult:
    loads = resolve_loads(request.loads)
    reports = request.reports if request.reports is not None else scenario_reports(request.scenario)
    actions = (
        request.tablet_actions
        if request.tablet_actions is not None
        else scenario_actions(request.scenario)
    )
    rated, fuel, margin = request.generator_rated_kw, request.fuel_l, request.safety_margin_min
    all_on = {ld.name for ld in loads}

    # 1. Trust engine + routing
    clusters = E.cluster_reports(reports)
    disp = dispatch(request, E.trusted_blocks(clusters, request.trust_threshold), clusters)
    naive = dispatch(request, E.naive_blocks(clusters), clusters)

    # 2. Survival solver
    kw_before = E.load_kw(loads, all_on)
    ttz_before = E.time_to_zero_min(fuel, kw_before, rated)
    target = None if disp.eta_min is None else disp.eta_min + margin
    plan_on = E.plan_shedding(loads, all_on, fuel, rated, target)
    shed = [ld.name for ld in loads if ld.name not in plan_on]

    # 3. Offline tablets -> binary packets
    ops = build_ops(loads, shed, disp, actions)
    names = [ld.name for ld in loads]
    packets: list[Packet] = []
    for replica, log in ops.items():
        raw = E.encode_packet(replica, log)
        text = E.base45(raw)
        packets.append(
            Packet(
                replica=E.REPLICAS[replica],
                ops=len(log),
                bytes=len(raw),
                json_bytes=len(E.json_packet(log, names)),
                hex=raw.hex(" "),
                base45=text,
                qr_version=E.qr_version(len(text)),
                roundtrip_ok=E.decode_packet(E.unbase45(text)) == log,
            )
        )

    # 4. CRDT merge, audit, re-plan around human overrides
    logs = list(ops.values())
    state = E.merge(logs, loads)
    converged, orders, state_hash = E.converges(logs, loads)
    merged_on = {n for n, on in state.loads_on.items() if on}
    overrides = frozenset(
        n for n, op in state.load_writer.items() if op.kind == "load_on" and op.replica != 0
    )
    replan_on = merged_on
    ttz_merged = E.time_to_zero_min(fuel, E.load_kw(loads, merged_on), rated)
    if target is None or ttz_merged < target:
        replan_on = E.plan_shedding(loads, merged_on, fuel, rated, target, locked=overrides)
    kw_replan = E.load_kw(loads, replan_on)
    ttz_replan = E.time_to_zero_min(fuel, kw_replan, rated)

    available = request.reserve_fuel_l + state.stock_delta()
    claims = list(state.claims.values())
    prio = E.allocate(claims, available, loads, by_priority=True)
    fifo = E.allocate(claims, available, loads, by_priority=False)
    allocations = [
        Allocation(
            replica=E.REPLICAS[op.replica],
            target=names[op.target],
            group=loads[op.target].group,
            requested_l=op.value,
            granted_l=prio[(op.replica, op.target)],
            fifo_granted_l=fifo[(op.replica, op.target)],
        )
        for op in sorted(claims, key=lambda o: (-loads[o.target].group, o.t_s, o.replica))
    ]
    conflicts = [ConflictEntry(kind=k, target=t, detail=d) for k, t, d in state.conflicts]
    for a in allocations:
        if a.granted_l != a.fifo_granted_l:
            conflicts.append(
                ConflictEntry(
                    kind="priority",
                    target=a.target,
                    detail=(
                        f"group {a.group} claim gets {a.granted_l} L "
                        f"(first-come would give {a.fifo_granted_l} L)"
                    ),
                )
            )
    if replan_on != merged_on:
        extra = sorted(merged_on - replan_on)
        conflicts.append(
            ConflictEntry(
                kind="guard",
                target=", ".join(extra),
                detail="override kept; re-plan sheds these instead to restore the margin",
            )
        )

    # 5. Presentation
    kw_full = kw_before
    final_kw = kw_replan
    horizon = min(
        TIMELINE_MAX_MIN,
        max(ttz_replan, ttz_before, (disp.eta_min or 0) + margin) + TIMELINE_STEP_MIN,
    )
    timeline = [
        FuelPoint(
            minute=m,
            no_shed_l=round(max(0.0, fuel - E.fuel_rate_lph(kw_full, rated) * m / 60), 1),
            plan_l=round(max(0.0, fuel - E.fuel_rate_lph(final_kw, rated) * m / 60), 1),
        )
        for m in range(0, math.ceil(horizon / TIMELINE_STEP_MIN) * TIMELINE_STEP_MIN + 1, 15)
    ]
    claimed = {c.edge for c in clusters if c.edge is not None}
    route_edges, naive_edges = set(disp.route.edges), set(naive.route.edges)

    def edge_state(e: int) -> EdgeState:
        if e in disp.blocked:
            return "blocked"
        return "rejected_claim" if e in claimed else "open"

    alerts = [
        AlertCluster(
            id=c.id,
            kind=c.kind,
            lat=round(c.lat, 6),
            lon=round(c.lon, 6),
            reports=len(c.reports),
            distinct_devices=c.distinct_devices,
            roles=c.roles,
            score=c.score,
            burst=c.burst,
            verified=c.score >= request.trust_threshold,
            naive_verified=len(c.reports) >= E.NAIVE_MIN_REPORTS,
            edge=EDGES[c.edge][2] if c.edge is not None else None,
        )
        for c in clusters
    ]
    filtered = sum(a.reports for a in alerts if not a.verified)
    noncritical_kept = sum(ld.kw for ld in loads if ld.group < 2 and ld.name in replan_on)
    status_after = beacon(ttz_replan, disp.eta_min, margin)
    total_bytes = sum(p.bytes for p in packets)
    total_json = sum(p.json_bytes for p in packets)

    def hm(minutes: float) -> str:
        return f"{int(minutes // 60)}h {int(minutes % 60):02d}m"

    eta_text = hm(disp.eta_min) if disp.eta_min is not None else "no route"
    summary = (
        f"Time-to-Zero {hm(ttz_before)} vs convoy ETA {eta_text}: {len(shed)} loads shed, "
        f"{len(alerts) - sum(a.verified for a in alerts)} of {len(alerts)} alert clusters "
        f"rejected, {len(packets)} packets total {total_bytes} B "
        f"({total_json} B as JSON); after sync Time-to-Zero is {hm(ttz_replan)} ({status_after})."
    )

    return PulseGridResult(
        beacon_before=beacon(ttz_before, disp.eta_min, margin),
        beacon_after=status_after,
        ttz_before_min=round(ttz_before, 1),
        ttz_plan_min=round(E.time_to_zero_min(fuel, E.load_kw(loads, plan_on), rated), 1),
        ttz_merged_min=round(ttz_merged, 1),
        ttz_replan_min=round(ttz_replan, 1),
        eta_min=disp.eta_min,
        naive_eta_min=naive.eta_min,
        target_min=None if target is None else round(target, 1),
        load_kw_before=kw_before,
        load_kw_plan=E.load_kw(loads, plan_on),
        load_kw_merged=E.load_kw(loads, merged_on),
        load_kw_replan=kw_replan,
        noncritical_kw_kept=noncritical_kept,
        loads=[
            LoadState(
                name=ld.name,
                kw=ld.kw,
                group=ld.group,
                on_plan=ld.name in plan_on,
                on_merged=ld.name in merged_on,
                on_replan=ld.name in replan_on,
            )
            for ld in loads
        ],
        fuel_timeline=timeline,
        alerts=alerts,
        reports_total=len(reports),
        reports_filtered=filtered,
        nodes=[GraphNode(id=i, label=n[0], lat=n[1], lon=n[2]) for i, n in enumerate(NODES)],
        edges=[
            GraphEdge(
                id=i,
                a=a,
                b=b,
                label=label,
                state=edge_state(i),
                on_route=i in route_edges,
                on_naive_route=i in naive_edges,
            )
            for i, (a, b, label) in enumerate(EDGES)
        ],
        route=route_info(disp.route, disp.eta_min, request.convoy_speed_kmh),
        naive_route=route_info(naive.route, naive.eta_min, request.convoy_speed_kmh),
        packets=packets,
        total_packet_bytes=total_bytes,
        total_json_bytes=total_json,
        conflicts=conflicts,
        allocations=allocations,
        reserve_available_l=available,
        merge_orders_checked=orders,
        converged=converged,
        state_hash=state_hash,
        summary=summary,
        cached=False,
    )


class PulseGridPipeline:
    kind: ClassVar[str] = "pulsegrid"
    steps: ClassVar[dict[str, str]] = {
        "validate": "Loading scenario",
        "analyze": "Trust filter, A* route, shedding plan, CRDT merge",
        "persist": "Caching result",
    }

    def run(
        self,
        request: PulseGridRequest,
        out_dir: Path,
        on_step: Callable[[str], None],
    ) -> PulseGridResult:
        on_step("validate")
        resolve_loads(request.loads)
        key = hashlib.sha256(
            json.dumps(request.model_dump(mode="json"), sort_keys=True).encode()
        ).hexdigest()[:16]
        cache_file = out_dir / f"{key}.json"
        if cache_file.is_file():
            payload = json.loads(cache_file.read_text(encoding="utf-8"))
            payload["cached"] = True
            return PulseGridResult.model_validate(payload)

        on_step("analyze")
        result = analyze(request)

        on_step("persist")
        cache_file.write_text(result.model_dump_json(indent=2), encoding="utf-8")
        return result
