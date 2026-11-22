"""Kennzahlen, Verdikt-Logik und Sweeps: der Anreiz zum Verlieren aus der Positionsverteilung der Lotterie und der Übergangszählung der Saisonen.

Begriffe (alle Ränge in der Anzeige 1-basiert, Platz 1 = wenigste Siege; im Code 0-basiert):
* Lotterie = die K schlechtesten Mannschaften. Pickwert v_j (linear oder 1/Pick), Erwartungswert E_k je Platz k der Lotterie, außerhalb der Lotterie 0.
* Eine zusätzliche Niederlage versetzt eine Mannschaft vom Platz `vorher` auf `nachher` (nachher <= vorher). Ihr Anreiz ist E[nachher] - E[vorher].
* **Innen:** Mannschaften, die vorher in der Lotterie stehen (jede dieser Mannschaften steht danach noch in der Lotterie).
* **Rand:** Mannschaften außerhalb der Lotterie, die durch die Niederlage in sie hineinrutschen. Innenwert und Randwert werden nie in einer Zahl gemischt."""

from dataclasses import dataclass

import numpy as np

import dra_algorithm as A
import dra_constants as C
import dra_scenario as S
from dra_rng import SplitMix64


def de(x: float, nd: int = 2) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{nd}f}".replace(".", ",")


def pct(x: float, nd: int = 1) -> str:
    """Anteil (0 bis 1) als Prozentangabe mit Dezimalkomma."""
    return de(100.0 * x, nd) + " %"


@dataclass(frozen=True)
class Settings:
    rho: float = C.DEFAULT_RHO
    k: int = C.DEFAULT_K
    form: str = C.DEFAULT_VALUE_FORM
    games: int = C.DEFAULT_GAMES
    sigma: int = C.DEFAULT_SIGMA
    seed: int = C.DEFAULT_SEED


@dataclass(frozen=True)
class Lottery:
    weights: tuple[float, ...]
    positions: np.ndarray      # (K, K): P[i, j] Platz i+1 der Lotterie bekommt Pick j+1
    values: tuple[float, ...]  # Pickwerte v_1..v_K
    expected: tuple[float, ...]  # Erwartungswert je Platz der Lotterie
    p_top: float               # Wahrscheinlichkeit, dass der Schlechteste den ersten Pick bekommt


@dataclass(frozen=True)
class Incentive:
    inside: float              # mittlere Änderung des Erwartungswerts je zusätzliche Niederlage, nur Mannschaften in der Lotterie
    edge: float                # mittlerer Gewinn, wenn die Niederlage eine Mannschaft erst in die Lotterie bringt (nur diese Fälle)
    edge_share: float          # Anteil dieser Eintritte an allen Fällen der Zone (Lotterie plus Eintritte)
    n_inside: int
    n_edge: int
    by_rank: tuple[float, ...]  # je Platz vorher (0-basiert, Länge 30): mittlere Änderung, auch ohne Rangwechsel
    inside_by_seed: tuple[float, ...]
    edge_by_seed: tuple[float, ...]


@dataclass(frozen=True)
class Analysis:
    settings: Settings
    lottery: Lottery
    incentive: Incentive


def make_lottery(rho: float, k: int, form: str) -> Lottery:
    """Lotterie mit geometrischen Gewichten rho^(j-1)."""
    return lottery_from_weights(A.weights_geometric(k, rho), form)


def lottery_from_weights(weights, form: str) -> Lottery:
    """Exakte Positionsverteilung, Pickwerte und Erwartungswerte für beliebige positive Gewichte (Platz 1 zuerst)."""
    w = np.asarray(weights, dtype=float)
    positions = A.pl_positions(w)
    values = A.pick_values(len(w), form)
    return Lottery(tuple(float(x) for x in w), positions, tuple(float(x) for x in values), tuple(float(x) for x in A.expected_pick_values(positions, values)),
                   A.top_pick_probability(w))


