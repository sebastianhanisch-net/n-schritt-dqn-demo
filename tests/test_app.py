"""Rauchtest mit Streamlits AppTest: jede Länge mit jeder Vorausschau, jeder Knopf, der Live-Lauf (mit Ersatzrechnung)."""

import os
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import nsd_constants as C
import nsd_kern as K

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _app(**parameter) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for name, wert in parameter.items():
        at.query_params[name] = str(wert)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


@pytest.mark.parametrize("L", C.LAENGEN)
@pytest.mark.parametrize("n", C.VORAUSSCHAU)
def test_jede_einstellung(L, n):
    at = _app(laenge=L, n=n)
    assert [m.label for m in at.metric] == ["Gelöst mit 1 Schritt Vorausschau", f"Gelöst mit {n} Schritten Vorausschau"]
    assert len(at.success) == 1 and f"bei {L} Feldern" in at.success[0].value
    assert "Umweg" in at.warning[0].value


def test_pflichtteile_der_seite():
    at = _app()
    assert at.title[0].value == "🔭 Wie weit vorausschauen?"
    assert [e.label for e in at.expander] == ["So funktioniert die Vorausschau", "📐 Mathematische Formulierung"]
    assert at.get("download_button") and at.select_slider(key="zeitpunkt").value == C.DEFAULT_ZEITPUNKT


@pytest.mark.parametrize("zeitpunkt", [C.ZEITPUNKTE[0], C.ZEITPUNKTE[-1]])
def test_schieberegler_an_beiden_enden(zeitpunkt):
    at = _app()
    at.select_slider(key="zeitpunkt").set_value(zeitpunkt).run()
    assert not at.exception


def test_jeder_button_ohne_fehler():
    namen = [b.label for b in _app().button]
    assert set(C.PRESETS) <= set(namen)
    for index in range(len(namen)):
        at = _app()
        at.button[index].click().run()
        assert not at.exception, namen[index]


def test_anderer_zufalls_seed_rechnet_erst_auf_knopfdruck(monkeypatch):
    aufrufe = []

    def ersatz(L, laeufe, n, schritte=C.KETTE["schritte"], zeitpunkte=()):
        aufrufe.append((L, tuple(laeufe), n))
        return {"bis_geloest": np.array([100 * n]), "werte": np.zeros((1, len(zeitpunkte), L))}

    monkeypatch.setattr(K, "kette", ersatz)
    at = _app(seed=912)
    assert not at.metric and not aufrufe and any("noch nichts gerechnet" in i.value for i in at.info)
    at.button(key="rechnen").click().run()
    assert not at.exception and aufrufe == [(30, (912,), 1), (30, (912,), 5)]
    assert [m.value for m in at.metric] == ["100", "500"]
