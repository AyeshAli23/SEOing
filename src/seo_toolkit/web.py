"""A small local website that runs the four SEOing tools in a browser.

Pages: home, audit, speed, keywords, overlap. Each form submits to its own
path and shows the result on the same kind of page.

Safety:
- Only http and https, and only to public addresses. Every request the
  client makes, including each redirect, is checked before it is sent.
- At most MAX_URLS pages per request, with a delay between requests.
- All output is HTML-escaped.
- No API keys in the page. PSI_API_KEY is read from the environment.

This is meant to run on your own machine. Before putting it on the internet,
add rate limiting and authentication.
"""

import html as html_lib
import ipaddress
import os
import socket
from collections.abc import Callable, Iterable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import httpx

from seo_toolkit.audit import audit_html
from seo_toolkit.audit.models import Issue
from seo_toolkit.crawl import fetch_html, fetch_robots, make_client, polite_pause, robots_allows
from seo_toolkit.report import build_fix_list, sorted_issues
from seo_toolkit.summary import summarize

MAX_URLS = 10
MAX_KEYWORD_LENGTH = 80
MAX_BODY_BYTES = 64 * 1024

esc = html_lib.escape


# --- URL safety -------------------------------------------------------------

def _default_resolver(host: str) -> list[str]:
    infos = socket.getaddrinfo(host, None)
    return [info[4][0] for info in infos]


def is_public_url(url: str, resolver: Callable[[str], Iterable[str]] | None = None) -> bool:
    """True only for http(s) URLs whose host resolves to public addresses."""
    if not url:
        return False
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    host = parts.hostname
    try:
        addresses = [host] if _is_ip_literal(host) else list((resolver or _default_resolver)(host))
    except OSError:
        return False
    if not addresses:
        return False
    for address in addresses:
        try:
            ip = ipaddress.ip_address(address.split("%")[0])
        except ValueError:
            return False
        if not ip.is_global:
            return False
    return True


def _is_ip_literal(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def make_guarded_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """An HTTP client that refuses any request, redirects included, to a non-public address."""

    def check(request: httpx.Request) -> None:
        if not is_public_url(str(request.url)):
            raise httpx.RequestError(f"Blocked: {request.url} is not a public web address", request=request)

    client = make_client(transport=transport)
    client.event_hooks = {"request": [check]}
    return client


# --- inputs -----------------------------------------------------------------

def parse_urls(text: str) -> list[str]:
    """One URL per line. Blank lines and duplicates are dropped; the list is capped at MAX_URLS."""
    seen: list[str] = []
    for line in text.splitlines():
        url = line.strip()
        if url and url not in seen:
            seen.append(url)
    return seen[:MAX_URLS]


def _field(form: dict, name: str) -> str:
    value = form.get(name, "")
    return value.strip() if isinstance(value, str) else ""


# --- layout -----------------------------------------------------------------

_CSS = """
:root { --ink:#1f2933; --muted:#52606d; --line:#d9e2ec; --bg:#f7f9fb; --accent:#1d4ed8; }
* { box-sizing: border-box; }
body { margin:0; font-family: system-ui, "Segoe UI", Tahoma, sans-serif; color:var(--ink); background:var(--bg); line-height:1.5; }
header { background:#fff; border-bottom:1px solid var(--line); padding:.75rem 1.25rem; }
header a { color:var(--ink); text-decoration:none; font-weight:700; margin-inline-end:1rem; }
nav a { color:var(--accent); text-decoration:none; margin-inline-end:.9rem; }
main { max-width:960px; margin:1.5rem auto; padding:0 1rem; }
h1 { font-size:1.5rem; margin:.25rem 0 1rem; }
h2 { font-size:1.15rem; margin:1.5rem 0 .5rem; }
form { background:#fff; border:1px solid var(--line); border-radius:8px; padding:1rem; display:grid; gap:.75rem; }
label { display:grid; gap:.25rem; font-weight:600; }
textarea, input, select { font:inherit; padding:.5rem; border:1px solid var(--line); border-radius:6px; }
textarea { min-height:7rem; direction:ltr; }
button { font:inherit; font-weight:600; background:var(--accent); color:#fff; border:0; border-radius:6px; padding:.6rem 1rem; cursor:pointer; justify-self:start; }
.card { background:#fff; border:1px solid var(--line); border-radius:8px; padding:1rem; margin-top:1rem; }
.note { color:var(--muted); font-size:.95rem; }
.error { border-color:#e0a4a4; background:#fff5f5; }
table { border-collapse:collapse; width:100%; background:#fff; font-size:.95rem; }
th, td { border:1px solid var(--line); padding:.45rem .55rem; text-align:start; vertical-align:top; }
th { background:#f0f4f8; }
td.high { color:#9b1c1c; font-weight:600; } td.medium { color:#92400e; font-weight:600; }
code { background:#f0f4f8; padding:.1rem .3rem; border-radius:3px; direction:ltr; unicode-bidi:embed; }
ul.tools { list-style:none; padding:0; display:grid; gap:.75rem; }
ul.tools a { display:block; background:#fff; border:1px solid var(--line); border-radius:8px; padding:.9rem 1rem; color:var(--ink); text-decoration:none; }
ul.tools a strong { color:var(--accent); }
"""

_NAV = (
    '<header><a href="/">SEOing</a>'
    '<nav><a href="/audit">Audit</a><a href="/speed">Speed</a>'
    '<a href="/keywords">Keywords</a><a href="/overlap">Overlap</a></nav></header>'
)


def layout(title: str, body: str) -> str:
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{esc(title)} · SEOing</title><style>{_CSS}</style></head>"
        f"<body>{_NAV}<main>{body}</main></body></html>\n"
    )