def padded_expected(lottery: Lottery, n_teams: int = C.N_TEAMS) -> np.ndarray:
    """Erwartungswert je Rang für alle Mannschaften der Liga: außerhalb der Lotterie 0."""
    return np.concatenate([np.array(lottery.expected), np.zeros(n_teams - len(lottery.expected))])


def incentive_from_counts(counts: np.ndarray, expected_full: np.ndarray, k: int) -> Incentive:
    """Anreiz aus den Übergangszählungen (Form (Seeds, 30, 30) oder (30, 30)): innen, Rand, Anteil der Eintritte, Mittel je Platz."""
    counts = np.asarray(counts)
    per_seed = counts if counts.ndim == 3 else counts[None]
    gain = expected_full[None, :] - expected_full[:, None]           # gain[vorher, nachher] = E[nachher] - E[vorher]
    n = len(expected_full)
    inside_mask = np.zeros((n, n), dtype=bool)
    inside_mask[:k, :] = True
    edge_mask = np.zeros((n, n), dtype=bool)
    edge_mask[k:, :k] = True

    def pooled(c):
        n_in, n_ed = c[inside_mask].sum(), c[edge_mask].sum()
        inside = float((c * gain)[inside_mask].sum() / n_in) if n_in else 0.0
        edge = float((c * gain)[edge_mask].sum() / n_ed) if n_ed else 0.0
        return inside, edge, int(n_in), int(n_ed)

    total = per_seed.sum(axis=0)
    inside, edge, n_in, n_ed = pooled(total)
    rows = total.sum(axis=1)
    by_rank = tuple(float((total[r] * gain[r]).sum() / rows[r]) if rows[r] else 0.0 for r in range(n))
    seeds = [pooled(c) for c in per_seed]
    return Incentive(inside, edge, n_ed / (n_in + n_ed) if n_in + n_ed else 0.0, n_in, n_ed, by_rank,
                     tuple(s[0] for s in seeds), tuple(s[1] for s in seeds))


def analyse(settings: Settings, counts: np.ndarray | None = None) -> Analysis:
    """Lotterie und Anreiz für die Einstellungen; `counts` = Übergangszählungen der Saisonen (sonst frisch gemessen)."""
    if counts is None:
        counts = S.measure_all(settings.games, settings.sigma)
    lottery = make_lottery(settings.rho, settings.k, settings.form)
    return Analysis(settings, lottery, incentive_from_counts(counts, padded_expected(lottery), settings.k))


def sweep_rho(counts: np.ndarray, k: int, rhos=C.RHO_SWEEP) -> list[dict]:
    """Beide Pickwert-Formen über das Raster von rho: Wahrscheinlichkeit des ersten Picks, Anreiz innen und am Rand."""
    rows = []
    for rho in rhos:
        row = {"rho": rho}
        for form in A.VALUE_FORMS:
            lot = make_lottery(rho, k, form)
            inc = incentive_from_counts(counts, padded_expected(lot), k)
            row[form] = {"inside": inc.inside, "edge": inc.edge, "edge_share": inc.edge_share}
            row["p_top"] = lot.p_top
        rows.append(row)
    return rows


def sweep_k(counts: np.ndarray, rho: float, form: str, ks=C.K_SWEEP) -> list[dict]:
    """Lotteriegröße: der Anreiz hängt über die Zone und die Pickwerte an K (die Saison-Zählung bleibt gleich)."""
    rows = []
    for k in ks:
        lot = make_lottery(rho, k, form)
        inc = incentive_from_counts(counts, padded_expected(lot), k)
        rows.append({"k": k, "p_top": lot.p_top, "inside": inc.inside, "edge": inc.edge, "edge_share": inc.edge_share})
    return rows


