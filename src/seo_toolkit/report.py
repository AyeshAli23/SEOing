"""Reports: Markdown and HTML, with a prioritized fix list.

Priority = impact first (severity), then effort (smaller effort first), then
the number of pages affected. Effort values are estimates for a typical
website and are listed in EFFORT below, so they can be argued with.
"""

import csv
import html as html_lib
from collections import defaultdict
from io import StringIO

from seo_toolkit.audit.models import Issue, Severity
from seo_toolkit.summary import summarize

_ORDER = {Severity.HIGH: 0, Severity.MEDIUM: 1, Severity.LOW: 2, Severity.INFO: 3}
_IMPACT = {Severity.HIGH: 3, Severity.MEDIUM: 2, Severity.LOW: 1, Severity.INFO: 0}
_EFFORT_NAME = {1: "low", 2: "medium", 3: "high"}

# Effort on a 1 (minutes) to 3 (days) scale, per rule.
EFFORT = {
    "title_missing": 1, "title_length": 1, "description_missing": 1, "description_length": 1,
    "noindex": 1, "h1_count": 1, "canonical_missing": 1, "canonical_not_absolute": 1,
    "canonical_differs": 1, "img_alt_missing": 2, "keyword_stuffing": 2, "broken_link": 2,
    "schema_parse_error": 2, "price_not_numeric": 2, "faq_empty_answer": 2, "faq_no_questions": 2,
    "organization_multiple_types": 2, "logo_http": 1, "geo_not_numeric": 1,
    "postal_code_placeholder": 1, "performance_score_poor": 3, "performance_score_low": 2,
    "lcp_poor": 3, "lcp_slow": 2, "cls_poor": 2, "cls_high": 2, "tbt_high": 3,
}
DEFAULT_EFFORT = 2

ACTION = {
    "title_missing": "Add a unique title that names the page topic and the brand.",
    "title_length": "Rewrite the title to 30-60 characters.",
    "description_missing": "Write a meta description of 70-160 characters that matches what the page offers.",
    "description_length": "Rewrite the description to 70-160 characters.",
    "noindex": "Remove noindex if the page should appear in search results.",
    "h1_count": "Keep one H1 for the page topic; change other headings to H2 or H3.",
    "canonical_missing": "Add a canonical link pointing to the page's own absolute URL.",
    "canonical_not_absolute": "Use the full address (https://...) in the canonical link.",
    "canonical_differs": "Confirm the canonical is intended. If not, point it to this page.",
    "img_alt_missing": "Add alt text that describes each image.",
    "keyword_stuffing": "Replace repeated phrases with varied wording in the title, description and H1.",
    "broken_link": "Fix or remove the link, or redirect it to the right page.",
    "schema_parse_error": "Fix the JSON syntax in the structured data block (check commas and brackets).",
    "price_not_numeric": "Use a numeric price, or remove it and use a 'contact us' offer.",
    "faq_empty_answer": "Write an answer for each FAQ question.",
    "faq_no_questions": "Add the questions to the FAQPage, or remove the markup.",
    "organization_multiple_types": "Use one @type for the organization.",
    "logo_http": "Change the logo URL to https://.",
    "geo_not_numeric": "Use plain numbers for latitude and longitude.",
    "postal_code_placeholder": "Replace the placeholder with the real postal code.",
    "performance_score_poor": "Reduce page weight, defer scripts, and optimize images.",
    "performance_score_low": "Review the speed report's largest opportunities.",
    "lcp_poor": "Optimize the largest element above the fold (image size, server response, render-blocking CSS).",
    "lcp_slow": "Optimize the largest element above the fold.",
    "cls_poor": "Give images and embeds fixed sizes so content does not jump while loading.",
    "cls_high": "Reserve space for images and dynamic content.",
    "tbt_high": "Split long JavaScript tasks and defer non-essential scripts.",
}


def sorted_issues(issues: list[Issue]) -> list[Issue]:
    return sorted(issues, key=lambda i: (_ORDER[i.severity], i.url, i.rule))


def build_fix_list(issues: list[Issue]) -> list[dict]:
    """Group issues by rule and rank them: highest impact, then lowest effort, then most pages."""
    groups: dict[str, dict] = defaultdict(lambda: {"pages": set(), "severity": Severity.INFO})
    for issue in issues:
        group = groups[issue.rule]
        group["pages"].add(issue.url)
        if _IMPACT[issue.severity] > _IMPACT[group["severity"]]:
            group["severity"] = issue.severity

    fixes = []
    for rule, group in groups.items():
        effort = EFFORT.get(rule, DEFAULT_EFFORT)
        fixes.append(
            {
                "rule": rule,
                "severity": group["severity"].value,
                "pages": len(group["pages"]),
                "effort": _EFFORT_NAME[effort],
                "action": ACTION.get(rule, "Review the issue on each listed page."),
                "_impact": _IMPACT[group["severity"]],
                "_effort": effort,
            }
        )
    fixes.sort(key=lambda f: (-f["_impact"], f["_effort"], -f["pages"], f["rule"]))
    for fix in fixes:
        del fix["_impact"], fix["_effort"]
    return fixes


