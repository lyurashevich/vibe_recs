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


@lru_cache
def get_settings() -> Settings:
    """Read the settings once and return the same object on every call."""
    return Settings()
