"""Fetching pages politely: robots.txt, a delay between requests, and link checks."""

import time
import urllib.robotparser
from urllib.parse import urljoin, urlparse

import httpx

USER_AGENT = "SEOing/0.1 (+https://github.com/AyeshAli23/SEOing)"


def robots_allows(robots_txt: str, url: str, agent: str = USER_AGENT) -> bool:
    """Return True if robots.txt permits fetching url for this agent."""
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(robots_txt.splitlines())
    return parser.can_fetch(agent, url)


def fetch_robots(client: httpx.Client, url: str) -> str:
    """Download robots.txt for the site of url. A missing file means allow all."""
    parts = urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        response = client.get(robots_url)
    except httpx.HTTPError:
        return ""
    return response.text if response.status_code == 200 else ""


def fetch_html(client: httpx.Client, url: str) -> tuple[int, str]:
    """Return (status_code, body). Network errors return (0, '')."""
    try:
        response = client.get(url, follow_redirects=True)
    except httpx.HTTPError:
        return 0, ""
    return response.status_code, response.text


def make_client(transport: httpx.BaseTransport | None = None, timeout: float = 15.0) -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT, "Accept-Language": "ar,en;q=0.8"},
        timeout=timeout,
        transport=transport,
    )


def polite_pause(delay: float) -> None:
    if delay > 0:
        time.sleep(delay)


def find_links(html: str, base_url: str, host: str) -> list[str]:
    """Absolute internal links (same host) found in an HTML document."""
    from selectolax.lexbor import LexborHTMLParser

    tree = LexborHTMLParser(html)
    links: list[str] = []
    for node in tree.css("a[href]"):
        href = (node.attributes.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        absolute = urljoin(base_url, href)
        if urlparse(absolute).netloc == host and absolute not in links:
            links.append(absolute)
    return links


def find_broken_links(client: httpx.Client, links: list[str], delay: float = 0.0) -> list[tuple[str, int]]:
    """Return (url, status) for links that fail with 4xx or 5xx, or cannot be reached (status 0)."""
    broken: list[tuple[str, int]] = []
    for link in links:
        try:
            status = client.head(link, follow_redirects=True).status_code
            if status in (405, 501):
                status = client.get(link, follow_redirects=True).status_code
        except httpx.HTTPError:
            status = 0
        if status == 0 or status >= 400:
            broken.append((link, status))
        polite_pause(delay)
    return broken
