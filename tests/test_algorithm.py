"""Bausteine einzeln: Zufall, n-Schritt-Ziel von Hand, Gradient, Welten, kurze Läufe."""

import numpy as np
import pytest

import nsd_constants as C
import nsd_kern as K
import nsd_welt as W
import rb_netz as netze
import rb_rng as rng


def test_zufall_haengt_nur_von_lauf_und_zaehler_ab():
    allein = rng.uniform(1, rng.STROM_INIT, 7, np.arange(5))
    im_stapel = rng.uniform(1, rng.STROM_INIT, np.array([3, 7])[:, None], np.arange(5)[None, :])
    assert np.array_equal(allein, im_stapel[1]) and not np.array_equal(im_stapel[0], im_stapel[1])
    assert ((allein >= 0) & (allein < 1)).all()


def _speicher():
    """Ein Lauf, vier Plätze: die Belohnung 1 liegt auf dem vierten Übergang, der den Versuch beendet (Beispiel der App)."""
    belohnung = np.array([[0.0, 0.0, 0.0, 1.0]])
    folge = np.array([[1, 2, 3, 0]])
    ende = np.array([[0.0, 0.0, 0.0, 1.0]])
    return belohnung, folge, ende


@pytest.mark.parametrize("n, summen, faktoren", [
    (1, [0.0, 0.0, 0.0, 1.0], [0.9, 0.9, 0.9, 0.0]),
    (3, [0.0, 0.81, 0.9, 1.0], [0.9 ** 3, 0.0, 0.0, 0.0]),
])
def test_n_schritt_ziel_von_hand(n, summen, faktoren):
    belohnung, folge, ende = _speicher()
    j = np.array([[0, 1, 2, 3]])
    summe, _, faktor = K.n_ziel(belohnung, folge, ende, ende, j, n, 3, 0.9)
    assert summe[0] == pytest.approx(summen) and faktor[0] == pytest.approx(faktoren)


def test_n_schritt_ziel_endet_am_neuesten_eintrag():
    belohnung, folge, ende = _speicher()
    summe, folge_s, faktor = K.n_ziel(belohnung, folge, ende * 0, ende * 0, np.array([[0]]), 3, 1, 0.9)
    assert folge_s[0, 0] == 2 and faktor[0, 0] == pytest.approx(0.81) and summe[0, 0] == 0.0


def test_n_schritt_ziel_mit_schnitt_vor_sturz():
    belohnung = np.array([[0.0, -1.0, 0.0]])
    folge = np.array([[5, 7, 9]])
    null = np.zeros((1, 3))
    sturz = np.array([[0.0, 1.0, 0.0]])
    j = np.array([[0, 1]])
    summe, folge_s, _ = K.n_ziel(belohnung, folge, null, null, j, 3, 2, 0.9, sturz)
    assert summe[0, 0] == 0.0 and folge_s[0, 0] == 5            # der spätere Sturz bleibt draußen
    assert summe[0, 1] == -1.0 and folge_s[0, 1] == 9           # der gezogene Sturz selbst zählt
    ohne, _, _ = K.n_ziel(belohnung, folge, null, null, j, 3, 2, 0.9)
    assert ohne[0, 0] == pytest.approx(-0.9)


@pytest.mark.parametrize("dueling", [False, True])
def test_gradient_gegen_numerische_ableitung(dueling):
    netz = netze.Netz(1, 3, 4, 6, 5, [0], dueling=dueling)
    x = rng.uniform(5, 9, 0, np.arange(6)).reshape(1, 2, 3)
    gewicht = rng.uniform(5, 9, 1, np.arange(8)).reshape(1, 2, 4) - 0.5

    def verlust():
        return float((netz.vor(x)[0] * gewicht).sum())

    q, c = netz.vor(x)
    g = netz.rueck(c, gewicht)
    h = 1e-6
    for name, wert in netz.p.items():
        for stelle in ((0, 0, 0), tuple(np.array(wert.shape) - 1)):
            alt = wert[stelle]
            wert[stelle] = alt + h
            oben = verlust()
            wert[stelle] = alt - h
            unten = verlust()
            wert[stelle] = alt
            assert g[name][stelle] == pytest.approx((oben - unten) / (2 * h), abs=1e-5), (name, stelle)


