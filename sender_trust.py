"""Recognise genuine company emails, such as a real "payment problem" notice from Google Play.

A sender's address can be forged, so the address alone proves nothing. But when every link also goes to that same
company's own website, a forger would gain nothing. Only that combination is trusted, and never when the message
asks for something that works without a link: a code, a phone call, gift cards, a remote-control app or a file.
"""

from __future__ import annotations

import re
from urllib.parse import parse_qs, unquote, unquote_plus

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
# Known companies whose emails can carry a member's text and links: their adverts are recognised, but never "safe".
_MEMBERS_WRITE = {"Udemy"}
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
_NEVER = re.compile(r"(?i)\b(never|not|won'?t|don'?t|n't|n’t)\b[^.\n]{0,25}$")
_IMAGES = {"png", "jpg", "jpeg", "gif", "webp"}  # logos; images in the text aren't readable either way
_FILE = re.compile(r"(?i)\b(attached|attachment|enclosed)\b")

# A company's own link trackers. They hide the destination, so they never make an email "safe", only "not a scam".
_TRACKERS = {"google": {"c.gle"}}
# Advertising: at least two different kinds of these phrases...
_PROMO = [re.compile(p, re.I) for p in (
    r"\b(best|lowest|great|low|special) (prices?|fares?|deals?|rates?)\b", r"\b\d+ ?% (off|discount|cashback)",
    r"\b(from|starting at|just|only|under) ?(₹|rs\.?|inr|\$|€|£) ?\d", r"\b(discounts?|coupons?|promo(tion|tional)?s?)\b",
    r"\b(offers?|deals?|sale)\b|ऑफर|सेल", r"\b(limited[- ]time|today only|last chance|(ends|expires?) (tonight|today|soon|in \d+))\b",
    r"\b(shop|book|buy|order|explore|enrol+|join|register|apply|start|upgrade) now\b|अभी खरीदें", r"छूट|\bfree (trial|shipping|delivery|webinar)\b",
    r"\bfree for \d+ (days|weeks|months)\b|\b(limited|few) (seats|spots|places|stock)\b|\bseats are limited\b",
    r"\b(use|with) (the )?(code|coupon)\b|\bcashback\b|\breward points\b", r"\bup ?to \d+ ?%", r"\b(price (drop|alert)s?|tracked (route|flight|price)s?)\b",
    r"\b(unsubscribe|opt[- ]out|marketing emails?|newsletter)\b", r"\b(recommended|picked|just) for you\b")]
# ...and nothing about the reader's own account, money or orders.
_PERSONAL = re.compile(
    r"(?i)\b(passwords?|passcode|otp|security|verify|verification|suspend\w*|locked|unusual"
    r"|invoice|receipt|refund|payment|billing|past due|overdue|your (order|account|card|bank)|kyc|claim(?! (your |this |the )?(\d+ ?% )?(discount|offer|deal|coupon))|winner|won(?!['’]t)"
    r"|prize|gift ?cards?|bitcoin|crypto\w*|booking (id|confirm\w*)|pnr|e-?ticket|(account|card|bank) statement|shipped|dispatched"
    r"|out for delivery|appointment|interview)\b")
# Things that scams sell. An unknown sender's advert for these keeps its full warning.
_RISKY_GOODS = re.compile(
    r"(?i)\b(viagra|cialis|pharmacy|prescriptions?|pills|weight loss|casino|betting|gambl\w+|jackpot|lottery|loans?"
    r"|pre-?approved|processing fee|credit score|guaranteed|invest\w*|trading|forex|returns|profits?|earn (up to )?[₹$€£\d]"
    r"|earn money|work from home|whats ?app|telegram|upi|bank details|in advance|grants?|eligible|infected|virus|antivirus"
    r"|at risk|expired|government|replica|dating|singles|stock (tips?|market)|shares|intraday|sure[- ]?shot|multiply|\d+x every"
    r"|visas?(?! (card|credit|debit))|immigration|passport|ielts|parcel|customs|inheritance|cure)\b")
_SALES_PRESSURE = {"urgency", "generic_greeting", "shouting", "brand_pressure"}


def _promo_words(text: str) -> int:
    return sum(bool(p.search(text)) for p in _PROMO)


def _company(host: str) -> str | None:
    """The company a host belongs to: a key of BRANDS, or a name from known_companies.py."""
    return next((b for b in BRANDS if is_official(host, b)), None) or known_company(host)


def _belongs(host: str, company: str) -> bool:
    return is_official(host, company) if company in BRANDS else known_company(host) == company


def _footer_icon(link: LinkReport, shown: dict[str, str]) -> bool:
    host = (split_url(link.url).hostname or "").lower().removeprefix("www.")
    text = shown.get(link.url.lower())
    return host in _FOOTER_HOSTS and link.level == "safe" and text is not None and bool(_FOOTER_TEXT.match(text))


def _gmail_map(link: LinkReport, text: str) -> bool:
    """Gmail turns a street address, such as the one in a footer, into a Google Maps search for that same address."""
    parts = split_url(link.url)
    if link.level != "safe" or parts.scheme.lower() != "https" or parts.netloc.lower() != "www.google.com" \
            or not parts.path.startswith("/maps/search/"):
        return False
    query = parse_qs(parts.query)
    if set(query) != {"entry", "source"} or query["entry"] != ["gmail"] or query["source"] != ["g"]:
        return False
    searched = set(re.findall(r"\w+", unquote_plus(parts.path.removeprefix("/maps/search/")).lower()))
    return bool(searched) and searched <= set(re.findall(r"\w+", text.lower()))


