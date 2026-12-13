from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Project settings, read from environment variables and the .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Where downloaded datasets are kept (not in git).
    data_dir: Path = Path("data")
    # Wikimedia asks every API client to say in its User-Agent how to reach its author:
    # https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy
    wikimedia_contact: str = "https://github.com/lyurashevich/vibe_recs"


@lru_cache
def get_settings() -> Settings:
    """Read the settings once and return the same object on every call."""
    return Settings()