def _error(message: str) -> str:
    return f'<div class="card error"><p>{esc(message)}</p></div>'


def _issues_table(issues: list[Issue], pages_checked: int) -> str:
    if not issues:
        return '<p class="card">No issues found by the on-page rules.</p>'
    rows = []
    for number, fix in enumerate(build_fix_list(issues), start=1):
        rows.append(
            f"<tr><td>{number}</td><td class=\"{esc(fix['severity'])}\">{esc(fix['severity'])}</td>"
            f"<td>{esc(fix['effort'])}</td><td>{fix['pages']}</td>"
            f"<td><code>{esc(fix['rule'])}</code></td><td>{esc(fix['action'])}</td></tr>"
        )
    detail = []
    for issue in sorted_issues(issues):
        detail.append(
            f"<tr><td>{esc(issue.severity.value)}</td><td>{esc(issue.url)}</td>"
            f"<td><code>{esc(issue.rule)}</code></td><td>{esc(issue.message)}</td></tr>"
        )
    return (
        f'<div class="card"><p>{esc(summarize(issues, pages_checked))}</p></div>'
        "<h2>Fix list</h2><table><thead><tr><th>#</th><th>Impact</th><th>Effort</th><th>Pages</th>"
        "<th>Rule</th><th>What to do</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"
        "<h2>Details</h2><table><thead><tr><th>Impact</th><th>Page</th><th>Rule</th><th>Detail</th></tr></thead>"
        "<tbody>" + "".join(detail) + "</tbody></table>"
    )


def _urls_field(value: str = "") -> str:
    return (
        '<label>Page URLs (one per line, up to '
        f"{MAX_URLS})<textarea name=\"urls\" required>{esc(value)}</textarea></label>"
    )


# --- pages ------------------------------------------------------------------

