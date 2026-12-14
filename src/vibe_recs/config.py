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
    # OpenRouter (openrouter.ai → Settings → Keys): the LLM that picks movies for a wish. Only
    # needed for wishes, so the plain search works without it.
    openrouter_api_key: SecretStr | None = None
    # Up to 3 models, comma-separated: OpenRouter tries the next one if the first is busy.
    # Free models end in ":free" (50 requests a day in total) and change often.
    openrouter_model: str = ""

    @property
    def openrouter_models(self) -> list[str]:
        """OPENROUTER_MODEL as a list: "a,b" -> ["a", "b"]."""
        return [model.strip() for model in self.openrouter_model.split(",") if model.strip()]


@lru_cache
def get_settings() -> Settings:
    """Read the settings once and return the same object on every call."""
    return Settings()
