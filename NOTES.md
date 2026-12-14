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
