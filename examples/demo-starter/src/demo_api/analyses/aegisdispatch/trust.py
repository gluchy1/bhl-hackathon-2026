from dataclasses import dataclass

from .models import DispatchCluster
from .routing import distance_m


@dataclass(frozen=True)
class Report:
    road_id: int
    source: str
    second: int
    lat: float
    lon: float
    field_verified: bool = False


def assess(reports: list[Report]) -> list[DispatchCluster]:
    groups: dict[int, list[list[Report]]] = {}
    for report in sorted(
        reports, key=lambda r: (r.road_id, r.second, r.source, r.lat, r.lon, r.field_verified)
    ):
        road_groups = groups.setdefault(report.road_id, [])
        for group in reversed(road_groups):
            anchor = group[0]
            if (
                report.second - anchor.second <= 120
                and distance_m(anchor.lat, anchor.lon, report.lat, report.lon) <= 90
            ):
                group.append(report)
                break
        else:
            road_groups.append([report])

    clusters = []
    for road_id, road_groups in groups.items():
        for group in road_groups:
            citizens = [r for r in group if not r.field_verified]
            citizen_sources = {r.source for r in citizens}
            burst_sources = {
                r.source
                for i in range(len(citizens) - 3)
                if citizens[i + 3].second - citizens[i].second <= 2
                for r in citizens[i : i + 4]
            }
            sources = {r.source for r in group}
            verified = len({r.source for r in group if r.field_verified})
            score = 4 * verified + len(citizen_sources - burst_sources)
            clusters.append(
                DispatchCluster(
                    road_id=road_id,
                    report_count=len(group),
                    unique_sources=len(sources),
                    duplicates=len(group) - len(sources),
                    burst_sources=len(burst_sources),
                    field_verified=bool(verified),
                    score=score,
                    confirmed=score >= 3,
                )
            )
    return clusters
