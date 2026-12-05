"""Minimal state-based CRDTs for the multi-tablet fuel ledger.

- `PNCounter`: fuel stock in litres (deposits/dispenses commute; merge = element-wise max).
- `LwwSet`: fuel reservations keyed by consumer, last-writer-wins on `(ts, replica)`; removals use
  a tombstone stamp (add wins only when strictly newer).
- `allocate`: deterministic, order-independent domain resolver run on the merged state: Group 2
  (OIOM / OR) is served first, then by priority class, then by stamp.

Merge is commutative, associative and idempotent, so tablets converge in any exchange order.
"""

from dataclasses import dataclass, field
from typing import Literal

Stamp = tuple[int, str]  # (seconds since outage sync window opened, replica id)
ReplicaId = Literal["hq", "maszynownia", "oiom"]


@dataclass(frozen=True, slots=True)
class Reservation:
    consumer: str
    liters: int
    stamp: Stamp


@dataclass(slots=True)
class PNCounter:
    p: dict[str, int] = field(default_factory=dict)
    n: dict[str, int] = field(default_factory=dict)

    def deposit(self, replica: str, liters: int) -> None:
        self.p[replica] = self.p.get(replica, 0) + liters

    def dispense(self, replica: str, liters: int) -> None:
        self.n[replica] = self.n.get(replica, 0) + liters

    @property
    def value(self) -> int:
        return sum(self.p.values()) - sum(self.n.values())

    def merge(self, other: "PNCounter") -> "PNCounter":
        return PNCounter(_max_merge(self.p, other.p), _max_merge(self.n, other.n))


@dataclass(slots=True)
class LwwSet:
    adds: dict[str, Reservation] = field(default_factory=dict)
    removes: dict[str, Stamp] = field(default_factory=dict)

    def reserve(self, reservation: Reservation) -> None:
        current = self.adds.get(reservation.consumer)
        if current is None or reservation.stamp > current.stamp:
            self.adds[reservation.consumer] = reservation

    def remove(self, consumer: str, stamp: Stamp) -> None:
        current = self.removes.get(consumer)
        if current is None or stamp > current:
            self.removes[consumer] = stamp

    def live(self) -> dict[str, Reservation]:
        return {
            consumer: r
            for consumer, r in self.adds.items()
            if consumer not in self.removes or r.stamp > self.removes[consumer]
        }

    def merge(self, other: "LwwSet") -> "LwwSet":
        merged = LwwSet(dict(self.adds), dict(self.removes))
        for r in other.adds.values():
            merged.reserve(r)
        for consumer, stamp in other.removes.items():
            merged.remove(consumer, stamp)
        return merged


@dataclass(slots=True)
class ReplicaState:
    ledger: PNCounter = field(default_factory=PNCounter)
    reservations: LwwSet = field(default_factory=LwwSet)

    def merge(self, other: "ReplicaState") -> "ReplicaState":
        return ReplicaState(
            self.ledger.merge(other.ledger), self.reservations.merge(other.reservations)
        )

    def copy(self) -> "ReplicaState":
        return ReplicaState(
            PNCounter(dict(self.ledger.p), dict(self.ledger.n)),
            LwwSet(dict(self.reservations.adds), dict(self.reservations.removes)),
        )

    def canonical(self) -> tuple:
        """Order-independent comparable form (used to prove convergence)."""
        live = sorted((r.consumer, r.liters, r.stamp) for r in self.reservations.live().values())
        return (
            tuple(sorted(self.ledger.p.items())),
            tuple(sorted(self.ledger.n.items())),
            tuple(live),
            tuple(sorted(self.reservations.removes.items())),
        )


def _max_merge(a: dict[str, int], b: dict[str, int]) -> dict[str, int]:
    return {k: max(a.get(k, 0), b.get(k, 0)) for k in sorted(a.keys() | b.keys())}


@dataclass(frozen=True, slots=True)
class Consumer:
    key: str
    label: str
    priority_class: int  # 0 = Group 2 life-critical, 1 = life-support, 2 = comfort / general
    wire_id: int


CONSUMERS: dict[str, Consumer] = {
    "oiom": Consumer("oiom", "OIOM generator feed", 0, 1),
    "or": Consumer("or", "Operating-room feed", 0, 2),
    "machine_room": Consumer("machine_room", "Maszynownia: HVAC & boilers", 2, 3),
}

REPLICA_WIRE_IDS: dict[str, int] = {"hq": 0, "maszynownia": 1, "oiom": 2}


@dataclass(frozen=True, slots=True)
class Grant:
    consumer: str
    requested_l: int
    granted_l: int
    stamp: Stamp


def allocate(state: ReplicaState) -> list[Grant]:
    """Priority-aware resolution: class first (Group 2 wins), earlier stamp breaks ties."""
    remaining = max(state.ledger.value, 0)
    ordered = sorted(
        state.reservations.live().values(),
        key=lambda r: (CONSUMERS[r.consumer].priority_class, r.stamp),
    )
    grants: list[Grant] = []
    for r in ordered:
        granted = min(r.liters, remaining)
        remaining -= granted
        grants.append(Grant(r.consumer, r.liters, granted, r.stamp))
    return grants


def allocate_lww(state: ReplicaState) -> list[Grant]:
    """Naive baseline: the most recent writer claims the shared pool first."""
    remaining = max(state.ledger.value, 0)
    ordered = sorted(state.reservations.live().values(), key=lambda r: r.stamp, reverse=True)
    grants: list[Grant] = []
    for r in ordered:
        granted = min(r.liters, remaining)
        remaining -= granted
        grants.append(Grant(r.consumer, r.liters, granted, r.stamp))
    return grants
