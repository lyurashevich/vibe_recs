"""Reading the MovieLens 25M dataset (data/ml-25m, see README.txt there)."""

from pathlib import Path

import pandas as pd

from vibe_recs.config import get_settings


def dataset_dir() -> Path:
    return get_settings().data_dir / "ml-25m"


def load_movies() -> pd.DataFrame:
    """movieId, title ("Creep (2014)"), genres ("Horror|Thriller")."""
    return pd.read_csv(dataset_dir() / "movies.csv")


def load_links() -> pd.DataFrame:
    """movieId, imdbId (2428170 for "tt2428170"), tmdbId (<NA> for some movies)."""
    # "Int64" (capital I) is an integer column that can have gaps: with the default int64 the
    # gaps would turn the whole column into floats (250574.0).
    return pd.read_csv(dataset_dir() / "links.csv", dtype={"tmdbId": "Int64"})


def load_genome_tags() -> pd.DataFrame:
    """tagId, tag: the 1128 tags of the tag genome."""
    return pd.read_csv(dataset_dir() / "genome-tags.csv")


def load_genome_scores() -> pd.DataFrame:
    """movieId, tagId, relevance (0..1): how well each tag fits each movie.

    15.6 million rows, so the columns get small types: ~110 MB in memory instead of ~370 MB.
    """
    return pd.read_csv(
        dataset_dir() / "genome-scores.csv",
        dtype={"movieId": "int32", "tagId": "int16", "relevance": "float32"},
    )


def load_user_tags() -> pd.DataFrame:
    """userId, movieId, tag, timestamp: free-form tags that users gave movies."""
    return pd.read_csv(dataset_dir() / "tags.csv")


def load_genome_matrix() -> pd.DataFrame:
    """The tag genome as a table: one row per movie (index movieId), one column per tagId.

    Each row is the movie described by 1128 numbers, i.e. a vector we can compare.
    """
    return load_genome_scores().pivot(index="movieId", columns="tagId", values="relevance")
