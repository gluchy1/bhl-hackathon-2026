"""Pieczęć wire format and offline verifier (stdlib only, reuses TarczaPass Ed25519/Base45).

A bulletin is a compact binary record signed by a gmina key. The gmina key is itself certified
by a root key (e.g. the voivode / RCB) through a 110-byte delegation cert that can ride *inside*
the QR, so a phone only needs one 32-byte root key pinned at install time to verify any gmina,
including one it has never seen. Revocation is a root-signed REVOKE bulletin that relays like
any other bulletin; a phone that never receives it cannot know (honest limit).

Layout (big-endian):
  ver u8 | kind u8 | issuer u32 (TERYT) | key_id u8 | topic u8 | seq u32 | issued u32 | expires u32
  | flags u8 | [cert 110 B if flags&1] | text_len u16 | text UTF-8 | signature 64
Times are minutes since 2026-01-01T00:00Z. The signature covers every byte before it.
"""

import struct
from dataclasses import dataclass, field
from enum import StrEnum

from demo_api.analyses.tarczapass import crypto

VERSION = 1
HEADER = struct.Struct(">BBIBBIIIB")
CERT = struct.Struct(">BIB32sII")  # root_key_id, issuer, key_id, pubkey, valid_from, valid_to
CERT_BYTES = CERT.size + 64
SIG_BYTES = 64

# QR alphanumeric-mode capacity (characters) at error correction M, versions 1..40 (ISO/IEC 18004).
QR_ALNUM_M = (
    20, 38, 61, 90, 122, 154, 178, 221, 262, 311, 366, 419, 483, 528, 600, 656, 734, 816, 909, 970,
    1035, 1134, 1248, 1326, 1451, 1542, 1637, 1732, 1839, 1994, 2113, 2238, 2369, 2506, 2632, 2780,
    2894, 3054, 3220, 3391,
)  # fmt: skip


class Kind(StrEnum):
    INFO = "info"
    ALERT = "alert"
    REBUT = "rebut"
    REVOKE = "revoke"


KINDS = tuple(Kind)


class Verdict(StrEnum):
    VERIFIED = "verified"
    TAMPERED = "tampered"
    UNKNOWN_ISSUER = "unknown_issuer"
    REVOKED = "revoked"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"
    MALFORMED = "malformed"


@dataclass(frozen=True, slots=True)
class Cert:
    root_key_id: int
    issuer: int
    key_id: int
    pubkey: bytes
    valid_from: int
    valid_to: int
    signature: bytes = b""

    def body(self) -> bytes:
        return CERT.pack(
            self.root_key_id, self.issuer, self.key_id, self.pubkey, self.valid_from, self.valid_to
        )


@dataclass(frozen=True, slots=True)
class Bulletin:
    kind: Kind
    issuer: int
    key_id: int
    topic: int
    seq: int
    issued: int
    expires: int
    text: str
    cert: Cert | None = None


def issue_cert(root_secret: bytes, root_key_id: int, cert: Cert) -> Cert:
    unsigned = Cert(
        root_key_id, cert.issuer, cert.key_id, cert.pubkey, cert.valid_from, cert.valid_to
    )
    return Cert(
        root_key_id,
        cert.issuer,
        cert.key_id,
        cert.pubkey,
        cert.valid_from,
        cert.valid_to,
        crypto.sign(root_secret, unsigned.body()),
    )


def _unsigned(b: Bulletin) -> bytes:
    flags = 1 if b.cert else 0
    head = HEADER.pack(
        VERSION, KINDS.index(b.kind), b.issuer, b.key_id, b.topic, b.seq, b.issued, b.expires, flags
    )
    cert = b.cert.body() + b.cert.signature if b.cert else b""
    text = b.text.encode()
    return head + cert + struct.pack(">H", len(text)) + text


def encode(b: Bulletin, secret: bytes) -> bytes:
    body = _unsigned(b)
    return body + crypto.sign(secret, body)


