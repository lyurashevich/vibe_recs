"""Similar movies by their tag genome vectors alone: a simple baseline for later approaches."""

import numpy as np
import pandas as pd


def similar_movies(genome: pd.DataFrame, movie_id: int, top_n: int = 10) -> pd.Series:
    """The top_n movies whose genome vectors are closest to the movie's, by cosine similarity.

    genome is load_genome_matrix(): one row per movie. Returns similarity by movieId, best first.
    """
    vectors = genome.to_numpy()
    # Subtract each tag's average over all movies: a vector then says how the movie differs
    # from a typical one. Without it every movie shares the same base of mid-range scores,
    # and even unrelated movies come out about 0.6 similar instead of about 0.
    centered = vectors - vectors.mean(axis=0)
    # Scale every vector to length 1: then the dot product of two vectors is their cosine.
    unit = centered / np.linalg.norm(centered, axis=1, keepdims=True)
    target = unit[genome.index.get_loc(movie_id)]
    similarity = pd.Series(unit @ target, index=genome.index)
    return similarity.drop(movie_id).nlargest(top_n)
