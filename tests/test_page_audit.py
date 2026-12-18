from pathlib import Path

from seo_toolkit.audit import audit_html

FIXTURES = Path(__file__).parent / "fixtures"
URL = "https://example.com/rasid/"


def load(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def rules(issues) -> set[str]:
    return {issue.rule for issue in issues}


def test_good_page_has_no_high_or_medium_issues():
    issues = audit_html(load("good.html"), URL)
    severities = {issue.severity.value for issue in issues}
    assert "high" not in severities
    assert "medium" not in severities


def test_missing_title_and_description_are_high_severity():
    issues = audit_html(load("missing_meta.html"), URL)
    found = {i.rule: i.severity.value for i in issues}
    assert found["title_missing"] == "high"
    assert found["description_missing"] == "high"


def test_multiple_h1_is_flagged():
    issues = audit_html(load("missing_meta.html"), URL)
    assert "h1_count" in rules(issues)


def test_image_without_alt_is_flagged():
    issues = audit_html(load("missing_meta.html"), URL)
    assert "img_alt_missing" in rules(issues)


def test_noindex_is_flagged_as_high():
    issues = audit_html(load("noindex_relative.html"), URL)
    found = {i.rule: i.severity.value for i in issues}
    assert found["noindex"] == "high"


def test_relative_canonical_is_flagged():
    issues = audit_html(load("noindex_relative.html"), URL)
    assert "canonical_not_absolute" in rules(issues)


def test_short_title_and_description_are_low_severity():
    issues = audit_html(load("noindex_relative.html"), URL)
    found = {i.rule: i.severity.value for i in issues}
    assert found["title_length"] == "low"
    assert found["description_length"] == "low"


def test_canonical_pointing_elsewhere_is_info():
    html = load("good.html").replace(
        'href="https://example.com/rasid/"', 'href="https://example.com/other/"'
    )
    issues = audit_html(html, URL)
    found = {i.rule: i.severity.value for i in issues}
    assert found["canonical_differs"] == "info"


def test_keyword_stuffing_detected_in_arabic_page():
    issues = audit_html(load("stuffed_arabic.html"), URL, keyword="منشآت")
    assert "keyword_stuffing" in rules(issues)


def test_no_stuffing_check_without_keyword():
    issues = audit_html(load("stuffed_arabic.html"), URL)
    assert "keyword_stuffing" not in rules(issues)


def test_natural_page_passes_stuffing_check():
    issues = audit_html(load("good.html"), URL, keyword="راصد")
    assert "keyword_stuffing" not in rules(issues)
