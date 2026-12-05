"""Sentinel-1 change detection on VV backscatter (dB), metrics and an offline packing, stdlib only.

Rule (the common textbook threshold, not tuned on the backtest): a pixel is *new water* when it
was not dark before (VV >= WATER_DB), is dark after (VV < WATER_DB) and dropped by more than
MIN_DROP_DB; 4-connected patches smaller than MIN_PIXELS are speckle and removed. Grids are flat
row-major sequences; NaN means "no data" and yields NODATA.
"""

import math
import struct
import zlib
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

WATER_DB: Final = -18.0
MIN_DROP_DB: Final = 3.0
MIN_PIXELS: Final = 3
NODATA: Final = 255


def sieve(mask: bytearray, width: int, height: int, min_pixels: int) -> bytearray:
    """Drop 4-connected patches of 1s smaller than `min_pixels` (in place, also returned)."""
    if min_pixels <= 1:
        return mask
    seen = bytearray(len(mask))
    for start, value in enumerate(mask):
        if value != 1 or seen[start]:
            continue
        seen[start] = 1
        stack, patch = [start], []
        while stack:
            i = stack.pop()
            patch.append(i)
            x, y = i % width, i // width
            for j, ok in (
                (i - 1, x > 0),
                (i + 1, x < width - 1),
                (i - width, y > 0),
                (i + width, y < height - 1),
            ):
                if ok and mask[j] == 1 and not seen[j]:
                    seen[j] = 1
                    stack.append(j)
        if len(patch) < min_pixels:
            for i in patch:
                mask[i] = 0
    return mask


def change_mask(
    before: Sequence[float],
    after: Sequence[float],
    width: int,
    height: int,
    *,
    water_db: float = WATER_DB,
    min_drop_db: float = MIN_DROP_DB,
    min_pixels: int = MIN_PIXELS,
) -> bytearray:
    """1 = new water, 0 = not, NODATA where either date has no data."""
    out = bytearray(width * height)
    for i, (b, a) in enumerate(zip(before, after, strict=True)):
        if math.isnan(b) or math.isnan(a):
            out[i] = NODATA
        elif b >= water_db and a < water_db and b - a > min_drop_db:
            out[i] = 1
    return sieve(out, width, height, min_pixels)


def after_only_mask(
    after: Sequence[float], width: int, height: int, *, water_db: float = WATER_DB
) -> bytearray:
    """Simplest alternative: everything dark on the post-event image is water (no 'before')."""
    out = bytearray(width * height)
    for i, a in enumerate(after):
        out[i] = NODATA if math.isnan(a) else int(a < water_db)
    return sieve(out, width, height, MIN_PIXELS)


@dataclass(frozen=True)
class Score:
    tp: int
    fp: int
    fn: int

    @property
    def iou(self) -> float:
        d = self.tp + self.fp + self.fn
        return self.tp / d if d else 0.0

    @property
    def false_dry(self) -> float:
        """Share of truly flooded pixels the map shows as dry (the dangerous error)."""
        d = self.tp + self.fn
        return self.fn / d if d else 0.0

    @property
    def false_wet(self) -> float:
        """Share of pixels mapped as flooded that the reference calls dry."""
        d = self.tp + self.fp
        return self.fp / d if d else 0.0


def score(pred: Sequence[int], truth: Sequence[int], valid: Sequence[int] | None = None) -> Score:
    """Pixel confusion counts; NODATA in either map and `valid == 0` pixels are skipped."""
    tp = fp = fn = 0
    for i, (p, t) in enumerate(zip(pred, truth, strict=True)):
        if p == NODATA or t == NODATA or (valid is not None and not valid[i]):
            continue
        if p and t:
            tp += 1
        elif p:
            fp += 1
        elif t:
            fn += 1
    return Score(tp, fp, fn)


def pack(mask: Sequence[int], width: int, height: int) -> bytes:
    """Offline product: header + zlib(run lengths of alternating 0/1 runs, NODATA treated as 0)."""
    runs: list[int] = []
    current, length = 0, 0
    for v in mask:
        bit = 1 if v == 1 else 0
        if bit == current:
            length += 1
        else:
            runs.append(length)
            current, length = bit, 1
    runs.append(length)
    body = b"".join(_varint(r) for r in runs)
    return struct.pack("<HH", width, height) + zlib.compress(body, 9)


def unpack(blob: bytes) -> tuple[bytearray, int, int]:
    width, height = struct.unpack("<HH", blob[:4])
    body = zlib.decompress(blob[4:])
    out, bit, i = bytearray(), 0, 0
    while i < len(body):
        n, shift = 0, 0
        while True:
            byte = body[i]
            i += 1
            n |= (byte & 0x7F) << shift
            shift += 7
            if byte < 0x80:
                break
        out.extend(bytes([bit]) * n)
        bit ^= 1
    return out, width, height


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        byte = n & 0x7F
        n >>= 7
        out.append(byte | (0x80 if n else 0))
        if not n:
            return bytes(out)