def home_page() -> str:
    body = (
        "<h1>SEOing</h1>"
        '<p class="note">Technical SEO checks for public pages. Each tool uses free data sources and never invents numbers.</p>'
        '<ul class="tools">'
        '<li><a href="/audit"><strong>Audit</strong><br>Titles, descriptions, canonicals, headings, alt text, schema, and a prioritized fix list.</a></li>'
        '<li><a href="/speed"><strong>Speed</strong><br>PageSpeed Insights lab scores. Needs a PSI_API_KEY for reliable results.</a></li>'
        '<li><a href="/keywords"><strong>Keywords</strong><br>Ideas from Google Autocomplete. Suggestions only, no search volumes.</a></li>'
        '<li><a href="/overlap"><strong>Overlap</strong><br>Phrases shared by two or more of your pages.</a></li>'
        "</ul>"
    )
    return layout("Home", body)


def _audit_form(urls: str = "", keyword: str = "") -> str:
    return (
        "<h1>Audit pages</h1>"
        '<form method="post" action="/audit">'
        f"{_urls_field(urls)}"
        f'<label>Target phrase (optional)<input name="keyword" value="{esc(keyword)}"></label>'
        "<button>Run audit</button></form>"
    )


def audit_page(urls_text: str, keyword: str, client: httpx.Client, delay: float = 1.0) -> str:
    urls = parse_urls(urls_text)
    if not urls:
        return layout("Audit", _audit_form() + _error("Enter at least one URL."))
    issues: list[Issue] = []
    checked = 0
    skipped: list[str] = []
    robots_cache: dict[str, str] = {}
    for url in urls:
        host = urlparse(url).netloc
        if host not in robots_cache:
            robots_cache[host] = fetch_robots(client, url)
        if not robots_allows(robots_cache[host], url):
            skipped.append(f"{url} (blocked by robots.txt)")
            continue
        status, page_html = fetch_html(client, url)
        polite_pause(delay)
        if status != 200:
            reason = f"status {status}" if status else "no response or blocked"
            skipped.append(f"{url} ({reason})")
            continue
        checked += 1
        issues.extend(audit_html(page_html, url, keyword=keyword or None))
    notes = "".join(f'<li class="note">Skipped {esc(item)}</li>' for item in skipped)
    result = (
        f'<p class="note">Pages checked: {checked}. Issues found: {len(issues)}.</p>'
        + (f"<ul>{notes}</ul>" if notes else "")
        + _issues_table(issues, checked)
    )
    return layout("Audit", _audit_form(urls_text, keyword) + result)


def _speed_form(urls: str = "", strategy: str = "mobile") -> str:
    options = "".join(
        f'<option value="{s}"{" selected" if s == strategy else ""}>{s}</option>' for s in ("mobile", "desktop")
    )
    return (
        "<h1>Page speed</h1>"
        '<form method="post" action="/speed">'
        f"{_urls_field(urls)}"
        f'<label>Strategy<select name="strategy">{options}</select></label>'
        "<button>Measure</button></form>"
    )


def speed_page(urls_text: str, strategy: str, api_key: str, client: httpx.Client, delay: float = 2.0) -> str:
    from seo_toolkit.speed import fetch_pagespeed, parse_pagespeed, speed_issues

    if strategy not in ("mobile", "desktop"):
        strategy = "mobile"
    urls = parse_urls(urls_text)
    hint = (
        ""
        if api_key
        else '<p class="card note">Set the PSI_API_KEY environment variable for reliable results. '
        "Without a key, Google often rate-limits requests.</p>"
    )
    if not urls:
        return layout("Speed", _speed_form(urls_text, strategy) + _error("Enter at least one URL.") + hint)

    rows, issues, skipped = [], [], []
    for index, url in enumerate(urls):
        try:
            data = fetch_pagespeed(client, url, strategy=strategy, api_key=api_key or None)
        except httpx.HTTPError as error:
            skipped.append(f"{url} ({error.__class__.__name__})")
            continue
        result = parse_pagespeed(data, url, strategy)
        issues.extend(speed_issues(result))
        score = "n/a" if result.performance_score is None else f"{round(result.performance_score * 100)}/100"
        lcp = "n/a" if result.lcp_ms is None else f"{result.lcp_ms / 1000:.1f} s"
        cls = "n/a" if result.cls is None else f"{result.cls:.2f}"
        tbt = "n/a" if result.tbt_ms is None else f"{result.tbt_ms:.0f} ms"
        rows.append(f"<tr><td>{esc(url)}</td><td>{score}</td><td>{lcp}</td><td>{cls}</td><td>{tbt}</td></tr>")
        if index < len(urls) - 1:
            polite_pause(delay)

    if rows:
        table = (
            "<table><thead><tr><th>Page</th><th>Score</th><th>LCP</th><th>CLS</th><th>TBT</th></tr></thead>"
            "<tbody>" + "".join(rows) + "</tbody></table>"
        )
    else:
        table = '<p class="card">No pages were measured.</p>'
    notes = "".join(f'<li class="note">Skipped {esc(item)}</li>' for item in skipped)
    items = "".join(f"<li><code>{esc(i.rule)}</code> ({esc(i.severity.value)}) {esc(i.url)}</li>" for i in issues)
    body = (
        _speed_form(urls_text, strategy)
        + hint
        + '<p class="note">Lab measurements from PageSpeed Insights (Lighthouse), not real visitor data.</p>'
        + table
        + (f"<ul>{notes}</ul>" if notes else "")
        + (f"<h2>Issues</h2><ul>{items}</ul>" if items else "")
    )
    return layout("Speed", body)


