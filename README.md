# Beijing PM2.5 Dashboard

Interactive dashboard that shows when, where and under what weather conditions PM2.5 air pollution was worst at 12 Beijing monitoring stations between March 2013 and February 2017.

Built with Streamlit and Plotly for the CCS3133 Information Visualization group project.

## Features

**Sidebar filters** (apply to every chart): station, season, year.

**Alerts tab**
- Station × month heat map of the share of days above the alert threshold (75 or 150 µg/m³, chosen on the tab)
- Stations ranked by share of days above 75 and above 150 µg/m³
- Daily PM2.5 line with a 30-day average and the 75 and 150 µg/m³ lines
- Share of days in each HJ 633-2012 pollution level by month, in the official level colours

**Weather tab** (hourly, measured readings only)
- Median PM2.5 by wind-speed band, one line per season
- Wind-direction polar bar chart, split by wind below and above 2 m/s
- Dew point vs PM2.5 density chart for a chosen season

## Data

| File | Rows | Content |
|---|---|---|
| `data/beijing_daily.csv` | 17,532 | One row per station and day. Daily means use measured hours only; a day needs at least 20 measured hours to get a mean. |
| `data/beijing_clean.parquet` | 420,768 | Hourly readings after cleaning (gaps of up to 3 hours interpolated and flagged). |

Source: Chen, S. (2017). *Beijing Multi-Site Air Quality* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5RK5G (CC BY 4.0).
Pollution levels, breakpoints and colours follow HJ 633-2012.

## Run locally

```bash
git clone https://github.com/Maralbyek/beijing-pm25-dashboard.git
cd beijing-pm25-dashboard
pip install -r requirements.txt
streamlit run app.py
```

Python 3.10 or newer is recommended.

## Deploy on Streamlit Community Cloud

1. This repository is already public on GitHub.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Choose **New app**, select this repository, set the main file to `app.py`, then **Deploy**.

## Project structure

```
app.py                  Dashboard code (data loading, filters, all charts)
requirements.txt        Pinned dependencies
.streamlit/config.toml  Theme settings
data/                   Cleaned datasets (add beijing_daily.csv + beijing_clean.parquet)
```

## Tech stack

Streamlit 1.68.0, Plotly 7.2.0, pandas 3.0.6, pyarrow 26.0.1.

## Course

CCS3133 Information Visualization, group project (dashboard and report).
