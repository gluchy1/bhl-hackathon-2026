"""Signed, QR-sized observation batches for device-to-device / device-to-gmina sync.

Layout (big-endian):

    header  B version, H campaign id, B device id, B count            (5 bytes)
    obs     H seq, H addr, B kind, h t_min (signed)                    (7 bytes each)
    sig     64-byte Ed25519 over b"RC1" + header + obs                 (64 bytes)

The batch travels as Base45 (RFC 9285) text in QR alphanumeric mode. Capacity uses the ISO/IEC
18004 data-codeword counts at error-correction level M.
"""

import struct
from collections.abc import Sequence

from demo_api.analyses.reachcheck.crdt import Kind, Observation
from demo_api.analyses.tarczapass.crypto import base45_decode, base45_encode, sign, verify

VERSION = 1
HEADER = struct.Struct(">BHBB")
OBS = struct.Struct(">HHBh")
SIG_LEN = 64
DOMAIN = b"RC1"

# ISO/IEC 18004 Table 7: data codewords at ECC level M, versions 1..40
QR_DATA_CODEWORDS_M = (
    16, 28, 44, 64, 86, 108, 124, 154, 182, 216, 254, 290, 334, 365, 415, 453, 507, 563, 627, 669,
    714, 782, 860, 914, 1000, 1062, 1128, 1193, 1267, 1373, 1455, 1541, 1631, 1725, 1812, 1914,
    1992, 2102, 2216, 2334,
)  # fmt: skip


def qr_alnum_capacity_m(version: int) -> int:
    """Max alphanumeric characters at ECC M (mode 4 bits + count 9/11/13 bits, 11 bits per 2)."""
    count_bits = 9 if version <= 9 else 11 if version <= 26 else 13
    bits = QR_DATA_CODEWORDS_M[version - 1] * 8 - 4 - count_bits
    return bits // 11 * 2 + (1 if bits % 11 >= 6 else 0)


def min_qr_version(chars: int) -> int | None:
    for v in range(1, 41):
        if qr_alnum_capacity_m(v) >= chars:
            return v
    return None


def encode_batch(secret: bytes, campaign: int, device: int, obs: Sequence[Observation]) -> bytes:
    if len(obs) > 255:
        raise ValueError("at most 255 observations per batch")
    body = bytearray(HEADER.pack(VERSION, campaign, device, len(obs)))
    for o in obs:
        if o.device != device:
            raise ValueError("a batch carries one device's own observations")
        body += OBS.pack(o.seq, o.addr, int(o.kind), o.t_min)
    return bytes(body) + sign(secret, DOMAIN + bytes(body))


def decode_batch(data: bytes, public: bytes, campaign: int) -> tuple[int, list[Observation]] | None:
    """Returns (device, observations), or None if malformed, wrong campaign or bad signature."""
    if len(data) < HEADER.size + SIG_LEN:
        return None
    body, sig = data[:-SIG_LEN], data[-SIG_LEN:]
    version, camp, device, count = HEADER.unpack_from(body)
    if version != VERSION or camp != campaign or len(body) != HEADER.size + count * OBS.size:
        return None
    if not verify(public, DOMAIN + body, sig):
        return None
    out: list[Observation] = []
    for i in range(count):
        seq, addr, kind, t_min = OBS.unpack_from(body, HEADER.size + i * OBS.size)
        if kind > max(Kind):
            return None
        out.append(Observation(device, seq, addr, Kind(kind), t_min))
    return device, out


def to_qr_text(data: bytes) -> str:
    return base45_encode(data)


def from_qr_text(text: str) -> bytes:
    return base45_decode(text)


def max_obs_per_qr(version: int) -> int:
    """Largest observation count whose signed batch fits one QR of `version` at ECC M."""
    n = 0
    while n < 255:
        size = HEADER.size + (n + 1) * OBS.size + SIG_LEN
        if (size // 2) * 3 + (size % 2) * 2 > qr_alnum_capacity_m(version):
            break
        n += 1
    return n
