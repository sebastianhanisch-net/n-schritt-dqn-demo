"""Presets und Permalink: vollständig, gültige Werte, und jedes Preset zeigt, was sein Hilfetext verspricht."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import nsd_constants as C
import nsd_evaluation as E
import nsd_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_jedes_preset_hat_hilfe_und_gueltige_werte():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert preset["laenge"] in C.LAENGEN and preset["n"] in C.VORAUSSCHAU and 1 <= preset["seed"] <= C.SEED_MAX
        assert C.PRESET_HELP[name]


def test_erstes_preset_ist_die_standardeinstellung():
    erstes = next(iter(C.PRESETS.values()))
    assert {P.PRESET_KEYS[k]: w for k, w in erstes.items()} == {k: s.default for k, s in P.SETTING_SPECS.items()}


def test_langer_gang_zeigt_was_er_verspricht(daten):
    assert E.tabelle_wert(daten, 40, 1)[1] > 0 and E.tabelle_wert(daten, 40, 5)[1] == 0


@pytest.mark.parametrize("parameter, laenge, n, seed", [
    ({"laenge": "40", "n": "10", "seed": "7"}, 40, 10, 7),
    ({"laenge": "35", "n": "1", "seed": "5000"}, 30, 5, C.SEED_MAX),
    ({"laenge": "x", "seed": "0"}, 30, 5, 1),
    ({}, 30, 5, 1),
])
def test_permalink(parameter, laenge, n, seed):
    at = AppTest.from_file(APP, default_timeout=300)
    for name, wert in parameter.items():
        at.query_params[name] = wert
    at.run()
    assert not at.exception
    assert at.sidebar.radio(key="laenge_wahl").value == laenge
    assert at.sidebar.radio(key="n_wahl").value == n
    assert at.sidebar.number_input(key="seed_input").value == seed
