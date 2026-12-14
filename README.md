# vibe_recs

**English** | [Русский](README.ru.md)

Movie and TV show recommendations **by vibe**, not just by genre.

## The idea

Usual recommendations match genres and tags. You liked *Creep* (2014), and you get *Paranormal Activity*: also horror, also found footage. But the vibe is completely different.

The vibe of *Creep* is something else: awkwardness, cringe humor, slow dread, a tiny budget, and almost the whole film carried by two actors. We want a service that gets exactly that and answers requests like:

- "something like Creep";
- "like Creep, but scarier";
- "something awkward and creepy, without gore".

## How it works (the plan)

1. **Movie data.**
   - [MovieLens 25M](https://grouplens.org/datasets/movielens/): the Tag Genome, which scores how well each of 1,128 tags (`creepy`, `atmospheric`, `dark humor`, …) fits ~13.8k movies, plus free-form user tags (`found footage`, `awkward`, …).
   - [TMDB](https://www.themoviedb.org/): keywords people gave the movies, linked through the TMDB ids in MovieLens.
2. **Movie text → vector.** For each movie, the top tags are joined into one text, and a ready-made Hugging Face model (`sentence-transformers`) turns it into a vector (an embedding). Movies with a similar vibe get vectors close to each other. We don't train the model, we only use it.
3. **Vector store.** The vectors are kept in Qdrant (or FAISS to begin with). "Similar to X" means finding the nearest vectors.
4. **Wishes through an LLM.** First we find ~50 candidates with a similar vibe. Then an LLM picks the best of them for the wish ("scarier", "funnier") and explains why they fit.

## Status

Very early. For now it's a script for one person, not a service.

- [x] Project structure (uv, Python 3.14)
- [x] Reading the MovieLens tables
- [x] Similar movies from Tag Genome scores alone (a simple baseline to compare against)
- [ ] Keywords from TMDB
- [ ] Embeddings and vector search
- [ ] Wishes in the request through an LLM

## Later: a movie social network

Once the recommendations work, the plan is to grow them into a small social network:

- **sign-up** and a personal profile;
- **marking movies and shows as watched**, ratings;
- **your own tags** for movies ("cozy horror", "cringe", "to watch with friends"). These are also the most precise vibe data, and they can go into the movie text for the embeddings;
- **a description of a person** from what they watched, rated and tagged. For example: "a freak who loves movies about maniacs" 😄;
- **recommendations from the profile**: movies close to the "average vibe" of what a person has watched and rated;
- **comments**: not decided yet.

## Running

You need [uv](https://docs.astral.sh/uv/).

```bash
uv sync
```

The data is downloaded by hand, because the MovieLens license forbids redistributing it, so it's not in git:

1. Download [ml-25m.zip](https://files.grouplens.org/datasets/movielens/ml-25m.zip) (~250 MB) and [ml-25m.zip.md5](https://files.grouplens.org/datasets/movielens/ml-25m.zip.md5) in a browser. `curl` may fail: the server's certificate comes from emSign, which isn't in Ubuntu's system list of trusted roots.
2. Put both files into `data/` and check the archive: `cd data && md5sum -c ml-25m.zip.md5`.
3. Unpack it: `unzip ml-25m.zip`, which gives `data/ml-25m/`.

Settings are read from `.env`; see `.env.example` for the template.

## Data and license

This project uses the MovieLens 25M dataset by [GroupLens Research](https://grouplens.org/): F. Maxwell Harper and Joseph A. Konstan. 2015. *The MovieLens Datasets: History and Context.* ACM Transactions on Interactive Intelligent Systems (TiiS) 5, 4: 19:1–19:19. <https://doi.org/10.1145/2827872>. Terms: non-commercial use only, no redistribution. See `data/ml-25m/README.txt` for details.
