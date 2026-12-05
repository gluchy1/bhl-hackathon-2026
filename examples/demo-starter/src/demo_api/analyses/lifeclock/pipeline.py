"""LifeClock Pro + Convoy Link: survival twin, verified convoy delay, load-shedding solver,
two-tablet CRDT fuel reservation and a compact QR payload. Fully deterministic and offline."""

from collections.abc import Callable
from pathlib import Path
from typing import ClassVar

from demo_api.analyses.lifeclock import codec
from demo_api.analyses.lifeclock.crdt import (
    CONSUMERS,
    ReplicaState,
    Reservation,
    allocate,
    allocate_lww,
)
from demo_api.analyses.lifeclock.models import (
    AuditEntry,
    LifeClockRequest,
    LifeClockResult,
    LoadRow,
    Payload,
    RoadAlert,
    Scenario,
    ShedItem,
    SurvivalPlan,
    SyncOp,
    SyncOutcome,
    TimelinePoint,
)
from demo_api.analyses.lifeclock.survival import (
    SOLEC_GENSET,
    SOLEC_LOADS,
    Plan,
    group2_kw,
    optimize,
    simulate,
    status_of,
)

REQUIRED_SOURCES = 2
OIOM_WRITE_S = 100
FACILITY_ID = 1  # Szpital Solec


def hm(minutes: int) -> str:
    return f"{minutes // 60}h {minutes % 60:02d}m"


class LifeClockPipeline:
    kind: ClassVar[str] = "lifeclock"
    steps: ClassVar[dict[str, str]] = {
        "simulate": "Simulating Time-to-Zero beacon",
        "alert": "Verifying road alert, shifting convoy ETA",
        "optimize": "Optimizing survival plan (Group 2 protected)",
        "sync": "Merging offline tablets (CRDT)",
        "encode": "Encoding compact sync payload",
    }

    def run(
        self,
        request: LifeClockRequest,
        out_dir: Path,
        on_step: Callable[[str], None],
    ) -> LifeClockResult:
        loads = SOLEC_LOADS
        genset = SOLEC_GENSET
        g2 = group2_kw(loads)
        full_kw = sum(load.kw for load in loads)

        on_step("simulate")
        baseline = _scenario(
            "Beacon", request.convoy_eta_min, full_kw, g2, request, request.safety_margin_min
        )

        on_step("alert")
        alert = _road_alert(request)
        degraded = _scenario(
            "After road alert", alert.eta_after_min, full_kw, g2, request, request.safety_margin_min
        )

        on_step("optimize")
        plan = optimize(
            loads,
            eta_min=alert.eta_after_min,
            margin_min=request.safety_margin_min,
            fuel_l=request.fuel_l,
            battery_kwh=request.battery_kwh,
            genset=genset,
        )
        optimized = _scenario(
            "Survival plan",
            alert.eta_after_min,
            plan.load_kw,
            g2,
            request,
            request.safety_margin_min,
        )
        plan_view = _plan_view(plan, g2, full_kw, degraded.ttz_min, optimized.ttz_min)

        on_step("sync")
        machine, oiom, ops = _offline_tablets(request)
        state = machine.merge(oiom)
        order_independent = (
            state.canonical() == oiom.merge(machine).canonical() == state.merge(state).canonical()
        )
        sync = _sync_outcome(request, state, ops, order_independent)

        on_step("encode")
        payload = _payload(alert, plan, optimized, sync, state)

        shed_keys = {s.key for s in plan.shed}
        rows = [
            LoadRow(
                key=load.key,
                name=load.name,
                tier=load.tier,
                kw=load.kw,
                utility=load.utility,
                shed=load.key in shed_keys,
            )
            for load in loads
        ]
        summary = (
            f"Time-to-Zero {hm(baseline.ttz_min)} vs convoy {hm(baseline.eta_min)}; "
            f"after the alert the convoy is {hm(alert.eta_after_min)} away. The plan sheds "
            f"{len(plan.shed)} loads and extends OIOM to {hm(optimized.ttz_min)}."
        )
        return LifeClockResult(
            baseline=baseline,
            alert=alert,
            degraded=degraded,
            optimized=optimized,
            plan=plan_view,
            loads=rows,
            sync=sync,
            payload=payload,
            summary=summary,
        )


