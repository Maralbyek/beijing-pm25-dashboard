"""Beijing PM2.5 dashboard (CCS3133 Information Visualization project).

Data: Beijing Multi-Site Air Quality (Chen, 2017), cleaned by the team.
Daily charts read data/beijing_daily.csv; hourly charts read data/beijing_clean.parquet.
Levels and colours follow HJ 633-2012; the 75 and 150 ug/m3 lines follow the report.
"""
import io
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
SEASONS = ["Spring", "Summer", "Autumn", "Winter"]
LEVELS = ["Excellent", "Good", "Lightly polluted", "Moderately polluted",
          "Heavily polluted", "Severely polluted"]
LEVEL_COLORS = {"Excellent": "#00E400", "Good": "#FFFF00", "Lightly polluted": "#FF7E00",
                "Moderately polluted": "#FF0000", "Heavily polluted": "#99004C",
                "Severely polluted": "#7E0023"}
COMPASS = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
INK, MUTED, BLUE, RED = "#1B2430", "#6B7686", "#1F4E79", "#B3261E"
SEASON_COLORS = {"Spring": "#5B8E4A", "Summer": "#D98E04", "Autumn": "#A4532B", "Winter": "#1F4E79"}

st.set_page_config(page_title="Beijing PM2.5 dashboard", page_icon="🌫️", layout="wide")


def data_source(name: str):
    """Return the data file, from data/ or, if it is not there, from data/data.zip."""
    path = DATA / name
    if path.exists():
        return path
    archive = DATA / "data.zip"
    if archive.exists():
        with zipfile.ZipFile(archive) as z:
            member = next(n for n in z.namelist() if n.endswith(name))
            return io.BytesIO(z.read(member))
    raise FileNotFoundError(name)



# ----------------------------------------------------------------- data
@st.cache_data(show_spinner="Loading daily data...")
def load_daily() -> pd.DataFrame:
    df = pd.read_csv(data_source("beijing_daily.csv"), parse_dates=["date"])
    df["month_name"] = pd.Categorical(df["month_name"], MONTHS, ordered=True)
    df["season"] = pd.Categorical(df["season"], SEASONS, ordered=True)
    return df


@st.cache_data(show_spinner="Loading hourly data...")
def load_hourly() -> pd.DataFrame:
    cols = ["station", "year", "month", "season", "PM2.5", "DEWP", "wd", "WSPM",
            "pm25_interpolated"]
    df = pd.read_parquet(data_source("beijing_clean.parquet"), columns=cols)
    df["station"] = df["station"].astype(str)
    df["season"] = df["season"].astype(str)
    df["wd"] = df["wd"].astype(str)
    return df


def style(fig, height=360, **kw):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10),
                      font=dict(color=INK, size=13), paper_bgcolor="white",
                      plot_bgcolor="white", legend=dict(orientation="h", y=-0.2), **kw)
    return fig


def need(df, what):
    if df.empty:
        st.info(f"No data for this selection ({what}). Widen the filters in the sidebar.")
        return False
    return True


# -------------------------------------------------------------- filters
try:
    daily = load_daily()
    hourly = load_hourly()
except FileNotFoundError:
    st.error("Data files not found. Put beijing_daily.csv and beijing_clean.parquet "
             "(or data.zip containing them) in the data/ folder next to app.py.")
    st.stop()

stations_all = sorted(daily["station"].unique())
years_all = sorted(daily["year"].unique())

with st.sidebar:
    st.header("Filters")
    stations = st.multiselect("Station", stations_all, default=stations_all)
    seasons = st.multiselect("Season", SEASONS, default=SEASONS)
    years = st.multiselect("Year", years_all, default=years_all)
    st.caption("Data run 1 Mar 2013 to 28 Feb 2017, so 2013 and 2017 are partial years.")

f = daily[daily["station"].isin(stations) & daily["season"].isin(seasons)
          & daily["year"].isin(years)]
valid = f.dropna(subset=["pm25_mean"])

h = hourly[hourly["station"].isin(stations) & hourly["season"].isin(seasons)
           & hourly["year"].isin(years)]
h = h[(h["pm25_interpolated"] == False)].dropna(subset=["PM2.5"])  # noqa: E712 measured hours only

