"""On-page checks for a single HTML document.

Each rule is small and returns Issue objects. Thresholds follow common
guidance: titles 30-60 characters, descriptions 70-160 characters.
"""

from urllib.parse import urlparse

from selectolax.lexbor import LexborHTMLParser as HTMLParser

from seo_toolkit.audit.models import Issue, Severity
from seo_toolkit.audit.schema import check_schema
from seo_toolkit.text import count_phrase

TITLE_MIN, TITLE_MAX = 30, 60
DESC_MIN, DESC_MAX = 70, 160
STUFFING_LIMIT = 3  # flagged at this many uses or more


def _meta_content(tree: HTMLParser, name: str) -> str | None:
    node = tree.css_first(f'meta[name="{name}"]')
    if node is None:
        return None
    return (node.attributes.get("content") or "").strip()


def audit_html(html: str, url: str, keyword: str | None = None) -> list[Issue]:
    """Run every on-page rule against one HTML document.

    keyword: an optional target phrase. When given, the page is checked for
    keyword stuffing in the title, description and H1.
    """
    tree = HTMLParser(html)
    issues: list[Issue] = []

    def add(rule: str, severity: Severity, message: str) -> None:
        issues.append(Issue(url=url, rule=rule, severity=severity, message=message))

    # Title
    title_node = tree.css_first("title")
    title = title_node.text(strip=True) if title_node else ""
    if not title:
        add("title_missing", Severity.HIGH, "Page has no <title>.")
    elif not TITLE_MIN <= len(title) <= TITLE_MAX:
        add(
            "title_length",
            Severity.LOW,
            f"Title is {len(title)} characters; aim for {TITLE_MIN}-{TITLE_MAX}.",
        )

    # Meta description
    description = _meta_content(tree, "description")
    if not description:
        add("description_missing", Severity.HIGH, "Page has no meta description.")
    elif not DESC_MIN <= len(description) <= DESC_MAX:
        add(
            "description_length",
            Severity.LOW,
            f"Description is {len(description)} characters; aim for {DESC_MIN}-{DESC_MAX}.",
        )

    # Robots noindex
    robots = _meta_content(tree, "robots") or ""
    if "noindex" in robots.lower():
        add("noindex", Severity.HIGH, "Page is set to noindex, so search engines will not list it.")

    # Headings
    h1_count = len(tree.css("h1"))
    if h1_count != 1:
        add("h1_count", Severity.MEDIUM, f"Page has {h1_count} <h1> headings; use exactly one.")

    # Canonical
    canonical = tree.css_first('link[rel="canonical"]')
    if canonical is None:
        add("canonical_missing", Severity.MEDIUM, "Page has no canonical link.")
    else:
        href = (canonical.attributes.get("href") or "").strip()
        parsed = urlparse(href)
        if not parsed.scheme or not parsed.netloc:
            add(
                "canonical_not_absolute",
                Severity.MEDIUM,
                f"Canonical '{href}' is not an absolute URL.",
            )
        elif href.rstrip("/") != url.rstrip("/"):
            add(
                "canonical_differs",
                Severity.INFO,
                f"Canonical points to '{href}', not this URL. Confirm that is intended.",
            )

    # Images without alt text
    missing_alt = [
        img for img in tree.css("img") if img.attributes.get("alt") is None
    ]
    if missing_alt:
        add(
            "img_alt_missing",
            Severity.LOW,
            f"{len(missing_alt)} image(s) have no alt attribute.",
        )

    # Keyword stuffing
    if keyword:
        h1_node = tree.css_first("h1")
        h1 = h1_node.text(strip=True) if h1_node else ""
        for label, text in (("title", title), ("description", description or ""), ("h1", h1)):
            hits = count_phrase(text, keyword)
            if hits >= STUFFING_LIMIT:
                add(
                    "keyword_stuffing",
                    Severity.MEDIUM,
                    f"'{keyword}' appears {hits} times in the {label}. Use varied wording.",
                )

    issues.extend(check_schema(html, url))
    return issues
