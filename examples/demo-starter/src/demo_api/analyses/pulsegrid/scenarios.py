"""Built-in, deterministic PulseGrid data: Powiśle road graph, hospital loads, field reports.

Coordinates are approximate hand-placed points around Szpital Solec and the Vistula bridges
(Warsaw Powiśle); the graph is a bounded illustrative extract, not a surveyed OSM export.
"""

from demo_api.analyses.pulsegrid.models import (
    FieldReport,
    Load,
    ReporterRole,
    ReportKind,
    ScenarioName,
    TabletAction,
)

# (label, lat, lon); index = node id
NODES: list[tuple[str, float, float]] = [
    ("Baza paliw PCZK (Praga)", 52.2445, 21.0500),  # 0 depot
    ("Rondo Waszyngtona", 52.2397, 21.0563),  # 1
    ("Most Poniatowskiego – wsch.", 52.2372, 21.0475),  # 2
    ("Most Poniatowskiego – zach.", 52.2335, 21.0380),  # 3
    ("Most Świętokrzyski – wsch.", 52.2455, 21.0400),  # 4
    ("Most Świętokrzyski – zach.", 52.2420, 21.0300),  # 5
    ("Wybrzeże Kościuszkowskie / Tamka", 52.2385, 21.0335),  # 6
    ("Solec / Ludna", 52.2345, 21.0345),  # 7
    ("Szpital Solec", 52.2300, 21.0405),  # 8 hospital
    ("Most Łazienkowski – wsch.", 52.2215, 21.0545),  # 9
    ("Most Łazienkowski – zach.", 52.2190, 21.0440),  # 10
    ("Czerniakowska / Rozbrat", 52.2245, 21.0420),  # 11
    ("Wał Miedzeszyński / Saska Kępa", 52.2290, 21.0560),  # 12
    ("Most Gdański – wsch.", 52.2640, 21.0170),  # 13
    ("Most Gdański – zach.", 52.2605, 21.0060),  # 14
    ("Wisłostrada / Stare Miasto", 52.2500, 21.0175),  # 15
    ("Jagiellońska / Ratuszowa", 52.2560, 21.0290),  # 16
]
DEPOT = 0
HOSPITAL = 8

# (a, b, label); index = edge id (must stay < 32 for the 5-bit packet target field)
EDGES: list[tuple[int, int, str]] = [
    (0, 1, "Zieleniecka"),  # 0
    (0, 4, "Wybrzeże Szczecińskie"),  # 1
    (1, 2, "Al. Poniatowskiego (Praga)"),  # 2
    (2, 3, "Most Poniatowskiego"),  # 3
    (3, 7, "Wybrzeże Kościuszkowskie (podjazd)"),  # 4 flood-prone underpass
    (7, 8, "Solec"),  # 5
    (4, 5, "Most Świętokrzyski"),  # 6
    (5, 6, "Wybrzeże Kościuszkowskie"),  # 7
    (6, 7, "Tamka / Solec"),  # 8
    (1, 12, "Wał Miedzeszyński"),  # 9
    (12, 9, "Wał Miedzeszyński (płd.)"),  # 10
    (9, 10, "Most Łazienkowski"),  # 11
    (10, 11, "Czerniakowska"),  # 12
    (11, 8, "Solec (płd.)"),  # 13
    (0, 16, "Jagiellońska"),  # 14
    (16, 13, "Starzyńskiego"),  # 15
    (13, 14, "Most Gdański"),  # 16
    (14, 15, "Wisłostrada (płn.)"),  # 17
    (15, 5, "Wisłostrada"),  # 18
]

