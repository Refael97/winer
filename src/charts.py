from __future__ import annotations

import plotly.express as px
import pandas as pd


def distribution_chart(home: float, draw: float, away: float, title: str):
    d = pd.DataFrame({"Result": ["Home", "Draw", "Away"], "Probability": [home, draw, away]})
    return px.bar(d, x="Result", y="Probability", title=title)


def pattern_frequency_chart(df: pd.DataFrame, pattern_col: str):
    top = df[pattern_col].value_counts().head(20).reset_index()
    top.columns = [pattern_col, "Games"]
    return px.bar(top, x=pattern_col, y="Games", title="Top pattern frequencies")


def breakdown_chart(df: pd.DataFrame, col: str, title: str):
    counts = df[col].value_counts().reset_index()
    counts.columns = [col, "Games"]
    return px.bar(counts, x=col, y="Games", title=title)
