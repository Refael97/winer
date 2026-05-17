from __future__ import annotations

import streamlit as st

from src.analytics import (
    build_exact_pattern_table,
    build_full_umbrella_table,
    build_home_umbrella_table,
    build_opening_closing_comparison,
)
from src.cleaner import load_and_clean_data
from src.downloader import download_data
from src.patterns import add_pattern_columns
from src.utils import DEFAULT_LEAGUES, DEFAULT_SEASONS, raw_data_dir

st.set_page_config(page_title="Football Odds Analyzer", layout="wide")
st.title("Football Odds Pattern Analyzer")
st.warning("This tool is for statistical research only. It does not provide betting advice.")

with st.sidebar:
    st.header("Controls")
    seasons = st.multiselect("Seasons", DEFAULT_SEASONS, default=DEFAULT_SEASONS)
    leagues = st.multiselect("Leagues", DEFAULT_LEAGUES, default=DEFAULT_LEAGUES)
    refresh = st.button("Refresh Data")
    odds_type = st.selectbox("Odds type", ["Opening", "Closing", "Both"], index=1)
    analysis_type = st.selectbox("Analysis type", ["Home odds umbrella", "Full odds umbrella", "Exact odds pattern", "Opening vs Closing comparison"], index=1)
    bucket_size = st.selectbox("Bucket size", [0.05, 0.10, 0.20], index=1)
    min_games = st.number_input("Minimum games", min_value=1, value=30)
    home_filter = st.text_input("Specific home odds umbrella (e.g. 1.80)", "1.80")

statuses = download_data(seasons, leagues, refresh=refresh)
with st.expander("Data download status"):
    st.dataframe([s.__dict__ for s in statuses], use_container_width=True)

data = load_and_clean_data(raw_data_dir(), seasons, leagues)
if data.empty:
    st.error("No valid data loaded.")
    st.stop()

data = add_pattern_columns(data, bucket_size)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total matches loaded", len(data))
c2.metric("Number of leagues", data["LeagueCode"].nunique())
c3.metric("Number of seasons", data["Season"].nunique())
c4.metric("Valid odds rows", len(data))

if analysis_type == "Opening vs Closing comparison":
    table = build_opening_closing_comparison(data, min_games)
else:
    selected = [odds_type] if odds_type != "Both" else ["Opening", "Closing"]
    tables = []
    for ot in selected:
        if analysis_type == "Home odds umbrella":
            t = build_home_umbrella_table(data, ot, min_games)
        elif analysis_type == "Full odds umbrella":
            t = build_full_umbrella_table(data, ot, min_games)
        else:
            t = build_exact_pattern_table(data, ot, min_games)
        tables.append(t)
    table = tables[0] if len(tables) == 1 else __import__("pandas").concat(tables, ignore_index=True)

st.subheader("Analytics table")
st.dataframe(table, use_container_width=True)
st.download_button("Export current table to CSV", data=table.to_csv(index=False), file_name="analytics_table.csv")
st.download_button("Export full cleaned dataset to CSV", data=data.to_csv(index=False), file_name="cleaned_dataset.csv")

if analysis_type != "Opening vs Closing comparison" and not table.empty:
    st.subheader("Pattern drill-down")
    parsed_home = float(home_filter)
    subset = data[(data["OpeningHomeUmbrella"] == parsed_home) | (data["ClosingHomeUmbrella"] == parsed_home)]
    st.write(f"Matches in 1.80 umbrella-like selection ({parsed_home:.2f})")
    drill_cols = ["Date", "Season", "LeagueName", "HomeTeam", "AwayTeam", "FinalScore", "FTR", "OpeningHomeOdds", "OpeningDrawOdds", "OpeningAwayOdds", "ClosingHomeOdds", "ClosingDrawOdds", "ClosingAwayOdds"]
    st.dataframe(subset[drill_cols], use_container_width=True)
    st.download_button("Export selected pattern matches to CSV", data=subset.to_csv(index=False), file_name="pattern_matches.csv")
