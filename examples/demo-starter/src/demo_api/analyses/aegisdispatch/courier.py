import json
from base64 import urlsafe_b64encode
from collections.abc import Iterable
from struct import Struct

from .models import CourierPacket, RoadUpdate

VERSION = 1
# Road ID, two flag bits (closed + field verified), replica ID, uint16 logical clock.
RECORD = Struct(">BBBH")


def rank(update: RoadUpdate) -> tuple[int, int, bool, int]:
    return update.authority, update.clock, update.blocked, update.replica


def merge(*replicas: Iterable[RoadUpdate]) -> list[RoadUpdate]:
    winners: dict[int, RoadUpdate] = {}
    for replica in replicas:
        for update in replica:
            current = winners.get(update.road_id)
            if current is None or rank(update) > rank(current):
                winners[update.road_id] = update
    return sorted(winners.values(), key=lambda update: update.road_id)


def encode(updates: list[RoadUpdate]) -> bytes:
    updates = merge(updates)
    return bytes((VERSION, len(updates))) + b"".join(
        RECORD.pack(u.road_id, int(u.blocked) | (u.authority << 1), u.replica, u.clock)
        for u in updates
    )


def decode(payload: bytes, known_roads: set[int]) -> list[RoadUpdate]:
    if len(payload) < 2 or payload[0] != VERSION or len(payload) != 2 + payload[1] * RECORD.size:
        raise ValueError("Invalid courier version or length")
    updates: list[RoadUpdate] = []
    for road_id, flags, replica, clock in RECORD.iter_unpack(payload[2:]):
        if (
            road_id not in known_roads
            or flags > 3
            or not replica
            or not clock
            or (updates and road_id <= updates[-1].road_id)
        ):
            raise ValueError("Invalid courier record")
        updates.append(
            RoadUpdate(
                road_id=road_id,
                blocked=bool(flags & 1),
                authority=1 if flags & 2 else 0,
                replica=replica,
                clock=clock,
            )
        )
    return updates


def describe(payload: bytes, updates: list[RoadUpdate]) -> CourierPacket:
    equivalent_json = json.dumps(
        [u.model_dump() for u in updates], separators=(",", ":"), ensure_ascii=False
    ).encode()
    return CourierPacket(
        hex=payload.hex(" "),
        base64url=urlsafe_b64encode(payload).decode("ascii").rstrip("="),
        binary_bytes=len(payload),
        json_bytes=len(equivalent_json),
    )


def blocked_roads(updates: Iterable[RoadUpdate]) -> set[int]:
    return {u.road_id for u in merge(updates) if u.blocked}