def _scenario(
    label: str,
    eta_min: int,
    load_kw: float,
    g2: float,
    request: LifeClockRequest,
    margin_min: int,
) -> Scenario:
    sim = simulate(load_kw, g2, request.fuel_l, request.battery_kwh, SOLEC_GENSET)
    ttz = round(sim.ttz_min)
    gap = ttz - eta_min
    return Scenario(
        label=label,
        eta_min=eta_min,
        ttz_min=ttz,
        gap_min=gap,
        status=status_of(gap, margin_min),
        load_kw=round(load_kw, 1),
        burn_lph=round(sim.burn_lph, 1),
        fuel_out_min=round(sim.fuel_out_min),
        timeline=[
            TimelinePoint(
                t_min=round(p.t_min, 1),
                fuel_l=round(p.fuel_l, 1),
                battery_kwh=round(p.battery_kwh, 2),
                load_kw=round(p.load_kw, 1),
                source=p.source,
            )
            for p in sim.points
        ],
    )


def _road_alert(request: LifeClockRequest) -> RoadAlert:
    accepted = request.alert_sources >= REQUIRED_SOURCES and request.alert_delay_min > 0
    after = request.convoy_eta_min + (request.alert_delay_min if accepted else 0)
    if accepted:
        text = (
            f"Wisła flood closes the Powiśle bridge: {request.alert_sources} independent reports "
            f"verified, convoy delayed +{hm(request.alert_delay_min)}."
        )
    elif request.alert_delay_min == 0:
        text = "No road disruption reported; convoy ETA unchanged."
    else:
        text = (
            f"Road alert held back: {request.alert_sources} of {REQUIRED_SOURCES} required "
            "independent reports. Convoy ETA unchanged until verified."
        )
    return RoadAlert(
        accepted=accepted,
        sources=request.alert_sources,
        required_sources=REQUIRED_SOURCES,
        delay_min=request.alert_delay_min,
        eta_before_min=request.convoy_eta_min,
        eta_after_min=after,
        text=text,
    )


def _plan_view(
    plan: Plan, g2: float, full_kw: float, before_ttz: int, after_ttz: int
) -> SurvivalPlan:
    retained = (
        100.0 * (plan.utility_total - plan.utility_lost) / plan.utility_total
        if plan.utility_total
        else 100.0
    )
    return SurvivalPlan(
        shed=[ShedItem(key=s.key, name=s.name, kw=s.kw, utility=s.utility) for s in plan.shed],
        kept=[k.name for k in plan.kept],
        group2_kw=g2,
        load_before_kw=full_kw,
        load_after_kw=round(plan.load_kw, 1),
        ttz_before_min=before_ttz,
        ttz_after_min=after_ttz,
        extension_min=after_ttz - before_ttz,
        target_min=round(plan.target_min),
        utility_lost=plan.utility_lost,
        utility_total=plan.utility_total,
        utility_retained_pct=round(retained, 1),
        feasible=plan.feasible,
        subsets_searched=plan.searched,
        group2_intact=all(s.tier == "sheddable" for s in plan.shed),
    )


def _offline_tablets(
    request: LifeClockRequest,
) -> tuple[ReplicaState, ReplicaState, list[SyncOp]]:
    """HQ seeds the pool, then two tablets diverge offline and are merged afterwards."""
    hq = ReplicaState()
    hq.ledger.deposit("hq", request.pool_l)
    ops = [SyncOp(replica="hq", t_s=0, op="deposit", detail=f"pool +{request.pool_l} L")]

    machine = hq.copy()
    oiom = hq.copy()
    machine_ts = OIOM_WRITE_S + request.machine_written_after_s

    oiom.reservations.reserve(Reservation("oiom", request.oiom_reserve_l, (OIOM_WRITE_S, "oiom")))
    oiom.ledger.dispense("oiom", request.dispensed_l)
    machine.reservations.reserve(
        Reservation("machine_room", request.machine_reserve_l, (machine_ts, "maszynownia"))
    )
    machine.ledger.dispense("maszynownia", request.dispensed_l)
    ops += [
        SyncOp(
            replica="oiom",
            t_s=OIOM_WRITE_S,
            op="reserve",
            detail=f"OIOM generator feed {request.oiom_reserve_l} L",
        ),
        SyncOp(
            replica="oiom",
            t_s=OIOM_WRITE_S,
            op="dispense",
            detail=f"-{request.dispensed_l} L day tank",
        ),
        SyncOp(
            replica="maszynownia",
            t_s=machine_ts,
            op="reserve",
            detail=f"Maszynownia HVAC & boilers {request.machine_reserve_l} L",
        ),
        SyncOp(
            replica="maszynownia",
            t_s=machine_ts,
            op="dispense",
            detail=f"-{request.dispensed_l} L boiler tank",
        ),
    ]
    return machine, oiom, ops


