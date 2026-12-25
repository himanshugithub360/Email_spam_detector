"""Tests for de-obfuscation, link checks, email parsing and language detection."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from email_tools import looks_like_email, parse_email  # noqa: E402
from scam_signals import (  # noqa: E402
    analyze_url,
    detect_language,
    find_urls,
    lookalike_brand,
    registrable_domain,
    text_signals,
)
from text_normalize import model_text, normalize_text  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


# ------------------------------------------------------------ normalization
@pytest.mark.parametrize("raw, clean, trick", [
    ("Cl1ck to cla1m your FR33 prize", "Click to claim your FREE prize", "leetspeak"),
    ("\U0001d405\U0001d411\U0001d404\U0001d404 gift", "FREE gift", "fancy_letters"),
    ("Your p\u0430ypal account", "Your paypal account", "lookalike_letters"),
    ("F R E E money", "FREE money", "spaced_letters"),
    ("fr\u200bee entry", "free entry", "hidden_characters"),
])
def test_normalize_undoes_tricks(raw, clean, trick):
    result = normalize_text(raw)
    assert result.text == clean
    assert trick in result.tricks


def test_normalize_leaves_normal_text_alone():
    for text in ("Meet at 4pm, bring the mp3 and b2b deck", "U S A trip", "Привет, как дела?"):
        result = normalize_text(text)
        assert result.text == text and result.tricks == []


def test_model_text_replaces_links_money_phones_emails():
    out = model_text("Pay £1,000 at http://bit.ly/x or call +44 7700 900123, mail a@b.com")
    for token in ("moneyamt", "urllink", "phonenum", "emailaddr"):
        assert token in out


# ------------------------------------------------------------ links
def test_find_urls_handles_bare_domains_and_skips_emails():
    urls = find_urls("Go to bit.ly/abc or https://www.amazon.in/orders, mail me at a@b.com.")
    assert urls == ["bit.ly/abc", "https://www.amazon.in/orders"]


def test_registrable_domain_handles_multi_part_suffixes():
    assert registrable_domain("secure.login.evil.co.uk") == "evil.co.uk"
    assert registrable_domain("www.amazon.in") == "amazon.in"


@pytest.mark.parametrize("domain, brand", [
    ("paypa1.com", "paypal"), ("arnazon.in", "amazon"), ("micros0ft-support.com", "microsoft"),
    ("netfllx.com", "netflix"),
])
def test_lookalike_domains_are_caught(domain, brand):
    assert lookalike_brand(domain) == brand


def test_official_domains_are_not_lookalikes():
    for domain in ("paypal.com", "www.amazon.co.uk", "accounts.google.com", "login.microsoftonline.com"):
        assert lookalike_brand(domain) is None


def test_dangerous_links():
    assert analyze_url("http://185.244.12.7/login").level == "danger"
    assert analyze_url("https://sbi-kyc-update.xyz/login").level == "danger"
    assert analyze_url("https://www.paypal.com.account-verify.icu/signin").level == "danger"
    assert analyze_url("https://paypal.com@evil.top/").level == "danger"
    assert analyze_url("https://example.org/app.apk").level == "danger"


def test_shortener_and_chat_links_are_suspicious():
    assert analyze_url("bit.ly/3xK9pQ").level == "caution"
    assert analyze_url("https://t.me/earn_daily_cash").level == "caution"


def test_official_link_is_safe():
    report = analyze_url("https://www.amazon.in/gp/your-account/order-history")
    assert report.level == "safe" and report.official_for == "amazon"


def test_disguised_html_link():
    report = analyze_url("http://evil-site.top/login", shown_as="https://www.paypal.com")
    assert report.level == "danger"
    assert any("actually goes to" in r for r in report.reasons)


def test_defanged_display():
    assert analyze_url("http://evil.top/x").display == "hxxp://evil[.]top/x"


# ------------------------------------------------------------ text signals
def ids(text, brands=()):
    return {s.id for s in text_signals(text, list(brands))}


def test_credentials_request_vs_genuine_warning():
    assert "credentials" in ids("Please share the OTP you received to process your refund")
    found = ids("Your OTP is 482913. Do not share this code with anyone.")
    assert "credentials" not in found and "genuine_otp" in found


def test_multilingual_phrases():
    assert "threat" in ids("Aapka account band ho jayega")
    assert "prize" in ids("¡Felicidades! Has ganado un premio")
    assert "threat" in ids("Ihr Konto wurde gesperrt")


def test_family_and_gift_card_scams():
    assert {"new_number", "secrecy"} <= ids("Hi Mum, this is my new number. Don't tell dad.")
    assert "odd_payment" in ids("Buy 5 Google Play gift cards and send me the codes")


# ------------------------------------------------------------ language
@pytest.mark.parametrize("text, code", [
    ("Your account will be blocked today", "en"),
    ("आपका खाता आज बंद हो जाएगा", "hi"),
    ("Aapka account band ho jayega, turant KYC kare", "hinglish"),
    ("Su cuenta ha sido suspendida, verifique sus datos", "es"),
    ("Votre compte a été suspendu, vérifiez votre identité", "fr"),
])
def test_detect_language(text, code):
    assert detect_language(text)["code"] == code


# ------------------------------------------------------------ email parsing
def test_looks_like_email():
    assert looks_like_email((FIXTURES / "phishing.eml").read_text())
    assert not looks_like_email("From: me\nHey, lunch tomorrow?")
    assert not looks_like_email("URGENT: your account is blocked")


def test_parse_email_fields():
    mail = parse_email((FIXTURES / "phishing.eml").read_text())
    assert mail.from_address == "service@paypa1-support.com"
    assert mail.from_name == "PayPal Security"
    assert mail.reply_to == "help@secure-mail.ru"
    assert mail.auth == {"spf": "fail", "dkim": "none", "dmarc": "fail"}
    assert [a.filename for a in mail.attachments] == ["invoice.html"]
    assert ("http://185.244.12.7/paypal/login", "https://www.paypal.com/myaccount") in mail.html_links
    assert "verify your account" in mail.body
