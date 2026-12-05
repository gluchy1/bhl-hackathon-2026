from array import array

from demo_api.analyses.coverage.backtest import PMR, synthetic_honest_miss
from demo_api.analyses.coverage.terrain import Grid, Radio, greedy_relays, link, ordered_relays

RADIO = Radio("test", 869.0, 120.0, 10.0, 15.0)


def ridge_grid() -> Grid:
    """3 x 101 flat plain at 300 m with a 200 m ridge across the middle columns."""
    n = 101
    z = array("f", [300.0] * (3 * n))
    for r in range(3):
        for c in range(45, 56):
            z[r * n + c] = 500.0
    return Grid(50.001, 16.0, 0.001, 0.001, 3, n, z)


def test_link_is_deterministic_and_sees_the_ridge() -> None:
    g = ridge_grid()
    a, b, a2 = (50.0, 16.0), (50.0, 16.1), (50.0, 16.04)
    first = link(g, a, b, 10, 10, RADIO)
    assert first == link(g, a, b, 10, 10, RADIO)
    assert not first.los_clear and not first.up
    near = link(g, a, a2, 10, 10, RADIO)  # same side of the ridge
    assert near.los_clear and near.fresnel_clear and near.up


def test_greedy_uses_one_relay_where_order_baseline_wastes_two() -> None:
    # sites 0,1 not linked; candidate 2 (index 0) useless peak, candidate 3 (index 1) links both
    edges = {0: {3}, 1: {3}, 3: {0, 1}, 2: set()}
    plan = greedy_relays(2, 2, edges, max_relays=5)
    assert plan.connected and plan.relays == [1]
    base = ordered_relays(2, [0, 1], edges, max_relays=5)
    assert base.connected and base.relays == [0, 1]


def test_honest_miss_forest_not_in_dem() -> None:
    miss = synthetic_honest_miss()
    assert miss["model_los"] and not miss["truth_los"]
    assert miss["truth_loss_db"] > miss["model_loss_db"] + 10
    assert PMR.site_agl_m == 1.5
