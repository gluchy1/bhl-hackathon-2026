"""Puk-Puk core mechanism: signed door stickers, per-flat last-seen ledger, offline merge, QR sizing.

Everything is stdlib-only and reuses the pure-Python Ed25519 + Base45 from TarczaPass.

- **Sticker**: the coordinator signs `(block id, flat token)`; the token is opaque (no flat number,
  no health data). A volunteer phone verifies offline with the coordinator's 32-byte public key, so
  a hand-made sticker cannot inject fake flats. It does NOT prove the occupant was seen.
- **Ledger**: per flat, `last_ok` (max corrected minute of an OK contact) and the latest status event
  (OK / NEED / NO_ANSWER). Merge is a join (max / latest-wins with a safety tie-break), so it is
  commutative, associative and idempotent: any gossip order converges.
- **Clock skew**: a hybrid logical clock does not fix a phone whose wall clock is hours fast; the
  max-merge would then make the flat look recently seen. Instead every snapshot carries the
  sender's clock reading; the receiver shifts the sender's stamps by `own_now - sender_now` and
  clamps to `own_now`. Error is bounded by transfer latency (seconds for a QR hand-off).
- **Snapshot**: 6 bytes per flat + 12-byte header + 64-byte Ed25519 signature, Base45 for QR
  alphanumeric mode.
"""

import struct
from dataclasses import dataclass, field
from enum import IntEnum

from demo_api.analyses.tarczapass.crypto import base45_decode, base45_encode, sign, verify

# Data codewords at error-correction level M, QR versions 1..40 (ISO/IEC 18004 Table 7).
DATA_CODEWORDS_M = (
    16, 28, 44, 64, 86, 108, 124, 154, 182, 216, 254, 290, 334, 365, 415, 453, 507, 563, 627, 669,
    714, 782, 860, 914, 1000, 1062, 1128, 1193, 1267, 1373, 1455, 1541, 1631, 1725, 1812, 1914,
    1992, 2102, 2216, 2334,
)  # fmt: skip
MAX_PHONE_TO_PHONE_VERSION = 25  # practical screen-to-camera ceiling we assume (hypothesis)


class Status(IntEnum):
    OK = 0
    NO_ANSWER = 1
    NEED = 2


@dataclass(frozen=True, slots=True)
class Entry:
    last_ok: int  # minutes since the incident epoch; -1 = never seen
    status: Status
    status_at: int  # minute of the latest status event; -1 = none


EMPTY = Entry(-1, Status.OK, -1)


def join(a: Entry, b: Entry) -> Entry:
    """Lattice join: max last_ok; latest status wins, ties broken toward the more urgent status."""
    last_ok = max(a.last_ok, b.last_ok)
    sa, sb = (a.status_at, int(a.status)), (b.status_at, int(b.status))
    latest = a if sa >= sb else b
    return Entry(last_ok, latest.status, latest.status_at)


@dataclass(slots=True)
class Ledger:
    entries: dict[int, Entry] = field(default_factory=dict)

    def record(self, flat: int, status: Status, minute: int) -> None:
        last_ok = minute if status is Status.OK else -1
        self.entries[flat] = join(self.entries.get(flat, EMPTY), Entry(last_ok, status, minute))

    def merge(self, other: "Ledger", offset: int = 0, now: int | None = None) -> None:
        """Join `other` into self, shifting its stamps by `offset` and clamping to `now`."""
        for flat, e in other.entries.items():
            shifted = Entry(
                _shift(e.last_ok, offset, now), e.status, _shift(e.status_at, offset, now)
            )
            self.entries[flat] = join(self.entries.get(flat, EMPTY), shifted)

    def ranking(self, flats: list[int], now: int) -> list[int]:
        """Knock order: NEED, then NO_ANSWER, then longest since last OK (never seen first)."""

        def key(flat: int) -> tuple[int, int, int]:
            e = self.entries.get(flat, EMPTY)
            urgency = {Status.NEED: 0, Status.NO_ANSWER: 1, Status.OK: 2}[e.status]
            since = now - e.last_ok if e.last_ok >= 0 else 10**9
            return (urgency, -since, flat)

        return sorted(flats, key=key)


def _shift(minute: int, offset: int, now: int | None) -> int:
    if minute < 0:
        return minute
    shifted = minute + offset
    return min(shifted, now) if now is not None else shifted


# ---------------------------------------------------------------- sticker (door QR)
STICKER = struct.Struct(">IH")  # block id, opaque flat token


def make_sticker(secret: bytes, block: int, token: int) -> str:
    body = STICKER.pack(block, token)
    return base45_encode(body + sign(secret, body))


def read_sticker(public: bytes, text: str) -> tuple[int, int] | None:
    try:
        raw = base45_decode(text)
    except (ValueError, KeyError):
        return None
    body, sig = raw[: STICKER.size], raw[STICKER.size :]
    if len(raw) != STICKER.size + 64 or not verify(public, body, sig):
        return None
    block, token = STICKER.unpack(body)
    return block, token


# ---------------------------------------------------------------- snapshot (phone-to-phone QR)
HEADER = struct.Struct(">BIHIx")  # version, block id, device id, sender clock (min), pad
RECORD = struct.Struct(">HHH")  # flat token, last_ok (0xFFFF = never), status<<14 | status minute
NEVER = 0xFFFF
MAX_MINUTE = (1 << 14) - 1  # 11.4 days since the epoch; a longer outage re-bases the epoch


def encode_snapshot(secret: bytes, block: int, device: int, now: int, ledger: Ledger) -> bytes:
    """Signed binary snapshot: 6 bytes per flat, lossless."""
    body = bytearray(HEADER.pack(1, block, device, now))
    for flat in sorted(ledger.entries):
        e = ledger.entries[flat]
        if e.status_at > MAX_MINUTE or e.last_ok > MAX_MINUTE:
            raise ValueError("minute out of range; re-base the epoch")
        last_ok = NEVER if e.last_ok < 0 else e.last_ok
        body += RECORD.pack(flat, last_ok, (int(e.status) << 14) | max(0, e.status_at))
    return bytes(body) + sign(secret, bytes(body))


def decode_snapshot(public: bytes, data: bytes) -> tuple[int, int, int, Ledger] | None:
    body, sig = data[:-64], data[-64:]
    if len(data) < HEADER.size + 64 or (len(body) - HEADER.size) % RECORD.size:
        return None
    if not verify(public, body, sig):
        return None
    _, block, device, sent_at = HEADER.unpack_from(body)
    ledger = Ledger()
    for off in range(HEADER.size, len(body), RECORD.size):
        flat, last_ok, packed = RECORD.unpack_from(body, off)
        status, status_at = Status(packed >> 14), packed & MAX_MINUTE
        entry = Entry(-1 if last_ok == NEVER else last_ok, status, status_at)
        ledger.entries[flat] = (
            EMPTY if entry.last_ok < 0 and status_at == 0 and status is Status.OK else entry
        )
    return block, device, sent_at, ledger


def qr_version(n_bytes: int, base45: bool = True) -> int | None:
    """Smallest QR version (level M) that holds the payload, alphanumeric mode if Base45."""
    for version, codewords in enumerate(DATA_CODEWORDS_M, start=1):
        bits = codewords * 8 - 4
        if base45:
            chars = (n_bytes // 2) * 3 + (n_bytes % 2) * 2
            need = (9 if version < 10 else 11 if version < 27 else 13) + 11 * (chars // 2)
            need += 6 * (chars % 2)
        else:
            need = (8 if version < 10 else 16) + 8 * n_bytes
        if need <= bits:
            return version
    return None
