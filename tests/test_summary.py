from seo_toolkit.audit.models import Issue, Severity
from seo_toolkit.report import to_html, to_markdown
from seo_toolkit.summary import summarize

URL_A = "https://example.com/a/"
URL_B = "https://example.com/b/"


def issue(url, rule, severity):
    return Issue(url=url, rule=rule, severity=severity, message=f"{rule} on {url}")


def sample():
    return [
        issue(URL_A, "title_missing", Severity.HIGH),
        issue(URL_B, "title_missing", Severity.HIGH),
        issue(URL_B, "h1_count", Severity.MEDIUM),
        issue(URL_A, "img_alt_missing", Severity.LOW),
    ]


def test_summary_names_top_fix_and_its_page_count():
    text = summarize(sample(), pages_checked=2, lang="en")
    assert "title_missing" in text
    assert "2 of 2 pages" in text


def test_summary_counts_come_from_the_data_only():
    text = summarize(sample(), pages_checked=2, lang="en")
    assert "4 issues" in text
    assert "2 pages checked" in text


def test_summary_no_issues():
    text = summarize([], pages_checked=3, lang="en")
    assert "No issues" in text
    assert "3 pages checked" in text


def test_summary_arabic_uses_arabic_sentences():
    text = summarize(sample(), pages_checked=2, lang="ar")
    assert "ابدأ" in text
    assert "title_missing" in text
    assert "4 مشكلات" in text


def test_summary_never_invents_numbers():
    # Only numbers from the input may appear.
    import re
    text = summarize(sample(), pages_checked=2, lang="en")
    numbers = set(re.findall(r"\d+", text))
    assert numbers <= {"4", "2", "1", "3"}


def test_markdown_includes_summary_section():
    md = to_markdown(sample(), pages_checked=2)
    assert "## Summary" in md
    assert md.index("## Summary") < md.index("## Fix list")


def test_html_includes_summary_paragraph():
    html = to_html(sample(), pages_checked=2)
    assert '<section class="summary">' in html
    assert "title_missing" in html
