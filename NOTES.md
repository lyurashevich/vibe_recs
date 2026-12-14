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
