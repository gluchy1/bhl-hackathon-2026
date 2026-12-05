"""Facility survival engine: Time-to-Zero simulation and exhaustive load-shedding solver.

Model (all deterministic, stdlib only):
- A diesel genset feeds every active load. Its fuel burn is non-linear in load and is read from a
  datasheet-style table (fuel L/h at 0/25/50/75/100 % of rated kW, linearly interpolated).
- When the fuel is gone the UPS battery carries only the Group 2 loads (PN-HD 60364-7-710:
  OIOM / operating rooms must never be interrupted) until it is empty. That instant is
  `Time-to-Zero` (TTZ).
- The solver searches every subset of sheddable loads (never Group 2) and returns the plan that
  keeps the TTZ above `convoy ETA + safety margin` while losing the least utility.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from itertools import pairwise, product
from typing import Literal

STEP_MIN = 15
Tier = Literal["group2", "sheddable"]
Source = Literal["generator", "battery"]


@dataclass(frozen=True, slots=True)
class Load:
    key: str
    name: str
    tier: Tier
    kw: float
    utility: int  # operational value of keeping the load on (0 for Group 2: never shed)


@dataclass(frozen=True, slots=True)
class Genset:
    name: str
    rated_kw: float
    # (fraction of rated load, litres per hour), strictly increasing in the fraction
    table: tuple[tuple[float, float], ...]

    def burn_lph(self, kw: float) -> float:
        """Piecewise-linear datasheet interpolation; extrapolates the last segment above rated."""
        fraction = max(kw, 0.0) / self.rated_kw
        points = self.table
        for (x0, y0), (x1, y1) in pairwise(points):
            if fraction <= x1:
                return y0 + (y1 - y0) * (fraction - x0) / (x1 - x0)
        (x0, y0), (x1, y1) = points[-2], points[-1]
        return y1 + (y1 - y0) * (fraction - x1) / (x1 - x0)


def datasheet(rated_kw: float, curve: Callable[[float], float]) -> tuple[tuple[float, float], ...]:
    """Sample a fuel curve at the 0/25/50/75/100 % points and round like a vendor datasheet."""
    return tuple((f, round(curve(f * rated_kw), 1)) for f in (0.0, 0.25, 0.5, 0.75, 1.0))


def smooth_curve(idle_lph: float, linear: float, quad: float) -> Callable[[float], float]:
    return lambda kw: idle_lph + linear * kw + quad * kw * kw


SOLEC_GENSET = Genset(
    name="Genset 300 kW (datasheet table)",
    rated_kw=300.0,
    table=datasheet(300.0, smooth_curve(6.0, 0.185, 0.00018)),
)

SOLEC_LOADS: tuple[Load, ...] = (
    Load("oiom", "OIOM / ICU", "group2", 24.0, 0),
    Load("or", "Operating rooms", "group2", 30.0, 0),
    Load("lifesafety", "Life-safety lighting & nurse call", "group2", 8.0, 0),
    Load("hvac", "HVAC comfort (wards, offices)", "sheddable", 46.0, 5),
    Load("ct", "CT / imaging", "sheddable", 40.0, 7),
    Load("ward_light", "Ward lighting (non-critical)", "sheddable", 20.0, 5),
    Load("elevators", "Elevators", "sheddable", 16.0, 6),
    Load("laundry", "Laundry", "sheddable", 18.0, 2),
    Load("kitchen", "Kitchen", "sheddable", 22.0, 4),
    Load("hot_water", "Hot water boilers", "sheddable", 14.0, 2),
    Load("admin_it", "Admin IT & office lights", "sheddable", 12.0, 3),
)


@dataclass(frozen=True, slots=True)
class Point:
    t_min: float
    fuel_l: float
    battery_kwh: float
    load_kw: float
    source: Source


@dataclass(frozen=True, slots=True)
class Simulation:
    ttz_min: float
    fuel_out_min: float
    load_kw: float
    burn_lph: float
    points: tuple[Point, ...]


def group2_kw(loads: Sequence[Load]) -> float:
    return sum(load.kw for load in loads if load.tier == "group2")


def simulate(
    load_kw: float,
    g2_kw: float,
    fuel_l: float,
    battery_kwh: float,
    genset: Genset,
    step_min: int = STEP_MIN,
) -> Simulation:
    """Discrete 15-min horizon simulation. The last fuel step is interpolated, so TTZ is exact."""
    burn = genset.burn_lph(load_kw)
    fuel_out = fuel_l / burn * 60 if burn > 0 else 0.0
    batt_min = battery_kwh / g2_kw * 60 if g2_kw > 0 else 0.0
    ttz = fuel_out + batt_min

    points: list[Point] = []
    t = 0.0
    fuel, batt = fuel_l, battery_kwh
    while t < ttz:
        source: Source = "generator" if t < fuel_out else "battery"
        points.append(
            Point(
                t,
                max(fuel, 0.0),
                max(batt, 0.0),
                load_kw if source == "generator" else g2_kw,
                source,
            )
        )
        nxt = min(t + step_min, ttz)
        gen_dt = max(min(nxt, fuel_out) - t, 0.0)
        batt_dt = (nxt - t) - gen_dt
        fuel -= burn * gen_dt / 60
        batt -= g2_kw * batt_dt / 60
        t = nxt
    points.append(Point(ttz, 0.0, 0.0, 0.0, "battery"))
    return Simulation(ttz, fuel_out, load_kw, burn, tuple(points))


def replay_ttz_min(
    load_kw: float,
    g2_kw: float,
    fuel_l: float,
    battery_kwh: float,
    burn_lph: Callable[[float], float],
) -> float:
    """1-minute reference replay with an arbitrary burn function (used to verify plans)."""
    burn = burn_lph(load_kw)
    per_min = burn / 60
    minutes = 0.0
    fuel = fuel_l
    while fuel > per_min:
        fuel -= per_min
        minutes += 1.0
    minutes += fuel / per_min if per_min > 0 else 0.0
    return minutes + (battery_kwh / g2_kw * 60 if g2_kw > 0 else 0.0)


def status_of(gap_min: float, margin_min: int) -> Literal["ok", "tight", "critical"]:
    if gap_min < 0:
        return "critical"
    return "tight" if gap_min < margin_min else "ok"


@dataclass(frozen=True, slots=True)
class Plan:
    shed: tuple[Load, ...]
    kept: tuple[Load, ...]
    load_kw: float
    ttz_min: float
    utility_lost: int
    utility_total: int
    feasible: bool
    target_min: float
    searched: int


def optimize(
    loads: Sequence[Load],
    eta_min: float,
    margin_min: float,
    fuel_l: float,
    battery_kwh: float,
    genset: Genset,
) -> Plan:
    """Exhaustive search over sheddable-load subsets (Group 2 is never a candidate).

    Feasible = TTZ >= ETA + margin. Among feasible subsets pick least utility lost, then highest
    TTZ, then the lexicographically smallest shed set (stable ties). If nothing is feasible the
    plan sheds every sheddable load, which maximises TTZ, and is flagged `feasible=False`.
    """
    fixed = [load for load in loads if load.tier == "group2"]
    sheddable = [load for load in loads if load.tier == "sheddable"]
    g2 = group2_kw(loads)
    target = eta_min + margin_min
    utility_total = sum(load.utility for load in sheddable)

    best: tuple[tuple[int, float, tuple[str, ...]], tuple[bool, ...], float] | None = None
    fallback: tuple[tuple[bool, ...], float] | None = None
    searched = 0
    for mask in product((False, True), repeat=len(sheddable)):  # True = shed
        searched += 1
        kw = sum(f.kw for f in fixed) + sum(
            s.kw for s, shed in zip(sheddable, mask, strict=True) if not shed
        )
        ttz = fuel_l / genset.burn_lph(kw) * 60 + battery_kwh / g2 * 60
        if fallback is None or ttz > fallback[1]:
            fallback = (mask, ttz)
        if ttz < target:
            continue
        lost = sum(s.utility for s, shed in zip(sheddable, mask, strict=True) if shed)
        names = tuple(s.key for s, shed in zip(sheddable, mask, strict=True) if shed)
        key = (lost, -ttz, names)
        if best is None or key < best[0]:
            best = (key, mask, ttz)

    feasible = best is not None
    if best is not None:
        mask = best[1]
    elif fallback is not None:
        mask = fallback[0]
    else:  # no sheddable loads: nothing to choose
        mask = ()
    shed = tuple(s for s, flag in zip(sheddable, mask, strict=True) if flag)
    kept = tuple(s for s, flag in zip(sheddable, mask, strict=True) if not flag)
    load_kw = sum(f.kw for f in fixed) + sum(k.kw for k in kept)
    ttz = fuel_l / genset.burn_lph(load_kw) * 60 + battery_kwh / g2 * 60
    return Plan(
        shed=shed,
        kept=kept,
        load_kw=load_kw,
        ttz_min=ttz,
        utility_lost=sum(s.utility for s in shed),
        utility_total=utility_total,
        feasible=feasible,
        target_min=target,
        searched=searched,
    )
