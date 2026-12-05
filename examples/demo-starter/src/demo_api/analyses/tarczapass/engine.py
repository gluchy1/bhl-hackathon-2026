"""Deterministic TarczaPass simulation: offline payments (TarczaPay) and shelter roster (SafeRoster).

Everything is derived from fixed SHA-256 seeds, so the same scenario always yields byte-identical
vouchers, packets, ledger hashes, and Bloom filters.

TarczaPay
    The bank pre-signs fixed-value emergency vouchers (22 B body + 64 B Ed25519 signature = 86 B)
    while still online. During the blackout a POS till verifies the signature with the bank's
    public key only, checks category/expiry/revocation/its own spent list and an offline floor
    limit, deducts local stock, and appends a 12 B receipt. On reconnect every till sends one
    binary delta packet; the bank merges receipts as a G-Set and stock as a PN-Counter (both
    order-independent, verified over every arrival permutation), then flags every serial seen on
    more than one till as a double spend with a deterministic original/duplicate ordering.
    Merchants are paid for every receipt that passed offline checks (the floor limit bounds their
    risk); the bank absorbs the duplicate and pushes a revocation packet back to all tills.

SafeRoster
    A shelter tablet verifies the citizen pass signature and inserts SHA-256(domain || tag) into a
    fixed-size Bloom filter. Entrance filters merge with bitwise OR (an idempotent, commutative
    CRDT). Families holding the 8-byte family code query the filter offline; no names are stored.
"""

import hashlib
import itertools
import json
import math
import struct
import zlib
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import date

from demo_api.analyses.tarczapass import crypto
from demo_api.analyses.tarczapass.models import (
    ClearingRow,
    FamilyCheck,
    PosEvent,
    ScenarioName,
    ShelterRoster,
    StockRow,
    SyncPacket,
    TarczaPassRequest,
    TarczaPassResult,
    VoucherView,
)

CAT_RX, CAT_FOOD, CAT_FUEL = 1, 2, 4
CATEGORY_NAMES = {CAT_RX: "Rx / leki", CAT_FOOD: "Food & water", CAT_FUEL: "Fuel"}

BANK_SECRET = hashlib.sha256(b"tarczapass/demo-bank-key/v1").digest()
BANK_PUBLIC = crypto.public_key(BANK_SECRET)
BLACKOUT_DAY = (date(2026, 12, 5) - date(1970, 1, 1)).days
VOUCHER_VALIDITY_DAYS = 7
BLACKOUT_START_MIN = 14 * 60

VOUCHER_BODY = struct.Struct(">B6s8sIBH")  # version, serial, citizen tag, value (gr), cats, expiry
PASS_BODY = struct.Struct(">B8sH")  # version, citizen tag, issue day
RECEIPT = struct.Struct(">6sHBBH")  # serial, lamport, item code, qty, minute of day
STOCK_ENTRY = struct.Struct(">BH")  # item code, units sold on this till
POS_HEADER = struct.Struct(">2sBBB")  # magic, version, device id, receipt count
ROSTER_HEADER = struct.Struct(">2sBHBH")  # magic, shelter id, filter bytes, k, check-ins
SIGNATURE_BYTES = 64
VOUCHER_BYTES = VOUCHER_BODY.size + SIGNATURE_BYTES
PROBES = 4000


@dataclass(frozen=True)
class Item:
    code: int
    name: str
    category: int
    price_gr: int


ITEMS = {
    "INSULINA": Item(1, "Insulina (wkład 3 ml)", CAT_RX, 4500),
    "WODA": Item(2, "Woda 6×1,5 l", CAT_FOOD, 1500),
    "PALIWO": Item(3, "Paliwo 10 l", CAT_FUEL, 7000),
}
ITEMS_BY_CODE = {item.code: key for key, item in ITEMS.items()}


