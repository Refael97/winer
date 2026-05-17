from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

import pandas as pd

from .patterns import normalized_implied_probs
from .utils import bucket_round


@dataclass(frozen=True)
class CheckerInputs:
    home_odds: float
    draw_odds: float
    away_odds: float
    bucket_size: float
    min_sample: int = 30


def _odds_columns(odds_type: str) -> tuple[str, str, str]:
    if odds_type == "Opening":
        return "OpeningHomeOdds", "OpeningDrawOdds", "OpeningAwayOdds"
    return "ClosingHomeOdds", "ClosingDrawOdds", "ClosingAwayOdds"


def _umbrella_columns(odds_type: str) -> tuple[str, str, str]:
    if odds_type == "Opening":
        return "OpeningHomeUmbrella", "OpeningDrawUmbrella", "OpeningAwayUmbrella"
    return "ClosingHomeUmbrella", "ClosingDrawUmbrella", "ClosingAwayUmbrella"


def _result_probs(df: pd.DataFrame) -> dict[str, float]:
    if df.empty:
        return {"HomePct": 0.0, "DrawPct": 0.0, "AwayPct": 0.0}
    n = len(df)
    return {
        "HomePct": float((df["FTR"] == "H").sum() / n),
        "DrawPct": float((df["FTR"] == "D").sum() / n),
        "AwayPct": float((df["FTR"] == "A").sum() / n),
    }


def _summarize_subset(label: str, df: pd.DataFrame, odds_type: str) -> dict[str, object]:
    probs = _result_probs(df)
    row: dict[str, object] = {
        "Evidence": label,
        "OddsType": odds_type,
        "Games": int(len(df)),
        "HomeWins": int((df["FTR"] == "H").sum()) if not df.empty else 0,
        "Draws": int((df["FTR"] == "D").sum()) if not df.empty else 0,
        "AwayWins": int((df["FTR"] == "A").sum()) if not df.empty else 0,
        "HomePct": probs["HomePct"],
        "DrawPct": probs["DrawPct"],
        "AwayPct": probs["AwayPct"],
        "LeaguesCount": int(df["LeagueCode"].nunique()) if not df.empty else 0,
        "SeasonsCount": int(df["Season"].nunique()) if not df.empty else 0,
    }
    return row


def _input_implied_probs(inputs: CheckerInputs) -> dict[str, float]:
    implied = normalized_implied_probs(
        pd.Series([inputs.home_odds]),
        pd.Series([inputs.draw_odds]),
        pd.Series([inputs.away_odds]),
    ).iloc[0]
    return {
        "HomePct": float(implied["ImpliedHomeProbability"]),
        "DrawPct": float(implied["ImpliedDrawProbability"]),
        "AwayPct": float(implied["ImpliedAwayProbability"]),
    }


def _weighted_estimate(evidence_rows: Iterable[dict[str, object]], implied: dict[str, float], min_sample: int) -> tuple[dict[str, float], list[dict[str, object]]]:
    """Blend historical evidence with the market-implied baseline.

    This is not a prediction recommendation. It is a conservative statistical estimate:
    exact matches and full Home/Draw/Away buckets get more weight than broad home-only buckets,
    but small samples are prevented from dominating the result.
    """
    specificity = {
        "Exact odds match": 3.0,
        "Full odds umbrella": 2.0,
        "Home odds umbrella": 1.0,
    }

    weighted_sources: list[dict[str, object]] = []
    totals = {"HomePct": 0.0, "DrawPct": 0.0, "AwayPct": 0.0}
    total_weight = 0.0

    for row in evidence_rows:
        games = int(row["Games"])
        if games <= 0:
            continue
        label = str(row["Evidence"])
        sample_factor = min(1.0, games / max(1, min_sample))
        weight = math.log1p(games) * specificity.get(label, 1.0) * sample_factor
        weighted_sources.append({"Evidence": label, "Games": games, "Weight": round(weight, 4)})
        total_weight += weight
        for key in totals:
            totals[key] += float(row[key]) * weight

    # Keep the market-implied probability as a baseline, especially when historical samples are small.
    implied_weight = math.log1p(max(1, min_sample)) * 1.25
    weighted_sources.append({"Evidence": "Normalized implied probability", "Games": "baseline", "Weight": round(implied_weight, 4)})
    total_weight += implied_weight
    for key in totals:
        totals[key] += implied[key] * implied_weight

    estimate = {key: totals[key] / total_weight for key in totals}
    return estimate, weighted_sources


def _confidence(exact_games: int, full_games: int, home_games: int, min_sample: int) -> str:
    if exact_games >= min_sample or full_games >= min_sample * 2:
        return "High"
    if full_games >= min_sample or home_games >= min_sample * 3:
        return "Medium"
    return "Low"


def check_match_odds(df: pd.DataFrame, odds_type: str, inputs: CheckerInputs) -> dict[str, object]:
    h_col, d_col, a_col = _odds_columns(odds_type)
    h_umb, d_umb, a_umb = _umbrella_columns(odds_type)

    home_bucket = bucket_round(inputs.home_odds, inputs.bucket_size)
    draw_bucket = bucket_round(inputs.draw_odds, inputs.bucket_size)
    away_bucket = bucket_round(inputs.away_odds, inputs.bucket_size)

    exact = df[
        (df[h_col].round(2) == round(inputs.home_odds, 2))
        & (df[d_col].round(2) == round(inputs.draw_odds, 2))
        & (df[a_col].round(2) == round(inputs.away_odds, 2))
    ]
    full = df[(df[h_umb] == home_bucket) & (df[d_umb] == draw_bucket) & (df[a_umb] == away_bucket)]
    home_only = df[df[h_umb] == home_bucket]

    evidence = [
        _summarize_subset("Exact odds match", exact, odds_type),
        _summarize_subset("Full odds umbrella", full, odds_type),
        _summarize_subset("Home odds umbrella", home_only, odds_type),
    ]
    implied = _input_implied_probs(inputs)
    estimate, weights = _weighted_estimate(evidence, implied, inputs.min_sample)

    return {
        "odds_type": odds_type,
        "input_home_bucket": home_bucket,
        "input_draw_bucket": draw_bucket,
        "input_away_bucket": away_bucket,
        "confidence": _confidence(len(exact), len(full), len(home_only), inputs.min_sample),
        "estimated_probabilities": estimate,
        "implied_probabilities": implied,
        "evidence_table": pd.DataFrame(evidence),
        "weights_table": pd.DataFrame(weights),
        "matches": full if not full.empty else home_only,
    }
