"""Turn every movie text into a vector and save them to data/ (see movie_texts.py)."""

import time

from sentence_transformers import SentenceTransformer

from vibe_recs.embeddings import MODEL, embeddings_path, save_embeddings
from vibe_recs.movie_texts import movie_texts


def main() -> None:
    texts = movie_texts()
    model = SentenceTransformer(MODEL)
    started = time.monotonic()
    vectors = model.encode(texts.tolist(), batch_size=64, show_progress_bar=True)
    print(f"{len(texts)} movies in {(time.monotonic() - started) / 60:.1f} min")
    save_embeddings(texts.index.to_numpy(), vectors)
    print(f"saved to {embeddings_path()}: {vectors.shape}")


if __name__ == "__main__":
    main()