def sweep_family(counts: np.ndarray, k: int, form: str, rhos=C.FAMILY_RHOS) -> list[dict]:
    """Zwei Gewichtsfamilien bei gleicher Wahrscheinlichkeit des ersten Picks: geometrisch rho^(j-1) gegen Potenz j^(-s), s so gewählt, dass die Schlechteste gleich oft den ersten Pick bekommt."""
    rows = []
    for rho in rhos:
        geo = make_lottery(rho, k, form)
        s = A.calibrate_power(k, geo.p_top)
        pow_ = lottery_from_weights(A.weights_power(k, s), form)
        row = {"rho": rho, "s": s, "p_top": geo.p_top, "p_top_power": pow_.p_top}
        for name, lot in (("geometric", geo), ("power", pow_)):
            inc = incentive_from_counts(counts, padded_expected(lot), k)
            row[name] = {"inside": inc.inside, "edge": inc.edge}
        rows.append(row)
    return rows


def sweep_season(settings: Settings, games_list=C.GAMES_SWEEP, sigma_list=C.SIGMA_SWEEP, seeds=C.SWEEP_SEEDS, seasons=C.SEASONS_PER_SEED) -> dict:
    """Saisonlänge und Elo-Streuung: je Wert eine neue Saisonmessung (teuer, nur auf Knopfdruck). Jeweils der andere Wert bleibt wie in den Einstellungen."""
    lot = make_lottery(settings.rho, settings.k, settings.form)
    ev_full = padded_expected(lot)

    measured: dict = {}

    def row(games, sigma):
        if (games, sigma) not in measured:     # die Zeile mit den Werten der Einstellungen steht in beiden Reihen und wird nur einmal gemessen
            measured[(games, sigma)] = S.measure_all(games, sigma, seeds, seasons)
        inc = incentive_from_counts(measured[(games, sigma)], ev_full, settings.k)
        return {"games": games, "sigma": sigma, "inside": inc.inside, "edge": inc.edge, "edge_share": inc.edge_share,
                "inside_min": min(inc.inside_by_seed), "inside_max": max(inc.inside_by_seed)}

    return {"games": [row(g, settings.sigma) for g in games_list], "sigma": [row(settings.games, s) for s in sigma_list]}


def reference_incentives(settings: Settings, counts: np.ndarray) -> tuple[Incentive, Incentive]:
    """Vergleichszeilen für das Verdikt: derselbe Aufbau bei gleichverteilter Lotterie (rho = 1) und bei rho = RHO_MIN (fast nach Rang)."""
    out = []
    for rho in (1.0, C.RHO_MIN):
        lot = make_lottery(rho, settings.k, settings.form)
        out.append(incentive_from_counts(counts, padded_expected(lot), settings.k))
    return out[0], out[1]


# --- Das Beispiel: eine Saison ---------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Example:
    season: S.Season
    rank_before: tuple[int, ...]   # je Mannschaft (0-basiert, Reihenfolge der Mannschaften in der Saison)
    rank_after: tuple[int, ...]    # Rang der Mannschaft, wenn nur sie eine Niederlage mehr hätte
    rows: tuple[dict, ...]         # eine Zeile je Platz von unten (0 .. K+2): Siege, Platz nach einer Niederlage, Erwartungswert vorher und nachher, Zone


def example(settings: Settings) -> Example:
    """Eine Saison mit dem Zufallsgenerator der Demo und die Wirkung einer zusätzlichen Niederlage auf jeden der untersten Plätze."""
    season = S.example_season(settings.seed, settings.games, settings.sigma)
    wins = np.array(season.wins)[None, :]
    keys = np.array(season.keys)[None, :]
    before = S.ranks_after_losses(wins, keys, 0)[0]
    after = S.ranks_after_losses(wins, keys, 1)[0]
    lot = make_lottery(settings.rho, settings.k, settings.form)
    ev_full = padded_expected(lot)
    by_rank = {int(before[t]): t for t in range(C.N_TEAMS)}
    rows = []
    for rank in range(min(C.N_TEAMS, settings.k + 3)):
        team = by_rank[rank]
        ra = int(after[team])
        zone = "in der Lotterie" if rank < settings.k else ("Eintritt in die Lotterie" if ra < settings.k else "außerhalb")
        rows.append({"rank": rank, "team": team, "wins": season.wins[team], "rank_after": ra, "ev_before": float(ev_full[rank]), "ev_after": float(ev_full[ra]),
                     "change": float(ev_full[ra] - ev_full[rank]), "zone": zone})
    return Example(season, tuple(int(x) for x in before), tuple(int(x) for x in after), tuple(rows))


