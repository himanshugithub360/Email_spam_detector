"""Live URL reputation: privacy toggle, provider handling and how listed links change the verdict.

The tests use fake providers, so they never touch the network.
"""

from fastapi.testclient import TestClient

import api
from analyzer import Analyzer
from url_reputation import Finding, OpenPhish, ReputationService, canonical

BAD = "https://secure-login.example-bank-verify.top/session"
GOOD = "https://www.wikipedia.org/"


class FakeProvider:
    id, name = "fake", "Fake List"

    def __init__(self, listed=(), enabled=True, fail=False):
        self.listed = {canonical(u) for u in listed}
        self.enabled = enabled
        self.fail = fail
        self.calls = []

    def check(self, urls):
        self.calls.append(list(urls))
        if self.fail:
            raise TimeoutError("provider down")
        return {u: Finding(self.name, u in self.listed, "listed" if u in self.listed else "clean") for u in urls}


def test_canonical_refangs_and_normalises():
    assert canonical("hxxps://Example[.]COM") == "https://example.com/"
    assert canonical("www.example.com/a#frag") == "http://www.example.com/a"


def test_no_lookup_unless_asked():
    provider = FakeProvider(listed=[BAD])
    an = Analyzer(api.detector, ReputationService([provider]))
    report = an.analyze(f"Hi, see {BAD} thanks")
    assert provider.calls == []
    assert "online_check" not in report
    assert all(link["reputation"] is None for link in report["links"])


def test_listed_link_raises_risk_and_adds_signal():
    provider = FakeProvider(listed=[BAD])
    an = Analyzer(api.detector, ReputationService([provider]))
    text = f"Hi Sam, the notes from today are here: {BAD}"
    offline = an.analyze(text)
    online = an.analyze(text, online=True)
    assert online["online_check"]["listed"] == 1
    assert online["risk_score"] > offline["risk_score"]
    assert online["level"] in ("danger", "spam")
    assert any(s["id"] == "known_bad_link" for s in online["signals"])
    link = online["links"][0]
    assert link["level"] == "danger" and link["reputation"]["listed"]


def test_clean_link_is_checked_but_not_flagged():
    an = Analyzer(api.detector, ReputationService([FakeProvider()]))
    report = an.analyze(f"Read this: {GOOD}", online=True)
    assert report["online_check"]["checked"] == 1
    assert report["online_check"]["listed"] == 0
    assert not any(s["id"] == "known_bad_link" for s in report["signals"])


def test_failing_provider_never_breaks_a_scan():
    an = Analyzer(api.detector, ReputationService([FakeProvider(fail=True)]))
    report = an.analyze(f"Click {BAD}", online=True)
    assert report["online_check"]["listed"] == 0
    assert report["level"] in ("danger", "spam", "caution", "safe")


def test_no_enabled_provider_reports_unavailable():
    an = Analyzer(api.detector, ReputationService([FakeProvider(enabled=False)]))
    report = an.analyze(f"Click {BAD}", online=True)
    assert report["online_check"]["available"] is False


def test_results_are_cached():
    provider = FakeProvider()
    service = ReputationService([provider])
    service.check([GOOD])
    service.check([GOOD])
    assert len(provider.calls) == 1


def test_openphish_matches_url_and_host_but_not_shared_hosting():
    feed = OpenPhish()
    feed.load(["http://phish.example-pay.top/login", "https://someone.github.io/fake-bank"])
    feed._loaded = 10**12  # treat as fresh, no download
    found = feed.check([canonical("http://phish.example-pay.top/other"),
                        canonical("https://other.github.io/page"),
                        canonical("http://phish.example-pay.top/login")])
    assert found[canonical("http://phish.example-pay.top/other")].listed      # listed host
    assert found[canonical("http://phish.example-pay.top/login")].listed      # exact URL
    assert not found[canonical("https://other.github.io/page")].listed        # shared host not blamed


def test_api_toggle_and_status(monkeypatch):
    provider = FakeProvider(listed=[BAD])
    monkeypatch.setattr(api, "reputation", ReputationService([provider]))
    monkeypatch.setattr(api, "analyzer", Analyzer(api.detector, api.reputation))
    client = TestClient(api.app)
    status = client.get("/api/reputation").json()
    assert status["available"] and status["providers"][0]["enabled"]
    off = client.post("/api/analyze", json={"text": f"See {BAD}"}).json()
    assert "online_check" not in off and provider.calls == []
    on = client.post("/api/analyze", json={"text": f"See {BAD}", "online_check": True}).json()
    assert on["online_check"]["listed"] == 1
