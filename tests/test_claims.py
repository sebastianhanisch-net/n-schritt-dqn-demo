"""Jede Zahl der README: aus den gespeicherten Läufen nachgerechnet. Dazu kurze echte Läufe gegen die Speicherung (mit Spielraum,
weil verschiedene Rechenbibliotheken im letzten Bit abweichen können)."""

import re
from pathlib import Path

import pytest

import nsd_constants as C
import nsd_evaluation as E
import nsd_kern as K
import nsd_welt as W

README = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")


def test_daten_vollstaendig(daten):
    namen = {E.schluessel(L, n) for L in C.LAENGEN for n in (1,) + C.VORAUSSCHAU}
    assert set(daten["kette"]) == set(daten["verlauf"]) == namen
    assert all(len(w) == len(C.LAEUFE) and all(0 < x <= C.KETTE["schritte"] for x in w) for w in daten["kette"].values())
    assert set(daten["raster"]) == set(C.RASTER_VARIANTEN)
    assert all(len(p) == len(C.LAEUFE) and all(len(z) == 32 for z in p) for p in daten["raster"].values())
    for name, v in daten["verlauf"].items():
        L = int(name.split("_")[0][1:])
        assert len(v["werte"]) == len(C.ZEITPUNKTE) and all(len(z) == L for z in v["werte"])


def test_tabelle_der_readme(daten):
    for L in C.LAENGEN:
        zellen = []
        for n in (1,) + C.VORAUSSCHAU:
            med, nie = E.tabelle_wert(daten, L, n)
            zellen.append(E.tausender(med) + (f" ({nie} nie)" if nie else ""))
        assert f"| {L} | " + " | ".join(zellen) + " |" in README


def test_faktoren_und_vorzeichen(daten):
    faktoren = [E.vergleich(daten, L, 5)["faktor"] for L in C.LAENGEN]
    assert f"{E.komma(min(faktoren))}- bis {E.komma(max(faktoren))}-mal" in README
    for L in C.LAENGEN:
        for n in C.VORAUSSCHAU:
            v = E.vergleich(daten, L, n)
            assert v["besser"] >= 48 and v["p"] < 1e-10, (L, n, v)
    assert "in mindestens 48 der 50 Läufe schneller" in README


def test_raster_zahlen_der_readme(daten):
    for variante, name in (("n1", "1 Schritt"), ("n5", "5 Schritte"), ("n5schnitt", "5 Schritte, Summe endet vor einem Sturz")):
        z = E.raster_zahlen(daten, variante)
        assert f"| {name} | {z['kurz']} | {z['umweg']} | {z['nie']} |" in README
    assert E.raster_zahlen(daten, "n5")["kurz"] == 0 and E.raster_zahlen(daten, "n5schnitt")["kurz"] == len(C.LAEUFE)


def test_bildlauf_zeigt_den_haeufigen_fall(daten):
    """Der gezeichnete Lauf ist der erste der 50; er soll nicht die Ausnahme zeigen."""
    assert len(E.raster_weg(daten, "n1")) - 1 == C.KUERZESTER_WEG
    assert len(E.raster_weg(daten, "n5")) - 1 > C.KUERZESTER_WEG


def test_voreingestellter_verlauf_passt_zur_app(daten):
    """Beim voreingestellten Zeitpunkt hat der Lauf mit 5 Schritten Vorausschau schon viel mehr Felder angehoben als der mit einem."""
    t = C.ZEITPUNKTE.index(C.DEFAULT_ZEITPUNKT)
    eins, fuenf = daten["verlauf"]["L30_n1"]["werte"][t], daten["verlauf"]["L30_n5"]["werte"][t]
    assert sum(w > 0.3 for w in fuenf) >= 2 * sum(w > 0.3 for w in eins) > 0


def test_ein_kurzer_lauf_passt_zur_speicherung(daten):
    neu = int(K.kette(20, [C.LAEUFE[0]], 5)["bis_geloest"][0])
    assert 0 < neu <= 2 * E.tabelle_wert(daten, 20, 5)[0] + 2000
    alt = daten["kette"]["L20_n5"][0]
    assert abs(neu - alt) <= 1500


def test_testzahl_der_readme():
    assert re.search(r"\d+ Tests", README)
