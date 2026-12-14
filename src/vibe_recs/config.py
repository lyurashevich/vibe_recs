from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Project settings, read from environment variables and the .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Where downloaded datasets are kept (not in git).
    data_dir: Path = Path("data")
    # TMDB "API Read Access Token" (themoviedb.org → Settings → API). SecretStr hides it in
    # print() and logs: the real value is only in .get_secret_value().
    tmdb_read_token: SecretStr
    # The LLM picks movies for a wish ("like Creep, but scarier"). It is only needed for wishes,
    # so the plain search works without any of the keys below.

    # Which providers to try, in order: the first that answers wins (names are in llm.py).
    llm_providers: str = "cloudflare,vaaya,axforge,openrouter"

    # Per provider: its key (SecretStr hides it in logs; None when unset) and <PROVIDER>_MODEL
    # (up to 3, comma-separated; OpenRouter tries them in turn). Free models change often, so
    # these are easy to swap in .env. Cloudflare also needs the account id its URL is built from.
    cloudflare_api_token: SecretStr | None = None
    cloudflare_account_id: str = ""
    cloudflare_model: str = "@cf/openai/gpt-oss-120b"
    vaaya_api_key: SecretStr | None = None
    vaaya_model: str = "deepseek/deepseek-v4-flash:free"
    axforge_api_key: SecretStr | None = None
    axforge_model: str = "glm-5.3-flash"
    openrouter_api_key: SecretStr | None = None
    openrouter_model: str = "google/gemma-4-31b-it:free"

    @property
    def llm_provider_list(self) -> list[str]:
        """LLM_PROVIDERS as a list: "vaaya,openrouter" -> ["vaaya", "openrouter"]."""
        return [name.strip() for name in self.llm_providers.split(",") if name.strip()]

    def models(self, provider: str) -> list[str]:
        """<PROVIDER>_MODEL as a list: "a,b" -> ["a", "b"]."""
        value: str = getattr(self, f"{provider}_model", "")
        return [model.strip() for model in value.split(",") if model.strip()]


@lru_cache
def get_settings() -> Settings:
    """Read the settings once and return the same object on every call."""
    return Settings()
