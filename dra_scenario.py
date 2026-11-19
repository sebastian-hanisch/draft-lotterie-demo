"""Szenario: die Saison (Elo-Stärken, Siege, Rang) und die Rangänderung durch eine zusätzliche Niederlage.

Annahmen (keine Ligadaten): Jede Mannschaft hat eine Stärke in Elo-Punkten, normalverteilt um 0 mit der Streuung sigma; sie gewinnt jedes ihrer Spiele unabhängig mit der Elo-Erwartung
gegen eine durchschnittliche Mannschaft, p = 1 / (1 + 10^(-Stärke/400)); die Siege einer Mannschaft sind also binomialverteilt. Rang 1 hat die Mannschaft mit den wenigsten Siegen;
Gleichstände entscheidet ein zufälliger Schlüssel je Mannschaft und Saison (Los).

Zufall: die Folge des SplitMix64 aus `dra_rng.py`. Für die vielen Saisonen steht `uniform_block` bereit, dieselbe Folge wie `SplitMix64(seed).random()`, vektorisiert (Test: Gleichheit
mit der Klasse); das Beispiel und die Probe benutzen die Klasse selbst."""

from dataclasses import dataclass

import numpy as np

import dra_constants as C
from dra_rng import SplitMix64

_MASK = (1 << 64) - 1
_GAMMA = 0x9E3779B97F4A7C15


def uniform_block(seed: int, n: int) -> np.ndarray:
    """Die ersten n Werte von `SplitMix64(seed).random()` auf einmal (uint64-Rechnung modulo 2^64)."""
    steps = np.arange(1, n + 1, dtype=np.uint64)
    z = np.uint64(seed & _MASK) + steps * np.uint64(_GAMMA)
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def win_probability(strength) -> np.ndarray:
    """Elo-Erwartung gegen eine durchschnittliche Mannschaft (Stärke 0): 1 / (1 + 10^(-Stärke/400))."""
    return 1.0 / (1.0 + 10.0 ** (-np.asarray(strength, dtype=float) / 400.0))


def binomial_cdf(p: np.ndarray, games: int) -> np.ndarray:
    """Verteilungsfunktion der Siege: Zeile i = P(Siege <= k) für k = 0..games bei der Siegwahrscheinlichkeit p[i] (über Log-Fakultäten, ohne Bibliotheken)."""
    k = np.arange(games + 1, dtype=float)
    log_fact = np.concatenate([[0.0], np.cumsum(np.log(np.arange(1, games + 1, dtype=float)))])
    log_choose = log_fact[games] - log_fact - log_fact[::-1]
    p = np.clip(np.asarray(p, dtype=float), 1e-300, 1.0 - 1e-16)
    log_pmf = log_choose[None, :] + k[None, :] * np.log(p)[:, None] + (games - k)[None, :] * np.log1p(-p)[:, None]
    return np.cumsum(np.exp(log_pmf), axis=1)


def wins_from_uniforms(p: np.ndarray, games: int, u: np.ndarray) -> np.ndarray:
    """Siege durch Umkehrung der Verteilungsfunktion: je Mannschaft die kleinste Siegzahl k mit u < P(Siege <= k)."""
    cdf = binomial_cdf(p, games)
    return np.minimum((cdf <= u[:, None]).sum(axis=1), games)


def normal_from_uniforms(u1: np.ndarray, u2: np.ndarray) -> np.ndarray:
    """Standardnormalverteilt (Box-Muller, vektorisiert; die Umkehrung per log/cos des Systems, siehe README: höchstens die letzte Binärstelle der Stärken hängt von der Plattform ab)."""
    return np.sqrt(-2.0 * np.log(np.maximum(u1, 1e-12))) * np.cos(2.0 * np.pi * u2)


@dataclass(frozen=True)
class Season:
    strengths: tuple[float, ...]   # Elo-Stärken
    wins: tuple[int, ...]
    keys: tuple[float, ...]        # Los für Gleichstände: kleinerer Schlüssel = schlechterer Rang


