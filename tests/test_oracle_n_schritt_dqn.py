"""Orakel: andere Rechenwege für die Teile, auf denen die Aussagen stehen.

1. n-Schritt-Ziele gegen eine einfache Schleife über Zufallsspeicher mit Umlauf des Rings.
2. Wahre Kettenwerte (geschlossene Formel) gegen Value Iteration.
3. Kürzester Weg im Raster (9 Schritte) gegen Breitensuche über die Übergänge."""

from collections import deque

import numpy as np
import pytest

import nsd_constants as C
import nsd_kern as K
import nsd_welt as W
import rb_rng as rng


def _schleife(belohnung, folge, echt, versuch, sturz, start, n, neuest, gamma):
    cap = len(belohnung)
    p, summe, m = start, 0.0, 0
    while True:
        summe += gamma ** m * belohnung[p]
        m += 1
        if m == n or versuch[p] or p == neuest or (sturz is not None and sturz[(p + 1) % cap]):
            break
        p = (p + 1) % cap
    return summe, folge[p], gamma ** m * (1 - echt[p])


@pytest.mark.parametrize("mit_sturz", [False, True])
@pytest.mark.parametrize("n", [1, 3, 5, 10])
def test_n_schritt_ziele_gegen_eine_schleife(n, mit_sturz):
    cap, S, B = 23, 3, 60
    u = lambda strom, form: rng.uniform(11, strom, n, np.arange(int(np.prod(form)))).reshape(form)
    belohnung = u(1, (S, cap))
    folge = (u(2, (S, cap)) * 9).astype(int)
    echt = (u(3, (S, cap)) < 0.1).astype(float)
    versuch = np.maximum(echt, (u(4, (S, cap)) < 0.1).astype(float))
    sturz = (u(5, (S, cap)) < 0.2).astype(float) if mit_sturz else None
    j = (u(6, (S, B)) * cap).astype(int)
    for neuest in (0, 7, cap - 1):
        summe, folge_s, faktor = K.n_ziel(belohnung, folge, echt, versuch, j, n, neuest, 0.9, sturz)
        for i in range(S):
            for b in range(B):
                erwartet = _schleife(belohnung[i], folge[i], echt[i], versuch[i], None if sturz is None else sturz[i], j[i, b], n, neuest, 0.9)
                assert (summe[i, b], folge_s[i, b], faktor[i, b]) == pytest.approx(erwartet), (n, neuest, i, b)


@pytest.mark.parametrize("L", C.LAENGEN)
def test_wahre_kettenwerte_gegen_value_iteration(L):
    richtig = W.vorwaerts(L, [3])
    V = np.zeros(L)
    for _ in range(2000):
        Q = np.zeros((L, 2))
        for a in range(2):
            folge, ankunft = W.kettenschritt(np.arange(L), np.full(L, a), np.broadcast_to(richtig, (L, L)), L)
            Q[:, a] = ankunft + C.KETTE["gamma"] * V[folge] * ~ankunft
        V = Q.max(axis=1)
    assert V == pytest.approx(W.wahre_werte(L), abs=1e-9)


def test_kuerzester_weg_gegen_breitensuche():
    w = W.Raster()
    abstand, offen = {w.start: 0}, deque([w.start])
    while offen:
        s = offen.popleft()
        for a in range(w.A):
            t = int(w.folge[s, a])
            if t not in abstand:
                abstand[t] = abstand[s] + 1
                offen.append(t)
    assert abstand[w.ziel] == C.KUERZESTER_WEG
