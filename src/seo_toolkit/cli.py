from pathlib import Path

import httpx
import typer

from seo_toolkit import __version__
from seo_toolkit.audit import audit_html
from seo_toolkit.audit.models import Issue, Severity
from seo_toolkit.crawl import (
    fetch_html,
    fetch_robots,
    find_broken_links,
    find_links,
    make_client,
    polite_pause,
    robots_allows,
)
from seo_toolkit.report import to_csv, to_html, to_markdown

app = typer.Typer(
    help="SEOing: technical SEO audits and prioritized fix lists.",
    no_args_is_help=True,
)


@app.callback()
def main() -> None:
    """SEOing command group. Run 'toolkit COMMAND --help' for details."""


@app.command()
def version() -> None:
    """Print the toolkit version."""
    typer.echo(__version__)


@app.command("audit-file")
def audit_file(
    path: Path = typer.Argument(..., help="Local HTML file to audit."),
    url: str = typer.Option(..., "--url", help="The page's public URL, used in the report."),
    keyword: str | None = typer.Option(None, "--keyword", help="Target phrase to check for stuffing."),
    csv_out: Path | None = typer.Option(None, "--csv", help="Also write the issues to this CSV file."),
    html_out: Path | None = typer.Option(None, "--html", help="Also write an HTML report to this file."),
) -> None:
    """Audit one saved HTML file. Good for testing before a page goes live."""
    page_html = path.read_text(encoding="utf-8")
    issues = audit_html(page_html, url, keyword=keyword)
    typer.echo(to_markdown(issues, pages_checked=1))
    if csv_out:
        csv_out.write_text(to_csv(issues), encoding="utf-8")
    if html_out:
        html_out.write_text(to_html(issues, pages_checked=1), encoding="utf-8")


@app.command()
def audit(
    urls: list[str] = typer.Argument(..., help="One or more public page URLs."),
    keyword: str | None = typer.Option(None, "--keyword", help="Target phrase to check for stuffing."),
    delay: float = typer.Option(1.0, "--delay", help="Seconds to wait between requests."),
    check_links: bool = typer.Option(False, "--check-links", help="Also test internal links for errors."),
    csv_out: Path | None = typer.Option(None, "--csv", help="Also write the issues to this CSV file."),
    report_out: Path | None = typer.Option(None, "--report", help="Also write the Markdown report to this file."),
    html_out: Path | None = typer.Option(None, "--html", help="Also write an HTML report to this file."),
) -> None:
    """Fetch public pages, respecting robots.txt, and run the on-page rules."""
    client = make_client()
    issues = []
    checked = 0
    robots_cache: dict[str, str] = {}

    for url in urls:
        host = url.split("/")[2]
        if host not in robots_cache:
            robots_cache[host] = fetch_robots(client, url)
        if not robots_allows(robots_cache[host], url):
            typer.echo(f"Skipped (blocked by robots.txt): {url}", err=True)
            continue

        status, html = fetch_html(client, url)
        polite_pause(delay)
        if status != 200:
            typer.echo(f"Skipped (status {status}): {url}", err=True)
            continue

        checked += 1
        issues.extend(audit_html(html, url, keyword=keyword))

        if check_links:
            links = find_links(html, url, host=url.split("/")[2])
            for link, link_status in find_broken_links(client, links, delay=delay):
                issues.append(
                    Issue(
                        url=url,
                        rule="broken_link",
                        severity=Severity.MEDIUM,
                        message=f"Link to {link} returned status {link_status or 'no response'}.",
                    )
                )

    report = to_markdown(issues, pages_checked=checked)
    typer.echo(report)
    if report_out:
        report_out.write_text(report, encoding="utf-8")
    if csv_out:
        csv_out.write_text(to_csv(issues), encoding="utf-8")
    if html_out:
        html_out.write_text(to_html(issues, pages_checked=checked), encoding="utf-8")


