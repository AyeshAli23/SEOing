"""Text helpers for Arabic and English SEO checks."""

import re
from collections import Counter

_TASHKEEL = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
_TATWEEL = "\u0640"
_ALEF_VARIANTS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})
_WORD = re.compile(r"[\w\u0600-\u06FF]+")


def normalize(text: str) -> str:
    """Lowercase, strip Arabic diacritics and tatweel, unify alef forms and ya.

    Use this before comparing keywords, so that 'مُقيم' and 'مقيم' match.
    """
    text = _TASHKEEL.sub("", text)
    text = text.replace(_TATWEEL, "")
    text = text.translate(_ALEF_VARIANTS)
    text = text.replace("ى", "ي")
    return text.lower().strip()


def _strip_conjunction(token: str) -> str:
    """Drop the attached Arabic conjunction 'و' ('and') from longer words."""
    if token.startswith("و") and len(token) > 3:
        return token[1:]
    return token


def words(text: str) -> list[str]:
    return [_strip_conjunction(t) for t in _WORD.findall(normalize(text))]


def count_phrase(text: str, phrase: str) -> int:
    """Count whole-word occurrences of a phrase in normalized text."""
    target = words(phrase)
    if not target:
        return 0
    tokens = words(text)
    n = len(target)
    return sum(1 for i in range(len(tokens) - n + 1) if tokens[i : i + n] == target)


def top_repeated_phrases(text: str, size: int = 2, min_count: int = 3) -> list[tuple[str, int]]:
    """Return word n-grams that repeat at least min_count times, most frequent first."""
    tokens = words(text)
    grams = Counter(
        " ".join(tokens[i : i + size]) for i in range(len(tokens) - size + 1)
    )
    repeated = [(g, c) for g, c in grams.items() if c >= min_count]
    return sorted(repeated, key=lambda item: (-item[1], item[0]))
