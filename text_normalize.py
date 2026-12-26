"""Undo the tricks spammers use to hide words from filters.

`normalize_text` returns the cleaned text plus a list of the tricks it found, e.g.

    >>> normalize_text("Cl1ck h3re to cla1m your FR33 prize").text
    'Click here to claim your FREE prize'

Tricks handled:
- invisible characters (zero-width spaces, soft hyphens)
- "fancy" Unicode letters (𝐅𝐑𝐄𝐄, ＦＲＥＥ), folded with NFKC
- look-alike letters from other alphabets (Cyrillic "а" in "pаypal")
- leetspeak in known spam words (fr33, c1ick, pr!ze, $ave)
- spaced-out words (F R E E, f.r.e.e)
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from urllib.parse import SplitResult, urlsplit

# Words spammers like to disguise. A disguised token is only rewritten when it maps
# onto one of these, so ordinary tokens such as "4pm", "mp3" or "b2b" are left alone.
SPAM_LEXICON = frozenset("""
free win wins winner won prize prizes cash money click claim claims offer urgent account accounts
verify verification password login bank banking bonus gift card cards crypto bitcoin update reward
rewards congratulations congrats selected lottery loan loans credit deal deals sale discount call
text reply viagra cialis casino bet betting paypal amazon apple netflix microsoft whatsapp instagram
facebook google iphone samsung refund payment pay invoice delivery parcel package kyc otp pin
unlock suspended blocked limited security alert winner guaranteed investment profit income earn
dating sexy hot girls singles cheap order now today limited exclusive voucher coupon jackpot
save entry urgent
""".split())

_ZERO_WIDTH_RE = re.compile("[\u200b\u200c\u200d\u200e\u200f\u2060\u2061\u2062\u2063\ufeff\u00ad\u034f]")

# Letters from other scripts that look like Latin ones.
_HOMOGLYPHS = str.maketrans({
    # Cyrillic
    "а": "a", "в": "b", "е": "e", "ё": "e", "к": "k", "м": "m", "н": "h", "о": "o", "р": "p",
    "с": "c", "т": "t", "у": "y", "х": "x", "ѕ": "s", "і": "i", "ї": "i", "ј": "j", "ԁ": "d",
    "ԛ": "q", "ԝ": "w", "ӏ": "l", "һ": "h",
    "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O", "Р": "P", "С": "C",
    "Т": "T", "У": "Y", "Х": "X", "Ѕ": "S", "І": "I", "Ј": "J",
    # Greek
    "α": "a", "ο": "o", "ρ": "p", "ν": "v", "τ": "t", "ι": "i", "κ": "k", "χ": "x", "υ": "u",
    "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K", "Μ": "M", "Ν": "N",
    "Ο": "O", "Ρ": "P", "Τ": "T", "Υ": "Y", "Χ": "X",
})
_LATIN_RE = re.compile(r"[A-Za-z]")
_CONFUSABLE_RE = re.compile("[" + "".join(k for k in map(chr, _HOMOGLYPHS.keys())) + "]")

# Leetspeak: two variants for "1" ("i" and "l") and "|" so both cl1ck and fl1p resolve.
_LEET_A = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b",
                         "@": "a", "$": "s", "!": "i", "|": "l", "€": "e", "£": "l"})
_LEET_B = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b",
                         "@": "a", "$": "s", "!": "i", "|": "i", "€": "e", "£": "e"})
_LEET_CHARS = set("013457 8@$!|€£".replace(" ", ""))
_TOKEN_RE = re.compile(r"[^\s.,;:?()\[\]{}\"'<>/\\]+")

# "F R E E", "f.r.e.e", "F-R-E-E" (at least 4 single letters split by one separator).
_SPACED_RE = re.compile(r"(?<![A-Za-z])((?:[A-Za-z][ .\-_*]){3,}[A-Za-z])(?![A-Za-z])")


@dataclass
class Normalized:
    text: str
    tricks: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)

    def note(self, trick: str, example: str | None = None) -> None:
        if trick not in self.tricks:
            self.tricks.append(trick)
        if example and example not in self.examples and len(self.examples) < 6:
            self.examples.append(example)


def _fix_leet_token(token: str) -> str | None:
    """Return the real word if `token` is a disguised spam word, else None."""
    core = token.strip("!.,?*")
    if len(core) < 3 or not any(c in _LEET_CHARS for c in core) or not _LATIN_RE.search(core):
        return None
    if core.isdigit():
        return None
    for table in (_LEET_A, _LEET_B):
        candidate = core.translate(table)
        if candidate.lower() in SPAM_LEXICON:
            # Keep the original capitalisation style.
            return candidate.upper() if core.upper() == core and any(c.isalpha() for c in core) else candidate
    return None


def normalize_text(text: str) -> Normalized:
    text = "" if text is None else str(text)
    result = Normalized(text)

    # 1. Invisible characters.
    if _ZERO_WIDTH_RE.search(text):
        result.note("hidden_characters")
        text = _ZERO_WIDTH_RE.sub("", text)

    # 2. Fancy Unicode letters (math bold, full-width, circled, …).
    folded = unicodedata.normalize("NFKC", text)
    if folded != text:
        fancy = [c for c in text if ord(c) > 0x2000 and unicodedata.normalize("NFKC", c).isascii()
                 and unicodedata.normalize("NFKC", c).isalnum()]
        if fancy:
            result.note("fancy_letters", "".join(fancy[:12]))
        text = folded

    # 3. Look-alike letters, only inside words that also contain Latin letters
    #    (so genuine Russian or Greek text is left untouched).
    def fix_mixed(match: re.Match) -> str:
        word = match.group(0)
        if _LATIN_RE.search(word) and _CONFUSABLE_RE.search(word):
            fixed = word.translate(_HOMOGLYPHS)
            result.note("lookalike_letters", f"{word} → {fixed}")
            return fixed
        return word

    text = re.sub(r"\w+", fix_mixed, text)

    # 4. Spaced-out words.
    def join_spaced(match: re.Match) -> str:
        joined = re.sub(r"[ .\-_*]", "", match.group(1))
        if joined.lower() in SPAM_LEXICON:
            result.note("spaced_letters", f"{match.group(1)} → {joined}")
            return joined
        return match.group(1)

    text = _SPACED_RE.sub(join_spaced, text)

    # 5. Leetspeak in known spam words.
    def fix_token(match: re.Match) -> str:
        token = match.group(0)
        fixed = _fix_leet_token(token)
        if fixed is None:
            return token
        result.note("leetspeak", f"{token} → {fixed}")
        prefix = token[: len(token) - len(token.lstrip("!.,?*"))]
        suffix = token[len(token.rstrip("!.,?*")):]
        return prefix + fixed + suffix

    text = _TOKEN_RE.sub(fix_token, text)

    result.text = text
    return result


# ------------------------------------------------------------------ model input
URL_RE = re.compile(
    r"(?i)\b(?:(?:https?|hxxps?)://|www\.)[^\s<>\"']+"
    r"|\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:com|net|org|info|biz|io|co|in|uk|us|me|ly|gl|to|xyz|top"
    r"|club|online|site|shop|store|live|click|link|buzz|icu|tk|ml|ga|cf|gq|cam|rest|app|vip|win|loan|work"
    r"|ru|cn|de|fr|es|it|br|au|ca|ai|cc|tv|sh|be|nl|pl)\b(?:/[^\s<>\"']*)?"
)
EMAIL_RE = re.compile(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b")
MONEY_RE = re.compile(r"(?i)(?:[£$€₹¥]|rs\.?\s?|inr\s?|usd\s?)\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:k|lakh|crore|million))?"
                      r"|\b\d[\d,]*(?:\.\d+)?\s?(?:rs|rupees|dollars|euros|pounds|usd|inr|btc|usdt)\b")
PHONE_RE = re.compile(r"(?<![\w£$€₹])\+?\d[\d\s\-().]{8,}\d\b")


def split_url(url: str) -> SplitResult:
    """urlsplit that never fails: scam texts contain broken links such as "http://[abc" or "http://a[.]com"."""
    for candidate in (url, re.sub(r"[\[\]]", "", url), re.sub(r"[^\x21-\x7e]|[\[\]]", "", url)):
        try:
            parts = urlsplit(candidate)
            parts.hostname
            return parts
        except ValueError:
            continue
    return urlsplit("")

def model_text(text: str) -> str:
    """Normalized text with links, emails, amounts and phone numbers replaced by tokens.

    The tokens help the model generalise: it learns "this message contains a link"
    instead of memorising one particular link.
    """
    t = normalize_text(text).text
    t = EMAIL_RE.sub(" emailaddr ", t)
    t = URL_RE.sub(" urllink ", t)
    t = MONEY_RE.sub(" moneyamt ", t)
    t = PHONE_RE.sub(" phonenum ", t)
    return t
