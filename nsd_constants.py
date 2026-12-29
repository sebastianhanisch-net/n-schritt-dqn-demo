"""Regler, feste Einstellungen der Läufe, Farben und Presets."""

# --- Regler -----------------------------------------------------------------------------------------------------------------------------

LAENGEN = (20, 30, 40)
VORAUSSCHAU = (3, 5, 10)                # der Vergleich ist immer n = 1
DEFAULT_LAENGE = 30
DEFAULT_N = 5
DEFAULT_SEED = 1
SEED_MAX = 999

# --- Kette ------------------------------------------------------------------------------------------------------------------------------

GRUNDWERT_KETTE = 20261229              # Grundwert des Zufalls; der Zufalls-Seed der App ist die Nummer des Laufs
KETTE = dict(lr=1e-3, ziel_alle=100, schritte=30000, H=32, batch=32, lern_alle=2, lern_start=200, gamma=0.99, pruefe_alle=250)
EPS_ENDE, EPS_ANTEIL = 0.05, 0.3        # der Anteil zufälliger Aktionen fällt über die ersten 30 % der Schritte von 1 auf 0,05
ZEITPUNKTE = tuple(range(1000, KETTE["schritte"] + 1, 1000))    # Stände, zu denen die Werte je Feld festgehalten werden
DEFAULT_ZEITPUNKT = 2000

# --- Klippenraster (Kehrseite, fest) ------------------------------------------------------------------------------------------------------

GRUNDWERT_RASTER = 20261227
RASTER = dict(lr=3e-3, ziel_alle=100, schritte=30000, kapazitaet=20000, H=32, batch=32, lern_alle=2, lern_start=200, gamma=0.97,
              max_versuch=100)
ZEILEN, SPALTEN = 4, 8
RASTER_N = 5
RASTER_VARIANTEN = ("n1", "n5", "n5schnitt")
KUERZESTER_WEG = SPALTEN + 1            # eine Zeile hoch, an der Klippe entlang, wieder runter

# --- Messreihen ---------------------------------------------------------------------------------------------------------------------------

LAEUFE = tuple(range(50, 100))          # die 50 Läufe aller Tabellen
BILD_LAUF = 50                          # Lauf, dessen Wege im Reiter „Kehrseite“ gezeichnet werden

# --- Farben -------------------------------------------------------------------------------------------------------------------------------

FARBE_EINS = "#d62728"                  # n = 1
FARBE_N = "#1f77b4"                     # gewählte Vorausschau
FARBE_WAHR = "#7f7f7f"
FARBE_KLIPPE = "#444444"
FARBE_ZIEL = "rgba(44, 160, 44, 0.45)"
FARBE_START = "rgba(31, 119, 180, 0.25)"
FARBE_FELD = "rgba(128, 128, 128, 0.12)"

# --- Presets ------------------------------------------------------------------------------------------------------------------------------

PRESETS = {
    "Mittlerer Gang": {"laenge": 30, "n": 5, "seed": 1},
    "Kurzer Gang": {"laenge": 20, "n": 5, "seed": 1},
    "Langer Gang": {"laenge": 40, "n": 5, "seed": 1},
}
PRESET_HELP = {
    "Mittlerer Gang": "30 Felder, 5 Schritte Vorausschau (Voreinstellung).",
    "Kurzer Gang": "20 Felder: die Belohnung ist nicht so weit weg.",
    "Langer Gang": "40 Felder: mit einem Schritt Vorausschau wird mancher Lauf in 30.000 Schritten nicht fertig.",
}
