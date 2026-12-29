"""Plotly-Figuren. Alle Achsen sind fest (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import nsd_constants as C
import nsd_welt as W


def _fest(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def build_gang(L: int) -> go.Figure:
    """Der Regalgang: L Felder, links der Start, rechts das Regal mit der Belohnung."""
    fig = go.Figure()
    for f in range(L):
        farbe = C.FARBE_ZIEL if f == L - 1 else C.FARBE_START if f == 0 else C.FARBE_FELD
        fig.add_shape(type="rect", x0=f + 0.55, x1=f + 1.45, y0=0, y1=1, line_width=0, fillcolor=farbe, layer="below")
    fig.add_annotation(x=1, y=0.5, text="🤖", showarrow=False, font=dict(size=18))
    fig.add_annotation(x=L, y=0.5, text="📦", showarrow=False, font=dict(size=18))
    fig.add_trace(go.Scatter(x=list(range(1, L + 1)), y=[0.5] * L, mode="markers", marker=dict(opacity=0), hovertemplate="Feld %{x}<extra></extra>"))
    fig.update_xaxes(range=[0.4, L + 0.6], visible=False)
    fig.update_yaxes(range=[0, 1], visible=False)
    fig.update_layout(height=60, margin=dict(l=0, r=0, t=0, b=0), showlegend=False, plot_bgcolor="rgba(0,0,0,0)")
    return _fest(fig)


def build_werte(verlaeufe: dict, zeitpunkt: int, wahr, n: int) -> go.Figure:
    """Größter geschätzter Wert je Feld zum gewählten Zeitpunkt. `verlaeufe`: {1: Werte, n: Werte}, je (Zeitpunkte, Felder).
    Die y-Achse bleibt über alle Zeitpunkte gleich, damit der Schieberegler nichts umskaliert."""
    L = len(wahr)
    felder = list(range(1, L + 1))
    t = C.ZEITPUNKTE.index(zeitpunkt)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=felder, y=[float(v) for v in wahr], mode="lines", name="wahrer Wert bei fehlerfreiem Weg",
                             line=dict(color=C.FARBE_WAHR, dash="dash", width=2), hovertemplate="Feld %{x}: %{y:.2f}<extra></extra>"))
    for schritte_voraus, farbe, name in ((1, C.FARBE_EINS, "1 Schritt Vorausschau"), (n, C.FARBE_N, f"{n} Schritte Vorausschau")):
        fig.add_trace(go.Scatter(x=felder, y=verlaeufe[schritte_voraus][t], mode="lines+markers", name=name, line=dict(color=farbe, width=3),
                                 marker=dict(size=5), hovertemplate="Feld %{x}: %{y:.2f}<extra></extra>"))
    hoch = max(max(max(z) for z in v) for v in verlaeufe.values())
    tief = min(min(min(z) for z in v) for v in verlaeufe.values())
    fig.update_xaxes(title_text="Feld im Gang (rechts liegt die Belohnung)", range=[0.5, L + 0.5])
    fig.update_yaxes(title_text="geschätzter Wert", range=[min(0.0, tief) - 0.05, max(1.05, hoch * 1.05)])
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.25), separators=",.",
                      plot_bgcolor="rgba(0,0,0,0)")
    return _fest(fig)


def build_raster(wege: dict) -> go.Figure:
    """Zwei Klippenraster mit dem gelernten Weg. `wege`: {Titel: Liste der Felder; leer = Ziel nie erreicht}."""
    w = W.Raster()
    fig = make_subplots(rows=1, cols=len(wege), subplot_titles=list(wege), horizontal_spacing=0.06)
    for spalte, (titel, felder) in enumerate(wege.items(), start=1):
        for s in range(w.n):
            r, c = divmod(s, w.spalten)
            farbe = C.FARBE_KLIPPE if s in w.klippe else C.FARBE_ZIEL if s == w.ziel else C.FARBE_START if s == w.start else C.FARBE_FELD
            fig.add_shape(type="rect", x0=c - 0.48, x1=c + 0.48, y0=r - 0.48, y1=r + 0.48, line_width=0, fillcolor=farbe, layer="below",
                          row=1, col=spalte)
        fig.add_annotation(x=(w.spalten - 1) / 2, y=w.zeilen - 1, text="Klippe", showarrow=False, font=dict(color="#ffffff"), row=1, col=spalte)
        farbe = C.FARBE_EINS if spalte == 1 else C.FARBE_N
        if felder:
            xs, ys = [s % w.spalten for s in felder], [s // w.spalten for s in felder]
            fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", line=dict(color=farbe, width=4), marker=dict(size=8), showlegend=False,
                                     hoverinfo="skip"), row=1, col=spalte)
        else:
            fig.add_annotation(x=(w.spalten - 1) / 2, y=1, text="Ziel wird nicht erreicht", showarrow=False, font=dict(size=15), row=1, col=spalte)
        fig.add_trace(go.Scatter(x=[0, w.spalten - 1], y=[0, w.zeilen - 1], mode="markers", marker=dict(opacity=0), hoverinfo="skip",
                                 showlegend=False), row=1, col=spalte)
        fig.update_xaxes(range=[-0.55, w.spalten - 0.45], visible=False, row=1, col=spalte)
        fig.update_yaxes(range=[w.zeilen - 0.45, -0.55], visible=False, row=1, col=spalte)
    fig.update_layout(height=230, margin=dict(l=5, r=5, t=30, b=5), plot_bgcolor="rgba(0,0,0,0)")
    return _fest(fig)
