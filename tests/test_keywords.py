from pathlib import Path

import httpx

from selectolax.lexbor import LexborHTMLParser

from seo_toolkit.keywords import fetch_autocomplete, keyword_ideas, shared_phrases

FIXTURES = Path(__file__).parent / "fixtures"


def autocomplete_handler(suggestions_by_query):
    def handler(request: httpx.Request) -> httpx.Response:
        query = request.url.params.get("q", "")
        items = suggestions_by_query.get(query, [])
        return httpx.Response(200, json=[query, items])

    return handler


def test_fetch_autocomplete_reads_suggestions():
    client = httpx.Client(transport=httpx.MockTransport(autocomplete_handler({"تتبع المركبات": ["تتبع المركبات بالجوال", "تتبع المركبات جدة"]})))
    assert fetch_autocomplete(client, "تتبع المركبات") == ["تتبع المركبات بالجوال", "تتبع المركبات جدة"]


def test_fetch_autocomplete_error_returns_empty_list():
    def handler(request):
        return httpx.Response(503)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert fetch_autocomplete(client, "أي شيء") == []


def test_fetch_autocomplete_bad_json_returns_empty_list():
    def handler(request):
        return httpx.Response(200, text="not json")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert fetch_autocomplete(client, "أي شيء") == []


def test_keyword_ideas_dedupes_across_modifiers():
    suggestions = {
        "تتبع المركبات": ["تتبع المركبات", "تتبع المركبات بالجوال"],
        "تتبع المركبات سعر": ["تتبع المركبات بالجوال", "تتبع المركبات سعر الاشتراك"],
    }
    client = httpx.Client(transport=httpx.MockTransport(autocomplete_handler(suggestions)))
    ideas = keyword_ideas(client, "تتبع المركبات", lang="ar", modifiers=["", "سعر"])
    texts = [i.text for i in ideas]
    assert texts == ["تتبع المركبات", "تتبع المركبات بالجوال", "تتبع المركبات سعر الاشتراك"]
    assert ideas[0].modifier == ""


def test_keyword_ideas_never_include_volumes():
    client = httpx.Client(transport=httpx.MockTransport(autocomplete_handler({"x": ["x y"]})))
    ideas = keyword_ideas(client, "x", lang="en", modifiers=[""])
    assert all(not hasattr(i, "volume") for i in ideas)


def test_shared_phrases_finds_overlap_between_pages():
    pages = {
        "https://example.com/a/": "خدمة تتبع المركبات للشركات",
        "https://example.com/b/": "نظام تتبع المركبات وإدارة الأسطول",
    }
    found = dict(shared_phrases(pages, size=2, min_pages=2))
    assert found["تتبع المركبات"] == ["https://example.com/a/", "https://example.com/b/"]


def test_shared_phrases_ignores_stopword_only_phrases():
    pages = {"a": "في من على", "b": "في من على"}
    assert shared_phrases(pages, size=2, min_pages=2) == []


def test_shared_phrases_on_fixture_pages():
    pages = {
        "https://example.com/a/": (FIXTURES / "overlap_a.html").read_text(encoding="utf-8"),
        "https://example.com/b/": (FIXTURES / "overlap_b.html").read_text(encoding="utf-8"),
    }
    text = {}
    for url, html in pages.items():
        tree = LexborHTMLParser(html)
        text[url] = " ".join(
            [tree.css_first("title").text(), tree.css_first('meta[name="description"]').attributes["content"]]
        )
    found = dict(shared_phrases(text, size=2, min_pages=2))
    assert "تتبع المركبات" in found
