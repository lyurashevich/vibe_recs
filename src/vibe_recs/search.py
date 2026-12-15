"""Similar movies by their embedding vectors: cosine similarity on centered vectors."""

import numpy as np
import pandas as pd


def similarities(vectors: pd.DataFrame, movie_id: int) -> pd.Series:
    """Cosine similarity of the movie's vector to every other movie's, by movieId.

    vectors is one row per movie (index movieId), from load_embeddings().
    """
    values = vectors.to_numpy()
    # Subtract each column's average over all movies: a vector then says how the movie differs
    # from a typical one. Without it every movie shares the same base, and even unrelated movies
    # come out similar (about 0.8 with these embeddings) instead of about 0.
    centered = values - values.mean(axis=0)
    # Scale every vector to length 1: then the dot product of two vectors is their cosine.
    unit = centered / np.linalg.norm(centered, axis=1, keepdims=True)
    target = unit[vectors.index.get_loc(movie_id)]
    return pd.Series(unit @ target, index=vectors.index).drop(movie_id)


def similar_movies(vectors: pd.DataFrame, movie_id: int, top_n: int = 10) -> pd.Series:
    """The top_n movies closest to the movie by its vectors: similarity by movieId, best first."""
    return similarities(vectors, movie_id).nlargest(top_n)
