"""Recognise genuine company emails, such as a real "payment problem" notice from Google Play.

A sender's address can be forged, so the address alone proves nothing. But when every link also goes to that same
company's own website, a forger would gain nothing. Only that combination is trusted, and never when the message
asks for something that works without a link: a code, a phone call, gift cards, a remote-control app or a file.
"""

from __future__ import annotations

import re
from urllib.parse import unquote

from email_tools import ParsedEmail
from known_companies import known_company
from scam_signals import BRANDS, FREE_MAIL, LinkReport, Signal, brand_label, find_urls, is_official
from text_normalize import split_url

# These companies' own emails can carry a stranger's text (invoices, shared files, messages), so they get no trust.
_CARRIES_STRANGERS_TEXT = {"paypal", "docusign", "dropbox", "facebook", "instagram", "whatsapp", "linkedin", "steam",
                           "gmail", "outlook"}
_STRANGER_SENDERS = re.compile(
    r"(?i)(^|[.@+_-])(drive|docs|sheets|slides|forms|calendar|comments|meetings?|groups|photos|sites|classroom|chat"
    r"|marketplace|invites?|shares?|sharing)([.@+_-]|$)")
# Pages on official domains that anyone can make, or that forward to any address.
_OPEN_HOSTS = {"docs.google.com", "drive.google.com", "sites.google.com", "forms.google.com", "script.google.com",
               "groups.google.com", "calendar.google.com", "photos.google.com", "translate.google.com",
               "colab.research.google.com", "storage.cloud.google.com", "forms.office.com", "sway.office.com",
               "onedrive.live.com", "youtube.com", "www.youtube.com", "gmail.com", "adservice.google.com"}
# Pages that other people make on these sites; on GitHub only the listed pages are GitHub's own.
_OPEN_PATHS = {"Anthropic": re.compile(r"(?i)^/(public|share|artifacts?)(/|$)"),
               "OpenAI": re.compile(r"(?i)^/(share|g|gpts|canvas|s)(/|$)"),
               "GitHub": re.compile(r"(?i)^/(?!(settings|login|sessions?|password_reset|account|security|contact|support"
                                    r"|site|about|pricing|features)?(/|$))")}
# Footer icons: a link with no text, or only the network's name, to a profile or app-store page.
_FOOTER_HOSTS = {"x.com", "twitter.com", "facebook.com", "instagram.com", "linkedin.com", "youtube.com", "tiktok.com",
                 "threads.net", "apps.apple.com", "play.google.com"}
_FOOTER_TEXT = re.compile(r"(?i)^\W*(x|twitter|facebook|instagram|linkedin|youtube|tiktok|threads|app store|google play)?\W*$")
_FORWARDERS = re.compile(r"(?i)^/(url|amp|imgres|aclk|redirect|gp/redirect\.html)(/|$)")

# The only warnings that genuine account and billing notices also trigger. Any other warning blocks the trust.
WORDING_ONLY = {"urgency", "threat", "account_verify", "payment", "generic_greeting", "shouting", "brand_pressure"}
_CALL = re.compile(r"(?i)\b(call|dial|ring|helpline|toll[- ]?free|whats ?app|telegram)\b|कॉल|फोन कर")
_PHONE = re.compile(r"(?<![\w.])\+?\(?\d(?:[\s().-]{0,2}\d){8,13}(?!\w)")
_FILE = re.compile(r"(?i)\b(attached|attachment|enclosed)\b")


def _company(host: str) -> str | None:
    """The company a host belongs to: a key of BRANDS, or a name from known_companies.py."""
    return next((b for b in BRANDS if is_official(host, b)), None) or known_company(host)


def _belongs(host: str, company: str) -> bool:
    return is_official(host, company) if company in BRANDS else known_company(host) == company


def _footer_icon(link: LinkReport, shown: dict[str, str]) -> bool:
    host = (split_url(link.url).hostname or "").lower().removeprefix("www.")
    text = shown.get(link.url.lower())
    return host in _FOOTER_HOSTS and link.level == "safe" and text is not None and bool(_FOOTER_TEXT.match(text))


def _own_page(link: LinkReport, brand: str) -> bool:
    """True for a page that only the company itself controls."""
    if link.level != "safe" or not link.url.lower().startswith("https://"):
        return False
    parts = split_url(link.url)
    host = (parts.hostname or "").lower()
    if brand in _OPEN_PATHS and host not in ("docs.github.com", "support.github.com") \
            and _OPEN_PATHS[brand].match(parts.path or "/"):
        return False
    if not _belongs(host, brand) or host in _OPEN_HOSTS or _FORWARDERS.match(parts.path or ""):
        return False
    # An address hidden inside the link (…?continue=https://evil.example) must be the company's too.
    rest = unquote(unquote(f"{parts.path}?{parts.query}#{parts.fragment}"))
    for m in re.finditer(r"(?i)(?:https?:)?//+([^/?#&\s]+)", rest):
        if not _belongs(m.group(1).rsplit("@", 1)[-1].split(":")[0].lower(), brand):
            return False
    return True


def official_notice(mail: ParsedEmail | None, text: str, links: list[LinkReport], signals: list[Signal]) -> Signal | None:
    """A "good" signal when the email is safe to treat as the company's own notice, else None."""
    if mail is None or not links or mail.attachments:
        return None
    domain = mail.from_domain
    if not domain or domain in FREE_MAIL or _STRANGER_SENDERS.search(mail.from_address):
        return None
    brand = _company(domain)
    if brand == "GitHub" and mail.from_address != "noreply@github.com":  # the others carry people's comments
        return None
    if brand is None or any(is_official(domain, b) for b in _CARRIES_STRANGERS_TEXT - {"gmail", "outlook"}):
        return None
    if any(s.weight > 0 and s.id not in WORDING_ONLY for s in signals):
        return None
    if _FILE.search(text) or (_CALL.search(text) and _PHONE.search(text)):
        return None
    # More addresses than find_urls returns means some were not checked.
    if len(find_urls(text)) >= 25 or not any(_own_page(lk, brand) for lk in links):
        return None
    shown: dict[str, str] = {}
    for href, label in mail.html_links:  # the same address used twice: keep any real text
        shown[(href or "").lower()] = (shown.get((href or "").lower(), "") + " " + (label or "")).strip()
    if not all(_own_page(lk, brand) or _footer_icon(lk, shown) for lk in links):
        return None
    name = brand_label(brand) if brand in BRANDS else brand
    return Signal("official_notice", f"The address and links belong to {name}",
                  f"Sent from {mail.from_address}, and all links go to {name}'s own website"
                  + ("." if all(_own_page(lk, brand) for lk in links) else ", apart from social or app-store icons."),
                  -0.4, "good",
                  [mail.from_address])
