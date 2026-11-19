"""Gemeinsame Fixtures: Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dra_constants as C  # noqa: E402
import dra_scenario as S  # noqa: E402


@pytest.fixture
def mini_weights():
    """Drei Plätze mit Gewichten 2, 1, 1. Handrechnung: erster Pick 1/2, 1/4, 1/4; Platz 1 bekommt Pick 2 mit 1/3 und Pick 3 mit 1/6."""
    return np.array([2.0, 1.0, 1.0])


@pytest.fixture
def mini_season():
    """Vier Mannschaften mit 3, 1, 1, 2 Siegen und den Losen 0,5 / 0,9 / 0,1 / 0,3. Tabelle von unten: Mannschaft 2 (1 Sieg, Los 0,1), Mannschaft 1 (1 Sieg, Los 0,9),
    Mannschaft 3 (2 Siege), Mannschaft 0 (3 Siege): Ränge 3, 1, 0, 2 (0-basiert)."""
    wins = np.array([[3, 1, 1, 2]])
    keys = np.array([[0.5, 0.9, 0.1, 0.3]])
    return wins, keys


@pytest.fixture(scope="session")
def counts_small():
    """Kleine Fassung der Saisonmessung (3 Zufalls-Seeds mit je 600 Saisonen) für schnelle Tests."""
    return S.measure_all(C.DEFAULT_GAMES, C.DEFAULT_SIGMA, C.SWEEP_SEEDS[:3], C.SEASONS_PER_SEED_TEST)


@pytest.fixture(scope="session")
def counts_full():
    """Die Messung der README: fünf Zufalls-Seeds mit je 2000 Saisonen bei den Voreinstellungen (82 Spiele, Streuung 100)."""
    return S.measure_all(C.DEFAULT_GAMES, C.DEFAULT_SIGMA)
