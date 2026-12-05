"""Conservative runtime RANGE from a published generator fuel chart.

The planner only sees a 4-point consumption table (L/h at 25/50/75/100 % load), a tank gauge
reading and a measured load. Instead of one number it states its own uncertainty bands and
returns [low, high]; every decision (fuel call, shedding) uses `low`.

Fuel chart: generic diesel consumption chart widely republished by generator dealers
(Diesel Service & Supply "Approximate Diesel Fuel Consumption Chart", US gal/h). Values were
transcribed for this spike and must be re-checked against the page before any public claim.
"""

from dataclasses import dataclass

from demo_api.analyses.lifeclock.survival import Genset

GAL_TO_L = 3.785411784

# rated kW -> US gal/h at 25 / 50 / 75 / 100 % load
DSS_CHART_GAL_H: dict[int, tuple[float, float, float, float]] = {
    20: (0.6, 0.9, 1.3, 1.6),
    30: (1.3, 1.8, 2.4, 2.9),
    40: (1.6, 2.3, 3.2, 4.0),
    60: (1.8, 2.9, 3.8, 4.8),
    75: (2.4, 3.4, 4.6, 6.1),
    100: (2.6, 4.1, 5.8, 7.4),
    125: (3.1, 5.0, 7.1, 9.1),
    150: (3.6, 5.9, 8.4, 10.9),
    200: (4.7, 7.7, 11.0, 14.4),
    250: (5.7, 9.5, 13.6, 18.0),
    300: (6.8, 11.3, 16.1, 21.5),
    400: (8.9, 14.9, 21.3, 28.6),
    500: (11.0, 18.5, 26.4, 35.7),
}


def chart_genset(rated_kw: int) -> Genset:
    """Genset whose datasheet is the published chart row (litres/h).

    The 0 % point is a linear extrapolation of the 25 % and 50 % points, floored at 10 % of the
    full-load burn (diesel engines never idle at zero fuel).
    """
    g25, g50, g75, g100 = (g * GAL_TO_L for g in DSS_CHART_GAL_H[rated_kw])
    idle = max(2 * g25 - g50, 0.1 * g100)
    return Genset(
        name=f"{rated_kw} kW (published chart)",
        rated_kw=float(rated_kw),
        table=((0.0, idle), (0.25, g25), (0.5, g50), (0.75, g75), (1.0, g100)),
    )


@dataclass(frozen=True, slots=True)
class Bands:
    """Uncertainty the planner admits to. Defaults are design choices, not fitted to the truth."""

    wear_max: float = 1.25  # worn / poorly maintained engine burns up to +25 % (red team: +8–30 %)
    load_rel: float = 0.10  # clamp-meter / load-list error on the measured kW
    gauge_rel: float = 0.05  # gauge error as a fraction of the reading
    unusable_frac: float = 0.05  # sump / pickup-tube fuel that never reaches the injectors


DEFAULT_BANDS = Bands()


@dataclass(frozen=True, slots=True)
class RuntimeRange:
    low_min: float
    point_min: float
    high_min: float


def runtime_range(
    genset: Genset, load_kw: float, gauge_l: float, tank_l: float, bands: Bands = DEFAULT_BANDS
) -> RuntimeRange:
    point = gauge_l / genset.burn_lph(load_kw) * 60
    fuel_low = max(gauge_l * (1 - bands.gauge_rel) - bands.unusable_frac * tank_l, 0.0)
    fuel_high = gauge_l * (1 + bands.gauge_rel)
    burn_high = genset.burn_lph(load_kw * (1 + bands.load_rel)) * bands.wear_max
    burn_low = genset.burn_lph(load_kw * (1 - bands.load_rel))
    return RuntimeRange(fuel_low / burn_high * 60, point, fuel_high / burn_low * 60)


def derated(genset: Genset, bands: Bands = DEFAULT_BANDS) -> Genset:
    """Datasheet scaled to the worst-case wear and load error, for the shedding search."""
    return Genset(
        name=f"{genset.name} (derated)",
        rated_kw=genset.rated_kw,
        table=tuple((f, y * bands.wear_max * (1 + bands.load_rel)) for f, y in genset.table),
    )


def usable_fuel_low(gauge_l: float, tank_l: float, bands: Bands = DEFAULT_BANDS) -> float:
    return max(gauge_l * (1 - bands.gauge_rel) - bands.unusable_frac * tank_l, 0.0)
