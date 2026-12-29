"""Enden der Regler und Sonderfälle."""

import numpy as np
import pytest

import nsd_constants as C
import nsd_evaluation as E
import nsd_kern as K
import nsd_visualization as V
from nsd_pdf_export import build_pdf


@pytest.mark.parametrize("L", [2, 40])
def test_kuerzester_und_laengster_gang_rechnen(L):
    r = K.kette(L, [C.SEED_MAX], 10, schritte=600, zeitpunkte=(600,))
    assert r["werte"].shape == (1, 1, L) and 0 < r["bis_geloest"][0] <= 600


def test_nie_geloest_zaehlt_mit_der_vollen_schrittzahl():
    assert K.kette(40, [1], 1, schritte=300)["bis_geloest"][0] == 300


@pytest.mark.parametrize("L", C.LAENGEN)
@pytest.mark.parametrize("n", C.VORAUSSCHAU)
def test_pdf_fuer_jede_einstellung(daten, L, n):
    pdf = build_pdf(daten, L, n)
    assert pdf[:5] == b"%PDF-" and len(pdf) > 1000


def test_raster_bild_ohne_ziel():
    fig = V.build_raster({"a": [], "b": [24, 16]})
    assert any(a.text == "Ziel wird nicht erreicht" for a in fig.layout.annotations)


def test_alle_achsen_fest(daten):
    verlaeufe = {1: daten["verlauf"]["L20_n1"]["werte"], 3: daten["verlauf"]["L20_n3"]["werte"]}
    for fig in (V.build_gang(20), V.build_werte(verlaeufe, C.ZEITPUNKTE[0], np.ones(20), 3), V.build_raster({"a": []})):
        assert all(a.fixedrange for a in list(fig.select_xaxes()) + list(fig.select_yaxes()))
