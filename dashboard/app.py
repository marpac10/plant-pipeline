import altair as alt
import pandas as pd
import streamlit as st
from supabase import create_client

DRY = 1900  # l'ESP32 annaffia
WET = 900  # l'ESP32 si ferma
NAMES = {"hypoestes-sim": "Hypoestes (simulata)", "hypoestes": "Hypoestes"}
RANGES = {"Ultima ora": 1, "Ultime 24 ore": 24, "Tutto": None}
GREEN, PINK = "#3F8F5F", "#C2457A"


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
        # 100% = appena annaffiata, 0% = soglia di annaffiatura
        df["water"] = ((DRY - df["moisture"]) / (DRY - WET) * 100).clip(0, 100).round()
    return df


def ago(when: pd.Timestamp) -> str:
    minutes = int((pd.Timestamp.now(tz="UTC") - when).total_seconds() // 60)
    if minutes < 1:
        return "adesso"
    if minutes < 60:
        return f"{minutes} min fa"
    if minutes < 1440:
        return f"{minutes // 60} h fa"
    return f"{minutes // 1440} g fa"


def chart(data: pd.DataFrame) -> alt.LayerChart:
    base = alt.Chart(data).encode(
        x=alt.X("created_at:T", title=None, axis=alt.Axis(format="%H:%M", tickCount=6))
    )
    y = alt.Y("water:Q", title="Acqua disponibile (%)", scale=alt.Scale(domain=[0, 100]))
    tooltip = [
        alt.Tooltip("created_at:T", title="Ora", format="%d/%m %H:%M"),
        alt.Tooltip("water:Q", title="Acqua (%)"),
        alt.Tooltip("moisture:Q", title="Valore sensore"),
    ]
    area = base.mark_area(color=GREEN, opacity=0.25, line={"color": GREEN}).encode(
        y=y, tooltip=tooltip
    )
    pump = (
        base.transform_filter("datum.pump_on")
        .mark_point(color=PINK, filled=True, size=60)
        .encode(y=y, tooltip=tooltip)
    )
    return (area + pump).properties(height=300)


@st.fragment(run_every="60s")
def live_view() -> None:
    try:
        df = load_readings()
    except Exception:
        st.error("I dati non sono raggiungibili. Controlla che Supabase non sia in pausa.")
        return
    if df.empty:
        st.info("Ancora nessuna lettura. Accendi la pipeline sul PC.")
        return

    plants = sorted(df["plant_id"].unique())
    plant = plants[0]
    if len(plants) > 1:
        plant = st.selectbox("Pianta", plants, format_func=lambda p: NAMES.get(p, p))
    else:
        st.caption(NAMES.get(plant, plant))
    data = df[df["plant_id"] == plant].sort_values("created_at")
    last = data.iloc[-1]

    if pd.Timestamp.now(tz="UTC") - last["created_at"] > pd.Timedelta(minutes=30):
        st.warning("Dati fermi: il PC o il sensore potrebbero essere spenti.", icon="⏸️")
    elif last["moisture"] >= DRY:
        st.error("Ha sete: è ora di annaffiare.", icon="🥀")
    elif last["moisture"] <= WET:
        st.success("Appena annaffiata, sta benissimo.", icon="💧")
    else:
        st.success("Sta bene, la terra è ancora umida.", icon="🌿")

    with st.container(horizontal=True):  # affiancate anche su telefono
        st.metric("Acqua", f"{last['water']:.0f}%", border=True)
        st.metric("Irrigazione", "In corso" if last["pump_on"] else "Ferma", border=True)
        st.metric("Aggiornata", ago(last["created_at"]), border=True)

    st.subheader("Andamento")
    choice = st.segmented_control(
        "Periodo", list(RANGES), default="Tutto", label_visibility="collapsed"
    )
    hours = RANGES.get(choice)
    if hours:
        data = data[data["created_at"] >= last["created_at"] - pd.Timedelta(hours=hours)]
    st.altair_chart(chart(data), width="stretch")
    st.caption("A 0% parte l'irrigazione. I punti rosa indicano la pompa accesa.")


st.set_page_config(page_title="La mia Hypoestes", page_icon="🌱")
st.title("La mia Hypoestes")
live_view()
