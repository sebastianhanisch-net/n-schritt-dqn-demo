"""Wie weit vorausschauen? - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)

import streamlit as st

import nsd_constants as C
import nsd_evaluation as E
import nsd_kern as K
import nsd_welt as W
from nsd_layout import dunkles_design, kopf_css
from nsd_pdf_export import build_pdf
from nsd_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from nsd_visualization import build_gang, build_raster, build_werte

modul_frisch.aktualisieren(__file__)

st.set_page_config(page_title="Wie weit vorausschauen? – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _daten():
    return E.lade_daten()


@st.cache_data(show_spinner="Zwei Läufe werden gerechnet (kann ein bis zwei Minuten dauern) ...", max_entries=20)
def _live(L: int, n: int, seed: int) -> dict:
    """Die zwei Läufe (1 Schritt und n Schritte Vorausschau) zum Zufalls-Seed, mit den Werten je Feld zu allen Zeitpunkten."""
    aus = {}
    for voraus in (1, n):
        r = K.kette(L, [seed], voraus, zeitpunkte=C.ZEITPUNKTE)
        aus[voraus] = {"bis_geloest": int(r["bis_geloest"][0]), "werte": r["werte"][0].tolist()}
    return aus


daten = _daten()

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🔭 Wie weit vorausschauen?")
st.markdown(
    """
Ein Lagerroboter soll ein Paket ganz hinten in einem langen Regalgang holen. Erst dort gibt es eine **Belohnung**. Er lernt mit **DQN**: Ein
kleines neuronales Netz schätzt für jedes Feld und jede Aktion, wie viel Belohnung noch kommt. Gewöhnlich lernt jedes Feld nur vom nächsten.
Mit einem **n-Schritt-Ziel** zählt das Netz die nächsten n Belohnungen zusammen und schätzt erst danach. Weiter unten: die **Kernfrage**, die
**Kehrseite** an der Klippe und der Expander **📐 Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die Vorausschau", expanded=True):
    st.markdown(
        """
1. Der Roboter probiert Schritte aus und legt sie in einen **Speicher**. Am Anfang wählt er zufällig, später meist die Aktion mit der größten
   Schätzung. Der Anteil zufälliger Schritte heißt **ε**.
2. Das Netz zieht Stichproben aus dem Speicher und schiebt seine Schätzung auf ein **Lernziel**. Mit einem Schritt Vorausschau ist das die
   Belohnung plus 0,99 mal die beste Schätzung des nächsten Felds. Diese Schätzung kommt aus dem **Zielnetz**, einer Kopie, die nur alle 100
   Schritte erneuert wird.
3. Mit n Schritten Vorausschau zählt das Lernziel die nächsten n Belohnungen und nimmt erst die Schätzung n Schritte weiter.

**Ein Beispiel:** vier Felder, die Belohnung 1 liegt auf dem letzten Schritt, alle Schätzungen stehen noch auf 0 (hier mit 0,9 statt 0,99).
Nach einem Durchlauf bekommt mit einem Schritt Vorausschau nur das letzte Feld ein Lernziel über 0, nämlich 1. Mit drei Schritten sind es drei
Felder: 0,81, 0,9 und 1.
"""
    )

st.caption("🔗 Die Adresszeile spiegelt die Einstellungen wider: kopieren, um einen Fall zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    L = st.radio("Länge des Gangs (Felder)", C.LAENGEN, horizontal=True, key="laenge_wahl")
    n = st.radio("Vorausschau n (Schritte)", C.VORAUSSCHAU, horizontal=True, key="n_wahl", help="Verglichen wird immer mit n = 1.")
    seed = st.number_input("Zufalls-Seed", 1, C.SEED_MAX, key="seed_input", step=1, help="Nummer des Laufs; er bestimmt alle Würfe.")
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)

sync_query_params({"laenge_wahl": L, "n_wahl": n, "seed_input": int(seed)})
seed = int(seed)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
st.plotly_chart(build_gang(L), width="stretch", key=f"gang_{L}", config={"displayModeBar": False})

if seed == C.DEFAULT_SEED:
    lauf = {voraus: daten["verlauf"][E.schluessel(L, voraus)] for voraus in (1, n)}
else:
    gerechnet = st.session_state.setdefault("gerechnet", set())
    if (L, n, seed) not in gerechnet and st.button("▶ Diesen Lauf rechnen", key="rechnen", type="primary"):
        gerechnet.add((L, n, seed))
    lauf = _live(L, n, seed) if (L, n, seed) in gerechnet else None

if lauf is None:
    st.info(f"Für den Zufalls-Seed {seed} ist noch nichts gerechnet. Ein Klick rechnet die zwei Läufe, das kann ein bis zwei Minuten dauern. "
            "Die Kernfrage unten gilt für 50 Läufe und steht sofort da.")
