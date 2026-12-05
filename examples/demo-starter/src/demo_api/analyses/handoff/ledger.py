"""Grow-only, signature-checked handoff log with derived status (pending / acked / overdue).

Every replica stores raw signed wire records keyed by digest. Merge is set union, so it is
commutative, associative and idempotent (a G-Set CRDT): replays are no-ops, and any order of
exchanges converges. Status is *derived* from the records and a clock, never stored, so a reload
from persisted records reproduces "overdue" exactly — there is no flag that a crash can lose.
"""

import hashlib
import json
from dataclasses import dataclass, field
from enum import StrEnum

from demo_api.analyses.handoff.protocol import (
    Ack,
    Handoff,
    digest_of,
    verify_ack,
    verify_handoff,
)


class Status(StrEnum):
    PENDING = "pending"
    ACKED = "acked"
    OVERDUE = "overdue"
    CONFLICT = "conflict"  # same (sender, seq) signed twice with different content


@dataclass(slots=True)
class Ledger:
    keys: dict[int, bytes]
    handoffs: dict[bytes, bytes] = field(default_factory=dict)  # digest -> wire
    acks: dict[bytes, bytes] = field(default_factory=dict)  # sha256(ack wire) -> wire
    rejected: int = 0
    duplicates: int = 0
    _parsed: dict[bytes, Handoff] = field(default_factory=dict)
    _acked: dict[bytes, Ack] = field(default_factory=dict)  # handoff digest -> first valid ack
    _orphans: dict[bytes, list[Ack]] = field(default_factory=dict)

    def add_handoff(self, wire: bytes) -> bytes | None:
        """Insert a scanned handoff; returns its digest, or None when the signature fails."""
        digest = digest_of(wire)
        if digest in self.handoffs:
            self.duplicates += 1
            return digest
        h = verify_handoff(wire, self.keys)
        if h is None:
            self.rejected += 1
            return None
        self.handoffs[digest] = wire
        self._parsed[digest] = h
        for ack in self._orphans.pop(digest, []):  # acks that arrived before their handoff
            self._bind(ack)
        return digest

    def add_ack(self, wire: bytes) -> bool:
        """Insert a scanned ack; accepted only if signed by the receiver the handoff names."""
        key = hashlib.sha256(wire).digest()
        if key in self.acks:
            self.duplicates += 1
            return True
        ack = verify_ack(wire, self.keys)
        if ack is None:
            self.rejected += 1
            return False
        self.acks[key] = wire
        self._bind(ack)
        return True

    def _bind(self, ack: Ack) -> None:
        h = self._parsed.get(ack.digest)
        if h is None:
            self._orphans.setdefault(ack.digest, []).append(ack)
        elif h.receiver == ack.receiver:
            best = self._acked.get(ack.digest)
            if best is None or ack.acked_min < best.acked_min:
                self._acked[ack.digest] = ack

    def merge(self, other: "Ledger") -> None:
        for wire in other.handoffs.values():
            self.add_handoff(wire)
        for wire in other.acks.values():
            self.add_ack(wire)

    def status(self, digest: bytes, now_min: int) -> Status:
        h = self._parsed[digest]
        twins = [d for d, o in self._parsed.items() if (o.sender, o.seq) == (h.sender, h.seq)]
        if len(twins) > 1:
            return Status.CONFLICT
        if digest in self._acked:
            return Status.ACKED
        if now_min > h.created_min + h.deadline_min:
            return Status.OVERDUE
        return Status.PENDING

    def board(self, now_min: int) -> dict[str, int]:
        counts = {s.value: 0 for s in Status}
        for d in self.handoffs:
            counts[self.status(d, now_min).value] += 1
        return counts

    def state_hash(self) -> str:
        """Order-independent fingerprint used to check convergence across replicas."""
        items = sorted(self.handoffs) + sorted(self.acks)
        return hashlib.sha256(b"".join(items)).hexdigest()[:16]

    def to_json(self) -> str:
        return json.dumps(
            {"h": sorted(w.hex() for w in self.handoffs.values()),
             "a": sorted(w.hex() for w in self.acks.values())}
        )  # fmt: skip

    @classmethod
    def from_json(cls, text: str, keys: dict[int, bytes]) -> "Ledger":
        doc = json.loads(text)
        ledger = cls(keys)
        for w in doc["h"]:
            ledger.add_handoff(bytes.fromhex(w))
        for w in doc["a"]:
            ledger.add_ack(bytes.fromhex(w))
        return ledger
