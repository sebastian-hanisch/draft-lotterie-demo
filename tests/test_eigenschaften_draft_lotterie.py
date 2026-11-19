"""Eigenschaftstests (ORACLE-PLAYBOOK §5.2): Aussagen, die für das Verfahren gelten müssen, ohne dass man das Ergebnis kennt.

Jede Eigenschaft ist eine belegte Aussage über Plackett-Luce und die Definition des Anreizes, nicht das heutige Verhalten des Codes; je 20 bis 50 Zufallsinstanzen mit festem Seed."""

import numpy as np
import pytest

import dra_algorithm as A
import dra_constants as C
import dra_evaluation as ev
import dra_scenario as S


def _random_weights(rng, k):
    return rng.uniform(0.05, 3.0, size=k)


@pytest.mark.parametrize("seed", range(20))
def test_positions_are_doubly_stochastic(seed):
    rng = np.random.default_rng(seed)
    p = A.pl_positions(_random_weights(rng, int(rng.integers(2, 10))))
    assert p.sum(axis=0) == pytest.approx(np.ones(len(p)), abs=1e-12)
    assert p.sum(axis=1) == pytest.approx(np.ones(len(p)), abs=1e-12)
    assert (p >= 0).all()


@pytest.mark.parametrize("seed", range(20))
def test_relabeling_the_places_permutes_the_rows(seed):
    rng = np.random.default_rng(100 + seed)
    k = int(rng.integers(3, 9))
    w = _random_weights(rng, k)
    perm = rng.permutation(k)
    assert A.pl_positions(w[perm]) == pytest.approx(A.pl_positions(w)[perm], abs=1e-12)


@pytest.mark.parametrize("seed", range(30))
def test_decreasing_weights_give_nonincreasing_expectations(seed):
    """Wer mehr Gewicht hat, bekommt im Mittel einen früheren Pick; bei absteigenden Pickwerten ist die Erwartung also nicht aufsteigend."""
    rng = np.random.default_rng(200 + seed)
    k = int(rng.integers(3, 10))
    w = np.sort(_random_weights(rng, k))[::-1]
    for form in A.VALUE_FORMS:
        ev_k = A.expected_pick_values(A.pl_positions(w), A.pick_values(k, form))
        assert (np.diff(ev_k) <= 1e-12).all(), (form, ev_k)


def test_equal_weights_give_equal_expectations():
    for k in (2, 5, 14):
        for form in A.VALUE_FORMS:
            e = A.expected_pick_values(A.pl_positions(np.ones(k)), A.pick_values(k, form))
            assert e == pytest.approx(np.full(k, A.pick_values(k, form).mean()), abs=1e-13)


def test_more_favour_for_the_worst_raises_its_first_pick_chance():
    chances = [A.top_pick_probability(A.weights_geometric(14, rho)) for rho in C.RHO_SWEEP]      # rho fällt von 1 auf 0,05
    assert all(b > a for a, b in zip(chances, chances[1:]))


@pytest.mark.parametrize("seed", range(20))
def test_value_shift_and_scale_act_on_the_incentive_as_expected(seed, counts_small):
    """Addiert man zu allen Pickwerten eine Konstante c, ändert sich der Innenwert nicht (jede Zeile der Positionsverteilung summiert sich zu 1), der Randwert steigt um c
    (außerhalb der Lotterie bleibt der Wert 0); skaliert man die Pickwerte mit c > 0, skalieren beide Werte mit c."""
    rng = np.random.default_rng(300 + seed)
    k = int(rng.integers(3, 12))
    w = np.sort(_random_weights(rng, k))[::-1]
    p = A.pl_positions(w)
    v = A.pick_values(k, "linear")
    base = ev.incentive_from_counts(counts_small, np.concatenate([A.expected_pick_values(p, v), np.zeros(C.N_TEAMS - k)]), k)
    c = float(rng.uniform(0.1, 2.0))
    shifted = ev.incentive_from_counts(counts_small, np.concatenate([A.expected_pick_values(p, v + c), np.zeros(C.N_TEAMS - k)]), k)
    scaled = ev.incentive_from_counts(counts_small, np.concatenate([A.expected_pick_values(p, c * v), np.zeros(C.N_TEAMS - k)]), k)
    assert shifted.inside == pytest.approx(base.inside, abs=1e-12)
    assert shifted.edge == pytest.approx(base.edge + c, abs=1e-12)
    assert scaled.inside == pytest.approx(c * base.inside, rel=1e-10) and scaled.edge == pytest.approx(c * base.edge, rel=1e-10)


def test_a_loss_never_lowers_the_expectation_for_decreasing_weights(counts_small):
    for rho in (1.0, 0.8, 0.3, 0.05):
        for form in A.VALUE_FORMS:
            inc = ev.analyse(ev.Settings(rho=rho, form=form), counts_small).incentive
            assert min(inc.by_rank) >= -1e-12 and inc.inside >= -1e-12 and inc.edge >= -1e-12


def test_the_share_of_entries_does_not_depend_on_rho_or_the_value_form(counts_small):
    shares = {ev.analyse(ev.Settings(rho=rho, form=form, k=k), counts_small).incentive.edge_share for rho in (1.0, 0.5, 0.05) for form in A.VALUE_FORMS for k in (14,)}
    assert len(shares) == 1


def test_lottery_over_all_teams_has_no_edge_and_no_inside_incentive(counts_small):
    """Folgerung des Modells: umfasst die gleichverteilte Lotterie alle 30 Mannschaften, gibt es keinen Rand, und innen ist der Anreiz null (die exakte Rekursion rechnet
    nur bis K = 14; bei gleichen Gewichten ist jede Erwartung der Mittelwert der Pickwerte)."""
    v = A.pick_values(C.N_TEAMS, "linear")
    expected_full = np.full(C.N_TEAMS, v.mean())
    inc = ev.incentive_from_counts(counts_small, expected_full, C.N_TEAMS)
    assert inc.n_edge == 0 and inc.edge == 0.0 and inc.edge_share == 0.0
    assert inc.inside == 0.0 and max(abs(x) for x in inc.by_rank) == 0.0


def test_same_settings_and_seeds_give_the_same_result(counts_small):
    a = ev.analyse(ev.Settings(rho=0.6), counts_small)
    b = ev.analyse(ev.Settings(rho=0.6), S.measure_all(C.DEFAULT_GAMES, C.DEFAULT_SIGMA, C.SWEEP_SEEDS[:3], C.SEASONS_PER_SEED_TEST))
    assert a.incentive == b.incentive and a.lottery.expected == b.lottery.expected
    assert ev.example(ev.Settings(seed=5)) == ev.example(ev.Settings(seed=5))


def test_an_extra_win_never_worsens_the_rank():
    rng = np.random.default_rng(9)
    wins = rng.integers(0, 8, size=(40, 10))
    keys = rng.random((40, 10))
    assert (S.ranks_after_losses(wins, keys, -1) >= S.ranks_after_losses(wins, keys, 0)).all()
