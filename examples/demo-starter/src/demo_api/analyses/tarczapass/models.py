"""Request, result, and job models for the TarczaPass offline crisis-pass demo."""

from typing import Literal

from pydantic import BaseModel, Field

from demo_api.models import JobBase

ScenarioName = Literal["blackout_90s", "double_spend_burst"]
PosDecision = Literal["accepted", "rejected"]
ClearingVerdict = Literal["settled", "original", "duplicate"]


class TarczaPassRequest(BaseModel):
    """Every field has a default, so an empty body replays the full 90 s blackout story."""

    scenario: ScenarioName = Field(
        "blackout_90s",
        description="blackout_90s = the 90 s demo story; double_spend_burst = one copied "
        "voucher spent at 5 merchants",
    )
    insulin_stock: int = Field(
        20, ge=0, le=500, description="Insulin vials in the pharmacy before the blackout"
    )
    offline_floor_limit_pln: int = Field(
        300, ge=50, le=5000, description="Max unsettled offline value a single till may accept"
    )
    evacuees_szkola: int = Field(
        600, ge=0, le=5000, description="Synthetic evacuees checked into Szkoła nr 4"
    )
    evacuees_hala: int = Field(
        300, ge=0, le=5000, description="Synthetic evacuees checked into Hala OSiR"
    )
    bloom_bytes: int = Field(
        1024, ge=128, le=4096, description="SafeRoster Bloom filter size per shelter (bytes)"
    )
    bloom_hashes: int = Field(6, ge=1, le=16, description="Bloom hash functions (k)")


class VoucherView(BaseModel):
    label: str
    holder: str
    serial_hex: str
    category: str
    value_pln: float
    qr_bytes: int = Field(description="Signed voucher size: 22 B body + 64 B Ed25519 signature")
    qr_base45: str = Field(description="RFC 9285 Base45 text that goes into the QR code")


class PosEvent(BaseModel):
    clock: str = Field(description="Local POS time (HH:MM) during the blackout")
    device: str
    shop: str
    actor: str
    voucher: str
    item: str
    decision: PosDecision
    reason: str
    signature_ok: bool


class SyncPacket(BaseModel):
    source: str
    kind: str
    binary_bytes: int
    json_bytes: int = Field(description="Same content serialized as compact JSON")
    base45_chars: int
    hex_preview: str


class ClearingRow(BaseModel):
    serial_hex: str
    voucher: str
    device: str
    shop: str
    clock: str
    value_pln: float
    verdict: ClearingVerdict
    merchant_paid: bool
    note: str


class StockRow(BaseModel):
    shop: str
    item: str
    initial: int
    sold_per_till: dict[str, int]
    crdt_remaining: int = Field(description="PN-Counter merge of every till")
    lww_remaining: int = Field(description="Naive last-writer-wins snapshot sync")
    oversold: bool


class ShelterRoster(BaseModel):
    shelter: str
    entrances: list[str]
    checked_in: int
    filter_bytes: int
    bits_set: int
    fill_pct: float
    estimated_count: int = Field(description="Occupancy estimated from set bits alone, no PII")
    packet_bytes: int
    wire_bytes: int = Field(description="QR payload: zlib-compressed packet when smaller, else raw")
    wire_encoding: Literal["raw", "zlib"]
    base45_chars: int
    theoretical_fpr_pct: float
    measured_fpr_pct: float
    or_merge_exact: bool = Field(description="OR of entrance filters == filter of all check-ins")


class FamilyCheck(BaseModel):
    relative: str
    family_code: str
    found_in: list[str]
    truly_in: str | None
    message: str


class TarczaPassResult(BaseModel):
    scenario: ScenarioName
    bank_public_key_hex: str
    vouchers: list[VoucherView]
    pos_events: list[PosEvent]
    sync_packets: list[SyncPacket]
    clearing: list[ClearingRow]
    stock: list[StockRow]
    merge_orders_checked: int
    merge_converged: bool
    ledger_hash: str
    double_spends_caught: int
    forgeries_blocked: int
    merchants_unpaid: int
    baseline_merchants_unpaid: int = Field(
        description="Merchants a first-arrival-wins clearing would refuse to pay"
    )
    bank_exposure_pln: float
    revocation_packet_bytes: int
    total_sync_bytes: int
    total_json_bytes: int
    rosters: list[ShelterRoster]
    family_checks: list[FamilyCheck]
    summary: str
    cached: bool = Field(description="True when served from disk cache under data/processed/")


class TarczaPassJob(JobBase):
    request: TarczaPassRequest
    result: TarczaPassResult | None = None