# ----------------------------------------------------------------- head
st.title("What drives PM2.5 in Beijing?")
st.markdown("Daily PM2.5 at 12 monitoring stations, March 2013 to February 2017. "
            "Use the filters on the left; every chart responds.")

if not need(valid, "no valid station-days"):
    st.stop()

tab_alerts, tab_weather = st.tabs(["Alerts", "Weather"])

# --------------------------------------------------------- tab 1: alerts
with tab_alerts:
    threshold = st.radio("Alert threshold (µg/m³ daily mean)", [75, 150], horizontal=True,
                         help="75 = above 'Good' (HJ 633-2012). 150 = heavily polluted or worse. "
                              "Used by the KPIs and the heat map.")
    share = (valid["pm25_mean"] > threshold).mean() * 100
    worst = valid.groupby("station", observed=True)["pm25_mean"].apply(
        lambda s: (s > threshold).mean()).idxmax()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Station-days with a valid mean", f"{len(valid):,}")
    c2.metric(f"Days above {threshold} µg/m³", f"{share:.0f}%")
    c3.metric("Median daily PM2.5", f"{valid['pm25_mean'].median():.0f} µg/m³")
    c4.metric(f"Station with most days above {threshold}", worst)

    left, right = st.columns([3, 2])
    with left:
        st.subheader(f"Where and when days exceed {threshold} µg/m³")
        g = valid.assign(over=valid["pm25_mean"] > threshold)
        m = (g.groupby(["station", "month_name"], observed=True)["over"].mean().unstack()
             .reindex(columns=MONTHS) * 100)
        m = m.loc[m.mean(axis=1).sort_values(ascending=False).index]
        fig = go.Figure(go.Heatmap(z=m.values, x=m.columns, y=m.index, colorscale="YlOrRd",
                                   zmin=0, zmax=100, colorbar=dict(title="% of days"),
                                   hovertemplate="%{y}, %{x}<br>%{z:.0f}% of days<extra></extra>"))
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(style(fig, height=440), width="stretch")
        st.caption("Rows run from the most to the least polluted station.")
    with right:
        st.subheader("Stations ranked")
        s = valid.groupby("station", observed=True)["pm25_mean"].agg(
            over75=lambda x: (x > 75).mean() * 100, over150=lambda x: (x > 150).mean() * 100
        ).sort_values("over75")
        fig = go.Figure()
        fig.add_trace(go.Bar(y=s.index, x=s["over75"], orientation="h", name="Above 75",
                             marker_color="#E0A030"))
        fig.add_trace(go.Bar(y=s.index, x=s["over150"], orientation="h", name="Above 150",
                             marker_color=BLUE))
        fig.update_layout(barmode="group")
        fig.update_xaxes(title="% of valid days", gridcolor="#E6E9EE")
        st.plotly_chart(style(fig, height=440), width="stretch")
        st.caption("Share of valid days above each threshold.")

    st.subheader("Daily PM2.5 across the selected stations")
    ts = valid.groupby("date")["pm25_mean"].mean().reset_index()
    ts["roll"] = ts["pm25_mean"].rolling(30, min_periods=10, center=True).mean()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ts["date"], y=ts["pm25_mean"], mode="lines", name="Daily mean",
                             line=dict(color="#9DB4CC", width=1)))
    fig.add_trace(go.Scatter(x=ts["date"], y=ts["roll"], mode="lines", name="30-day average",
                             line=dict(color=BLUE, width=2.5)))
    for y in (75, 150):
        fig.add_hline(y=y, line=dict(color=RED, width=1.2, dash="dash" if y == 75 else "solid"),
                      annotation_text=f"{y} µg/m³", annotation_position="top left",
                      annotation_font_color=RED)
    fig.update_yaxes(title="PM2.5 (µg/m³)", gridcolor="#E6E9EE")
    st.plotly_chart(style(fig), width="stretch")

    st.subheader("Share of days by HJ 633-2012 level, by month")
    lv = valid[valid["pm25_level"].astype(str).isin(LEVELS)]
    if need(lv, "levels"):
        t = (lv.groupby(["month_name", "pm25_level"], observed=True).size().unstack(fill_value=0)
             .reindex(index=MONTHS, columns=LEVELS, fill_value=0))
        t = t.div(t.sum(axis=1).replace(0, np.nan), axis=0) * 100
        fig = go.Figure()
        for lvl in LEVELS:
            fig.add_trace(go.Bar(x=t.index, y=t[lvl], name=lvl, marker_color=LEVEL_COLORS[lvl],
                                 marker_line=dict(color="#555", width=0.4),
                                 hovertemplate="%{x}<br>" + lvl + ": %{y:.0f}%<extra></extra>"))
        fig.update_layout(barmode="stack")
        fig.update_yaxes(title="% of valid station-days", range=[0, 100], gridcolor="#E6E9EE")
        st.plotly_chart(style(fig), width="stretch")
        st.caption("Colours are the official HJ 633-2012 level colours.")

