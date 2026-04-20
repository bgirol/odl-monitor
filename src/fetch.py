"""
Lädt alle ODL-Messdaten vom BfS WFS-Dienst (IMIS OpenData).
Quelle: https://www.imis.bfs.de/ogc/opendata/ows
"""

import requests
import pandas as pd

WFS_URL = "https://www.imis.bfs.de/ogc/opendata/ows"

LAYER_LATEST = "opendata:odlinfo_odl_1h_latest"
LAYER_TIMESERIES = "opendata:odlinfo_timeseries_odl_1h"

MAX_STATIONS = 2000   # BfS hat ~1.700 Stationen, kein Paging nötig


def fetch_all_stations() -> pd.DataFrame:
    """Alle Stationen mit aktuellem Messwert abrufen."""
    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeName": LAYER_LATEST,
        "outputFormat": "application/json",
        "count": MAX_STATIONS,
    }
    resp = requests.get(WFS_URL, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    features = data["features"]
    print(f"  Geladen: {len(features)} / {data['numberMatched']} Stationen")

    rows = []
    for f in features:
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"]
        rows.append({
            "station_id":        p["id"],
            "kenn":              p["kenn"],
            "plz":               p["plz"],
            "name":              p["name"],
            "lat":               lat,
            "lon":               lon,
            "height_above_sea":  p["height_above_sea"],
            "site_status":       p["site_status"],
            "site_status_text":  p["site_status_text"],
            "start_measure":     p["start_measure"],
            "end_measure":       p["end_measure"],
            "value_usvh":        p["value"],
            "value_cosmic":      p["value_cosmic"],
            "value_terrestrial": p["value_terrestrial"],
            "validated":         p["validated"],
        })

    return pd.DataFrame(rows)


def fetch_timeseries(station_id: str, days: int = 30) -> pd.DataFrame:
    """Stündliche Zeitreihe für eine Station abrufen."""
    from datetime import datetime, timedelta, timezone

    end = datetime.now(timezone.utc)
    start = end - timedelta(days=days)

    cql_filter = (
        f"id='{station_id}' AND "
        f"start_measure >= '{start.strftime('%Y-%m-%dT%H:%M:%SZ')}'"
    )

    params = {
        "service": "WFS",
        "version": "2.0.0",
        "request": "GetFeature",
        "typeName": LAYER_TIMESERIES,
        "outputFormat": "application/json",
        "count": 10000,
        "CQL_FILTER": cql_filter,
    }
    resp = requests.get(WFS_URL, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json()

    rows = []
    for f in data["features"]:
        p = f["properties"]
        rows.append({
            "station_id":        p["id"],
            "timestamp":         pd.to_datetime(p["start_measure"]),
            "value_usvh":        p["value"],
            "value_cosmic":      p.get("value_cosmic"),
            "value_terrestrial": p.get("value_terrestrial"),
            "validated":         p.get("validated", 1),
        })

    return pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)


if __name__ == "__main__":
    print("Lade alle Stationen...")
    df = fetch_all_stations()
    print(f"\n{len(df)} Stationen geladen.")
    print(df[["station_id", "name", "lat", "lon", "value_usvh"]].head(10))
    df.to_csv("data/stations_latest.csv", index=False)
    print("\nGespeichert: data/stations_latest.csv")
