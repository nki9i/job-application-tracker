"""
Streamlit dashboard for Job Application Tracker.
Run: streamlit run dashboard.py
"""
import sqlite3
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Job Tracker", page_icon="📊", layout="wide")

STATUS_COLORS = {
    "applied":   "#3B82F6",
    "interview": "#F59E0B",
    "offer":     "#10B981",
    "rejected":  "#EF4444",
}


@st.cache_data(ttl=30)
def load_data():
    conn = sqlite3.connect("applications.db")
    df = pd.read_sql("SELECT * FROM applications ORDER BY date DESC", conn)
    conn.close()
    return df


st.title("📊 Job Application Tracker")

df = load_data()

if df.empty:
    st.warning("No applications yet. Run `python tracker.py` first.")
    st.stop()

# ── KPI row ──────────────────────────────────────────────────────────────────
counts = df["status"].value_counts()
cols = st.columns(4)
for col, status in zip(cols, ["applied", "interview", "offer", "rejected"]):
    col.metric(status.title(), counts.get(status, 0))

st.divider()

# ── Status breakdown ─────────────────────────────────────────────────────────
col1, col2 = st.columns(2)

with col1:
    st.subheader("Status Breakdown")
    st.bar_chart(counts)

with col2:
    st.subheader("Applications Over Time")
    timeline = df.groupby("date").size().rename("count")
    st.line_chart(timeline)

# ── Filters + table ──────────────────────────────────────────────────────────
st.subheader("All Applications")

status_filter = st.multiselect(
    "Filter by status",
    options=df["status"].unique().tolist(),
    default=df["status"].unique().tolist(),
)

filtered = df[df["status"].isin(status_filter)]
st.dataframe(
    filtered[["date", "company", "role", "status", "subject"]],
    use_container_width=True,
    hide_index=True,
)

st.caption(f"Showing {len(filtered)} of {len(df)} applications")
