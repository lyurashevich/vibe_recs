"""The text that describes a movie's vibe, to be turned into an embedding.

It is the movie's tags: the tag genome ones first, then the ones users gave it most, then its
TMDB keywords:

    horror, creepy, weird, ..., found footage, stalker, ..., animal mask, pseudo-documentary, ...
"""

import json

import pandas as pd

from vibe_recs.config import get_settings
from vibe_recs.movielens import load_genome_scores, load_genome_tags, load_user_tags


def top_genome_tags(n: int = 15) -> pd.Series:
    """The n tags that fit each movie best by the tag genome: movieId -> ["horror", ...]."""
    scores = load_genome_scores()
    names = load_genome_tags().set_index("tagId").tag
    # Sorting once and taking the first n rows of every movie keeps each movie's best first.
    top = scores.sort_values("relevance", ascending=False).groupby("movieId").head(n)
    return top.assign(tag=top.tagId.map(names)).groupby("movieId").tag.agg(list)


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


def movie_text(genome_tags: list[str], user_tags: list[str], tmdb_keywords: list[str]) -> str:
    """The movie's text from its tags and keywords."""
    # dict.fromkeys drops the tags that are in more than one list and keeps the order.
    return ", ".join(dict.fromkeys(genome_tags + user_tags + tmdb_keywords))


def movie_texts() -> pd.Series:
    """The texts of all tag genome movies: movieId -> "horror, creepy, ..."."""
    genome_tags = top_genome_tags()
    user_tags = frequent_user_tags()
    tmdb_keywords = load_tmdb_keywords()
    texts = {
        movie_id: movie_text(tags, user_tags.get(movie_id, []), tmdb_keywords.get(movie_id, []))
        for movie_id, tags in genome_tags.items()
    }
    return pd.Series(texts, name="text")