else:
    eins, mehr = lauf[1]["bis_geloest"], lauf[n]["bis_geloest"]
    m1, m2 = st.columns(2)
    hilfe = "Schritte, bis zum ersten Mal in jedem Feld die richtige Aktion die größere Schätzung hat."
    m1.metric("Gelöst mit 1 Schritt Vorausschau", E.lauf_text(eins), help=hilfe)
    m2.metric(f"Gelöst mit {n} Schritten Vorausschau", E.lauf_text(mehr), delta=E.differenz_text(eins, mehr),
              delta_color="inverse", help=hilfe)
    st.caption(f"Dieser eine Lauf (Zufalls-Seed {seed}), Zahlen in Umgebungsschritten. Die Aussage über 50 Läufe steht bei der Kernfrage.")

    zeitpunkt = st.select_slider("Schätzungen nach … Schritten", C.ZEITPUNKTE, value=C.DEFAULT_ZEITPUNKT, format_func=E.tausender,
                                 key="zeitpunkt")
    st.plotly_chart(build_werte({1: lauf[1]["werte"], n: lauf[n]["werte"]}, zeitpunkt, W.wahre_werte(L), n), width="stretch",
                    key=f"werte_{L}_{n}_{seed}", config={"displayModeBar": False})
    st.caption(
        "Je Feld die größere der beiden Schätzungen (vorwärts oder zurück). Gestrichelt: der wahre Wert, wenn der Roboter keinen Fehler macht "
        "(das letzte Feld hat den Wert 1, je Feld weiter weg das 0,99-Fache)."
    )

st.download_button("📄 Ergebnis als PDF", data=build_pdf(daten, L, n), file_name="vorausschau.pdf", mime="application/pdf")

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Lernt der Roboter mit weiterer Vorausschau schneller?")
art, text = E.verdikt(daten, L, n)
getattr(st, art)(text)

kopf = "| Felder | " + " | ".join(f"n = {m}" for m in (1,) + C.VORAUSSCHAU) + " |"
zeilen = [kopf, "|" + "---|" * (len(C.VORAUSSCHAU) + 2)]
for laenge in C.LAENGEN:
    zellen = []
    for voraus in (1,) + C.VORAUSSCHAU:
        med, nie = E.tabelle_wert(daten, laenge, voraus)
        zellen.append(E.tausender(med) + (f" ({nie} nie)" if nie else ""))
    zeilen.append(f"| {laenge} | " + " | ".join(zellen) + " |")
st.markdown("**Schritte, bis alles stimmt (Median über 50 Läufe).** „Nie“: in 30.000 Schritten nicht gelöst.\n\n" + "\n".join(zeilen))

st.markdown("---")

# --- Kehrseite -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ⚠️ Die Kehrseite: an der Klippe")
st.markdown(
    f"""
Zweite Aufgabe, fest eingestellt: ein Raster mit {C.ZEILEN} × {C.SPALTEN} Feldern, Start unten links, Ziel unten rechts, dazwischen die
**Klippe**. Belohnung gibt es nur am Ziel (+1) und beim Sturz (−1, zurück zum Start). Der Roboter erkundet selbst, 30.000 Schritte lang; die
Länge des Gangs und die Wahl oben wirken hier nicht. Verglichen wird 1 mit {C.RASTER_N} Schritten Vorausschau.
"""
)
kurz = {v: E.raster_zahlen(daten, v) for v in C.RASTER_VARIANTEN}
wege = {v: E.raster_weg(daten, v) for v in ("n1", "n5")}


def _titel(text, weg):
    return f"{text}: {len(weg) - 1} Schritte" if weg else f"{text}: kein Ziel"


st.plotly_chart(build_raster({_titel("1 Schritt Vorausschau", wege["n1"]): wege["n1"],
                              _titel(f"{C.RASTER_N} Schritte Vorausschau", wege["n5"]): wege["n5"]}),
                width="stretch", key="raster", config={"displayModeBar": False})
