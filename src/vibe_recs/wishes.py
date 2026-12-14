"""Wishes ("like Creep, but scarier"): an LLM picks movies for the wish among the candidates
that the search found, and says why each fits.

This is the generation part of RAG: the search retrieves candidates, their tags go into the
prompt, and the LLM chooses only among them, so it can't recommend a movie we don't have.
"""

from dataclasses import dataclass

SYSTEM_PROMPT = """\
You recommend movies by their vibe: mood, tone, style, pacing, what it feels like to watch.

The user names a movie they liked and a wish about what they want now. You get a numbered list
of candidate movies with a similar vibe, each with its tags. Pick the candidates that fit the
wish best, best first. Use the tags and what you know about these movies.

Rules:
- Pick only from the list, by its numbers. Never suggest a movie that is not in it.
- If fewer candidates fit the wish than asked for, pick fewer.
- For each pick, say in one short sentence why it fits the wish, in the language of the wish.

Answer with JSON only, no other text:
{"picks": [{"number": 7, "why": "..."}, ...]}
"""


@dataclass
class Candidate:
    movie_id: int
    title: str
    # The movie's text: its tags and keywords (movie_texts()).
    tags: str


def build_messages(
    liked_title: str, liked_tags: str, wish: str, candidates: list[Candidate], top_n: int = 10
) -> list[dict]:
    """The chat messages for the LLM. Candidates are numbered 1, 2, ... rather than by movieId:
    short numbers are easier for the model to copy without mistakes."""
    lines = [f"{number}. {c.title}: {c.tags}" for number, c in enumerate(candidates, start=1)]
    user = (
        f"I liked: {liked_title}\nIts tags: {liked_tags}\n\n"
        f"My wish: {wish}\n\n"
        f"Pick up to {top_n} of these candidates:\n" + "\n".join(lines)
    )
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]