def to_markdown(issues: list[Issue], pages_checked: int) -> str:
    lines = [
        "# SEOing audit report",
        "",
        f"Pages checked: {pages_checked}",
        f"Issues found: {len(issues)}",
        "",
    ]
    if not issues:
        lines.append("No issues found by the on-page rules.")
        return "\n".join(lines) + "\n"

    lines += ["## Summary", "", summarize(issues, pages_checked), ""]
    lines += ["## Fix list", "", "| # | Impact | Effort | Pages | Rule | What to do |", "|---|---|---|---|---|---|"]
    for number, fix in enumerate(build_fix_list(issues), start=1):
        lines.append(
            f"| {number} | {fix['severity']} | {fix['effort']} | {fix['pages']} | `{fix['rule']}` | {fix['action']} |"
        )
    lines.append("")

    lines += ["## Details", ""]
    by_severity: dict[Severity, list[Issue]] = defaultdict(list)
    for issue in sorted_issues(issues):
        by_severity[issue.severity].append(issue)
    for severity in (Severity.HIGH, Severity.MEDIUM, Severity.LOW, Severity.INFO):
        group = by_severity.get(severity, [])
        if not group:
            continue
        lines += [f"### {severity.value.capitalize()} ({len(group)})", ""]
        lines += ["| Page | Rule | Detail |", "|---|---|---|"]
        for issue in group:
            detail = issue.message.replace("|", "\\|")
            lines.append(f"| {issue.url} | `{issue.rule}` | {detail} |")
        lines.append("")
    return "\n".join(lines)


_CSS = """
body { font-family: system-ui, "Segoe UI", Tahoma, sans-serif; color: #1f2933; margin: 2rem auto; max-width: 960px; padding: 0 1rem; line-height: 1.5; }
h1 { font-size: 1.6rem; margin-bottom: .25rem; }
.meta { color: #52606d; margin-bottom: 1.5rem; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0 2rem; font-size: .95rem; }
th, td { border: 1px solid #d9e2ec; padding: .5rem .6rem; text-align: start; vertical-align: top; }
th { background: #f0f4f8; }
code { background: #f0f4f8; padding: .1rem .3rem; border-radius: 3px; }
section.summary { background: #f0f4f8; padding: .75rem 1rem; border-radius: 6px; }
.high { color: #9b1c1c; font-weight: 600; }
.medium { color: #92400e; font-weight: 600; }
.low { color: #334e68; }
.info { color: #52606d; }
"""


def to_html(issues: list[Issue], pages_checked: int, lang: str = "en", direction: str = "ltr") -> str:
    esc = html_lib.escape
    rows_fix = []
    for number, fix in enumerate(build_fix_list(issues), start=1):
        rows_fix.append(
            "<tr>"
            f"<td>{number}</td>"
            f'<td class="{esc(fix["severity"])}">{esc(fix["severity"])}</td>'
            f"<td>{esc(fix['effort'])}</td>"
            f"<td>{fix['pages']}</td>"
            f"<td><code>{esc(fix['rule'])}</code></td>"
            f"<td>{esc(fix['action'])}</td>"
            "</tr>"
        )
    rows_detail = []
    for issue in sorted_issues(issues):
        rows_detail.append(
            "<tr>"
            f'<td class="{esc(issue.severity.value)}">{esc(issue.severity.value)}</td>'
            f"<td>{esc(issue.url)}</td>"
            f"<td><code>{esc(issue.rule)}</code></td>"
            f"<td>{esc(issue.message)}</td>"
            "</tr>"
        )

    if issues:
        fix_section = (
            f'<section class="summary"><h2>{esc("Summary" if lang != "ar" else "الملخص")}</h2>'
            f"<p>{esc(summarize(issues, pages_checked, lang=lang))}</p></section>"
            "<h2>Fix list</h2><table><thead><tr><th>#</th><th>Impact</th><th>Effort</th>"
            "<th>Pages</th><th>Rule</th><th>What to do</th></tr></thead><tbody>"
            + "".join(rows_fix)
            + "</tbody></table>"
            "<h2>Details</h2><table><thead><tr><th>Impact</th><th>Page</th><th>Rule</th>"
            "<th>Detail</th></tr></thead><tbody>"
            + "".join(rows_detail)
            + "</tbody></table>"
        )
    else:
        fix_section = "<p>No issues found by the on-page rules.</p>"

    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{esc(lang)}" dir="{esc(direction)}">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>SEOing audit report</title>\n"
        f"<style>{_CSS}</style>\n"
        "</head>\n<body>\n"
        "<h1>SEOing audit report</h1>\n"
        f'<p class="meta">Pages checked: {pages_checked} · Issues found: {len(issues)}</p>\n'
        f"{fix_section}\n"
        "</body>\n</html>\n"
    )


def to_csv(issues: list[Issue]) -> str:
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["url", "rule", "severity", "message"])
    for issue in sorted_issues(issues):
        writer.writerow([issue.url, issue.rule, issue.severity.value, issue.message])
    return buffer.getvalue()
