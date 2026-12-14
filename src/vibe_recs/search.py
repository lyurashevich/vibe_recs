"""Similar movies by their vectors: the tag genome, the embeddings, or both together."""

import numpy as np
import pandas as pd


def similarities(vectors: pd.DataFrame, movie_id: int) -> pd.Series:
    """Cosine similarity of the movie's vector to every other movie's, by movieId.

    vectors is one row per movie (index movieId): load_genome_matrix() or load_embeddings().
    """
    values = vectors.to_numpy()
    # Subtract each column's average over all movies: a vector then says how the movie differs
    # from a typical one. Without it every movie shares the same base, and even unrelated movies
    # come out similar (about 0.6 with the genome, 0.8 with embeddings) instead of about 0.
    centered = values - values.mean(axis=0)
    # Scale every vector to length 1: then the dot product of two vectors is their cosine.
    unit = centered / np.linalg.norm(centered, axis=1, keepdims=True)
    target = unit[vectors.index.get_loc(movie_id)]
    return pd.Series(unit @ target, index=vectors.index).drop(movie_id)


def similar_movies(vectors: pd.DataFrame, movie_id: int, top_n: int = 10) -> pd.Series:
    """The top_n movies closest to the movie by its vectors: similarity by movieId, best first."""
    return similarities(vectors, movie_id).nlargest(top_n)


def hybrid_similar_movies(
    genome: pd.DataFrame,
    embeddings: pd.DataFrame,
    movie_id: int,
    genome_weight: float = 0.7,
    top_n: int = 10,
) -> pd.Series:
    """The top_n movies closest to the movie by the genome (mood, style) and the embeddings
    (format, subject) together: a weighted sum of the two scores, best first.

    The scores are z-scores: how many standard deviations a movie is above the average one.
    Genome similarities spread wider than embedding ones (std ~0.2 vs ~0.12), so a plain sum
    would let the genome decide almost alone.

    genome_weight 0.7: the genome tells the vibe more often, the embeddings add what it's about.
    With 0.5, Amelie's neighbours are mostly French romantic comedies rather than whimsical,
    stylized movies like Big Fish.
    """

    def z_scores(similarity: pd.Series) -> pd.Series:
        return (similarity - similarity.mean()) / similarity.std()

    by_genome = z_scores(similarities(genome, movie_id))
    by_embeddings = z_scores(similarities(embeddings, movie_id))
    score = genome_weight * by_genome + (1 - genome_weight) * by_embeddings
    return score.nlargest(top_n)
