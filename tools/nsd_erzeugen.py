"""Rechnet alle vorab gerechneten Zahlen der App und schreibt nsd_daten.json.

Aufruf aus dem Demo-Ordner: python tools/nsd_erzeugen.py [Prozesse]  (Dauer je nach Rechner einige Minuten)."""

import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import nsd_constants as C  # noqa: E402
import nsd_kern as K  # noqa: E402

ZIEL = WURZEL / "nsd_daten.json"


def _auftrag(auftrag):
    art, schluessel, args = auftrag
    t = time.time()
    if art == "kette":
        L, n, laeufe = args
        aus = K.kette(L, laeufe, n)["bis_geloest"].tolist()
    elif art == "verlauf":
        L, n = args
        r = K.kette(L, [C.DEFAULT_SEED], n, zeitpunkte=C.ZEITPUNKTE)
        aus = {"bis_geloest": int(r["bis_geloest"][0]), "werte": [[round(float(v), 4) for v in zeile] for zeile in r["werte"][0]]}
    else:
        variante, laeufe = args
        n, schnitt = {"n1": (1, False), "n5": (C.RASTER_N, False), "n5schnitt": (C.RASTER_N, True)}[variante]
        aus = K.raster(laeufe, n, schnitt)["politik"].tolist()
    return art, schluessel, args, aus, time.time() - t


def auftraege():
    teile = [list(C.LAEUFE[i:i + 10]) for i in range(0, len(C.LAEUFE), 10)]
    haelften = [list(C.LAEUFE[:25]), list(C.LAEUFE[25:])]
    aus = []
    for L in C.LAENGEN:
        for n in (1,) + C.VORAUSSCHAU:
            aus += [("kette", "L%d_n%d" % (L, n), (L, n, t)) for t in teile]
            aus.append(("verlauf", "L%d_n%d" % (L, n), (L, n)))
    for variante in C.RASTER_VARIANTEN:
        aus += [("raster", variante, (variante, h)) for h in haelften]
    return aus


def main(prozesse: int):
    alle = auftraege()
    ergebnisse = []
    t = time.time()
    with mp.Pool(prozesse) as pool:
        for nr, erg in enumerate(pool.imap_unordered(_auftrag, alle), 1):
            ergebnisse.append(erg)
            print("%3d/%d %-8s %-10s %6.1f s (gesamt %.0f s)" % (nr, len(alle), erg[0], erg[1], erg[4], time.time() - t), flush=True)

    daten = {"kette": {}, "verlauf": {}, "raster": {}}
    ergebnisse.sort(key=lambda e: (e[0], e[1], str(e[2])))
    for art, schluessel, args, aus, _ in ergebnisse:
        if art == "verlauf":
            daten["verlauf"][schluessel] = aus
        else:
            daten[art].setdefault(schluessel, []).append((args[-1][0], aus))
    for art in ("kette", "raster"):
        for schluessel, stuecke in daten[art].items():
            daten[art][schluessel] = [wert for _, werte in sorted(stuecke, key=lambda s: s[0]) for wert in werte]
    ZIEL.write_text(json.dumps(daten, separators=(",", ":")), encoding="utf-8")
    print("geschrieben:", ZIEL, "(%d KB)" % (ZIEL.stat().st_size // 1024))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else max(1, (os.cpu_count() or 2) // 2))
