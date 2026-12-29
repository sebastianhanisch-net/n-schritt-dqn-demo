"""Kennzahlen, Verdikt und Zahlenformate. Alle Tabellenwerte kommen aus nsd_daten.json (tools/nsd_erzeugen.py)."""

import json
from functools import lru_cache
from math import comb
from pathlib import Path
from statistics import median

import nsd_constants as C
import nsd_welt as W

DATEN = Path(__file__).resolve().parent / "nsd_daten.json"


@lru_cache(maxsize=1)
def lade_daten() -> dict:
    return json.loads(DATEN.read_text(encoding="utf-8"))


def schluessel(L: int, n: int) -> str:
    return "L%d_n%d" % (L, n)


def vorzeichentest(besser: int, schlechter: int) -> float:
    """Zweiseitiger Vorzeichentest für gepaarte Läufe; Gleichstände zählen nicht."""
    m = besser + schlechter
    if m == 0:
        return 1.0
    k = min(besser, schlechter)
    return min(1.0, 2 * sum(comb(m, i) for i in range(k + 1)) / 2 ** m)


def tabelle_wert(daten: dict, L: int, n: int) -> tuple[float, int]:
    """(Median der Schritte bis gelöst, Zahl der Läufe ohne Lösung). „Nie“ zählt mit der vollen Schrittzahl."""
    werte = daten["kette"][schluessel(L, n)]
    return median(werte), sum(w >= C.KETTE["schritte"] for w in werte)


def vergleich(daten: dict, L: int, n: int) -> dict:
    eins, mehr = daten["kette"][schluessel(L, 1)], daten["kette"][schluessel(L, n)]
    besser = sum(b < a for a, b in zip(eins, mehr))
    schlechter = sum(b > a for a, b in zip(eins, mehr))
    m1, nie1 = tabelle_wert(daten, L, 1)
    mn, nien = tabelle_wert(daten, L, n)
    return {"eins": m1, "mehr": mn, "faktor": m1 / mn, "besser": besser, "schlechter": schlechter, "p": vorzeichentest(besser, schlechter),
            "nie_eins": nie1, "nie_mehr": nien, "laeufe": len(eins)}


def verdikt(daten: dict, L: int, n: int) -> tuple[str, str]:
    """(Art der Meldung, Text) zur Kernfrage, aus den 50 Läufen der Tabelle."""
    v = vergleich(daten, L, n)
    zahlen = (f"Median über {v['laeufe']} Läufe: **{tausender(v['mehr'])}** Schritte mit {n} Schritten Vorausschau, "
              f"**{tausender(v['eins'])}** mit einem. {n} Schritte waren in {v['besser']} Läufen schneller und in {v['schlechter']} langsamer.")
    nie = f" Mit einem Schritt Vorausschau wurden {v['nie_eins']} der {v['laeufe']} Läufe nicht fertig; sie zählen mit {tausender(C.KETTE['schritte'])}." \
        if v["nie_eins"] else ""
    if v["p"] < 0.01 and v["mehr"] < v["eins"]:
        return "success", f"**Ja, im Median {komma(v['faktor'], 1)}-mal schneller** bei {L} Feldern. " + zahlen + nie
    if v["p"] < 0.01 and v["mehr"] > v["eins"]:
        return "warning", f"**Nein, langsamer** bei {L} Feldern. " + zahlen + nie
    return "info", f"**Kein klarer Unterschied** bei {L} Feldern. " + zahlen + nie


def lauf_text(bis_geloest: int) -> str:
    """Anzeige für den einen gezeigten Lauf."""
    return f"nicht in {tausender(C.KETTE['schritte'])}" if bis_geloest >= C.KETTE["schritte"] else tausender(bis_geloest)


def differenz_text(eins: int, mehr: int):
    """„−4.000 Schritte“; None, wenn ein Lauf die Aufgabe nicht löst (die Obergrenze ist kein Messwert)."""
    if max(eins, mehr) >= C.KETTE["schritte"]:
        return None
    return f"{mehr - eins:+,} Schritte".replace(",", ".")


def raster_zahlen(daten: dict, variante: str) -> dict:
    """Von 50 Läufen: kürzester Weg, Umweg, Ziel nicht erreicht."""
    w = W.Raster()
    laengen = [len(w.weg(p)) - 1 if w.weg(p) else 0 for p in daten["raster"][variante]]
    return {"kurz": sum(x == C.KUERZESTER_WEG for x in laengen), "umweg": sum(x > C.KUERZESTER_WEG for x in laengen),
            "nie": sum(x == 0 for x in laengen), "laeufe": len(laengen), "laengen": laengen}


def raster_weg(daten: dict, variante: str, lauf: int = C.BILD_LAUF) -> list:
    return W.Raster().weg(daten["raster"][variante][C.LAEUFE.index(lauf)])


def tausender(x) -> str:
    return f"{int(round(x)):,}".replace(",", ".")


def komma(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")
