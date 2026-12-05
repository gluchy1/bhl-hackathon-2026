"""Feasibility numbers for Puk-Puk: payload sizes vs QR capacity, Ed25519 timing, merge laws.

Run: `uv run --locked python -m demo_api.analyses.pukpuk.spike`
"""

import itertools
import random
import time

from demo_api.analyses.pukpuk.core import (
    MAX_PHONE_TO_PHONE_VERSION,
    Ledger,
    Status,
    decode_snapshot,
    encode_snapshot,
    join,
    make_sticker,
    qr_version,
    read_sticker,
)
from demo_api.analyses.tarczapass.crypto import base45_encode, public_key

SECRET = bytes(range(32))


def random_ledger(rng: random.Random, flats: int, now: int) -> Ledger:
    ledger = Ledger()
    for flat in range(flats):
        for _ in range(rng.randint(1, 3)):
            ledger.record(flat, rng.choice(list(Status)), rng.randint(0, now))
    return ledger


def merge_laws(trials: int = 300, seed: int = 7) -> int:
    """Count violations of commutativity, associativity, idempotence and order-independence."""
    rng = random.Random(seed)
    bad = 0
    for _ in range(trials):
        parts = [random_ledger(rng, 12, 4000) for _ in range(4)]
        results = set()
        for perm in itertools.permutations(parts):
            acc = Ledger()
            for p in perm:
                acc.merge(p)
            acc.merge(perm[0])  # duplicate delivery
            results.add(tuple(sorted(acc.entries.items())))
        bad += len(results) != 1
        a, b = parts[0].entries.get(0), parts[1].entries.get(0)
        if a and b:
            bad += join(a, b) != join(b, a) or join(a, a) != a
    return bad


def main() -> int:
    pub = public_key(SECRET)
    sticker = make_sticker(SECRET, 4242, 31337)
    t0 = time.perf_counter()
    ok = read_sticker(pub, sticker)
    verify_ms = (time.perf_counter() - t0) * 1000
    forged = sticker[:-3] + ("A" if sticker[-3] != "A" else "B") + sticker[-2:]
    print(
        f"sticker: {len(sticker)} Base45 chars -> QR v{qr_version(76)}-M; verify {verify_ms:.1f} ms"
    )
    print(
        f"sticker read back {ok}; tampered sticker accepted: {read_sticker(pub, forged) is not None}"
    )
    rng = random.Random(1)
    print("| Flats (with events) | Snapshot bytes | Base45 chars | QR version (M) | One QR? |")
    print("|---:|---:|---:|---:|---|")
    for flats in (20, 48, 80, 150, 300, 400):
        ledger = random_ledger(rng, flats, 4000)
        data = encode_snapshot(SECRET, 4242, 3, 4000, ledger)
        decoded = decode_snapshot(pub, data)
        assert decoded is not None
        assert decoded[3].entries == ledger.entries  # lossless round trip
        v = qr_version(len(data))
        fits = v is not None and v <= MAX_PHONE_TO_PHONE_VERSION
        chars = len(base45_encode(data))
        print(
            f"| {len(ledger.entries)} | {len(data)} | {chars} | {v or '>40'} | {'yes' if fits else 'no'} |"
        )
    t0 = time.perf_counter()
    for _ in range(10):
        Ledger().merge(random_ledger(rng, 80, 4000))
    print(f"merge 80 flats: {(time.perf_counter() - t0) * 100:.2f} ms each (incl. generation)")
    print(f"merge-law violations over 300 random 4-way gossip orders: {merge_laws()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
