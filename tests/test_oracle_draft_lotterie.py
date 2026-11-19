"""Orakel (ORACLE-PLAYBOOK §2): unabhängige zweite Rechenwege für den Kern.

1. **Positionsverteilung** der Lotterie: Aufzählung aller Permutationen mit der Plackett-Luce-Wahrscheinlichkeit jeder Reihenfolge, in exakten Brüchen (`fractions`), gegen die
   Teilmengen-Rekursion der Demo (vier und fünf Mannschaften, dazu drei). Bei K = 14 (Aufzählung unmöglich): die Wettlauf-Darstellung mit exponentialverteilten Zeiten, gezogen
   mit dem Generator von numpy (ein anderer Zufallsweg als der SplitMix64 der Demo), gegen die Rekursion.
2. **Rangübergänge der Saison:** Aufzählung aller Siegvektoren und aller Losreihenfolgen für vier Mannschaften mit festen Stärken, Wahrscheinlichkeiten aus `scipy.stats.binom`,
   gegen die Zählung der Demo aus einer großen gewürfelten Stichprobe; dazu die Siegverteilung gegen `scipy.stats.binom`.
3. **Probe der Lotterie** mit dem Generator der Demo gegen die exakte Rechnung; Randfälle rho = 1 und rho gegen 0 und der Anreiz innen bei rho = 1.
Die Orakel sind vorher an Handbeispielen geprüft (test_algorithm.py: Gewichte 2, 1, 1)."""

import itertools
from fractions import Fraction

import numpy as np
import pytest

import dra_algorithm as A
import dra_constants as C
import dra_evaluation as ev
import dra_scenario as S

scipy_stats = pytest.importorskip("scipy.stats")


def plackett_luce_by_permutations(weights):
    """P[i][j] als exakter Bruch: Summe über alle Reihenfolgen, in denen i an Stelle j steht, der Wahrscheinlichkeit Produkt w_(t) / (Rest der Gewichte)."""
    k = len(weights)
    total = sum(weights)
    p = [[Fraction(0)] * k for _ in range(k)]
    for order in itertools.permutations(range(k)):
        prob = Fraction(1)
        rest = total
        for team in order:
            prob *= Fraction(weights[team]) / rest
            rest -= weights[team]
        for pick, team in enumerate(order):
            p[team][pick] += prob
    return p


def test_the_permutation_oracle_on_the_hand_example():
    """Gewichte 2, 1, 1 (von Hand: Platz 1 bekommt die Picks mit 1/2, 1/3, 1/6)."""
    p = plackett_luce_by_permutations([Fraction(2), Fraction(1), Fraction(1)])
    assert p[0] == [Fraction(1, 2), Fraction(1, 3), Fraction(1, 6)]
    assert p[1] == [Fraction(1, 4), Fraction(1, 3), Fraction(5, 12)]


def test_the_permutation_oracle_obeys_the_pairwise_choice_rule():
    """Für Plackett-Luce gilt: P(i vor j) = w_i / (w_i + w_j). Das Orakel wird damit selbst geprüft (Aufzählung von Hand-Gewichten)."""
    w = [Fraction(5), Fraction(3), Fraction(1), Fraction(1)]
    total = sum(w)
    before = Fraction(0)
    for order in itertools.permutations(range(4)):
        prob, rest = Fraction(1), total
        for team in order:
            prob *= w[team] / rest
            rest -= w[team]
        if order.index(0) < order.index(1):
            before += prob
    assert before == w[0] / (w[0] + w[1])


@pytest.mark.parametrize("seed", range(12))
def test_recursion_equals_the_permutation_enumeration(seed):
    rng = np.random.default_rng(seed)
    k = int(rng.integers(3, 6))                                   # 3, 4 oder 5 Plätze
    weights = [Fraction(int(x), 1) for x in rng.integers(1, 12, size=k)]
    exact = plackett_luce_by_permutations(weights)
    recursion = A.pl_positions([float(w) for w in weights])
    for i in range(k):
        for j in range(k):
            assert recursion[i, j] == pytest.approx(float(exact[i][j]), abs=1e-13)


