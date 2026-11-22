"""Draft-Lotterie ohne Tanking? Wie viel Anreiz zum Verlieren bleibt - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

In einer Liga mit Draft wählen die Schlechtesten zuerst, ausgelost nach Gewichten. Die Demo rechnet die Pickreihenfolge der Lotterie exakt (Plackett-Luce, Teilmengen-Rekursion)
und misst an simulierten Saisonen, wie viel eine zusätzliche Niederlage an erwartetem Pickwert bringt, innerhalb der Lotterie und beim Eintritt in sie. Alles ist ein Modell mit Annahmen.

Lauffähig mit: streamlit run app.py
"""

import pandas as pd
import streamlit as st

import dra_constants as C
import dra_evaluation as ev
import dra_scenario as S
from dra_layout import dunkles_design, kopf_css
from dra_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from dra_visualization import build_by_rank, build_expected, build_positions, build_sweep_rho

st.set_page_config(page_title="Draft-Lotterie ohne Tanking? Wie viel Anreiz zum Verlieren bleibt – Sebastian Hanisch", layout="wide")

de = ev.de
pct = ev.pct


@st.cache_data(show_spinner="Messe 10.000 Saisonen (rund 1 bis 2 Sekunden, bei 200 Spielen etwas länger) …")
def _counts(games, sigma):
    return S.measure_all(games, sigma)


@st.cache_data(show_spinner=False)
def _lottery(rho, k, form):
    return ev.make_lottery(rho, k, form)


@st.cache_data(show_spinner=False)
def _probe(settings):
    return ev.probe(settings)


def _show(verdict):
    kind, text = verdict
    getattr(st, kind)(text)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in dra_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🎟️ Draft-Lotterie ohne Tanking? Wie viel Anreiz zum Verlieren bleibt")
