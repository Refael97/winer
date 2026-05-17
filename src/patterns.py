from __future__ import annotations

import pandas as pd

from .utils import bucket_round


def _odds_cols(odds_type: str) -> tuple[str, str, str]:
    if odds_type == "Opening":
        return "OpeningHomeOdds", "OpeningDrawOdds", "OpeningAwayOdds"
    return "ClosingHomeOdds", "ClosingDrawOdds", "ClosingAwayOdds"


def add_pattern_columns(df: pd.DataFrame, bucket_size: float = 0.1) -> pd.DataFrame:
    out = df.copy()
    for prefix, cols in {
        "Opening": ("OpeningHomeOdds", "OpeningDrawOdds", "OpeningAwayOdds"),
        "Closing": ("ClosingHomeOdds", "ClosingDrawOdds", "ClosingAwayOdds"),
    }.items():
        h, d, a = cols
        out[f"{prefix}HomeUmbrella"] = out[h].apply(lambda x: bucket_round(x, bucket_size))
        out[f"{prefix}DrawUmbrella"] = out[d].apply(lambda x: bucket_round(x, bucket_size))
        out[f"{prefix}AwayUmbrella"] = out[a].apply(lambda x: bucket_round(x, bucket_size))
        out[f"{prefix}ExactPattern"] = out[[h, d, a]].round(2).astype(str).agg(" / ".join, axis=1)
    return out


def normalized_implied_probs(home: pd.Series, draw: pd.Series, away: pd.Series) -> pd.DataFrame:
    hr = 1 / home
    dr = 1 / draw
    ar = 1 / away
    tot = hr + dr + ar
    return pd.DataFrame({"ImpliedHomeProbability": hr / tot, "ImpliedDrawProbability": dr / tot, "ImpliedAwayProbability": ar / tot})
