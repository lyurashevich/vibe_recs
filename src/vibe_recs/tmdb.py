"""Reading movies from the TMDB API (https://developer.themoviedb.org/reference)."""

import re
import time

import httpx

from vibe_recs.config import get_settings

API = "https://api.themoviedb.org/3"
# How many times to try a request before giving up.
_ATTEMPTS = 4
# Too many requests, or the server failed for now: worth trying again.
_RETRY_STATUSES = {429, 500, 502, 503, 504}
# At least one Cyrillic letter: tells a real Russian title from an English fallback.
_CYRILLIC = re.compile(r"[А-Яа-яЁё]")


def make_client() -> httpx.Client:
    """An HTTP client that sends the read token with every request to the TMDB API."""
    token = get_settings().tmdb_read_token.get_secret_value()
    return httpx.Client(
        base_url=API,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        timeout=15,
    )


def _get(client: httpx.Client, path: str) -> httpx.Response:
    """GET a TMDB path, trying again after network errors and answers worth retrying."""
    for attempt in range(_ATTEMPTS):
        last = attempt == _ATTEMPTS - 1
        try:
            response = client.get(path)
        except httpx.TransportError:
            if last:
                raise
            time.sleep(2**attempt)
            continue
        if response.status_code in _RETRY_STATUSES and not last:
            # On 429 TMDB may say how many seconds to wait.
            retry_after = response.headers.get("Retry-After", "")
            time.sleep(int(retry_after) if retry_after.isdigit() else 2**attempt)
            continue
        return response
    raise AssertionError("unreachable")


def movie_keywords(client: httpx.Client, tmdb_id: int) -> list[str] | None:
    """The keywords people gave the movie on TMDB: ["found footage", "serial killer", ...],
    or None if TMDB has no movie with this id (it was deleted or merged into another one)."""
    response = _get(client, f"/movie/{tmdb_id}/keywords")
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return [keyword["name"] for keyword in response.json()["keywords"]]


def movie_title_ru(client: httpx.Client, tmdb_id: int) -> str | None:
    """The movie's Russian title on TMDB, or None if it has no Russian translation
    (TMDB then falls back to the English title, which we don't want)."""
    response = _get(client, f"/movie/{tmdb_id}?language=ru-RU")
    if response.status_code == 404:
        return None
    response.raise_for_status()
    title = response.json().get("title") or ""
    return title if _CYRILLIC.search(title) else None
