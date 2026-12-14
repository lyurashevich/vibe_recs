"""Movie embeddings: the movie texts turned into vectors by a sentence-transformers model."""

from pathlib import Path

import numpy as np
import pandas as pd

from vibe_recs.config import get_settings

# The Hugging Face model that turns texts into vectors (384 numbers each).
MODEL = "BAAI/bge-small-en-v1.5"


def embeddings_path(model: str = MODEL) -> Path:
    """Where the movies' vectors by the model are kept: one file per model, since vectors
    of different models can't be compared."""
    return get_settings().data_dir / f"embeddings-{model.replace('/', '--')}.npz"


def save_embeddings(movie_ids: np.ndarray, vectors: np.ndarray, model: str = MODEL) -> None:
    """Keep the vectors with the movieId of each row, in numpy's own file format."""
    np.savez(embeddings_path(model), movie_ids=movie_ids, vectors=vectors)


def load_embeddings(model: str = MODEL) -> pd.DataFrame:
    """The vectors as a table: one row per movie (index movieId), one column per number.

    It has the shape of load_genome_matrix(), so the same search works on both.
    """
    data = np.load(embeddings_path(model))
    return pd.DataFrame(data["vectors"], index=pd.Index(data["movie_ids"], name="movieId"))
