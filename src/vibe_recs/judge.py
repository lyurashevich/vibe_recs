"""LLM-as-judge: a separate model scores how well each recommended movie matches a reference
movie's vibe. No hand-made test set needed — the judge reads the movies' vibe tags and rates them,
so we can compare the genome, the embeddings and their hybrid by a number."""

import json
from dataclasses import dataclass

from vibe_recs.llm import ask

JUDGE_SYSTEM = (
    "You are a film critic who judges VIBE, not genre. You are given a reference movie and a "
    "numbered list of candidate movies, each with its vibe tags. Rate how well each candidate "
    "matches the OVERALL VIBE of the reference movie — its mood, tone, atmosphere and feel, not "
    "just the plot or genre. Score each candidate: 0 = clearly different vibe, 1 = somewhat close, "
    "2 = strong match. Use the tags and your own knowledge of the films; if you don't know a film, "
    'judge it from its tags. Answer with JSON only, one score per candidate in order: '
    '{"scores": [2, 0, 1, ...]}.'
)


@dataclass(frozen=True)
class JudgeError(Exception):
    """The judge's answer could not be read as a list of scores."""

    message: str


def build_messages(ref_title: str, ref_tags: str, candidates: list[tuple[str, str]]) -> list[dict]:
    """The chat messages for the judge: the reference movie and the numbered candidates."""
    lines = [f"{i}. {title}: {tags}" for i, (title, tags) in enumerate(candidates, start=1)]
    user = (
        f"Reference movie: {ref_title}\n"
        f"Its vibe tags: {ref_tags}\n\n"
        f"Candidates:\n" + "\n".join(lines) + "\n\n"
        f"Return a score (0, 1 or 2) for each of the {len(candidates)} candidates, in order."
    )
    return [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": user}]


def parse_scores(answer: str, n: int) -> list[int]:
    """Pull the scores array out of the judge's JSON answer; clamp to 0..2 and to n items."""
    start, end = answer.find("{"), answer.rfind("}")
    if start == -1 or end == -1:
        raise JudgeError(f"no JSON object in the answer: {answer[:200]!r}")
    try:
        scores = json.loads(answer[start : end + 1]).get("scores", [])
    except (json.JSONDecodeError, AttributeError) as error:
        raise JudgeError(f"bad JSON: {error}") from error
    clean = [max(0, min(2, int(s))) for s in scores if isinstance(s, (int, float))]
    if len(clean) != n:
        raise JudgeError(f"got {len(clean)} scores for {n} candidates")
    return clean


def judge(
    ref_title: str, ref_tags: str, candidates: list[tuple[str, str]]
) -> tuple[list[int], str]:
    """Ask the judge to score the candidates; returns the scores and the model that answered."""
    answer, model = ask(build_messages(ref_title, ref_tags, candidates))
    return parse_scores(answer, len(candidates)), model
