"""Genuine company notices are not called scams, and imitations of them still are."""

import pytest

from analyzer import Analyzer
from spam_utils import SpamDetector

GOOGLE = '"Google Play" <googleplay-noreply@google.com>'
SUBS = "https://play.google.com/store/account/subscriptions"


@pytest.fixture(scope="module")
def check():
    analyzer = Analyzer(SpamDetector(use_transformer=True))

    def run(sender=GOOGLE, link=SUBS, extra="", headers="", threshold=0.5):
        mail = (f"From: {sender}\r\nSubject: Final reminder: WPS Office subscription suspended due to payment issue\r\n"
                f"{headers}MIME-Version: 1.0\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
                "<p>Your WPS Office subscription on Google Play needs attention. It was suspended because of a payment "
                f"issue. Update your payment method.</p><a href=\"{link}\">Update payment method</a><p>{extra}</p>"
                '<a href="https://support.google.com/googleplay">Help Center</a>')
        return analyzer.analyze(mail, threshold)
    return run


def test_genuine_google_play_notice_is_safe(check):
    r = check()
    assert r["level"] == "safe" and r["official_notice"]
    assert not [s for s in r["signals"] if s["weight"] > 0]
    assert "forged" in r["advice"]["summary"]


@pytest.mark.parametrize("threshold", [0.2, 0.5, 0.8])
def test_safe_at_every_strictness(check, threshold):
    assert check(threshold=threshold)["level"] == "safe"


@pytest.mark.parametrize("change", [
    {"sender": '"Google Play" <billing@gplay-help.top>'},
    {"sender": '"Google Play" <google.play.billing@gmail.com>'},
    {"sender": '"Google Play" <noreply@google.com.billing-help.net>'},
    {"link": "http://gplay-billing.top/pay"},
    {"link": "https://wps-billing-update.example.com/pay"},
    {"link": "https://bit.ly/3xYz12"},
    {"link": "https://sites.google.com/view/play-billing"},
    {"link": "https://docs.google.com/forms/d/e/abc/viewform"},
    {"link": "https://www.google.com/url?q=https://evil.example.com/pay"},
    {"link": "https://accounts.google.com/x?continue=https%3A%2F%2Fevil.example.com"},
    {"link": "https://accounts.google.com/x?continue=%2F%2Fevil.example.com"},
    {"extra": "Call our helpline now on +1 (888) 555-0142 to cancel."},
    {"extra": "Reply with your OTP and card number to confirm."},
    {"extra": "Pay with a Google Play gift card to restore access."},
    {"extra": "Open the attached invoice."},
    {"headers": "Reply-To: billing@evil-help.com\r\n"},
    {"headers": "Authentication-Results: mx.test; dmarc=fail header.from=google.com\r\n"},
])
def test_imitations_get_no_trust(check, change):
    r = check(**change)
    assert "official_notice" not in r
    assert r["is_spam"], (r["level"], r["risk_score"])


@pytest.mark.parametrize("sender", [
    '"PayPal" <service@paypal.com>', '"Drive" <drive-shares-noreply@google.com>',
    '"Google Calendar" <calendar-notification@google.com>',
])
def test_senders_that_carry_strangers_text_get_no_trust(check, sender):
    assert "official_notice" not in check(sender=sender)