@app.command()
def speed(
    urls: list[str] = typer.Argument(..., help="One or more public page URLs."),
    strategy: str = typer.Option("mobile", "--strategy", help="mobile or desktop."),
    delay: float = typer.Option(2.0, "--delay", help="Seconds between API calls."),
    report_out: Path | None = typer.Option(None, "--report", help="Also write the Markdown report to this file."),
) -> None:
    """Measure lab speed with PageSpeed Insights. Set PSI_API_KEY for a higher quota."""
    from seo_toolkit.speed import fetch_pagespeed, parse_pagespeed, speed_issues

    if strategy not in ("mobile", "desktop"):
        raise typer.BadParameter("Use mobile or desktop.", param_hint="--strategy")

    client = make_client()
    issues: list[Issue] = []
    lines = [
        "# SEOing speed report",
        "",
        "These are lab measurements from PageSpeed Insights (Lighthouse), not real visitor data.",
        "",
        f"Strategy: {strategy}",
        "",
        "| Page | Score | LCP | CLS | TBT |",
        "|---|---|---|---|---|",
    ]
    measured = 0
    for index, url in enumerate(urls):
        try:
            data = fetch_pagespeed(client, url, strategy=strategy)
        except httpx.HTTPError as error:
            typer.echo(f"Skipped {url}: {error}", err=True)
            continue
        result = parse_pagespeed(data, url, strategy)
        issues.extend(speed_issues(result))
        score = "n/a" if result.performance_score is None else f"{round(result.performance_score * 100)}/100"
        lcp = "n/a" if result.lcp_ms is None else f"{result.lcp_ms / 1000:.1f} s"
        cls = "n/a" if result.cls is None else f"{result.cls:.2f}"
        tbt = "n/a" if result.tbt_ms is None else f"{result.tbt_ms:.0f} ms"
        lines.append(f"| {url} | {score} | {lcp} | {cls} | {tbt} |")
        measured += 1
        if index < len(urls) - 1:
            polite_pause(delay)

    if measured == 0:
        lines += ["", "No pages were measured. See the messages above for the reason."]
    lines += ["", "## Issues", ""]
    if issues:
        lines += [f"- `{i.rule}` ({i.severity.value}) {i.url}: {i.message}" for i in issues]
    elif measured:
        lines.append("No speed issues found.")
    else:
        lines.append("Nothing was measured, so no speed issues can be reported.")
    report = "\n".join(lines) + "\n"
    typer.echo(report)
    if report_out:
        report_out.write_text(report, encoding="utf-8")


@app.command()
def keywords(
    seed: str = typer.Argument(..., help="A topic in Arabic or English, such as 'تتبع المركبات'."),
    lang: str = typer.Option("ar", "--lang", help="ar or en. Sets the language of suggestions."),
    delay: float = typer.Option(1.0, "--delay", help="Seconds between suggestion requests."),
    csv_out: Path | None = typer.Option(None, "--csv", help="Also write the suggestions to CSV."),
) -> None:
    """List keyword ideas from Google Autocomplete. Suggestions only, no search volumes."""
    from seo_toolkit.keywords import keyword_ideas

    if lang not in ("ar", "en"):
        raise typer.BadParameter("Use ar or en.", param_hint="--lang")
    client = make_client()
    ideas = keyword_ideas(client, seed, lang=lang, delay=delay)
    lines = [
        f"# Keyword ideas for: {seed}",
        "",
        "Source: Google Autocomplete (unofficial). These are suggestions, not search volumes.",
        "",
        "| Suggestion | Found with modifier |",
        "|---|---|",
    ]
    lines += [f"| {i.text} | {i.modifier or '(seed only)'} |" for i in ideas]
    typer.echo("\n".join(lines))
    if csv_out:
        import csv

        with csv_out.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(["suggestion", "modifier"])
            writer.writerows((i.text, i.modifier) for i in ideas)


@app.command()
def overlap(
    urls: list[str] = typer.Argument(..., help="Your page URLs to compare."),
    delay: float = typer.Option(1.0, "--delay", help="Seconds between page requests."),
) -> None:
    """Find phrases that appear on two or more of your pages (possible competition between them)."""
    from selectolax.lexbor import LexborHTMLParser

    from seo_toolkit.crawl import fetch_html, fetch_robots, robots_allows
    from seo_toolkit.keywords import shared_phrases

    client = make_client()
    robots_cache: dict[str, str] = {}
    pages: dict[str, str] = {}
    for url in urls:
        host = url.split("/")[2]
        if host not in robots_cache:
            robots_cache[host] = fetch_robots(client, url)
        if not robots_allows(robots_cache[host], url):
            typer.echo(f"Skipped (blocked by robots.txt): {url}", err=True)
            continue
        status, html = fetch_html(client, url)
        polite_pause(delay)
        if status != 200:
            typer.echo(f"Skipped (status {status}): {url}", err=True)
            continue
        tree = LexborHTMLParser(html)
        title = tree.css_first("title")
        description = tree.css_first('meta[name="description"]')
        h1 = tree.css_first("h1")
        parts = [
            title.text(strip=True) if title else "",
            (description.attributes.get("content") or "") if description else "",
            h1.text(strip=True) if h1 else "",
        ]
        pages[url] = " ".join(parts)

    found = shared_phrases(pages, size=2, min_pages=2)
    lines = [
        "# Phrase overlap across pages",
        "",
        "Phrases in the title, description or H1 of two or more pages. Check whether each page has a distinct purpose.",
        "",
        "| Phrase | Pages |",
        "|---|---|",
    ]
    lines += [f"| {phrase} | {', '.join(page_urls)} |" for phrase, page_urls in found[:50]] or ["| none found | |"]
    typer.echo("\n".join(lines))


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host", help="Address to listen on. Keep 127.0.0.1 unless you add protection."),
    port: int = typer.Option(8000, "--port", help="Port to listen on."),
) -> None:
    """Run the local website with the audit, speed, keywords and overlap tools."""
    from seo_toolkit.web import serve as run_server

    run_server(host=host, port=port)
