import httpx

from seo_toolkit.crawl import (
    find_broken_links,
    find_links,
    fetch_html,
    fetch_robots,
    robots_allows,
)

ROBOTS = "User-agent: *\nDisallow: /private/\n"


def test_robots_blocks_disallowed_path():
    assert not robots_allows(ROBOTS, "https://example.com/private/page")
    assert robots_allows(ROBOTS, "https://example.com/rasid/")


def test_empty_robots_allows_everything():
    assert robots_allows("", "https://example.com/anything")


def test_fetch_robots_reads_file_from_site_root():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/robots.txt"
        return httpx.Response(200, text=ROBOTS)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert "Disallow: /private/" in fetch_robots(client, "https://example.com/rasid/")


def test_fetch_html_returns_status_and_body():
    def handler(request):
        return httpx.Response(200, text="<html>ok</html>")

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert fetch_html(client, "https://example.com/") == (200, "<html>ok</html>")


def test_fetch_html_network_error_returns_zero():
    def handler(request):
        raise httpx.ConnectError("boom", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert fetch_html(client, "https://example.com/") == (0, "")


def test_find_links_keeps_only_internal_absolute_urls():
    html = """
    <a href="/about">About</a>
    <a href="https://example.com/contact">Contact</a>
    <a href="https://other.com/x">External</a>
    <a href="#top">Top</a>
    <a href="mailto:a@b.com">Mail</a>
    <a href="/about">Duplicate</a>
    """
    links = find_links(html, "https://example.com/", host="example.com")
    assert links == ["https://example.com/about", "https://example.com/contact"]


def test_find_broken_links_reports_404_and_unreachable():
    def handler(request):
        if request.url.path == "/ok":
            return httpx.Response(200)
        if request.url.path == "/gone":
            return httpx.Response(404)
        raise httpx.ConnectError("down", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    links = ["https://example.com/ok", "https://example.com/gone", "https://example.com/down"]
    broken = find_broken_links(client, links)
    assert broken == [("https://example.com/gone", 404), ("https://example.com/down", 0)]


ROBOTS_WILDCARDS = """User-agent: *
Disallow: /*.html$
Disallow: /*?
Disallow: /wp-admin
Allow: /wp-admin/admin-ajax.php
"""


def test_wildcard_end_anchor_blocks_html_pages():
    assert robots_allows(ROBOTS_WILDCARDS, "https://example.com/news/item.html") is False


def test_end_anchor_does_not_block_longer_paths():
    assert robots_allows(ROBOTS_WILDCARDS, "https://example.com/news/item.html/more") is True


def test_wildcard_blocks_query_strings():
    assert robots_allows(ROBOTS_WILDCARDS, "https://example.com/a?x=1") is False


def test_longer_allow_rule_wins_over_disallow():
    assert robots_allows(ROBOTS_WILDCARDS, "https://example.com/wp-admin/admin-ajax.php") is True
    assert robots_allows(ROBOTS_WILDCARDS, "https://example.com/wp-admin/x") is False


def test_normal_paths_allowed():
    assert robots_allows(ROBOTS_WILDCARDS, "https://example.com/about/") is True
