from collections.abc import Callable
from pathlib import Path
from typing import ClassVar

from .courier import blocked_roads, decode, describe, encode, merge
from .models import AegisDispatchRequest, AegisDispatchResult, RoadUpdate
from .routing import find_route
from .scenario import DETOUR, FLOOD, MAP, burst, report
from .trust import assess


class AegisDispatchPipeline:
    kind: ClassVar[str] = "aegisdispatch"
    steps: ClassVar[dict[str, str]] = {
        "trust": "Scoring incident reports",
        "route": "Routing on the local street graph",
        "courier": "Packing and merging road updates",
    }

    def run(
        self,
        request: AegisDispatchRequest,
        out_dir: Path,
        on_step: Callable[[str], None],
    ) -> AegisDispatchResult:
        on_step("trust")
        reports = [
            *burst(DETOUR, request.burst_reports),
            report(FLOOD, "resident", 8),
            report(FLOOD, "field-crew", 13, field=True),
        ]
        if request.scenario == "no_detour":
            reports.append(report(DETOUR, "second-field-crew", 19, field=True))
        clusters = assess(reports)

        on_step("route")
        dispatch = merge(
            RoadUpdate(
                road_id=c.road_id,
                blocked=True,
                authority=1 if c.field_verified else 0,
                replica=1,
                clock=clock,
            )
            for clock, c in enumerate(clusters, start=1)
            if c.confirmed
        )
        receiver = [
            RoadUpdate(road_id=u.road_id, blocked=False, authority=0, replica=2, clock=u.clock + 1)
            for u in dispatch
        ]
        initial = find_route(MAP, set())
        assert initial is not None, "The exercise needs an initial route"
        dispatch_route = find_route(MAP, blocked_roads(dispatch))
        receiver_route = find_route(MAP, blocked_roads(receiver))

        on_step("courier")
        packet = encode(dispatch)
        merged = merge(receiver, decode(packet, {road.id for road in MAP.roads}))
        return AegisDispatchResult(
            map=MAP,
            reports_received=len(reports),
            clusters=clusters,
            initial_route=initial,
            dispatch_updates=dispatch,
            dispatch_route=dispatch_route,
            receiver_updates=receiver,
            receiver_route=receiver_route,
            merged_updates=merged,
            merged_route=find_route(MAP, blocked_roads(merged)),
            courier=describe(packet, dispatch),
        )
