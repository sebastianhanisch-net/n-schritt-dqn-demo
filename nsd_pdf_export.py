"""PDF mit der gewählten Einstellung und der Tabelle über alle Längen (fpdf2, Kernschrift: nur Latin-1-Zeichen)."""

from fpdf import FPDF

import nsd_constants as C
import nsd_evaluation as E


def _tabelle(pdf, breiten, zeilen):
    for i, zeile in enumerate(zeilen):
        pdf.set_font("Helvetica", "B" if i == 0 else "", 10)
        for breite, wert in zip(breiten, zeile):
            pdf.cell(breite, 7, wert, border=1)
        pdf.ln()


def _text(pdf, inhalt):
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, inhalt, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)


def build_pdf(daten: dict, L: int, n: int) -> bytes:
    k = C.KETTE
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Wie weit vorausschauen?", new_x="LMARGIN", new_y="NEXT")
    _text(pdf, f"Regalgang mit Belohnung am Ende, DQN mit {k['H']} Einheiten, Lernrate 0,001, Zielnetz alle {k['ziel_alle']} Schritte, "
               f"höchstens {E.tausender(k['schritte'])} Schritte. Gewählt: {L} Felder, {n} Schritte Vorausschau.")
    _text(pdf, E.verdikt(daten, L, n)[1].replace("**", ""))
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, "Schritte bis alles stimmt, Median über 50 Läufe (in Klammern: nie)", new_x="LMARGIN", new_y="NEXT")
    zeilen = [("Felder", *(f"n = {m}" for m in (1,) + C.VORAUSSCHAU))]
    for laenge in C.LAENGEN:
        zellen = []
        for m in (1,) + C.VORAUSSCHAU:
            med, nie = E.tabelle_wert(daten, laenge, m)
            zellen.append(f"{E.tausender(med)} ({nie})")
        zeilen.append((str(laenge), *zellen))
    _tabelle(pdf, (25, 35, 35, 35, 35), zeilen)
    pdf.ln(3)
    kurz = {v: E.raster_zahlen(daten, v) for v in C.RASTER_VARIANTEN}
    _text(pdf, f"Die Kehrseite im Klippenraster: auf dem kürzesten Weg am Ende {kurz['n1']['kurz']} von 50 Läufen mit einem Schritt und "
               f"{kurz['n5']['kurz']} von 50 mit {C.RASTER_N} Schritten Vorausschau.")
    return bytes(pdf.output())