@dataclass(frozen=True)
class Persona:
    key: str
    name: str
    relative: str
    feminine: bool

    @property
    def tag(self) -> bytes:
        return hashlib.sha256(f"tarczapass/citizen/{self.key}".encode()).digest()[:8]


PERSONAS = {
    p.key: p
    for p in (
        Persona("anna", "Anna", "Mama", True),
        Persona("bartek", "Bartek", "Tata", False),
        Persona("celina", "Celina", "Babcia", True),
    )
}


@dataclass(frozen=True)
class VoucherSpec:
    label: str
    holder: str
    value_pln: int
    categories: int

    @property
    def serial(self) -> bytes:
        return hashlib.sha256(f"tarczapass/serial/{self.label}".encode()).digest()[:6]


@dataclass(frozen=True)
class Spend:
    minute: int
    device: str
    actor: str
    voucher: str
    item: str
    qty: int = 1
    attacker: bool = False
    forged_value_pln: int | None = None


@dataclass(frozen=True)
class Till:
    code: str
    device_id: int
    shop: str


@dataclass(frozen=True)
class ShelterSpec:
    shelter_id: int
    name: str
    locative: str
    entrances: tuple[str, ...]
    synthetic: int
    personas: tuple[tuple[str, str], ...]  # (persona key, entrance)


@dataclass(frozen=True)
class Scenario:
    name: ScenarioName
    tills: tuple[Till, ...]
    stock: tuple[tuple[str, str, int], ...]  # (shop, item, initial units)
    vouchers: tuple[VoucherSpec, ...]
    spends: tuple[Spend, ...]
    arrival: tuple[str, ...]
    floor_limit_gr: int
    shelters: tuple[ShelterSpec, ...]
    family: tuple[str, ...]
    bloom_bytes: int
    bloom_hashes: int


APTEKA, STACJA = "Apteka Pod Tarczą", "Stacja paliw Wioślarska"
SKLEP, KIOSK = "Sklep Solec", "Kiosk Powiśle"


def scenario_from_request(request: TarczaPassRequest) -> Scenario:
    tills = [Till("APT-K1", 1, APTEKA), Till("APT-K2", 2, APTEKA), Till("FUEL-1", 3, STACJA)]
    stock = [
        (APTEKA, "INSULINA", request.insulin_stock),
        (APTEKA, "WODA", 40),
        (STACJA, "PALIWO", 300),
        (STACJA, "WODA", 60),
    ]
    vouchers = (
        VoucherSpec("A-RX", "anna", 60, CAT_RX),
        VoucherSpec("A-FOOD", "anna", 50, CAT_FOOD),
        VoucherSpec("B-RX", "bartek", 60, CAT_RX),
        VoucherSpec("C-FUEL", "celina", 100, CAT_FUEL),
    )
    copy = "Attacker (screenshot of A-FOOD)"
    spends = [
        Spend(2, "APT-K1", "Anna", "A-RX", "INSULINA"),
        Spend(3, "APT-K2", "Bartek", "B-RX", "INSULINA"),
        Spend(5, "APT-K1", "Anna", "A-FOOD", "WODA"),
        Spend(7, "FUEL-1", copy, "A-FOOD", "WODA", attacker=True),
        Spend(8, "FUEL-1", copy, "A-FOOD", "WODA", attacker=True),
        Spend(
            9,
            "FUEL-1",
            "Attacker (edited C-FUEL 100 → 900 zł)",
            "C-FUEL",
            "PALIWO",
            qty=12,
            attacker=True,
            forged_value_pln=900,
        ),
        Spend(11, "FUEL-1", "Celina", "C-FUEL", "PALIWO"),
    ]
    arrival = ["FUEL-1", "APT-K2", "APT-K1"]
    if request.scenario == "double_spend_burst":
        tills += [Till("SKLEP-1", 4, SKLEP), Till("KIOSK-1", 5, KIOSK)]
        stock += [(SKLEP, "WODA", 30), (KIOSK, "WODA", 20)]
        spends += [
            Spend(12, "SKLEP-1", copy, "A-FOOD", "WODA", attacker=True),
            Spend(13, "KIOSK-1", copy, "A-FOOD", "WODA", attacker=True),
            Spend(14, "APT-K2", copy, "A-FOOD", "WODA", attacker=True),
        ]
        arrival = ["KIOSK-1", "SKLEP-1", "FUEL-1", "APT-K2", "APT-K1"]
    shelters = (
        ShelterSpec(
            1,
            "Szkoła nr 4",
            "w Szkole nr 4",
            ("Wejście A", "Wejście B"),
            request.evacuees_szkola,
            (("anna", "Wejście B"),),
        ),
        ShelterSpec(
            2,
            "Hala OSiR",
            "w Hali OSiR",
            ("Wejście A",),
            request.evacuees_hala,
            (("bartek", "Wejście A"),),
        ),
    )
    return Scenario(
        name=request.scenario,
        tills=tuple(tills),
        stock=tuple(stock),
        vouchers=vouchers,
        spends=tuple(sorted(spends, key=lambda s: s.minute)),
        arrival=tuple(arrival),
        floor_limit_gr=request.offline_floor_limit_pln * 100,
        shelters=shelters,
        family=("anna", "bartek", "celina"),
        bloom_bytes=request.bloom_bytes,
        bloom_hashes=request.bloom_hashes,
    )


