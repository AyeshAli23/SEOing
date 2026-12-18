"""Turn issues into Markdown and CSV."""

import csv
from collections import defaultdict
from io import StringIO

from seo_toolkit.audit.models import Issue, Severity

_ORDER = {Severity.HIGH: 0, Severity.MEDIUM: 1, Severity.LOW: 2, Severity.INFO: 3}


def sorted_issues(issues: list[Issue]) -> list[Issue]:
    return sorted(issues, key=lambda i: (_ORDER[i.severity], i.url, i.rule))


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

    by_severity: dict[Severity, list[Issue]] = defaultdict(list)
    for issue in sorted_issues(issues):
        by_severity[issue.severity].append(issue)

    for severity in (Severity.HIGH, Severity.MEDIUM, Severity.LOW, Severity.INFO):
        group = by_severity.get(severity, [])
        if not group:
            continue
        lines += [f"## {severity.value.capitalize()} ({len(group)})", ""]
        lines += ["| Page | Rule | Detail |", "|---|---|---|"]
        for issue in group:
            detail = issue.message.replace("|", "\\|")
            lines.append(f"| {issue.url} | `{issue.rule}` | {detail} |")
        lines.append("")
    return "\n".join(lines)


def to_csv(issues: list[Issue]) -> str:
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["url", "rule", "severity", "message"])
    for issue in sorted_issues(issues):
        writer.writerow([issue.url, issue.rule, issue.severity.value, issue.message])
    return buffer.getvalue()
