"""Jede Zahl der README wird hier nachgerechnet (DEMO-PLAYBOOK §4): über dieselben Auswertungsfunktionen wie in der App, mit festen Zufalls-Seeds.

Geschlossene Formeln und exakte Rechnungen: eng (1e-4 oder besser). Messwerte aus den 10.000 Saisonen (fünf Zufalls-Seeds 101 bis 105): Band 0,0006 bei drei genannten Stellen
(halbe Einheit der letzten Stelle plus die Streuung beim Wechsel der Plattform und der Zufalls-Seeds). Was nur in der README steht, ist dort als „Messung dieser README“ gekennzeichnet."""

from pathlib import Path

import numpy as np
import pytest

import dra_algorithm as A
import dra_constants as C
import dra_evaluation as ev
import dra_scenario as S

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
BAND = 0.0006


def _num(text: str) -> float:
    return float(text.replace(",", "."))


def _near(value, text, band=BAND):
    """Der Text steht in der README, und der Messwert liegt im Band um die dort genannte Zahl."""
    assert text in README, text
    assert abs(value - _num(text)) <= band, (value, text)


def _inc(counts, rho, form="linear", k=14):
    return ev.analyse(ev.Settings(rho=rho, form=form, k=k), counts).incentive


RHOS = (1.0, 0.9, 0.8, 0.6, 0.3, 0.05)


def test_first_pick_chances():
    got = [100 * A.top_pick_probability(A.weights_geometric(14, rho)) for rho in RHOS]
    for value, text in zip(got, ("7,1", "13,0", "20,9", "40,0", "70,0", "95,0")):
        assert abs(value - _num(text)) <= 0.051, (value, text)
    assert "**7,1 %, 13,0 %, 20,9 %, 40,0 %, 70,0 %, 95,0 %.**" in README


def test_linear_incentive_table(counts_full):
    inside = ("0,000", "0,015", "0,026", "0,037", "0,042", "0,043")
    edge = ("0,5357", "0,388", "0,277", "0,172", "0,122", "0,106")
    for rho, i_text, e_text in zip(RHOS, inside, edge):
        inc = _inc(counts_full, rho)
        assert abs(inc.inside - _num(i_text)) <= BAND, (rho, inc.inside)
        assert abs(inc.edge - _num(e_text)) <= (1e-4 if rho == 1.0 else BAND), (rho, inc.edge)
    for text in ("**0,000, 0,015, 0,026, 0,037, 0,042, 0,043** (Pickwert linear)", "**0,5357** (exakt, (K + 1) / (2 K)), **0,388, 0,277, 0,172, 0,122, 0,106** (linear)"):
        assert text in README


def test_inverse_incentive_table(counts_full):
    inside = ("0,000", "0,007", "0,013", "0,019", "0,022", "0,024")
    edge = ("0,2323", "0,162", "0,116", "0,083", "0,076", "0,074")
    for rho, i_text, e_text in zip(RHOS, inside, edge):
        inc = _inc(counts_full, rho, "inverse")
        assert abs(inc.inside - _num(i_text)) <= BAND, (rho, inc.inside)
        assert abs(inc.edge - _num(e_text)) <= (1e-4 if rho == 1.0 else BAND), (rho, inc.edge)
    for text in ("**0,000, 0,007, 0,013, 0,019, 0,022, 0,024** (Pickwert 1/Pick)", "**0,2323** (exakt, Mittel von 1/Pick), **0,162, 0,116, 0,083, 0,076, 0,074** (1/Pick)"):
        assert text in README


def test_the_edge_value_stays_above_the_inside_value_on_the_whole_grid(counts_full):
    for form in A.VALUE_FORMS:
        rows = ev.sweep_rho(counts_full, 14)
        assert all(r[form]["edge"] > r[form]["inside"] for r in rows) and len(rows) == 11
    assert "bleibt aber auf dem ganzen Raster (11 Werte von ρ, beide Pickwert-Formen) über dem Innenwert" in README


