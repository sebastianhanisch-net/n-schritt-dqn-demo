"""DQN mit n-Schritt-Ziel in beiden Welten. Alle Funktionen rechnen mehrere Läufe gleichzeitig (Stapel-Achse 0).

Die eine Änderung gegenüber DQN: Das Lernziel summiert die nächsten n Belohnungen aus dem Speicher und setzt erst danach den Schätzwert an,
ohne Korrektur dafür, dass die gespeicherten Schritte mit Zufallsanteil gewählt wurden."""

import numpy as np

import nsd_constants as C
import nsd_welt as W
import rb_netz as netze
import rb_rng as rng


def n_ziel(belohnung, folge, echt_ende, versuch_ende, j, n, neuest, gamma, sturz=None):
    """Bausteine des n-Schritt-Ziels für die gezogenen Plätze j (Läufe, Stapel) aus Ringspeichern (Läufe, Plätze):
    Belohnungssumme, Folgezustand und Faktor vor dessen Schätzwert.

    Die Summe endet nach n Schritten, am Ende eines Versuchs und am neuesten Eintrag `neuest`. Nach einem echten Ende (Ziel) gibt es keinen
    Folgewert. Mit `sturz` endet sie außerdem vor jedem späteren Sturz (Gegenprobe; der gezogene Übergang selbst bleibt)."""
    plaetze = belohnung.shape[1]
    z = np.arange(belohnung.shape[0])[:, None]
    letzt = j.copy()
    weiter = np.ones(j.shape, dtype=bool)
    summe = belohnung[z, j].copy()
    rabatt = np.full(j.shape, gamma)
    for k in range(1, n):
        weiter = weiter & (versuch_ende[z, letzt] == 0) & (letzt != neuest)
        if sturz is not None:
            weiter = weiter & (sturz[z, (letzt + 1) % plaetze] == 0)
        letzt = np.where(weiter, (letzt + 1) % plaetze, letzt)
        summe = summe + np.where(weiter, belohnung[z, letzt] * gamma ** k, 0.0)
        rabatt = np.where(weiter, rabatt * gamma, rabatt)
    return summe, folge[z, letzt], rabatt * (1.0 - echt_ende[z, letzt])


def _lerne(online, ziel, adam, x_alt, aktion, summe, folge_x, faktor, lr):
    """Ein Lernschritt: Huber-Verlust zwischen Q(alt, Aktion) und Summe + Faktor * größter Wert des Zielnetzes."""
    soll = summe + faktor * ziel.vor(folge_x)[0].max(axis=2)
    q, c = online.vor(x_alt)
    aj = aktion[:, :, None]
    delta = np.take_along_axis(q, aj, axis=2)[:, :, 0] - soll
    dQ = np.zeros_like(q)
    np.put_along_axis(dQ, aj, (np.clip(delta, -1.0, 1.0) / delta.shape[1])[:, :, None], axis=2)
    adam.schritt(online.p, online.rueck(c, dQ), lr)


def epsilon(t: int, schritte: int) -> float:
    """Anteil zufälliger Aktionen im Schritt t: linear von 1 auf 0,05 über die ersten 30 % der Schritte."""
    return max(C.EPS_ENDE, 1.0 - (1.0 - C.EPS_ENDE) * t / (C.EPS_ANTEIL * schritte))