st.caption(f"Die gelernten Wege aus Lauf {C.BILD_LAUF}, dem ersten der 50. Der kürzeste Weg hat {C.KUERZESTER_WEG} Schritte.")
st.markdown(
    "**Über 50 Läufe, gelernter Weg am Ende:**\n\n| | kürzester Weg | Umweg | Ziel nicht erreicht |\n|---|---|---|---|\n"
    + "\n".join(f"| {name} | {kurz[v]['kurz']} | {kurz[v]['umweg']} | {kurz[v]['nie']} |"
                for v, name in (("n1", "1 Schritt Vorausschau"), ("n5", f"{C.RASTER_N} Schritte Vorausschau"),
                                ("n5schnitt", "Gegenprobe: Summe endet vor einem Sturz")))
)
st.warning(
    f"**An der Klippe gehen mit {C.RASTER_N} Schritten Vorausschau {kurz['n5']['umweg']} von 50 Läufen einen Umweg** "
    f"(kürzester Weg: {kurz['n5']['kurz']}; mit einem Schritt: {kurz['n1']['kurz']})."
)
st.markdown(
    f"""
**Warum:** Im Speicher liegen auch Schritte, die in die Klippe führten, sei es durch Zufall beim Erkunden oder weil das Netz noch falsch
entschieden hat. Ein Lernziel über mehrere Schritte rechnet so einen Sturz auch den Feldern davor an, obwohl der Roboter von dort aus nicht wieder
so gehen muss. Die Gegenprobe beendet die Summe vor jedem späteren Sturz: Dann gehen {kurz['n5schnitt']['kurz']} von 50 Läufen den kürzesten
Weg. Zufallsstürze und Fehlentscheidungen trennt sie nicht. Sie ist eine Probe und kein Rezept: Wo Stürze auch ohne Zufall des Roboters
passieren, unterschätzte sie das Risiko.
"""
)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was das heißt |
|---|---|
| **Ein n-Schritt-Ziel ohne Korrektur** | Es unterstellt, dass die gespeicherten Schritte auch so wieder gegangen würden. Beim Erkunden und solange sich die Schätzungen noch ändern, stimmt das nicht; an der Klippe kostet es den kurzen Weg. |
| **„Gelöst“ heißt erstmals** | Gezählt wird der erste Zeitpunkt, an dem alle Felder stimmen. Ob es dabei bleibt, misst die Demo nicht. |
| **Eine Einstellung** | Lernrate 0,001 im Gang und 0,003 im Raster, Zielnetz alle 100 Schritte, je Aufgabe für alle n gleich. Andere Werte ändern die Zahlen. |
| **Zwei kleine Welten** | Alle Aussagen gelten für diesen Gang und dieses Raster. |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Gegeben** sind gespeicherte Übergänge (Zustand, Aktion, Belohnung, Folgezustand) in der Reihenfolge, in der sie erlebt wurden. **Gesucht**
ist eine Schätzung $Q(s,a)$ der künftigen, abgezinsten Belohnungen, aus der die Aktion mit dem größten Wert gewählt wird.

| Symbol | Bedeutung |
|---|---|
| $s_t, a_t, r_t$ | Zustand, Aktion und Belohnung im Schritt $t$ |
| $\gamma$ | Abzinsung (Gang 0,99, Raster 0,97) |
| $n$ | Vorausschau in Schritten |
| $m$ | tatsächlich gezählte Schritte, höchstens $n$ |
| $Q$, $Q^-$ | Schätzung des Netzes und des Zielnetzes |
| $\varepsilon$ | Anteil zufälliger Aktionen |

**Lernziel** für den gezogenen Übergang $t$:
$$y_t = \sum_{k=0}^{m-1} \gamma^k\, r_{t+k} \;+\; \gamma^m \max_a Q^-(s_{t+m}, a).$$
$m$ ist $n$, außer der Versuch endet früher oder der Speicher endet beim neuesten Eintrag. Endet der Versuch am Ziel, entfällt der zweite
Summand. Verlust: Huber auf $Q(s_t,a_t) - y_t$ (quadratisch bis 1, danach linear), Optimierer Adam.

**Regeln zum Nachbauen.** Netz: eine gemeinsame Schicht und ein Kopf mit einer zweiten Schicht, je 32 Einheiten (ReLU). Stapel 32, ein
Lernschritt je zwei Schritte ab Schritt 200, Zielnetz alle 100 Schritte. $\varepsilon$ fällt linear von 1 auf 0,05 über die ersten 30 % der
Schritte. Zufall: SplitMix64; der Zufalls-Seed ist die Nummer des Laufs, die Tabellen rechnen die Läufe 50 bis 99.
- **Gang:** Eingabe ist das Feld (eins aus L). Je Feld führt eine der zwei Aktionen vorwärts, je Lauf gewürfelt, die andere ein Feld zurück.
  Lernrate 0,001, 30.000 Schritte, Prüfung alle 250 Schritte.
- **Raster:** Eingabe sind Zeile und Spalte. Lernrate 0,003, 30.000 Schritte, Speicher 20.000, ein Versuch endet spätestens nach 100 Schritten.

**Literatur.** Hessel, M. u. a. (2018): Rainbow (AAAI; arXiv 1710.02298). Dort gehört das Mehrschritt-Ziel zu den zwei wichtigsten Bausteinen.
Hernandez-Garcia, J. F. und Sutton, R. S. (2019; arXiv 1901.07510): Auf Mountain Car verbesserte ein größeres n bei allen verglichenen Verfahren die Leistung über das ganze Training.
Fedus, W. u. a. (2020; arXiv 2007.06700): Auf Atari sind es unkorrigierte n-Schritt-Ziele, mit denen DQN von einem größeren Speicher profitiert; mit weniger Daten kann DQN mit n-Schritt-Ziel auch schlechter sein. Für Daten aus einer anderen Verhaltensregel als der bewerteten sind sie theoretisch nicht gedeckt.
"""
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
