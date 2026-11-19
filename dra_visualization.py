"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import dra_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=340, bottom=10):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=bottom), legend=dict(orientation="h", y=-0.3), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def build_positions(positions):
    """Wer bekommt welchen Pick: Wahrscheinlichkeit je Platz der Lotterie (Zeilen, 1 = schlechteste Mannschaft) und Pick (Spalten), in Prozent."""
    k = len(positions)
    fig = go.Figure(go.Heatmap(
        z=[[100.0 * x for x in row] for row in positions], x=[str(j + 1) for j in range(k)], y=[str(i + 1) for i in range(k)], colorscale="Teal", zmin=0, zmax=100,
        colorbar=dict(title=dict(text="%", side="top"), tickvals=[0, 25, 50, 75, 100]),
        hovertemplate="Platz %{y} bekommt Pick %{x}: %{z:.2f} %<extra></extra>",
    ))
    fig.update_xaxes(title_text="Pick", type="category")
    fig.update_yaxes(title_text="Platz in der Lotterie (1 = schlechteste Mannschaft)", type="category", autorange="reversed")
    return _base(fig, height=380, bottom=40)


def build_expected(expected, values, k):
    """Wert eines Picks (Linie) und Erwartungswert je Platz der Lotterie (Balken); Achse fest von 0 bis 1,05."""
    places = [str(i + 1) for i in range(k)]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=places, y=list(expected), marker_color=C.COLOR_INSIDE, name="Erwartungswert des Picks für diesen Platz", hovertemplate="Platz %{x}: %{y:.4f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=places, y=list(values), mode="lines+markers", line=dict(color=C.COLOR_LINE, dash="dot"), name="Wert des Picks mit dieser Nummer",
                             hovertemplate="Pick %{x}: %{y:.4f}<extra></extra>"))
    fig.update_xaxes(title_text="Platz in der Lotterie bzw. Nummer des Picks", type="category")
    fig.update_yaxes(title_text="Wert (Pick 1 = 1)", range=[0, 1.05])
    return _base(fig, bottom=40)


def build_by_rank(by_rank, by_rank_flat, k, shown=None):
    """Mittlere Änderung des Erwartungswerts durch eine zusätzliche Niederlage, je Platz vor der Niederlage (Mittel über alle gemessenen Saisonen)."""
    shown = shown or min(len(by_rank), k + 4)
    places = [str(i + 1) for i in range(shown)]
    fig = go.Figure()
    colors = [C.COLOR_INSIDE if i < k else C.COLOR_EDGE for i in range(shown)]
    fig.add_trace(go.Bar(x=places, y=list(by_rank[:shown]), marker_color=colors, name="gewählte Einstellung",
                         hovertemplate="Platz %{x}: %{y:.4f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=places, y=list(by_rank_flat[:shown]), mode="markers", marker=dict(color="black", size=8, symbol="diamond"), name="gleichverteilt (ρ = 1)",
                             hovertemplate="Platz %{x} bei ρ = 1: %{y:.4f}<extra></extra>"))
    fig.add_vline(x=k - 0.5, line=dict(color=C.COLOR_GREY, dash="dot"))
    ymax = max(max(by_rank[:shown]), max(by_rank_flat[:shown]), 0.05)
    fig.update_xaxes(title_text="Platz vor der Niederlage (1 = schlechteste Mannschaft); grün: in der Lotterie, orange: außerhalb", type="category")
    fig.update_yaxes(title_text="mittlere Änderung des Erwartungswerts", range=[0, 1.08 * ymax])
    return _base(fig, bottom=60)


def build_sweep_rho(rows, key, ytitle, color):
    """Anreiz über das Raster von rho, beide Pickwert-Formen; die x-Achse läuft von gleichverteilt (ρ = 1) nach fast nach Rang."""
    xs = [r["rho"] for r in rows]
    fig = go.Figure()
    for form, name, dash in (("linear", "Pickwert linear", "solid"), ("inverse", "Pickwert 1/Pick", "dash")):
        fig.add_trace(go.Scatter(x=xs, y=[r[form][key] for r in rows], mode="lines+markers", name=name, line=dict(color=color, width=3, dash=dash),
                                 hovertemplate="ρ = %{x}: %{y:.4f}<extra></extra>"))
    fig.update_xaxes(title_text="ρ (1 = gleichverteilt, klein = fast nach Rang)", autorange="reversed")
    fig.update_yaxes(title_text=ytitle, rangemode="tozero")
    return _base(fig, bottom=40)
