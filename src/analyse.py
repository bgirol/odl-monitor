"""
Zeitreihenanalyse und Anomalieerkennung für ODL-Messdaten.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest


def load_timeseries_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["timestamp"])
    return df.sort_values("timestamp").reset_index(drop=True)


def detect_anomalies(df: pd.DataFrame, contamination: float = 0.02) -> pd.DataFrame:
    """
    Isolation Forest auf value_usvh anwenden.
    contamination: erwarteter Anteil Ausreißer (2% als Startwert)
    """
    df = df.copy()
    values = df[["value_usvh"]].dropna()

    model = IsolationForest(contamination=contamination, random_state=42)
    df.loc[values.index, "anomaly"] = model.fit_predict(values)
    df["anomaly"] = df["anomaly"].map({1: False, -1: True})
    return df


def seasonal_pattern(df: pd.DataFrame) -> pd.DataFrame:
    """Monatsdurchschnitt berechnen — Radon-Anstieg im Winter sichtbar machen."""
    df = df.copy()
    df["month"] = df["timestamp"].dt.month
    return df.groupby("month")["value_usvh"].mean().reset_index()


def plot_timeseries(df: pd.DataFrame, station_name: str = "", output_path: str = None):
    fig, ax = plt.subplots(figsize=(14, 4))

    normal = df[df["anomaly"] == False] if "anomaly" in df.columns else df
    anomalies = df[df["anomaly"] == True] if "anomaly" in df.columns else pd.DataFrame()

    ax.plot(normal["timestamp"], normal["value_usvh"],
            linewidth=0.8, color="#1a5276", label="Messwert (µSv/h)")

    if not anomalies.empty:
        ax.scatter(anomalies["timestamp"], anomalies["value_usvh"],
                   color="#8b1a1a", s=20, zorder=5, label="Anomalie")

    ax.set_title(f"ODL-Zeitreihe — {station_name}", fontsize=12)
    ax.set_xlabel("Datum")
    ax.set_ylabel("µSv/h")
    ax.legend()
    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150)
        print(f"Gespeichert: {output_path}")
    else:
        plt.show()
    plt.close()


def plot_seasonal(monthly: pd.DataFrame, station_name: str = "", output_path: str = None):
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(monthly["month"], monthly["value_usvh"], color="#1a5276")
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(["Jan", "Feb", "Mär", "Apr", "Mai", "Jun",
                         "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"])
    ax.set_title(f"Saisonales Muster — {station_name}", fontsize=12)
    ax.set_ylabel("Ø µSv/h")
    plt.tight_layout()

    if output_path:
        plt.savefig(output_path, dpi=150)
        print(f"Gespeichert: {output_path}")
    else:
        plt.show()
    plt.close()


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "data/timeseries_DEZ0472.csv"

    df = load_timeseries_csv(path)
    print(f"{len(df)} Datenpunkte geladen.")

    df = detect_anomalies(df)
    n_anomalies = df["anomaly"].sum()
    print(f"Anomalien erkannt: {n_anomalies} ({n_anomalies/len(df)*100:.1f}%)")

    plot_timeseries(df, station_name=path, output_path="data/timeseries.png")

    monthly = seasonal_pattern(df)
    plot_seasonal(monthly, station_name=path, output_path="data/seasonal.png")