def decode(data: bytes) -> tuple[Bulletin, bytes, bytes]:
    """Parse wire bytes into (bulletin, signed_body, signature); raises ValueError if malformed."""
    if len(data) < HEADER.size + 2 + SIG_BYTES:
        raise ValueError("too short")
    ver, kind, issuer, key_id, topic, seq, issued, expires, flags = HEADER.unpack_from(data)
    if ver != VERSION or kind >= len(KINDS):
        raise ValueError("bad version/kind")
    pos = HEADER.size
    cert = None
    if flags & 1:
        if len(data) < pos + CERT_BYTES:
            raise ValueError("truncated cert")
        rk, ci, ck, pk, vf, vt = CERT.unpack_from(data, pos)
        cert = Cert(rk, ci, ck, pk, vf, vt, data[pos + CERT.size : pos + CERT_BYTES])
        pos += CERT_BYTES
    (n,) = struct.unpack_from(">H", data, pos)
    pos += 2
    if len(data) != pos + n + SIG_BYTES:
        raise ValueError("length mismatch")
    text = data[pos : pos + n].decode()
    bulletin = Bulletin(KINDS[kind], issuer, key_id, topic, seq, issued, expires, text, cert)
    return bulletin, data[: pos + n], data[pos + n :]


def to_qr_text(data: bytes) -> str:
    return crypto.base45_encode(data)


def from_qr_text(text: str) -> bytes:
    try:
        return crypto.base45_decode(text)
    except ValueError as exc:
        raise ValueError("bad base45") from exc


def qr_version(chars: int) -> int | None:
    """Smallest QR version (level M, alphanumeric) holding `chars`; None if > v40."""
    for version, capacity in enumerate(QR_ALNUM_M, start=1):
        if chars <= capacity:
            return version
    return None


@dataclass(slots=True)
class Phone:
    """Everything a resident's phone knows, offline."""

    roots: dict[int, bytes] = field(default_factory=dict)
    pinned: dict[tuple[int, int], bytes] = field(default_factory=dict)
    revoked: set[tuple[int, int]] = field(default_factory=set)
    last_seq: dict[tuple[int, int], int] = field(default_factory=dict)

    def key_for(self, b: Bulletin) -> bytes | None:
        if (b.issuer, b.key_id) in self.pinned:
            return self.pinned[(b.issuer, b.key_id)]
        if b.issuer == 0:  # root-signed (revocations)
            return self.roots.get(b.key_id)
        c = b.cert
        if c is None or c.issuer != b.issuer or c.key_id != b.key_id:
            return None
        root = self.roots.get(c.root_key_id)
        if root is None or not crypto.verify(root, c.body(), c.signature):
            return None
        if not c.valid_from <= b.issued <= c.valid_to:
            return None
        return c.pubkey

    def verify(self, qr_text: str, now: int, *, remember: bool = True) -> Verdict:
        try:
            b, body, sig = decode(from_qr_text(qr_text))
        except (ValueError, UnicodeDecodeError, struct.error):
            return Verdict.MALFORMED
        key = self.key_for(b)
        if key is None:
            # A cert that fails the root check is indistinguishable from an unknown issuer.
            return Verdict.UNKNOWN_ISSUER
        if not crypto.verify(key, body, sig):
            return Verdict.TAMPERED
        if (b.issuer, b.key_id) in self.revoked:
            return Verdict.REVOKED
        if now > b.expires:
            return Verdict.EXPIRED
        slot = (b.issuer, b.topic)
        if b.seq < self.last_seq.get(slot, -1):
            return Verdict.SUPERSEDED
        if remember:
            self.last_seq[slot] = max(b.seq, self.last_seq.get(slot, -1))
            if b.kind is Kind.REVOKE and b.issuer == 0:
                issuer, key_id = (int(x) for x in b.text.split(":"))
                self.revoked.add((issuer, key_id))
        return Verdict.VERIFIED
