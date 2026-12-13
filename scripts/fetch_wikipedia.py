"""Download the English Wikipedia articles of the tag genome movies into data/wikipedia.jsonl.

Each line of the file is one movie:
    {"movieId": 136602, "title": "Creep (2014 film)", "sections": {"Lead": "...", ...}}
with "title": null and no sections when the movie has no English article.

Movies already in the file are skipped, so the script can be stopped (Ctrl+C) and run again
to go on. A movie whose requests keep failing is not written, so the next run tries it again.
"""

import argparse
import json
import time
from pathlib import Path

import httpx

from vibe_recs.config import get_settings
from vibe_recs.movielens import load_genome_scores, load_links
from vibe_recs.wikipedia import (
    WikimediaApiError,
    find_article_title,
    make_client,
    read_sections,
)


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
                # A line cut short when the script was killed mid-write: fetch that movie again.
                continue
    return ids


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--limit", type=int, help="fetch at most this many movies (a test run)")
    args = parser.parse_args()

    path = get_settings().data_dir / "wikipedia.jsonl"
    fetched = fetched_movie_ids(path)
    imdb_ids = load_links().set_index("movieId").imdbId
    movie_ids = [int(m) for m in load_genome_scores().movieId.unique() if m not in fetched]
    if args.limit is not None:
        movie_ids = movie_ids[: args.limit]
    print(f"{len(fetched)} movies already in {path}, fetching {len(movie_ids)}")

    started = time.monotonic()
    with make_client() as client, path.open("a", encoding="utf-8") as file:
        for done, movie_id in enumerate(movie_ids, start=1):
            try:
                title = find_article_title(client, int(imdb_ids[movie_id]))
                sections = read_sections(client, title) if title else {}
            except (httpx.HTTPError, WikimediaApiError) as error:
                print(f"movie {movie_id} skipped, to be tried on the next run: {error!r}")
                continue
            record = {"movieId": movie_id, "title": title, "sections": sections}
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
            # Write the line to disk now: if the script dies, the movies so far are kept.
            file.flush()

            if done % 100 == 0 or done == len(movie_ids):
                passed = time.monotonic() - started
                left = passed / done * (len(movie_ids) - done)
                print(f"{done}/{len(movie_ids)}: {passed / 60:.0f} min, ~{left / 60:.0f} min left")


if __name__ == "__main__":
    main()
