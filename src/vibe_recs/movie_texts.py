"""The text that describes a movie's vibe, to be turned into an embedding.

It is the movie's tags (tag genome, then the ones users gave it most) and the first paragraph
of its English Wikipedia article:

    Tags: horror, creepy, weird, ..., found footage, stalker, ...

    Creep is a 2014 American psychological horror film directed by Patrick Brice, ...
"""

import pandas as pd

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


def first_paragraph(lead: str) -> str:
    """The lead's first paragraph: genre, style and what the movie is about. The next ones
    are mostly release dates, box office and sequels."""
    return lead.strip().split("\n", 1)[0].strip()


def movie_text(genome_tags: list[str], user_tags: list[str], lead: str) -> str:
    """The movie's text from its tags and Wikipedia lead (empty if it has no article)."""
    # dict.fromkeys drops the tags that are in both lists and keeps the order.
    tags = list(dict.fromkeys(genome_tags + user_tags))
    parts = [f"Tags: {', '.join(tags)}"] if tags else []
    if lead:
        parts.append(first_paragraph(lead))
    return "\n\n".join(parts)
