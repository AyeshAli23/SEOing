from pathlib import Path

from seo_toolkit.audit.schema import check_schema

FIXTURES = Path(__file__).parent / "fixtures"
URL = "https://example.com/rasid/"


def rules_for(name: str) -> dict[str, str]:
    html = (FIXTURES / name).read_text(encoding="utf-8")
    return {issue.rule: issue.severity.value for issue in check_schema(html, URL)}


def test_invalid_json_is_high_severity():
    assert rules_for("schema_invalid_json.html") == {"schema_parse_error": "high"}


def test_clean_product_has_no_schema_issues():
    assert rules_for("schema_clean.html") == {}


def test_dual_typed_organization_is_flagged():
    assert "organization_multiple_types" in rules_for("schema_broken.html")


def test_http_logo_is_flagged():
    assert "logo_http" in rules_for("schema_broken.html")


def test_placeholder_postal_code_is_flagged():
    assert rules_for("schema_broken.html")["postal_code_placeholder"] == "low"


def test_geo_with_brackets_is_flagged():
    rules = rules_for("schema_broken.html")
    assert "geo_not_numeric" in rules


def test_non_numeric_price_is_flagged():
    assert "price_not_numeric" in rules_for("schema_broken.html")


def test_faq_with_empty_answer_is_flagged():
    assert "faq_empty_answer" in rules_for("schema_broken.html")


def test_page_without_schema_has_no_schema_issues():
    html = "<html><head><title>No schema here, just text</title></head><body><h1>x</h1></body></html>"
    assert check_schema(html, URL) == []