# --- Provisioning (online, before the blackout) -------------------------------------------------


def issue_voucher(spec: VoucherSpec) -> bytes:
    body = VOUCHER_BODY.pack(
        1,
        spec.serial,
        PERSONAS[spec.holder].tag,
        spec.value_pln * 100,
        spec.categories,
        BLACKOUT_DAY + VOUCHER_VALIDITY_DAYS,
    )
    return body + crypto.sign(BANK_SECRET, body)


def issue_pass(persona: Persona) -> bytes:
    body = PASS_BODY.pack(1, persona.tag, BLACKOUT_DAY - 1)
    return body + crypto.sign(BANK_SECRET, body)


def forge(blob: bytes, value_pln: int) -> bytes:
    """Rewrite the value field while keeping the original signature (what an attacker can do)."""
    version, serial, tag, _, cats, expiry = VOUCHER_BODY.unpack(blob[: VOUCHER_BODY.size])
    body = VOUCHER_BODY.pack(version, serial, tag, value_pln * 100, cats, expiry)
    return body + blob[VOUCHER_BODY.size :]


# --- Offline POS till ---------------------------------------------------------------------------


@dataclass(frozen=True, order=True)
class Receipt:
    device_id: int
    lamport: int
    serial: bytes
    item_code: int
    qty: int
    minute: int


