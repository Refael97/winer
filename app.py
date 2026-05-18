from __future__ import annotations

import pandas as pd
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
from src.stat_checker import CheckerInputs, check_match_odds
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
    analysis_type = st.selectbox(
        "Analysis type",
        [
            "Match odds statistical checker",
            "Home odds umbrella",
            "Full odds umbrella",
            "Exact odds pattern",
            "Opening vs Closing comparison",
        ],
        index=0,
    )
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

if analysis_type == "Match odds statistical checker":
    st.subheader("Match odds statistical checker")
    st.caption(
        "Enter match odds and the checker will estimate Home / Draw / Away percentages from similar historical odds patterns. "
        "It does not return a final result and it does not provide betting advice."
    )

    input_col1, input_col2, input_col3, input_col4 = st.columns(4)
    with input_col1:
        input_home_odds = st.number_input("Home win odds", min_value=1.01, value=1.80, step=0.01, format="%.2f")
    with input_col2:
        input_draw_odds = st.number_input("Draw odds", min_value=1.01, value=3.50, step=0.01, format="%.2f")
    with input_col3:
        input_away_odds = st.number_input("Away win odds", min_value=1.01, value=4.20, step=0.01, format="%.2f")
    with input_col4:
        checker_odds_type = st.selectbox("Checker odds type", ["Opening", "Closing"], index=1)

    inputs = CheckerInputs(
        home_odds=input_home_odds,
        draw_odds=input_draw_odds,
        away_odds=input_away_odds,
        bucket_size=bucket_size,
        min_sample=int(min_games),
    )
    result = check_match_odds(data, checker_odds_type, inputs)

    est = result["estimated_probabilities"]
    implied = result["implied_probabilities"]

    st.markdown(
        f"Input bucket: **{result['input_home_bucket']:.2f} / {result['input_draw_bucket']:.2f} / {result['input_away_bucket']:.2f}** "
        f"| Confidence: **{result['confidence']}**"
    )

    p1, p2, p3 = st.columns(3)
    p1.metric("Estimated home win", f"{est['HomePct'] * 100:.1f}%", f"Market implied {implied['HomePct'] * 100:.1f}%")
    p2.metric("Estimated draw", f"{est['DrawPct'] * 100:.1f}%", f"Market implied {implied['DrawPct'] * 100:.1f}%")
    p3.metric("Estimated away win", f"{est['AwayPct'] * 100:.1f}%", f"Market implied {implied['AwayPct'] * 100:.1f}%")

    prob_table = pd.DataFrame(
        [
            {"Outcome": "Home win", "EstimatedPct": est["HomePct"], "MarketImpliedPct": implied["HomePct"]},
            {"Outcome": "Draw", "EstimatedPct": est["DrawPct"], "MarketImpliedPct": implied["DrawPct"]},
            {"Outcome": "Away win", "EstimatedPct": est["AwayPct"], "MarketImpliedPct": implied["AwayPct"]},
        ]
    )
    st.bar_chart(prob_table.set_index("Outcome")[["EstimatedPct", "MarketImpliedPct"]])

    st.subheader("Historical evidence used")
    evidence = result["evidence_table"].copy()
    for col in ["HomePct", "DrawPct", "AwayPct"]:
        evidence[col] = (evidence[col] * 100).round(2)
    st.dataframe(evidence, use_container_width=True)

    with st.expander("How the estimate was blended"):
        st.write(
            "The estimate blends exact historical matches, full odds bucket matches, home-odds-only bucket matches, "
            "and the normalized implied market probability. Exact matches receive the highest weight, but small samples are limited."
        )
        st.dataframe(result["weights_table"], use_container_width=True)

    st.subheader("Similar historical matches")
    matches = result["matches"]
    drill_cols = [
        "Date",
        "Season",
        "LeagueName",
        "HomeTeam",
        "AwayTeam",
        "FinalScore",
        "FTR",
        "OpeningHomeOdds",
        "OpeningDrawOdds",
        "OpeningAwayOdds",
        "ClosingHomeOdds",
        "ClosingDrawOdds",
        "ClosingAwayOdds",
    ]
    st.dataframe(matches[drill_cols], use_container_width=True)
    st.download_button("Export similar matches to CSV", data=matches.to_csv(index=False), file_name="similar_matches.csv")
    st.stop()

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
    table = tables[0] if len(tables) == 1 else pd.concat(tables, ignore_index=True)

st.subheader("Analytics table")
if table.empty:
    st.warning(
        "No patterns found for the current filters. Try lowering Minimum games, selecting more seasons, "
        "or switching from Full odds umbrella to Home odds umbrella."
    )
else:
    st.dataframe(table, use_container_width=True)

st.download_button("Export current table to CSV", data=table.to_csv(index=False), file_name="analytics_table.csv")
st.download_button("Export full cleaned dataset to CSV", data=data.to_csv(index=False), file_name="cleaned_dataset.csv")

if analysis_type != "Opening vs Closing comparison" and not table.empty:
    st.subheader("Pattern drill-down")
    try:
        parsed_home = float(home_filter)
    except ValueError:
        st.error("Specific home odds umbrella must be a valid number, for example 1.80.")
        st.stop()
    subset = data[(data["OpeningHomeUmbrella"] == parsed_home) | (data["ClosingHomeUmbrella"] == parsed_home)]
    st.write(f"Matches in home odds umbrella selection ({parsed_home:.2f})")
    drill_cols = ["Date", "Season", "LeagueName", "HomeTeam", "AwayTeam", "FinalScore", "FTR", "OpeningHomeOdds", "OpeningDrawOdds", "OpeningAwayOdds", "ClosingHomeOdds", "ClosingDrawOdds", "ClosingAwayOdds"]
    st.dataframe(subset[drill_cols], use_container_width=True)
    st.download_button("Export selected pattern matches to CSV", data=subset.to_csv(index=False), file_name="pattern_matches.csv")