st.markdown(
    """
**In Ligen mit einem Draft wählen die Schlechtesten zuerst, ausgelost nach Gewichten, und eine zusätzliche Niederlage kann dadurch den erwarteten Pick verbessern („Tanking“).** Wie stark, und verschwindet der Anreiz, wenn die **Lotterie** die Schlechten nicht mehr begünstigt?
Die Demo rechnet die Pickreihenfolge der Lotterie **exakt** (Plackett-Luce, Teilmengen-Rekursion) und misst an simulierten Saisonen mit festen Zufalls-Seeds den **mittleren Gewinn einer zusätzlichen Niederlage**, **innerhalb der Lotterie** und **am Rand**, wo eine Niederlage eine Mannschaft erst in die Lotterie bringt.
In diesem Modell gilt: Je stärker die Lotterie die Schlechtesten begünstigt, desto größer ist der Gewinn einer zusätzlichen Niederlage innerhalb der Lotterie; eine gleichverteilte Lotterie beseitigt diesen Gewinn innerhalb der Lotterie, **am Rand bleibt er** (je Eintritt gerechnet, andere Zählbasis als innen: Eintritte gegen alle Fälle in der Lotterie).
**Alle Zahlen gelten für dieses Modell** (30 synthetische Mannschaften, Elo-Stärken, Gewichtsfamilie und Pickwert als Annahme, nur der Gewinn, nicht die Kosten einer Niederlage), **nicht für eine bestimmte Liga; echte Ligaquoten kommen nicht vor.**
Abgrenzung: [`zufallsgremium-demo`](https://github.com/sebastian-hanisch/zufallsgremium-demo) lost ein Gremium unter Quoten, mit dem Ziel gleicher Chancen (Leximin, Spaltengenerierung); hier sind die Gewichte vorgegeben, und gefragt ist, was die Losgewichte an Anreizen erzeugen.
[`siegtabelle-demo`](https://sebastianhanisch-siegtabelle-demo.streamlit.app/) misst, wie viel Zufall in einer Tabelle steckt; hier ist der Rang in der Tabelle die Eingabe der Lotterie. Wer den Anreiz zuerst ohne Fachbegriffe verstehen will, öffnet „💬 In einfachen Worten“.

Weiter unten: **🧭 Eine Saison Schritt für Schritt**, das **🎯 Ergebnis**, die **❓ Kernfrage**, vier Experimente (**🔬 ρ**, **🔬 Gewichtsfamilien**, **🔬 Lotteriegröße**, **🔬 Saison und Streuung**), die **🎲 Probe mit gewürfelten Lotterien**, **🚧 Wo die Annahmen enden**,
der Expander **⚠️ Annahmen, Grenzen und bekannte Probleme** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/tanking-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Dürfen die schlechtesten Mannschaften einer Liga zuerst auswählen, kann ein Anreiz zum absichtlichen Verlieren entstehen. Eine Lotterie soll ihn dämpfen: Die ersten Plätze der Auswahl werden verlost, und je schlechter eine Mannschaft ist, desto mehr Lose hat sie.

Die Demo rechnet an einer erfundenen Liga aus, wie viel eine zusätzliche Niederlage an Wert des Auswahlplatzes bringt. Sie trennt zwei Fälle: Die Mannschaft steht schon in der Lotterie, oder die Niederlage bringt sie erst hinein. Haben alle in der Lotterie gleich viele Lose, verschwindet der Gewinn innerhalb der Lotterie, am Rand bleibt er. Nicht gemessen werden die Kosten einer Niederlage. Alle Aussagen gelten nur für dieses Rechenbild, nicht für eine echte Liga.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/tanking-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Draft-Lotterie, und was „Anreiz zum Verlieren“ hier heißt", expanded=True):
    st.markdown(
        r"""
Eine Liga mit **30 Mannschaften** spielt eine Saison. Die **K schlechtesten** (wenigste Siege) kommen in die **Lotterie** und losen die ersten K Picks eines Drafts aus; die übrigen Mannschaften bekommen in dieser Rechnung keinen Pick (Wert 0).

1. **Saison:** Jede Mannschaft hat eine Stärke in Elo-Punkten (normalverteilt um 0), gewinnt jedes ihrer Spiele unabhängig mit der Elo-Erwartung gegen eine durchschnittliche Mannschaft; Gleichstände entscheidet ein Los.
2. **Lotterie:** Der Platz *j* in der Lotterie (*j* = 1 ist die schlechteste Mannschaft) hat das **Gewicht** ρ^(*j* − 1). Die Picks werden nacheinander vergeben, jeweils proportional zum Gewicht der noch übrigen Plätze.
3. **Pickwert:** Pick *j* ist $v_j$ wert; Pick 1 immer 1. Der **Erwartungswert** eines Platzes ist der mit den Pick-Wahrscheinlichkeiten gewichtete Pickwert.
4. **Anreiz:** Eine Mannschaft verliert ein Spiel mehr (alles andere gleich). Das setzt sie auf einen schlechteren Platz; der Anreiz ist die Änderung ihres Erwartungswerts. **Innen** heißt: die Mannschaft stand schon in der Lotterie. **Rand** heißt: die Niederlage bringt sie erst in die Lotterie.

| Begriff | Was er hier bedeutet |
|---|---|
| **Tanking** | Absichtlich verlieren, um einen besseren Pick zu bekommen. Die Demo misst nur, was es **bringt**, nicht was es **kostet** (Playoff-Chancen, Siegprämie, Ruf). |
| **ρ (Gewichtsfaktor)** | Die Gewichte fallen von Platz zu Platz um den Faktor ρ. ρ = 1: alle Plätze gleich (gleichverteilt). ρ nahe 0: die Reihenfolge folgt fast dem Rang. |
| **Plackett-Luce** | Das Modell der Reihenfolge: Pick für Pick bekommt ein übriger Platz den nächsten Pick mit der Wahrscheinlichkeit „Gewicht geteilt durch Gewicht aller Übrigen“. Hier **exakt** gerechnet, über alle Teilmengen der Lotterie-Plätze. |
| **Pickwert linear** | (K + 1 − Pick) / K: Pick 1 ist 1 wert, der letzte Pick 1/K. Annahme, keine Messung. |
| **Pickwert 1/Pick** | 1/Pick: Pick 1 ist 1 wert, Pick 2 die Hälfte, Pick 14 nur 1/14. Der erste Pick zählt hier viel mehr als alle späteren. Annahme. |
| **Gewichtsfamilie „Potenz“** | Gewichte $j^{-s}$ statt $\rho^{j-1}$; nur im Familienvergleich (Experiment 2). s = 0 ist gleichverteilt, großes s fast nach Rang. |
| **Elo-Streuung** | Standardabweichung der Mannschaftsstärken in Elo-Punkten (um 0). Elo-Erwartung gegen den Durchschnitt: 1 / (1 + 10^(−Stärke/400)). |
| **Übergangszählung** | Wie oft eine Mannschaft auf Platz *a* durch eine zusätzliche Niederlage auf Platz *b* fällt, gezählt über fünf feste Zufalls-Seeds mit je 2000 Saisonen. Sie hängt nur an Saisonlänge und Elo-Streuung, nicht an ρ, K oder Pickwert. |
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Lotterie**")
    rho = st.slider("ρ (Gewichtsfaktor: 1 = gleichverteilt)", *bounds("rho_slider"), step=C.RHO_STEP, key="rho_slider",
                    help="Das Gewicht des Platzes j der Lotterie ist ρ hoch (j − 1); Platz 1 ist die schlechteste Mannschaft. Kleineres ρ begünstigt die Schlechtesten stärker.")
    k = st.slider("Mannschaften in der Lotterie K", *bounds("k_slider"), step=1, key="k_slider",
                  help="Die K schlechtesten der 30 Mannschaften kommen in die Lotterie und losen die ersten K Picks. Die exakte Rechnung geht bis K = 14.")
    st.markdown("**Pickwert (Annahme)**")
    form = st.radio("Wert eines Picks", list(C.VALUE_FORM_LABELS), format_func=C.VALUE_FORM_LABELS.get, key="form_radio",
                    help="Linear: der Wert fällt gleichmäßig von 1 auf 1/K. 1/Pick: der erste Pick ist viel mehr wert als die späteren.")
    st.markdown("**Saison (Annahme)**")
    games = st.slider("Spiele je Mannschaft", *bounds("games_slider"), step=1, key="games_slider",
                      help="Mehr Spiele machen die Tabelle ordentlicher: weniger Gleichstände, weniger Zufall im Rang. Gemessen wird bei jeder Änderung neu (rund 1 bis 2 Sekunden).")
    sigma = st.slider("Elo-Streuung der Stärken", *bounds("sigma_slider"), step=C.SIGMA_STEP, key="sigma_slider",
                      help="Standardabweichung der Stärken in Elo-Punkten (normalverteilt um 0). Kleiner: die Mannschaften sind ähnlicher, der Zufall wirkt stärker.")
    st.markdown("**Beispielsaison**")
    seed = st.number_input("Zufalls-Seed der Beispielsaison und der Probe", *bounds("seed_input"), key="seed_input", step=1,
                           help="Wirkt nur auf die Beispielsaison und die Probe, nicht auf die gemessenen Zahlen (feste Zufalls-Seeds 101 bis 105).")
    st.button("🎲 Neue Beispielsaison", width="stretch", on_click=randomize_seed)

sync_query_params({"rho_slider": float(rho), "k_slider": int(k), "form_radio": str(form), "games_slider": int(games), "sigma_slider": int(sigma), "seed_input": int(seed)})

settings = ev.Settings(rho=float(rho), k=int(k), form=str(form), games=int(games), sigma=int(sigma), seed=int(seed))
counts = _counts(settings.games, settings.sigma)
lottery = _lottery(settings.rho, settings.k, settings.form)
a = ev.analyse(settings, counts)
flat, rank_like = ev.reference_incentives(settings, counts)

# --- Beispielsaison (wachsendes Beispiel) ----------------------------------------------------------------------------------------------------------

st.markdown("## 🧭 Eine Saison Schritt für Schritt")
st.caption("Eine Saison mit dem Zufallsgenerator der Demo (Zufalls-Seed der Seitenleiste), die Lotterie der Einstellungen und die Wirkung einer zusätzlichen Niederlage. Die Schritte bauen aufeinander auf.")
ex = ev.example(settings)

st.markdown("**Schritt 1: die Tabelle.** Die untersten Plätze der Saison (Platz 1 = wenigste Siege); in der Lotterie stehen die ersten K, die Spalte „Platz danach“ gehört zu Schritt 3.")
st.dataframe(
    pd.DataFrame({
        "Platz von unten": [r["rank"] + 1 for r in ex.rows],
        "Siege": [r["wins"] for r in ex.rows],
        "Elo-Stärke": [round(ex.season.strengths[r["team"]]) for r in ex.rows],
        "Lotterie": ["ja" if r["rank"] < settings.k else "nein" for r in ex.rows],
        "Gewicht": [lottery.weights[r["rank"]] if r["rank"] < settings.k else None for r in ex.rows],
    }),
    hide_index=True, width="stretch", column_config={"Gewicht": st.column_config.NumberColumn(format="%.4f"), "Elo-Stärke": st.column_config.NumberColumn(format="%d")},
)

st.markdown("**Schritt 2: wer bekommt welchen Pick.** Die exakte Wahrscheinlichkeit jedes Platzes der Lotterie für jeden Pick; darunter der Erwartungswert je Platz.")
st.plotly_chart(build_positions(lottery.positions), width="stretch", key="positions_chart")
st.plotly_chart(build_expected(lottery.expected, lottery.values, settings.k), width="stretch", key="expected_chart")
st.caption(f"Der schlechtesten Mannschaft gehört der erste Pick mit der Wahrscheinlichkeit {pct(lottery.p_top, 1)}; ihr Erwartungswert ist {de(lottery.expected[0], 4)}, der des letzten Platzes {de(lottery.expected[-1], 4)} (Pick 1 = 1).")

st.markdown("**Schritt 3: eine zusätzliche Niederlage.** Für jeden der untersten Plätze dieser Saison: auf welchen Platz fällt die Mannschaft, wenn nur sie ein Spiel mehr verliert, und was ändert das an ihrem Erwartungswert?")
st.dataframe(
    pd.DataFrame({
        "Platz von unten": [r["rank"] + 1 for r in ex.rows],
        "Siege": [r["wins"] for r in ex.rows],
        "Platz danach": [r["rank_after"] + 1 for r in ex.rows],
        "Erwartungswert vorher": [r["ev_before"] for r in ex.rows],
        "Erwartungswert danach": [r["ev_after"] for r in ex.rows],
        "Änderung": [r["change"] for r in ex.rows],
        "Lage": [r["zone"] for r in ex.rows],
    }),
    hide_index=True, width="stretch",
    column_config={c: st.column_config.NumberColumn(format="%.4f") for c in ("Erwartungswert vorher", "Erwartungswert danach", "Änderung")},
)
_show(ev.verdict_example(ev.best_example_row(ex)))

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis (gemessen an 10.000 Saisonen)")
inc = a.incentive
m1, m2, m3, m4 = st.columns(4)
m1.metric("Schlechteste bekommt Pick 1", pct(lottery.p_top, 1), help="Exakt aus den Gewichten: w₁ geteilt durch die Summe aller Gewichte.")
m2.metric("Anreiz innerhalb der Lotterie", de(inc.inside, 3), help="Mittlere Änderung des Erwartungswerts (Pick 1 = 1) durch eine zusätzliche Niederlage, nur für Mannschaften, die schon in der Lotterie stehen.")
m3.metric("Gewinn beim Eintritt in die Lotterie", de(inc.edge, 3), help="Mittlere Änderung des Erwartungswerts (Pick 1 = 1), wenn eine Niederlage eine Mannschaft erst in die Lotterie bringt; nur diese Fälle.")
m4.metric("Eintritte unter allen Fällen der Zone", pct(inc.edge_share, 1), help="Anteil der Eintritte an den Fällen „Mannschaft steht in der Lotterie“ plus „Mannschaft tritt durch eine Niederlage ein“.")
st.caption(
    f"Fünf Messungen mit je 2000 Saisonen (Zufalls-Seeds 101 bis 105): Anreiz innen {de(min(inc.inside_by_seed), 3)} bis {de(max(inc.inside_by_seed), 3)}, Gewinn beim Eintritt "
    f"{de(min(inc.edge_by_seed), 3)} bis {de(max(inc.edge_by_seed), 3)}. Gemessen sind {inc.n_inside:,} Fälle innen und {inc.n_edge:,} Eintritte; die beiden Zahlen werden nie zu einer vermischt.".replace(",", ".")
)
st.plotly_chart(build_by_rank(inc.by_rank, flat.by_rank, settings.k), width="stretch", key="by_rank_chart")
st.caption("Je Platz vor der Niederlage: mittlere Änderung des Erwartungswerts durch eine zusätzliche Niederlage (Mittel über alle gemessenen Saisonen, auch wenn sich der Platz nicht ändert). "
           "Die Rauten zeigen dasselbe bei gleichverteilter Lotterie: innen null, aber ein Ausschlag am ersten Platz außerhalb der Lotterie.")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Wie viel Anreiz zum Verlieren bleibt?")
_show(ev.verdict_core(a, flat, rank_like))

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Wie hängt der Anreiz von ρ ab?")
st.caption(f"{settings.k} Mannschaften in der Lotterie, {settings.games} Spiele, Elo-Streuung {settings.sigma} aus der Seitenleiste; ρ von {de(C.RHO_SWEEP[0])} bis {de(C.RHO_SWEEP[-1])}, beide Pickwert-Formen.")
rows_rho = ev.sweep_rho(counts, settings.k)
c1, c2 = st.columns(2)
with c1:
    st.markdown("**Innerhalb der Lotterie**")
    st.plotly_chart(build_sweep_rho(rows_rho, "inside", "mittlere Änderung des Erwartungswerts", C.COLOR_INSIDE), width="stretch", key="sweep_rho_inside")
with c2:
    st.markdown("**Beim Eintritt in die Lotterie (Rand)**")
    st.plotly_chart(build_sweep_rho(rows_rho, "edge", "mittlerer Gewinn beim Eintritt", C.COLOR_EDGE), width="stretch", key="sweep_rho_edge")
_show(ev.verdict_sweep_rho(rows_rho, settings.form))
st.dataframe(
    pd.DataFrame({
        "ρ": [r["rho"] for r in rows_rho],
        "Schlechteste bekommt Pick 1": [100.0 * r["p_top"] for r in rows_rho],
        "Anreiz innen": [r[settings.form]["inside"] for r in rows_rho],
        "Gewinn beim Eintritt (Rand)": [r[settings.form]["edge"] for r in rows_rho],
    }),
    hide_index=True, width="stretch",
    column_config={"Schlechteste bekommt Pick 1": st.column_config.NumberColumn(format="%.1f %%"), "Anreiz innen": st.column_config.NumberColumn(format="%.3f"),
                   "Gewinn beim Eintritt (Rand)": st.column_config.NumberColumn(format="%.3f"), "ρ": st.column_config.NumberColumn(format="%.2f")},
)
st.caption("Die Tabelle gilt für den Pickwert der Seitenleiste. Der Anteil der Eintritte hängt nicht von ρ ab (er kommt aus der Saison, nicht aus der Lotterie).")

st.subheader("🔬 Experiment 2: Gilt der Befund für jede Gewichtsfamilie?")
st.caption("Zwei Familien bei **gleicher Wahrscheinlichkeit des ersten Picks** für die schlechteste Mannschaft (gleiche Zähleinheit): geometrisch ρ^(j−1) mit ρ wie in der ersten Spalte, und Potenz j^(−s) mit s so gewählt, dass die Wahrscheinlichkeit gleich ist.")
rows_fam = ev.sweep_family(counts, settings.k, settings.form)
st.dataframe(
    pd.DataFrame({
        "ρ (geometrisch)": [r["rho"] for r in rows_fam],
        "s (Potenz)": [r["s"] for r in rows_fam],
        "Schlechteste bekommt Pick 1": [100.0 * r["p_top"] for r in rows_fam],
        "innen, geometrisch": [r["geometric"]["inside"] for r in rows_fam],
        "innen, Potenz": [r["power"]["inside"] for r in rows_fam],
        "Rand, geometrisch": [r["geometric"]["edge"] for r in rows_fam],
        "Rand, Potenz": [r["power"]["edge"] for r in rows_fam],
    }),
    hide_index=True, width="stretch",
    column_config={"Schlechteste bekommt Pick 1": st.column_config.NumberColumn(format="%.1f %%"), "ρ (geometrisch)": st.column_config.NumberColumn(format="%.2f"),
                   "s (Potenz)": st.column_config.NumberColumn(format="%.2f"),
                   **{c: st.column_config.NumberColumn(format="%.3f") for c in ("innen, geometrisch", "innen, Potenz", "Rand, geometrisch", "Rand, Potenz")}},
)
_show(ev.verdict_family(rows_fam))

st.subheader("🔬 Experiment 3: Wie hängt der Anreiz von der Größe der Lotterie ab?")
st.caption(f"ρ = {de(settings.rho)} und Pickwert wie in der Seitenleiste; die Lotterie umfasst {C.K_SWEEP[0]} bis {C.K_SWEEP[-1]} der schlechtesten Mannschaften (die Saisonen sind dieselben).")
rows_k = ev.sweep_k(counts, settings.rho, settings.form)
st.dataframe(
    pd.DataFrame({
        "Mannschaften in der Lotterie": [r["k"] for r in rows_k],
        "Schlechteste bekommt Pick 1": [100.0 * r["p_top"] for r in rows_k],
        "Anreiz innen": [r["inside"] for r in rows_k],
        "Gewinn beim Eintritt (Rand)": [r["edge"] for r in rows_k],
        "Eintritte unter allen Fällen der Zone": [100.0 * r["edge_share"] for r in rows_k],
    }),
    hide_index=True, width="stretch",
    column_config={"Schlechteste bekommt Pick 1": st.column_config.NumberColumn(format="%.1f %%"), "Eintritte unter allen Fällen der Zone": st.column_config.NumberColumn(format="%.1f %%"),
                   "Anreiz innen": st.column_config.NumberColumn(format="%.3f"), "Gewinn beim Eintritt (Rand)": st.column_config.NumberColumn(format="%.3f")},
)
_show(ev.verdict_k(rows_k))

st.subheader("🔬 Experiment 4: Wie empfindlich ist der Befund gegen Saisonlänge und Elo-Streuung?")
st.caption(f"Lotterie wie in der Seitenleiste (ρ = {de(settings.rho)}, K = {settings.k}); Saisonlänge {C.GAMES_SWEEP[0]} bis {C.GAMES_SWEEP[-1]} Spiele bei Elo-Streuung {settings.sigma}, Elo-Streuung {C.SIGMA_SWEEP[0]} bis {C.SIGMA_SWEEP[-1]} bei {settings.games} Spielen. "
           "Jede Zeile ist eine neue Messung mit 10.000 Saisonen; das dauert zusammen rund 10 bis 15 Sekunden, darum erst auf Knopfdruck.")
season_key = (settings.rho, settings.k, settings.form, settings.games, settings.sigma)
if st.button("Saisonlänge und Streuung messen", key="season_button"):
    with st.spinner("Messe 8 Reihen mit je 10.000 Saisonen (rund 10 bis 15 Sekunden) …"):
        st.session_state["season_result"] = (season_key, ev.sweep_season(settings))
if "season_result" in st.session_state and st.session_state["season_result"][0] == season_key:
    result = st.session_state["season_result"][1]
    for name, label, rows in (("games", "Spiele je Mannschaft", result["games"]), ("sigma", "Elo-Streuung", result["sigma"])):
        st.dataframe(
            pd.DataFrame({
                label: [r[name] for r in rows],
                "Anreiz innen": [r["inside"] for r in rows],
                "Streuung der fünf Messungen (kleinster bis größter Wert)": [f"{de(r['inside_min'], 3)} bis {de(r['inside_max'], 3)}" for r in rows],
                "Gewinn beim Eintritt (Rand)": [r["edge"] for r in rows],
                "Eintritte unter allen Fällen der Zone": [100.0 * r["edge_share"] for r in rows],
            }),
            hide_index=True, width="stretch",
            column_config={"Anreiz innen": st.column_config.NumberColumn(format="%.3f"), "Gewinn beim Eintritt (Rand)": st.column_config.NumberColumn(format="%.3f"),
                           "Eintritte unter allen Fällen der Zone": st.column_config.NumberColumn(format="%.1f %%")},
        )
    _show(ev.verdict_season(result))

st.subheader("🎲 Probe: gewürfelte Lotterien gegen die exakte Rechnung")
st.caption(f"{C.MC_DRAWS:,} Lotterien mit dem Zufallsgenerator der Demo (SplitMix64), den Einstellungen der Seitenleiste und dem Zufalls-Seed; das Würfeln dauert rund eine Sekunde.".replace(",", "."))
if st.button("Lotterien würfeln", key="probe_button"):
    with st.spinner(f"Würfle {C.MC_DRAWS:,} Lotterien (rund 1 Sekunde) …".replace(",", ".")):
        st.session_state["probe"] = (settings, _probe(settings))
if "probe" in st.session_state and st.session_state["probe"][0] == settings:
    _show(ev.verdict_probe(st.session_state["probe"][1]))

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Nur der Gewinn einer Niederlage, nicht ihre Kosten** | Die Zahlen sagen, was eine Niederlage an Pick-Erwartungswert bringt, nicht ob sie sich lohnt: Playoff-Chancen, Siegprämien und Ruf kosten etwas und fehlen hier. | Wann lohnt Verlieren? |
| **Pickwert linear oder 1/Pick, Gewichte geometrisch oder Potenz** | Gewählte Formen, keine Messung an einer Liga; die Größenordnung des Anreizes hängt am Pickwert (Experiment 1 zeigt beide Formen), die Gewichtsfamilie verschiebt Innen- und Randwert (Experiment 2). | – |
| **Siege unabhängig, gegen eine durchschnittliche Mannschaft** | In einer echten Liga hängen die Siege über die Paarungen zusammen (jeder Sieg ist eine Niederlage eines anderen); hier summieren sich die Siege nicht auf die Zahl der Spiele. | – |
| **Elo-Stärken normalverteilt, eine Streuung für alle Mannschaften** | Gewählt, nicht geschätzt; Experiment 4 misst die Wirkung von Streuung und Saisonlänge auf den Anreiz. | – |
| **Eine Niederlage mehr, alles andere gleich** | Jede Mannschaft wird einzeln betrachtet; wie sich alle Mannschaften gleichzeitig verhalten (Gleichgewicht) und wann eine Niederlage überhaupt gewählt werden kann (Restprogramm, Gegner) fehlt. | – |
| **Gleichstand per Los** | Echte Ligen haben feste Tiebreak-Regeln; sie ändern, wie oft eine Niederlage den Platz wechselt. | [`siegtabelle-demo`](https://sebastianhanisch-siegtabelle-demo.streamlit.app/) (Zufall in der Tabelle) |
| **Keine echten Ligaquoten** | Die Demo nennt keine Quoten einer bestimmten Liga und macht keine Aussage über sie. | – |
| **Andere Lotterie- und Tauschregeln** | Andere Lotterie- und Tauschregeln aus der Literatur (Munro und Banchio, nur aus einem Zeitungsbericht bekannt) und das Tauschen von Picks sind nicht nachgerechnet; sie stehen in der README nur als Hinweis. | – |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen:** 30 synthetische Mannschaften; Elo-Stärken normalverteilt um 0; Siege binomial mit der Elo-Erwartung gegen den Durchschnitt, unabhängig zwischen den Mannschaften; Gleichstand per Los; die K Schlechtesten kommen in die Lotterie; Gewichte ρ^(j−1) (Familienvergleich: j^(−s));
Pickwert linear oder 1/Pick, außerhalb der Lotterie 0; Plackett-Luce-Reihenfolge, exakt gerechnet; Anreiz = Änderung des Erwartungswerts durch eine zusätzliche Niederlage.

**Grenzen:** nur der Gewinn, nicht die Kosten einer Niederlage; keine echten Ligaquoten und keine Aussage über eine bestimmte Liga; keine Gleichgewichtsrechnung (jede Mannschaft einzeln); die exakte Rechnung der Positionen geht bis K = 14.

**Bekannte Probleme und Unsicherheiten:** Die Zahlen der Saison sind Messungen mit festen Zufalls-Seeds (fünf Messungen mit je 2000 Saisonen); die Streuung der fünf Messungen steht unter dem Ergebnis, aber keine Fehlergrenze. Die Saisonen rechnen vektorisiert mit numpy; die Umrechnung der Zufallszahlen in
normalverteilte Stärken nutzt `log` und `cos` des Systems, die zufälligen Zahlen selbst (SplitMix64) sind plattformfest. Nur an erfundenen Mannschaften geprüft, im Browser mit echten Klicks nicht getestet (nur Streamlits AppTest).
        """
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/tanking-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Zahl $K$ der Mannschaften in der Lotterie, der Gewichtsfaktor $\rho$, die Form des Pickwerts, die Zahl der Spiele $G$ und die Elo-Streuung $\sigma$. Gesucht sind die Verteilung der Picks, die Erwartung $E_k$ je Platz und der Anreiz einer zusätzlichen Niederlage, innen und am Rand.

| Symbol | Bedeutung |
|---|---|
| $K$ | Zahl der Mannschaften in der Lotterie (die schlechtesten $K$ von 30) |
| $w_j$ | Gewicht des Platzes $j$ der Lotterie (Platz 1 ist die schlechteste Mannschaft); im Bild der Seite die Zahl der Lose |
| $v_j$ | Wert des Picks $j$ (Annahme: linear oder $1/j$) |
| $P_{i,j}$ | Wahrscheinlichkeit, dass der Lotterieplatz $i$ den Pick $j$ bekommt |
| $E_k$ | Erwartung des Lotterieplatzes $k$: mit den Pick-Wahrscheinlichkeiten gewichteter Pickwert, null außerhalb der Lotterie |
| $T(a, b)$ | Zählung: wie oft eine Mannschaft durch eine zusätzliche Niederlage von Rang $a$ auf Rang $b$ fällt |
| $\bar\Delta_{\text{innen}}$, $\bar\Delta_{\text{Rand}}$ | mittlerer Gewinn einer zusätzlichen Niederlage innerhalb der Lotterie bzw. am Rand |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/tanking-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** Lotteriegröße $K$, Gewichtsfaktor $\rho$, Pickwert-Form, Zahl der Spiele $G$, Elo-Streuung $\sigma$. **Gesucht:** die Positionsverteilung der Lotterie, der Erwartungswert $E_k$ je Platz und der Anreiz einer zusätzlichen Niederlage, innen und am Rand.

| Symbol | Bedeutung |
|---|---|
| $K$ | Zahl der Mannschaften in der Lotterie (die schlechtesten $K$ von $N = 30$) |
| $w_j = \rho^{\,j-1}$ | Gewicht des Platzes $j$ der Lotterie ($j = 1$: schlechteste Mannschaft) |
| $v_j$ | Wert des Picks $j$: $(K+1-j)/K$ oder $1/j$ |
| $P_{i,j}$ | Wahrscheinlichkeit, dass der Platz $i$ den Pick $j$ bekommt |
| $E_k$ | Erwartungswert des Platzes $k$: $\sum_j P_{k,j}\, v_j$; für $k > K$ gilt $E_k = 0$ |
| $r_i$, $p_i$ | Elo-Stärke und Siegwahrscheinlichkeit der Mannschaft $i$ |
| $a \to b$ | Übergang vom Platz $a$ auf den Platz $b \le a$ durch eine zusätzliche Niederlage |

**Pickreihenfolge (Plackett-Luce).** Ist $S$ die Menge der Plätze, die schon einen Pick haben, bekommt der Platz $i \notin S$ den nächsten Pick mit der Wahrscheinlichkeit

$$\frac{w_i}{\sum_{l \notin S} w_l}$$

**Exakte Rekursion über Teilmengen.** $f(S)$ sei die Wahrscheinlichkeit, dass die ersten $|S|$ Picks genau an die Plätze in $S$ gehen:

$$f(\emptyset) = 1, \qquad f(T) = \sum_{i \in T} f(T \setminus \{i\}) \, \frac{w_i}{\sum_{l \notin T \setminus \{i\}} w_l}$$

$$P_{i,j} = \sum_{S:\ |S| = j-1,\ i \notin S} f(S)\, \frac{w_i}{\sum_{l \notin S} w_l}$$

Der Aufwand ist $2^K \cdot K$ Schritte, bei $K = 14$ rund 230 000. Das Restgewicht wird aus den Gewichten außerhalb aufsummiert, nicht als Gesamtgewicht minus Teilmenge: Die Differenz verliert bei kleinem $\rho$ alle Stellen (bei $\rho = 0{,}05$ ist $w_{14} \approx 10^{-17}$).

**Erwartungswert eines Platzes.**

$$E_k = \sum_{j=1}^{K} P_{k,j}\, v_j$$

**Saison.** Mit $r_i \sim \mathcal N(0, \sigma^2)$ und

$$p_i = \frac{1}{1 + 10^{-r_i/400}}, \qquad \text{Siege}_i \sim \mathrm{Bin}(G, p_i)$$

ordnet die Tabelle nach Siegen (wenigste zuerst), Gleichstände nach einem zufälligen Schlüssel je Mannschaft. Der Platz nach einer zusätzlichen Niederlage ist die Zahl der anderen Mannschaften, die dann schlechter stehen.

**Anreiz.** Für den Übergang $a \to b$ ist die Änderung $\Delta(a \to b) = E_b - E_a$. Mit der Zählung $T(a, b)$ der Übergänge über alle gemessenen Saisonen und Mannschaften:

$$\bar\Delta_{\text{innen}} = \frac{\sum_{a \le K,\ b} T(a, b)\, \Delta(a \to b)}{\sum_{a \le K,\ b} T(a, b)}$$

$$\bar\Delta_{\text{Rand}} = \frac{\sum_{a > K,\ b \le K} T(a, b)\, \Delta(a \to b)}{\sum_{a > K,\ b \le K} T(a, b)}$$

Beide Zahlen werden getrennt ausgewiesen. Der Anteil der Eintritte ist $\sum_{a>K,\,b\le K} T \big/ \left( \sum_{a \le K,\,b} T + \sum_{a>K,\,b\le K} T \right)$.

**Gleichverteilte Lotterie.** Bei $\rho = 1$ gilt $P_{i,j} = 1/K$ für alle $i, j$, also ist $E_k$ für alle $k \le K$ gleich $\bar v = \frac{1}{K}\sum_j v_j$. Damit ist $\bar\Delta_{\text{innen}} = 0$, und jeder Eintritt bringt genau $\bar v$:

$$\bar\Delta_{\text{Rand}} = \bar v = \frac{K+1}{2K} \ \text{(linear)}, \qquad \bar v = \frac{1}{K}\sum_{j=1}^{K} \frac1j \ \text{(1/Pick)}$$

**Literatur** (nicht im Volltext gelesen, Angaben nicht geprüft): Plackett (1975), The analysis of permutations, Applied Statistics 24; Luce (1959), Individual Choice Behavior; Munro und Banchio zu Draft-Regeln (nur aus einem Zeitungsbericht bekannt, Volltext nicht gelesen, keine Aussage über das Ergebnis, nicht nachgerechnet).
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zur Reihe: [Wettbewerbsverzerrung: Reihenfolge und Anreize](https://sebastianhanisch.net/konzepte-wettbewerbsverzerrung.html)."
)
