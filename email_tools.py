"""Read raw emails (.eml files or a pasted email with its headers).

Pulls out what a scam check needs: the real sender, reply-to address, SPF/DKIM/DMARC
results, the readable body, where each link *really* goes, and the attachments.
Uses only the Python standard library.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from email import message_from_string, policy
from email.utils import getaddresses, parseaddr
from html import unescape
from html.parser import HTMLParser

_HEADER_LINE = re.compile(r"^[A-Za-z][A-Za-z0-9-]{1,40}:[ \t]")
_KEY_HEADERS = ("from:", "subject:", "to:", "received:", "date:", "message-id:", "return-path:",
                "mime-version:", "reply-to:", "delivered-to:")


def looks_like_email(text: str) -> bool:
    """True when `text` starts with an email header block (From:, Subject:, …)."""
    lines = (text or "").lstrip().splitlines()[:80]
    headers = [ln.lower() for ln in lines if _HEADER_LINE.match(ln)]
    has_from = any(h.startswith("from:") for h in headers)
    key = sum(any(h.startswith(k) for h in headers) for k in _KEY_HEADERS)
    return bool(lines) and _HEADER_LINE.match(lines[0]) is not None and has_from and key >= 2


class _HTMLText(HTMLParser):
    """HTML -> readable text, and collect (href, visible text) for every link."""

    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "article"}

    EDGE = "\x00"  # where a link or table cell starts or ends

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.links: list[tuple[str, str]] = []
        self._skip = 0
        self._href: str | None = None
        self._anchor: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "head", "title"):
            self._skip += 1
        elif tag == "a":
            self._href = dict(attrs).get("href")
            self._anchor = []
            self.parts.append(self.EDGE)
        elif tag in ("td", "th"):
            self.parts.append(self.EDGE)
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "head", "title"):
            self._skip = max(0, self._skip - 1)
        elif tag == "a" and self._href is not None:
            self.links.append((self._href, "".join(self._anchor).strip()))
            self._href = None
            self.parts.append(self.EDGE)
        elif tag in ("td", "th"):
            self.parts.append(self.EDGE)
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._skip:
            return
        self.parts.append(data.replace(self.EDGE, ""))
        if self._href is not None:
            self._anchor.append(data)

    def text(self) -> str:
        t = "".join(self.parts)
        # Neighbouring links must not run together: "Review devices" + "claude.ai" is not "devicesclaude.ai".
        t = re.sub(r"(?<=\w)\x00+(?=\w)", " ", t).replace(self.EDGE, "")
        t = re.sub(r"[ \t\r\f\v]+", " ", t)
        return re.sub(r"\n\s*\n+", "\n\n", t).strip()


def html_to_text(html: str) -> tuple[str, list[tuple[str, str]]]:
    parser = _HTMLText()
    try:
        parser.feed(html)
        parser.close()
    except Exception:  # malformed HTML: fall back to stripping tags
        return re.sub(r"<[^>]+>", " ", unescape(html)), []
    return parser.text(), parser.links


@dataclass
class Attachment:
    filename: str
    content_type: str
    size: int

    @property
    def extension(self) -> str:
        return self.filename.lower().rsplit(".", 1)[-1] if "." in self.filename else ""


@dataclass
class ParsedEmail:
    from_name: str = ""
    from_address: str = ""
    reply_to: str = ""
    return_path: str = ""
    to: list[str] = field(default_factory=list)
    subject: str = ""
    date: str = ""
    body: str = ""
    html_links: list[tuple[str, str]] = field(default_factory=list)
    attachments: list[Attachment] = field(default_factory=list)
    auth: dict[str, str] = field(default_factory=dict)  # {"spf": "pass", "dkim": "fail", ...}

    @property
    def from_domain(self) -> str:
        return self.from_address.rsplit("@", 1)[-1].lower() if "@" in self.from_address else ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["from_domain"] = self.from_domain
        d.pop("html_links", None)
        d["attachments"] = [asdict(a) | {"extension": a.extension} for a in self.attachments]
        return d


_AUTH_RE = re.compile(r"\b(spf|dkim|dmarc)\s*=\s*([a-z]+)", re.I)


def _auth_results(msg) -> dict[str, str]:
    results: dict[str, str] = {}
    for header in msg.get_all("Authentication-Results", []) or []:
        for kind, value in _AUTH_RE.findall(str(header)):
            results.setdefault(kind.lower(), value.lower())
    spf = msg.get("Received-SPF")
    if spf and "spf" not in results:
        results["spf"] = str(spf).split()[0].lower()
    return results


def _part_text(part) -> str:
    encoding = str(part.get("Content-Transfer-Encoding", "")).strip().lower()
    if encoding not in ("base64", "quoted-printable"):
        # Already readable text. get_content() would turn Hindi letters or dashes into "\\u0939" codes.
        payload = part.get_payload()
        if isinstance(payload, str):
            return payload
    try:
        return str(part.get_content())
    except Exception:
        content = part.get_payload(decode=True) or b""
        return content.decode("utf-8", "replace") if isinstance(content, bytes) else str(content)


def parse_email(raw: str) -> ParsedEmail:
    msg = message_from_string(raw.lstrip(), policy=policy.default)
    out = ParsedEmail()

    name, addr = parseaddr(str(msg.get("From", "")))
    out.from_name, out.from_address = name.strip(), addr.strip().lower()
    out.reply_to = parseaddr(str(msg.get("Reply-To", "")))[1].lower()
    out.return_path = parseaddr(str(msg.get("Return-Path", "")))[1].lower()
    out.to = [a for _, a in getaddresses([str(v) for v in msg.get_all("To", []) or []]) if a][:5]
    out.subject = str(msg.get("Subject", "")).strip()
    out.date = str(msg.get("Date", "")).strip()
    out.auth = _auth_results(msg)

    plain_parts, html_parts = [], []
    if msg.is_multipart():
        for part in msg.walk():
            if part.is_multipart():
                continue
            filename = part.get_filename()
            disposition = (part.get_content_disposition() or "").lower()
            ctype = part.get_content_type()
            if filename or disposition == "attachment":
                try:
                    size = len(part.get_payload(decode=True) or b"")
                except Exception:
                    size = 0
                out.attachments.append(Attachment(filename or "(unnamed)", ctype, size))
                continue
            content = _part_text(part)
            if ctype == "text/plain":
                plain_parts.append(str(content))
            elif ctype == "text/html":
                html_parts.append(str(content))
    else:
        content = _part_text(msg)
        (html_parts if msg.get_content_type() == "text/html" or re.search(r"<html|<body|<a\s", content, re.I)
         else plain_parts).append(content)

    for html in html_parts:
        text, links = html_to_text(html)
        out.html_links.extend(links)
        if not plain_parts:
            plain_parts.append(text)
    out.body = "\n\n".join(p.strip() for p in plain_parts if p and p.strip())
    return out
