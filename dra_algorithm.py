"""Kern der Demo (nur numpy): die Pickreihenfolge einer gewichteten Draft-Lotterie (Plackett-Luce) und der Wert eines Picks.

Jede Regel ist eine eigene Funktion mit expliziten Ein- und Ausgaben (DEMO-PLAYBOOK §1b): `weights_geometric` und `weights_power` sind die Gewichtsfamilien,
`pl_positions` die exakte Positionsverteilung (Teilmengen-Rekursion), `pick_values` der Wert eines Picks, `expected_pick_values` der Erwartungswert je Rang.
Die Saison (Siege, Rang, eine zusätzliche Niederlage) steht in `dra_scenario.py`, der Anreiz in `dra_evaluation.py`.

Plackett-Luce: Die Picks werden nacheinander vergeben; unter den Mannschaften, die noch keinen Pick haben, bekommt die Mannschaft i den nächsten Pick mit der Wahrscheinlichkeit
w_i geteilt durch die Summe der Gewichte der noch übrigen Mannschaften. Gleiche Gewichte geben eine gleichverteilte Reihenfolge."""

import numpy as np

import dra_constants as C

VALUE_FORMS = ("linear", "inverse")


def weights_geometric(k: int, rho: float) -> np.ndarray:
    """Gewichte rho^(j-1) für die Plätze j = 1..k der Lotterie (j = 1 ist die schlechteste Mannschaft); rho = 1 gleichverteilt, rho gegen 0 nach Rang."""
    if k < 1:
        raise ValueError("Die Lotterie braucht mindestens eine Mannschaft")
    if not 0.0 < rho <= 1.0:
        raise ValueError(f"rho = {rho} liegt nicht in (0, 1]")
    return rho ** np.arange(k, dtype=float)


def weights_power(k: int, s: float) -> np.ndarray:
    """Gewichte j^(-s) für die Plätze j = 1..k; s = 0 gleichverteilt, s gegen unendlich nach Rang (zweite Gewichtsfamilie, Vergleich der Familien)."""
    if k < 1:
        raise ValueError("Die Lotterie braucht mindestens eine Mannschaft")
    if s < 0.0:
        raise ValueError("s darf nicht negativ sein")
    return np.arange(1, k + 1, dtype=float) ** (-s)


def top_pick_probability(weights) -> float:
    """Wahrscheinlichkeit, dass die Mannschaft auf Platz 1 (schlechteste, größtes Gewicht) den ersten Pick bekommt: w_1 durch die Summe aller Gewichte."""
    w = np.asarray(weights, dtype=float)
    return float(w[0] / w.sum())


def pl_positions(weights) -> np.ndarray:
    """Exakte Positionsverteilung P[i, j] = Wahrscheinlichkeit, dass die Mannschaft i den Pick j+1 bekommt (Plackett-Luce), per Rekursion über alle Teilmengen.

    f[S] ist die Wahrscheinlichkeit, dass die ersten |S| Picks genau an die Mannschaften in S gehen; f[T] = Summe über i in T von f[T ohne i] mal w_i durch das Restgewicht
    der Mannschaften außerhalb von T ohne i. Das Restgewicht wird aus den Gewichten der Mannschaften außerhalb aufsummiert, nicht als Gesamtgewicht minus Teilmenge
    (diese Differenz verliert bei kleinen Gewichten alle Stellen). Aufwand 2^K mal K: bei K = 14 rund 230 000 Schritte, vektorisiert über alle Teilmengen."""
    w = np.asarray(weights, dtype=float)
    k = len(w)
    if k < 1 or k > C.K_EXACT_MAX:
        raise ValueError(f"Die exakte Rekursion rechnet 1 bis {C.K_EXACT_MAX} Mannschaften, nicht {k}")
    if np.any(w <= 0.0):
        raise ValueError("Alle Gewichte müssen positiv sein")
    size = 1 << k
    masks = np.arange(size)
    popcount = np.zeros(size, dtype=np.int64)
    wsum = np.zeros(size)                      # Summe der Gewichte der Mannschaften in der Teilmenge
    for i in range(k):
        bit = (masks >> i) & 1
        popcount += bit
        wsum += bit * w[i]
    rest = wsum[(size - 1) ^ masks]            # Gewicht der Mannschaften außerhalb der Teilmenge
    f = np.zeros(size)
    f[0] = 1.0
    positions = np.zeros((k, k))
    for level in range(k):                     # Teilmengen mit `level` Picks sind fertig, jetzt wird Pick level+1 vergeben
        sets = masks[popcount == level]
        for i in range(k):
            free = sets[((sets >> i) & 1) == 0]
            share = f[free] * w[i] / rest[free]
            positions[i, level] += share.sum()
            f[free | (1 << i)] += share
    return positions


def pick_values(k: int, form: str) -> np.ndarray:
    """Wert der Picks 1..k: 'linear' (K + 1 - j) / K (Pick 1 = 1, Pick K = 1/K) oder 'inverse' 1/j."""
    if form not in VALUE_FORMS:
        raise ValueError(f"Unbekannte Pickwert-Form {form!r}")
    j = np.arange(1, k + 1, dtype=float)
    return (k + 1.0 - j) / k if form == "linear" else 1.0 / j


def expected_pick_values(positions: np.ndarray, values: np.ndarray) -> np.ndarray:
    """Erwartungswert des Pickwerts je Platz der Lotterie (Platz 1 = schlechteste Mannschaft)."""
    return positions @ values


def calibrate_geometric(k: int, target: float, tol: float = 1e-12) -> float:
    """rho, bei dem die schlechteste Mannschaft den ersten Pick mit der Wahrscheinlichkeit `target` bekommt (Bisektion; target zwischen 1/K und 1)."""
    if not 1.0 / k - 1e-12 <= target < 1.0:
        raise ValueError(f"Ziel {target} liegt nicht in [1/{k}, 1)")
    lo, hi = 1e-9, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if top_pick_probability(weights_geometric(k, mid)) > target:   # zu viel Begünstigung: rho steigt
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)


def calibrate_power(k: int, target: float, tol: float = 1e-12) -> float:
    """s, bei dem die schlechteste Mannschaft den ersten Pick mit der Wahrscheinlichkeit `target` bekommt (Bisektion; target zwischen 1/K und 1)."""
    if not 1.0 / k - 1e-12 <= target < 1.0:
        raise ValueError(f"Ziel {target} liegt nicht in [1/{k}, 1)")
    lo, hi = 0.0, 200.0
    for _ in range(300):
        mid = 0.5 * (lo + hi)
        if top_pick_probability(weights_power(k, mid)) < target:       # zu wenig Begünstigung: s steigt
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    return 0.5 * (lo + hi)
