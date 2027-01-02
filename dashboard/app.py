import altair as alt
import pandas as pd
import streamlit as st
from supabase import create_client

DRY = 1900  # l'ESP32 annaffia
WET = 900  # l'ESP32 si ferma


@st.cache_resource
def get_client():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_PUBLISHABLE_KEY"])


@st.cache_data(ttl=30)
def load_readings() -> pd.DataFrame:
    rows = (
        get_client()
        .table("readings")
        .select("plant_id,moisture,pump_on,created_at")
        .order("created_at", desc=True)
        .limit(1000)  # massimo di default dell'API Supabase
        .execute()
        .data
    )
    df = pd.DataFrame(rows)
    if not df.empty:
        df["created_at"] = pd.to_datetime(df["created_at"], format="ISO8601", utc=True)
    return df


@st.fragment(run_every="60s")
def live_view() -> None:
    try:
        df = load_readings()
    except Exception:
        st.error("Supabase non risponde. Controlla che il progetto non sia in pausa.")
        return
    if df.empty:
        st.info("Nessuna lettura. Accendi lo stack con i profili sim e live.")
        return

    plant = st.selectbox("Pianta", sorted(df["plant_id"].unique()))
    data = df[df["plant_id"] == plant].sort_values("created_at")
    last = data.iloc[-1]

    if last["moisture"] >= DRY:
        st.warning("Terra secca: da annaffiare")
    elif last["moisture"] <= WET:
        st.success("Terra bagnata")
    else:
        st.success("Terra ancora umida")

    left, right = st.columns(2)
    left.metric("Sensore (più alto = più secco)", int(last["moisture"]))
    right.metric("Pompa", "Accesa" if last["pump_on"] else "Spenta")
    when = last["created_at"].tz_convert("Europe/Rome")
    st.caption(f"Ultima lettura: {when:%d/%m %H:%M:%S}")

    line = (
        alt.Chart(data)
        .mark_line()
        .encode(
            x=alt.X("created_at:T", title=None),
            y=alt.Y("moisture:Q", title="Sensore"),
        )
    )
    limits = alt.Chart(pd.DataFrame({"y": [DRY, WET]})).mark_rule(strokeDash=[4, 4]).encode(y="y:Q")
    st.altair_chart(line + limits, width="stretch")


st.set_page_config(page_title="Hypoestes", page_icon="🌱")
st.title("Hypoestes")
live_view()