def _where(link: LinkReport) -> str:
    """The website and the first part of the path, enough to tell which link is meant."""
    parts = split_url(link.url if "://" in link.url else "https://" + link.url)
    first = (parts.path or "").strip("/").split("/")[0]
    return f"{link.domain}/{first[:20]}" if first else link.domain


def _own_page(link: LinkReport, brand: str) -> bool:
    """True for a page that only the company itself controls."""
    if link.level != "safe":
        return False
    # Plain text such as "support.claude.com" has no https:// in front.
    parts = split_url(link.url if "://" in link.url else "https://" + link.url)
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


def plain_advert(mail: ParsedEmail | None, text: str, signals: list[Signal]) -> bool:
    """An advert by email from a sender we don't know, with no warning signs: spam, but nothing points to a scam."""
    return bool(mail and mail.from_domain and mail.from_domain not in FREE_MAIL and not mail.attachments
                and not any(s.weight > 0 and s.id not in _SALES_PRESSURE for s in signals)
                and not _PERSONAL.search(text) and not _RISKY_GOODS.search(text)
                and not _asks_to_call(text) and _promo_words(text) >= 2)


def company_promotion(mail: ParsedEmail | None, text: str, links: list[LinkReport],
                      signals: list[Signal]) -> Signal | None:
    """A "good" signal when the email is a known company's own advertising: unwanted perhaps, but not a scam."""
    domain = mail.from_domain if mail else ""
    if not domain or domain in FREE_MAIL or _STRANGER_SENDERS.search(mail.from_address) or mail.attachments:
        return None
    brand = _company(domain)
    if brand is None or brand == "GitHub" \
            or any(is_official(domain, b) for b in _CARRIES_STRANGERS_TEXT - {"gmail", "outlook"}):
        return None
    if any(s.weight > 0 and s.id not in _SALES_PRESSURE for s in signals):
        return None
    if _PERSONAL.search(text) or _asks_to_call(text) or _promo_words(text) < 2:
        return None
    links = [lk for lk in links if not _sentence_break(lk)]
    if not links or len(find_urls(text)) >= 25:
        return None
    shown = {(href or "").lower(): (label or "") for href, label in mail.html_links}

    def tracker(lk: LinkReport) -> bool:
        parts = split_url(lk.url)
        return lk.level == "safe" and parts.scheme.lower() == "https" \
            and parts.netloc.lower() in _TRACKERS.get(brand, ())

    company = [_own_page(lk, brand) or tracker(lk) for lk in links]
    if not any(company) or not all(ok or _footer_icon(lk, shown) or _gmail_map(lk, text)
                                   for ok, lk in zip(company, links)):
        return None
    name = brand_label(brand) if brand in BRANDS else brand
    return Signal("company_promotion", f"Advertising from {name}",
                  f"Sent from {mail.from_address}, and the links go through {name}'s own website.", -0.2, "good",
                  [mail.from_address])


def _asks_to_call(text: str) -> bool:
    """A phone number close to words such as "call us". "We will never call you" doesn't count."""
    for m in _CALL.finditer(text):
        if _NEVER.search(text[max(0, m.start() - 30):m.start()]):
            continue
        if _PHONE.search(text[max(0, m.start() - 120):m.end() + 120]):
            return True
    return False


def _sentence_break(link: LinkReport) -> bool:
    """ "…your account.If" and "…Windows.In" look like web addresses when a space is missing."""
    return bool(re.fullmatch(r"[A-Za-z]+\.[A-Z][a-z]", link.url))


def official_notice(mail: ParsedEmail | None, text: str, links: list[LinkReport],
                    signals: list[Signal]) -> tuple[Signal | None, str | None]:
    """(good signal, None) when the email is safe to treat as the company's own notice.

    (None, reason) when the address is a known company's but something else stops that, and (None, None) otherwise.
    """
    domain = mail.from_domain if mail else ""
    if not domain or domain in FREE_MAIL or _STRANGER_SENDERS.search(mail.from_address):
        return None, None
    brand = _company(domain)
    if brand == "GitHub" and mail.from_address != "noreply@github.com":  # the others carry people's comments
        return None, None
    if brand is None or any(is_official(domain, b) for b in _CARRIES_STRANGERS_TEXT - {"gmail", "outlook"}):
        return None, None
    if brand in _MEMBERS_WRITE:
        return None, None
    if any(s.weight > 0 and s.id not in WORDING_ONLY for s in signals):
        return None, None  # the warnings themselves say why
    name = brand_label(brand) if brand in BRANDS else brand

    def blocked(why: str) -> tuple[None, str]:
        return None, f"The address is {name}'s, but {why}. Check in {name}'s own app or website."

    if any(a.extension not in _IMAGES for a in mail.attachments) or _FILE.search(text):
        return blocked("the email has or mentions an attachment")
    if _asks_to_call(text):
        return blocked("it asks you to call a phone number")
    shown: dict[str, str] = {}
    for href, label in mail.html_links:  # the same address used twice: keep any real text
        shown[(href or "").lower()] = (shown.get((href or "").lower(), "") + " " + (label or "")).strip()
    links = [lk for lk in links if not _sentence_break(lk)]
    own = [_own_page(lk, brand) for lk in links]
    if not any(own):
        return blocked("no link goes to its own website")
    for lk, is_own in zip(links, own):
        if not is_own and not _footer_icon(lk, shown) and not _gmail_map(lk, text):
            return blocked(f"it also points to {_where(lk)}, which could be anyone's page")
    if len(find_urls(text)) >= 25:  # find_urls stops there, so some were not checked
        return blocked("it has too many links to check them all")
    return Signal("official_notice", f"The address and links belong to {name}",
                  f"Sent from {mail.from_address}, and all links go to {name}'s own website"
                  + ("." if all(own) else ", apart from social, app-store or map links."),
                  -0.4, "good", [mail.from_address]), None
