"""Kern gegen Handrechnung auf Mini-Instanzen: Gewichte, Positionsverteilung, Pickwerte, Erwartungswerte, Kalibrierung."""

import time
from fractions import Fraction

import numpy as np
import pytest

import dra_algorithm as A
import dra_constants as C


def test_geometric_weights_by_hand():
    assert A.weights_geometric(4, 0.5).tolist() == [1.0, 0.5, 0.25, 0.125]
    assert A.weights_geometric(3, 1.0).tolist() == [1.0, 1.0, 1.0]


def test_power_weights_by_hand():
    assert A.weights_power(3, 0.0).tolist() == [1.0, 1.0, 1.0]
    assert A.weights_power(3, 1.0).tolist() == pytest.approx([1.0, 0.5, 1.0 / 3.0])
    assert A.weights_power(3, 2.0).tolist() == pytest.approx([1.0, 0.25, 1.0 / 9.0])


@pytest.mark.parametrize("bad", [(0, 0.5), (3, 0.0), (3, -0.1), (3, 1.5)])
def test_geometric_weights_reject_invalid_input(bad):
    with pytest.raises(ValueError):
        A.weights_geometric(*bad)


def test_power_weights_reject_invalid_input():
    with pytest.raises(ValueError):
        A.weights_power(0, 1.0)
    with pytest.raises(ValueError):
        A.weights_power(3, -1.0)


def test_top_pick_probability_by_hand():
    assert A.top_pick_probability([2.0, 1.0, 1.0]) == pytest.approx(0.5)
    assert A.top_pick_probability(A.weights_geometric(14, 1.0)) == pytest.approx(1.0 / 14.0)


def test_one_place_gets_the_only_pick():
    assert A.pl_positions([3.0]).tolist() == [[1.0]]


def test_two_places_by_hand():
    """Gewichte 2 und 1: Platz 1 bekommt Pick 1 mit 2/3, sonst Pick 2."""
    p = A.pl_positions([2.0, 1.0])
    assert p == pytest.approx(np.array([[2.0 / 3.0, 1.0 / 3.0], [1.0 / 3.0, 2.0 / 3.0]]))


def test_three_places_by_hand(mini_weights):
    """Gewichte 2, 1, 1. Pick 1: 1/2, 1/4, 1/4. Platz 1 bekommt Pick 2, wenn Platz 2 oder 3 zuerst kommt (je 1/4) und dann Platz 1 mit 2/3: 2 * 1/4 * 2/3 = 1/3.
    Platz 2 bekommt Pick 2: Platz 1 zuerst (1/2) und dann Platz 2 mit 1/2: 1/4; Platz 3 zuerst (1/4) und dann Platz 2 mit 1/3: 1/12; zusammen 1/3."""
    p = A.pl_positions(mini_weights)
    assert p[0].tolist() == pytest.approx([1 / 2, 1 / 3, 1 / 6])
    assert p[1].tolist() == pytest.approx([1 / 4, 1 / 3, 5 / 12])
    assert p[2].tolist() == pytest.approx([1 / 4, 1 / 3, 5 / 12])


def test_rows_and_columns_sum_to_one_even_for_tiny_weights():
    """Regression der Vormessung: das Restgewicht als Gesamtgewicht minus Teilmenge verlor bei rho = 0,05 alle Stellen (Zeilensummen bis 0,06)."""
    for rho in (1.0, 0.8, 0.3, 0.05):
        p = A.pl_positions(A.weights_geometric(14, rho))
        assert p.sum(axis=0) == pytest.approx(np.ones(14), abs=1e-12)
        assert p.sum(axis=1) == pytest.approx(np.ones(14), abs=1e-12)


def test_equal_weights_give_uniform_positions():
    p = A.pl_positions(np.ones(6))
    assert p == pytest.approx(np.full((6, 6), 1.0 / 6.0), abs=1e-14)


def test_nearly_rank_order_for_small_rho():
    """rho = 0,05 und K = 14: der Schlechteste bekommt Pick 1 mit w1/Summe = 0,95 (geometrische Reihe), der Beste von 14 den letzten Pick mit mehr als 0,95."""
    p = A.pl_positions(A.weights_geometric(14, 0.05))
    assert p[0, 0] == pytest.approx((1 - 0.05) / (1 - 0.05 ** 14), abs=1e-12)       # geometrische Reihe
    assert p[0, 0] == pytest.approx(0.95, abs=1e-6)
    assert p[13, 13] > 0.95


def test_weights_are_scale_free():
    w = A.weights_geometric(6, 0.7)
    assert A.pl_positions(w * 123.4) == pytest.approx(A.pl_positions(w), abs=1e-12)


@pytest.mark.parametrize("bad", [[], [1.0, 0.0], [1.0, -1.0]])
def test_pl_positions_reject_invalid_weights(bad):
    with pytest.raises(ValueError):
        A.pl_positions(bad)


def test_pl_positions_reject_more_than_the_exact_limit():
    with pytest.raises(ValueError):
        A.pl_positions(np.ones(C.K_EXACT_MAX + 1))


def test_worst_case_at_the_slider_maximum_finishes_quickly():
    """K = 14 (2^14 Teilmengen): Hänger und Aufblähen abfangen, nicht die Geschwindigkeit messen (großzügiges Netz)."""
    start = time.perf_counter()
    A.pl_positions(A.weights_geometric(C.K_MAX, 0.5))
    assert time.perf_counter() - start < 30.0


def test_pick_values_by_hand():
    assert A.pick_values(4, "linear").tolist() == pytest.approx([1.0, 0.75, 0.5, 0.25])
    assert A.pick_values(4, "inverse").tolist() == pytest.approx([1.0, 0.5, 1.0 / 3.0, 0.25])
    v = A.pick_values(14, "linear")
    assert v[0] == 1.0 and v[-1] == pytest.approx(1.0 / 14.0)


def test_pick_values_reject_unknown_form():
    with pytest.raises(ValueError):
        A.pick_values(4, "quadratisch")


def test_expected_pick_values_by_hand():
    """Zwei Plätze, Gewichte 2 und 1, Pickwerte 1 und 1/2: Platz 1 hat 2/3 * 1 + 1/3 * 1/2 = 5/6, Platz 2 hat 1/3 + 2/3 * 1/2 = 2/3."""
    p = A.pl_positions([2.0, 1.0])
    ev = A.expected_pick_values(p, A.pick_values(2, "linear"))
    assert ev.tolist() == pytest.approx([float(Fraction(5, 6)), float(Fraction(2, 3))])


def test_calibration_hits_the_target_probability():
    for target in (0.1, 0.2, 0.4, 0.7, 0.95):
        rho = A.calibrate_geometric(14, target)
        assert A.top_pick_probability(A.weights_geometric(14, rho)) == pytest.approx(target, abs=1e-9)
        s = A.calibrate_power(14, target)
        assert A.top_pick_probability(A.weights_power(14, s)) == pytest.approx(target, abs=1e-9)


def test_calibration_at_the_uniform_end():
    assert A.calibrate_geometric(14, 1.0 / 14.0) == pytest.approx(1.0, abs=1e-6)
    assert A.calibrate_power(14, 1.0 / 14.0) == pytest.approx(0.0, abs=1e-6)


def test_calibration_rejects_targets_outside_the_range():
    with pytest.raises(ValueError):
        A.calibrate_geometric(14, 0.05)
    with pytest.raises(ValueError):
        A.calibrate_power(14, 1.0)
