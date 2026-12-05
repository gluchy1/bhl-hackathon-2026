from math import ceil

from .models import DispatchMap, DispatchNode, DispatchRoad
from .routing import distance_m
from .trust import Report

FLOOD = 5
DETOUR = 9

# Two driving corridors, simplified from OpenStreetMap (ODbL), Warsaw Powiśle.
# https://api.openstreetmap.org/api/0.6/map?bbox=21.0280,52.2278,21.0410,52.2380
# Endpoint is the junction beside the former Szpital Solec, not an active ER.
NODES = [
    DispatchNode(id="tides", label="The Tides", lat=52.2329944, lon=21.0395291),
    DispatchNode(id="riverside", label="Wioślarska / Ludna", lat=52.2336627, lon=21.0389882),
    DispatchNode(id="junction", label="Ludna / Solec", lat=52.2327155, lon=21.0377243),
    DispatchNode(id="south_solec", label="Solec (południe)", lat=52.2330266, lon=21.0370979),
    DispatchNode(id="viaduct", label="Solec / Al. 3 Maja", lat=52.2341393, lon=21.0348986),
    DispatchNode(id="north_solec", label="Solec (północ)", lat=52.2355039, lon=21.0320844),
    DispatchNode(id="okrag", label="Ludna / Okrąg", lat=52.2314404, lon=21.0357623),
    DispatchNode(id="west_ludna", label="Ludna / Kruczkowskiego", lat=52.2302100, lon=21.0307211),
    DispatchNode(
        id="kruczkowskiego", label="Kruczkowskiego / Al. 3 Maja", lat=52.2333517, lon=21.0311627
    ),
    DispatchNode(id="red_cross", label="Czerwonego Krzyża", lat=52.2351345, lon=21.0294048),
    DispatchNode(id="hospital", label="Dawny Szpital Solec", lat=52.2359020, lon=21.0310001),
]
NODE = {node.id: node for node in NODES}
SPEED_MPS = 30 / 3.6


def _road(id_: int, label: str, a: str, b: str, *, two_way: bool = True) -> DispatchRoad:
    start, end = NODE[a], NODE[b]
    return DispatchRoad(
        id=id_,
        label=label,
        start=a,
        end=b,
        seconds=ceil(distance_m(start.lat, start.lon, end.lat, end.lon) / SPEED_MPS),
        two_way=two_way,
    )


MAP = DispatchMap(
    nodes=NODES,
    roads=[
        _road(1, "Wioślarska", "tides", "riverside", two_way=False),
        _road(2, "Ludna przy Wiśle", "riverside", "junction"),
        _road(3, "Solec (południe)", "junction", "south_solec"),
        _road(4, "Ludna przy Okrąg", "junction", "okrag"),
        _road(FLOOD, "Solec pod Al. 3 Maja", "south_solec", "viaduct"),
        _road(6, "Solec (północ)", "viaduct", "north_solec", two_way=False),
        _road(7, "Plac Zofii Wóycickiej", "north_solec", "hospital", two_way=False),
        _road(8, "Ludna (zachód)", "okrag", "west_ludna"),
        _road(DETOUR, "Kruczkowskiego (południe)", "west_ludna", "kruczkowskiego", two_way=False),
        _road(10, "Kruczkowskiego (północ)", "kruczkowskiego", "red_cross", two_way=False),
        _road(11, "Czerwonego Krzyża", "red_cross", "hospital"),
    ],
    origin="tides",
    hospital="hospital",
    max_speed_mps=SPEED_MPS,
)
ROAD = {road.id: road for road in MAP.roads}


def report(
    road_id: int, source: str, second: int, *, field: bool = False, offset: float = 0
) -> Report:
    road = ROAD[road_id]
    a, b = NODE[road.start], NODE[road.end]
    return Report(road_id, source, second, (a.lat + b.lat) / 2 + offset, (a.lon + b.lon) / 2, field)


def burst(road_id: int, count: int) -> list[Report]:
    return [
        report(road_id, f"account-{i % 6}", i % 3, offset=(i % 7 - 3) * 0.00001)
        for i in range(count)
    ]
