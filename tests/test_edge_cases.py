"""Randfälle, an denen Kernroutinen erfahrungsgemäß brechen (DEMO-PLAYBOOK §12): zwei Plätze, ein Platz, Reglerränder, leere Zählung, Gleichstände."""

import numpy as np
import pytest

import dra_algorithm as A
import dra_constants as C
import dra_evaluation as ev
import dra_scenario as S


def test_exactly_two_places():
    """K = 2, der kleinste Fall der App: Pick 1 und Pick 2, Gewichte 1 und rho."""
    lot = ev.make_lottery(0.5, 2, "linear")
    assert lot.p_top == pytest.approx(2.0 / 3.0)
    assert lot.positions == pytest.approx(np.array([[2 / 3, 1 / 3], [1 / 3, 2 / 3]]))
    assert lot.values == pytest.approx((1.0, 0.5))


def test_single_place_lottery():
    lot = ev.make_lottery(1.0, 1, "linear")
    assert lot.positions.tolist() == [[1.0]] and lot.expected == (1.0,) and lot.p_top == 1.0


def test_every_slider_corner_gives_a_valid_analysis():
    for rho in (C.RHO_MIN, C.RHO_MAX):
        for k in (C.K_MIN, C.K_MAX):
            for form in A.VALUE_FORMS:
                lot = ev.make_lottery(rho, k, form)
                assert lot.positions.sum(axis=0) == pytest.approx(np.ones(k), abs=1e-12)
                assert np.isfinite(lot.expected).all()


@pytest.mark.parametrize("games,sigma", [(C.GAMES_MIN, C.SIGMA_MIN), (C.GAMES_MIN, C.SIGMA_MAX), (C.GAMES_MAX, C.SIGMA_MIN), (C.GAMES_MAX, C.SIGMA_MAX)])
def test_season_measurement_at_the_slider_corners(games, sigma):
    counts = S.measure_all(games, sigma, seeds=(1, 2), seasons=40)
    assert counts.shape == (2, C.N_TEAMS, C.N_TEAMS) and counts.sum() == 2 * 40 * C.N_TEAMS
    inc = ev.analyse(ev.Settings(games=games, sigma=sigma), counts).incentive
    assert np.isfinite(inc.inside) and 0.0 <= inc.edge_share <= 1.0


def test_incentive_of_empty_counts_is_zero_not_a_division_error():
    inc = ev.incentive_from_counts(np.zeros((C.N_TEAMS, C.N_TEAMS), dtype=int), np.zeros(C.N_TEAMS), 5)
    assert (inc.inside, inc.edge, inc.edge_share, inc.n_inside, inc.n_edge) == (0.0, 0.0, 0.0, 0, 0)


def test_incentive_by_hand_on_a_two_cell_count():
    """Zwei Beobachtungen bei K = 2 von 4 Mannschaften: eine von Platz 1 auf Platz 0 (innen), eine von Platz 2 auf Platz 1 (Eintritt).
    Erwartung je Rang 0,9 / 0,6 / 0 / 0: innen +0,3, Eintritt +0,6, Anteil der Eintritte 1/2 (eine von zwei Beobachtungen der Zone), Mittel je Platz 0,3 bzw. 0,6."""
    counts = np.zeros((4, 4), dtype=int)
    counts[1, 0] = 1
    counts[2, 1] = 1
    inc = ev.incentive_from_counts(counts, np.array([0.9, 0.6, 0.0, 0.0]), 2)
    assert inc.inside == pytest.approx(0.3)                        # E[0] - E[1] = 0,9 - 0,6
    assert inc.edge == pytest.approx(0.6)
    assert inc.edge_share == pytest.approx(0.5) and (inc.n_inside, inc.n_edge) == (1, 1)
    assert inc.by_rank[1] == pytest.approx(0.3) and inc.by_rank[2] == pytest.approx(0.6) and inc.by_rank[3] == 0.0


def test_ties_follow_the_documented_rule_the_smaller_key_stands_worse():
    wins = np.array([[2, 2, 2]])
    keys = np.array([[0.7, 0.2, 0.5]])
    assert S.ranks_after_losses(wins, keys, 0).tolist() == [[2, 0, 1]]


def test_example_season_for_the_smallest_and_largest_lottery():
    for k in (C.K_MIN, C.K_MAX):
        ex = ev.example(ev.Settings(k=k))
        assert len(ex.rows) == k + 3
        assert {r["zone"] for r in ex.rows} <= {"in der Lotterie", "Eintritt in die Lotterie", "außerhalb"}
        assert sum(r["rank"] < k for r in ex.rows) == k


def test_probe_with_two_places_and_flat_weights():
    p = ev.probe(ev.Settings(rho=1.0, k=2), draws=4000)
    assert p.p_top_exact == 0.5 and np.isfinite(p.max_abs_z)


def test_season_sweep_measures_the_shared_row_once():
    """Die Zeile mit den Werten der Einstellungen steht in beiden Reihen; die Werte beider Zeilen sind gleich (eine Messung)."""
    res = ev.sweep_season(ev.Settings(), games_list=(82,), sigma_list=(100,), seeds=(1,), seasons=30)
    assert res["games"][0]["inside"] == res["sigma"][0]["inside"]
