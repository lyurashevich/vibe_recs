"""Compare the search methods with an LLM-as-judge: for several movies, an LLM scores how well the
top recommendations from the tag genome, the embeddings and their hybrid match the vibe. Prints the
average vibe score (0..2) per method — higher is better. No hand-made test set needed."""

from vibe_recs.cli import find_movies
from vibe_recs.embeddings import load_embeddings
from vibe_recs.judge import JudgeError, judge
from vibe_recs.movie_texts import movie_texts
from vibe_recs.movielens import load_genome_matrix, load_movies
from vibe_recs.search import hybrid_similar_movies, similar_movies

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
    genome = load_genome_matrix()
    embeddings = load_embeddings()
    texts = movie_texts()
    movies = load_movies().set_index("movieId").loc[genome.index].reset_index()
    titles = movies.set_index("movieId").title

    def top_ids(method: str, movie_id: int) -> list[int]:
        if method == "genome":
            return list(similar_movies(genome, movie_id, TOP).index)
        if method == "embeddings":
            return list(similar_movies(embeddings, movie_id, TOP).index)
        return list(hybrid_similar_movies(genome, embeddings, movie_id, top_n=TOP).index)

    methods = ["genome", "embeddings", "hybrid"]
    totals: dict[str, list[float]] = {m: [] for m in methods}
    print(f"average vibe score 0..2 (judged over top {TOP}):\n")
    print(f"{'movie':<22}" + "".join(f"{m:>12}" for m in methods))
    for query in QUERIES:
        found = find_movies(movies, query)
        if len(found) != 1:
            print(f"  ? '{query}' matched {len(found)} movies, skipped")
            continue
        movie_id = int(found.iloc[0].movieId)
        ref_tags = texts[movie_id]
        row = {}
        for method in methods:
            ids = top_ids(method, movie_id)
            candidates = [(titles[i], texts[i]) for i in ids]
            try:
                scores, _ = judge(titles[movie_id], ref_tags, candidates)
            except JudgeError as error:
                print(f"  ? judge failed for {query}/{method}: {error.message}")
                continue
            mean = sum(scores) / len(scores)
            row[method] = mean
            totals[method].append(mean)
        cells = "".join(f"{row.get(m, float('nan')):>12.2f}" for m in methods)
        print(f"{titles[movie_id]:<22}{cells}")

    print(
        f"\n{'mean':<22}"
        + "".join(f"{(sum(v) / len(v) if v else float('nan')):>12.2f}" for v in totals.values())
    )


if __name__ == "__main__":
    main()
