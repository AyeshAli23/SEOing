from seo_toolkit.audit.models import Issue, Severity
from seo_toolkit.report import build_fix_list, to_html, to_markdown

URL_A = "https://example.com/a/"
URL_B = "https://example.com/b/"


def issue(url, rule, severity):
    return Issue(url=url, rule=rule, severity=severity, message=f"{rule} on {url}")


def sample():
    return [
        issue(URL_A, "img_alt_missing", Severity.LOW),
        issue(URL_A, "title_missing", Severity.HIGH),
        issue(URL_B, "title_missing", Severity.HIGH),
        issue(URL_B, "h1_count", Severity.MEDIUM),
        issue(URL_A, "canonical_differs", Severity.INFO),
    ]


def test_fix_list_puts_high_impact_first():
    fixes = build_fix_list(sample())
    assert fixes[0]["rule"] == "title_missing"
    assert fixes[0]["pages"] == 2


def test_fix_list_orders_by_impact_then_effort():
    fixes = build_fix_list(sample())
    rules = [f["rule"] for f in fixes]
    assert rules.index("h1_count") < rules.index("img_alt_missing")
    assert rules.index("img_alt_missing") < rules.index("canonical_differs")


def test_fix_list_has_a_plain_action_and_effort():
    fix = build_fix_list(sample())[0]
    assert fix["action"]
    assert fix["effort"] in ("low", "medium", "high")


def test_fix_list_empty_when_no_issues():
    assert build_fix_list([]) == []


def test_markdown_contains_fix_list_and_pages():
    md = to_markdown(sample(), pages_checked=2)
    assert "## Fix list" in md
    assert "title_missing" in md
    assert URL_A in md


def test_markdown_no_issues_says_so():
    assert "No issues found" in to_markdown([], pages_checked=1)


def test_html_is_a_full_document_with_fix_table():
    html = to_html(sample(), pages_checked=2)
    assert html.startswith("<!DOCTYPE html>")
    assert "<table" in html
    assert "title_missing" in html


def test_html_escapes_untrusted_text():
    evil = Issue(
        url="https://example.com/<script>",
        rule="title_missing",
        severity=Severity.HIGH,
        message="<img src=x onerror=alert(1)>",
    )
    html = to_html([evil], pages_checked=1)
    assert "<img src=x" not in html
    assert "&lt;img src=x" in html
    assert "<script>" not in html


def test_html_declares_utf8_and_lang_arabic_option():
    html = to_html(sample(), pages_checked=2, lang="ar", direction="rtl")
    assert 'charset="utf-8"' in html.lower()
    assert 'lang="ar"' in html
    assert 'dir="rtl"' in html