def test_flat_lottery_closed_forms(counts_full):
    for form, edge in (("linear", 15.0 / 28.0), ("inverse", sum(1.0 / j for j in range(1, 15)) / 14.0)):
        inc = _inc(counts_full, 1.0, form)
        assert abs(inc.inside) < 1e-12 and inc.edge == pytest.approx(edge, abs=1e-12)
    assert round(15.0 / 28.0, 4) == 0.5357 and round(sum(1.0 / j for j in range(1, 15)) / 14.0, 4) == 0.2323
    assert "(K + 1) / (2 K)" in README


def test_case_counts_and_entry_shares(counts_full):
    inc = _inc(counts_full, 0.8)
    assert inc.n_inside == 140000 and abs(inc.n_edge - 9200) <= 50
    assert round(100 * inc.edge_share, 1) == 6.2
    total = counts_full.sum(axis=0)
    first_outside = total[14, :14].sum() / total[14:, :14].sum()
    assert abs(first_outside - 0.66) <= 0.005
    entries_from = [r + 1 for r in range(14, 30) if total[r, :14].sum() > 0]
    assert entries_from == [15, 16, 17, 18, 19, 20]
    assert abs(total[15:, :14].sum() - 3100) <= 50
    for text in ("**6,2 %**, das sind rund 9.200 Eintritte neben 140.000 Fällen innen", "**66 %** der Eintritte", "Plätzen 16 bis 20", "rund 3.100 von rund 9.200"):
        assert text in README


def test_first_place_outside_the_lottery(counts_full):
    inc = _inc(counts_full, 0.8)
    flat = _inc(counts_full, 1.0)
    assert inc.by_rank[14] == pytest.approx(0.170, abs=BAND) and flat.by_rank[14] == pytest.approx(0.327, abs=BAND)
    assert max(inc.by_rank[:14]) <= 0.037 + 1e-9 and max(inc.by_rank[:14]) > 0.036
    assert inc.by_rank[14] > max(inc.by_rank[:14])
    for text in ("**0,170** wert bei ρ = 0,8 und **0,327** bei ρ = 1", "mehr als 0,037 wert"):
        assert text in README


def test_rho_grid_monotone_counts(counts_full):
    rows = ev.sweep_rho(counts_full, 14)
    assert [r["rho"] for r in rows] == list(C.RHO_SWEEP) and len(rows) == 11
    for form in A.VALUE_FORMS:
        up = sum(rows[i + 1][form]["inside"] > rows[i][form]["inside"] for i in range(10))
        down = sum(rows[i + 1][form]["edge"] < rows[i][form]["edge"] for i in range(10))
        assert (up, down) == (10, 10), form
    assert "steigt in **10 von 10 Schritten**, der Randwert fällt in **10 von 10 Schritten**" in README


def test_the_two_value_forms_differ_by_a_bounded_factor(counts_full):
    rows = ev.sweep_rho(counts_full, 14)
    ratios = [r["linear"]["inside"] / r["inverse"]["inside"] for r in rows[1:]] + [r["linear"]["edge"] / r["inverse"]["edge"] for r in rows]
    assert 1.4 <= min(ratios) and max(ratios) <= 2.4
    assert "um den Faktor 1,4 bis 2,4" in README


def test_family_comparison(counts_full):
    rows = ev.sweep_family(counts_full, 14, "linear")
    assert [r["rho"] for r in rows] == [0.9, 0.8, 0.6, 0.3]
    assert all(r["power"]["inside"] < r["geometric"]["inside"] and r["power"]["edge"] > r["geometric"]["edge"] for r in rows)
    assert all(abs(r["p_top"] - r["p_top_power"]) < 1e-9 for r in rows)              # gleiche Zähleinheit: gleiche Wahrscheinlichkeit des ersten Picks
    row = rows[1]
    assert row["s"] == pytest.approx(0.68, abs=0.005)
    assert row["power"]["inside"] == pytest.approx(0.015, abs=BAND) and row["geometric"]["inside"] == pytest.approx(0.026, abs=BAND)
    assert row["power"]["edge"] == pytest.approx(0.411, abs=BAND) and row["geometric"]["edge"] == pytest.approx(0.277, abs=BAND)
    for text in ("innen in **4 von 4** Zeilen weniger und am Rand in **4 von 4** mehr", "bei ρ = 0,8 und s = 0,68: innen 0,015 gegen 0,026, Rand 0,411 gegen 0,277"):
        assert text in README


