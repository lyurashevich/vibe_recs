"""The vibe-recs command: movies with a vibe similar to the one you name.

uv run vibe-recs creep
uv run vibe-recs "creep 2014" --top 20
uv run vibe-recs "creep 2014" --wish "scarier, and no humour"
"""

import argparse
import re

import pandas as pd

from vibe_recs.embeddings import load_embeddings
from vibe_recs.llm import AllProvidersFailed
from vibe_recs.movie_texts import movie_texts
from vibe_recs.movielens import load_movies
from vibe_recs.ru_titles import load_ru_titles
from vibe_recs.search import similar_movies
from vibe_recs.wishes import Candidate, pick_for_wish

# "Creep (2014)" -> name "Creep", year "2014".
_YEAR = re.compile(r"^(?P<name>.*?)\s*\((?P<year>\d{4})\)\s*$")
# MovieLens moves articles to the end: "Shining, The" is "The Shining".
_ARTICLE = re.compile(r"^(?P<rest>.*), (?P<article>The|A|An)$")
# A title the user half-remembers, pinned by its year: "house bunny 2008".
_QUERY_YEAR = re.compile(r"^(?P<rest>.*?)\s+(?P<year>\d{4})$")
# At least one Cyrillic letter: the query is Russian, so match Russian titles.
_CYRILLIC = re.compile(r"[А-Яа-яЁё]")


def readable_names(titles: pd.Series) -> pd.DataFrame:
    """name ("the shining") and year ("1980") of each title, in lower case, for matching."""
    parts = titles.str.extract(_YEAR)
    names = parts.name.fillna(titles).str.replace(_ARTICLE, r"\g<article> \g<rest>", regex=True)
    return pd.DataFrame({"name": names.str.lower(), "year": parts.year.fillna("")})


def find_movies(movies: pd.DataFrame, query: str) -> pd.DataFrame:
    """The movies whose title is the query ("creep", "creep 2014", "the shining"), or, if none
    is, the movies whose title has it ("shining" finds "Shining, The" and "Shining Through")."""
    query = query.lower().strip()
    names = readable_names(movies.title)
    exact = (names.name == query) | (names.name + " " + names.year == query)
    if exact.any():
        return movies[exact]
    # A trailing year narrows a title we only have part of: "house bunny 2008" finds
    # "House Bunny, The (2008)", whose name reads "the house bunny", not "house bunny".
    if year_match := _QUERY_YEAR.match(query):
        rest, year = year_match.group("rest"), year_match.group("year")
        by_year = (names.year == year) & names.name.str.contains(rest, regex=False)
        if by_year.any():
            return movies[by_year]
    contains = names.name.str.contains(query, regex=False) | movies.title.str.lower().str.contains(
        query, regex=False
    )
    return movies[contains]


def find_movies_ru(movies: pd.DataFrame, ru_titles: pd.Series, query: str) -> pd.DataFrame:
    """The movies whose Russian title is the query ("криминальное чтиво"), or, if none is,
    whose Russian title contains it. Only movies that have a Russian title can match."""
    query = query.lower().strip()
    names = ru_titles.str.lower()
    if (exact := names == query).any():
        chosen = names.index[exact]
    else:
        chosen = names.index[names.str.contains(query, regex=False)]
    return movies[movies.movieId.isin(chosen)]


def title_of(movie_id: int, english: str, ru_titles: pd.Series | None) -> str:
    """The Russian title with the year ("Криминальное чтиво (1994)") when the query was
    Russian and we have one, else the English title as MovieLens gives it."""
    if ru_titles is None or movie_id not in ru_titles.index:
        return english
    year = match.group("year") if (match := _YEAR.match(english)) else ""
    return f"{ru_titles[movie_id]} ({year})" if year else ru_titles[movie_id]


def main() -> None:
    parser = argparse.ArgumentParser(description="Movies with a vibe similar to the one you name.")
    parser.add_argument(
        "title", nargs="+", help='a movie title, with its year if need be: "creep 2014"'
    )
    parser.add_argument("--top", type=int, default=10, help="how many movies to show (10)")
    parser.add_argument(
        "--wish",
        help='what you want on top of the vibe ("scarier"); an LLM picks from the similar movies',
    )
    args = parser.parse_args()

    embeddings = load_embeddings()
    # Only movies we have text (and so a vector) for are in the catalog.
    movies = load_movies().set_index("movieId").loc[embeddings.index].reset_index()
    query = " ".join(args.title)
    # A Russian query matches Russian titles; an English one keeps the old path.
    ru_titles = load_ru_titles() if _CYRILLIC.search(query) else None
    if ru_titles is not None:
        found = find_movies_ru(movies, ru_titles, query)
    else:
        found = find_movies(movies, query)
    if found.empty:
        print("No such movie among the ones we know (the ones we have tags or keywords for).")
        return
    if len(found) > 1:
        print("Several movies match, name one of them more exactly (e.g. with its year):")
        for row in found.head(20).itertuples():
            if ru_titles is not None:
                print(f"  {ru_titles[row.movieId]} / {row.title}")
            else:
                print(f"  {row.title}")
        return

    movie = found.iloc[0]
    by_id = movies.set_index("movieId")
    if args.wish:
        recommend_for_wish(embeddings, movie, by_id, ru_titles, args)
        return
    print(f"Like {title_of(int(movie.movieId), movie.title, ru_titles)}:\n")
    similar = similar_movies(embeddings, int(movie.movieId), args.top)
    for rank, movie_id in enumerate(similar.index, start=1):
        title = title_of(movie_id, by_id.title[movie_id], ru_titles)
        print(f"{rank:>3}. {title}  ({by_id.genres[movie_id].replace('|', ', ')})")


def recommend_for_wish(embeddings, movie, by_id, ru_titles, args) -> None:
    """Ask the LLM to pick, among the similar movies, the ones that fit the wish."""
    texts = movie_texts()
    # Give the LLM a wide net (50), let it pick the args.top that fit the wish best.
    found = similar_movies(embeddings, int(movie.movieId), 50)
    candidates = [Candidate(mid, by_id.title[mid], texts[mid]) for mid in found.index]
    print(f'Like {title_of(int(movie.movieId), movie.title, ru_titles)}, but "{args.wish}":\n')
    try:
        picks, model = pick_for_wish(
            movie.title, texts[int(movie.movieId)], args.wish, candidates, args.top
        )
    except AllProvidersFailed as error:
        print(error)
        print("\nSet an LLM key in .env (see .env.example) to use wishes.")
        return
    if not picks:
        print("The LLM returned nothing usable. Try again, or another model in .env.")
        return
    for rank, pick in enumerate(picks, start=1):
        genres = by_id.genres[pick.movie_id].replace("|", ", ")
        title = title_of(pick.movie_id, pick.title, ru_titles)
        print(f"{rank:>3}. {title}  ({genres})")
        print(f"     {pick.why}")
    print(f"\nchosen by {model}")
