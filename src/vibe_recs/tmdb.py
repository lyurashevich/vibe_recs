"""Reading movies from the TMDB API (https://developer.themoviedb.org/reference)."""

import httpx

from vibe_recs.config import get_settings

API = "https://api.themoviedb.org/3"


def make_client() -> httpx.Client:
    """An HTTP client that sends the read token with every request to the TMDB API."""
    token = get_settings().tmdb_read_token.get_secret_value()
    return httpx.Client(
        base_url=API,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        timeout=15,
    )


def movie_keywords(client: httpx.Client, tmdb_id: int) -> list[str]:
    """The keywords people gave the movie on TMDB: ["found footage", "serial killer", ...]."""
    response = client.get(f"/movie/{tmdb_id}/keywords")
    response.raise_for_status()
    return [keyword["name"] for keyword in response.json()["keywords"]]
