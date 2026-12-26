"""Optional live reputation check for links: Google Safe Browsing, PhishTank and OpenPhish.

Privacy: nothing here runs unless the person turns on "Check links online" for that check. Only the
links found in the message are sent, never the message itself.

Providers (each one is used only when it can work):
  * Google Safe Browsing v4  - needs GOOGLE_SAFE_BROWSING_KEY (free key from Google Cloud)
  * PhishTank                - needs PHISHTANK_APP_KEY
  * OpenPhish community feed - no key; the public list is downloaded by the server and cached,
                               so links are matched locally and never sent to OpenPhish

Results are cached for an hour, and every request has a short timeout, so a slow provider only
means "not checked", never a slow or failed scan.
"""

from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field

from text_normalize import split_url

log = logging.getLogger("spamfinder.reputation")

TIMEOUT = 4.0
CACHE_SECONDS = 3600
FEED_SECONDS = 6 * 3600
MAX_URLS = 10
USER_AGENT = "SpamFinder/3.0 (+https://github.com/himanshugithub360/Email_spam_detector)"
OPENPHISH_FEED = "https://openphish.com/feed.txt"
GSB_URL = "https://safebrowsing.googleapis.com/v4/threatMatches:find?key={key}"
PHISHTANK_URL = "https://checkurl.phishtank.com/checkurl/"

# Hosts where anyone can publish pages: a listed page there doesn't make the whole host bad.
SHARED_HOSTS = {
    "sites.google.com", "docs.google.com", "drive.google.com", "forms.gle", "github.io", "githubusercontent.com",
    "blogspot.com", "wordpress.com", "weebly.com", "wixsite.com", "000webhostapp.com", "firebaseapp.com",
    "web.app", "pages.dev", "netlify.app", "vercel.app", "herokuapp.com", "glitch.me", "repl.co",
    "notion.site", "canva.site", "square.site", "godaddysites.com", "ipfs.io", "dropbox.com", "onedrive.live.com",
    "sharepoint.com", "bit.ly", "tinyurl.com", "t.co", "linktr.ee",
}

THREAT_LABELS = {
    "SOCIAL_ENGINEERING": "phishing",
    "MALWARE": "malware",
    "UNWANTED_SOFTWARE": "unwanted software",
    "POTENTIALLY_HARMFUL_APPLICATION": "harmful app",
}


@dataclass
class Finding:
    source: str
    listed: bool
    detail: str = ""


@dataclass
class Reputation:
    url: str
    checked: bool = False
    listed: bool = False
    findings: list[Finding] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def canonical(url: str) -> str:
    url = re.sub(r"(?i)^hxxp", "http", url.strip()).replace("[.]", ".")
    if not re.match(r"(?i)^[a-z][a-z0-9+.-]*://", url):
        url = "http://" + url
    p = split_url(url)
    path = p.path or "/"
    return urllib.parse.urlunsplit((p.scheme.lower(), p.netloc.lower(), path, p.query, ""))


def _host(url: str) -> str:
    return (split_url(url).hostname or "").lower()


def _is_shared(host: str) -> bool:
    return any(host == h or host.endswith("." + h) for h in SHARED_HOSTS)


def _http(url: str, data: bytes | None = None, headers: dict | None = None) -> bytes:
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 - fixed https endpoints
        return resp.read()


# ---------------------------------------------------------------------------------------------- providers
class GoogleSafeBrowsing:
    id, name = "google", "Google Safe Browsing"

    def __init__(self, key: str | None = None):
        self.key = key if key is not None else os.getenv("GOOGLE_SAFE_BROWSING_KEY", "").strip()

    @property
    def enabled(self) -> bool:
        return bool(self.key)

    def check(self, urls: list[str]) -> dict[str, Finding]:
        body = {
            "client": {"clientId": "spamfinder", "clientVersion": "3.0"},
            "threatInfo": {
                "threatTypes": list(THREAT_LABELS),
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": u} for u in urls],
            },
        }
        raw = _http(GSB_URL.format(key=urllib.parse.quote(self.key)), json.dumps(body).encode(),
                    {"Content-Type": "application/json"})
        found = {u: Finding(self.name, False, "Not on Google's list of unsafe sites") for u in urls}
        for match in json.loads(raw or b"{}").get("matches", []):
            u = canonical(match.get("threat", {}).get("url", ""))
            kind = THREAT_LABELS.get(match.get("threatType", ""), "unsafe")
            if u in found:
                found[u] = Finding(self.name, True, f"Google lists this link as {kind}")
        return found


