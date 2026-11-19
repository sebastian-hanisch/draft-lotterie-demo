"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: lädt app.py mit den Standardeinstellungen, klickt jeden Preset-Button, fährt jeden Regler an
seine Grenzen und prüft, dass kein Python-Fehler auftritt (insbesondere keine doppelten Element-Schlüssel der Diagramme), dazu jede Einstellung gegen die Auswertung."""

import os

import pytest
from streamlit.testing.v1 import AppTest

import dra_constants as C
import dra_evaluation as ev
import dra_scenario as S

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _metrics(at):
    return {m.label: m.value for m in at.metric}


def _expected_metrics(settings):
    a = ev.analyse(settings, S.measure_all(settings.games, settings.sigma))
    return {"Schlechteste bekommt Pick 1": ev.pct(a.lottery.p_top, 1), "Anreiz innerhalb der Lotterie": ev.de(a.incentive.inside, 3),
            "Gewinn beim Eintritt in die Lotterie": ev.de(a.incentive.edge, 3), "Eintritte unter allen Fällen der Zone": ev.pct(a.incentive.edge_share, 1)}


def test_app_loads_without_exception_and_shows_the_default_numbers():
    at = _fresh_app()
    assert _metrics(at) == _expected_metrics(ev.Settings())


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_every_preset_runs_and_shows_the_numbers_for_its_settings(name):
    at = _fresh_app()
    at.sidebar.button(key=f"preset_{name}").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert _metrics(at) == _expected_metrics(ev.Settings(**C.PRESETS[name]))


def test_every_slider_at_its_min_and_max_does_not_raise():
    for key in ("rho_slider", "k_slider", "games_slider", "sigma_slider"):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.sidebar.slider(key=key)
            value = slider.min if edge == "min" else slider.max
            slider.set_value(int(value) if isinstance(slider.value, int) else value).run(timeout=TIMEOUT)
            assert not at.exception, (key, edge, [str(e) for e in at.exception])


def test_the_app_passes_every_control_to_the_right_setting():
    """Schlüsselwörter statt Reihenfolge (feedback_settings_dataclass_keyword_args): jeder Regler wirkt auf seine Größe."""
    at = _fresh_app()
    at.sidebar.slider(key="rho_slider").set_value(0.5)
    at.sidebar.slider(key="k_slider").set_value(9)
    at.sidebar.radio(key="form_radio").set_value("inverse")
    at.sidebar.slider(key="games_slider").set_value(40)
    at.sidebar.slider(key="sigma_slider").set_value(50)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert _metrics(at) == _expected_metrics(ev.Settings(rho=0.5, k=9, form="inverse", games=40, sigma=50))


def test_the_seed_changes_only_the_example_and_not_the_measured_numbers():
    a = _fresh_app()
    b = _fresh_app()
    b.sidebar.number_input(key="seed_input").set_value(777).run(timeout=TIMEOUT)
    assert not b.exception
    assert _metrics(a) == _metrics(b)
    assert not a.dataframe[0].value.equals(b.dataframe[0].value)      # die Beispieltabelle der Saison ist eine andere


def test_all_corners_at_once_do_not_raise():
    for corner in ("min", "max"):
        at = _fresh_app()
        for key, (lo, hi) in {"rho_slider": (C.RHO_MIN, C.RHO_MAX), "k_slider": (C.K_MIN, C.K_MAX), "games_slider": (C.GAMES_MIN, C.GAMES_MAX),
                              "sigma_slider": (C.SIGMA_MIN, C.SIGMA_MAX)}.items():
            at.sidebar.slider(key=key).set_value(lo if corner == "min" else hi)
        at.sidebar.number_input(key="seed_input").set_value(0 if corner == "min" else C.SEED_MAX)
        at.sidebar.radio(key="form_radio").set_value("linear" if corner == "min" else "inverse")
        at.run(timeout=TIMEOUT)
        assert not at.exception, (corner, [str(e) for e in at.exception])


def test_the_new_example_button_changes_the_seed():
    at = _fresh_app()
    before = at.sidebar.number_input(key="seed_input").value
    at.sidebar.button[-1].click().run(timeout=TIMEOUT)
    assert not at.exception and at.sidebar.number_input(key="seed_input").value != before


def test_the_probe_button_shows_a_verdict_and_it_vanishes_after_a_change():
    at = _fresh_app()
    assert not [s for s in at.success if "gewürfelte Lotterien" in s.value]
    next(b for b in at.button if b.key == "probe_button").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    shown = [s for s in list(at.success) + list(at.warning) if "gewürfelte Lotterien" in s.value]
    assert len(shown) == 1 and f"{C.MC_DRAWS} gewürfelte Lotterien" in shown[0].value
    at.sidebar.slider(key="rho_slider").set_value(0.5).run(timeout=TIMEOUT)
    assert not [s for s in list(at.success) + list(at.warning) if "gewürfelte Lotterien" in s.value]


def test_the_season_button_measures_eight_rows_and_the_result_vanishes_after_a_change():
    at = _fresh_app()
    assert not [i for i in at.info if "Saisonlänge (" in i.value]
    next(b for b in at.button if b.key == "season_button").click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    shown = [i for i in at.info if "Saisonlänge (" in i.value]
    assert len(shown) == 1 and f"({C.GAMES_SWEEP[0]} bis {C.GAMES_SWEEP[-1]} Spiele)" in shown[0].value
    at.sidebar.slider(key="sigma_slider").set_value(50).run(timeout=TIMEOUT)
    assert not [i for i in at.info if "Saisonlänge (" in i.value]


def test_the_expanders_are_present_by_title():
    at = _fresh_app()
    labels = [e.label for e in at.expander]
    assert "📐 Mathematische Formulierung" in labels and "⚠️ Annahmen, Grenzen und bekannte Probleme" in labels
    assert any(label.startswith("So funktioniert die Draft-Lotterie") for label in labels)
