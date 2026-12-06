"""Layers 2–3: stage forecast with uncertainty, and the calibrated flood field.

Reference implementation for `web/src/sdk/flood.ts`; formulas and operation order must match.

Stage at horizon t (hours after the decision time), with `s = data_age_h + t`:

    H50 = H + rate * tau * (1 - exp(-s / tau))                       (damped trend)
        + up_gain * dH_up * (1 - exp(-max(0, s - lag) / tau))        (optional upstream wave)
    sigma = sigma0 + sigma_age * s + sigma_rate * |rate| * s
    H10 = H50 - 1.2816 * sigma,  H90 = H50 + 1.2816 * sigma
    h_q = max(0, k * (H_q - ref_cm) / 100)                            (metres above the river surface)

Cell c floods at quantile q only if the water reaches its spill level (hydraulic connectivity):

    spill_eff = rem if (levee_breach and c in ISOK breach zone) else spill
    depth_q = max(0, h_q - rem)   if h_q > 0 and h_q >= spill_eff   else 0
    p_flood = sigmoid(b + w_dh * clip(h50 - spill_eff, -3, 3) + w_q10*Q10 + w_q1*Q1 + w_q02*Q02
                      + w_breach*BREACH*levee_breach + w_slope*slope_deg/10 + w_gfm*GFM_seen)

GFM is one-sided: it only adds evidence where SAR saw water outside its exclusion mask.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Any

import numpy as np

from engine.pack import (
    GFM_EXCLUSION,
    GFM_FLOOD,
    ISOK_BREACH,
    ISOK_Q02,
    ISOK_Q1,
    ISOK_Q10,
    Pack,
)

Z90 = 1.2816
DH_CLIP = 3.0
OK, UNCERTAIN = "OK", "UNCERTAIN"


@dataclass(frozen=True)
class Weights:
    bias: float = -4.0
    dh: float = 2.0
    q10: float = 0.0
    q1: float = 0.0
    q02: float = 0.0
    breach: float = 0.0
    slope: float = 0.0
    gfm: float = 0.0


@dataclass(frozen=True)
class Model:
    """Calibrated scalars + logistic weights; serialised into each RegionPack as `model`."""

    k: float = 1.0
    tau_h: float = 12.0
    sigma0_cm: float = 15.0
    sigma_age_cm_h: float = 2.0
    sigma_rate: float = 0.5
    up_gain: float = 0.5
    max_age_h: float = 6.0
    use_terrain: bool = True
    use_connectivity: bool = True
    p_block: float = 0.6  # BLOCKED threshold (training-fold CSI-optimal map threshold)
    p_warn: float = 0.3  # CAUTION threshold (= p_block / 2)
    weights: Weights = field(default_factory=Weights)

    def to_json(self) -> dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_json(obj: dict[str, Any]) -> Model:
        data = dict(obj)
        data["weights"] = Weights(**data.get("weights", {}))
        return Model(**data)


@dataclass(frozen=True)
class FloodInput:
    stage_cm: float | None
    rate_cm_h: float = 0.0
    data_age_h: float = 0.0
    horizon_h: float = 0.0
    levee_breach: bool = False
    upstream_delta_cm: float = 0.0
    upstream_lag_h: float = 0.0
    use_gfm: bool = False


@dataclass(frozen=True)
class Gauge:
    ref_cm: float  # pre-event median stage (≈ river level in the DEM)
    warning_cm: float
    alarm_cm: float
    max_calibrated_cm: float


@dataclass(frozen=True)
class Stage:
    h10_cm: float
    h50_cm: float
    h90_cm: float
    w10_m: float  # water height above the river surface
    w50_m: float
    w90_m: float
    status: str
    reasons: tuple[str, ...]


def gauge_of(pack: Pack) -> Gauge:
    g = pack.meta["gauge"]
    return Gauge(
        ref_cm=float(g["ref_cm"]),
        warning_cm=float(g["warning_cm"]),
        alarm_cm=float(g["alarm_cm"]),
        max_calibrated_cm=float(g["max_calibrated_cm"]),
    )


def stage_at(inp: FloodInput, model: Model, gauge: Gauge, t_h: float) -> Stage:
    """Forecast stage quantiles `t_h` hours after the decision time."""
    reasons: list[str] = []
    if inp.stage_cm is None:
        top = model.k * (gauge.max_calibrated_cm - gauge.ref_cm) / 100.0
        return Stage(
            gauge.ref_cm,
            gauge.ref_cm,
            gauge.max_calibrated_cm,
            0.0,
            0.0,
            max(0.0, top),
            UNCERTAIN,
            ("no gauge reading",),
        )
    s = max(0.0, inp.data_age_h + t_h)
    h50 = inp.stage_cm + inp.rate_cm_h * model.tau_h * (1.0 - math.exp(-s / model.tau_h))
    if inp.upstream_delta_cm != 0.0:
        late = max(0.0, s - inp.upstream_lag_h)
        h50 = h50 + model.up_gain * inp.upstream_delta_cm * (1.0 - math.exp(-late / model.tau_h))
    sigma = model.sigma0_cm + model.sigma_age_cm_h * s + model.sigma_rate * abs(inp.rate_cm_h) * s
    h10 = h50 - Z90 * sigma
    h90 = h50 + Z90 * sigma
    if inp.data_age_h > model.max_age_h:
        reasons.append("stale gauge reading")
    if h90 > gauge.max_calibrated_cm:
        reasons.append("beyond calibrated range")
    w10 = max(0.0, model.k * (h10 - gauge.ref_cm) / 100.0)
    w50 = max(0.0, model.k * (h50 - gauge.ref_cm) / 100.0)
    w90 = max(0.0, model.k * (h90 - gauge.ref_cm) / 100.0)
    status = UNCERTAIN if reasons else OK
    return Stage(h10, h50, h90, w10, w50, w90, status, tuple(reasons))


@dataclass
class Field:
    depth10: np.ndarray
    depth50: np.ndarray
    depth90: np.ndarray
    prob: np.ndarray
    stage: Stage


class Terrain:
    """Static per-cell arrays derived once from a pack (the predictor's only view of the pack)."""

    def __init__(self, pack: Pack) -> None:
        self.rem = pack.terrain_m("rem")
        self.spill = pack.terrain_m("spill")
        self.isok = pack.arrays["isok"].astype(np.int64)
        self.slope_deg = pack.arrays["slope"].astype(np.float64) / 4.0
        gfm = pack.arrays.get("gfm")
        self.gfm = gfm.astype(np.int64) if gfm is not None else np.zeros_like(self.isok)
        self.gauge = gauge_of(pack)
        self.n = len(self.rem)


Z_CLIP = 40.0


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -Z_CLIP, Z_CLIP)))


