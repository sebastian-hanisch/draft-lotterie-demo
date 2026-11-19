"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt Zeilen, nicht Zufalls-Seeds."""

import dra_constants as C
import dra_evaluation as ev


def _inc(inside, edge, share=0.0618):
    return ev.Incentive(inside, edge, share, 140000, 9218, (0.0,) * 30, (inside,), (edge,))


def _analysis(rho, inside, edge, share=0.0618):
    return ev.Analysis(ev.Settings(rho=rho), ev.make_lottery(rho, 14, "linear"), _inc(inside, edge, share))


def test_core_verdict_for_the_flat_lottery_is_a_success_and_names_the_edge():
    kind, text = ev.verdict_core(_analysis(1.0, 0.0, 0.5357), _inc(0.0, 0.5357), _inc(0.0431, 0.1058))
    assert kind == "success"
    assert "nichts wert** (0,000" in text and "am Rand" in text and "andere Zählbasis" in text
    assert "0,536 wert (Pick 1 = 1)" in text and "6,2 %" in text


def test_core_verdict_for_a_favoured_lottery_is_a_warning_with_both_reference_values():
    kind, text = ev.verdict_core(_analysis(0.8, 0.0261, 0.2769), _inc(0.0, 0.5357), _inc(0.0431, 0.1058))
    assert kind == "warning"
    assert "ρ = 0,80" in text and "**0,026**" in text
    assert "bei gleichverteilter Lotterie (ρ = 1) wären es 0,000" in text and "bei ρ = 0,05 (fast nach Rang) 0,043" in text
    assert "0,277 wert" in text and "0,536 bei ρ = 1, 0,106 bei ρ = 0,05" in text


def test_core_verdict_switches_exactly_at_rho_one():
    flat, rank = _inc(0.0, 0.5), _inc(0.04, 0.1)
    assert ev.verdict_core(_analysis(1.0, 0.0, 0.5), flat, rank)[0] == "success"
    assert ev.verdict_core(_analysis(0.95, 0.002, 0.45), flat, rank)[0] == "warning"


def _rows(inside, edge):
    return [{"rho": 1.0 - 0.1 * i, "p_top": 0.07 + 0.1 * i, "linear": {"inside": a, "edge": b, "edge_share": 0.06}, "inverse": {"inside": a, "edge": b, "edge_share": 0.06}}
            for i, (a, b) in enumerate(zip(inside, edge))]


def test_sweep_verdict_counts_the_steps_of_the_grid():
    rows = _rows([0.0, 0.01, 0.02, 0.02], [0.5, 0.4, 0.4, 0.3])        # innen: 2 von 3 Schritten höher, Rand: 2 von 3 niedriger (gleich zählt nicht)
    kind, text = ev.verdict_sweep_rho(rows, "linear")
    assert kind == "info"
    assert "in 2 von 3 Schritten des Rasters höher" in text and "in 2 von 3 Schritten niedriger" in text
    assert "von 0,000 auf 0,020" in text and "von 0,500 auf 0,300" in text
    assert "steigt dabei von 7,0 % auf 37,0 %" in text


def _family_rows(pairs):
    return [{"rho": 0.5, "s": 1.0, "p_top": 0.3, "p_top_power": 0.3, "geometric": {"inside": gi, "edge": ge}, "power": {"inside": pi, "edge": pe}} for (gi, ge, pi, pe) in pairs]


def test_family_verdict_counts_rows_and_names_the_largest_gaps():
    kind, text = ev.verdict_family(_family_rows([(0.03, 0.3, 0.02, 0.4), (0.04, 0.2, 0.05, 0.1), (0.05, 0.1, 0.01, 0.35)]))
    assert kind == "info"
    assert "in 2 von 3 Zeilen weniger als die geometrische und beim Eintritt in 2 von 3 Zeilen mehr" in text
    assert "innen 0,040 und am Rand 0,250" in text and "nur dieses Paar von Familien" in text


def test_k_verdict_names_smallest_and_largest_lottery():
    rows = [{"k": 4, "p_top": 0.3, "inside": 0.0128, "edge": 0.5538, "edge_share": 0.124}, {"k": 14, "p_top": 0.2, "inside": 0.0261, "edge": 0.2769, "edge_share": 0.0618}]
    text = ev.verdict_k(rows)[1]
    assert "Mit 4 Mannschaften" in text and "innen im Mittel 0,013 und beim Eintritt 0,554" in text
    assert "mit 14 sind es 0,026 und 0,277" in text and "von 12,4 % auf 6,2 %" in text


def test_season_verdict_gives_range_of_both_series():
    g = [{"games": 20, "inside": 0.0844, "edge_share": 0.184}, {"games": 164, "inside": 0.0136, "edge_share": 0.0327}]
    s = [{"sigma": 25, "inside": 0.0564, "edge_share": 0.1327}, {"sigma": 200, "inside": 0.0161, "edge_share": 0.0341}]
    text = ev.verdict_season({"games": g, "sigma": s})[1]
    assert "(20 bis 164 Spiele)" in text and "zwischen 0,014 und 0,084" in text and "zwischen 3,3 % und 18,4 %" in text
    assert "(25 bis 200)" in text and "zwischen 0,016 und 0,056" in text and "zwischen 3,4 % und 13,3 %" in text


def _probe(z, **kw):
    base = dict(draws=20000, p_top_hat=0.2095, p_top_exact=0.2092, p_top_se=0.0029, max_abs_z=z, worst_place=8, expected_hat=(), expected_exact=())
    base.update(kw)
    return ev.Probe(**base)


def test_probe_verdict_threshold_is_inclusive_at_four_standard_errors():
    assert ev.verdict_probe(_probe(4.0))[0] == "success"
    assert ev.verdict_probe(_probe(4.01))[0] == "warning"
    text = ev.verdict_probe(_probe(1.5))[1]
    assert "20000 gewürfelte Lotterien" in text and "20,95 %" in text and "exakt 20,92 %" in text and "0,29 Prozentpunkte" in text
    assert "1,5 Standardfehler (Platz 8 der Lotterie)" in text


def test_example_verdict_names_rank_wins_and_values():
    row = {"rank": 12, "wins": 37, "rank_after": 10, "ev_before": 0.2964, "ev_after": 0.377, "change": 0.0806, "zone": "in der Lotterie"}
    text = ev.verdict_example(row)[1]
    assert "Platz 13 von unten (37 Siege)" in text and "Platz 11" in text and "von 0,2964 auf 0,3770" in text and "in der Lotterie" in text
    row = dict(row, zone="Eintritt in die Lotterie")
    assert "mit dem Eintritt in die Lotterie" in ev.verdict_example(row)[1]


def test_example_verdict_without_any_gain_says_so():
    row = {"rank": 0, "wins": 20, "rank_after": 0, "ev_before": 0.8, "ev_after": 0.8, "change": 0.0, "zone": "in der Lotterie"}
    assert "keiner der untersten Mannschaften etwas" in ev.verdict_example(row)[1]


def test_best_example_row_takes_the_largest_change_and_the_lower_place_on_ties():
    rows = tuple({"rank": r, "change": c} for r, c in ((0, 0.0), (1, 0.05), (2, 0.05), (3, 0.01)))
    ex = ev.Example(season=None, rank_before=(), rank_after=(), rows=rows)
    assert ev.best_example_row(ex)["rank"] == 1


def test_thresholds_use_the_documented_constants():
    assert C.RHO_MIN == 0.05 and C.RHO_SWEEP[0] == 1.0 and C.RHO_SWEEP[-1] == C.RHO_MIN
