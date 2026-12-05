"""Compact binary sync payload (CRDT delta + plan summary) with Base45 / QR sizing.

Layout (big-endian, 1 byte = 8 bits):

    header   B  version<<4 | flags (bit0 alert accepted, bit1 plan feasible, bit2 Group 2 served)
             B  facility id
             H  convoy ETA after alert (min)
             H  optimized Time-to-Zero (min)
             H  shed-load bitmask (bit i = i-th sheddable load shed)
    reserv.  B  count, then per reservation: B consumer wire id, H requested L, H granted L,
             H stamp seconds, B replica wire id          (8 bytes each)
    ledger   B  count, then per replica: B replica wire id, H litres in (P), H litres out (N)
    trailer  H  CRC-16/CCITT-FALSE of everything above

Base45 (RFC 9285) is the encoding of QR alphanumeric mode, so the same bytes fit a QR code.
"""

import binascii
import json
import struct
from dataclasses import dataclass

from demo_api.analyses.lifeclock.crdt import (
    CONSUMERS,
    REPLICA_WIRE_IDS,
    Grant,
    ReplicaState,
    Reservation,
)

VERSION = 1
FLAG_ALERT, FLAG_FEASIBLE, FLAG_G2_SERVED = 1, 2, 4
B45 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
# alphanumeric-mode capacity at error-correction level M, QR versions 1..10
QR_ALNUM_M = (20, 38, 61, 90, 122, 154, 178, 221, 262, 311)


@dataclass(frozen=True, slots=True)
class Summary:
    flags: int
    facility_id: int
    eta_min: int
    ttz_min: int
    shed_mask: int
    grants: tuple[Grant, ...]
    state: ReplicaState


def encode(summary: Summary) -> bytes:
    state = summary.state
    out = bytearray(
        struct.pack(
            ">BBHHH",
            VERSION << 4 | summary.flags,
            summary.facility_id,
            summary.eta_min,
            summary.ttz_min,
            summary.shed_mask,
        )
    )
    reservations = state.reservations.live()
    out += struct.pack(">B", len(summary.grants))
    for g in summary.grants:
        r = reservations[g.consumer]
        out += struct.pack(
            ">BHHHB",
            CONSUMERS[g.consumer].wire_id,
            g.requested_l,
            g.granted_l,
            r.stamp[0],
            REPLICA_WIRE_IDS[r.stamp[1]],
        )
    replicas = sorted(
        state.ledger.p.keys() | state.ledger.n.keys(), key=REPLICA_WIRE_IDS.__getitem__
    )
    out += struct.pack(">B", len(replicas))
    for replica in replicas:
        out += struct.pack(
            ">BHH",
            REPLICA_WIRE_IDS[replica],
            state.ledger.p.get(replica, 0),
            state.ledger.n.get(replica, 0),
        )
    out += struct.pack(">H", binascii.crc_hqx(bytes(out), 0xFFFF))
    return bytes(out)


def decode(data: bytes) -> Summary:
    if len(data) < 12:
        raise ValueError("payload too short")
    body, crc = data[:-2], struct.unpack(">H", data[-2:])[0]
    if binascii.crc_hqx(body, 0xFFFF) != crc:
        raise ValueError("payload CRC mismatch")
    head, facility, eta, ttz, mask = struct.unpack_from(">BBHHH", body, 0)
    if head >> 4 != VERSION:
        raise ValueError("unsupported payload version")
    offset = 8
    consumer_by_wire = {c.wire_id: c.key for c in CONSUMERS.values()}
    replica_by_wire = {v: k for k, v in REPLICA_WIRE_IDS.items()}
    state = ReplicaState()
    grants: list[Grant] = []
    (count,) = struct.unpack_from(">B", body, offset)
    offset += 1
    for _ in range(count):
        wire, requested, granted, ts, rep = struct.unpack_from(">BHHHB", body, offset)
        offset += 8
        consumer = consumer_by_wire[wire]
        stamp = (ts, replica_by_wire[rep])
        state.reservations.reserve(Reservation(consumer, requested, stamp))
        grants.append(Grant(consumer, requested, granted, stamp))
    (count,) = struct.unpack_from(">B", body, offset)
    offset += 1
    for _ in range(count):
        rep, p, n = struct.unpack_from(">BHH", body, offset)
        offset += 5
        if p:
            state.ledger.p[replica_by_wire[rep]] = p
        if n:
            state.ledger.n[replica_by_wire[rep]] = n
    if offset != len(body):
        raise ValueError("trailing bytes in payload")
    return Summary(head & 0x0F, facility, eta, ttz, mask, tuple(grants), state)


def base45_encode(data: bytes) -> str:
    out: list[str] = []
    for i in range(0, len(data) - 1, 2):
        n = data[i] * 256 + data[i + 1]
        n, c = divmod(n, 45)
        e, d = divmod(n, 45)
        out += [B45[c], B45[d], B45[e]]
    if len(data) % 2:
        d, c = divmod(data[-1], 45)
        out += [B45[c], B45[d]]
    return "".join(out)


def base45_decode(text: str) -> bytes:
    values = [B45.index(ch) for ch in text]
    out = bytearray()
    for i in range(0, len(values) - 2, 3):
        n = values[i] + values[i + 1] * 45 + values[i + 2] * 45 * 45
        if n > 0xFFFF:
            raise ValueError("invalid Base45 triplet")
        out += n.to_bytes(2, "big")
    if len(values) % 3 == 2:
        out.append(values[-2] + values[-1] * 45)
    elif len(values) % 3:
        raise ValueError("invalid Base45 length")
    return bytes(out)


def qr_version(chars: int) -> int | None:
    """Smallest QR version holding `chars` alphanumeric characters at level M (None if > v10)."""
    for version, capacity in enumerate(QR_ALNUM_M, start=1):
        if chars <= capacity:
            return version
    return None


def json_equivalent_bytes(summary: Summary) -> int:
    """Size of the same facts as plain compact JSON, for the compression comparison."""
    doc = {
        "eta_min": summary.eta_min,
        "ttz_min": summary.ttz_min,
        "shed_mask": summary.shed_mask,
        "flags": summary.flags,
        "reservations": [
            {
                "consumer": g.consumer,
                "requested_l": g.requested_l,
                "granted_l": g.granted_l,
                "stamp": list(g.stamp),
            }
            for g in summary.grants
        ],
        "ledger": {"p": summary.state.ledger.p, "n": summary.state.ledger.n},
    }
    return len(json.dumps(doc, separators=(",", ":")).encode())
