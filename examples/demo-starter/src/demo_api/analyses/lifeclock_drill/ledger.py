"""Single-issuer fuel reservations for offline tablets.

Tablets never decrement a shared counter. They create a *pending* request; only the issuer (the
crisis-centre fuel desk) turns it into a grant, and only while the litres it has already granted
stay within its pool. A grant is an Ed25519 signature over (request id, litres, issuer sequence);
a tablet shows "confirmed" only for grants that verify against the issuer's pinned public key.
Everything else stays "pending". Sync is a set union of requests and grants (QR or network), so
any exchange order converges and no exchange can mint litres.

Baselines are what the current LifeClock / a shared spreadsheet would do offline:
- `local_counter`: each tablet approves against its own view of the remaining pool.
- `merged_allocate`: tablets show the result of a deterministic resolver over the state they
  have seen so far (the current LifeClock `allocate`), which can later be revoked after a merge.
"""

import random
import struct
from dataclasses import dataclass, field

from demo_api.analyses.lifeclock_drill import ed25519

REQ_FMT = ">BB6sBHBI"  # version, kind, request id, consumer, litres, priority, created_s
GRANT_FMT = ">6sHI"  # request id, granted litres, issuer sequence (signed body)
REQ_BYTES = struct.calcsize(REQ_FMT)
GRANT_BODY_BYTES = struct.calcsize(GRANT_FMT)
GRANT_BYTES = 2 + GRANT_BODY_BYTES + 64

# ISO/IEC 18004 byte-mode capacity, error correction level M, versions 1..40 (transcribed).
QR_BYTES_M = (
    14, 26, 42, 62, 84, 106, 122, 152, 180, 213, 251, 287, 331, 362, 412, 450, 504, 560, 624, 666,
    711, 779, 857, 911, 997, 1059, 1125, 1190, 1264, 1370, 1452, 1538, 1628, 1722, 1809, 1911,
    1989, 2099, 2213, 2331,
)  # fmt: skip


def qr_version_m(n_bytes: int) -> int | None:
    for version, cap in enumerate(QR_BYTES_M, start=1):
        if n_bytes <= cap:
            return version
    return None


