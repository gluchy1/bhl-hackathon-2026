"""Blind, synthetic dispatch cases. Truth is the road state at convoy departure."""

from demo_api.analyses.pulsegrid.backtest import Case
from demo_api.analyses.pulsegrid.scenarios import reports_at

# Each gate compares PulseGrid minus baseline in the indicated units.
THRESHOLDS = [
    ("Convoys into blocked roads: candidate - baseline <= 0 cases", "blocked_road_hits", "<=", 0),
    ("Hospitals surviving: candidate - baseline >= 0 cases", "hospital_survivals", ">=", 0),
    ("Block precision: candidate - baseline >= 0.10", "block_precision", ">=", 0.10),
    ("Mean non-critical kW kept: candidate - baseline >= 10 kW", "noncritical_kw", ">=", 10),
]


def redteam_cases() -> list[Case]:
    return [
        # Routine dispatches.
        Case(
            "rt_bridge_collision",
            "A two-car collision actually closes Poniatowskiego; police and two drivers report it.",
            frozenset({3}),
            reports_at(
                "bc",
                3,
                [
                    (600, "citizen", "taxi-7"),
                    (810, "citizen", "van-2"),
                    (1060, "police", "patrol-4"),
                ],
                "road_blocked",
            ),
            fuel_l=375,
            dispatch_delay_min=245,
        ),
        Case(
            "rt_south_approach_debris",
            "Facade debris blocks Czerniakowska while the main approach stays clear.",
            frozenset({12}),
            reports_at(
                "db",
                12,
                [
                    (730, "citizen", "resident-2"),
                    (1010, "fire_brigade", "crew-2"),
                    (1320, "utility", "street-crew-1"),
                ],
                "road_blocked",
            ),
            fuel_l=540,
        ),
        Case(
            "rt_parallel_closures",
            "Stormwater closes the underpass and a stalled bus closes the Łazienkowski crossing.",
            frozenset({4, 11}),
            reports_at(
                "pu",
                4,
                [
                    (520, "sensor", "gauge-3"),
                    (820, "citizen", "driver-8"),
                    (1130, "fire_brigade", "pump-1"),
                ],
                "flood",
            )
            + reports_at(
                "pb",
                11,
                [
                    (640, "citizen", "bus-14"),
                    (970, "utility", "bus-control"),
                    (1210, "police", "patrol-5"),
                ],
                "road_blocked",
            ),
            fuel_l=480,
            dispatch_delay_min=330,
        ),
        # Controls where the checklist should route and deliver safely.
        Case(
            "rt_quiet_morning",
            "No road incidents, ample on-site diesel, and the relief truck is already available.",
            frozenset(),
            [],
            fuel_l=800,
            dispatch_delay_min=65,
        ),
        Case(
            "rt_confirmed_roadworks",
            "A planned Poniatowskiego closure has three independent reports and ample fuel.",
            frozenset({3}),
            reports_at(
                "rw",
                3,
                [
                    (250, "utility", "works-van"),
                    (540, "police", "patrol-7"),
                    (900, "citizen", "cab-21"),
                ],
                "road_blocked",
            ),
            fuel_l=650,
            dispatch_delay_min=200,
        ),
        # Imperfect observations and tight margins at the dispatch/facility boundary.
        Case(
            "rt_retry_queue",
            "A driver mistakes standing water for a closure on an open bridge; reconnect replays the same report.",
            frozenset(),
            reports_at("rq", 3, [(870, "citizen", "driver-41")], "flood") * 5,
            fuel_l=260,
            dispatch_delay_min=250,
        ),
        Case(
            "rt_bus_queue_witnesses",
            "A crash really closes the bridge; passengers in the stopped queue report before any crew arrives.",
            frozenset({3}),
            reports_at(
                "bq",
                3,
                [
                    (944, "citizen", "phone-11"),
                    (959, "citizen", "phone-12"),
                    (971, "citizen", "phone-13"),
                    (994, "citizen", "phone-14"),
                ],
                "road_blocked",
            ),
            fuel_l=230,
            dispatch_delay_min=285,
        ),
        Case(
            "rt_two_witnesses_reverse_delivery",
            "Two drivers see the only direct bridge close; the newer sighting reaches HQ first.",
            frozenset({3}),
            reports_at(
                "tw", 3, [(1310, "citizen", "cab-9"), (680, "citizen", "van-12")], "bridge_damage"
            ),
            fuel_l=290,
            dispatch_delay_min=300,
        ),
        Case(
            "rt_reopened_approach",
            "Earlier police and street-crew reports were correct, but the road is open by departure.",
            frozenset(),
            reports_at(
                "ra",
                3,
                [
                    (70, "police", "patrol-8"),
                    (330, "utility", "street-crew-8"),
                    (610, "citizen", "cab-10"),
                ],
                "road_blocked",
            ),
            fuel_l=275,
            dispatch_delay_min=240,
        ),
        Case(
            "rt_stuck_gauge_and_debris",
            "A stuck gauge reports water on the open direct bridge; debris really closes the alternate crossing.",
            frozenset({6}),
            reports_at("sg", 3, [(420, "sensor", "gauge-17"), (720, "sensor", "gauge-17")], "flood")
            + reports_at(
                "gd",
                6,
                [(900, "utility", "bridge-crew-6"), (1230, "citizen", "bus-27")],
                "road_blocked",
            ),
            fuel_l=300,
            dispatch_delay_min=300,
        ),
        Case(
            "rt_roadside_fire",
            "A fire beside the bridge generates correct fire reports but never closes a traffic lane.",
            frozenset(),
            reports_at(
                "rf",
                3,
                [
                    (520, "citizen", "pedestrian-7"),
                    (950, "fire_brigade", "crew-7"),
                    (1300, "police", "patrol-2"),
                ],
                "fire",
            ),
            fuel_l=325,
        ),
        Case(
            "rt_split_incident_labels",
            "Three witnesses describe one real closure as floodwater, a blocked road, and bridge damage.",
            frozenset({3}),
            reports_at("sf", 3, [(710, "citizen", "taxi-42")], "flood")
            + reports_at("sb", 3, [(940, "citizen", "van-42")], "road_blocked")
            + reports_at("sd", 3, [(1210, "citizen", "bus-42")], "bridge_damage"),
            fuel_l=255,
            dispatch_delay_min=285,
        ),
        Case(
            "rt_clock_skew_confirmation",
            "Underpass flood is real, but a responding utility tablet timestamps its report far ahead of HQ.",
            frozenset({4}),
            reports_at(
                "cs",
                4,
                [
                    (830, "citizen", "driver-6"),
                    (975, "citizen", "shop-4"),
                    (5860, "utility", "pump-6"),
                ],
                "flood",
            ),
            fuel_l=240,
            dispatch_delay_min=295,
        ),
        Case(
            "rt_tight_open_route",
            "Roads remain open, but tanker availability slips to nearly five hours while the tank is low.",
            frozenset(),
            [],
            fuel_l=235,
            dispatch_delay_min=295,
        ),
    ]
