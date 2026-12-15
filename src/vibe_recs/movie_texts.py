"""The text that describes a movie's vibe, to be turned into an embedding.

It is the movie's tags: the ones users gave it most, then its TMDB keywords:

    found footage, stalker, creepy, ..., animal mask, pseudo-documentary, ...

A movie with neither user tags nor keywords has no text, so it is left out of the catalog.
"""

import json

import pandas as pd

from vibe_recs.config import get_settings
from vibe_recs.movielens import load_movies, load_user_tags


def frequent_user_tags(min_users: int = 2, n: int = 15) -> pd.Series:
    """Tags that at least min_users people gave each movie, most given first, up to n:
    movieId -> ["found footage", ...]. Tags only one person gave are mostly noise."""
    tags = load_user_tags().dropna(subset=["tag"])
    tags["tag"] = tags.tag.str.lower().str.strip()
    users = tags.groupby(["movieId", "tag"]).userId.nunique().rename("users").reset_index()
    users = users[users.users >= min_users].sort_values(
        ["movieId", "users"], ascending=[True, False]
    )
    return users.groupby("movieId").head(n).groupby("movieId").tag.agg(list)


def load_tmdb_keywords() -> pd.Series:
    """The TMDB keywords from data/tmdb_keywords.jsonl (see scripts/fetch_tmdb_keywords.py):
    movieId -> ["psychopath", "stalker", ...]. Movies with no keywords are left out."""
    keywords = {}
    with (get_settings().data_dir / "tmdb_keywords.jsonl").open(encoding="utf-8") as file:
        for line in file:
            movie = json.loads(line)
            # "duringcreditsstinger", "aftercreditsstinger": a scene in or after the credits.
            names = [k for k in movie["keywords"] or [] if not k.endswith("creditsstinger")]
            if names:
                keywords[movie["movieId"]] = names
    return pd.Series(keywords, name="keywords")


def movie_text(user_tags: list[str], tmdb_keywords: list[str]) -> str:
    """The movie's text from its tags and keywords."""
    # dict.fromkeys drops the tags that are in both lists and keeps the order.
    return ", ".join(dict.fromkeys(user_tags + tmdb_keywords))


def movie_texts() -> pd.Series:
    """The texts of every movie that has any tags or keywords: movieId -> "found footage, ...".

    Movies with no text at all are left out, so they never become the catalog.
    """
    user_tags = frequent_user_tags()
    tmdb_keywords = load_tmdb_keywords()
    catalog = set(load_movies().movieId)
    movie_ids = (set(user_tags.index) | set(tmdb_keywords.index)) & catalog
    texts = {
        movie_id: text
        for movie_id in movie_ids
        if (text := movie_text(user_tags.get(movie_id, []), tmdb_keywords.get(movie_id, [])))
    }
    return pd.Series(texts, name="text")