DEFAULT_LOADS: list[Load] = [
    Load(name="OIOM", kw=55, group=2),
    Load(name="Blok operacyjny", kw=45, group=2),
    Load(name="Oświetlenie ewakuacyjne", kw=5, group=2),
    Load(name="SOR", kw=40, group=1),
    Load(name="Laboratorium", kw=20, group=1),
    Load(name="Apteka – chłodnie", kw=10, group=1),
    Load(name="HVAC ogólne", kw=60, group=0),
    Load(name="Windy", kw=20, group=0),
    Load(name="Kuchnia", kw=20, group=0),
    Load(name="Administracja / IT", kw=15, group=0),
    Load(name="Pralnia", kw=10, group=0),
]

PLAN_T_S = 1500
"""Decision time (s since outage start) at which HQ and Maszynownia stamp their plan ops."""


def edge_midpoint(edge_id: int) -> tuple[float, float]:
    a, b, _ = EDGES[edge_id]
    return (NODES[a][1] + NODES[b][1]) / 2, (NODES[a][2] + NODES[b][2]) / 2


def reports_at(
    prefix: str,
    edge_id: int,
    entries: list[tuple[int, ReporterRole, str]],
    kind: ReportKind,
) -> list[FieldReport]:
    """Reports scattered deterministically (<= ~40 m) around an edge midpoint."""
    lat, lon = edge_midpoint(edge_id)
    out = []
    for i, (t_s, role, device) in enumerate(entries):
        d_lat = ((i * 7) % 5 - 2) * 0.00007
        d_lon = ((i * 3) % 5 - 2) * 0.00009
        out.append(
            FieldReport(
                id=f"{prefix}{i + 1:02d}",
                t_s=t_s,
                lat=round(lat + d_lat, 6),
                lon=round(lon + d_lon, 6),
                kind=kind,
                role=role,
                device=device,
            )
        )
    return out


def bot_burst(prefix: str, edge_id: int, start_s: int, count: int, gap_s: int) -> list[FieldReport]:
    """Coordinated fake reports: many fresh 'citizen' devices within seconds of each other."""
    entries: list[tuple[int, ReporterRole, str]] = [
        (start_s + i * gap_s, "citizen", f"{prefix}-dev{i:02d}") for i in range(count)
    ]
    return reports_at(prefix, edge_id, entries, "bridge_damage")


def real_flood(prefix: str = "fl", edge_id: int = 4) -> list[FieldReport]:
    """Mixed-role reports of the true underpass flood, including one device posting twice."""
    return reports_at(
        prefix,
        edge_id,
        [
            (720, "citizen", "c-101"),
            (780, "citizen", "c-101"),
            (900, "citizen", "c-102"),
            (1080, "police", "p-07"),
            (1140, "sensor", "s-wisla-3"),
        ],
        "flood",
    )


def stray_fire() -> list[FieldReport]:
    return [
        FieldReport(
            id="fi01",
            t_s=1000,
            lat=52.2290,
            lon=21.0120,
            kind="fire",
            role="citizen",
            device="c-220",
        )
    ]


def scenario_reports(name: ScenarioName) -> list[FieldReport]:
    if name == "blackout_90s":
        return real_flood() + bot_burst("sp", 6, 1260, 12, 7) + stray_fire()
    if name == "spam_wave":
        return real_flood() + bot_burst("sp", 6, 1260, 12, 7) + bot_burst("sq", 11, 1290, 9, 6)
    if name == "citizen_only_flood":
        return reports_at(
            "cf",
            4,
            [(700, "citizen", "c-301"), (1000, "citizen", "c-302"), (1300, "citizen", "c-303")],
            "flood",
        )
    return []


def scenario_actions(name: ScenarioName) -> list[TabletAction]:
    reservations = [
        TabletAction(replica="maszynownia", t_s=1200, action="stock", liters=50),
        TabletAction(
            replica="maszynownia", t_s=1560, action="reserve", target="Laboratorium", liters=200
        ),
        TabletAction(replica="oiom", t_s=1620, action="reserve", target="OIOM", liters=250),
    ]
    if name == "quiet_night":
        return reservations
    return [
        *reservations,
        TabletAction(replica="oiom", t_s=1800, action="load_on", target="Windy"),
    ]
