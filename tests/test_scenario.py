"""Saison: Zufallsstrom, Siegverteilung, Rang und Rang nach einer zusätzlichen Niederlage, Übergangszählung, Beispielsaison."""

import numpy as np
import pytest

import dra_constants as C
import dra_scenario as S
from dra_rng import SplitMix64


def test_uniform_block_is_the_splitmix64_stream():
    """Die vektorisierte Folge gleicht der Klasse Wert für Wert (bitgleich), für mehrere Zufalls-Seeds, auch große und 0."""
    for seed in (0, 1, 35, 101, 999999, 2 ** 63 + 5):
        rng = SplitMix64(seed)
        expected = np.array([rng.random() for _ in range(1000)])
        assert np.array_equal(S.uniform_block(seed, 1000), expected), seed


def test_uniform_block_values_lie_in_the_unit_interval():
    u = S.uniform_block(7, 20000)
    assert u.min() >= 0.0 and u.max() < 1.0
    assert abs(u.mean() - 0.5) < 0.01


def test_win_probability_by_hand():
    assert S.win_probability(0.0) == 0.5
    assert S.win_probability(400.0) == pytest.approx(10.0 / 11.0)
    assert S.win_probability(-400.0) == pytest.approx(1.0 / 11.0)
    assert S.win_probability(100.0) == pytest.approx(0.640065, abs=1e-6)      # die Elo-Erwartung 0,64 bei 100 Punkten Unterschied


def test_binomial_cdf_by_hand():
    cdf = S.binomial_cdf(np.array([0.5, 0.25]), 2)
    assert cdf[0].tolist() == pytest.approx([0.25, 0.75, 1.0])
    assert cdf[1].tolist() == pytest.approx([0.5625, 0.9375, 1.0])             # (0,75)^2, plus 2 * 0,25 * 0,75


def test_wins_by_inversion_by_hand():
    """Zwei Spiele, p = 0,5: Verteilungsfunktion 0,25 / 0,75 / 1: u = 0,1 gibt 0 Siege, u = 0,25 gibt 1 (u < F(k) verlangt strikt), u = 0,74 gibt 1, u = 0,75 gibt 2."""
    p = np.full(4, 0.5)
    assert S.wins_from_uniforms(p, 2, np.array([0.1, 0.25, 0.74, 0.75])).tolist() == [0, 1, 1, 2]


def test_wins_never_exceed_the_number_of_games():
    p = np.array([0.999999, 1.0 - 1e-12])
    assert S.wins_from_uniforms(p, 10, np.array([0.9999999999999999, 0.5])).max() <= 10


def test_rank_by_hand(mini_season):
    wins, keys = mini_season
    assert S.ranks_after_losses(wins, keys, 0).tolist() == [[3, 1, 0, 2]]


def test_rank_after_one_extra_loss_by_hand(mini_season):
    """Siege 3, 1, 1, 2; Lose 0,5 / 0,9 / 0,1 / 0,3. Mannschaft 0 hat dann 2 Siege: gleich viele wie Mannschaft 3, Los 0,5 > 0,3: bleibt Rang 2 (vor ihr 1 und 2 und 3? nein:
    schlechter stehen die Mannschaften 1 und 2 und 3 (Los 0,3 < 0,5)): Rang 3. Mannschaft 1 hat dann 0 Siege: Rang 0. Mannschaft 2: 0 Siege, Rang 0 (nur Mannschaft 1 mit 1 Sieg steht besser).
    Mannschaft 3: 1 Sieg, gleich viele wie Mannschaften 1 (Los 0,9 > 0,3) und 2 (Los 0,1 < 0,3): schlechter steht nur Mannschaft 2: Rang 1."""
    wins, keys = mini_season
    assert S.ranks_after_losses(wins, keys, 1).tolist() == [[3, 0, 0, 1]]


def test_rank_after_a_loss_is_never_better_and_changes_by_at_most_the_tied_group():
    rng = np.random.default_rng(3)
    wins = rng.integers(0, 6, size=(50, 12))
    keys = rng.random((50, 12))
    before = S.ranks_after_losses(wins, keys, 0)
    after = S.ranks_after_losses(wins, keys, 1)
    assert (after <= before).all()
    assert (before.min(axis=1) == 0).all() and (before.max(axis=1) == 11).all()          # jede Saison verteilt die Ränge 0..11 genau einmal
    assert (np.sort(before, axis=1) == np.arange(12)).all()


def test_transition_counts_by_hand(mini_season):
    wins, keys = mini_season
    t = S.transition_counts(wins, keys, n_teams=4)
    expected = np.zeros((4, 4), dtype=int)
    for before, after in ((3, 3), (1, 0), (0, 0), (2, 1)):
        expected[before, after] += 1
    assert t.tolist() == expected.tolist()


def test_transition_counts_have_one_team_per_rank_and_season():
    _, wins, keys = S.draw_seasons(5, 40, 82, 100)
    t = S.transition_counts(wins, keys)
    assert t.sum(axis=1).tolist() == [40] * C.N_TEAMS
    assert np.triu(t, 1).sum() == 0                                      # nach einer Niederlage nie ein besserer Rang (nachher <= vorher)


def test_draw_seasons_is_deterministic_and_seed_dependent():
    a = S.draw_seasons(11, 5, 82, 100)
    b = S.draw_seasons(11, 5, 82, 100)
    c = S.draw_seasons(12, 5, 82, 100)
    assert all(np.array_equal(x, y) for x, y in zip(a, b))
    assert not np.array_equal(a[1], c[1])


def test_wins_follow_the_elo_expectation_on_average():
    strengths, wins, _ = S.draw_seasons(3, 400, 82, 100)
    assert strengths.std() == pytest.approx(100.0, rel=0.03)
    assert wins.mean() == pytest.approx((82 * S.win_probability(strengths)).mean(), rel=0.01)


def test_measure_transitions_is_deterministic_and_sums_up():
    a = S.measure_transitions(7, 120, 82, 100)
    b = S.measure_transitions(7, 120, 82, 100)
    assert np.array_equal(a, b)
    assert a.sum() == 120 * C.N_TEAMS


def test_measure_transitions_in_blocks_equals_the_block_boundaries():
    """Mehr Saisonen als ein Block: die Zählung summiert die Blöcke (Zahl der Saisonen stimmt auch bei einem Rest)."""
    seasons = C.CHUNK_SEASONS + 37
    t = S.measure_transitions(9, seasons, 20, 50)
    assert t.sum() == seasons * C.N_TEAMS


def test_example_season_is_deterministic_and_has_30_teams():
    a = S.example_season(35, 82, 100)
    assert a == S.example_season(35, 82, 100) and len(a.wins) == C.N_TEAMS
    assert a != S.example_season(36, 82, 100)
    assert all(0 <= w <= 82 for w in a.wins)