@dataclass
class PosTill:
    till: Till
    floor_limit_gr: int
    initial_stock: dict[str, int]
    revoked: set[bytes] = field(default_factory=set)
    spent: set[bytes] = field(default_factory=set)
    sold: Counter[str] = field(default_factory=Counter)
    exposure_gr: int = 0
    lamport: int = 0
    receipts: list[Receipt] = field(default_factory=list)

    def redeem(self, blob: bytes, item_key: str, qty: int, minute: int) -> tuple[bool, str, bool]:
        """Returns (accepted, reason, signature_ok) using only data stored on this tablet."""
        if len(blob) != VOUCHER_BYTES:
            return False, "Malformed QR payload", False
        body, sig = blob[: VOUCHER_BODY.size], blob[VOUCHER_BODY.size :]
        if not crypto.verify(BANK_PUBLIC, body, sig):
            return False, "Bank signature invalid — forged or edited voucher", False
        _, serial, tag, value_gr, cats, expiry = VOUCHER_BODY.unpack(body)
        item = ITEMS[item_key]
        if BLACKOUT_DAY > expiry:
            return False, "Voucher expired", True
        if serial in self.revoked or tag in self.revoked:
            return False, "Voucher on revocation list", True
        if serial in self.spent:
            return False, "Already redeemed on this till", True
        if not cats & item.category:
            return False, f"Voucher not valid for {CATEGORY_NAMES[item.category]}", True
        if item.price_gr * qty > value_gr:
            return False, "Basket exceeds voucher value", True
        if self.exposure_gr + value_gr > self.floor_limit_gr:
            return False, "Offline floor limit reached — needs online clearing", True
        if self.initial_stock.get(item_key, 0) - self.sold[item_key] < qty:
            return False, "Out of stock on this till's view", True
        self.lamport += 1
        self.spent.add(serial)
        self.exposure_gr += value_gr
        self.sold[item_key] += qty
        self.receipts.append(
            Receipt(self.till.device_id, self.lamport, serial, item.code, qty, minute)
        )
        return True, f"Signature OK · {value_gr / 100:.0f} zł voucher accepted offline", True

    def packet(self) -> bytes:
        out = bytearray(POS_HEADER.pack(b"TP", 1, self.till.device_id, len(self.receipts)))
        for r in self.receipts:
            out += RECEIPT.pack(r.serial, r.lamport, r.item_code, r.qty, r.minute)
        entries = sorted((ITEMS[k].code, self.sold[k]) for k in self.initial_stock)
        out.append(len(entries))
        for code, sold in entries:
            out += STOCK_ENTRY.pack(code, sold)
        return bytes(out)

    def json_packet(self) -> bytes:
        doc = {
            "device": self.till.code,
            "shop": self.till.shop,
            "receipts": [
                {
                    "serial": r.serial.hex(),
                    "lamport": r.lamport,
                    "item": ITEMS_BY_CODE[r.item_code],
                    "qty": r.qty,
                    "time": clock(r.minute),
                }
                for r in self.receipts
            ],
            "stock_sold": {k: self.sold[k] for k in sorted(self.initial_stock)},
        }
        return json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()


def decode_pos_packet(data: bytes) -> tuple[int, list[Receipt], dict[int, int]]:
    magic, version, device_id, count = POS_HEADER.unpack_from(data, 0)
    if magic != b"TP" or version != 1:
        raise ValueError("not a TarczaPay POS packet")
    offset = POS_HEADER.size
    receipts = []
    for _ in range(count):
        serial, lamport, code, qty, minute = RECEIPT.unpack_from(data, offset)
        receipts.append(Receipt(device_id, lamport, serial, code, qty, minute))
        offset += RECEIPT.size
    sold = {}
    for _ in range(data[offset]):
        code, units = STOCK_ENTRY.unpack_from(data, offset + 1)
        sold[code] = units
        offset += STOCK_ENTRY.size
    if offset + 1 != len(data):
        raise ValueError("trailing bytes in POS packet")
    return device_id, receipts, sold


@dataclass
class Ledger:
    """Bank-side CRDT state: G-Set of receipts + PN-Counter decrements per (device, item)."""

    receipts: dict[tuple[int, int], Receipt] = field(default_factory=dict)
    sold: dict[tuple[int, int], int] = field(default_factory=dict)

    def merge_packet(self, data: bytes) -> None:
        device_id, receipts, sold = decode_pos_packet(data)
        for r in receipts:
            self.receipts[(r.device_id, r.lamport)] = r
        for code, units in sold.items():
            key = (device_id, code)
            self.sold[key] = max(self.sold.get(key, 0), units)

    def state_hash(self) -> str:
        h = hashlib.sha256()
        for r in sorted(self.receipts.values()):
            h.update(RECEIPT.pack(r.serial, r.lamport, r.item_code, r.qty, r.minute))
            h.update(bytes([r.device_id]))
        for (device_id, code), units in sorted(self.sold.items()):
            h.update(struct.pack(">BBH", device_id, code, units))
        return h.hexdigest()[:16]


# --- SafeRoster Bloom filter --------------------------------------------------------------------


