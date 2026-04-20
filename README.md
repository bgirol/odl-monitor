# ODL-Monitor — Umgebungsstrahlungs-Datenpipeline

Datenpipeline und Analysewerkzeuge für die Ortsdosisleistungs-Messdaten (ODL) des Bundesamts für Strahlenschutz (BfS). Die Daten stammen aus dem öffentlichen IMIS-OpenData-Dienst und umfassen rund 1.700 Messstationen in Deutschland.

**ODL** (Ortsdosisleistung) bezeichnet die Intensität der Gammastrahlung an einem bestimmten Ort, gemessen in Mikrosievert pro Stunde (µSv/h). Das BfS (Bundesamt für Strahlenschutz) betreibt ein flächendeckendes Messnetz in Deutschland und stellt die Daten öffentlich zur Verfügung — über einen WFS (Web Feature Service), eine standardisierte Schnittstelle zum Abrufen von Geodaten. Über diese API (Application Programming Interface, also eine programmierbare Schnittstelle) lassen sich aktuelle Messwerte und Zeitreihen automatisiert abrufen.

![Interaktive Karte](images/odl_map_screenshot.png)

---

## Was das Projekt macht

- Lädt aktuelle Messwerte aller deutschen ODL-Stationen über die BfS WFS-API
- Speichert Stationsdaten und Zeitreihen in einer lokalen PostgreSQL-Datenbank
- Importiert historische Tagesmittelwerte (2020–2025, ~3,5 Mio. Datensätze) aus BfS-ZIP-Archiven
- Erkennt Anomalien in den Zeitreihen mit Isolation Forest (scikit-learn)
- Visualisiert alle Stationen auf einer interaktiven Leaflet-Karte (farbcodiert nach Messwert)
- Berechnet saisonale Muster (Radon-Anstieg im Winter sichtbar)
- Pflegt einen Datenkatalog (Quelle, Lizenz, Einheit, letzter Lauf) direkt in der Datenbank

---

## Projektstruktur

```
src/
  fetch.py           # BfS WFS-API abrufen (aktuelle Messwerte + Zeitreihen)
  db.py              # PostgreSQL-Schema und Upsert-Funktionen
  pipeline.py        # Hauptpipeline: API → Datenbank
  import_historic.py # Historische ZIP-Archive importieren
  analyse.py         # Anomalieerkennung + Zeitreihenplots
  map.py             # Interaktive Karte (folium/Leaflet)
data/
  historic/          # BfS ZIP-Dateien (nicht im Repository)
```

---

## Voraussetzungen

- Python 3.11+
- PostgreSQL (lokal, z.B. PostgreSQL 18)
- BfS-Historikdaten: [Tagesmittelwerte 2020–2025](https://www.bfs.de/DE/themen/ion/umwelt/natuerliche-strahlung/orte-boeden/datenbasis.html) als ZIP nach `data/historic/` entpacken

```bash
pip install -r requirements.txt
```

`.env`-Datei im Projektordner anlegen:

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=odl
DB_USER=odl_user
DB_PASSWORD=deinpasswort
```

---

## Nutzung

```bash
# Datenbank initialisieren + aktuelle Messwerte laden
python src/pipeline.py

# Historische Tagesmittelwerte importieren
python src/import_historic.py

# Interaktive Karte erzeugen
python src/map.py

# Anomalieerkennung auf Historikdaten
python src/analyse.py

# Zeitreihe für eine einzelne Station nachladen (30 Tage)
python src/pipeline.py timeseries DEZ0472
```

---

## Ergebnisse

**Saisonales Muster** — Braunschweig (PTB), 2020–2025:

![Saisonplot](images/seasonal_braunschweig_historic.png)

**Zeitreihe mit Anomalieerkennung** — Braunschweig (PTB), 2020–2025:

![Zeitreihe](images/anomalies_Braunschweig_PTB.png)

---

## Datenquelle

Bundesamt für Strahlenschutz (BfS) — IMIS OpenData  
Lizenz: [Datenlizenz Deutschland Namensnennung 2.0](https://www.govdata.de/dl-de/by-2-0)
