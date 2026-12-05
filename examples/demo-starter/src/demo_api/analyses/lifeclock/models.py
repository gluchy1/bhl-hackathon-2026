"""Request, result, and job models for the LifeClock Pro + Convoy Link analysis.

Every request field has a default: an empty `POST` body replays the full 90 s hospital scenario.
"""

from typing import Literal

from pydantic import BaseModel, Field

from demo_api.models import JobBase

Status = Literal["ok", "tight", "critical"]
Tier = Literal["group2", "sheddable"]
Source = Literal["generator", "battery"]


class LifeClockRequest(BaseModel):
    fuel_l: float = Field(
        399.0, ge=20, le=20000, description="Diesel left on site for the generator (litres)"
    )
    battery_kwh: float = Field(
        25.0, ge=1, le=2000, description="Usable UPS energy; carries Group 2 loads only"
    )
    convoy_eta_min: int = Field(
        480, ge=30, le=4320, description="Planned fuel convoy arrival (minutes from now)"
    )
    alert_delay_min: int = Field(
        180, ge=0, le=2880, description="Delay added to the convoy by a verified road alert"
    )
    alert_sources: int = Field(
        3, ge=0, le=10, description="Independent reports confirming the road alert (>= 2 verifies)"
    )
    safety_margin_min: int = Field(
        180, ge=0, le=1440, description="Buffer the plan must keep beyond the convoy ETA"
    )
    pool_l: int = Field(
        1200, ge=0, le=60000, description="Reserve fuel stock the tablets allocate from (litres)"
    )
    oiom_reserve_l: int = Field(800, ge=0, le=60000, description="OIOM tablet reservation (litres)")
    machine_reserve_l: int = Field(
        900, ge=0, le=60000, description="Maszynownia tablet reservation (litres)"
    )
    machine_written_after_s: int = Field(
        12, ge=0, le=600, description="Seconds after the OIOM write that the machine room writes"
    )
    dispensed_l: int = Field(
        50, ge=0, le=5000, description="Litres each tablet already dispensed from the pool offline"
    )


class LoadRow(BaseModel):
    key: str
    name: str
    tier: Tier
    kw: float
    utility: int
    shed: bool


class TimelinePoint(BaseModel):
    t_min: float
    fuel_l: float
    battery_kwh: float
    load_kw: float
    source: Source


class Scenario(BaseModel):
    label: str
    eta_min: int
    ttz_min: int
    gap_min: int = Field(description="Time-to-Zero minus convoy ETA; negative = blackout first")
    status: Status
    load_kw: float
    burn_lph: float
    fuel_out_min: int
    timeline: list[TimelinePoint]


class RoadAlert(BaseModel):
    accepted: bool
    sources: int
    required_sources: int
    delay_min: int
    eta_before_min: int
    eta_after_min: int
    text: str


class ShedItem(BaseModel):
    key: str
    name: str
    kw: float
    utility: int


class SurvivalPlan(BaseModel):
    shed: list[ShedItem]
    kept: list[str]
    group2_kw: float
    load_before_kw: float
    load_after_kw: float
    ttz_before_min: int
    ttz_after_min: int
    extension_min: int
    target_min: int
    utility_lost: int
    utility_total: int
    utility_retained_pct: float
    feasible: bool
    subsets_searched: int
    group2_intact: bool


class SyncOp(BaseModel):
    replica: str
    t_s: int
    op: str
    detail: str


class AuditEntry(BaseModel):
    consumer: str
    label: str
    priority_class: int
    stamp_s: int
    replica: str
    requested_l: int
    granted_l: int
    lww_granted_l: int
    verdict: str


class SyncOutcome(BaseModel):
    ops: list[SyncOp]
    pool_l: int
    ledger_l: int
    requested_total_l: int
    audit: list[AuditEntry]
    order_independent: bool
    oiom_protected: bool
    lww_oiom_protected: bool
    summary: str


class Payload(BaseModel):
    hex: str
    base45: str
    size_bytes: int
    json_equivalent_bytes: int
    reduction_pct: float
    qr_version: int | None
    qr_modules: int | None
    encoding: str
    roundtrip_ok: bool


class LifeClockResult(BaseModel):
    baseline: Scenario
    alert: RoadAlert
    degraded: Scenario
    optimized: Scenario
    plan: SurvivalPlan
    loads: list[LoadRow]
    sync: SyncOutcome
    payload: Payload
    summary: str


class LifeClockJob(JobBase):
    request: LifeClockRequest
    result: LifeClockResult | None = None