def draw_seasons(seed: int, seasons: int, games: int, sigma: float, n_teams: int = C.N_TEAMS):
    """`seasons` Saisonen aus einem Zufalls-Seed: (Stärken, Siege, Schlüssel), je Form (seasons, n_teams). Ein Strom: je ein Block für u1, u2 (Stärke), u3 (Siege), u4 (Los)."""
    count = seasons * n_teams
    u = uniform_block(seed, 4 * count)
    u1, u2, u3, u4 = (u[i * count:(i + 1) * count] for i in range(4))
    strengths = sigma * normal_from_uniforms(u1, u2)
    wins = wins_from_uniforms(win_probability(strengths), games, u3)
    shape = (seasons, n_teams)
    return strengths.reshape(shape), wins.reshape(shape), u4.reshape(shape)


def ranks_after_losses(wins: np.ndarray, keys: np.ndarray, extra_losses: int = 0) -> np.ndarray:
    """Rang (0 = wenigste Siege) jeder Mannschaft, wenn sie `extra_losses` Siege weniger hat und alle anderen unverändert bleiben.

    Rang = Zahl der anderen Mannschaften j, die schlechter stehen: weniger Siege als i nach der Änderung, oder gleich viele und kleinerer Schlüssel.
    `wins`, `keys` haben die Form (Saisonen, Mannschaften). Mit extra_losses = 0 ist das der Tabellenrang."""
    w_i = (wins - extra_losses)[..., :, None]
    k_i = keys[..., :, None]
    w_j = wins[..., None, :]
    k_j = keys[..., None, :]
    worse = (w_j < w_i) | ((w_j == w_i) & (k_j < k_i))
    return worse.sum(axis=-1)


def transition_counts(wins: np.ndarray, keys: np.ndarray, n_teams: int = C.N_TEAMS) -> np.ndarray:
    """Zählung T[vorher, nachher]: wie oft eine Mannschaft auf Rang `vorher` durch eine zusätzliche Niederlage auf Rang `nachher` fällt (0-basiert, Rang 0 = schlechteste)."""
    before = ranks_after_losses(wins, keys, 0).ravel()
    after = ranks_after_losses(wins, keys, 1).ravel()
    return np.bincount(before * n_teams + after, minlength=n_teams * n_teams).reshape(n_teams, n_teams)


def measure_transitions(seed: int, seasons: int, games: int, sigma: float) -> np.ndarray:
    """Übergangszählung über `seasons` Saisonen eines Zufalls-Seeds, in Blöcken (Speicher). Jede Saison liefert für jeden Rang genau eine Mannschaft."""
    total = np.zeros((C.N_TEAMS, C.N_TEAMS), dtype=np.int64)
    done = 0
    block = 0
    while done < seasons:
        n = min(C.CHUNK_SEASONS, seasons - done)
        _, wins, keys = draw_seasons(seed * 1000 + block, n, games, sigma)
        total += transition_counts(wins, keys)
        done += n
        block += 1
    return total


def measure_all(games: int, sigma: float, seeds=C.SWEEP_SEEDS, seasons: int = C.SEASONS_PER_SEED) -> np.ndarray:
    """Übergangszählung je Zufalls-Seed, Form (Seeds, 30, 30)."""
    return np.stack([measure_transitions(s, seasons, games, sigma) for s in seeds])


def example_season(seed: int, games: int, sigma: float) -> Season:
    """Eine Saison für das Beispiel, mit der Klasse SplitMix64 gezogen (30 Stärken, dann je Mannschaft die Siege durch Umkehrung, dann 30 Lose)."""
    rng = SplitMix64(seed)
    strengths = [sigma * rng.normal() for _ in range(C.N_TEAMS)]
    p = win_probability(np.array(strengths))
    u = np.array([rng.random() for _ in range(C.N_TEAMS)])
    wins = wins_from_uniforms(p, games, u)
    keys = [rng.random() for _ in range(C.N_TEAMS)]
    return Season(tuple(strengths), tuple(int(w) for w in wins), tuple(keys))
