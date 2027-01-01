"""
Groundwater Quality Dashboard (starter)

Install:  pip install streamlit pandas numpy plotly
Run:      streamlit run app.py

Upload a CSV with columns: well_id, date, lat, lon, EC, TDS, NO3, pH
or use the built-in demo data.
"""
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Groundwater Quality Dashboard", layout="wide")

# Guideline limits (WHO-style, adjust to the standard you want to use)
LIMITS = {
    "EC": (None, 1500),    # uS/cm
    "TDS": (None, 1000),   # mg/L
    "NO3": (None, 50),     # mg/L
    "pH": (6.5, 8.5),
}


@st.cache_data
def demo_data(n_wells=12, months=24, seed=42):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2024-01-01", periods=months, freq="MS")
    rows = []
    for w in range(1, n_wells + 1):
        lat = 32.0 + rng.uniform(-0.3, 0.3)
        lon = 52.0 + rng.uniform(-0.3, 0.3)
        base_tds = rng.uniform(400, 1100)
        for d in dates:
            tds = base_tds + rng.normal(0, 60)
            rows.append(
                {
                    "well_id": f"W{w:02d}",
                    "date": d,
                    "lat": lat,
                    "lon": lon,
                    "TDS": round(tds, 1),
                    "EC": round(tds * 1.55 + rng.normal(0, 40), 1),
                    "NO3": round(max(0, rng.normal(30, 18)), 1),
                    "pH": round(rng.normal(7.6, 0.5), 2),
                }
            )
    return pd.DataFrame(rows)


def flag_exceedances(df):
    out = df.copy()
    for p, (lo, hi) in LIMITS.items():
        bad = pd.Series(False, index=out.index)
        if lo is not None:
            bad |= out[p] < lo
        if hi is not None:
            bad |= out[p] > hi
        out[f"{p}_alert"] = bad
    alert_cols = [f"{p}_alert" for p in LIMITS]
    out["any_alert"] = out[alert_cols].any(axis=1)
    return out


st.title("Groundwater Quality Dashboard")

up = st.sidebar.file_uploader("Upload CSV", type="csv")
if up:
    df = pd.read_csv(up, parse_dates=["date"])
else:
    df = demo_data()
    st.sidebar.info("Showing demo data (synthetic).")

df = flag_exceedances(df)

param = st.sidebar.selectbox("Parameter", list(LIMITS.keys()))
wells = st.sidebar.multiselect(
    "Wells", sorted(df.well_id.unique()), default=sorted(df.well_id.unique())[:4]
)
view = df[df.well_id.isin(wells)]

c1, c2, c3 = st.columns(3)
c1.metric("Wells", df.well_id.nunique())
c2.metric("Measurements", len(df))
c3.metric("Exceedances", int(df.any_alert.sum()))

st.subheader(f"{param} over time")
fig = px.line(view, x="date", y=param, color="well_id", markers=True)
lo, hi = LIMITS[param]
if hi is not None:
    fig.add_hline(y=hi, line_dash="dash", line_color="red")
if lo is not None:
    fig.add_hline(y=lo, line_dash="dash", line_color="red")
st.plotly_chart(fig, use_container_width=True)

st.subheader("Latest status map")
latest = df.sort_values("date").groupby("well_id").tail(1)
latest["status"] = np.where(latest.any_alert, "Exceeds limit", "OK")
fig_map = px.scatter_mapbox(
    latest,
    lat="lat",
    lon="lon",
    color="status",
    hover_name="well_id",
    hover_data=["TDS", "EC", "NO3", "pH"],
    color_discrete_map={"OK": "green", "Exceeds limit": "red"},
    zoom=8,
    height=450,
)
fig_map.update_layout(mapbox_style="open-street-map", margin=dict(l=0, r=0, t=0, b=0))
st.plotly_chart(fig_map, use_container_width=True)

st.subheader("Exceedance records")
st.dataframe(df[df.any_alert].sort_values("date", ascending=False), use_container_width=True)
