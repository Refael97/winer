from __future__ import annotations

import numpy as np
import pandas as pd


def stability_score(df: pd.DataFrame, max_games: int, max_leagues: int, max_seasons: int) -> pd.Series:
    sample_score = np.minimum(df["Games"] / max(max_games, 1), 1.0) * 30
    league_score = np.minimum(df["LeaguesCount"] / max(max_leagues, 1), 1.0) * 20
    season_score = np.minimum(df["SeasonsCount"] / max(max_seasons, 1), 1.0) * 20

    implied_dev = (df["HomeWinPct"] - df["ImpliedHomeProbability"]).abs()
    if "ImpliedDrawProbability" in df.columns:
        implied_dev += (df["DrawPct"] - df["ImpliedDrawProbability"]).abs()
        implied_dev += (df["AwayWinPct"] - df["ImpliedAwayProbability"]).abs()
    deviation_score = (1 - np.minimum(implied_dev / 1.5, 1.0)) * 20

    variance = df.get("LeagueSeasonVariance", pd.Series(0, index=df.index))
    consistency_score = (1 - np.minimum(variance / 0.05, 1.0)) * 10

    return (sample_score + league_score + season_score + deviation_score + consistency_score).round(2)
