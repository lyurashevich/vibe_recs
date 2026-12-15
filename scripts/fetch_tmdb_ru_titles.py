"""Download the Russian titles of the catalog movies from TMDB into data/tmdb_ru_titles.jsonl.

Each line is one movie:
    {"movieId": 296, "ru_title": "Криминальное чтиво"}
with "ru_title": null when the movie has no Russian title on TMDB (or no TMDB id).

Movies already in the file are skipped, so the script can be stopped (Ctrl+C) and run again.
"""

import argparse
import json
import time
from pathlib import Path

import httpx
import pandas as pd

from vibe_recs.config import get_settings
from vibe_recs.movie_texts import movie_texts
from vibe_recs.movielens import load_links
from vibe_recs.tmdb import make_client, movie_title_ru


def fetched_movie_ids(path: Path) -> set[int]:
    """The movies already in the file."""
    if not path.exists():
        return set()
    ids = set()
    with path.open(encoding="utf-8") as file:
        for line in file:
            try:
                ids.add(json.loads(line)["movieId"])
            except json.JSONDecodeError:
                continue
    return ids


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, help="fetch at most this many movies (a test run)")
    args = parser.parse_args()

    path = get_settings().data_dir / "tmdb_ru_titles.jsonl"
    fetched = fetched_movie_ids(path)
    tmdb_ids = load_links().set_index("movieId").tmdbId
    # Only the catalog movies (the ones we can recommend) need a Russian title.
    movie_ids = [int(m) for m in movie_texts().index if m not in fetched]
    if args.limit is not None:
        movie_ids = movie_ids[: args.limit]
    print(f"{len(fetched)} movies already in {path}, fetching {len(movie_ids)}")

    started = time.monotonic()
    with make_client() as client, path.open("a", encoding="utf-8") as file:
        for done, movie_id in enumerate(movie_ids, start=1):
            tmdb_id = tmdb_ids.get(movie_id)
            if pd.isna(tmdb_id):
                ru_title = None
            else:
                try:
                    ru_title = movie_title_ru(client, int(tmdb_id))
                except httpx.HTTPError as error:
                    print(f"movie {movie_id} skipped, to be tried on the next run: {error!r}")
                    continue
            record = {"movieId": movie_id, "ru_title": ru_title}
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
            file.flush()

            if done % 500 == 0 or done == len(movie_ids):
                passed = time.monotonic() - started
                left = passed / done * (len(movie_ids) - done)
                print(f"{done}/{len(movie_ids)}: {passed / 60:.1f} min, ~{left / 60:.0f} min left")


if __name__ == "__main__":
    main()
