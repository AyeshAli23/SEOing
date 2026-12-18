"""Page speed checks with the PageSpeed Insights API (free, Google).

The API runs Lighthouse in a lab. These numbers are lab measurements for one
test device and network, not what real visitors see. The report says so.
Thresholds follow Google's Core Web Vitals guidance: LCP good at 2.5 s or
less, CLS good at 0.1 or less. Total Blocking Time is a lab proxy for INP.
"""

import os
from dataclasses import dataclass

import httpx

from seo_toolkit.audit.models import Issue, Severity

API_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
LCP_GOOD_MS, LCP_POOR_MS = 2500, 4000
CLS_GOOD, CLS_POOR = 0.1, 0.25
TBT_GOOD_MS = 200


@dataclass(frozen=True)
class SpeedResult:
    url: str
    strategy: str
    performance_score: float | None
    lcp_ms: float | None
    cls: float | None
    tbt_ms: float | None


def fetch_pagespeed(
    client: httpx.Client, url: str, strategy: str = "mobile", api_key: str | None = None
) -> dict:
    """Call the PageSpeed Insights API. Raises httpx.HTTPStatusError on failure."""
    params = {"url": url, "strategy": strategy, "category": "performance"}
    key = api_key or os.environ.get("PSI_API_KEY")
    if key:
        params["key"] = key
    response = client.get(API_URL, params=params, timeout=90)
    response.raise_for_status()
    return response.json()


def _audit_value(audits: dict, name: str) -> float | None:
    value = audits.get(name, {}).get("numericValue")
    return float(value) if isinstance(value, (int, float)) else None


def parse_pagespeed(data: dict, url: str, strategy: str) -> SpeedResult:
    lighthouse = data.get("lighthouseResult", {})
    score = lighthouse.get("categories", {}).get("performance", {}).get("score")
    audits = lighthouse.get("audits", {})
    return SpeedResult(
        url=url,
        strategy=strategy,
        performance_score=float(score) if isinstance(score, (int, float)) else None,
        lcp_ms=_audit_value(audits, "largest-contentful-paint"),
        cls=_audit_value(audits, "cumulative-layout-shift"),
        tbt_ms=_audit_value(audits, "total-blocking-time"),
    )


def speed_issues(result: SpeedResult) -> list[Issue]:
    issues: list[Issue] = []

    def add(rule: str, severity: Severity, message: str) -> None:
        issues.append(Issue(url=result.url, rule=rule, severity=severity, message=message))

    if result.performance_score is not None:
        percent = round(result.performance_score * 100)
        if percent < 50:
            add("performance_score_poor", Severity.HIGH, f"Lab performance score is {percent}/100 ({result.strategy}).")
        elif percent < 90:
            add("performance_score_low", Severity.MEDIUM, f"Lab performance score is {percent}/100 ({result.strategy}).")

    if result.lcp_ms is not None:
        seconds = result.lcp_ms / 1000
        if result.lcp_ms > LCP_POOR_MS:
            add("lcp_poor", Severity.HIGH, f"Largest Contentful Paint is {seconds:.1f} s; good is 2.5 s or less.")
        elif result.lcp_ms > LCP_GOOD_MS:
            add("lcp_slow", Severity.MEDIUM, f"Largest Contentful Paint is {seconds:.1f} s; good is 2.5 s or less.")

    if result.cls is not None:
        if result.cls > CLS_POOR:
            add("cls_poor", Severity.HIGH, f"Cumulative Layout Shift is {result.cls:.2f}; good is 0.1 or less.")
        elif result.cls > CLS_GOOD:
            add("cls_high", Severity.MEDIUM, f"Cumulative Layout Shift is {result.cls:.2f}; good is 0.1 or less.")

    if result.tbt_ms is not None and result.tbt_ms > TBT_GOOD_MS:
        add(
            "tbt_high",
            Severity.MEDIUM,
            f"Total Blocking Time is {result.tbt_ms:.0f} ms (lab proxy for responsiveness); aim for 200 ms or less.",
        )
    return issues
