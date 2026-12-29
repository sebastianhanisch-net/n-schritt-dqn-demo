"""Verdikt und Kennzahlen an von Hand gesetzten Werten."""

import pytest

import nsd_constants as C
import nsd_evaluation as E


def _daten(eins, fuenf):
    return {"kette": {"L30_n1": eins, "L30_n5": fuenf}}


def test_vorzeichentest_von_hand():
    assert E.vorzeichentest(0, 0) == 1.0
    assert E.vorzeichentest(5, 0) == pytest.approx(2 / 32)
    assert E.vorzeichentest(8, 2) == pytest.approx(2 * (1 + 10 + 45) / 1024)


def test_schneller():
    art, text = E.verdikt(_daten([9000] * 40 + [30000] * 10, [3000] * 50), 30, 5)
    assert art == "success"
    for teil in ("3,0-mal schneller", "3.000", "9.000", "in 50 Läufen schneller und in 0 langsamer", "10 der 50 Läufe nicht fertig", "30.000"):
        assert teil in text, teil


def test_langsamer():
    art, text = E.verdikt(_daten([3000] * 50, [9000] * 50), 30, 5)
    assert art == "warning" and "langsamer" in text and "nicht fertig" not in text


def test_kein_unterschied():
    art, text = E.verdikt(_daten([3000, 4000] * 25, [4000, 3000] * 25), 30, 5)
    assert art == "info" and "Kein klarer Unterschied" in text


def test_tabelle_und_formate():
    d = _daten([100, 200, C.KETTE["schritte"]], [1, 2, 3])
    assert E.tabelle_wert(d, 30, 1) == (200, 1)
    assert E.tausender(16875) == "16.875" and E.komma(2.5) == "2,5"
    assert E.lauf_text(30000) == "nicht in 30.000" and E.lauf_text(1500) == "1.500"


def test_differenz_nur_wenn_beide_laeufe_loesen():
    assert E.differenz_text(9000, 3000) == "-6.000 Schritte"
    assert E.differenz_text(C.KETTE["schritte"], 4750) is None
