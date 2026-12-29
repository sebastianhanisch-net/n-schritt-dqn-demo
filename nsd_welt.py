"""Die beiden Welten: der Regalgang (Kette mit Belohnung am Ende) und das Klippenraster. Dazu die exakten Werte."""

import numpy as np

import nsd_constants as C
import rb_rng as rng

# ---------------------------------------------------------------- Kette --------


def vorwaerts(L: int, laeufe) -> np.ndarray:
    """Je Lauf und Feld die Aktion (0 oder 1), die ein Feld vorwärts führt. Die andere führt ein Feld zurück."""
    wurf = rng.uniform(C.GRUNDWERT_KETTE, rng.STROM_INIT + 30, np.asarray(laeufe)[:, None], np.arange(L)[None, :])
    return (wurf < 0.5).astype(np.int64)


def kettenschritt(s, a, richtig, L):
    """(Folgefeld, Ankunft) für die Felder s und Aktionen a je Lauf. Nach der Ankunft beginnt der nächste Versuch auf Feld 0."""
    gut = a == richtig[np.arange(len(s)), s]
    ankunft = gut & (s == L - 1)
    folge = np.where(ankunft, 0, np.where(gut, s + 1, np.maximum(s - 1, 0)))
    return folge, ankunft


def wahre_werte(L: int, gamma: float = C.KETTE["gamma"]) -> np.ndarray:
    """Wert jedes Felds bei fehlerfreiem Weg: gamma hoch (Zahl der Schritte bis zur Belohnung minus eins)."""
    return gamma ** (L - 1 - np.arange(L))


# ---------------------------------------------------------------- Klippenraster

_DELTA = ((-1, 0), (1, 0), (0, 1), (0, -1))     # hoch, runter, rechts, links
AKTIONEN = ("hoch", "runter", "rechts", "links")


class Raster:
    """Unten links Start, unten rechts Ziel (+1), dazwischen die Klippe (-1, zurück zum Start, keine Endstation). Sonst keine Belohnung."""

    def __init__(self, zeilen: int = C.ZEILEN, spalten: int = C.SPALTEN, gamma: float = C.RASTER["gamma"]):
        self.zeilen, self.spalten, self.gamma = zeilen, spalten, gamma
        self.A, self.n = 4, zeilen * spalten
        self.start, self.ziel = (zeilen - 1) * spalten, zeilen * spalten - 1
        self.klippe = [(zeilen - 1) * spalten + c for c in range(1, spalten - 1)]
        self.folge = np.zeros((self.n, 4), dtype=np.int64)
        self.lohn = np.zeros((self.n, 4))
        self.ende = np.zeros((self.n, 4), dtype=bool)
        for s in range(self.n):
            r, c = divmod(s, spalten)
            for a, (dr, dc) in enumerate(_DELTA):
                nr, nc = r, c
                if 0 <= r + dr < zeilen and 0 <= c + dc < spalten:
                    nr, nc = r + dr, c + dc
                t = nr * spalten + nc
                if t == self.ziel:
                    self.folge[s, a], self.lohn[s, a], self.ende[s, a] = t, 1.0, True
                elif t in self.klippe:
                    self.folge[s, a], self.lohn[s, a] = self.start, -1.0
                else:
                    self.folge[s, a] = t
        self.X = np.zeros((self.n, zeilen + spalten))          # Eingabe: Zeile und Spalte, je eins aus n
        for s in range(self.n):
            r, c = divmod(s, spalten)
            self.X[s, r] = 1.0
            self.X[s, zeilen + c] = 1.0

    def weg(self, politik) -> list:
        """Gierige Politik vom Start ablaufen: Liste der Felder bis zum Ziel; leer, wenn es nie erreicht wird."""
        s, felder = self.start, [self.start]
        for _ in range(C.RASTER["max_versuch"]):
            a = int(politik[s])
            fertig = bool(self.ende[s, a])
            s = int(self.folge[s, a])
            felder.append(s)
            if fertig:
                return felder
        return []