# --- Probe: gewürfelte Lotterien gegen die exakte Positionsverteilung --------------------------------------------------------------------------

@dataclass(frozen=True)
class Probe:
    draws: int
    p_top_hat: float
    p_top_exact: float
    p_top_se: float
    max_abs_z: float          # größter Abstand (in Standardfehlern) über alle Erwartungswerte je Platz und die Wahrscheinlichkeit des ersten Picks
    worst_place: int          # 1-basiert; Platz mit dem größten Abstand
    expected_hat: tuple[float, ...]
    expected_exact: tuple[float, ...]


def draw_lottery(weights, rng: SplitMix64) -> list[int]:
    """Eine Lotterie nach Plackett-Luce: Reihenfolge der Plätze (Index 0 = Pick 1), je Pick proportional zum Gewicht der noch übrigen Plätze."""
    remaining = list(range(len(weights)))
    order = []
    while remaining:
        total = sum(weights[i] for i in remaining)
        u = rng.random() * total
        acc = 0.0
        chosen = remaining[-1]
        for i in remaining:
            acc += weights[i]
            if u < acc:
                chosen = i
                break
        order.append(chosen)
        remaining.remove(chosen)
    return order


def probe(settings: Settings, draws: int = C.MC_DRAWS) -> Probe:
    """`draws` gewürfelte Lotterien mit dem Zufallsgenerator der Demo; Pickwert je Platz und Häufigkeit des ersten Picks für den Schlechtesten gegen die exakten Werte."""
    lot = make_lottery(settings.rho, settings.k, settings.form)
    w = list(lot.weights)
    values = lot.values
    rng = SplitMix64(settings.seed)
    got = np.zeros((draws, settings.k))     # got[d, i] = Pickwert, den Platz i in Ziehung d bekommt
    top = np.zeros(draws)
    for d in range(draws):
        order = draw_lottery(w, rng)
        for pick, place in enumerate(order):
            got[d, place] = values[pick]
        top[d] = 1.0 if order[0] == 0 else 0.0
    mean = got.mean(axis=0)
    se = got.std(axis=0, ddof=1) / np.sqrt(draws)
    exact = np.array(lot.expected)
    with np.errstate(divide="ignore", invalid="ignore"):
        z = np.where(se > 0, np.abs(mean - exact) / se, np.where(np.abs(mean - exact) < 1e-12, 0.0, np.inf))
    p_hat = float(top.mean())
    p_se = float(np.sqrt(max(lot.p_top * (1 - lot.p_top), 0.0) / draws))
    z_top = abs(p_hat - lot.p_top) / p_se if p_se > 0 else 0.0
    worst = int(np.argmax(z))
    return Probe(draws, p_hat, lot.p_top, p_se, float(max(z.max(), z_top)), worst + 1, tuple(float(x) for x in mean), lot.expected)


# --- Verdikte (reine Funktionen: die App ruft st.<Art>(Text)) -----------------------------------------------------------------------------------