def test_geometric_weights_four_and_five_places_against_the_enumeration():
    for k, rho in ((4, 0.5), (5, 0.8), (5, 0.1), (4, 1.0)):
        weights = [Fraction(rho).limit_denominator(1000) ** j for j in range(k)]
        exact = plackett_luce_by_permutations(weights)
        recursion = A.pl_positions([float(w) for w in weights])
        for i in range(k):
            for j in range(k):
                assert recursion[i, j] == pytest.approx(float(exact[i][j]), abs=1e-13), (k, rho, i, j)


def test_k14_against_the_exponential_clock_representation():
    """Plackett-Luce ist die Reihenfolge der Ankunftszeiten unabhängiger Exponentialzeiten mit den Raten w_i (anderer Zufallsweg, anderer Generator als der der Demo).
    Verglichen werden die Erwartungswerte je Platz (Pickwert linear) und die Wahrscheinlichkeit des ersten Picks über 5 Standardfehler."""
    k, n = 14, 120000
    w = A.weights_geometric(k, 0.8)
    rng = np.random.default_rng(2026)
    times = rng.exponential(1.0 / w[None, :], size=(n, k))
    pick = np.argsort(np.argsort(times, axis=1), axis=1)            # Pick-Nummer (0-basiert) jedes Platzes
    values = A.pick_values(k, "linear")[pick]
    exact = A.expected_pick_values(A.pl_positions(w), A.pick_values(k, "linear"))
    se = values.std(axis=0, ddof=1) / np.sqrt(n)
    assert np.all(np.abs(values.mean(axis=0) - exact) < 5 * se)
    p_top = (pick[:, 0] == 0).mean()
    assert abs(p_top - A.top_pick_probability(w)) < 5 * np.sqrt(0.2092 * 0.7908 / n)


# --- Rangübergänge der Saison: Aufzählung gegen die gewürfelte Zählung -----------------------------------------------------------------------------

def exact_transitions(strengths, games):
    """Erwartete Zählung je Saison T[vorher][nachher], durch Aufzählung aller Siegvektoren (Wahrscheinlichkeit aus scipy) und aller Losreihenfolgen (gleich wahrscheinlich).
    Rang vor und nach einer zusätzlichen Niederlage von Hand durch Sortieren nach (Siege, Platz im Los)."""
    n = len(strengths)
    p = 1.0 / (1.0 + 10.0 ** (-np.array(strengths) / 400.0))
    pmf = [scipy_stats.binom.pmf(np.arange(games + 1), games, pi) for pi in p]
    orders = list(itertools.permutations(range(n)))                # order[t] = Mannschaft mit dem t-kleinsten Schlüssel
    table = np.zeros((n, n))
    for wins in itertools.product(range(games + 1), repeat=n):
        prob = float(np.prod([pmf[t][wins[t]] for t in range(n)]))
        if prob == 0.0:
            continue
        for order in orders:
            slot = {team: t for t, team in enumerate(order)}
            ranking = sorted(range(n), key=lambda t: (wins[t], slot[t]))
            rank_before = {team: r for r, team in enumerate(ranking)}
            for team in range(n):
                changed = list(wins)
                changed[team] -= 1
                ranking_after = sorted(range(n), key=lambda t: (changed[t], slot[t]))
                table[rank_before[team], ranking_after.index(team)] += prob / len(orders)
    return table


def test_transitions_against_the_full_enumeration_for_four_teams():
    strengths, games, seasons = [-120.0, -30.0, 40.0, 110.0], 3, 150000
    exact = exact_transitions(strengths, games)
    assert exact.sum() == pytest.approx(4.0, abs=1e-12)           # jede Saison liefert vier Mannschaften
    u = S.uniform_block(2026, 2 * seasons * 4)
    p = np.tile(S.win_probability(np.array(strengths)), seasons)
    wins = S.wins_from_uniforms(p, games, u[: seasons * 4]).reshape(seasons, 4)
    keys = u[seasons * 4:].reshape(seasons, 4)
    counted = S.transition_counts(wins, keys, n_teams=4) / seasons
    # Je Zelle ein Binomial-Standardfehler, mit Sicherheitsfaktor 2 wegen der Abhängigkeit der vier Mannschaften einer Saison.
    se = 2.0 * np.sqrt(np.maximum(exact, 1e-9) * (1.0 - np.minimum(exact, 1.0)) / seasons)
    assert np.all(np.abs(counted - exact) < 6 * se + 1e-9)
    assert (np.triu(exact, 1) < 1e-12).all()


