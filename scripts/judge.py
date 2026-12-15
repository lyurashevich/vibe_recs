"""Sanity-check the search with an LLM-as-judge: for several movies, an LLM scores how well the
top recommendations match the vibe (0..2, higher is better). No hand-made test set needed."""

from vibe_recs.cli import find_movies
from vibe_recs.embeddings import load_embeddings
from vibe_recs.judge import JudgeError, judge
from vibe_recs.movie_texts import movie_texts
from vibe_recs.movielens import load_movies
from vibe_recs.search import similar_movies

QUERIES = [
    "creep 2014",
    "amelie",
    "cargo 200",
    "toy story 1995",
    "the shining 1980",
    "pulp fiction 1994",
    "the matrix 1999",
    "fight club 1999",
    "eternal sunshine",
    "pan's labyrinth",
    "the grand budapest hotel 2014",
    "the godfather 1972",
    "spirited away",
    "no country for old men",
    "la la land 2016",
]
TOP = 8


def main() -> None:
    embeddings = load_embeddings()
    texts = movie_texts()
    movies = load_movies().set_index("movieId").loc[embeddings.index].reset_index()
    titles = movies.set_index("movieId").title

    scored = []
    print(f"average vibe score 0..2 (judged over top {TOP}):\n")
    for query in QUERIES:
        found = find_movies(movies, query)
        if len(found) != 1:
            print(f"  ? '{query}' matched {len(found)} movies, skipped")
            continue
        movie_id = int(found.iloc[0].movieId)
        ids = list(similar_movies(embeddings, movie_id, TOP).index)
        candidates = [(titles[i], texts[i]) for i in ids]
        try:
            scores, _ = judge(titles[movie_id], texts[movie_id], candidates)
        except JudgeError as error:
            print(f"  ? judge failed for {query}: {error.message}")
            continue
        mean = sum(scores) / len(scores)
        scored.append(mean)
        print(f"{titles[movie_id]:<44} {mean:.2f}")

    if scored:
        print(f"\nmean {sum(scored) / len(scored):.2f} over {len(scored)} movies")


if __name__ == "__main__":
    main()