def test_the_power_family_also_rises_inside_with_favour(counts_full):
    """Der Befund „innen steigt, wenn die Lotterie die Schlechten begünstigt“ gilt auch in der Potenzfamilie (Raster s = 0 bis 3, 7 Werte)."""
    inside = []
    for s in (0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0):
        lot = ev.lottery_from_weights(A.weights_power(14, s), "linear")
        inside.append(ev.incentive_from_counts(counts_full, ev.padded_expected(lot), 14).inside)
    assert abs(inside[0]) < 1e-12 and all(b > a for a, b in zip(inside, inside[1:]))
    assert "gilt in beiden Familien" in README


def test_lottery_size(counts_full):
    rows = {r["k"]: r for r in ev.sweep_k(counts_full, 0.8, "linear")}
    assert rows[4]["inside"] == pytest.approx(0.013, abs=BAND) and rows[4]["edge"] == pytest.approx(0.554, abs=BAND) and round(100 * rows[4]["edge_share"], 1) == 12.4
    assert rows[14]["inside"] == pytest.approx(0.026, abs=BAND) and rows[14]["edge"] == pytest.approx(0.277, abs=BAND) and round(100 * rows[14]["edge_share"], 1) == 6.2
    for text in ("von K = 4 bis K = 14 steigt der Innenwert von 0,013 auf 0,026, der Randwert fällt von 0,554 auf 0,277, der Anteil der Eintritte von 12,4 % auf 6,2 %", "K = 4: 0,013 / 0,554 / 12,4 %"):
        assert text in README


@pytest.fixture(scope="module")
def season_result():
    return ev.sweep_season(ev.Settings())


def test_season_and_sigma_rows(season_result):
    games, sigma = season_result["games"], season_result["sigma"]
    assert [r["games"] for r in games] == [20, 41, 82, 164] and [r["sigma"] for r in sigma] == [25, 50, 100, 150, 200]
    for r, inside, share in zip(games, (0.084, 0.048, 0.026, 0.014), (18.4, 11.2, 6.2, 3.3)):
        assert r["inside"] == pytest.approx(inside, abs=BAND) and 100 * r["edge_share"] == pytest.approx(share, abs=0.06), r
    for r, inside in zip(sigma, (0.056, 0.042, 0.026, 0.019, 0.016)):
        assert r["inside"] == pytest.approx(inside, abs=BAND), r
    assert all(a["inside"] > b["inside"] for a, b in zip(games, games[1:])) and all(a["inside"] > b["inside"] for a, b in zip(sigma, sigma[1:]))
    edges = [r["edge"] for r in games + sigma]
    assert min(edges) == pytest.approx(0.269, abs=BAND) and max(edges) == pytest.approx(0.318, abs=BAND)
    for text in ("**0,084, 0,048, 0,026, 0,014**", "**18,4 %, 11,2 %, 6,2 %, 3,3 %**", "**0,056, 0,042, 0,026, 0,019, 0,016**", "(0,269 bis 0,318)"):
        assert text in README


def test_probe_agrees_with_the_exact_values():
    p = ev.probe(ev.Settings())
    assert p.draws == 20000 and f"{100 * p.p_top_hat:.2f}" == "20.95" and f"{100 * p.p_top_exact:.2f}" == "20.92" and f"{100 * p.p_top_se:.2f}" == "0.29"
    assert f"{p.max_abs_z:.1f}" == "1.5"
    assert max(ev.probe(ev.Settings(seed=s)).max_abs_z for s in range(1, 6)) < 2.3
    for text in ("in 20,95 % gegen exakt 20,92 % (Standardfehler 0,29 Prozentpunkte)", "beträgt 1,5 Standardfehler", "unter 2,3 Standardfehlern"):
        assert text in README


