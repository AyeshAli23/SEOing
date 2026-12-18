from pathlib import Path

import httpx
import pytest

from seo_toolkit.web import (
    MAX_URLS,
    audit_page,
    home_page,
    is_public_url,
    keywords_page,
    make_guarded_client,
    overlap_page,
    parse_urls,
    route,
    speed_page,
)

FIXTURES = Path(__file__).parent / "fixtures"


def mock_site(pages: dict[str, str], extra: dict | None = None) -> httpx.Client:
    """A client that serves the given pages; anything else is 404."""

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if extra and url.startswith(tuple(extra)):
            for prefix, payload in extra.items():
                if url.startswith(prefix):
                    return httpx.Response(200, json=payload)
        if url in pages:
            return httpx.Response(200, text=pages[url], headers={"content-type": "text/html"})
        return httpx.Response(404, text="not found")

    return httpx.Client(transport=httpx.MockTransport(handler))


# --- URL safety ---------------------------------------------------------

@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://localhost/",
        "http://10.0.0.5/admin",
        "http://192.168.1.1/",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/",
        "file:///etc/passwd",
        "ftp://8.8.8.8/",
        "",
    ],
)
def test_private_or_non_web_urls_are_refused(url):
    assert is_public_url(url) is False


def test_public_ip_literal_is_allowed():
    assert is_public_url("https://8.8.8.8/") is True


def test_hostname_resolving_to_private_address_is_refused():
    def fake_resolver(host):
        return ["10.1.2.3"]

    assert is_public_url("https://intranet.example.com/", resolver=fake_resolver) is False


def test_guarded_client_blocks_redirect_to_private_address():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "8.8.8.8":
            return httpx.Response(302, headers={"location": "http://127.0.0.1/secret"})
        return httpx.Response(200, text="should not be reached")

    client = make_guarded_client(transport=httpx.MockTransport(handler))
    with pytest.raises(httpx.HTTPError):
        client.get("https://8.8.8.8/", follow_redirects=True)


# --- inputs --------------------------------------------------------------

def test_parse_urls_strips_blank_lines_and_duplicates():
    text = " https://a.example/ \n\nhttps://a.example/\nhttps://b.example/\n"
    assert parse_urls(text) == ["https://a.example/", "https://b.example/"]


def test_parse_urls_caps_the_count():
    text = "\n".join(f"https://e{i}.example/" for i in range(MAX_URLS + 5))
    assert len(parse_urls(text)) == MAX_URLS


# --- pages ----------------------------------------------------------------

def test_home_page_lists_all_four_tools():
    html = home_page()
    for path in ("/audit", "/speed", "/keywords", "/overlap"):
        assert f'href="{path}"' in html


def test_audit_page_shows_fix_list_for_a_page():
    html_text = (FIXTURES / "missing_meta.html").read_text(encoding="utf-8")
    client = mock_site({"https://example.com/m/": html_text})
    page = audit_page("https://example.com/m/", keyword="", client=client, delay=0)
    assert "title_missing" in page
    assert "Fix list" in page
    assert page.startswith("<!DOCTYPE html>")


def test_guarded_client_never_sends_private_targets():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(str(request.url))
        return httpx.Response(200, text="<html></html>")

    client = make_guarded_client(transport=httpx.MockTransport(handler))
    page = audit_page("http://127.0.0.1/", keyword="", client=client, delay=0)
    assert "Skipped" in page
    assert seen == []


def test_audit_page_reports_skipped_pages():
    client = mock_site({})
    page = audit_page("https://example.com/missing/", keyword="", client=client, delay=0)
    assert "Skipped" in page


def test_speed_page_without_key_explains_what_to_set():
    client = mock_site({})
    page = speed_page("https://example.com/", strategy="mobile", api_key="", client=client, delay=0)
    assert "PSI_API_KEY" in page


def test_speed_page_renders_scores_with_key():
    import json

    payload = json.loads((FIXTURES / "psi_good.json").read_text(encoding="utf-8"))
    client = mock_site({}, extra={"https://www.googleapis.com/": payload})
    page = speed_page("https://example.com/", strategy="mobile", api_key="test-key", client=client, delay=0)
    assert "<table" in page
    assert "example.com" in page


def test_keywords_page_escapes_the_seed():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=["x", ["one idea"]])

    client = httpx.Client(transport=httpx.MockTransport(handler))
    page = keywords_page("<script>alert(1)</script>", lang="en", client=client, delay=0)
    assert "<script>alert(1)" not in page
    assert "one idea" in page


def test_overlap_page_finds_shared_phrases():
    a = (FIXTURES / "overlap_a.html").read_text(encoding="utf-8")
    b = (FIXTURES / "overlap_b.html").read_text(encoding="utf-8")
    client = mock_site({"https://example.com/a/": a, "https://example.com/b/": b})
    page = overlap_page("https://example.com/a/\nhttps://example.com/b/", client=client, delay=0)
    assert "Phrase" in page
    assert "https://example.com/a/" in page


# --- routing --------------------------------------------------------------

def test_route_unknown_path_is_404():
    status, _, _ = route("GET", "/nope", {}, client=mock_site({}))
    assert status == 404


def test_route_home_is_200_html():
    status, ctype, body = route("GET", "/", {}, client=mock_site({}))
    assert status == 200
    assert ctype.startswith("text/html")
    assert "SEOing" in body