def _sync_outcome(
    request: LifeClockRequest, state: ReplicaState, ops: list[SyncOp], order_independent: bool
) -> SyncOutcome:
    grants = allocate(state)
    lww = {g.consumer: g for g in allocate_lww(state)}
    audit = []
    for g in grants:
        consumer = CONSUMERS[g.consumer]
        naive = lww[g.consumer].granted_l
        if g.granted_l == g.requested_l:
            verdict = "Served in full" + (
                f"; naive LWW would have short-changed it by {g.requested_l - naive} L"
                if naive < g.requested_l
                else ""
            )
        elif g.granted_l == 0:
            verdict = "Starved: higher-priority needs consumed the pool"
        else:
            verdict = f"Reduced by {g.requested_l - g.granted_l} L to protect Group 2"
        audit.append(
            AuditEntry(
                consumer=g.consumer,
                label=consumer.label,
                priority_class=consumer.priority_class,
                stamp_s=g.stamp[0],
                replica=g.stamp[1],
                requested_l=g.requested_l,
                granted_l=g.granted_l,
                lww_granted_l=naive,
                verdict=verdict,
            )
        )
    by_key = {g.consumer: g for g in grants}
    oiom = by_key.get("oiom")
    oiom_ok = oiom is not None and oiom.granted_l == oiom.requested_l
    lww_oiom = lww.get("oiom")
    lww_ok = lww_oiom is not None and lww_oiom.granted_l == lww_oiom.requested_l
    requested_total = sum(g.requested_l for g in grants)
    summary = (
        f"{requested_total} L requested against {max(state.ledger.value, 0)} L in the pool. "
        + ("OIOM served in full." if oiom_ok else "OIOM could not be served in full.")
    )
    return SyncOutcome(
        ops=ops,
        pool_l=request.pool_l,
        ledger_l=state.ledger.value,
        requested_total_l=requested_total,
        audit=audit,
        order_independent=order_independent,
        oiom_protected=oiom_ok,
        lww_oiom_protected=lww_ok,
        summary=summary,
    )


def _payload(
    alert: RoadAlert, plan: Plan, optimized: Scenario, sync: SyncOutcome, state: ReplicaState
) -> Payload:
    flags = (
        (codec.FLAG_ALERT if alert.accepted else 0)
        | (codec.FLAG_FEASIBLE if plan.feasible else 0)
        | (codec.FLAG_G2_SERVED if sync.oiom_protected else 0)
    )
    sheddable = [load for load in SOLEC_LOADS if load.tier == "sheddable"]
    shed_keys = {s.key for s in plan.shed}
    mask = sum(1 << i for i, load in enumerate(sheddable) if load.key in shed_keys)
    summary = codec.Summary(
        flags=flags,
        facility_id=FACILITY_ID,
        eta_min=alert.eta_after_min,
        ttz_min=optimized.ttz_min,
        shed_mask=mask,
        grants=tuple(allocate(state)),
        state=state,
    )
    data = codec.encode(summary)
    text = codec.base45_encode(data)
    decoded = codec.decode(codec.base45_decode(text))
    roundtrip = (
        decoded.flags == flags
        and decoded.eta_min == summary.eta_min
        and decoded.ttz_min == summary.ttz_min
        and decoded.shed_mask == mask
        and decoded.grants == summary.grants
        and decoded.state.merge(state).canonical() == state.canonical()
    )
    json_bytes = codec.json_equivalent_bytes(summary)
    version = codec.qr_version(len(text))
    return Payload(
        hex=data.hex(" "),
        base45=text,
        size_bytes=len(data),
        json_equivalent_bytes=json_bytes,
        reduction_pct=round(100.0 * (1 - len(data) / json_bytes), 1),
        qr_version=version,
        qr_modules=17 + 4 * version if version else None,
        encoding="Base45 (RFC 9285), QR alphanumeric mode, ECC M",
        roundtrip_ok=roundtrip,
    )
