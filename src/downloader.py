from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import requests

from .utils import SEASON_CODES, raw_data_dir

BASE_URL = "https://www.football-data.co.uk/mmz4281/{season}/{league}.csv"


@dataclass
class DownloadStatus:
    season: str
    league: str
    url: str
    path: Path
    status: str
    message: str = ""


def _download_file(url: str, destination: Path, timeout: int = 30) -> tuple[bool, str]:
    try:
        response = requests.get(url, timeout=timeout)
        if response.status_code != 200:
            return False, f"HTTP {response.status_code}"
        destination.write_bytes(response.content)
        return True, "Downloaded"
    except Exception as exc:
        return False, str(exc)


def download_data(seasons: Iterable[str], leagues: Iterable[str], refresh: bool = False) -> list[DownloadStatus]:
    statuses: list[DownloadStatus] = []
    root = raw_data_dir()
    for season in seasons:
        season_code = SEASON_CODES.get(season)
        if not season_code:
            continue
        for league in leagues:
            file_path = root / season_code / f"{league}.csv"
            file_path.parent.mkdir(parents=True, exist_ok=True)
            url = BASE_URL.format(season=season_code, league=league)
            if file_path.exists() and not refresh:
                statuses.append(DownloadStatus(season, league, url, file_path, "cached", "Using cached file"))
                continue
            ok, msg = _download_file(url, file_path)
            statuses.append(DownloadStatus(season, league, url, file_path, "success" if ok else "failed", msg))
    return statuses
