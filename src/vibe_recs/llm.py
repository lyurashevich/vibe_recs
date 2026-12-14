"""Asking an LLM through OpenRouter (https://openrouter.ai/docs), whose API is the OpenAI one."""

import openai

from vibe_recs.config import get_settings

OPENROUTER_API = "https://openrouter.ai/api/v1"


def make_client() -> openai.OpenAI:
    """A client of the OpenAI library pointed at OpenRouter."""
    key = get_settings().openrouter_api_key
    if key is None:
        raise RuntimeError("Set OPENROUTER_API_KEY in .env to use wishes (see .env.example)")
    return openai.OpenAI(base_url=OPENROUTER_API, api_key=key.get_secret_value(), timeout=120)


def ask(client: openai.OpenAI, messages: list[dict]) -> tuple[str, str]:
    """The LLM's answer to the messages, and the model that gave it.

    With several models in OPENROUTER_MODEL, OpenRouter tries them in turn ("models" parameter),
    so the model that answered may be not the first one.
    """
    models = get_settings().openrouter_models
    if not models:
        raise RuntimeError("Set OPENROUTER_MODEL in .env (see .env.example)")
    response = client.chat.completions.create(
        model=models[0],
        messages=messages,
        # Not a parameter of the OpenAI library, so it goes as-is into the request body.
        extra_body={"models": models[:3]} if len(models) > 1 else None,
    )
    return response.choices[0].message.content or "", response.model