def spill_effective(terrain: Terrain, model: Model, breach: bool) -> np.ndarray:
    spill = terrain.spill if model.use_connectivity else terrain.rem
    if breach:
        in_breach = (terrain.isok & ISOK_BREACH) != 0
        spill = np.where(in_breach, terrain.rem, spill)
    return spill


def logit_static(terrain: Terrain, model: Model, inp: FloodInput) -> np.ndarray:
    """Everything in the logit that does not depend on the water height."""
    w = model.weights
    isok = terrain.isok
    z = (
        w.bias
        + w.q10 * ((isok & ISOK_Q10) != 0)
        + w.q1 * ((isok & ISOK_Q1) != 0)
        + w.q02 * ((isok & ISOK_Q02) != 0)
        + w.slope * (terrain.slope_deg / 10.0)
    )
    if inp.levee_breach:
        z = z + w.breach * ((isok & ISOK_BREACH) != 0)
    if inp.use_gfm:
        seen = ((terrain.gfm & GFM_FLOOD) != 0) & ((terrain.gfm & GFM_EXCLUSION) == 0)
        z = z + w.gfm * seen
    return z


def predict_field(terrain: Terrain, model: Model, inp: FloodInput) -> Field:
    st = stage_at(inp, model, terrain.gauge, inp.horizon_h)
    spill = spill_effective(terrain, model, inp.levee_breach)
    depths = []
    for w_m in (st.w10_m, st.w50_m, st.w90_m):
        # At or below reference river stage (w_m <= 0), flood depth is strictly 0 even if a
        # channel or legacy pack cell has negative REM and spill == 0.
        if model.use_terrain and w_m > 0.0:
            d = np.where(w_m >= spill, w_m - terrain.rem, 0.0)
            depths.append(np.maximum(d, 0.0))
        else:
            depths.append(np.zeros(terrain.n))
    z = logit_static(terrain, model, inp)
    if model.use_terrain:
        z = z + model.weights.dh * np.clip(st.w50_m - spill, -DH_CLIP, DH_CLIP)
    return Field(depths[0], depths[1], depths[2], _sigmoid(z), st)


def cell_state(
    terrain: Terrain, model: Model, inp: FloodInput, st: Stage, cell: int
) -> tuple[float, float, float, float]:
    """Scalar version of `predict_field` for one cell (used by the router per edge sample)."""
    rem = float(terrain.rem[cell])
    spill = float(terrain.spill[cell]) if model.use_connectivity else rem
    isok = int(terrain.isok[cell])
    if inp.levee_breach and isok & ISOK_BREACH:
        spill = rem
    w = model.weights
    z = w.bias
    if isok & ISOK_Q10:
        z += w.q10
    if isok & ISOK_Q1:
        z += w.q1
    if isok & ISOK_Q02:
        z += w.q02
    z += w.slope * (float(terrain.slope_deg[cell]) / 10.0)
    if inp.levee_breach and isok & ISOK_BREACH:
        z += w.breach
    if inp.use_gfm:
        g = int(terrain.gfm[cell])
        if g & GFM_FLOOD and not g & GFM_EXCLUSION:
            z += w.gfm
    if model.use_terrain:
        z += w.dh * min(DH_CLIP, max(-DH_CLIP, st.w50_m - spill))
        d = [
            max(0.0, w_m - rem) if w_m > 0.0 and w_m >= spill else 0.0
            for w_m in (st.w10_m, st.w50_m, st.w90_m)
        ]
    else:
        d = [0.0, 0.0, 0.0]
    p = 1.0 / (1.0 + math.exp(-min(Z_CLIP, max(-Z_CLIP, z))))
    return d[0], d[1], d[2], p
