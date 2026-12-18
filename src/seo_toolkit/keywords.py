"""Keyword ideas and cross-page phrase overlap, using free sources only.

Keyword ideas come from Google Autocomplete. It is an unofficial endpoint:
it returns suggestions, not search volumes, and Google can change it. The
tool reports suggestions only and never states a search volume.

Overlap finds phrases that appear in the title, description or H1 of two or
more of your pages. Overlap can make pages compete with each other.
"""

import time
from collections import defaultdict
from dataclasses import dataclass

import httpx

from seo_toolkit.text import normalize, words

AUTOCOMPLETE_URL = "https://suggestqueries.google.com/complete/search"

# Common Arabic and English modifiers that people add to a seed topic.
ARABIC_MODIFIERS = ["", "سعر", "افضل", "شركة", "خدمة", "برنامج", "كيف", "اشتراك", "في السعودية", "جدة"]
ENGLISH_MODIFIERS = ["", "price", "best", "company", "service", "software", "how to", "in saudi arabia"]

STOPWORDS = {
    "في", "من", "على", "الى", "إلى", "عن", "مع", "او", "أو", "و", "هذا", "هذه", "التي", "الذي",
    "ما", "هو", "هي", "ان", "أن", "كل", "ثم", "لا", "قد", "منذ", "حتى",
    "the", "a", "an", "and", "or", "of", "to", "in", "for", "on", "with", "is", "are", "by", "at",
}


@dataclass(frozen=True)
class Suggestion:
    seed: str
    modifier: str
    text: str


def fetch_autocomplete(client: httpx.Client, query: str, lang: str = "ar") -> list[str]:
    """Return Google Autocomplete suggestions for one query. Errors return an empty list."""
    try:
        response = client.get(
            AUTOCOMPLETE_URL,
            params={"client": "firefox", "q": query, "hl": lang},
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError):
        return []
    if isinstance(data, list) and len(data) > 1 and isinstance(data[1], list):
        return [s for s in data[1] if isinstance(s, str)]
    return []


def keyword_ideas(
    client: httpx.Client, seed: str, lang: str = "ar", modifiers: list[str] | None = None, delay: float = 0.0
) -> list[Suggestion]:
    """Ask for suggestions for the seed plus each modifier. Duplicates are removed."""
    if modifiers is None:
        modifiers = ARABIC_MODIFIERS if lang == "ar" else ENGLISH_MODIFIERS
    seen: set[str] = set()
    ideas: list[Suggestion] = []
    for modifier in modifiers:
        query = f"{seed} {modifier}".strip()
        for text in fetch_autocomplete(client, query, lang=lang):
            key = normalize(text)
            if key and key not in seen:
                seen.add(key)
                ideas.append(Suggestion(seed=seed, modifier=modifier, text=text))
        if delay:
            time.sleep(delay)
    return ideas


def shared_phrases(pages: dict[str, str], size: int = 2, min_pages: int = 2) -> list[tuple[str, list[str]]]:
    """Phrases of `size` words found on at least min_pages pages.

    pages maps a URL to the text that matters for search (title, description, H1).
    Phrases made only of stopwords are ignored.
    """
    where: dict[str, set[str]] = defaultdict(set)
    for url, text in pages.items():
        tokens = [t for t in words(text) if t not in STOPWORDS]
        for i in range(len(tokens) - size + 1):
            gram = tokens[i : i + size]
            where[" ".join(gram)].add(url)
    result = [(phrase, sorted(urls)) for phrase, urls in where.items() if len(urls) >= min_pages]
    return sorted(result, key=lambda item: (-len(item[1]), item[0]))
