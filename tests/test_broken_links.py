"""Scam texts contain malformed links; they must be analyzed, never crash the scanner."""

import pytest
from fastapi.testclient import TestClient

import api
from text_normalize import split_url

BROKEN = ["Pay now at http://[abc/pay", "Verify http://evil[.]com/login today", "http://[::1", "open http://a]b.com",
          "http://exa℀mple.com/x", "go to http://site.com:99999999/a", "http://site.com:abc/x", "www.[bank].com/kyc"]


@pytest.mark.parametrize("text", BROKEN)
def test_broken_links_do_not_crash(text):
    r = TestClient(api.app).post("/api/analyze", json={"text": text})
    assert r.status_code == 200 and "risk_score" in r.json()


def test_split_url():
    assert split_url("http://evil[.]com/login").hostname == "evil.com"
    assert split_url("https://example.com/a?b=1").hostname == "example.com"
