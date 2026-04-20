"""
Interaktive Karte aller ODL-Messstationen mit folium.
Farbe = aktueller Messwert, rote Marker = Anomalien (optional).
"""

import pandas as pd
import folium
from folium.plugins import MarkerCluster


def value_to_color(value: float) -> str:
    """Messwert in Farbe umwandeln (grün → gelb → rot)."""
    if pd.isna(value):
        return "#aaaaaa"
    if value < 0.08:
        return "#2ecc71"   # grün: normal
    elif value < 0.15:
        return "#f39c12"   # orange: erhöht
    else:
        return "#e74c3c"   # rot: auffällig


def build_map(df: pd.DataFrame, output_path: str = "data/odl_map.html"):
    """
    df erwartet Spalten: station_id, name, lat, lon, value_usvh
    Optional: anomaly (bool)
    """
    m = folium.Map(location=[51.2, 10.4], zoom_start=6, tiles="CartoDB positron")
    cluster = MarkerCluster(name="Messstationen").add_to(m)

    for _, row in df.iterrows():
        color = value_to_color(row["value_usvh"])
        is_anomaly = row.get("anomaly", False)

        popup_text = (
            f"<b>{row['name']}</b><br>"
            f"ID: {row['station_id']}<br>"
            f"Wert: {row['value_usvh']:.3f} µSv/h<br>"
            f"{'⚠ Anomalie' if is_anomaly else 'Normal'}"
        )

        folium.CircleMarker(
            location=[row["lat"], row["lon"]],
            radius=5 if not is_anomaly else 8,
            color="#8b1a1a" if is_anomaly else color,
            fill=True,
            fill_color=color,
            fill_opacity=0.8,
            popup=folium.Popup(popup_text, max_width=200),
            tooltip=row["name"],
        ).add_to(cluster)

    # Legende
    legend_html = """
    <div style="position: fixed; bottom: 30px; left: 30px; z-index: 1000;
                background: white; padding: 10px; border-radius: 5px;
                border: 1px solid #ccc; font-size: 12px;">
        <b>ODL-Messwert (µSv/h)</b><br>
        <span style="color:#2ecc71">●</span> &lt; 0,08 — normal<br>
        <span style="color:#f39c12">●</span> 0,08–0,15 — erhöht<br>
        <span style="color:#e74c3c">●</span> &gt; 0,15 — auffällig<br>
        <span style="color:#8b1a1a">●</span> Anomalie (Isolation Forest)
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    m.save(output_path)
    print(f"Karte gespeichert: {output_path}")
    return m


if __name__ == "__main__":
    df = pd.read_csv("data/stations_latest.csv")
    build_map(df)