def test_adam_erster_schritt_hat_die_groesse_der_lernrate():
    p = {"w": np.zeros((1, 1, 1))}
    netze.Adam(p).schritt(p, {"w": np.full((1, 1, 1), 3.0)}, 0.1)
    assert p["w"][0, 0, 0] == pytest.approx(-0.1, rel=1e-6)


def test_kette_richtung_je_lauf_und_folgefeld():
    richtig = W.vorwaerts(6, np.arange(20))
    assert set(np.unique(richtig)) == {0, 1} and len({tuple(z) for z in richtig}) > 1
    s = np.array([0, 2, 5])
    vor = richtig[:3][np.arange(3), s]
    folge, ankunft = W.kettenschritt(s, vor, richtig[:3], 6)
    assert folge.tolist() == [1, 3, 0] and ankunft.tolist() == [False, False, True]
    folge, ankunft = W.kettenschritt(s, 1 - vor, richtig[:3], 6)
    assert folge.tolist() == [0, 1, 4] and not ankunft.any()


def test_wahre_werte():
    assert W.wahre_werte(3, 0.9) == pytest.approx([0.81, 0.9, 1.0])


def test_raster_aufbau_und_weg():
    w = W.Raster()
    assert w.n == 32 and w.start == 24 and w.ziel == 31 and w.klippe == [25, 26, 27, 28, 29, 30]
    assert w.folge[w.start, 2] == w.start and w.lohn[w.start, 2] == -1.0       # nach rechts in die Klippe
    oben_entlang = np.full(w.n, 2)                                              # überall nach rechts
    oben_entlang[w.start] = 0                                                   # vom Start hoch
    oben_entlang[2 * 8 + 7] = 1                                                 # über dem Ziel runter
    assert len(w.weg(oben_entlang)) - 1 == C.KUERZESTER_WEG == 9
    assert w.weg(np.zeros(w.n, dtype=int)) == []                                # immer hoch: nie am Ziel


def test_epsilon_faellt_ueber_dreissig_prozent():
    assert K.epsilon(0, 30000) == 1.0 and K.epsilon(9000, 30000) == pytest.approx(0.05) and K.epsilon(29999, 30000) == 0.05


def test_kurzer_gang_wird_geloest_und_ist_wiederholbar():
    a = K.kette(5, [1, 2], 3, schritte=4000, zeitpunkte=(1000, 4000))
    b = K.kette(5, [1, 2], 3, schritte=4000, zeitpunkte=(1000, 4000))
    assert np.array_equal(a["bis_geloest"], b["bis_geloest"]) and np.array_equal(a["werte"], b["werte"])
    assert (a["bis_geloest"] < 4000).all() and a["werte"].shape == (2, 2, 5)


def test_ein_lauf_rechnet_allein_wie_im_stapel():
    allein = K.kette(5, [2], 1, schritte=1500, zeitpunkte=(1500,))["werte"][0]
    stapel = K.kette(5, [1, 2], 1, schritte=1500, zeitpunkte=(1500,))["werte"][1]
    assert allein == pytest.approx(stapel, abs=1e-9)


def test_vorausschau_und_schnitt_aendern_den_rasterlauf():
    eins = K.raster([50], 1, schritte=1200)["politik"]
    fuenf = K.raster([50], 5, schritte=1200)["politik"]
    schnitt = K.raster([50], 5, True, schritte=1200)["politik"]
    assert eins.shape == (1, 32) and not np.array_equal(eins, fuenf) and not np.array_equal(fuenf, schnitt)
