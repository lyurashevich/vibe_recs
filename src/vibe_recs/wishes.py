"""Wishes ("like Creep, but scarier"): an LLM picks movies for the wish among the candidates
that the search found, and says why each fits.

This is the generation part of RAG: the search retrieves candidates, their tags go into the
prompt, and the LLM chooses only among them, so it can't recommend a movie we don't have.
"""

from dataclasses import dataclass

import openai
from pydantic import BaseModel, ValidationError

from vibe_recs.llm import ask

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


class _Pick(BaseModel):
    number: int
    why: str


class _Answer(BaseModel):
    """The JSON the LLM is asked for: {"picks": [{"number": 7, "why": "..."}, ...]}."""

    picks: list[_Pick]


class WishAnswerError(Exception):
    """The LLM answered with something that is not the JSON it was asked for."""


@dataclass
class Recommendation:
    movie_id: int
    title: str
    why: str


def parse_answer(answer: str, candidates: list[Candidate]) -> list[Recommendation]:
    """The LLM's picks as movies. Numbers that are not in the list, and repeats, are dropped:
    this is where a movie the model made up would be caught."""
    # Models often wrap JSON in ```json ... ``` or add a phrase around it despite the rules:
    # take what is between the first { and the last }.
    start, end = answer.find("{"), answer.rfind("}")
    if start == -1 or end < start:
        raise WishAnswerError(f"no JSON in the answer: {answer[:200]!r}")
    try:
        parsed = _Answer.model_validate_json(answer[start : end + 1])
    except ValidationError as error:
        raise WishAnswerError(f"the answer is not the JSON asked for: {error}") from error

    recommendations, seen = [], set()
    for pick in parsed.picks:
        if not 1 <= pick.number <= len(candidates) or pick.number in seen:
            continue
        seen.add(pick.number)
        candidate = candidates[pick.number - 1]
        recommendations.append(Recommendation(candidate.movie_id, candidate.title, pick.why))
    return recommendations


def pick_for_wish(
    client: openai.OpenAI,
    liked_title: str,
    liked_tags: str,
    wish: str,
    candidates: list[Candidate],
    top_n: int = 10,
) -> tuple[list[Recommendation], str]:
    """The movies the LLM picked for the wish among the candidates, and the model that picked."""
    answer, model = ask(client, build_messages(liked_title, liked_tags, wish, candidates, top_n))
    return parse_answer(answer, candidates)[:top_n], model