@dataclass
class Bloom:
    size_bytes: int
    k: int
    bits: bytearray = field(default_factory=bytearray)

    def __post_init__(self) -> None:
        if not self.bits:
            self.bits = bytearray(self.size_bytes)

    @property
    def m(self) -> int:
        return self.size_bytes * 8

    def _positions(self, tag: bytes) -> list[int]:
        digest = hashlib.sha256(b"tarczapass/saferoster/v1" + tag).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:16], "big") | 1
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def add(self, tag: bytes) -> None:
        for pos in self._positions(tag):
            self.bits[pos >> 3] |= 1 << (pos & 7)

    def __contains__(self, tag: bytes) -> bool:
        return all(self.bits[pos >> 3] >> (pos & 7) & 1 for pos in self._positions(tag))

    def merge(self, other: "Bloom") -> "Bloom":
        if (other.size_bytes, other.k) != (self.size_bytes, self.k):
            raise ValueError("Bloom filters must share size and k to merge")
        return Bloom(
            self.size_bytes,
            self.k,
            bytearray(a | b for a, b in zip(self.bits, other.bits, strict=True)),
        )

    def bits_set(self) -> int:
        return sum(b.bit_count() for b in self.bits)

    def estimated_count(self) -> int:
        x = self.bits_set()
        if x >= self.m:
            return -1
        return round(-(self.m / self.k) * math.log(1 - x / self.m))


def synthetic_tag(shelter_id: int, index: int) -> bytes:
    return hashlib.sha256(f"tarczapass/evacuee/{shelter_id}/{index}".encode()).digest()[:8]


def probe_tags() -> list[bytes]:
    return [hashlib.sha256(f"tarczapass/probe/{i}".encode()).digest()[:8] for i in range(PROBES)]


def family_code(tag: bytes) -> str:
    h = tag.hex().upper()
    return "-".join(h[i : i + 4] for i in range(0, 16, 4))


def clock(minute: int) -> str:
    total = BLACKOUT_START_MIN + minute
    return f"{total // 60:02d}:{total % 60:02d}"


# --- Full scenario ------------------------------------------------------------------------------


@dataclass(frozen=True)
class Truth:
    """Ground truth and baseline numbers computed independently for the backtest."""

    double_spend_serials: int
    legit_refused: int
    true_stock: dict[tuple[str, str], int]
    roster_members: dict[str, int]
    probe_false_positives: int
    probes_checked: int
    family_missed: int
    family_false_safe: int
    tag_list_bytes: int
    bloom_packet_bytes: int


@dataclass(frozen=True)
class Simulation:
    result: TarczaPassResult
    truth: Truth