def verdict_core(a: Analysis, flat: Incentive, rank_like: Incentive) -> tuple[str, str]:
    """Kernfrage: Wie viel lohnt eine zusätzliche Niederlage innen und am Rand? `flat`/`rank_like` = derselbe Aufbau bei rho = 1 und rho = RHO_MIN (Vergleichszeilen)."""
    inc = a.incentive
    unit = "(Pick 1 = 1)"
    edge_text = (f"Schafft die Niederlage erst den Eintritt in die Lotterie, ist sie im Mittel {de(inc.edge, 3)} wert {unit}; solche Eintritte machen {pct(inc.edge_share)} "
                 f"der Fälle der Zone aus (Lotterie plus Eintritte).")
    if a.settings.rho >= 1.0:
        return "success", (f"Gleichverteilte Lotterie: innerhalb der Lotterie ist eine zusätzliche Niederlage **nichts wert** ({de(inc.inside, 3)}: alle Plätze der Lotterie haben denselben Erwartungswert). "
                           f"Je Eintritt gerechnet bleibt der Gewinn aber **am Rand** (andere Zählbasis als innen: Eintritte gegen alle Fälle in der Lotterie). {edge_text}")
    return "warning", (f"Bei ρ = {de(a.settings.rho)} bringt eine zusätzliche Niederlage innerhalb der Lotterie im Mittel **{de(inc.inside, 3)}** {unit}; "
                       f"bei gleichverteilter Lotterie (ρ = 1) wären es {de(flat.inside, 3)}, bei ρ = {de(C.RHO_MIN)} (fast nach Rang) {de(rank_like.inside, 3)}. {edge_text} "
                       f"Zum Vergleich am Rand: {de(flat.edge, 3)} bei ρ = 1, {de(rank_like.edge, 3)} bei ρ = {de(C.RHO_MIN)}.")


def verdict_sweep_rho(rows: list[dict], form: str) -> tuple[str, str]:
    """Experiment 1: wie viele Schritte des Rasters (von gleichverteilt zu fast nach Rang) den Innenwert erhöhen und den Randwert senken; Zähleinheit: Schritte des Rasters."""
    steps = len(rows) - 1
    up = sum(rows[i + 1][form]["inside"] > rows[i][form]["inside"] for i in range(steps))
    down = sum(rows[i + 1][form]["edge"] < rows[i][form]["edge"] for i in range(steps))
    first, last = rows[0], rows[-1]
    return "info", (f"Von ρ = {de(first['rho'])} (gleichverteilt) zu ρ = {de(last['rho'])} (fast nach Rang) steigt der Anreiz innerhalb der Lotterie von {de(first[form]['inside'], 3)} auf "
                    f"{de(last[form]['inside'], 3)} (in {up} von {steps} Schritten des Rasters höher als im Schritt davor); der Gewinn beim Eintritt fällt von {de(first[form]['edge'], 3)} auf "
                    f"{de(last[form]['edge'], 3)} (in {down} von {steps} Schritten niedriger). Die Wahrscheinlichkeit, dass die Schlechteste den ersten Pick bekommt, steigt dabei von "
                    f"{pct(first['p_top'])} auf {pct(last['p_top'])}.")


def verdict_family(rows: list[dict]) -> tuple[str, str]:
    """Experiment 2: gleiche Wahrscheinlichkeit des ersten Picks, andere Gewichtsfamilie. Gezählt wird, in wie vielen Zeilen die Potenzfamilie innen weniger und am Rand mehr bringt."""
    n = len(rows)
    inner_less = sum(r["power"]["inside"] < r["geometric"]["inside"] for r in rows)
    edge_more = sum(r["power"]["edge"] > r["geometric"]["edge"] for r in rows)
    spread_in = max(abs(r["power"]["inside"] - r["geometric"]["inside"]) for r in rows)
    spread_ed = max(abs(r["power"]["edge"] - r["geometric"]["edge"]) for r in rows)
    return "info", (f"Bei gleicher Wahrscheinlichkeit des ersten Picks bringt die Potenzfamilie innerhalb der Lotterie in {inner_less} von {n} Zeilen weniger als die geometrische und beim Eintritt in "
                    f"{edge_more} von {n} Zeilen mehr. Der größte Abstand zwischen den Familien beträgt innen {de(spread_in, 3)} und am Rand {de(spread_ed, 3)} (Pick 1 = 1). "
                    "Gemessen ist nur dieses Paar von Familien; wie die Zeilen zustande kommen, ist nicht untersucht.")


