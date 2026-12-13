"""Finding a movie's English Wikipedia article by its IMDb id and reading it by sections."""

import re
import time

import httpx

from vibe_recs.config import get_settings

WIKIDATA_API = "https://www.wikidata.org/w/api.php"
ENWIKI_API = "https://en.wikipedia.org/w/api.php"
# The text before the first heading: Wikipedia calls it the lead section.
LEAD = "Lead"
# A request is tried this many times in all, waiting 2, 4, 8... seconds in between.
_ATTEMPTS = 4
_RETRY_STATUSES = {429, 500, 502, 503, 504}
# A top-level heading on a line of its own: "== Plot ==", but not "=== Home media ===".
_HEADING = re.compile(r"^== (.+?) ==$", flags=re.MULTILINE)


class WikimediaApiError(Exception):
    """An error the API reported in its answer: {"code": ..., "info": ...}."""


def make_client() -> httpx.Client:
    """An HTTP client with the User-Agent that Wikimedia requires (it answers 403 without one)."""
    contact = get_settings().wikimedia_contact
    return httpx.Client(
        headers={"User-Agent": f"vibe_recs/0.1 ({contact}) httpx/{httpx.__version__}"},
        timeout=15.0,
    )


def _get(client: httpx.Client, url: str, **params) -> dict:
    """GET a Wikimedia API and return its JSON, trying again after network errors, answers
    that mean "not now" (429 Too Many Requests, 5xx) and errors the API reports in its JSON,
    waiting longer each time."""
    params = {**params, "format": "json", "formatversion": 2}
    for attempt in range(1, _ATTEMPTS + 1):
        last = attempt == _ATTEMPTS
        try:
            response = client.get(url, params=params)
        except httpx.TransportError:
            if last:
                raise
            time.sleep(2**attempt)
            continue
        if response.status_code in _RETRY_STATUSES and not last:
            # The server may say how long to wait, in seconds.
            retry_after = response.headers.get("Retry-After", "")
            time.sleep(int(retry_after) if retry_after.isdigit() else 2**attempt)
            continue
        response.raise_for_status()
        data = response.json()
        # The API reports its own errors with status 200 and an "error" object in the JSON.
        if "error" in data:
            if last:
                raise WikimediaApiError(data["error"])
            time.sleep(2**attempt)
            continue
        return data
    raise AssertionError("unreachable: the last attempt returns or raises")


def find_article_title(client: httpx.Client, imdb_id: int) -> str | None:
    """The title of the movie's English Wikipedia article, or None if there is none.

    imdb_id is the number from MovieLens links.csv (2428170 for "tt2428170").
    """
    # Wikidata: the item whose IMDb id (property P345) is this one.
    found = _get(
        client,
        WIKIDATA_API,
        action="query",
        list="search",
        srsearch=f"haswbstatement:P345=tt{imdb_id:07d}",
    )["query"]["search"]
    if not found:
        return None
    item_id = found[0]["title"]  # like "Q16952632"
    entity = _get(
        client,
        WIKIDATA_API,
        action="wbgetentities",
        ids=item_id,
        props="sitelinks",
        sitefilter="enwiki",
    )["entities"][item_id]
    enwiki = entity.get("sitelinks", {}).get("enwiki")
    return enwiki["title"] if enwiki else None


def read_sections(client: httpx.Client, title: str) -> dict[str, str]:
    """The article as plain text by top-level sections: {LEAD: ..., "Plot": ..., ...}.

    Subsections ("=== Home media ===") stay inside their section's text.
    """
    page = _get(
        client,
        ENWIKI_API,
        action="query",
        prop="extracts",
        titles=title,
        explaintext=1,
        exsectionformat="wiki",
        redirects=1,
    )["query"]["pages"][0]
    # split() with a group in the pattern keeps the headings: [lead, name, text, name, text, ...]
    parts = _HEADING.split(page.get("extract", ""))
    sections = {LEAD: parts[0].strip()}
    for name, text in zip(parts[1::2], parts[2::2], strict=True):
        sections[name] = text.strip()
    return sections


# A heading of any level on a line of its own: "== Reception ==", "=== Critical response ===".
_ANY_HEADING = re.compile(r"^=+ (.+?) =+$", flags=re.MULTILINE)
# Headings of the parts where critics describe the movie: "Reception", "Critical reception",
# "Critical response", "Reviews"... but not "Box office" or "Accolades".
_CRITICS_HEADING = re.compile(r"recept|critic|response|review", flags=re.IGNORECASE)


def critics_text(sections: dict[str, str]) -> str:
    """What critics say about the movie, from read_sections(); empty if the article has none.

    The part is called differently from article to article and is sometimes a subsection
    ("=== Critical reception ===" inside "Release"), so every heading of every level is
    looked at. Subsections with other headings ("=== Box office ===") are left out.
    """
    found = []
    for name, text in sections.items():
        if name == LEAD:
            continue
        # [own text, subheading, text, subheading, text, ...]
        parts = _ANY_HEADING.split(text)
        headings = [name, *parts[1::2]]
        texts = [parts[0], *parts[2::2]]
        for heading, part in zip(headings, texts, strict=True):
            if _CRITICS_HEADING.search(heading) and part.strip():
                found.append(part.strip())
    return "\n\n".join(found)


def movie_text(sections: dict[str, str]) -> str:
    """The text that describes the movie's vibe: the lead, then what critics say."""
    return "\n\n".join(part for part in (sections[LEAD], critics_text(sections)) if part)
