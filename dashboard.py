import os
import pandas as pd
import requests
import streamlit as st
from streamlit_autorefresh import st_autorefresh

API_URL = os.getenv("API_URL", "http://api:8000")
st.set_page_config(page_title="Predictive Maintenance", page_icon="🏭", layout="wide")
st.title("🏭 Predictive Maintenance Dashboard")
st.caption("Live simulated equipment telemetry · failure prediction within the next 24 hours")
st_autorefresh(interval=3000, key="refresh")

try:
    response = requests.get(f"{API_URL}/metrics?limit=150", timeout=3)
    response.raise_for_status()
    data = response.json()
except requests.RequestException:
    st.error("Cannot reach prediction API. Check that the API container is running.")
    st.stop()

if not data:
    st.info("Waiting for sensor readings from the simulator…")
    st.stop()

df = pd.DataFrame(data)
latest = df.iloc[0]
c1, c2, c3 = st.columns(3)
c1.metric("Equipment reporting", df["equipment_id"].nunique())
c2.metric("Latest failure probability", f"{latest['failure_probability']:.1%}")
c3.metric("Active alerts in recent readings", int(df["alert"].sum()))

st.subheader(f"Latest reading · {latest['equipment_id']}")
cols = st.columns(5)
for col, metric, label, unit in zip(
    cols, ["temperature", "vibration", "pressure", "rpm", "current"],
    ["Temperature", "Vibration", "Pressure", "RPM", "Current"],
    ["°C", "mm/s", "bar", "rpm", "A"]
):
    value = latest.get(metric)
    col.metric(label, "—" if pd.isna(value) else f"{value:.2f} {unit}")

risk = float(latest["failure_probability"])
if risk >= 0.7:
    st.error(f"⚠️ HIGH RISK — predicted failure probability {risk:.1%}. Inspect equipment.")
else:
    st.success(f"Normal risk — predicted failure probability {risk:.1%}.")

st.subheader("Failure probability over recent readings")
chart = df.iloc[::-1].copy()
chart["failure_probability"] = chart["failure_probability"] * 100
st.line_chart(chart.set_index("timestamp")["failure_probability"])
st.subheader("Recent sensor readings and alerts")
st.dataframe(df[["timestamp", "equipment_id", "temperature", "vibration",
                 "pressure", "rpm", "current", "failure_probability", "alert"]],
             use_container_width=True, hide_index=True)
st.caption("Demo note: the bundled model uses synthetic labeled data. Replace it with validated plant history before operational use.")
