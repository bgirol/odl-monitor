"""
Hauptpipeline: API → PostgreSQL → Metadaten aktualisieren.
Kann manuell oder als Cronjob ausgeführt werden.
"""

from datetime import datetime, timezone
import pandas as pd

from fetch import fetch_all_stations, fetch_timeseries
from db import init_schema, upsert_stations, upsert_measurements, upsert_metadata


def run_latest():
    """Aktuellen Snapshot aller Stationen laden und speichern."""
    print(f"[{datetime.now()}] Starte Pipeline (latest)...")

    init_schema()

    print("Lade Stationsdaten von BfS...")
    df = fetch_all_stations()

    # Stationsmetadaten
    stations_df = df[["station_id", "kenn", "plz", "name", "lat", "lon",
                       "height_above_sea", "site_status", "site_status_text"]]
    upsert_stations(stations_df)

    # Aktuelle Messwerte als Zeitreihenpunkte
    measurements_df = df[["station_id", "end_measure", "value_usvh",
                           "value_cosmic", "value_terrestrial", "validated"]].copy()
    measurements_df = measurements_df.rename(columns={"end_measure": "timestamp"})
    measurements_df["timestamp"] = pd.to_datetime(measurements_df["timestamp"])
    measurements_df = measurements_df.dropna(subset=["timestamp", "value_usvh"])
    upsert_measurements(measurements_df)

    # Datenkatalog-Metadaten
    upsert_metadata({
        "source":        "BfS IMIS OpenData WFS",
        "layer_latest":  "opendata:odlinfo_odl_1h_latest",
        "layer_history": "opendata:odlinfo_odl_1h",
        "unit":          "µSv/h (Mikrosievert pro Stunde)",
        "nuclide":       "Gamma-ODL-Brutto",
        "station_count": str(len(df)),
        "last_run":      datetime.now(timezone.utc).isoformat(),
        "license":       "Datenlizenz Deutschland Namensnennung 2.0 (dl-de/by-2-0)",
    })

    print(f"Pipeline abgeschlossen. {len(df)} Stationen verarbeitet.")


def run_timeseries(station_ids: list[str], days: int = 30):
    """Zeitreihen für ausgewählte Stationen nachladen."""
    init_schema()

    for sid in station_ids:
        print(f"Lade Zeitreihe für {sid} ({days} Tage)...")
        df = fetch_timeseries(sid, days=days)
        if df.empty:
            print(f"  Keine Daten für {sid}.")
            continue
        upsert_measurements(df)
        print(f"  {len(df)} Datenpunkte geladen.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "timeseries":
        station_ids = sys.argv[2:] if len(sys.argv) > 2 else ["DEZ0472"]
        run_timeseries(station_ids, days=30)
    else:
        run_latest()
