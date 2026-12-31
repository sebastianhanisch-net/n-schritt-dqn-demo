# Wie weit vorausschauen? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-n-schritt-dqn-demo.streamlit.app/)**

Stück der Linie „Vier Reparaturen für DQN“ in der „Konzepte“-Reihe der Website „Sebastian Hanisch – Operations Research und Machine Learning“.
Die Linie nimmt ein kleines DQN und tauscht je Stück einen Baustein: hier das **Lernziel**. Die Mehrschritt-Idee selbst, mit Tabellen statt Netz,
zeigt die Reihe „Mehrschritt-Lernen“ (zum Beispiel die [Sarsa(λ)-Demo](https://github.com/sebastianhanisch-net/sarsa-lambda-demo)). Hier geht es um das
Netz mit Speicher und unkorrigiertem Q-Ziel und um die Kehrseite an der Klippe.

## Warum dieses Problem

Ein Lagerroboter holt ein Paket ganz hinten in einem langen Regalgang, und erst dort gibt es eine Belohnung. Ein Lernziel über einen Schritt reicht
sie nur Feld für Feld weiter. Die Frage der Demo: **Lernt der Roboter schneller, wenn das Ziel n Schritte weit schaut, und was kostet das?**

## Modell

- **Gang:** L Felder (20, 30 oder 40), zwei Aktionen. Je Feld führt eine vorwärts, je Lauf gewürfelt, die andere ein Feld zurück. Belohnung 1 auf
  dem letzten Feld, dann von vorn.
- **Klippenraster:** 4 × 8 Felder, Start unten links, Ziel unten rechts, dazwischen die Klippe (−1, zurück zum Start), Ziel +1, sonst 0. Der
  kürzeste Weg hat 9 Schritte.
- **Lernziel:** die nächsten n Belohnungen mit Abzinsung γ plus γⁿ mal die beste Schätzung des Zielnetzes n Schritte weiter, ohne Korrektur für
  zufällige Aktionen. Alle Formeln und Regeln stehen im Expander 📐 der App.

## Methodik

- **Verfahren:** DQN in NumPy (Speicher, Zielnetz, Huber-Verlust, Adam, ε von 1 auf 0,05), verglichen mit n = 1 und n = 3, 5 oder 10.
- **Zufall:** SplitMix64. Der Zufalls-Seed der App ist die Nummer des Laufs; zwei Verfahren mit demselben Seed sehen dieselbe Welt.
- **Messreihen:** 50 gepaarte Läufe (Nummern 50 bis 99) je Einstellung, gespeichert in `nsd_daten.json`; neu rechnen mit
  `python tools/nsd_erzeugen.py`. Die App rechnet für andere Zufalls-Seeds live zwei einzelne Läufe.
- **„Gelöst“:** der erste Zeitpunkt, an dem in jedem Feld des Gangs die richtige Aktion die größere Schätzung hat (geprüft alle 250 Schritte).

## Befunde (gemessen)

**Schritte bis gelöst im Gang, Median über 50 Läufe** („nie“: in 30.000 Schritten nicht gelöst, zählt mit 30.000):

| Felder | n = 1 | n = 3 | n = 5 | n = 10 |
|---|---|---|---|---|
| 20 | 5.125 | 1.750 | 1.500 | 1.750 |
| 30 | 8.750 | 3.125 | 3.000 | 3.250 |
| 40 | 16.875 (7 nie) | 4.500 | 4.000 | 4.500 |

- In dieser Einstellung ist der Gang mit 5 Schritten Vorausschau im Median 2,9- bis 4,2-mal schneller gelöst als mit einem.
- Jede der Vorausschauen 3, 5 und 10 war bei jeder Länge in mindestens 48 der 50 Läufe schneller als ein Schritt (Vorzeichentest, p < 1e-10).
- Mehr half hier nicht weiter: n = 10 liegt im Median bei keiner Länge vor n = 5.

**Klippenraster, gelernter Weg nach 30.000 Schritten, 50 Läufe:**

| Vorausschau | kürzester Weg | Umweg | Ziel nicht erreicht |
|---|---|---|---|
| 1 Schritt | 47 | 0 | 3 |
| 5 Schritte | 0 | 48 | 2 |
| 5 Schritte, Summe endet vor einem Sturz | 50 | 0 | 0 |

- Mit 5 Schritten Vorausschau nimmt keiner der 50 Läufe den kürzesten Weg.
- Die dritte Zeile ist eine Gegenprobe: Endet die Summe vor jedem späteren Sturz, verschwindet der Umweg. Die Umwege entstehen also dadurch, dass
  spätere Stürze aus dem Speicher in die Lernziele der Felder davor eingehen. Ob ein solcher Sturz ein Zufallsschritt beim Erkunden war oder eine
  Fehlentscheidung des noch unfertigen Netzes, trennt die Gegenprobe nicht.

## Ehrliche Grenzen

- Die Gegenprobe ist kein Rezept: Wo Stürze auch ohne Zufall des Roboters passieren, unterschätzte sie das Risiko.
- Eine feste Einstellung je Aufgabe (Lernrate, Zielnetz-Abstand, ε) für alle n. Andere Werte ändern die Zahlen.
- „Gelöst“ heißt erstmals gelöst; ob es dabei bleibt, ist nicht gemessen.
- Alle Aussagen gelten für diesen Gang und dieses Raster.
- Ein einzelner Lauf kann vom Median weit abweichen.
- Die gespeicherten Zahlen stammen von Windows. Andere Rechenbibliotheken können im letzten Bit abweichen und damit einzelne Läufe ändern.

## Verifikation

110 Tests.

- **Orakel** (`tests/test_oracle_n_schritt_dqn.py`): n-Schritt-Ziele gegen eine einfache Schleife über Zufallsspeicher mit Umlauf, wahre Werte im
  Gang gegen Value Iteration, kürzester Weg gegen Breitensuche.
- **Bausteine** (`tests/test_algorithm.py`): n-Schritt-Ziel von Hand, Gradient des Netzes gegen numerische Ableitung, Welten, Wiederholbarkeit.
- **Aussagen** (`tests/test_claims.py`): jede Zahl der Tabellen oben aus `nsd_daten.json` nachgerechnet, dazu ein echter kurzer Lauf.
- **Oberfläche:** AppTest für jede Länge und Vorausschau, jeden Knopf, Presets, Permalink, Layout und Footer.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `nsd_kern.py` | n-Schritt-DQN: Lernziel, Gang- und Rasterläufe |
| `rb_netz.py`, `rb_rng.py` | kleines Netz mit Adam und SplitMix64-Zufall, gleich in allen Stücken der Linie |
| `nsd_welt.py` | Regalgang und Klippenraster |
| `nsd_evaluation.py` | Kennzahlen und Verdikt aus den gespeicherten Läufen |
| `nsd_daten.json`, `tools/nsd_erzeugen.py` | gespeicherte Messreihen und ihr Erzeuger |
| `nsd_visualization.py`, `nsd_layout.py`, `nsd_presets.py`, `nsd_pdf_export.py` | Abbildungen, fester Kopf, Presets und Permalink, PDF |
| `nsd_constants.py` | Einstellungen und Farben |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu |
| `tests/` | siehe Verifikation |

## Bewusst nicht umgesetzt

- Korrigierte Mehrschritt-Ziele (Importance Sampling, Retrace): eigene Stücke der Reihen zu Off-Policy- und Mehrschritt-Lernen.
- Die übrigen Bausteine der Linie (Double DQN, priorisiertes Replay, Dueling): je ein eigenes Stück.

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py --server.port 13622
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
