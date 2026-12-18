"""Structured data (JSON-LD) checks.

Each check targets a mistake that is common on live sites: invalid JSON,
non-numeric prices, empty FAQ answers, several conflicting @type values on
an Organization, malformed coordinates, placeholder postal codes, and http
logo URLs.
"""

import json
import re
from typing import Any

from selectolax.lexbor import LexborHTMLParser

from seo_toolkit.audit.models import Issue, Severity

PLACEHOLDER_POSTAL = {"0000", "00000", "000000"}
_NUMBER = re.compile(r"^-?\d+(\.\d+)?$")
_PARENS = re.compile(r"[()\[\]]")


def _as_list(value: Any) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _types(node: dict) -> list[str]:
    return [t for t in _as_list(node.get("@type")) if isinstance(t, str)]


def _walk(data: Any):
    """Yield every dict inside a JSON-LD value, including @graph members."""
    if isinstance(data, dict):
        yield data
        for value in data.values():
            yield from _walk(value)
    elif isinstance(data, list):
        for item in data:
            yield from _walk(item)


def load_jsonld(html: str, url: str) -> tuple[list[dict], list[Issue]]:
    """Parse every JSON-LD block. Returns the parsed nodes and any parse errors."""
    tree = LexborHTMLParser(html)
    nodes: list[dict] = []
    issues: list[Issue] = []
    for index, script in enumerate(tree.css('script[type="application/ld+json"]'), start=1):
        raw = (script.text() or "").strip()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as error:
            issues.append(
                Issue(
                    url=url,
                    rule="schema_parse_error",
                    severity=Severity.HIGH,
                    message=f"JSON-LD block {index} is not valid JSON ({error.msg}).",
                )
            )
            continue
        nodes.extend(n for n in _walk(data) if "@type" in n)
    return nodes, issues


def check_schema(html: str, url: str) -> list[Issue]:
    nodes, issues = load_jsonld(html, url)

    def add(rule: str, severity: Severity, message: str) -> None:
        issues.append(Issue(url=url, rule=rule, severity=severity, message=message))

    for node in nodes:
        types = _types(node)

        if "FAQPage" in types:
            questions = _as_list(node.get("mainEntity"))
            if not questions:
                add("faq_no_questions", Severity.MEDIUM, "FAQPage has no mainEntity questions.")
            for question in questions:
                if not isinstance(question, dict):
                    continue
                answer = question.get("acceptedAnswer")
                text = answer.get("text", "") if isinstance(answer, dict) else ""
                if not str(text).strip():
                    name = str(question.get("name", "(unnamed)"))[:60]
                    add(
                        "faq_empty_answer",
                        Severity.MEDIUM,
                        f"FAQ question '{name}' has no answer text.",
                    )

        if "Product" in types or "Service" in types:
            for offer in _as_list(node.get("offers")):
                if not isinstance(offer, dict) or "price" not in offer:
                    continue
                price = str(offer["price"]).strip()
                if not _NUMBER.match(price):
                    add(
                        "price_not_numeric",
                        Severity.MEDIUM,
                        f"Offer price '{price[:60]}' is not a number. Use a number, or remove the price and use a quote-based offer.",
                    )

        if "Organization" in types or "LocalBusiness" in types:
            if len(types) > 1:
                add(
                    "organization_multiple_types",
                    Severity.MEDIUM,
                    f"Organization is typed as {types}. Use one specific type, such as Organization or LocalBusiness.",
                )
            logo = node.get("logo")
            logo_url = logo.get("url") if isinstance(logo, dict) else logo
            if isinstance(logo_url, str) and logo_url.startswith("http://"):
                add("logo_http", Severity.MEDIUM, "Logo URL uses http://. Use https://.")

            address = node.get("address")
            if isinstance(address, dict):
                postal = str(address.get("postalCode", "")).strip()
                if postal in PLACEHOLDER_POSTAL:
                    add(
                        "postal_code_placeholder",
                        Severity.LOW,
                        f"Postal code '{postal}' is a placeholder. Use the real code.",
                    )

            geo = node.get("geo")
            if isinstance(geo, dict):
                for key in ("latitude", "longitude"):
                    value = str(geo.get(key, "")).strip()
                    if value and not _NUMBER.match(value):
                        cleaned = _PARENS.sub("", value).strip()
                        hint = " Remove the brackets." if cleaned != value and _NUMBER.match(cleaned) else ""
                        add(
                            "geo_not_numeric",
                            Severity.MEDIUM,
                            f"{key} '{value}' is not a plain number.{hint}",
                        )

    return issues