# -------------------------------------------------------- tab 2: weather
with tab_weather:
    st.caption("These charts use hourly readings that were measured, not interpolated. "
               "The 75 and 150 lines are for daily means, so they are not drawn here.")
    if need(h, "hourly PM2.5"):
        hh = h.dropna(subset=["WSPM"]).copy()

        st.subheader("PM2.5 falls as wind picks up")
        bins = [0, 1, 2, 3, 4, 6, 100]
        labels = ["0-1", "1-2", "2-3", "3-4", "4-6", "6+"]
        hh["band"] = pd.cut(hh["WSPM"], bins=bins, labels=labels, right=False)
        w = hh.groupby(["season", "band"], observed=True)["PM2.5"].median().reset_index()
        fig = go.Figure()
        for sea in SEASONS:
            d = w[w["season"] == sea]
            if not d.empty:
                fig.add_trace(go.Scatter(x=d["band"].astype(str), y=d["PM2.5"], mode="lines+markers",
                                         name=sea, line=dict(color=SEASON_COLORS[sea], width=2.5)))
        fig.update_xaxes(title="Wind speed (m/s)", categoryorder="array", categoryarray=labels)
        fig.update_yaxes(title="Median hourly PM2.5 (µg/m³)", gridcolor="#E6E9EE")
        st.plotly_chart(style(fig), width="stretch")

        a, b = st.columns(2)
        with a:
            st.subheader("Which wind directions carry dirty air")
            wd = hh[hh["wd"].isin(COMPASS)].copy()
            wd["speed"] = np.where(wd["WSPM"] < 2, "Wind below 2 m/s", "Wind 2 m/s or more")
            p = wd.groupby(["speed", "wd"])["PM2.5"].median().unstack().reindex(columns=COMPASS)
            fig = go.Figure()
            for name, col in [("Wind below 2 m/s", RED), ("Wind 2 m/s or more", BLUE)]:
                if name in p.index:
                    fig.add_trace(go.Barpolar(r=p.loc[name].values, theta=COMPASS, name=name,
                                              marker_color=col, opacity=0.7))
            fig.update_layout(polar=dict(
                angularaxis=dict(direction="clockwise", rotation=90,
                                 categoryarray=COMPASS, categoryorder="array"),
                radialaxis=dict(title="Median PM2.5 (µg/m³)", gridcolor="#E6E9EE")))
            st.plotly_chart(style(fig, height=440), width="stretch")
            st.caption("North is at the top. Direction is where the wind blows from.")
        with b:
            st.subheader("Humid air and PM2.5")
            sea = st.radio("Season for this chart", SEASONS, horizontal=True, index=3)
            d = hh[hh["season"] == sea].dropna(subset=["DEWP"])
            if need(d, sea):
                d = d[d["PM2.5"] <= d["PM2.5"].quantile(0.995)]
                fig = go.Figure(go.Histogram2d(x=d["DEWP"], y=d["PM2.5"], nbinsx=40, nbinsy=40,
                                               colorscale="Blues", colorbar=dict(title="Hours")))
                fig.update_xaxes(title="Dew point (°C)")
                fig.update_yaxes(title="Hourly PM2.5 (µg/m³)")
                st.plotly_chart(style(fig, height=400), width="stretch")
                st.caption("Top 0.5% of PM2.5 values are trimmed so the main pattern stays visible.")

st.divider()
st.caption("Source: Chen, S. (2017), Beijing Multi-Site Air Quality, UCI Machine Learning Repository "
           "(CC BY 4.0). Levels and colours: HJ 633-2012. Daily means need at least 20 measured hours.")
