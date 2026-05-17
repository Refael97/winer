from __future__ import annotations

import pandas as pd

from .patterns import normalized_implied_probs
from .scoring import stability_score


def _agg_result_counts(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("FTR").size()
    return pd.Series({"HomeWins": int(g.get("H", 0)), "Draws": int(g.get("D", 0)), "AwayWins": int(g.get("A", 0))})


def _build_table(df: pd.DataFrame, group_cols: list[str], odds_cols: tuple[str, str, str], odds_type: str) -> pd.DataFrame:
    grouped = df.groupby(group_cols)
    rows = []
    for key, sub in grouped:
        counts = _agg_result_counts(sub)
        games = len(sub)
        home, draw, away = odds_cols
        implied = normalized_implied_probs(sub[home], sub[draw], sub[away]).mean()
        row = {
            "OddsType": odds_type,
            "Games": games,
            "HomeWins": counts["HomeWins"],
            "Draws": counts["Draws"],
            "AwayWins": counts["AwayWins"],
            "HomeWinPct": counts["HomeWins"] / games,
            "DrawPct": counts["Draws"] / games,
            "AwayWinPct": counts["AwayWins"] / games,
            "LeaguesCount": sub["LeagueCode"].nunique(),
            "SeasonsCount": sub["Season"].nunique(),
            "ImpliedHomeProbability": implied["ImpliedHomeProbability"],
            "ImpliedDrawProbability": implied["ImpliedDrawProbability"],
            "ImpliedAwayProbability": implied["ImpliedAwayProbability"],
            "LeagueSeasonVariance": sub.groupby(["LeagueCode", "Season"])["FTR"].apply(lambda x: (x == "H").mean()).var(ddof=0) if len(sub) > 1 else 0,
        }
        if isinstance(key, tuple):
            for c, v in zip(group_cols, key):
                row[c] = v
        else:
            row[group_cols[0]] = key
        rows.append(row)
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    out["DifferenceFromImplied"] = out["HomeWinPct"] - out["ImpliedHomeProbability"]
    out["StabilityScore"] = stability_score(out, out["Games"].max(), 5, 7)
    return out


def build_home_umbrella_table(df: pd.DataFrame, odds_type: str, min_games: int) -> pd.DataFrame:
    home_col = f"{odds_type}HomeUmbrella"
    odds_cols = (f"{odds_type}HomeOdds", f"{odds_type}DrawOdds", f"{odds_type}AwayOdds")
    t = _build_table(df, [home_col], odds_cols, odds_type).rename(columns={home_col: "HomeOddsUmbrella", "HomeWinPct": "ActualHomeProbability"})
    t = t[t["Games"] >= min_games].sort_values(["StabilityScore", "Games"], ascending=[False, False])
    return t


def build_full_umbrella_table(df: pd.DataFrame, odds_type: str, min_games: int) -> pd.DataFrame:
    cols = [f"{odds_type}HomeUmbrella", f"{odds_type}DrawUmbrella", f"{odds_type}AwayUmbrella"]
    odds_cols = (f"{odds_type}HomeOdds", f"{odds_type}DrawOdds", f"{odds_type}AwayOdds")
    t = _build_table(df, cols, odds_cols, odds_type)
    t = t.rename(columns={cols[0]: "HomeOddsBucket", cols[1]: "DrawOddsBucket", cols[2]: "AwayOddsBucket"})
    return t[t["Games"] >= min_games].sort_values(["StabilityScore", "Games"], ascending=[False, False])


def build_exact_pattern_table(df: pd.DataFrame, odds_type: str, min_games: int) -> pd.DataFrame:
    cols = [f"{odds_type}HomeOdds", f"{odds_type}DrawOdds", f"{odds_type}AwayOdds"]
    t = _build_table(df.round(2), cols, cols, odds_type)
    t = t.rename(columns={"HomeWinPct": "HomeWinPct", "AwayWinPct": "AwayPct", cols[0]: "HomeOdds", cols[1]: "DrawOdds", cols[2]: "AwayOdds"})
    return t[t["Games"] >= min_games].sort_values(["StabilityScore", "Games"], ascending=[False, False])


def build_opening_closing_comparison(df: pd.DataFrame, min_games: int) -> pd.DataFrame:
    op = build_full_umbrella_table(df, "Opening", min_games).copy()
    cl = build_full_umbrella_table(df, "Closing", min_games).copy()
    keys = ["HomeOddsBucket", "DrawOddsBucket", "AwayOddsBucket"]
    merged = op.merge(cl, on=keys, suffixes=("_Opening", "_Closing"))
    if merged.empty:
        return merged
    merged["Pattern"] = merged[keys].astype(str).agg(" / ".join, axis=1)
    merged["WhichIsMoreStable"] = merged.apply(lambda r: "Opening" if r["StabilityScore_Opening"] >= r["StabilityScore_Closing"] else "Closing", axis=1)
    return merged[["Pattern", "Games_Opening", "HomeWinPct_Opening", "DrawPct_Opening", "AwayWinPct_Opening", "Games_Closing", "HomeWinPct_Closing", "DrawPct_Closing", "AwayWinPct_Closing", "WhichIsMoreStable"]].rename(columns={
        "Games_Opening": "OpeningGames", "HomeWinPct_Opening": "OpeningHomePct", "DrawPct_Opening": "OpeningDrawPct", "AwayWinPct_Opening": "OpeningAwayPct",
        "Games_Closing": "ClosingGames", "HomeWinPct_Closing": "ClosingHomePct", "DrawPct_Closing": "ClosingDrawPct", "AwayWinPct_Closing": "ClosingAwayPct",
    })
