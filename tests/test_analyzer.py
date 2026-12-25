"""End-to-end tests for the full analysis (model + rules) and the new API endpoints."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient  # noqa: E402

from analyzer import Analyzer  # noqa: E402
from api import app  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"
client = TestClient(app)


@pytest.fixture(scope="module")
def analyzer():
    return Analyzer()


@pytest.mark.parametrize("text, scam_type", [
    ("URGENT: Your SBI account will be blocked today. Update your KYC at http://sbi-kyc-update.xyz/login", "bank"),
    ("USPS: Your package is on hold due to an unpaid fee of $1.99. Pay now: https://usps-redeliver.top/pay",
     "delivery"),
    ("Hi Mum, I lost my phone, this is my new number. Can you send me Rs 15,000 urgently? Don't tell dad.",
     "family"),
    ("C0ngratulati0ns! U have w0n a FR33 g1ft card. Cl1ck bit.ly/3xK9pQ to cla1m", "prize"),
    ("Install AnyDesk and call +1 202-555-0198 so our Microsoft technician can remove the virus.", "tech_support"),
    ("Earn $300 per day working from home, just like YouTube videos! Join t.me/earnfast", "job"),
])
def test_scams_are_caught_and_typed(analyzer, text, scam_type):
    report = analyzer.analyze(text)
    assert report["is_spam"]
    assert report["level"] in ("danger", "spam")
    assert report["scam_type"]["id"] == scam_type
    assert report["advice"]["steps"]


@pytest.mark.parametrize("text", [
    "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place.",
    "Your OTP for login is 482913. Do not share this code with anyone. - HDFC Bank",
    "Rs. 499 debited from your HDFC a/c XX4821 via UPI. Not you? Call the number on the back of your card.",
    "Congratulations on your promotion! Drinks on Friday?",
    "Your Amazon order has shipped. Track it at https://www.amazon.in/gp/your-account/order-history",
    "Please find attached the Q3 report. Let me know if you have any questions.",
])
def test_genuine_messages_are_safe(analyzer, text):
    report = analyzer.analyze(text)
    assert report["level"] == "safe", report["signals"]
    assert report["scam_type"] is None


def test_non_english_scams(analyzer):
    for text in ("Aapka SBI account band ho jayega. Turant KYC update karein http://bit.ly/abc",
                 "Su cuenta ha sido suspendida. Verifique sus datos inmediatamente: https://banco-seguro.top"):
        report = analyzer.analyze(text)
        assert report["is_spam"] and report["language"]["code"] != "en"


def test_phishing_email(analyzer):
    report = analyzer.analyze((FIXTURES / "phishing.eml").read_text())
    found = {s["id"] for s in report["signals"]}
    assert report["level"] == "danger"
    assert {"spoofed_sender", "lookalike_sender", "auth_failed", "reply_to_mismatch", "risky_attachment",
            "dangerous_link"} <= found
    # The visible text of the disguised link must not be listed as a separate "safe" PayPal link.
    assert [lk["domain"] for lk in report["links"]] == ["185.244.12.7"]
    assert report["email"]["from_domain"] == "paypa1-support.com"


def test_genuine_email(analyzer):
    report = analyzer.analyze((FIXTURES / "genuine.eml").read_text())
    assert report["level"] == "safe"
    assert "auth_passed" in {s["id"] for s in report["signals"]}


def test_threshold_controls_verdict(analyzer):
    text = "FREE entry to win a holiday! Text WIN to 80086 now"
    risk = analyzer.analyze(text)["risk_score"]
    assert analyzer.analyze(text, threshold=0.0)["is_spam"]
    assert not analyzer.analyze(text, threshold=min(risk + 0.01, 1.0))["is_spam"]


# ------------------------------------------------------------ API
def test_api_analyze():
    res = client.post("/api/analyze", json={"text": "Your paypaI account is limited, restore at https://paypa1-secure.com/login"})
    assert res.status_code == 200
    body = res.json()
    for key in ("level", "level_label", "risk_score", "scam_type", "signals", "links", "advice", "language"):
        assert key in body
    assert body["links"][0]["level"] == "danger"


def test_api_analyze_accepts_raw_email():
    res = client.post("/api/analyze", json={"text": (FIXTURES / "phishing.eml").read_text()})
    assert res.status_code == 200 and res.json()["email"]["subject"] == "Your account has been limited"


def test_api_analyze_rejects_empty():
    assert client.post("/api/analyze", json={"text": "  "}).status_code == 422


def test_api_batch_has_risk_and_type():
    res = client.post("/api/batch", json={"texts": ["WINNER! Claim your free prize now, call 09061701461",
                                                    "see you at 5"]})
    first, second = res.json()["results"]
    assert first["is_spam"] and first["scam_type"] and first["reasons"]
    assert not second["is_spam"] and second["level"] == "safe"


def test_api_feedback(tmp_path, monkeypatch):
    path = tmp_path / "fb.jsonl"
    monkeypatch.setenv("SPAMFINDER_FEEDBACK", str(path))
    res = client.post("/api/feedback", json={"text": "free stuff", "predicted_level": "safe", "correct_label": "spam"})
    assert res.status_code == 200 and res.json()["total"] == 1
    assert json.loads(path.read_text(encoding="utf-8"))["correct_label"] == "spam"
    bad = client.post("/api/feedback", json={"text": "x", "predicted_level": "safe", "correct_label": "maybe"})
    assert bad.status_code == 422
