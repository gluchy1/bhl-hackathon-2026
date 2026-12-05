"""Wire format for an offline incident handoff and its signed acknowledgement.

A handoff is one crisis report moved from one staff/HQ to another without a network: shown as a
static QR on the sender's screen, scanned by the receiver, or carried by a courier on paper/USB.
The receiver answers with an acknowledgement (ack) that is bound to the exact report bytes
(SHA-256 digest) and signed with the receiver's Ed25519 key, so a forged, replayed or misread ack
cannot mark a different report as delivered.

Binary layout (big-endian), then Base45 (RFC 9285) for QR alphanumeric mode:

- handoff: b"H" ver | sender u16 | receiver u16 | seq u32 | created_min u32 | deadline_min u16 |
  priority u8 | forward_to u16 | text_len u8 | text (UTF-8) | Ed25519 signature (64 B)
- ack:     b"A" ver | receiver u16 | acked_min u32 | handoff digest (16 B) | signature (64 B)

Ed25519 is the stdlib reference implementation already in `tarczapass/crypto.py`; the PWA would
use Web Crypto. Keys are assumed provisioned before the crisis (honest limit, see report).
"""

import hashlib
from dataclasses import dataclass
from struct import Struct

from demo_api.analyses.tarczapass.crypto import base45_decode, base45_encode, public_key, sign
from demo_api.analyses.tarczapass.crypto import verify as ed25519_verify

VERSION = 1
NO_FORWARD = 0
_HEAD = Struct(">cBHHIIHBHB")  # 20 bytes
_ACK = Struct(">cBHI16s")  # 24 bytes
SIG = 64
DIGEST = 16
MAX_TEXT = 255

# QR alphanumeric capacity at error-correction level M, versions 1..40 (ISO/IEC 18004 table 7).
QR_ALNUM_M = (
    20, 38, 61, 90, 122, 154, 178, 221, 262, 311, 366, 419, 483, 528, 600, 656, 734, 816, 909,
    970, 1035, 1134, 1248, 1326, 1451, 1542, 1637, 1732, 1839, 1994, 2113, 2238, 2369, 2506,
    2632, 2780, 2894, 3054, 3220, 3391,
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class Handoff:
    sender: int
    receiver: int
    seq: int
    created_min: int
    deadline_min: int
    priority: int
    text: str
    forward_to: int = NO_FORWARD


@dataclass(frozen=True, slots=True)
class Ack:
    receiver: int
    acked_min: int
    digest: bytes


def _handoff_body(h: Handoff) -> bytes:
    text = h.text.encode()
    if len(text) > MAX_TEXT:
        raise ValueError(f"report text is {len(text)} B; max {MAX_TEXT} B per QR handoff")
    head = _HEAD.pack(
        b"H", VERSION, h.sender, h.receiver, h.seq, h.created_min, h.deadline_min, h.priority,
        h.forward_to, len(text),
    )  # fmt: skip
    return head + text


def digest_of(wire: bytes) -> bytes:
    """Identity of a handoff: truncated SHA-256 over body *and* signature bytes."""
    return hashlib.sha256(wire).digest()[:DIGEST]


def encode_handoff(h: Handoff, secret: bytes) -> bytes:
    body = _handoff_body(h)
    return body + sign(secret, body)


def decode_handoff(wire: bytes) -> tuple[Handoff, bytes, bytes]:
    """Return (handoff, signed body, signature); raises ValueError on malformed input."""
    if len(wire) < _HEAD.size + SIG or wire[:1] != b"H" or wire[1] != VERSION:
        raise ValueError("not a v1 handoff")
    _, _, sender, receiver, seq, created, deadline, prio, fwd, n = _HEAD.unpack_from(wire)
    end = _HEAD.size + n
    if len(wire) != end + SIG:
        raise ValueError("handoff length mismatch")
    text = wire[_HEAD.size : end].decode()
    return (
        Handoff(sender, receiver, seq, created, deadline, prio, text, fwd),
        wire[:end],
        wire[end:],
    )


def verify_handoff(wire: bytes, keys: dict[int, bytes]) -> Handoff | None:
    try:
        h, body, sig = decode_handoff(wire)
    except (ValueError, UnicodeDecodeError):
        return None
    key = keys.get(h.sender)
    return h if key is not None and ed25519_verify(key, body, sig) else None


def encode_ack(ack: Ack, secret: bytes) -> bytes:
    body = _ACK.pack(b"A", VERSION, ack.receiver, ack.acked_min, ack.digest)
    return body + sign(secret, body)


def verify_ack(wire: bytes, keys: dict[int, bytes]) -> Ack | None:
    if len(wire) != _ACK.size + SIG or wire[:1] != b"A" or wire[1] != VERSION:
        return None
    _, _, receiver, acked, digest = _ACK.unpack_from(wire)
    key = keys.get(receiver)
    if key is None or not ed25519_verify(key, wire[: _ACK.size], wire[_ACK.size :]):
        return None
    return Ack(receiver, acked, digest)


def qr_text(wire: bytes) -> str:
    return base45_encode(wire)


def from_qr_text(text: str) -> bytes:
    return base45_decode(text)


def qr_version(chars: int) -> int | None:
    """Smallest QR version (level M, alphanumeric) holding `chars`, or None if > version 40."""
    for version, capacity in enumerate(QR_ALNUM_M, start=1):
        if chars <= capacity:
            return version
    return None


def node_secret(node: int) -> bytes:
    """Deterministic demo key per node (a real deployment provisions random keys pre-crisis)."""
    return hashlib.sha256(b"handoff-demo-node-" + node.to_bytes(2, "big")).digest()


def node_keys(nodes: range | tuple[int, ...]) -> dict[int, bytes]:
    return {n: public_key(node_secret(n)) for n in nodes}
