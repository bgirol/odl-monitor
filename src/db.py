"""
PostgreSQL-Anbindung: Schema anlegen und Daten laden.
"""

import os
import psycopg2
import psycopg2.extras
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

DDL = """
CREATE TABLE IF NOT EXISTS stations (
    station_id      TEXT PRIMARY KEY,
    kenn            TEXT,
    plz             TEXT,
    name            TEXT NOT NULL,
    lat             DOUBLE PRECISION NOT NULL,
    lon             DOUBLE PRECISION NOT NULL,
    height_above_sea INTEGER,
    site_status     INTEGER,
    site_status_text TEXT
);

CREATE TABLE IF NOT EXISTS measurements (
    id              BIGSERIAL PRIMARY KEY,
    station_id      TEXT NOT NULL REFERENCES stations(station_id),
    timestamp       TIMESTAMPTZ NOT NULL,
    value_usvh      DOUBLE PRECISION,
    value_cosmic    DOUBLE PRECISION,
    value_terrestrial DOUBLE PRECISION,
    validated       INTEGER,
    UNIQUE (station_id, timestamp)
);

CREATE TABLE IF NOT EXISTS metadata (
    key             TEXT PRIMARY KEY,
    value           TEXT NOT NULL,
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_measurements_station_time
    ON measurements (station_id, timestamp DESC);
"""


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        dbname=os.getenv("DB_NAME", "odl"),
        user=os.getenv("DB_USER", "odl_user"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def init_schema():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(DDL)
    print("Schema angelegt.")


def upsert_stations(df: pd.DataFrame):
    cols = ["station_id", "kenn", "plz", "name", "lat", "lon",
            "height_above_sea", "site_status", "site_status_text"]
    rows = [tuple(r[c] for c in cols) for _, r in df[cols].iterrows()]

    sql = """
        INSERT INTO stations (station_id, kenn, plz, name, lat, lon,
                              height_above_sea, site_status, site_status_text)
        VALUES %s
        ON CONFLICT (station_id) DO UPDATE SET
            name             = EXCLUDED.name,
            site_status      = EXCLUDED.site_status,
            site_status_text = EXCLUDED.site_status_text
    """
    with get_connection() as conn, conn.cursor() as cur:
        psycopg2.extras.execute_values(cur, sql, rows)
    print(f"{len(rows)} Stationen upserted.")


def upsert_measurements(df: pd.DataFrame):
    cols = ["station_id", "timestamp", "value_usvh",
            "value_cosmic", "value_terrestrial", "validated"]

    # timestamp-Spalte sicherstellen
    df = df.copy()
    if "start_measure" in df.columns and "timestamp" not in df.columns:
        df["timestamp"] = pd.to_datetime(df["start_measure"])

    rows = [tuple(r[c] for c in cols) for _, r in df[cols].iterrows()]

    sql = """
        INSERT INTO measurements
            (station_id, timestamp, value_usvh, value_cosmic, value_terrestrial, validated)
        VALUES %s
        ON CONFLICT (station_id, timestamp) DO NOTHING
    """
    with get_connection() as conn, conn.cursor() as cur:
        psycopg2.extras.execute_values(cur, sql, rows)
    print(f"{len(rows)} Messwerte eingefügt (Duplikate ignoriert).")


def upsert_metadata(entries: dict):
    rows = [(k, v) for k, v in entries.items()]
    sql = """
        INSERT INTO metadata (key, value)
        VALUES %s
        ON CONFLICT (key) DO UPDATE SET
            value      = EXCLUDED.value,
            updated_at = NOW()
    """
    with get_connection() as conn, conn.cursor() as cur:
        psycopg2.extras.execute_values(cur, sql, rows)


if __name__ == "__main__":
    init_schema()
    print("Datenbank initialisiert.")