def kette(L: int, laeufe, n: int, schritte: int = C.KETTE["schritte"], zeitpunkte=()):
    """Trainiert im Regalgang. Rückgabe: `bis_geloest` (erster Schritt, an dem in jedem Feld die richtige Aktion klar vorn liegt; `schritte`,
    wenn nie) und, falls `zeitpunkte` angegeben sind, `werte` (Läufe, Zeitpunkte, Felder): größter geschätzter Wert je Feld."""
    e = C.KETTE
    laeufe = np.asarray(laeufe, dtype=np.int64)
    S = len(laeufe)
    zeilen = np.arange(S)[:, None]
    richtig = W.vorwaerts(L, laeufe)
    X = np.eye(L)
    alle = np.broadcast_to(X, (S, L, L))
    grund = C.GRUNDWERT_KETTE
    online = netze.Netz(S, L, 2, e["H"], grund, laeufe)
    ziel = online.kopie()
    adam = netze.Adam(online.p)
    bs = np.zeros((S, schritte), dtype=np.int64)
    ba = np.zeros((S, schritte), dtype=np.int64)
    br = np.zeros((S, schritte))
    bn = np.zeros((S, schritte), dtype=np.int64)
    bd = np.zeros((S, schritte))
    s = np.zeros(S, dtype=np.int64)
    geloest = np.full(S, -1, dtype=np.int64)
    werte = []
    for t in range(schritte):
        q = online.vor(X[s][:, None, :])[0][:, 0, :]
        muenze = rng.uniform(grund, rng.STROM_TIEBREAK, laeufe, t) < 0.5
        gleich = np.abs(q[:, 0] - q[:, 1]) <= 1e-12
        a = np.where(gleich, muenze.astype(np.int64), (q[:, 1] > q[:, 0]).astype(np.int64))
        zufall = rng.uniform(grund, rng.STROM_ERKUNDEN, laeufe, t) < epsilon(t, e["schritte"])
        a = np.where(zufall, (rng.uniform(grund, rng.STROM_ZUFALLSAKTION, laeufe, t) < 0.5).astype(np.int64), a)
        sn, ankunft = W.kettenschritt(s, a, richtig, L)
        bs[:, t], ba[:, t], br[:, t], bn[:, t], bd[:, t] = s, a, ankunft.astype(float), sn, ankunft
        s = sn
        if t >= e["lern_start"] and t % e["lern_alle"] == 0:
            u = rng.uniform(grund, rng.STROM_STICHPROBE, laeufe[:, None], (t * 64 + np.arange(e["batch"]))[None, :])
            j = (u * (t + 1)).astype(np.int64)
            summe, folge, faktor = n_ziel(br, bn, bd, bd, j, n, t, e["gamma"])     # ein Versuch endet nur am Ziel
            _lerne(online, ziel, adam, X[bs[zeilen, j]], ba[zeilen, j], summe, X[folge], faktor, e["lr"])
        if t % e["ziel_alle"] == 0:
            ziel.uebernimm(online)
        if (t + 1) % e["pruefe_alle"] == 0:
            Q = online.vor(alle)[0]
            stimmt = ((Q.argmax(axis=2) == richtig) & (np.abs(Q[:, :, 0] - Q[:, :, 1]) > 1e-12)).all(axis=1)
            geloest = np.where((geloest < 0) & stimmt, t + 1, geloest)
            if (geloest >= 0).all() and not zeitpunkte:
                break
        if t + 1 in zeitpunkte:
            werte.append(online.vor(alle)[0].max(axis=2))
    aus = {"bis_geloest": np.where(geloest < 0, schritte, geloest)}
    if zeitpunkte:
        aus["werte"] = np.stack(werte, axis=1)
    return aus


def raster(laeufe, n: int, schnitt_vor_sturz: bool = False, schritte: int = C.RASTER["schritte"]):
    """Trainiert im Klippenraster. Rückgabe: `politik` (Läufe, Felder), die am Ende gierige Aktion je Feld."""
    e = C.RASTER
    w = W.Raster()
    laeufe = np.asarray(laeufe, dtype=np.int64)
    S = len(laeufe)
    zeilen = np.arange(S)[:, None]
    grund = C.GRUNDWERT_RASTER
    online = netze.Netz(S, w.X.shape[1], w.A, e["H"], grund, laeufe)
    ziel = online.kopie()
    adam = netze.Adam(online.p)
    cap = min(e["kapazitaet"], schritte)
    bs = np.zeros((S, cap), dtype=np.int64)
    ba = np.zeros((S, cap), dtype=np.int64)
    br = np.zeros((S, cap))
    bn = np.zeros((S, cap), dtype=np.int64)
    bd = np.zeros((S, cap))
    bc = np.zeros((S, cap))
    bf = np.zeros((S, cap))
    s = np.full(S, w.start, dtype=np.int64)
    dauer = np.zeros(S, dtype=np.int64)
    belegt = 0
    for t in range(schritte):
        q = online.vor(w.X[s][:, None, :])[0][:, 0, :]
        gleich = q >= q.max(axis=1, keepdims=True) - 1e-12
        u_tie = rng.uniform(grund, rng.STROM_TIEBREAK, laeufe[:, None], (t * 64 + np.arange(w.A))[None, :])
        a = np.argmax(np.where(gleich, u_tie, -1.0), axis=1)
        zufall = rng.uniform(grund, rng.STROM_ERKUNDEN, laeufe, t) < epsilon(t, e["schritte"])
        a = np.where(zufall, (rng.uniform(grund, rng.STROM_ZUFALLSAKTION, laeufe, t) * w.A).astype(np.int64), a)
        sn, r, fertig = w.folge[s, a], w.lohn[s, a], w.ende[s, a]
        i = t % cap
        bs[:, i], ba[:, i], br[:, i], bn[:, i], bd[:, i], bf[:, i] = s, a, r, sn, fertig, r <= -1.0
        belegt = min(belegt + 1, cap)
        dauer += 1
        neu = fertig | (dauer >= e["max_versuch"])
        bc[:, i] = neu
        s = np.where(neu, w.start, sn)
        dauer = np.where(neu, 0, dauer)
        if t >= e["lern_start"] and t % e["lern_alle"] == 0:
            u = rng.uniform(grund, rng.STROM_STICHPROBE, laeufe[:, None], (t * 64 + np.arange(e["batch"]))[None, :])
            j = (u * belegt).astype(np.int64)
            summe, folge, faktor = n_ziel(br, bn, bd, bc, j, n, i, w.gamma, bf if schnitt_vor_sturz else None)
            _lerne(online, ziel, adam, w.X[bs[zeilen, j]], ba[zeilen, j], summe, w.X[folge], faktor, e["lr"])
        if t % e["ziel_alle"] == 0:
            ziel.uebernimm(online)
    Q = online.vor(np.broadcast_to(w.X, (S,) + w.X.shape))[0]
    return {"politik": Q.argmax(axis=2)}
