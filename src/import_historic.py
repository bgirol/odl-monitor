"""
Importiert historische ODL-Tagesmittelwerte (ZIP-Dateien vom BfS) in PostgreSQL.
Format: PLZ|Ortsname|Datum|Wert
"""

import zipfile
import io
import os
import pandas as pd
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

HISTORIC_DIR = "data/historic"

DDL_DAILY = """
CREATE TABLE IF NOT EXISTS measurements_daily (
    id          BIGSERIAL PRIMARY KEY,
    plz         TEXT NOT NULL,
    name        TEXT NOT NULL,
    date        DATE NOT NULL,
    value_usvh  DOUBLE PRECISION,
    UNIQUE (plz, date)
);
CREATE INDEX IF NOT EXISTS idx_daily_plz_date ON measurements_daily (plz, date);
CREATE INDEX IF NOT EXISTS idx_daily_name ON measurements_daily (name);
"""


def get_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", 5432)),
        dbname=os.getenv("DB_NAME", "odl"),
        user=os.getenv("DB_USER", "odl_user"),
        password=os.getenv("DB_PASSWORD", ""),
    )


def init_daily_table():
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(DDL_DAILY)
    print("Tabelle measurements_daily angelegt.")


def import_zip(zip_path: str):
    with zipfile.ZipFile(zip_path) as z:
        dat_name = [n for n in z.namelist() if n.endswith(".dat")][0]
        with z.open(dat_name) as f:
            content = f.read().decode("utf-8", errors="replace")

    rows = []
    for line in content.strip().splitlines():
        parts = line.strip().split("|")
        if len(parts) != 4:
            continue
        plz, name, date_str, value_str = parts
        try:
            value = float(value_str)
        except ValueError:
            value = None
        rows.append((plz.strip(), name.strip(), date_str.strip(), value))

    sql = """
        INSERT INTO measurements_daily (plz, name, date, value_usvh)
        VALUES %s
        ON CONFLICT (plz, date) DO NOTHING
    """
    with get_connection() as conn, conn.cursor() as cur:
        psycopg2.extras.execute_values(cur, sql, rows, page_size=1000)

    print(f"  {len(rows)} Datensätze aus {os.path.basename(zip_path)} importiert.")
    return len(rows)


if __name__ == "__main__":
    init_daily_table()

    total = 0
    for fname in sorted(os.listdir(HISTORIC_DIR)):
        if fname.endswith(".zip"):
            path = os.path.join(HISTORIC_DIR, fname)
            print(f"Importiere {fname}...")
            total += import_zip(path)

    print(f"\nFertig. {total} Datensätze gesamt importiert.")