def verdict_k(rows: list[dict]) -> tuple[str, str]:
    """Experiment 3: Lotteriegröße. Nennt kleinste und größte Lotterie."""
    first, last = rows[0], rows[-1]
    return "info", (f"Mit {first['k']} Mannschaften in der Lotterie bringt eine zusätzliche Niederlage innen im Mittel {de(first['inside'], 3)} und beim Eintritt {de(first['edge'], 3)}; "
                    f"mit {last['k']} sind es {de(last['inside'], 3)} und {de(last['edge'], 3)}. Der Anteil der Eintritte an den Fällen der Zone sinkt von {pct(first['edge_share'])} "
                    f"auf {pct(last['edge_share'])}.")


def verdict_season(result: dict) -> tuple[str, str]:
    """Experiment 4: Saisonlänge und Elo-Streuung; der größte und kleinste Innenwert je Reihe."""
    g, s = result["games"], result["sigma"]
    return "info", (f"Saisonlänge ({g[0]['games']} bis {g[-1]['games']} Spiele): der Anreiz innerhalb der Lotterie liegt zwischen {de(min(r['inside'] for r in g), 3)} und {de(max(r['inside'] for r in g), 3)}, "
                    f"der Anteil der Eintritte zwischen {pct(min(r['edge_share'] for r in g))} und {pct(max(r['edge_share'] for r in g))}. "
                    f"Elo-Streuung ({s[0]['sigma']} bis {s[-1]['sigma']}): innen zwischen {de(min(r['inside'] for r in s), 3)} und {de(max(r['inside'] for r in s), 3)}, "
                    f"Anteil der Eintritte zwischen {pct(min(r['edge_share'] for r in s))} und {pct(max(r['edge_share'] for r in s))}.")


def verdict_probe(p: Probe) -> tuple[str, str]:
    """Probe: wie weit liegen die gewürfelten Werte von den exakten entfernt (in Standardfehlern)."""
    kind = "success" if p.max_abs_z <= 4.0 else "warning"
    return kind, (f"{p.draws} gewürfelte Lotterien: die Schlechteste bekam den ersten Pick in {pct(p.p_top_hat, 2)} der Fälle gegen exakt {pct(p.p_top_exact, 2)} "
                  f"(Standardfehler {de(100 * p.p_top_se, 2)} Prozentpunkte). Der größte Abstand über alle Erwartungswerte je Platz und diese Wahrscheinlichkeit beträgt "
                  f"{de(p.max_abs_z, 1)} Standardfehler (Platz {p.worst_place} der Lotterie).")


def best_example_row(ex: Example) -> dict:
    """Die Zeile, deren zusätzliche Niederlage den Erwartungswert am meisten erhöht (bei Gleichstand der niedrigere Platz)."""
    return max(ex.rows, key=lambda r: (r["change"], -r["rank"]))


def verdict_example(row: dict) -> tuple[str, str]:
    """Beispielsaison: Text zur Zeile, deren zusätzliche Niederlage am meisten bringt."""
    if row["change"] <= 0.0:
        return "info", ("In dieser Saison bringt eine zusätzliche Niederlage keiner der untersten Mannschaften etwas: Der Rang ändert sich nicht, oder der Erwartungswert bleibt gleich.")
    where = {"in der Lotterie": "in der Lotterie", "Eintritt in die Lotterie": "mit dem Eintritt in die Lotterie", "außerhalb": "außerhalb der Lotterie"}[row["zone"]]
    return "info", (f"Am meisten bringt in dieser Saison die zusätzliche Niederlage der Mannschaft auf Platz {row['rank'] + 1} von unten ({row['wins']} Siege): Sie fällt auf Platz {row['rank_after'] + 1}, "
                    f"und ihr Erwartungswert steigt von {de(row['ev_before'], 4)} auf {de(row['ev_after'], 4)} (Pick 1 = 1), {where}.")