def _keywords_form(seed: str = "", lang: str = "ar") -> str:
    options = "".join(
        f'<option value="{code}"{" selected" if code == lang else ""}>{label}</option>'
        for code, label in (("ar", "Arabic"), ("en", "English"))
    )
    return (
        "<h1>Keyword ideas</h1>"
        '<form method="post" action="/keywords">'
        f'<label>Topic<input name="seed" value="{esc(seed)}" maxlength="{MAX_KEYWORD_LENGTH}" required></label>'
        f'<label>Language<select name="lang">{options}</select></label>'
        "<button>Get ideas</button></form>"
    )


def keywords_page(seed: str, lang: str, client: httpx.Client, delay: float = 1.0) -> str:
    from seo_toolkit.keywords import keyword_ideas

    seed = seed.strip()[:MAX_KEYWORD_LENGTH]
    if lang not in ("ar", "en"):
        lang = "ar"
    if not seed:
        return layout("Keywords", _keywords_form(lang=lang) + _error("Enter a topic."))
    ideas = keyword_ideas(client, seed, lang=lang, delay=delay)
    rows = "".join(
        f"<tr><td>{esc(i.text)}</td><td>{esc(i.modifier or '(seed only)')}</td></tr>" for i in ideas
    ) or '<tr><td colspan="2">No suggestions returned.</td></tr>'
    body = (
        _keywords_form(seed, lang)
        + '<p class="note">Source: Google Autocomplete (unofficial). These are suggestions, not search volumes.</p>'
        + f'<table><thead><tr><th>Suggestion</th><th>Found with modifier</th></tr></thead><tbody>{rows}</tbody></table>'
    )
    return layout("Keywords", body)


def _overlap_form(urls: str = "") -> str:
    return "<h1>Phrase overlap</h1><form method=\"post\" action=\"/overlap\">" + _urls_field(urls) + "<button>Compare</button></form>"


def _page_phrase_text(page_html: str) -> str:
    from selectolax.lexbor import LexborHTMLParser

    tree = LexborHTMLParser(page_html)
    title = tree.css_first("title")
    description = tree.css_first('meta[name="description"]')
    h1 = tree.css_first("h1")
    parts = [
        title.text(strip=True) if title else "",
        (description.attributes.get("content") or "") if description else "",
        h1.text(strip=True) if h1 else "",
    ]
    return " ".join(parts)


