# Notes

Open questions and ideas to come back to.

## Tags

- **Tags that mean the same thing.** The same idea is spelled differently across sources:
  `russia` and `russian`, or `rape` (user tags) and `rape attempt` (TMDB keywords). In a movie's
  text they repeat each other and give that idea more weight than it should have. Options: merge
  them by hand, or by how close their embeddings are.
- **How many user tags to take.** Now it's the 15 most-given (by at least two people). Too few
  drops good tags, too many let in noise; the number was picked by eye, not measured.
- **Tags that are not the vibe.** Quality and fame (`great movie`, `imdb top 250`,
  `exceptional acting`), names (`tom hanks`, `aleksey balabanov`), small plot details from TMDB
  (`bath`, `walkie talkie`, `aftercreditsstinger`).

## Catalog

- **Movies with no text.** The catalog is the ~64k movies (of 87k) that have user tags or TMDB
  keywords; the other ~21k have neither, so there is nothing to embed and they are left out and can
  never be recommended. Taking user tags given by a single person, or adding other sources (plot
  summaries, reviews), would bring some of them in.
- **The tags tell the plot, not the vibe.** *Megan Is Missing*'s text is mostly `teenage girl`,
  `internet`, `missing person`; what it shares with *Creep* (an intimate, realistic, "could be
  real" feel) is hardly in the words. A vibe description written by an LLM may close that gap.

## Quality

- **LLM-as-judge: the three methods tie.** `scripts/judge.py` asks an LLM to score (0–2) how well
  each recommendation matches a reference movie's vibe, averaged over its top 8. On 15 well-known
  movies the means were genome 1.04, embeddings 1.04, hybrid 1.06 — no real difference. An earlier
  5-movie run put genome at 1.32, but that lead was small-sample noise (e.g. *Creep*/genome scored
  1.12 in one run and 0.62 in the next). So the tag genome does not measurably beat the embeddings
  alone here. Caveats: the judge reads the same tags the methods are built from (which slightly
  favours the embeddings), the scores are mediocre (~1.0 out of 2.0), and one noisy judge is weak
  evidence — averaging several runs or comparing the methods pairwise would sharpen it.
- **Confirmed on the new catalog.** After the move to ml-32m, the same judge over the same 15
  movies (2 skipped as ambiguous names) gave the embeddings 1.07 — the same as the 1.04–1.06 on
  the old genome catalog. Dropping the genome and growing the catalog ~5x did not cost quality.

## Direction: the bigger catalog

- **Done: moved to ml-32m, embeddings only.** Since dropping the genome cost no measurable
  quality (see Quality), switch the catalog from ml-25m (tag genome, ~13.8k movies, up to 2019) to
  ml-32m (87,585 movies, up to 2023, no genome). Gains: newer movies can be recommended, far more
  titles, and simpler code — one similarity, no z-score mixing, no genome files. Trade-off: no
  genome signal, so all search becomes embeddings over TMDB keywords and user tags, and the tag
  notes above matter more. ml-32m ships no genome-scores file, and no newer MovieLens release pairs
  a genome with recent movies, so keeping both was not an option.
