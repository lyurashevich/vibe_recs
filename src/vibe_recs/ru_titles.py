"""Russian titles for catalog movies, from data/tmdb_ru_titles.jsonl
(see scripts/fetch_tmdb_ru_titles.py)."""

import json

import pandas as pd

from vibe_recs.config import get_settings


def load_ru_titles() -> pd.Series:
    """The Russian titles from data/tmdb_ru_titles.jsonl: movieId -> "Криминальное чтиво".
    Movies with no Russian translation (ru_title null) are left out."""
    titles = {}
    with (get_settings().data_dir / "tmdb_ru_titles.jsonl").open(encoding="utf-8") as file:
        for line in file:
            movie = json.loads(line)
            if movie["ru_title"]:
                titles[movie["movieId"]] = movie["ru_title"]
    return pd.Series(titles, name="ru_title")
