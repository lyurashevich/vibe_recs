# vibe_recs

**English** | [Русский](README.ru.md)

Movie and TV show recommendations **by vibe**, not just by genre.

## The idea

Usual recommendations match genres and tags. You liked *Creep* (2014), and you get *Paranormal Activity*: also horror, also found footage. But the vibe is completely different.

The vibe of *Creep* is something else: awkwardness, cringe humor, slow dread, a tiny budget, and almost the whole film carried by two actors. We want a service that gets exactly that and answers requests like:

- "something like Creep";
- "like Creep, but scarier";
- "something awkward and creepy, without gore".

## How it works

1. **Movie data.**
   - [MovieLens 32M](https://grouplens.org/datasets/movielens/): free-form tags that users gave ~87k movies (`found footage`, `awkward`, `creepy`, …).
   - [TMDB](https://www.themoviedb.org/): keywords people gave the movies, linked through the TMDB ids in MovieLens.
2. **Movie text → vector.** For each movie, its most-given user tags and TMDB keywords are joined into one text, and a ready-made Hugging Face model ([`BAAI/bge-small-en-v1.5`](https://huggingface.co/BAAI/bge-small-en-v1.5) through `sentence-transformers`) turns it into a vector (an embedding). Movies with a similar vibe get vectors close to each other. We don't train the model, we only use it.
3. **Similar movies.** A movie is compared with the others by its embedding: the cosine similarity of the vectors, so movies whose tags and keywords describe a similar vibe come out close. A movie with no tags or keywords has no text and is left out, so the catalog is ~64k of the 87k movies. For ~64k movies plain numpy is fast enough; a vector store (Qdrant, FAISS) can come later, if the catalog grows.
4. **Wishes through an LLM.** First we find ~50 candidates with a similar vibe. Then an LLM picks the best of them for the wish ("scarier", "funnier") and explains why they fit. The LLM comes from any OpenAI-compatible provider; several can be chained so a busy one falls through to the next.

## Status

Very early. For now it's a script for one person, not a service.

- [x] Project structure (uv, Python 3.14)
- [x] Reading the MovieLens tables
- [x] Keywords from TMDB
- [x] Embeddings over tags and keywords, and similar movies by title
- [x] The `vibe-recs` command: similar movies by title
- [x] Wishes in the request through an LLM
- [x] Measuring quality with an LLM-as-judge (`scripts/judge.py`)
- [ ] Better movie text: merge near-duplicate tags, drop the ones that aren't the vibe (names, `masterpiece`), then re-check with the judge

## Later: a movie social network

Once the recommendations work, the plan is to grow them into a small social network:

- **sign-up** and a personal profile;
- **marking movies and shows as watched**, ratings;
- **your own tags** for movies ("cozy horror", "cringe", "to watch with friends"). These are also the most precise vibe data, and they can go into the movie text for the embeddings;
- **a description of a person** from what they watched, rated and tagged. For example: "a freak who loves movies about maniacs" 😄;
- **recommendations from the profile**: movies close to the "average vibe" of what a person has watched and rated;
- **comments**: not decided yet.

## Running

You need [uv](https://docs.astral.sh/uv/). PyTorch is installed in its CPU-only build: no GPU needed.

```bash
uv sync
```

### 1. MovieLens

The data is downloaded by hand, because the MovieLens license forbids redistributing it, so it's not in git:

1. Download [ml-32m.zip](https://files.grouplens.org/datasets/movielens/ml-32m.zip) (~240 MB) and [ml-32m.zip.md5](https://files.grouplens.org/datasets/movielens/ml-32m.zip.md5) in a browser. `curl` may fail: the server's certificate comes from emSign, which isn't in Ubuntu's system list of trusted roots.
2. Put both files into `data/` and check the archive: `cd data && md5sum -c ml-32m.zip.md5`.
3. Unpack it: `unzip ml-32m.zip`, which gives `data/ml-32m/`.

### 2. TMDB keywords

1. Get a TMDB "API Read Access Token": sign up at [themoviedb.org](https://www.themoviedb.org/), then Settings → API.
2. Copy `.env.example` to `.env` and put the token into `TMDB_READ_TOKEN`.
3. Download the keywords of all movies into `data/tmdb_keywords.jsonl` (~3 hours for the ~87k movies; if stopped, run it again and it goes on):

   ```bash
   uv run scripts/fetch_tmdb_keywords.py
   ```

Some internet providers block `api.themoviedb.org` through their DNS (it resolves to `127.0.0.1` or `::1`). If so, look up its real addresses with `dig +short @1.1.1.1 api.themoviedb.org` and add a couple of them to `/etc/hosts`, e.g. `18.66.233.94 api.themoviedb.org`. The addresses may change over time: if requests start to hang, look them up again.

### 3. Embeddings

Turn the texts of all movies into vectors (~7 minutes on a laptop CPU; the model, ~130 MB, is downloaded to `~/.cache/huggingface` the first time):

```bash
uv run scripts/embed_movies.py
```

### 4. Recommendations

```bash
uv run vibe-recs creep 2014
uv run vibe-recs amelie --top 20
uv run vibe-recs "the gentlemen 2020"
uv run vibe-recs --help
```

For a wish, add `--wish`. An LLM then picks the fitting movies and says why. It needs an LLM key
in `.env` (see `.env.example`); without one, the commands above still work.

```bash
uv run vibe-recs creep 2014 --wish "scarier, and no humour"
```

## Data and license

This project uses the MovieLens 32M dataset by [GroupLens Research](https://grouplens.org/): F. Maxwell Harper and Joseph A. Konstan. 2015. *The MovieLens Datasets: History and Context.* ACM Transactions on Interactive Intelligent Systems (TiiS) 5, 4: 19:1–19:19. <https://doi.org/10.1145/2827872>. Terms: non-commercial use only, no redistribution. See `data/ml-32m/README.txt` for details.

Movie keywords come from [TMDB](https://www.themoviedb.org/). This product uses the TMDB API but is not endorsed or certified by TMDB.