def overlap_page(urls_text: str, client: httpx.Client, delay: float = 1.0) -> str:
    from seo_toolkit.keywords import shared_phrases

    urls = parse_urls(urls_text)
    if len(urls) < 2:
        return layout("Overlap", _overlap_form(urls_text) + _error("Enter at least two URLs to compare."))
    pages: dict[str, str] = {}
    skipped: list[str] = []
    robots_cache: dict[str, str] = {}
    for url in urls:
        host = urlparse(url).netloc
        if host not in robots_cache:
            robots_cache[host] = fetch_robots(client, url)
        if not robots_allows(robots_cache[host], url):
            skipped.append(f"{url} (blocked by robots.txt)")
            continue
        status, page_html = fetch_html(client, url)
        polite_pause(delay)
        if status != 200:
            skipped.append(f"{url} (status {status or 'no response'})")
            continue
        pages[url] = _page_phrase_text(page_html)
    found = shared_phrases(pages, size=2, min_pages=2)
    rows = "".join(
        f"<tr><td>{esc(phrase)}</td><td>{esc(', '.join(page_urls))}</td></tr>" for phrase, page_urls in found[:50]
    ) or '<tr><td colspan="2">No shared phrases found.</td></tr>'
    notes = "".join(f'<li class="note">Skipped {esc(item)}</li>' for item in skipped)
    body = (
        _overlap_form(urls_text)
        + '<p class="note">Phrases in the title, description or H1 of two or more pages. Check whether each page has a distinct purpose.</p>'
        + f'<table><thead><tr><th>Phrase</th><th>Pages</th></tr></thead><tbody>{rows}</tbody></table>'
        + (f"<ul>{notes}</ul>" if notes else "")
    )
    return layout("Overlap", body)


# --- routing ----------------------------------------------------------------

def route(
    method: str,
    path: str,
    form: dict,
    client: httpx.Client | None = None,
    api_key: str | None = None,
) -> tuple[int, str, str]:
    """Return (status, content_type, body). Each tool page accepts GET (empty form) and POST (results)."""
    html_type = "text/html; charset=utf-8"
    if path == "/":
        return 200, html_type, home_page()
    tools = {"/audit", "/speed", "/keywords", "/overlap"}
    if path not in tools:
        return 404, html_type, layout("Not found", _error("That page does not exist."))
    if method != "POST":
        forms = {
            "/audit": lambda: layout("Audit", _audit_form()),
            "/speed": lambda: layout("Speed", _speed_form()),
            "/keywords": lambda: layout("Keywords", _keywords_form()),
            "/overlap": lambda: layout("Overlap", _overlap_form()),
        }
        return 200, html_type, forms[path]()

    owns_client = client is None
    active = client or make_guarded_client()
    try:
        if path == "/audit":
            body = audit_page(_field(form, "urls"), _field(form, "keyword"), active, delay=1.0)
        elif path == "/speed":
            key = api_key if api_key is not None else os.environ.get("PSI_API_KEY", "")
            body = speed_page(_field(form, "urls"), _field(form, "strategy"), key, active, delay=2.0)
        elif path == "/keywords":
            body = keywords_page(_field(form, "seed"), _field(form, "lang"), active, delay=1.0)
        else:
            body = overlap_page(_field(form, "urls"), active, delay=1.0)
    finally:
        if owns_client:
            active.close()
    return 200, html_type, body


def _make_handler():
    class Handler(BaseHTTPRequestHandler):
        def _respond(self, method: str, form: dict) -> None:
            path = urlparse(self.path).path
            try:
                status, ctype, body = route(method, path, form)
            except Exception:  # keep internal details out of the page
                status, ctype, body = 500, "text/html; charset=utf-8", layout(
                    "Error", _error("Something went wrong. Try again with fewer URLs.")
                )
            data = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            query = parse_qs(urlparse(self.path).query)
            self._respond("GET", {k: v[0] for k, v in query.items()})

        def do_POST(self) -> None:  # noqa: N802
            length = min(int(self.headers.get("Content-Length") or 0), MAX_BODY_BYTES)
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            form = {k: v[0] for k, v in parse_qs(raw).items()}
            self._respond("POST", form)

        def log_message(self, format, *args):  # noqa: A002
            return

    return Handler


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), _make_handler())
    print(f"SEOing running at http://{host}:{port}  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
