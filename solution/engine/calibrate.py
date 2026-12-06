"""Layer 3 calibration: fit `k` and the logistic weights on ONE region, never on the test region.

Training label = EMS EMSR756 observed flood (2024-09-15 05:01 UTC) inside the EMS area of interest,
permanent water excluded. Training stage = the best estimate of the gauge at image time
(daily means interpolated, see `regimes`). The fitted model is then applied blind to the other
region (cross-validation fold) and, as the mean of both folds, to zero-shot regions.

Deterministic: fixed k grid, Newton/IRLS with a small ridge, no randomness.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from engine.flood import DH_CLIP, FloodInput, Model, Terrain, Weights, predict_field, stage_at
from engine.pack import EMS_AOI, EMS_FLOOD, ISOK_Q02, ISOK_Q1, ISOK_Q10, Pack

K_GRID = tuple(round(0.30 + 0.05 * i, 2) for i in range(55))  # 0.30 .. 3.00
RIDGE = 1e-3
BREACH_PRIOR = 1.0  # uncalibrated (no breach in the training scenes); documented in data.md

# Daily means are assumed centred on 12:00 local (10:00 UTC); the image is 05:01 UTC on 15.09,
# i.e. 19 h after the 14.09 centre. Only the strict/trend regimes are free of future data.
HOURS_AFTER_14 = 19.0


def regimes(pack: Pack) -> dict[str, FloodInput]:
    """IMGW timing regimes for the image time. `asof_*` use only data known before 05:01 UTC."""
    s = pack.meta["gauge"]["daily_mean_cm"]
    d13, d14, d15 = float(s["2024-09-13"]), float(s["2024-09-14"]), float(s["2024-09-15"])
    rate = (d14 - d13) / 24.0
    return {
        "asof_strict": FloodInput(stage_cm=d14, data_age_h=HOURS_AFTER_14),
        "asof_trend": FloodInput(stage_cm=d14, rate_cm_h=rate, data_age_h=HOURS_AFTER_14),
        "proxy_live": FloodInput(stage_cm=d14 + (d15 - d14) * HOURS_AFTER_14 / 24.0),
        "sameday": FloodInput(stage_cm=d15),
    }


TRAIN_REGIME = "proxy_live"


@dataclass
class Labels:
    mask: np.ndarray  # cells scored: inside EMS AOI, not permanent water
    truth: np.ndarray  # EMS observed flood


def labels(pack: Pack) -> Labels:
    """Truth access lives here and in the backtest only, never in engine.flood / engine.router."""
    ems = pack.arrays["ems"]
    water = pack.arrays["water"].astype(bool)
    return Labels(mask=((ems & EMS_AOI) != 0) & ~water, truth=(ems & EMS_FLOOD) != 0)


def design(terrain: Terrain, model: Model, inp: FloodInput, use_gfm: bool) -> np.ndarray:
    cols = [np.ones(terrain.n)]
    if model.use_terrain:
        st_w = stage_at(inp, model, terrain.gauge, inp.horizon_h).w50_m
        spill = terrain.spill if model.use_connectivity else terrain.rem
        cols.append(np.clip(st_w - spill, -DH_CLIP, DH_CLIP))
    cols += [
        ((terrain.isok & ISOK_Q10) != 0).astype(float),
        ((terrain.isok & ISOK_Q1) != 0).astype(float),
        ((terrain.isok & ISOK_Q02) != 0).astype(float),
        terrain.slope_deg / 10.0,
    ]
    if use_gfm:
        from engine.pack import GFM_EXCLUSION, GFM_FLOOD

        cols.append(
            (((terrain.gfm & GFM_FLOOD) != 0) & ((terrain.gfm & GFM_EXCLUSION) == 0)).astype(float)
        )
    return np.column_stack(cols)


def _penalised_ll(x: np.ndarray, y: np.ndarray, beta: np.ndarray, reg: np.ndarray) -> float:
    z = x @ beta
    return float(np.sum(y * z - np.logaddexp(0.0, z))) - 0.5 * float(beta @ reg @ beta)


def fit_logistic(x: np.ndarray, y: np.ndarray, iters: int = 60) -> tuple[np.ndarray, float]:
    """Damped Newton (step halving on the penalised log-likelihood) with a small ridge."""
    beta = np.zeros(x.shape[1])
    beta[0] = np.log(max(y.mean(), 1e-6) / max(1 - y.mean(), 1e-6))
    reg = RIDGE * len(y) * np.eye(x.shape[1])
    reg[0, 0] = 0.0
    ll = _penalised_ll(x, y, beta, reg)
    for _ in range(iters):
        z = np.clip(x @ beta, -40.0, 40.0)
        p = 1.0 / (1.0 + np.exp(-z))
        w = p * (1 - p) + 1e-9
        grad = x.T @ (y - p) - reg @ beta
        hess = (x * w[:, None]).T @ x + reg
        step = np.linalg.solve(hess, grad)
        scale = 1.0
        accepted = False
        while scale > 1e-6:
            cand = beta + scale * step
            cand_ll = _penalised_ll(x, y, cand, reg)
            if cand_ll >= ll - 1e-12:
                accepted = True
                break
            scale /= 2.0
        if not accepted:
            break
        beta, improvement = cand, cand_ll - ll
        ll = cand_ll
        if abs(improvement) < 1e-7:
            break
    z = x @ beta
    return beta, float(np.sum(y * z - np.logaddexp(0.0, z)))


def to_weights(beta: np.ndarray, model: Model, use_gfm: bool) -> Weights:
    vals = beta.tolist()
    bias = vals.pop(0)
    dh = vals.pop(0) if model.use_terrain else 0.0
    q10, q1, q02, slope = vals[:4]
    gfm = max(0.0, vals[4]) if use_gfm else 0.0  # one-sided: SAR may only raise risk
    return Weights(
        bias=bias, dh=dh, q10=q10, q1=q1, q02=q02, breach=BREACH_PRIOR, slope=slope, gfm=gfm
    )


def csi_threshold(p: np.ndarray, truth: np.ndarray) -> tuple[float, float]:
    """Map threshold on the TRAINING fold maximising CSI (pre-registered rule)."""
    best_t, best_csi = 0.5, -1.0
    for t in np.round(np.arange(0.05, 0.951, 0.025), 3):
        pred = p >= t
        tp = int((pred & truth).sum())
        denom = int((pred | truth).sum())
        csi = tp / denom if denom else 0.0
        if csi > best_csi + 1e-12:
            best_t, best_csi = float(t), csi
    return best_t, best_csi


def fit(pack: Pack, base: Model | None = None, use_gfm: bool = False) -> Model:
    base = base or Model()
    terrain = Terrain(pack)
    lab = labels(pack)
    inp = regimes(pack)[TRAIN_REGIME]
    y = lab.truth[lab.mask].astype(float)
    best: tuple[float, float, np.ndarray] | None = None
    for k in K_GRID if base.use_terrain else (base.k,):
        model_k = replace(base, k=k)
        x = design(terrain, model_k, replace(inp, use_gfm=use_gfm), use_gfm)[lab.mask]
        beta, ll = fit_logistic(x, y)
        if best is None or ll > best[1] + 1e-9:
            best = (k, ll, beta)
    assert best is not None
    k, _, beta = best
    model = replace(base, k=k, weights=to_weights(beta, replace(base, k=k), use_gfm))
    field = predict_field(terrain, model, replace(inp, use_gfm=use_gfm))
    p_map, _ = csi_threshold(field.prob[lab.mask], lab.truth[lab.mask])
    return replace(model, p_block=p_map, p_warn=round(p_map / 2.0, 4))


def average(models: list[Model]) -> Model:
    """Zero-shot model: arithmetic mean of fold parameters (no region-specific fitting)."""
    first = models[0]
    wkeys = Weights.__dataclass_fields__.keys()
    weights = Weights(
        **{key: float(np.mean([getattr(m.weights, key) for m in models])) for key in wkeys}
    )
    return replace(
        first,
        k=float(np.mean([m.k for m in models])),
        p_block=float(np.mean([m.p_block for m in models])),
        p_warn=float(np.mean([m.p_warn for m in models])),
        weights=weights,
    )