def test_the_win_distribution_against_scipy_binom():
    for games, p in ((82, 0.5), (82, 0.64), (20, 0.13), (200, 0.9)):
        cdf = S.binomial_cdf(np.array([p]), games)[0]
        assert cdf == pytest.approx(scipy_stats.binom.cdf(np.arange(games + 1), games, p), abs=1e-12)


def test_sampled_wins_follow_the_binomial_distribution():
    n, games, p = 200000, 82, 0.6
    wins = S.wins_from_uniforms(np.full(n, p), games, S.uniform_block(5, n))
    freq = np.bincount(wins, minlength=games + 1) / n
    # Kolmogorov-Abstand der Verteilungsfunktionen: 5 / sqrt(n) hält mit sehr großer Sicherheit
    assert np.abs(np.cumsum(freq) - scipy_stats.binom.cdf(np.arange(games + 1), games, p)).max() < 5.0 / np.sqrt(n)


# --- Probe mit dem Generator der Demo und Randfälle ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("settings", [ev.Settings(), ev.Settings(rho=0.3, k=8, form="inverse"), ev.Settings(rho=1.0, k=5), ev.Settings(rho=0.05, k=14, seed=3)])
def test_the_probe_with_the_demo_generator_agrees_with_the_exact_values(settings):
    p = ev.probe(settings, draws=C.MC_DRAWS_TEST)
    assert p.max_abs_z < 4.5, (settings, p.max_abs_z, p.worst_place)


def test_a_draw_is_a_permutation_and_follows_the_weights_for_two_places():
    from dra_rng import SplitMix64
    rng = SplitMix64(1)
    assert sorted(ev.draw_lottery([3.0, 2.0, 1.0, 1.0], rng)) == [0, 1, 2, 3]
    first = [ev.draw_lottery([2.0, 1.0], rng)[0] for _ in range(30000)]
    assert abs(first.count(0) / 30000 - 2.0 / 3.0) < 5 * np.sqrt(2.0 / 9.0 / 30000)


def test_flat_lottery_has_exactly_uniform_positions_and_zero_inside_incentive(counts_small):
    lot = ev.make_lottery(1.0, 14, "linear")
    assert lot.positions == pytest.approx(np.full((14, 14), 1.0 / 14.0), abs=1e-14)
    inc = ev.incentive_from_counts(counts_small, ev.padded_expected(lot), 14)
    assert abs(inc.inside) < 1e-12                                 # innen: kein Anreiz, bis auf die Rundung
    assert inc.edge == pytest.approx(15.0 / 28.0, abs=1e-12)       # jeder Eintritt bringt den mittleren Pickwert (K + 1) / (2 K)


def test_flat_lottery_edge_gain_for_inverse_values_is_the_harmonic_mean(counts_small):
    lot = ev.make_lottery(1.0, 14, "inverse")
    inc = ev.incentive_from_counts(counts_small, ev.padded_expected(lot), 14)
    assert inc.edge == pytest.approx(sum(1.0 / j for j in range(1, 15)) / 14.0, abs=1e-12)


def test_rank_order_limit_is_close_to_the_deterministic_order(counts_small):
    """rho gegen 0: erwartet wird die Reihenfolge nach Rang. Der Erwartungswert des Platzes j nähert sich dem Pickwert j (hier mit Abstand höchstens 0,05 bei rho = 0,05)."""
    lot = ev.make_lottery(0.05, 14, "linear")
    assert max(abs(e - v) for e, v in zip(lot.expected, lot.values)) < 0.05
    assert lot.p_top == pytest.approx(0.95, abs=1e-6)


def test_variants_differ_on_at_least_one_instance(counts_small):
    """Zweigtest (DEMO-PLAYBOOK §0): jede Variante weicht von der Nachbarvariante ab; keine Spalte besteht aus lauter gleichen Werten."""
    base = ev.analyse(ev.Settings(), counts_small).incentive
    for other in (ev.Settings(rho=0.6), ev.Settings(form="inverse"), ev.Settings(k=8)):
        assert ev.analyse(other, counts_small).incentive.inside != base.inside
    rows = ev.sweep_family(counts_small, 14, "linear")
    assert all(r["geometric"]["inside"] != r["power"]["inside"] for r in rows)
    assert len({r["rho"] for r in rows}) == len(rows)
