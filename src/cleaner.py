from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from .utils import LEAGUE_NAMES, SEASON_CODES

REQUIRED_COLS = ["Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR", "AvgH", "AvgD", "AvgA", "AvgCH", "AvgCD", "AvgCA"]
ODDS_COLS = ["AvgH", "AvgD", "AvgA", "AvgCH", "AvgCD", "AvgCA"]


def load_and_clean_data(raw_root: Path, seasons: Iterable[str], leagues: Iterable[str]) -> pd.DataFrame:
    frames = []
    for season in seasons:
        code = SEASON_CODES[season]
        for league in leagues:
            path = raw_root / code / f"{league}.csv"
            if not path.exists():
                continue
            try:
                df = pd.read_csv(path)
            except Exception:
                continue
            missing = [c for c in REQUIRED_COLS if c not in df.columns]
            if missing:
                continue
            subset = df[REQUIRED_COLS].copy()
            subset["Season"] = season
            subset["LeagueCode"] = league
            subset["LeagueName"] = LEAGUE_NAMES.get(league, league)
            frames.append(subset)

    if not frames:
        return pd.DataFrame()

    data = pd.concat(frames, ignore_index=True)
    data = data[data["FTR"].isin(["H", "D", "A"])].copy()
    for col in ODDS_COLS:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=ODDS_COLS)

    data["Date"] = pd.to_datetime(data["Date"], errors="coerce", dayfirst=True)
    data = data.dropna(subset=["Date"])

    data["OpeningHomeOdds"] = data["AvgH"]
    data["OpeningDrawOdds"] = data["AvgD"]
    data["OpeningAwayOdds"] = data["AvgA"]
    data["ClosingHomeOdds"] = data["AvgCH"]
    data["ClosingDrawOdds"] = data["AvgCD"]
    data["ClosingAwayOdds"] = data["AvgCA"]
    data["FinalScore"] = data["FTHG"].astype(str) + "-" + data["FTAG"].astype(str)
    return data.sort_values("Date").reset_index(drop=True)
