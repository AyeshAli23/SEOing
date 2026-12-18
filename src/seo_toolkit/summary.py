"""Rule-based summary. No API, no model: every sentence is built from the audit data.

Only counts taken from the audit appear in the text. Nothing is estimated.
"""

from seo_toolkit.audit.models import Issue


def summarize(issues: list[Issue], pages_checked: int, lang: str = "en") -> str:
    if lang == "ar":
        return _summarize_ar(issues, pages_checked)
    return _summarize_en(issues, pages_checked)


def _summarize_en(issues: list[Issue], pages_checked: int) -> str:
    from seo_toolkit.report import build_fix_list

    if not issues:
        return f"No issues found on the {pages_checked} pages checked by the on-page rules."

    fixes = build_fix_list(issues)
    top = fixes[0]
    high = sum(1 for i in issues if i.severity.value == "high")
    parts = [
        f"Found {len(issues)} issues across {pages_checked} pages checked; {high} are high impact.",
        f"Start with `{top['rule']}`, which affects {top['pages']} of {pages_checked} pages. {top['action']}",
    ]
    if len(fixes) > 1:
        parts.append(f"After that, work through the other {len(fixes) - 1} rules in the fix list.")
    return " ".join(parts)


def _summarize_ar(issues: list[Issue], pages_checked: int) -> str:
    from seo_toolkit.report import build_fix_list

    if not issues:
        return f"لم تظهر أي مشكلات في الصفحات الـ{pages_checked} التي تم فحصها بالقواعد المعتمدة."

    fixes = build_fix_list(issues)
    top = fixes[0]
    high = sum(1 for i in issues if i.severity.value == "high")
    parts = [
        f"وجدت {len(issues)} مشكلات في {pages_checked} صفحات تم فحصها، منها {high} ذات أثر عالٍ.",
        f"ابدأ بالقاعدة `{top['rule']}` لأنها تؤثر على {top['pages']} من أصل {pages_checked} صفحات.",
    ]
    if len(fixes) > 1:
        parts.append(f"بعد ذلك راجع بقية القواعد الـ{len(fixes) - 1} في قائمة الإصلاحات.")
    return " ".join(parts)
