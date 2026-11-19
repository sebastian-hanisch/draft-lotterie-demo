"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Rechenaufwand am Regler-Maximum (DEMO-PLAYBOOK §1c):
* Exakte Positionsverteilung: 2^K Teilmengen mal K Mannschaften, bei K = 14 rund 230 000 Schritte, vektorisiert über alle Teilmengen (Millisekunden bis Zehntelsekunden).
* Saisonen: SWEEP_SEEDS mal SEASONS_PER_SEED Saisonen mit je N_TEAMS Mannschaften; die Binomialverteilung der Siege hat GAMES_MAX + 1 Stufen, der Aufwand ist
  (Saisonen mal Mannschaften mal Stufen) Einträge in Blöcken von CHUNK_SEASONS Saisonen, rund eine Sekunde für 10 000 Saisonen bei 82 Spielen.
  Das Ergebnis der Saisonen (Übergangszählung des Rangs) hängt nur von Spielen und Streuung ab, nicht von rho, Lotteriegröße und Pickwert: die Sweeps über diese drei sind billig."""

N_TEAMS = 30                                         # Mannschaften der Liga (fest)
K_MIN, K_MAX, DEFAULT_K = 2, 14, 14                  # Zahl der Mannschaften in der Lotterie (die schlechtesten K)
K_EXACT_MAX = 14                                     # so viele Mannschaften rechnet die exakte Rekursion (2^14 Teilmengen)
RHO_MIN, RHO_MAX, RHO_STEP, DEFAULT_RHO = 0.05, 1.0, 0.05, 0.8
VALUE_FORM_LABELS = {"linear": "linear (Pick 1 = 1, letzter Pick = 1/K)", "inverse": "1/Pick (Pick 1 = 1, Pick 2 = 1/2, …)"}
DEFAULT_VALUE_FORM = "linear"
GAMES_MIN, GAMES_MAX, DEFAULT_GAMES = 10, 200, 82    # Spiele je Mannschaft in der Saison
SIGMA_MIN, SIGMA_MAX, SIGMA_STEP, DEFAULT_SIGMA = 25, 200, 25, 100   # Streuung der Elo-Stärken (Normalverteilung um 0)
SEED_MAX, DEFAULT_SEED = 999999, 35                  # Zufalls-Seed des Beispiels und der Probe

# Messung: feste Zufalls-Seeds, nie ein einzelner Lauf
SWEEP_SEEDS = (101, 102, 103, 104, 105)
SEASONS_PER_SEED = 2000
SEASONS_PER_SEED_TEST = 600                          # kleinere Fassung für schnelle Tests
CHUNK_SEASONS = 500

# Experimente (feste Raster, unabhängig von der Seitenleiste, wo nicht anders genannt)
RHO_SWEEP = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.05)
K_SWEEP = (4, 6, 8, 10, 12, 14)
GAMES_SWEEP = (20, 41, 82, 164)
SIGMA_SWEEP = (25, 50, 100, 150, 200)
FAMILY_RHOS = (0.9, 0.8, 0.6, 0.3)                  # Familienvergleich: Ziel-Wahrscheinlichkeit des ersten Picks = die der geometrischen Familie bei diesen rho
MC_DRAWS = 20000                                     # Ziehungen der Probe
MC_DRAWS_TEST = 40000

COLOR_INSIDE = "#2F6B65"     # Anreiz innerhalb der Lotterie
COLOR_EDGE = "#c9743b"       # Anreiz am Rand (Eintritt in die Lotterie)
COLOR_LINE = "#4c78a8"
COLOR_GREY = "rgba(150,150,150,0.8)"

PRESETS = {
    "Mäßig begünstigt (ρ = 0,8)": {"rho": 0.8, "k": 14, "form": "linear", "games": 82, "sigma": 100, "seed": DEFAULT_SEED},
    "Gleichverteilte Lotterie (ρ = 1)": {"rho": 1.0, "k": 14, "form": "linear", "games": 82, "sigma": 100, "seed": DEFAULT_SEED},
    "Stark begünstigt (ρ = 0,6)": {"rho": 0.6, "k": 14, "form": "linear", "games": 82, "sigma": 100, "seed": DEFAULT_SEED},
    "Fast nach Rang (ρ = 0,05)": {"rho": 0.05, "k": 14, "form": "linear", "games": 82, "sigma": 100, "seed": DEFAULT_SEED},
    "Kleine Lotterie (6 Mannschaften)": {"rho": 0.8, "k": 6, "form": "linear", "games": 82, "sigma": 100, "seed": DEFAULT_SEED},
    "Pickwert 1/Pick": {"rho": 0.8, "k": 14, "form": "inverse", "games": 82, "sigma": 100, "seed": DEFAULT_SEED},
    "Kurze Saison (20 Spiele)": {"rho": 0.8, "k": 14, "form": "linear", "games": 20, "sigma": 100, "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "Mäßig begünstigt (ρ = 0,8)": "Die Voreinstellung: 30 Mannschaften, 82 Spiele, Elo-Stärken mit Streuung 100, die 14 Schlechtesten in der Lotterie mit Gewichten 0,8 hoch (Platz − 1), Pickwert linear.",
    "Gleichverteilte Lotterie (ρ = 1)": "Alle 14 Lotterie-Mannschaften haben dasselbe Gewicht: Der Gewinn einer Niederlage innerhalb der Lotterie ist null, der Eintritt in die Lotterie bringt noch etwas.",
    "Stark begünstigt (ρ = 0,6)": "Jede Mannschaft hat das 0,6-fache Gewicht der Mannschaft, die einen Platz schlechter steht: die schlechteste Mannschaft bekommt den ersten Pick mit einer Wahrscheinlichkeit von 40,0 %.",
    "Fast nach Rang (ρ = 0,05)": "Die Gewichte fallen so schnell, dass die Reihenfolge fast nach Rang vergeben wird: es gibt kaum noch ein Los.",
    "Kleine Lotterie (6 Mannschaften)": "Nur die sechs Schlechtesten kommen in die Lotterie; die Pickwerte sind durch 6 statt durch 14 geteilt.",
    "Pickwert 1/Pick": "Wie die Voreinstellung, aber der Wert eines Picks fällt wie 1/Pick: der erste Pick ist viel mehr wert als alle späteren.",
    "Kurze Saison (20 Spiele)": "Wie die Voreinstellung, aber nur 20 Spiele je Mannschaft: mehr Gleichstände in der Tabelle, mehr Zufall im Rang.",
}
