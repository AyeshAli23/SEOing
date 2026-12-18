import json
from pathlib import Path

import httpx
import pytest

from seo_toolkit.speed import (
    API_URL,
    fetch_pagespeed,
    parse_pagespeed,
    speed_issues,
)

FIXTURES = Path(__file__).parent / "fixtures"
URL = "https://example.com/rasid/"


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def rules(data_name: str) -> dict[str, str]:
    result = parse_pagespeed(load(data_name), URL, "mobile")
    return {i.rule: i.severity.value for i in speed_issues(result)}


def test_parse_reads_score_and_metrics():
    result = parse_pagespeed(load("psi_sample.json"), URL, "mobile")
    assert result.performance_score == pytest.approx(0.42)
    assert result.lcp_ms == pytest.approx(4600.5)
    assert result.cls == pytest.approx(0.31)
    assert result.tbt_ms == pytest.approx(540.0)


def test_poor_page_gets_high_severity_issues():
    found = rules("psi_sample.json")
    assert found["performance_score_poor"] == "high"
    assert found["lcp_poor"] == "high"
    assert found["cls_poor"] == "high"
    assert found["tbt_high"] == "medium"


def test_good_page_has_no_speed_issues():
    assert rules("psi_good.json") == {}


def test_missing_metrics_produce_no_issues():
    result = parse_pagespeed({"lighthouseResult": {"audits": {}}}, URL, "desktop")
    assert speed_issues(result) == []


def test_fetch_sends_strategy_and_key_and_returns_json():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen.update(dict(request.url.params))
        return httpx.Response(200, json=load("psi_good.json"))

    client = httpx.Client(transport=httpx.MockTransport(handler))
    data = fetch_pagespeed(client, URL, strategy="desktop", api_key="TEST_KEY")
    assert seen["strategy"] == "desktop"
    assert seen["key"] == "TEST_KEY"
    assert seen["url"] == URL
    assert data["lighthouseResult"]["categories"]["performance"]["score"] == 0.96


def test_fetch_raises_on_api_error():
    def handler(request):
        return httpx.Response(429, json={"error": "quota"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(httpx.HTTPStatusError):
        fetch_pagespeed(client, URL)


def test_api_url_is_google_pagespeed_v5():
    assert API_URL.endswith("/pagespeedonline/v5/runPagespeed")
