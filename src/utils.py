from __future__ import annotations

from pathlib import Path

LEAGUE_NAMES = {
    "E0": "English Premier League",
    "SP1": "Spanish La Liga",
    "D1": "German Bundesliga",
    "I1": "Italian Serie A",
    "F1": "French Ligue 1",
}

SEASON_CODES = {
    "2019/20": "1920",
    "2020/21": "2021",
    "2021/22": "2122",
    "2022/23": "2223",
    "2023/24": "2324",
    "2024/25": "2425",
    "2025/26": "2526",
}

DEFAULT_LEAGUES = list(LEAGUE_NAMES.keys())
DEFAULT_SEASONS = list(SEASON_CODES.keys())


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def raw_data_dir() -> Path:
    path = project_root() / "data" / "raw"
    path.mkdir(parents=True, exist_ok=True)
    return path


def processed_data_dir() -> Path:
    path = project_root() / "data" / "processed"
    path.mkdir(parents=True, exist_ok=True)
    return path


def bucket_round(value: float, bucket_size: float) -> float:
    return round(round(value / bucket_size) * bucket_size, 2)
