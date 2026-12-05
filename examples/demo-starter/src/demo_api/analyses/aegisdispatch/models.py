from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from demo_api.models import JobBase

DispatchScenario = Literal["flood", "no_detour"]
Authority = Literal[0, 1]


class AegisDispatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    scenario: DispatchScenario = "flood"
    burst_reports: int = Field(default=24, ge=4, le=60, strict=True)


class DispatchNode(BaseModel):
    id: str
    label: str
    lat: float
    lon: float


class DispatchRoad(BaseModel):
    id: int
    label: str
    start: str
    end: str
    seconds: int
    two_way: bool = True


class DispatchMap(BaseModel):
    nodes: list[DispatchNode]
    roads: list[DispatchRoad]
    origin: str
    hospital: str
    max_speed_mps: float


class DispatchRoute(BaseModel):
    road_ids: list[int]
    nodes: list[str]
    seconds: int


class DispatchCluster(BaseModel):
    road_id: int
    report_count: int
    unique_sources: int
    duplicates: int
    burst_sources: int
    field_verified: bool
    score: int
    confirmed: bool


class RoadUpdate(BaseModel, frozen=True):
    road_id: int = Field(ge=1, le=255)
    blocked: bool
    authority: Authority
    replica: int = Field(ge=1, le=255)
    clock: int = Field(ge=1, le=65535)


class CourierPacket(BaseModel):
    hex: str
    base64url: str
    binary_bytes: int
    json_bytes: int


class AegisDispatchResult(BaseModel):
    map: DispatchMap
    reports_received: int
    clusters: list[DispatchCluster]
    initial_route: DispatchRoute
    dispatch_updates: list[RoadUpdate]
    dispatch_route: DispatchRoute | None
    receiver_updates: list[RoadUpdate]
    receiver_route: DispatchRoute | None
    merged_updates: list[RoadUpdate]
    merged_route: DispatchRoute | None
    courier: CourierPacket


class AegisDispatchJob(JobBase):
    request: AegisDispatchRequest
    result: AegisDispatchResult | None = None