def test_stability_against_other_seeds(counts_full):
    other = [S.measure_all(C.DEFAULT_GAMES, C.DEFAULT_SIGMA, seeds=(201, 202, 203, 204, 205), seasons=2000),
             S.measure_all(C.DEFAULT_GAMES, C.DEFAULT_SIGMA, seeds=(301, 302, 303, 304, 305), seasons=4000)]
    worst_in = worst_edge = 0.0
    for form in A.VALUE_FORMS:
        for rho in C.RHO_SWEEP:
            base = _inc(counts_full, rho, form)
            for counts in other:
                alt = _inc(counts, rho, form)
                worst_in, worst_edge = max(worst_in, abs(base.inside - alt.inside)), max(worst_edge, abs(base.edge - alt.edge))
    assert worst_in <= 0.0002 and worst_edge <= 0.0006
    assert "höchstens um 0,0002 beim Innenwert und 0,0006 beim Randwert" in README


def test_the_old_recursion_lost_its_digits_at_rho_005():
    """Nachbau der Rekursion der Vormessung (Restgewicht = Gesamtgewicht minus Teilmenge): bei rho = 0,05 liegen die Zeilensummen weit unter 1, bei rho = 0,3 nur im 1e-9-Bereich daneben."""
    def old(w):
        n = len(w)
        total = w.sum()
        f = np.zeros(1 << n)
        f[0] = 1.0
        p = np.zeros((n, n))
        wsum = np.zeros(1 << n)
        for mask in range(1, 1 << n):
            low = mask & -mask
            wsum[mask] = wsum[mask ^ low] + w[low.bit_length() - 1]
        for mask in sorted(range(1 << n), key=lambda m: bin(m).count("1")):
            if f[mask] == 0 or mask == (1 << n) - 1:
                continue
            j = bin(mask).count("1")
            rest = total - wsum[mask]
            for i in range(n):
                if not mask >> i & 1:
                    share = f[mask] * w[i] / rest
                    p[i, j] += share
                    f[mask | (1 << i)] += share
        return p

    w = A.weights_geometric(14, 0.05)
    broken = old(w)
    assert 0.05 < broken.sum(axis=1).min() < 0.06 and broken.sum(axis=1).max() == pytest.approx(1.0, abs=1e-12)
    assert np.abs(broken - A.pl_positions(w)).max() > 0.5
    w3 = A.weights_geometric(14, 0.3)
    assert np.abs(old(w3) - A.pl_positions(w3)).max() < 1e-8
    for text in ("zwischen 0,058 und 1 statt bei 1", "in der neunten Stelle"):
        assert text in README


def test_the_plan_values_that_the_readme_corrects():
    """Die Zahlen des Plans stehen als Plan-Zahlen in der README (aus der Notiz, nicht neu gerechnet) und werden nicht als Messung der Demo ausgegeben."""
    for text in ("einen Innenwert von 0,0462 und einen Randwert von 0,0445", "0,0266 / 0,0210", "0,0149, 0,0261, 0,0367, 0,0416 gegen 0,0146, 0,0256, 0,0360, 0,0408"):
        assert text in README
    assert 1.0 / 14.0 == pytest.approx(0.0714, abs=1e-4) and 0.0445 < 1.0 / 14.0          # der alte Randwert lag unter dem Pickwert des letzten Platzes


def test_seed_spread_of_the_default(counts_full):
    inc = _inc(counts_full, 0.8)
    assert min(inc.inside_by_seed) == pytest.approx(0.0257, abs=0.0002) and max(inc.inside_by_seed) == pytest.approx(0.0265, abs=0.0002)
    assert "0,0257 bis 0,0265" in README


def test_the_flat_lottery_over_all_teams_has_no_edge_claim_is_in_the_readme():
    assert "Umfasst die gleichverteilte Lotterie alle 30 Mannschaften, gibt es keinen Rand, und der Anreiz ist null" in README
