# Notes

Open questions and ideas to come back to.

## Tags

- **Tags that mean the same thing.** The genome has both `russian` and `russia` (*Cargo 200*:
  0.89 and 0.75), and the same idea is spelled differently across sources: `rape` in the genome,
  `rape attempt` in user tags and TMDB keywords. In a movie's text they repeat each other and give
  that idea more weight than it should have. Options: merge them by hand, or by how close their
  embeddings are.
- **How many genome tags to take.** Now it's the top 15, but *Creep*'s `dark humor` (0.37) is
  34th and is left out, while below ~0.4 there is noise (`supernatural`, `demons`). A score
  threshold may work better than a fixed number.
- **Tags that are not the vibe.** Quality and fame (`great movie`, `imdb top 250`,
  `exceptional acting`), names (`tom hanks`, `aleksey balabanov`), small plot details from TMDB
  (`bath`, `walkie talkie`, `aftercreditsstinger`).

## Catalog

- **Movies outside the tag genome.** The catalog is only the ~13.8k genome movies, so a movie
  with few ratings can never be recommended. *Megan Is Missing* (39 ratings) is not in the genome,
  though it is what someone who liked *Creep* may want: creepy, found footage, about a real
  predator. Its user tags and TMDB keywords (`found footage`, `screenlife`, `pseudo-documentary`)
  give it 0.73 to *Creep* with bge-small, below found footage horror like *Blair Witch* (0.81).
  To grow the catalog: download TMDB keywords for every MovieLens movie with a TMDB id (~62k),
  and take user tags even if only one person gave them for movies with no genome.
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

## Direction: the bigger catalog

- **Chosen: move to ml-32m, embeddings only.** Since dropping the genome costs no measurable
  quality (see Quality), switch the catalog from ml-25m (tag genome, ~13.8k movies, up to 2019) to
  ml-32m (87,585 movies, up to 2023, no genome). Gains: newer movies can be recommended, far more
  titles, and simpler code — one similarity, no z-score mixing, no genome files. Trade-off: no
  genome signal, so all search becomes embeddings over TMDB keywords and user tags, and the tag
  notes above matter more. ml-32m ships no genome-scores file, and no newer MovieLens release pairs
  a genome with recent movies, so keeping both was not an option.
