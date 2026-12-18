from pathlib import Path

from typer.testing import CliRunner

from seo_toolkit import __version__
from seo_toolkit.cli import app

runner = CliRunner()
FIXTURES = Path(__file__).parent / "fixtures"


def test_version_command_prints_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.output.strip() == __version__


def test_help_lists_commands():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "audit-file" in result.output
    assert "audit" in result.output


def test_audit_file_reports_missing_meta_as_high(tmp_path):
    csv_path = tmp_path / "issues.csv"
    result = runner.invoke(
        app,
        [
            "audit-file",
            str(FIXTURES / "missing_meta.html"),
            "--url",
            "https://example.com/missing/",
            "--csv",
            str(csv_path),
        ],
    )
    assert result.exit_code == 0
    assert "title_missing" in result.output
    assert "## High" in result.output
    assert "title_missing" in csv_path.read_text(encoding="utf-8")


def test_audit_file_with_keyword_finds_stuffing():
    result = runner.invoke(
        app,
        [
            "audit-file",
            str(FIXTURES / "stuffed_arabic.html"),
            "--url",
            "https://example.com/stuffed/",
            "--keyword",
            "منشآت",
        ],
    )
    assert result.exit_code == 0
    assert "keyword_stuffing" in result.output


def test_audit_file_clean_page_reports_no_high_issues():
    result = runner.invoke(
        app,
        ["audit-file", str(FIXTURES / "good.html"), "--url", "https://example.com/rasid/"],
    )
    assert result.exit_code == 0
    assert "## High" not in result.output
    assert "## Medium" not in result.output


def test_audit_file_writes_html_report(tmp_path):
    out = tmp_path / "report.html"
    result = runner.invoke(
        app,
        ["audit-file", str(FIXTURES / "missing_meta.html"), "--url", "https://example.com/m/", "--html", str(out)],
    )
    assert result.exit_code == 0
    text = out.read_text(encoding="utf-8")
    assert text.startswith("<!DOCTYPE html>")
    assert "title_missing" in text
