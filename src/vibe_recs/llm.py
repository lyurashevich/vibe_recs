"""Asking an LLM through any OpenAI-compatible provider, trying the providers in turn.

Every provider here speaks the OpenAI chat API, so one openai.OpenAI client fits them all; only
the base URL, the key and the model names differ. LLM_PROVIDERS in .env is the order to try:
ask() moves to the next provider when one has no key, no model, or fails.
"""

from dataclasses import dataclass

import openai

from vibe_recs.config import get_settings

# Headroom for the answer. Reasoning models spend part of it thinking before the JSON; too small
# a cap and they never reach the JSON (Cloudflare's gpt-oss returns an empty answer then).
MAX_TOKENS = 4000


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    # Settings attribute holding the key (a SecretStr); None for a keyless provider.
    key_setting: str | None
    # Settings attribute holding the account id that base_url's "{account_id}" is filled with
    # (Cloudflare). None when base_url needs no filling.
    account_id_setting: str | None = None
    # OpenRouter takes several models in one request ("models") and tries the next itself; for
    # the others we send one model and do the trying across providers ourselves.
    server_side_fallback: bool = False


PROVIDERS = {
    p.name: p
    for p in (
        Provider(
            "cloudflare",
            "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1",
            "cloudflare_api_token",
            account_id_setting="cloudflare_account_id",
        ),
        Provider("vaaya", "https://vaaya.ai/api/llm/v1", "vaaya_api_key"),
        Provider("axforge", "https://api.axforge.ai/v1", "axforge_api_key"),
        Provider(
            "openrouter",
            "https://openrouter.ai/api/v1",
            "openrouter_api_key",
            server_side_fallback=True,
        ),
    )
}


class AllProvidersFailed(RuntimeError):
    """No provider in LLM_PROVIDERS could answer; the message lists why each was skipped."""


class EmptyAnswer(Exception):
    """A provider replied but with no text (often a reasoning model that ran out of tokens)."""


def complete(
    provider: Provider,
    base_url: str,
    api_key: str | None,
    models: list[str],
    messages: list[dict],
    timeout: float,
) -> tuple[str, str]:
    """Send the messages to one provider and return its answer and the model that gave it.

    max_retries=0: on failure ask() moves to the next provider instead of retrying here.
    """
    client = openai.OpenAI(
        base_url=base_url, api_key=api_key or "none", timeout=timeout, max_retries=0
    )
    extra = {"models": models[:3]} if provider.server_side_fallback and len(models) > 1 else None
    response = client.chat.completions.create(
        model=models[0], messages=messages, max_tokens=MAX_TOKENS, extra_body=extra
    )
    text = response.choices[0].message.content if response.choices else None
    if not text or not text.strip():
        raise EmptyAnswer()
    return text, response.model or models[0]


def ask(messages: list[dict], timeout: float = 120) -> tuple[str, str]:
    """The LLM's answer to the messages, and the model that gave it, from the first provider in
    LLM_PROVIDERS that answers. Raises AllProvidersFailed if none does."""
    settings = get_settings()
    skipped = []
    for name in settings.llm_provider_list:
        provider = PROVIDERS.get(name)
        if provider is None:
            skipped.append(f"{name}: unknown provider")
            continue
        models = settings.models(name)
        if not models:
            skipped.append(f"{name}: no {name.upper()}_MODEL set")
            continue
        base_url = provider.base_url
        if provider.account_id_setting:
            account_id = getattr(settings, provider.account_id_setting, "")
            if not account_id:
                skipped.append(f"{name}: no {provider.account_id_setting.upper()} set")
                continue
            base_url = base_url.format(account_id=account_id)
        secret = getattr(settings, provider.key_setting, None) if provider.key_setting else None
        api_key = secret.get_secret_value() if secret is not None else None
        try:
            return complete(provider, base_url, api_key, models, messages, timeout)
        except (openai.APIError, EmptyAnswer) as error:
            skipped.append(f"{name}: {type(error).__name__}: {str(error)[:120]}")
    raise AllProvidersFailed("no LLM provider answered:\n  " + "\n  ".join(skipped or ["none set"]))