def simulate(scenario: Scenario, on_step: Callable[[str], None] = lambda _: None) -> Simulation:
    on_step("offline_pos")
    vouchers = {v.label: v for v in scenario.vouchers}
    blobs = {label: issue_voucher(v) for label, v in vouchers.items()}
    serial_to_voucher = {v.serial: v for v in scenario.vouchers}
    voucher_views = [
        VoucherView(
            label=v.label,
            holder=PERSONAS[v.holder].name,
            serial_hex=v.serial.hex(),
            category=CATEGORY_NAMES[v.categories],
            value_pln=v.value_pln,
            qr_bytes=len(blobs[v.label]),
            qr_base45=crypto.base45_encode(blobs[v.label]),
        )
        for v in scenario.vouchers
    ]

    tills = {
        t.code: PosTill(
            t,
            scenario.floor_limit_gr,
            {item: units for shop, item, units in scenario.stock if shop == t.shop},
        )
        for t in scenario.tills
    }
    events: list[PosEvent] = []
    legit_refused = 0
    for spend in scenario.spends:
        till = tills[spend.device]
        blob = blobs[spend.voucher]
        if spend.forged_value_pln is not None:
            blob = forge(blob, spend.forged_value_pln)
        ok, reason, sig_ok = till.redeem(blob, spend.item, spend.qty, spend.minute)
        if not ok and not spend.attacker:
            legit_refused += 1
        events.append(
            PosEvent(
                clock=clock(spend.minute),
                device=spend.device,
                shop=till.till.shop,
                actor=spend.actor,
                voucher=spend.voucher,
                item=f"{spend.qty}× {ITEMS[spend.item].name}",
                decision="accepted" if ok else "rejected",
                reason=reason,
                signature_ok=sig_ok,
            )
        )

    # Reconnect: every till sends one binary delta packet.
    on_step("clearing")
    packets = {code: till.packet() for code, till in tills.items()}
    sync_packets = [
        SyncPacket(
            source=code,
            kind="POS receipts + PN-Counter",
            binary_bytes=len(packets[code]),
            json_bytes=len(tills[code].json_packet()),
            base45_chars=len(crypto.base45_encode(packets[code])),
            hex_preview=packets[code][:24].hex(" "),
        )
        for code in scenario.arrival
    ]

    # CRDT merge in every arrival order must converge to one state.
    orders = list(itertools.islice(itertools.permutations(scenario.arrival), 120))
    hashes = set()
    ledger = Ledger()
    for order in orders:
        candidate = Ledger()
        for code in order:
            candidate.merge_packet(packets[code])
        hashes.add(candidate.state_hash())
        if order == scenario.arrival:
            ledger = candidate

    device_by_id = {t.device_id: t for t in scenario.tills}
    by_serial: dict[bytes, list[Receipt]] = {}
    for receipt in ledger.receipts.values():
        by_serial.setdefault(receipt.serial, []).append(receipt)

    # Baseline: first packet to arrive wins each serial, later merchants are refused payment.
    baseline_paid: set[tuple[int, int]] = set()
    seen: set[bytes] = set()
    for code in scenario.arrival:
        for r in tills[code].receipts:
            if r.serial not in seen:
                seen.add(r.serial)
                baseline_paid.add((r.device_id, r.lamport))
    baseline_unpaid = len(ledger.receipts) - len(baseline_paid)

    clearing: list[ClearingRow] = []
    exposure_gr = 0
    revoked: list[bytes] = []
    for serial, group in sorted(by_serial.items(), key=lambda kv: min(r.minute for r in kv[1])):
        group.sort(key=lambda r: (r.minute, r.device_id, r.lamport))
        voucher = serial_to_voucher[serial]
        for index, r in enumerate(group):
            verdict = "settled" if len(group) == 1 else ("original" if index == 0 else "duplicate")
            if verdict == "duplicate":
                exposure_gr += voucher.value_pln * 100
            refused = (r.device_id, r.lamport) not in baseline_paid
            note = {
                "settled": "Single redemption — settled",
                "original": "Earliest redemption of a double-spent voucher",
                "duplicate": "Double spend — merchant paid under floor limit, bank debits holder",
            }[verdict]
            if refused:
                note += " · first-arrival baseline would refuse this merchant"
            till = device_by_id[r.device_id]
            clearing.append(
                ClearingRow(
                    serial_hex=serial.hex(),
                    voucher=voucher.label,
                    device=till.code,
                    shop=till.shop,
                    clock=clock(r.minute),
                    value_pln=voucher.value_pln,
                    verdict=verdict,
                    merchant_paid=True,
                    note=note,
                )
            )
        if len(group) > 1:
            revoked += [serial, PERSONAS[voucher.holder].tag]
    revocation_packet = b"TR" + bytes([len(revoked) // 2]) + b"".join(revoked)

    stock_rows: list[StockRow] = []
    true_stock: dict[tuple[str, str], int] = {}
    for shop, item_key, initial in scenario.stock:
        shop_tills = [t for t in scenario.tills if t.shop == shop]
        code = ITEMS[item_key].code
        sold_per_till = {t.code: ledger.sold.get((t.device_id, code), 0) for t in shop_tills}
        crdt = initial - sum(sold_per_till.values())
        last = next(c for c in reversed(scenario.arrival) if tills[c].till.shop == shop)
        lww = initial - tills[last].sold[item_key]
        true_stock[(shop, item_key)] = initial - sum(
            tills[t.code].sold[item_key] for t in shop_tills
        )
        stock_rows.append(
            StockRow(
                shop=shop,
                item=ITEMS[item_key].name,
                initial=initial,
                sold_per_till=sold_per_till,
                crdt_remaining=crdt,
                lww_remaining=lww,
                oversold=crdt < 0,
            )
        )

    on_step("roster")
    rosters, family_checks, roster_truth = _safe_roster(scenario)
    result = TarczaPassResult(
        scenario=scenario.name,
        bank_public_key_hex=BANK_PUBLIC.hex(),
        vouchers=voucher_views,
        pos_events=events,
        sync_packets=sync_packets,
        clearing=clearing,
        stock=stock_rows,
        merge_orders_checked=len(orders),
        merge_converged=len(hashes) == 1,
        ledger_hash=ledger.state_hash(),
        double_spends_caught=sum(1 for g in by_serial.values() if len(g) > 1),
        forgeries_blocked=sum(1 for e in events if not e.signature_ok),
        merchants_unpaid=0,
        baseline_merchants_unpaid=baseline_unpaid,
        bank_exposure_pln=exposure_gr / 100,
        revocation_packet_bytes=len(revocation_packet),
        total_sync_bytes=sum(len(p) for p in packets.values()),
        total_json_bytes=sum(len(t.json_packet()) for t in tills.values()),
        rosters=rosters,
        family_checks=family_checks,
        summary="",
        cached=False,
    )
    result.summary = _summary(result)
    accepted_on = Counter(r.serial for till in tills.values() for r in till.receipts)
    truth = Truth(
        double_spend_serials=sum(1 for n in accepted_on.values() if n > 1),
        legit_refused=legit_refused,
        true_stock=true_stock,
        **roster_truth,
    )
    return Simulation(result=result, truth=truth)


def _safe_roster(scenario: Scenario) -> tuple[list[ShelterRoster], list[FamilyCheck], dict]:
    probes = probe_tags()
    rosters: list[ShelterRoster] = []
    merged: dict[str, Bloom] = {}
    members: dict[str, set[bytes]] = {}
    probe_fp = 0
    tag_list_bytes = 0
    bloom_packet_bytes = 0
    for shelter in scenario.shelters:
        entrance_filters = {
            e: Bloom(scenario.bloom_bytes, scenario.bloom_hashes) for e in shelter.entrances
        }
        everyone: set[bytes] = set()
        for i in range(shelter.synthetic):
            tag = synthetic_tag(shelter.shelter_id, i)
            entrance_filters[shelter.entrances[i % len(shelter.entrances)]].add(tag)
            everyone.add(tag)
        for persona_key, entrance in shelter.personas:
            pass_blob = issue_pass(PERSONAS[persona_key])
            body = pass_blob[: PASS_BODY.size]
            if not crypto.verify(BANK_PUBLIC, body, pass_blob[PASS_BODY.size :]):
                raise RuntimeError("citizen pass failed verification")
            _, tag, _ = PASS_BODY.unpack(body)
            entrance_filters[entrance].add(tag)
            everyone.add(tag)
        filters = list(entrance_filters.values())
        combined = filters[0]
        for other in filters[1:]:
            combined = combined.merge(other)
        reference = Bloom(scenario.bloom_bytes, scenario.bloom_hashes)
        for tag in sorted(everyone):
            reference.add(tag)
        reversed_merge = filters[-1]
        for other in reversed(filters[:-1]):
            reversed_merge = reversed_merge.merge(other)
        exact = (
            combined.bits == reference.bits == reversed_merge.bits == combined.merge(combined).bits
        )
        merged[shelter.name] = combined
        members[shelter.name] = everyone

        packet = ROSTER_HEADER.pack(
            b"TS", shelter.shelter_id, scenario.bloom_bytes, scenario.bloom_hashes, len(everyone)
        ) + bytes(combined.bits)
        zipped = zlib.compress(packet, 9)
        wire = zipped if len(zipped) < len(packet) else packet
        fp = sum(1 for p in probes if p in combined)
        probe_fp += fp
        tag_list_bytes += 8 * len(everyone)
        bloom_packet_bytes += len(wire)
        m, k, n = combined.m, combined.k, len(everyone)
        rosters.append(
            ShelterRoster(
                shelter=shelter.name,
                entrances=list(shelter.entrances),
                checked_in=n,
                filter_bytes=scenario.bloom_bytes,
                bits_set=combined.bits_set(),
                fill_pct=round(combined.bits_set() / m * 100, 1),
                estimated_count=combined.estimated_count(),
                packet_bytes=len(packet),
                wire_bytes=len(wire),
                wire_encoding="zlib" if wire is zipped else "raw",
                base45_chars=len(crypto.base45_encode(wire)),
                theoretical_fpr_pct=round((1 - math.exp(-k * n / m)) ** k * 100, 3),
                measured_fpr_pct=round(fp / len(probes) * 100, 3),
                or_merge_exact=exact,
            )
        )

    checks: list[FamilyCheck] = []
    missed = false_safe = 0
    for key in scenario.family:
        persona = PERSONAS[key]
        found = [s.name for s in scenario.shelters if persona.tag in merged[s.name]]
        truly = next((s.name for s in scenario.shelters if persona.tag in members[s.name]), None)
        if truly and truly not in found:
            missed += 1
        false_safe += sum(1 for name in found if name != truly)
        word = "bezpieczna" if persona.feminine else "bezpieczny"
        if len(found) == 1:
            locative = next(s.locative for s in scenario.shelters if s.name == found[0])
            message = f"{persona.relative} {word} {locative}"
        elif found:
            message = f"{persona.relative}: possible match in {', '.join(found)} (Bloom collision)"
        else:
            message = f"{persona.relative}: not checked into any synced shelter yet"
        checks.append(
            FamilyCheck(
                relative=f"{persona.relative} ({persona.name})",
                family_code=family_code(persona.tag),
                found_in=found,
                truly_in=truly,
                message=message,
            )
        )
    truth = {
        "roster_members": {name: len(tags) for name, tags in members.items()},
        "probe_false_positives": probe_fp,
        "probes_checked": len(probes) * len(scenario.shelters),
        "family_missed": missed,
        "family_false_safe": false_safe,
        "tag_list_bytes": tag_list_bytes,
        "bloom_packet_bytes": bloom_packet_bytes,
    }
    return rosters, checks, truth


def _summary(result: TarczaPassResult) -> str:
    accepted = sum(1 for e in result.pos_events if e.decision == "accepted")
    oversold = [s for s in result.stock if s.oversold]
    family = "; ".join(c.message for c in result.family_checks)
    parts = [
        (
            f"{accepted}/{len(result.pos_events)} offline redemptions accepted, "
            f"{result.forgeries_blocked} forgery blocked by Ed25519 without network."
        ),
        (
            f"Reconnect clearing caught {result.double_spends_caught} double spend(s); "
            f"0 merchants unpaid vs {result.baseline_merchants_unpaid} with first-arrival "
            f"clearing, bank absorbs {result.bank_exposure_pln:.0f} zł and revokes the voucher."
        ),
        f"Sync {result.total_sync_bytes} B binary vs {result.total_json_bytes} B JSON.",
    ]
    if oversold:
        parts.append(f"Oversell detected: {', '.join(s.item for s in oversold)}.")
    parts.append(f"SafeRoster: {family}.")
    return " ".join(parts)


def baseline_scenario(scenario: Scenario) -> Scenario:
    """Naive offline POS: same signature checks but no offline floor limit."""
    return replace(scenario, floor_limit_gr=10**9)
