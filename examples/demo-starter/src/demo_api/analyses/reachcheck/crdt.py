"""Per-address reach observations as a grow-only set (G-Set) CRDT.

Every tap ("heard the siren", "did not hear", "warned in person", "nobody home") is an immutable
`Observation` keyed by `(device, seq)`. Replicas merge by set union, so merge is commutative,
associative and idempotent and no acknowledgement is ever overwritten (unlike a paper tally or a
per-street last-write-wins row). The per-address status is a deterministic, monotone view:

- `reached`: an in-person warning (sołtys / volunteer), or a "heard" tap from a device enrolled at
  that address. A "heard" tap from a device enrolled elsewhere is ignored (anti-spam binding).
- `not_heard`: only "not heard" taps from enrolled devices (top of the door-knock list).
- `nobody_home`: visited, nobody answered (stays on the list).
- `unknown`: no usable observation.
"""

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Literal

ReachStatus = Literal["reached", "not_heard", "nobody_home", "unknown"]


class Kind(IntEnum):
    HEARD_SIREN = 0
    HEARD_SMS = 1
    NOT_HEARD = 2
    WARNED_IN_PERSON = 3
    NOBODY_HOME = 4


HEARD = (Kind.HEARD_SIREN, Kind.HEARD_SMS)
VOLUNTEER_KINDS = (Kind.WARNED_IN_PERSON, Kind.NOBODY_HOME)


@dataclass(frozen=True, slots=True, order=True)
class Observation:
    device: int  # 0..255; volunteers are listed in `ReachState.volunteers`
    seq: int  # per-device counter, 0..65535
    addr: int  # address id, 0..65535
    kind: Kind
    t_min: int  # device-local minutes since the alert (may be skewed)


@dataclass(slots=True)
class ReachState:
    obs: dict[tuple[int, int], Observation] = field(default_factory=dict)
    enrolled: dict[int, int] = field(default_factory=dict)  # device -> home address
    volunteers: frozenset[int] = frozenset()

    def add(self, o: Observation) -> None:
        self.obs.setdefault((o.device, o.seq), o)

    def merge(self, other: "ReachState") -> "ReachState":
        merged = ReachState(dict(self.obs), {**self.enrolled, **other.enrolled})
        merged.volunteers = self.volunteers | other.volunteers
        for key in sorted(other.obs):
            merged.obs.setdefault(key, other.obs[key])
        return merged

    def canonical(self) -> tuple[Observation, ...]:
        return tuple(sorted(self.obs.values()))

    def trusted(self, o: Observation) -> bool:
        if o.kind in VOLUNTEER_KINDS:
            return o.device in self.volunteers
        return self.enrolled.get(o.device) == o.addr

    def status(self) -> dict[int, ReachStatus]:
        out: dict[int, ReachStatus] = {}
        rank = {"unknown": 0, "nobody_home": 1, "not_heard": 2, "reached": 3}
        for o in self.obs.values():
            if not self.trusted(o):
                continue
            s: ReachStatus
            if o.kind in HEARD or o.kind == Kind.WARNED_IN_PERSON:
                s = "reached"
            elif o.kind == Kind.NOT_HEARD:
                s = "not_heard"
            else:
                s = "nobody_home"
            if rank[s] > rank[out.get(o.addr, "unknown")]:
                out[o.addr] = s
        return out

    def first_reach_min(self, offsets: dict[int, int] | None = None) -> dict[int, int]:
        """Earliest trusted reach time per address, corrected by known per-device clock offsets."""
        offsets = offsets or {}
        out: dict[int, int] = {}
        for o in self.obs.values():
            if self.trusted(o) and (o.kind in HEARD or o.kind == Kind.WARNED_IN_PERSON):
                t = o.t_min - offsets.get(o.device, 0)
                out[o.addr] = min(t, out.get(o.addr, t))
        return out


def lww_street_tally(observations: list[Observation], street_of: dict[int, int]) -> set[int]:
    """Baseline: one paper/spreadsheet row per street, last writer (by local time) wins.

    Returns the set of (addr) acknowledgements that survive; a later sheet for the same street
    replaces an earlier one, so acknowledgements written only on the earlier sheet are lost.
    """
    sheets: dict[tuple[int, int], set[int]] = {}
    stamp: dict[tuple[int, int], int] = {}
    for o in observations:
        key = (street_of[o.addr], o.device)
        sheets.setdefault(key, set()).add(o.addr)
        stamp[key] = max(stamp.get(key, o.t_min), o.t_min)
    winner: dict[int, tuple[int, int]] = {}
    for street, device in sorted(sheets):
        cand = (stamp[(street, device)], device)
        if street not in winner or cand > winner[street]:
            winner[street] = cand
    return {a for street, (_, dev) in winner.items() for a in sheets[(street, dev)]}
