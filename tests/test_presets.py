"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; Permalink (Begrenzen, Einrasten); Aussagen der Preset-Hilfen."""

import pytest

import dra_algorithm as A
import dra_constants as C
import dra_evaluation as ev
import dra_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for preset in C.PRESETS.values():
        assert C.RHO_MIN <= preset["rho"] <= C.RHO_MAX and C.K_MIN <= preset["k"] <= C.K_MAX and preset["form"] in C.VALUE_FORM_LABELS
        assert C.GAMES_MIN <= preset["games"] <= C.GAMES_MAX and C.SIGMA_MIN <= preset["sigma"] <= C.SIGMA_MAX and 0 <= preset["seed"] <= C.SEED_MAX


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**next(iter(C.PRESETS.values()))) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_preset_names_and_helps_state_the_values_they_apply():
    """Hilfetexte nennen Werte (ρ, K, Spiele); sie stimmen mit dem Preset überein (DEMO-PLAYBOOK §11 Punkt 5: vertauschte Beschriftungen)."""
    assert C.PRESETS["Gleichverteilte Lotterie (ρ = 1)"]["rho"] == 1.0
    assert C.PRESETS["Mäßig begünstigt (ρ = 0,8)"]["rho"] == 0.8 and C.PRESETS["Stark begünstigt (ρ = 0,6)"]["rho"] == 0.6
    assert C.PRESETS["Fast nach Rang (ρ = 0,05)"]["rho"] == 0.05
    assert C.PRESETS["Kleine Lotterie (6 Mannschaften)"]["k"] == 6 and C.PRESETS["Kurze Saison (20 Spiele)"]["games"] == 20
    assert C.PRESETS["Pickwert 1/Pick"]["form"] == "inverse"


def test_the_help_of_the_strongly_favoured_preset_states_the_measured_first_pick_chance():
    assert 100 * A.top_pick_probability(A.weights_geometric(14, 0.6)) == pytest.approx(40.0, abs=0.05)
    assert "40,0 %" in C.PRESET_HELP["Stark begünstigt (ρ = 0,6)"]


def test_snapping_to_the_slider_grid():
    spec = P.SETTING_SPECS["rho_slider"]
    assert P.snap(0.83, spec) == 0.85 and P.snap(0.02, spec) == 0.05 and P.snap(5.0, spec) == 1.0
    assert P.snap(0.62, spec) == 0.6
    sigma = P.SETTING_SPECS["sigma_slider"]
    assert P.snap(110, sigma) == 100 and P.snap(113, sigma) == 125 and isinstance(P.snap(110, sigma), int)


def test_every_default_lies_on_its_slider_grid():
    for key, spec in P.SETTING_SPECS.items():
        if spec.step is not None:
            assert P.snap(spec.default, spec) == spec.default, key
