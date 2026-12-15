"""Reading the MovieLens 32M dataset (data/ml-32m, see README.txt there)."""

from pathlib import Path

import pandas as pd

from vibe_recs.config import get_settings


def dataset_dir() -> Path:
    return get_settings().data_dir / "ml-32m"


def load_movies() -> pd.DataFrame:
    """movieId, title ("Creep (2014)"), genres ("Horror|Thriller")."""
    return pd.read_csv(dataset_dir() / "movies.csv")


def load_links() -> pd.DataFrame:
    """movieId, imdbId (2428170 for "tt2428170"), tmdbId (<NA> for some movies)."""
    # "Int64" (capital I) is an integer column that can have gaps: with the default int64 the
    # gaps would turn the whole column into floats (250574.0).
    return pd.read_csv(dataset_dir() / "links.csv", dtype={"tmdbId": "Int64"})


def load_user_tags() -> pd.DataFrame:
    """userId, movieId, tag, timestamp: free-form tags that users gave movies."""
    return pd.read_csv(dataset_dir() / "tags.csv")
