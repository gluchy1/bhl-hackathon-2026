"""Request, result, and job models for the PulseGrid analysis."""

from typing import Literal

from pydantic import BaseModel, Field

from demo_api.models import JobBase

ScenarioName = Literal["blackout_90s", "spam_wave", "citizen_only_flood", "quiet_night"]
ReportKind = Literal["flood", "road_blocked", "bridge_damage", "fire"]
ReporterRole = Literal["citizen", "police", "fire_brigade", "utility", "sensor"]
Replica = Literal["hq", "maszynownia", "oiom"]
TabletActionKind = Literal["load_on", "load_off", "reserve", "stock"]
BeaconStatus = Literal["safe", "thin", "critical", "no_route"]
EdgeState = Literal["open", "blocked", "rejected_claim"]
ConflictKind = Literal["lww", "guard", "priority"]


class Load(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    kw: float = Field(ge=0, le=5000)
    group: int = Field(
        ge=0, le=2, description="PN-HD 60364-7-710 medical group; group 2 is never shed"
    )


class FieldReport(BaseModel):
    id: str = Field(min_length=1, max_length=24)
    t_s: int = Field(ge=0, le=7 * 86400, description="Seconds since outage start")
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)
    kind: ReportKind
    role: ReporterRole
    device: str = Field(min_length=1, max_length=24)


class TabletAction(BaseModel):
    replica: Replica
    t_s: int = Field(ge=0, le=7 * 86400)
    action: TabletActionKind
    target: str = Field("", max_length=40, description="Load name (empty for stock)")
    liters: int = Field(0, ge=-30000, le=30000)


class PulseGridRequest(BaseModel):
    scenario: ScenarioName = Field(
        "blackout_90s", description="Built-in field reports and tablet actions"
    )
    fuel_l: float = Field(440, ge=0, le=50000, description="Diesel in the main tank now")
    generator_rated_kw: float = Field(400, gt=0, le=5000)
    dispatch_delay_min: int = Field(
        300, ge=0, le=2880, description="Minutes until the fuel convoy leaves the depot"
    )
    convoy_speed_kmh: float = Field(20, ge=3, le=90)
    safety_margin_min: int = Field(60, ge=0, le=600)
    trust_threshold: float = Field(1.0, ge=0.1, le=10)
    reserve_fuel_l: int = Field(300, ge=0, le=60000, description="Reserve tank for ward gensets")
    loads: list[Load] | None = Field(None, description="Facility loads; default hospital if null")
    reports: list[FieldReport] | None = Field(None, description="Overrides scenario reports")
    tablet_actions: list[TabletAction] | None = Field(
        None, description="Overrides scenario tablet actions"
    )


class LoadState(BaseModel):
    name: str
    kw: float
    group: int
    on_plan: bool = Field(description="On after the solver's shedding plan")
    on_merged: bool = Field(description="On after merging every tablet's offline edits")
    on_replan: bool = Field(description="On after re-planning around human overrides")


class FuelPoint(BaseModel):
    minute: int
    no_shed_l: float
    plan_l: float


class AlertCluster(BaseModel):
    id: str
    kind: ReportKind
    lat: float
    lon: float
    reports: int
    distinct_devices: int
    roles: list[ReporterRole]
    score: float
    burst: bool
    verified: bool
    naive_verified: bool = Field(description="Baseline rule: >= 3 reports")
    edge: str | None


class GraphNode(BaseModel):
    id: int
    label: str
    lat: float
    lon: float


class GraphEdge(BaseModel):
    id: int
    a: int
    b: int
    label: str
    state: EdgeState
    on_route: bool
    on_naive_route: bool


class RouteInfo(BaseModel):
    found: bool
    nodes: list[int]
    labels: list[str]
    km: float
    drive_min: float
    eta_min: float | None
    nodes_expanded: int


class Packet(BaseModel):
    replica: Replica
    ops: int
    bytes: int
    json_bytes: int
    hex: str
    base45: str
    qr_version: int = Field(description="Smallest QR version (alphanumeric, ECC M) that fits")
    roundtrip_ok: bool


class ConflictEntry(BaseModel):
    kind: ConflictKind
    target: str
    detail: str


class Allocation(BaseModel):
    replica: Replica
    target: str
    group: int
    requested_l: int
    granted_l: int
    fifo_granted_l: int


class PulseGridResult(BaseModel):
    beacon_before: BeaconStatus
    beacon_after: BeaconStatus
    ttz_before_min: float
    ttz_plan_min: float
    ttz_merged_min: float
    ttz_replan_min: float
    eta_min: float | None
    naive_eta_min: float | None
    target_min: float | None
    load_kw_before: float
    load_kw_plan: float
    load_kw_merged: float
    load_kw_replan: float
    noncritical_kw_kept: float
    loads: list[LoadState]
    fuel_timeline: list[FuelPoint]
    alerts: list[AlertCluster]
    reports_total: int
    reports_filtered: int
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    route: RouteInfo
    naive_route: RouteInfo
    packets: list[Packet]
    total_packet_bytes: int
    total_json_bytes: int
    conflicts: list[ConflictEntry]
    allocations: list[Allocation]
    reserve_available_l: int
    merge_orders_checked: int
    converged: bool
    state_hash: str
    summary: str
    cached: bool = Field(description="True when served from disk cache under data/processed/")


class PulseGridJob(JobBase):
    request: PulseGridRequest
    result: PulseGridResult | None = None