class PhishTank:
    id, name = "phishtank", "PhishTank"

    def __init__(self, key: str | None = None):
        self.key = key if key is not None else os.getenv("PHISHTANK_APP_KEY", "").strip()

    @property
    def enabled(self) -> bool:
        return bool(self.key)

    def _one(self, url: str) -> Finding:
        form = urllib.parse.urlencode({"url": url, "format": "json", "app_key": self.key}).encode()
        res = json.loads(_http(PHISHTANK_URL, form, {"User-Agent": "phishtank/spamfinder"})).get("results", {})
        if res.get("in_database") and res.get("valid") and res.get("verified"):
            return Finding(self.name, True, "Reported and verified as phishing on PhishTank")
        return Finding(self.name, False, "Not a verified phishing link on PhishTank")

    def check(self, urls: list[str]) -> dict[str, Finding]:
        with ThreadPoolExecutor(max_workers=4) as pool:
            return dict(zip(urls, pool.map(self._one, urls)))


class OpenPhish:
    id, name = "openphish", "OpenPhish"

    def __init__(self, feed_url: str = OPENPHISH_FEED):
        self.feed_url = feed_url
        self._urls: set[str] = set()
        self._hosts: set[str] = set()
        self._loaded = 0.0
        self._lock = threading.Lock()

    @property
    def enabled(self) -> bool:
        return os.getenv("SPAMFINDER_OPENPHISH", "1").strip().lower() not in ("0", "false", "off", "no")

    def load(self, lines: list[str]) -> None:
        urls = {canonical(x) for x in lines if x.strip()}
        self._urls = {u.rstrip("/") for u in urls}
        self._hosts = {h for h in (_host(u) for u in urls) if h and not _is_shared(h)}
        self._loaded = time.time()

    def _refresh(self) -> None:
        with self._lock:
            if time.time() - self._loaded < FEED_SECONDS and self._urls:
                return
            self.load(_http(self.feed_url).decode("utf-8", "ignore").splitlines())

    def check(self, urls: list[str]) -> dict[str, Finding]:
        self._refresh()
        out = {}
        for u in urls:
            host = _host(u)
            if u.rstrip("/") in self._urls:
                out[u] = Finding(self.name, True, "This exact link is on OpenPhish's live phishing list")
            elif host in self._hosts:
                out[u] = Finding(self.name, True, "This website is on OpenPhish's live phishing list")
            else:
                out[u] = Finding(self.name, False, "Not on OpenPhish's live phishing list")
        return out


# ---------------------------------------------------------------------------------------------- service
class ReputationService:
    def __init__(self, providers: list | None = None):
        self.providers = providers if providers is not None else [GoogleSafeBrowsing(), PhishTank(), OpenPhish()]
        self._cache: dict[tuple[str, str], tuple[float, Finding]] = {}

    def status(self) -> dict:
        return {
            "available": any(p.enabled for p in self.providers),
            "providers": [{"id": p.id, "name": p.name, "enabled": p.enabled} for p in self.providers],
        }

    def _provider(self, p, urls: list[str]) -> dict[str, Finding]:
        now = time.time()
        out, todo = {}, []
        for u in urls:
            hit = self._cache.get((p.id, u))
            if hit and now - hit[0] < CACHE_SECONDS:
                out[u] = hit[1]
            else:
                todo.append(u)
        if todo:
            try:
                fresh = p.check(todo)
            except Exception as exc:  # noqa: BLE001 - one provider failing must not break the scan
                log.warning("%s check failed: %s", p.name, exc)
                fresh = {}
            for u, f in fresh.items():
                self._cache[(p.id, u)] = (now, f)
            out.update(fresh)
        return out

    def check(self, urls: list[str]) -> dict[str, Reputation]:
        """Reputation for each URL (keys are the URLs as given)."""
        keyed = {u: canonical(u) for u in urls[:MAX_URLS]}
        canon = sorted(set(keyed.values()))
        active = [p for p in self.providers if p.enabled]
        results = {c: Reputation(c) for c in canon}
        if not canon or not active:
            return {u: results[c] for u, c in keyed.items()}
        with ThreadPoolExecutor(max_workers=len(active)) as pool:
            per_provider = list(pool.map(lambda p: self._provider(p, canon), active))
        for found in per_provider:
            for c, f in found.items():
                rep = results[c]
                rep.checked = True
                rep.findings.append(f)
                rep.listed = rep.listed or f.listed
        return {u: results[c] for u, c in keyed.items()}