def b64_len(n_bytes: int) -> int:
    return 4 * ((n_bytes + 2) // 3)


@dataclass(frozen=True, slots=True)
class Request:
    req_id: bytes  # 6 random bytes from the tablet
    consumer: int
    litres: int
    priority: int  # 0 = Group 2 life-critical
    created_s: int

    def pack(self) -> bytes:
        return struct.pack(
            REQ_FMT, 1, 1, self.req_id, self.consumer, self.litres, self.priority, self.created_s
        )


@dataclass(frozen=True, slots=True)
class Grant:
    req_id: bytes
    litres: int
    seq: int
    sig: bytes

    def body(self) -> bytes:
        return struct.pack(GRANT_FMT, self.req_id, self.litres, self.seq)

    def pack(self) -> bytes:
        return bytes((1, 2)) + self.body() + self.sig


class Issuer:
    def __init__(self, secret: bytes, pool_l: int) -> None:
        self.secret = secret
        self.public = ed25519.public_key(secret)
        self.pool_l = pool_l
        self.granted_l = 0
        self.seq = 0
        self.known: dict[bytes, Request] = {}
        self.grants: dict[bytes, Grant] = {}

    def receive(self, requests: dict[bytes, Request]) -> None:
        for rid, r in requests.items():
            self.known.setdefault(rid, r)

    def decide(self) -> list[Grant]:
        """Grant whole requests in (priority, created) order while the pool lasts; never partial."""
        new: list[Grant] = []
        for r in sorted(self.known.values(), key=lambda x: (x.priority, x.created_s, x.req_id)):
            if r.req_id in self.grants or self.granted_l + r.litres > self.pool_l:
                continue
            self.seq += 1
            body = struct.pack(GRANT_FMT, r.req_id, r.litres, self.seq)
            g = Grant(r.req_id, r.litres, self.seq, ed25519.sign(self.secret, body))
            self.grants[r.req_id] = g
            self.granted_l += r.litres
            new.append(g)
        return new


@dataclass(slots=True)
class Tablet:
    name: str
    issuer_public: bytes
    requests: dict[bytes, Request] = field(default_factory=dict)
    grants: dict[bytes, Grant] = field(default_factory=dict)
    rejected: int = 0

    def accept_grant(self, g: Grant) -> None:
        if g.req_id in self.grants:
            return
        if ed25519.verify(self.issuer_public, g.body(), g.sig):
            self.grants[g.req_id] = g
        else:
            self.rejected += 1

    def merge(self, other: "Tablet") -> None:
        for rid, r in other.requests.items():
            self.requests.setdefault(rid, r)
        for g in list(other.grants.values()):
            self.accept_grant(g)

    def confirmed_l(self) -> int:
        return sum(g.litres for g in self.grants.values())


@dataclass(frozen=True, slots=True)
class SyncOutcome:
    pool_l: int
    requested_l: int
    candidate_promised_l: int  # union of confirmed grants across all tablets
    candidate_pending_end: int
    issuer_unseen_end: int  # real requests that never reached the issuer (sync liveness cost)
    candidate_rounds_to_confirm: tuple[int, ...]
    forged_accepted: int
    forged_rejected: int
    rogue_request_granted: int  # unsigned request from a rogue tablet that the issuer granted
    converged: bool
    counter_promised_l: int  # local-counter baseline
    allocate_revoked: int  # merged-allocate baseline: promises shown, then withdrawn


def simulate_partitions(
    seed: int,
    n_tablets: int,
    pool_l: int,
    n_requests: int,
    rounds: int,
    p_link: float,
    issuer_up: float,
    forge: bool = False,
    issuer_lost: bool = False,
) -> SyncOutcome:
    """Random partitions: each round a random subset of tablet pairs exchange (QR or LAN).

    Tablet 0 sits next to the issuer and talks to it with probability `issuer_up` per round.
    Requests appear at random tablets over the first half of the run.
    """
    rng = random.Random(seed)
    secret = rng.randbytes(32)
    issuer = Issuer(secret, pool_l)
    tablets = [Tablet(f"t{i}", issuer.public) for i in range(n_tablets)]
    created_round: dict[bytes, int] = {}
    confirm_round: dict[bytes, int] = {}

    # baseline state: per tablet "approved" sets, per tablet seen requests
    counter_seen: list[dict[bytes, Request]] = [{} for _ in range(n_tablets)]
    counter_approved: list[set[bytes]] = [set() for _ in range(n_tablets)]
    shown_alloc: list[set[bytes]] = [set() for _ in range(n_tablets)]
    revoked: set[tuple[int, bytes]] = set()

    arrivals = sorted(rng.randrange(max(rounds // 2, 1)) for _ in range(n_requests))
    forged_rejected = 0
    fake_ids: set[bytes] = set()
    for rnd in range(rounds):
        for _ in range(arrivals.count(rnd)):
            i = rng.randrange(n_tablets)
            r = Request(
                rng.randbytes(6),
                rng.randrange(1, 8),
                rng.choice((100, 200, 300, 400, 500, 800)),
                rng.choice((0, 1, 1, 2, 2, 2)),
                rnd * 60 + rng.randrange(60),
            )
            tablets[i].requests[r.req_id] = r
            created_round[r.req_id] = rnd
            counter_seen[i][r.req_id] = r
            # local-counter baseline approves if its local view still has room
            approved_l = sum(counter_seen[i][q].litres for q in counter_approved[i])
            if approved_l + r.litres <= pool_l:
                counter_approved[i].add(r.req_id)
        if forge and rnd == rounds // 3:
            bad_secret = rng.randbytes(32)
            fake = Request(rng.randbytes(6), 7, 800, 0, rnd * 60)
            body = struct.pack(GRANT_FMT, fake.req_id, fake.litres, 999)
            forged = Grant(fake.req_id, fake.litres, 999, ed25519.sign(bad_secret, body))
            target = tablets[rng.randrange(n_tablets)]
            target.requests[fake.req_id] = fake
            fake_ids.add(fake.req_id)
            before = target.rejected
            target.accept_grant(forged)
            # replay a real grant onto a different request id: signature must not transfer
            if issuer.grants:
                real = next(iter(issuer.grants.values()))
                target.accept_grant(Grant(fake.req_id, real.litres, real.seq, real.sig))
            forged_rejected += target.rejected - before
        # issuer contact via tablet 0
        if not issuer_lost and rng.random() < issuer_up:
            issuer.receive(tablets[0].requests)
            issuer.decide()
            for g in issuer.grants.values():
                tablets[0].accept_grant(g)
        # random pairwise exchanges (partitions = pairs that do not meet this round)
        for a in range(n_tablets):
            for b in range(a + 1, n_tablets):
                if rng.random() < p_link:
                    tablets[a].merge(tablets[b])
                    tablets[b].merge(tablets[a])
                    for x, y in ((a, b), (b, a)):
                        for rid in counter_seen[y]:
                            counter_seen[x].setdefault(rid, counter_seen[y][rid])
        for t in tablets:
            for rid in t.grants:
                confirm_round.setdefault(rid, rnd)
        # merged-allocate baseline: show grants from priority resolver over seen requests
        for i in range(n_tablets):
            remaining = pool_l
            now: set[bytes] = set()
            for r in sorted(
                counter_seen[i].values(), key=lambda x: (x.priority, x.created_s, x.req_id)
            ):
                if r.litres <= remaining:
                    remaining -= r.litres
                    now.add(r.req_id)
            for rid in shown_alloc[i] - now:
                revoked.add((i, rid))
            shown_alloc[i] |= now

    union: dict[bytes, Grant] = {}
    for t in tablets:
        union.update(t.grants)
    final = [tuple(sorted(t.grants)) for t in tablets]
    counter_union: dict[bytes, int] = {}
    for i in range(n_tablets):
        for rid in counter_approved[i]:
            counter_union[rid] = counter_seen[i][rid].litres
    all_requests = {rid: r for t in tablets for rid, r in t.requests.items()}
    real_requests = {rid: r for rid, r in all_requests.items() if rid in created_round}
    return SyncOutcome(
        pool_l=pool_l,
        requested_l=sum(r.litres for r in real_requests.values()),
        candidate_promised_l=sum(g.litres for g in union.values()),
        candidate_pending_end=sum(1 for rid in real_requests if rid not in union),
        issuer_unseen_end=sum(1 for rid in real_requests if rid not in issuer.known),
        candidate_rounds_to_confirm=tuple(
            confirm_round[rid] - created_round[rid]
            for rid in sorted(confirm_round)
            if rid in created_round
        ),
        forged_accepted=sum(1 for t in tablets for g in t.grants.values() if g.seq == 999),
        forged_rejected=forged_rejected,
        rogue_request_granted=sum(1 for rid in union if rid in fake_ids),
        converged=len(set(final)) == 1,
        counter_promised_l=sum(counter_union.values()),
        allocate_revoked=len({rid for _, rid in revoked}),
    )
