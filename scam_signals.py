"""Explainable, rule-based scam signals that work alongside the ML model.

The ML model judges *words*. Scammers also give themselves away through things a
word model cannot see: where links really go, who the email is really from, what
the message asks you to do, and tricks used to hide words. This module checks those.

Everything here is plain Python (no network calls), so it is fast and private.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import asdict, dataclass, field

from known_companies import known_company
from text_normalize import EMAIL_RE, split_url

# ============================================================== brands
# Brand -> its official registrable domains. Used to spot impersonation and look-alikes.
BRANDS: dict[str, tuple[str, ...]] = {
    "paypal": ("paypal.com", "paypal.me"),
    "amazon": ("amazon.com", "amazon.in", "amazon.co.uk", "amazon.de", "amazon.ca", "amazon.fr",
               "amazon.es", "amazon.it", "amazon.com.au", "amzn.to", "amazon.ae", "amazon.sg"),
    "apple": ("apple.com", "icloud.com", "apple.co"),
    "icloud": ("icloud.com", "apple.com"),
    "microsoft": ("microsoft.com", "live.com", "outlook.com", "office.com", "microsoftonline.com",
                  "office365.com", "msn.com", "aka.ms"),
    "outlook": ("outlook.com", "microsoft.com", "live.com", "office.com"),
    "office365": ("office.com", "microsoft.com", "office365.com"),
    "netflix": ("netflix.com",),
    "google": ("google.com", "gmail.com", "youtube.com", "google.co.in", "google.co.uk", "g.co"),
    "gmail": ("gmail.com", "google.com"),
    "facebook": ("facebook.com", "fb.com", "meta.com", "fb.me"),
    "instagram": ("instagram.com", "facebook.com", "meta.com"),
    "whatsapp": ("whatsapp.com", "wa.me", "whatsapp.net"),
    "linkedin": ("linkedin.com", "lnkd.in"),
    "dhl": ("dhl.com", "dhl.de", "dhl.co.uk", "dhl.in"),
    "fedex": ("fedex.com",),
    "ups": ("ups.com",),
    "usps": ("usps.com",),
    "royalmail": ("royalmail.com",),
    "indiapost": ("indiapost.gov.in",),
    "sbi": ("sbi.co.in", "onlinesbi.sbi", "onlinesbi.com", "sbi.bank.in"),
    "hdfc": ("hdfcbank.com", "hdfcbank.net", "hdfc.com"),
    "icici": ("icicibank.com",),
    "axis": ("axisbank.com",),
    "kotak": ("kotak.com",),
    "paytm": ("paytm.com",),
    "phonepe": ("phonepe.com",),
    "chase": ("chase.com",),
    "wellsfargo": ("wellsfargo.com",),
    "bankofamerica": ("bankofamerica.com",),
    "citibank": ("citi.com", "citibank.com"),
    "hsbc": ("hsbc.com", "hsbc.co.uk", "hsbc.co.in"),
    "barclays": ("barclays.co.uk", "barclays.com"),
    "irs": ("irs.gov",),
    "hmrc": ("gov.uk",),
    "coinbase": ("coinbase.com",),
    "binance": ("binance.com",),
    "metamask": ("metamask.io",),
    "steam": ("steampowered.com", "steamcommunity.com"),
    "spotify": ("spotify.com",),
    "ebay": ("ebay.com", "ebay.co.uk", "ebay.in"),
    "flipkart": ("flipkart.com",),
    "docusign": ("docusign.com", "docusign.net"),
    "dropbox": ("dropbox.com",),
}
# Brand names as they appear in text ("Bank of America", "Royal Mail", "India Post").
BRAND_ALIASES = {
    "bank of america": "bankofamerica", "royal mail": "royalmail", "india post": "indiapost",
    "wells fargo": "wellsfargo", "state bank of india": "sbi", "hdfc bank": "hdfc", "icici bank": "icici",
    "axis bank": "axis", "office 365": "office365", "microsoft 365": "office365", "apple id": "apple",
    "income tax": "incometax", "phone pe": "phonepe",
}
BRANDS["incometax"] = ("incometax.gov.in", "gov.in")

# Many-part public suffixes, so "evil.co.uk" -> registrable domain "evil.co.uk".
_MULTI_SUFFIXES = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk", "com.au", "net.au", "org.au", "co.in", "net.in",
    "org.in", "gov.in", "ac.in", "co.jp", "com.br", "co.za", "com.mx", "com.sg", "co.nz", "com.tr",
    "com.cn", "com.hk", "co.kr", "com.ar", "bank.in",
}
SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "cutt.ly", "rebrand.ly",
    "t.ly", "shorturl.at", "rb.gy", "tiny.cc", "s.id", "bit.do", "v.gd", "qrco.de", "shorte.st",
    "adf.ly", "bl.ink", "short.io", "tinu.be", "u.to", "clck.ru", "surl.li",
}
SUSPICIOUS_TLDS = {
    "xyz", "top", "club", "online", "site", "icu", "tk", "ml", "ga", "cf", "gq", "buzz", "rest", "cam",
    "click", "link", "work", "loan", "win", "bid", "zip", "mov", "country", "kim", "men", "party",
    "review", "stream", "gdn", "racing", "date", "faith", "science", "cricket", "accountant", "monster",
    "cyou", "sbs", "cfd", "quest", "support", "help", "lol", "fit", "bond",
}
FREE_MAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "yahoo.co.in", "yahoo.co.uk", "hotmail.com",
    "outlook.com", "live.com", "msn.com", "aol.com", "icloud.com", "proton.me", "protonmail.com",
    "gmx.com", "gmx.de", "mail.com", "yandex.com", "yandex.ru", "zoho.com", "rediffmail.com",
}
RISKY_FILE_EXT = {
    "exe": "a program", "scr": "a program", "msi": "an installer", "bat": "a script", "cmd": "a script",
    "js": "a script", "vbs": "a script", "ps1": "a script", "hta": "a script", "jar": "a program",
    "apk": "an Android app", "lnk": "a shortcut that runs code", "iso": "a disk image", "img": "a disk image",
    "docm": "a document with macros", "xlsm": "a spreadsheet with macros", "pptm": "a presentation with macros",
    "html": "a web page (often a fake login form)", "htm": "a web page (often a fake login form)",
    "zip": "an archive", "rar": "an archive", "7z": "an archive",
}
# Files that run code when opened: an email carrying one is never "safe", however friendly it sounds.
PROGRAM_EXT = {"exe", "scr", "msi", "bat", "cmd", "js", "vbs", "ps1", "hta", "jar", "apk", "lnk"}
CAREFUL_EXT = {"iso", "img", "docm", "xlsm", "pptm", "html", "htm"}
MESSAGING_HOSTS = {"t.me": "Telegram", "telegram.me": "Telegram", "telegram.dog": "Telegram", "wa.me": "WhatsApp",
                   "chat.whatsapp.com": "WhatsApp", "api.whatsapp.com": "WhatsApp", "signal.me": "Signal"}
PHISHY_PATH_WORDS = ("login", "signin", "sign-in", "verify", "verification", "secure", "account", "update",
                     "unlock", "wallet", "kyc", "confirm", "password", "banking", "billing", "suspend",
                     "recover", "validate", "auth", "redeliver", "payment")

_LEET = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
_LEET_I = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
_KNOWN_TLDS = (
    "com|net|org|info|biz|io|co|in|uk|us|me|ly|gl|to|xyz|top|club|online|site|shop|store|live|click|link|buzz"
    "|icu|tk|ml|ga|cf|gq|cam|rest|app|vip|win|loan|work|ru|cn|de|fr|es|it|br|au|ca|ai|cc|tv|sh|be|nl|pl|gov"
    "|edu|support|help|lol|fit|bond|cyou|sbs|cfd|quest|monster|zip|mov|ms|gd|at|ch|se|no|jp|kr|sg|ae|za|mx"
    "|ar|tr|id|ph|my|pk|bd|lk|np|ng|ke|eu|asia|mobi|pro|tech|space|website|page|dev|bank|sbi|ws|su|gy|li|im"
)
URL_FIND_RE = re.compile(
    r"(?i)(?<![@\w.-])(?:(?:https?|hxxps?)://[^\s<>\"'`]+|www\.[^\s<>\"'`]+"
    r"|(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:xn--[a-z0-9-]+|" + _KNOWN_TLDS + r")\b(?::\d+)?(?:/[^\s<>\"'`]*)?)"
)


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def registrable_domain(host: str) -> str:
    labels = host.lower().strip(".").split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in _MULTI_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def is_official(domain: str, brand: str) -> bool:
    reg = registrable_domain(domain)
    return any(reg == registrable_domain(d) or domain.endswith("." + d) or domain == d for d in BRANDS[brand])


def lookalike_brand(domain: str) -> str | None:
    """Brand that `domain` imitates (paypa1.com, arnazon.in, micros0ft-support.com), if any."""
    reg = registrable_domain(domain)
    name = reg.split(".")[0]
    candidates = {name, name.translate(_LEET), name.translate(_LEET_I), name.replace("rn", "m"),
                  name.replace("vv", "w")}
    for brand in BRANDS:
        if is_official(domain, brand) or len(brand) < 4:
            continue
        for cand in candidates:
            parts = re.split(r"[-_]", cand)
            if cand != name and (cand == brand or brand in parts):
                return brand
            if len(brand) >= 5 and abs(len(cand) - len(brand)) <= 1 and _levenshtein(cand, brand) == 1:
                return brand
    return None


def brand_in_domain(domain: str) -> str | None:
    """Brand named inside a domain that does not belong to it (paypal.secure-login.com)."""
    labels = re.split(r"[.\-_]", domain.lower())
    for brand in BRANDS:
        if len(brand) < 4 and brand not in ("sbi", "ups", "irs", "dhl"):
            continue
        if brand in labels or any(lbl.startswith(brand) and len(lbl) > len(brand) + 2 for lbl in labels):
            if not is_official(domain, brand):
                return brand
    return None


# ============================================================== links
@dataclass
class LinkReport:
    url: str
    display: str  # defanged, safe to show
    domain: str
    level: str  # "safe" | "caution" | "danger"
    score: float
    reasons: list[str] = field(default_factory=list)
    official_for: str | None = None
    shown_as: str | None = None  # text shown for an HTML link, if different
    reputation: dict | None = None  # live reputation check, only when the person turned it on

    def to_dict(self) -> dict:
        return asdict(self)


def defang(url: str) -> str:
    return re.sub(r"(?i)^http", "hxxp", url).replace(".", "[.]")


def find_urls(text: str) -> list[str]:
    seen, out = set(), []
    for m in URL_FIND_RE.finditer(text or ""):
        url = m.group(0).rstrip(".,;:!?)]}'\"")
        if EMAIL_RE.fullmatch(url) or len(url) < 4:
            continue
        key = url.lower()
        if key not in seen:
            seen.add(key)
            out.append(url)
    return out[:25]


def analyze_url(url: str, shown_as: str | None = None) -> LinkReport:
    raw = url.strip()
    fixed = re.sub(r"(?i)^hxxp", "http", raw)
    if not re.match(r"(?i)^[a-z][a-z0-9+.-]*://", fixed):
        fixed = "http://" + fixed
    parts = split_url(fixed)
    host = (parts.hostname or "").lower()
    reasons: list[str] = []
    score = 0.0

    def add(points: float, reason: str) -> None:
        nonlocal score
        score += points
        reasons.append(reason)

    if "@" in parts.netloc:
        add(0.5, "Uses an '@' trick: everything before the '@' is ignored by your browser")

    try:
        ipaddress.ip_address(host)
        add(0.5, "Points to a raw IP address instead of a website name")
        is_ip = True
    except ValueError:
        is_ip = False

    shown_domain = host
    if host.startswith("xn--") or ".xn--" in host:
        try:
            shown_domain = host.encode("ascii").decode("idna")
        except Exception:
            pass
        add(0.45, f"Uses special international characters to imitate another name ({shown_domain})")

    reg = registrable_domain(host) if host and not is_ip else host
    official_for = None
    for brand in BRANDS:
        if host and not is_ip and is_official(host, brand):
            official_for = brand
            break

    if host in MESSAGING_HOSTS:
        official_for = None
        add(0.25, f"Opens a private {MESSAGING_HOSTS[host]} chat – scammers move victims there to avoid filters")

    if not official_for and not is_ip and host and host not in MESSAGING_HOSTS:
        tld = host.rsplit(".", 1)[-1]
        if reg in SHORTENERS or host in SHORTENERS:
            add(0.3, "A shortened link that hides where it really goes")
        if tld in SUSPICIOUS_TLDS:
            add(0.3, f"Uses a '.{tld}' address, popular with scammers because it's cheap and anonymous")
        look = lookalike_brand(host)
        if look:
            add(0.6, f"Looks like {brand_label(look)}'s website but isn't ({reg})")
        else:
            named = brand_in_domain(host)
            if named:
                add(0.5, f"Mentions {brand_label(named)} but isn't one of their official websites")
        subdomains = host.count(".") - reg.count(".")
        if subdomains >= 3:
            add(0.2, "Has an unusually long chain of sub-domains")
        if sum(c.isdigit() for c in reg) >= 4 or reg.count("-") >= 2:
            add(0.15, "The website name looks randomly generated")
        path = (parts.path + "?" + parts.query).lower()
        hits = [w for w in PHISHY_PATH_WORDS if w in host or w in path]
        if hits and not known_company(host):  # genuine sites have login and account pages too
            add(0.2, f"Address contains '{hits[0]}', a word often used on fake login pages")

    ext = parts.path.lower().rsplit(".", 1)[-1] if "." in parts.path.rsplit("/", 1)[-1] else ""
    if ext in RISKY_FILE_EXT and ext not in ("html", "htm"):
        add(0.5, f"Downloads {RISKY_FILE_EXT[ext]} (.{ext}) – don't open it")
    if fixed.lower().startswith("http://") and raw.lower().startswith("http://") and not official_for \
            and not known_company(host):
        add(0.1, "Not a secure (https) connection")
    if len(raw) > 120:
        add(0.1, "Very long address, often used to hide the real destination")

    if shown_as:
        shown_urls = find_urls(shown_as)
        if shown_urls:
            shown_host = (split_url(shown_urls[0] if "://" in shown_urls[0] else "http://" + shown_urls[0]).hostname or "")
            same_company = known_company(host) and known_company(host) == known_company(shown_host)
            if shown_host and registrable_domain(shown_host) != reg and not same_company:
                add(0.6, f"The link says '{shown_host}' but actually goes to '{host}'")

    if official_for and score < 0.3:
        level = "safe"
    elif score >= 0.5:
        level = "danger"
    elif score >= 0.2:
        level = "caution"
    else:
        level = "safe"
    return LinkReport(url=raw, display=defang(raw), domain=shown_domain or reg, level=level,
                      score=round(min(score, 1.0), 2), reasons=reasons, official_for=official_for,
                      shown_as=shown_as if shown_as and shown_as.strip() != raw else None)


def brand_label(brand: str) -> str:
    labels = {"paypal": "PayPal", "sbi": "SBI", "hdfc": "HDFC Bank", "icici": "ICICI Bank", "axis": "Axis Bank",
              "dhl": "DHL", "ups": "UPS", "usps": "USPS", "irs": "the IRS", "hmrc": "HMRC", "fedex": "FedEx",
              "bankofamerica": "Bank of America", "wellsfargo": "Wells Fargo", "royalmail": "Royal Mail",
              "indiapost": "India Post", "hsbc": "HSBC", "icloud": "iCloud", "office365": "Microsoft 365",
              "linkedin": "LinkedIn", "phonepe": "PhonePe", "incometax": "the Income Tax Department",
              "docusign": "DocuSign", "metamask": "MetaMask", "whatsapp": "WhatsApp", "ebay": "eBay"}
    return labels.get(brand, brand.capitalize())


def brands_mentioned(text: str) -> list[str]:
    low = text.lower()
    found = []
    for alias, brand in BRAND_ALIASES.items():
        if alias in low and brand not in found:
            found.append(brand)
    for brand in BRANDS:
        if brand not in found and re.search(rf"\b{re.escape(brand)}\b", low):
            found.append(brand)
    return found


# ============================================================== language
_STOPWORDS = {
    "en": "the and you your to of is are for this that with have be will on in it we our please now from",
    "es": "el la los las de que y en un una por para con su sus es tu usted ha has su cuenta ahora",
    "fr": "le la les de des et est une un pour vous votre avec sur dans pas ce cette nous",
    "de": "der die das und ist sie ihr ihre nicht ein eine mit für auf zu den dem bitte jetzt",
    "pt": "o a os as de que e em um uma para com seu sua você não por está sua conta agora",
    "it": "il la di che e un una per con non sono questo il tuo tua conto ora",
    "nl": "de het een en van ik je mijn is dit niet op voor met kan kun uw naar bericht nieuwe",
    "hinglish": "hai ka ki ke aap apka aapka kar karo kare nahi mein se ko hoga jayega kya bhi hain "
                "abhi turant paise khata yeh ye",
}
_STOPWORDS = {k: set(v.split()) for k, v in _STOPWORDS.items()}
_SCRIPTS = [
    ("hi", "Hindi", re.compile(r"[\u0900-\u097F]")),
    ("bn", "Bengali", re.compile(r"[\u0980-\u09FF]")),
    ("ta", "Tamil", re.compile(r"[\u0B80-\u0BFF]")),
    ("te", "Telugu", re.compile(r"[\u0C00-\u0C7F]")),
    ("ar", "Arabic/Urdu", re.compile(r"[\u0600-\u06FF]")),
    ("ru", "Russian", re.compile(r"[\u0400-\u04FF]")),
    ("zh", "Chinese/Japanese", re.compile(r"[\u4E00-\u9FFF\u3040-\u30FF]")),
    ("ko", "Korean", re.compile(r"[\uAC00-\uD7AF]")),
]
LANG_NAMES = {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese",
              "it": "Italian", "nl": "Dutch", "hinglish": "Hinglish", "hi": "Hindi"}
# Languages the ML model has seen training examples for.
MODEL_LANGUAGES = {"en": 1.0, "hi": 0.75, "hinglish": 0.75, "es": 0.75, "fr": 0.75, "de": 0.75, "pt": 0.75,
                   "it": 0.75, "nl": 0.75}


def detect_language(text: str) -> dict:
    letters = [c for c in text if c.isalpha()]
    if letters:
        for code, name, pattern in _SCRIPTS:
            if len(pattern.findall(text)) / len(letters) > 0.3:
                return {"code": code, "name": name, "model_weight": MODEL_LANGUAGES.get(code, 0.3)}
    words = re.findall(r"[a-zà-ÿ]+", text.lower())
    if not words:
        return {"code": "en", "name": "English", "model_weight": 1.0}
    scores = {lang: sum(w in sw for w in words) for lang, sw in _STOPWORDS.items()}
    best = max(scores, key=scores.get)
    if scores[best] == 0 or scores[best] <= scores["en"]:
        best = "en"
    return {"code": best, "name": LANG_NAMES.get(best, best), "model_weight": MODEL_LANGUAGES.get(best, 0.3)}


# ============================================================== text signals
@dataclass
class Signal:
    id: str
    title: str
    detail: str
    weight: float
    severity: str  # "high" | "medium" | "low" | "good"
    evidence: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _rx(*parts: str) -> re.Pattern:
    return re.compile("|".join(f"(?:{p})" for p in parts), re.IGNORECASE)


# "Hi Mum" scams, in every supported language.
_NEW_NUMBER = (
    r"\b(new|temp(orary)?) (number|num|no\b|phone number)|\bneue (handy|telefon|mobil|whats ?app)?-?\s?nummer\b"
    r"|\bneuen nummer\b|\bnieuwe? (mobiele |telefoon|06[- ]?)?(nummer|nr)\b|\bnuevo (número|numero)\b"
    r"|\b(número|numero) nuevo\b|\bnuovo numero\b|\bnumero nuovo\b|\bnouveau numéro\b|\bnovo número\b"
    r"|\bmudei de número\b|\bnytt nummer\b|नया (नंबर|नम्बर)|\bnaya (number|no)\b|\bnumber (badal|change ho)\w*")
_BROKEN_PHONE = (
    r"\b(smashed|broken?|broke|cracked|lost|damaged|dropped) (my|the) (phone|mobile|cell)\b"
    r"|\b(phone|mobile)('?s| is| has)? (broken|smashed|damaged|dead|not working|lost)\b"
    r"|\b(handy|telefon|smartphone)\b[^.\n]{0,20}\b(kaputt|verloren|defekt|runtergefallen|geklaut)"
    r"|\b(telefoon|gsm|mobiel|toestel)\b[^.\n]{0,20}\b(kapot|stuk|gevallen|kwijt|verloren)|\bleentoestel\b"
    r"|\b(móvil|movil|teléfono|telefono|celular)\b[^.\n]{0,25}\b(roto|rompió|rompio|perdí|perdi|estropead|averiad|dañ)"
    r"|\b(se me (rompió|rompio|cayó|cayo)|perdí|perdi) (el|mi) (móvil|movil|teléfono|telefono|celular)"
    r"|\b(telefono|cellulare)\b[^.\n]{0,20}\b(rotto|perso|caduto|guasto)|\b(rotto|perso) il (telefono|cellulare)\b"
    r"|\b(téléphone|portable)\b[^.\n]{0,20}\b(cassé|perdu|tombé|en panne)"
    r"|\b(celular|telemóvel)\b[^.\n]{0,20}\b(quebrou|estragou|caiu|roubado)"
    r"|(फोन|फ़ोन|मोबाइल)[^।\n]{0,15}(खराब|ख़राब|खो|टूट|गिर|चोरी)|\b(phone|mobile) (kharab|kho|toot|gir|chori)\b")
_PARENT = re.compile(
    r"(?i)\b(mum|mom|mummy|mam|mama|mamma|mami|mamá|maman|mutti|mãe|dad|daddy|pap|papa|papà|papá|papi|babbo|vati|pai"
    r"|grandma|grandpa|nan|oma|opa|abuela|abuelo|nonna|nonno|maa|mammi)\b|मम्मी|माँ|मां|पापा|पिताजी|दादी|नानी")
_CONTACT_OR_PAY = re.compile(
    r"(?i)whats ?app|\bwassap\b|\b(message|text|msg|save|send|pay|transfer|lend)\b[^.\n]{0,25}\b(me|my|this|number|money)\b"
    r"|\b(schreib|schick|speicher|überweis|einspeichern)\w*|\b(stuur|bericht|opslaan|overmaken|app me)\b"
    r"|\b(escríbeme|escribeme|escribe|mándame|mandame|envíame|enviame|manda|guarda|guárdalo|transferir|bizum)\b"
    r"|\b(scrivimi|mandami|salva|salvalo|bonifico|messaggio)\b|\b(écris|envoie|enregistre|virement)\w*"
    r"|\b(manda|salva|me chama|transfere|pix)\b|भेज|मैसेज|सेव कर|\b(bhej|save kar|message kar)\w*")


# id: (title, detail, weight, pattern)
TEXT_RULES: dict[str, tuple[str, str, float, re.Pattern]] = {
    "urgency": (
        "Pressure to act fast",
        "Scammers rush you so you don't stop to think.",
        0.18,
        _rx(r"\burgent(ly)?\b", r"\bimmediate(ly)?\b", r"\bwithin \d+ ?(hours?|hrs?|minutes?|mins?|days?)\b",
            r"\bfinal (notice|warning|reminder)\b", r"\blast (chance|warning|reminder)\b", r"\bact now\b",
            r"\bexpir(es|ing|ed) (today|tonight|soon|in)\b", r"\b(today|tonight) only\b", r"\bdon'?t miss\b",
            r"\basap\b", r"\bbefore it'?s too late\b", r"\btime is running out\b",
            r"\burgente\b", r"\binmediatamente\b", r"\búltima oportunidad\b", r"\bimmédiatement\b",
            r"\bdernière chance\b", r"\bdringend\b", r"\bsofort\b", r"\bletzte chance\b",
            r"\bimediatamente\b", r"\búltima chance\b", r"तुरंत", r"तुरन्त", r"जल्दी", r"(आखिरी|अंतिम) (मौका|अवसर|चेतावनी|सूचना)", r"आज ही", r"आज रात",
            r"\d+ (घंटे|घंटों|मिनट)", r"\bturant\b", r"\bjaldi\b", r"\baaj hi\b", r"\baaj raat\b",
            r"\b\d+ (ghante|minute) (mein|me|ke andar)\b", r"\bspoed\b", r"\bdringend\b", r"\bsubito\b"),
    ),
    "threat": (
        "Threatens to block your account or take action",
        "Real companies rarely threaten you by text or email.",
        0.25,
        _rx(r"\b(account|card|sim|number|service|wallet|profile|id)\b[^.\n]{0,40}\b(suspend|block|lock|deactivat|"
            r"terminat|disabl|clos|restrict|limit|frozen|freez)\w*", r"\b(suspended|blocked|locked|deactivated|"
            r"disconnected|terminated)\b", r"\blegal action\b", r"\barrest(ed)?\b", r"\bpolice\b[^.\n]{0,30}"
            r"\b(case|complaint|warrant)\b", r"\bwarrant\b", r"\bpenalt(y|ies)\b", r"\bunusual (sign[- ]?in|"
            r"activity|login)\b", r"\bsuspicious (activity|login|sign[- ]?in)\b", r"\bcuenta\b[^.\n]{0,30}"
            r"\b(suspendid|bloquead)", r"\bcompte\b[^.\n]{0,30}\b(suspendu|bloqué)", r"\bkonto\b[^.\n]{0,30}"
            r"\bgesperrt", r"\bconta\b[^.\n]{0,30}\b(bloquead|suspens)", r"बंद (हो|कर)", r"ब्लॉक",
            r"निलंबित", r"(बिजली|कनेक्शन|लाइन|सप्लाई)[^।\n]{0,40}(काट|कट)", r"गिरफ्तार|गिरफ़्तार", r"वारंट",
            r"कानूनी कार्र?वाई|क़ानूनी कार्र?वाई", r"(रद्द|निष्क्रिय) (हो|कर)",
            r"\b(band|block|cancel|suspend|deactivate) (ho|kar|hone|kiya)\b", r"\b(bijli|light|connection|line)\b"
            r"[^.\n]{0,40}\b(kat|kaat|cut)\w*"),
    ),
    "account_verify": (
        "Asks you to verify or update your account",
        "A classic phishing move: the link leads to a fake login page.",
        0.3,
        _rx(r"\b(verify|confirm|update|validate|reactivate|unlock|restore|re-?enter)\b[^.\n]{0,25}\b(your )?"
            r"(account|identity|details|information|info|kyc|pan|aadhaa?r|card|billing|payment (details|method|info)|"
            r"profile|login|credentials)\b", r"\bkyc\b[^.\n]{0,30}\b(pending|expir|update|incomplete|block)",
            r"\b(verifique|actualice|confirme) su\b", r"\b(vérifiez|confirmez|mettez à jour) votre\b",
            r"\b(bestätigen|aktualisieren|verifizieren) sie\b", r"\b(verifique|atualize|confirme) (sua|seus)\b",
            r"केवाईसी", r"के\.?वाई\.?सी", r"(अपडेट|सत्यापित|सत्यापन|वेरिफाई|वेरीफाई) (करें|करे|कराएं|करवाएं|करवा|नहीं)",
            r"\bkyc (update|karein|kare|karo)\b", r"\b(update|verify) (karein|kare|karo|karwa\w*|nahi)\b"),
    ),
    "credentials": (
        "Asks for a password, PIN or one-time code",
        "No genuine company will ever ask for these. Anyone who has them can empty your account.",
        0.45,
        _rx(r"\b(send|share|give|tell|reply with|provide|forward|enter|type|read out|confirm)\b[^.\n]{0,40}\b"
            r"(otp|one[- ]time (pass(word|code)?|code|pin)|verification code|security code|pin|password|passcode|"
            r"cvv|cvc|login details|credentials|card number|net ?banking)\b",
            r"\b(otp|code|pin|password) (bata|batao|bataye|bhej|share kar)\w*",
            r"(ओटीपी|ओ\.?टी\.?पी|OTP|पासवर्ड|पिन|कोड|कार्ड नंबर|सीवीवी)(?![^।.\n]{0,40}(न |ना |नहीं|मत ))[^।.\n]{0,25}"
            r"(बता|भेज|शेयर कर|दर्ज कर)", r"\b(otp|code|pin|card number)\b(?![^.\n]{0,40}\b(na|mat|nahi)\b)[^.\n]{0,20}"
            r"\b(bata|batao|bataiye|bhej|bhejo|bhejiye)\w*", r"\b(envíe|comparta|dígame)\b[^.\n]{0,30}"
            r"\b(código|contraseña|clave)\b", r"\b(envoyez|communiquez)\b[^.\n]{0,30}\b(code|mot de passe)\b",
            r"\b(senden|nennen)\b[^.\n]{0,30}\b(code|passwort|tan|pin)\b", r"\b(envie|informe)\b[^.\n]{0,30}"
            r"\b(código|senha)\b"),
    ),
    "personal_info": (
        "Asks for personal or bank details",
        "These details are used for identity theft and fraud.",
        0.35,
        _rx(r"\b(date of birth|mother'?s maiden name|social security|ssn|aadhaa?r( number| card)?|pan (card|number)|"
            r"passport (number|details|copy)|bank (account )?details|account number|routing number|sort code|iban|"
            r"card details|full card|expiry date|national insurance)\b", r"\b(dni|datos bancarios|cpf|"
            r"dados bancários|coordonnées bancaires|bankdaten)\b", r"आधार", r"पैन कार्ड"),
    ),
    "payment": (
        "Asks you to pay a fee or send money",
        "Paying a 'small fee' to receive a prize, parcel or job is a common scam.",
        0.25,
        _rx(r"\b(pay|paying|payment of|send|transfer|deposit)\b[^.\n]{0,30}\b(fee|charge|amount|money|moneyamt|"
            r"customs|duty|tax|deposit|advance|registration)\b", r"\b(small|processing|delivery|customs|"
            r"registration|release|handling|clearance|activation|security) (fee|charge|deposit)\b",
            r"\bunpaid (bill|fee|toll|invoice|balance)\b", r"\bpending payment\b",
            r"\b(send|transfer|pay|lend)\b[^.\n]{0,12}\b(me|us)\b[^.\n]{0,25}(?:[$£€₹]|\brs\.?\s?\d|\d{3,})", r"\btarifa\b", r"\bfrais de\b",
            r"\bgebühr\b", r"\btaxa de\b", r"शुल्क", r"फीस|फ़ीस", r"भुगतान",
            r"(पैसे|पैसा|रुपये|रुपए|राशि)[^।\n]{0,25}(भेज दो|भेज दें|भेजो|भेजें|डाल दो|ट्रांसफर कर|जमा कर)",
            r"\b(paise|paisa|rupaye|rupay|amount)\b[^.\n]{0,25}\b(bhej|daal|transfer|jama kar)\w*", r"\bfee (bhar|jama|pay kar)\w*"),
    ),
    "odd_payment": (
        "Wants payment by gift card, crypto or wire transfer",
        "These payments are almost impossible to trace or refund, which is why scammers ask for them.",
        0.4,
        _rx(r"\bgift ?cards?\b", r"\b(itunes|google play|steam|amazon|apple) (gift )?cards?\b", r"\bbitcoin\b",
            r"\b(btc|usdt|eth|crypto(currency)?)\b", r"\bwestern union\b", r"\bmoneygram\b",
            r"\bwire (transfer|the money)\b", r"\bzelle\b[^.\n]{0,20}\b(send|pay)\b"),
    ),
    "prize": (
        "Says you've won something",
        "You can't win a contest you never entered.",
        0.3,
        _rx(r"\b(you('ve| have)?|u) (won|win|been selected|are selected|are (a|the) winner)\b", r"\bwinner\b",
            r"\bprize\b", r"\blottery\b", r"\bjackpot\b", r"\b(free entry|enter to win|chance to win)\b", r"\bclaim (your|ur|the) (prize|reward|gift|cash|money|"
            r"voucher|bonus)\b", r"\bfree (iphone|gift|voucher|cash|money)\b", r"\bcongratulations?\b[^.\n]{0,60}"
            r"\b(won|win|selected|prize|reward|lucky)\b", r"\blucky (winner|draw|customer)\b",
            r"\bhas ganado\b", r"\bpremio\b", r"\bganador\b", r"\bvous avez gagné\b", r"\bgagnant\b",
            r"\bgewonnen\b", r"\bgewinner\b", r"\bvocê ganhou\b", r"\bprêmio\b", r"इनाम|ईनाम", r"लॉटरी|लाटरी", r"विजेता", r"लकी (ड्रा|ड्रॉ|नंबर|विनर)",
            r"बधाई[^।\n]{0,60}(जीत|चुन|मिल)", r"\bjeet (gaye|gaya|liya|chuke)\b",
            r"\b(aapne|apne) [^.\n]{0,20}jeet", r"\binaam\b"),
    ),
    "too_good": (
        "Promises easy money or guaranteed returns",
        "If it sounds too good to be true, it is.",
        0.35,
        _rx(r"\bearn\b[^.\n]{0,25}\b(per|a|every|each|daily|/)\s?(day|hour|week|task)\b", r"\b(daily|weekly) "
            r"(income|earnings|salary|profit)\b", r"\bguaranteed (returns?|profit|income|income)\b",
            r"\bdouble your (money|investment|bitcoin)\b", r"\b\d+% (daily|weekly|monthly) (returns?|profit)\b",
            r"\brisk[- ]free\b", r"\bwork(ing)? from home\b[^.\n]{0,40}\b(earn|income|salary|moneyamt)\b",
            r"\b(like|rate|review|watch)( \w+)? (videos|products|hotels|posts|ads)\b[^.\n]{0,40}\b(earn|paid|pay|"
            r"commission)\b",
            r"\bpassive income\b", r"\bget rich\b", r"\bghar (baithe|se)\b[^.\n]{0,40}\b(kama|paise|job|kaam)\w*", r"\bghar baithe\b", r"घर बैठे",
            r"(रोज़|रोज|रोजाना|प्रतिदिन|हर दिन|महीने)[^।\n]{0,30}कमा", r"पार्ट ?टाइम (जॉब|काम|नौकरी)",
            r"(बिना|मिनटों? में)[^।\n]{0,30}(लोन|ऋण)", r"(लोन|ऋण)[^।\n]{0,30}(बिना|मिनटों? में|मंजूर|मंज़ूर|स्वीकृत)",
            r"\b(roz|rozana|daily|mahine)\b[^.\n]{0,25}\bkama\w*", r"\bloan\b[^.\n]{0,30}\b(turant|bina|minute)\b", r"\bgana dinero\b",
            r"\bgagnez de l'argent\b", r"\bgeld verdienen\b", r"\bganhe dinheiro\b"),
    ),
    "remote_access": (
        "Asks you to install a remote-control app",
        "Apps like AnyDesk or TeamViewer let a stranger control your phone or computer.",
        0.45,
        _rx(r"\b(anydesk|teamviewer|quick ?support|rustdesk|ultraviewer|supremo|remote (access|desktop|control))\b",
            r"\b(download|install)\b[^.\n]{0,30}\b(app|apk|application)\b[^.\n]{0,30}\b(support|help|verify|"
            r"refund)\b"),
    ),
    "premium_number": (
        "Asks you to call or text a premium-rate number",
        "Calls and texts to these numbers can cost a lot per minute.",
        0.3,
        _rx(r"\b09\d{2}[\s-]?\d{3}[\s-]?\d{3,4}\b", r"\b1[\s-]?900[\s-]?\d{3}[\s-]?\d{4}\b",
            r"\b(text|txt|send|reply)\b[^.\n]{0,15}\b[A-Z]{2,10}\b[^.\n]{0,5}\bto \d{4,6}\b",
            r"\b\d{1,3}p ?(/|per) ?(min|minute|msg|txt)\b", r"\b£\d(\.\d\d)? ?(/|per) ?(min|msg|txt|week)\b"),
    ),
    "new_number": (
        "Claims to be family or a friend on a new number",
        "A common trick: 'Hi Mum, I lost my phone' followed by an urgent money request. Call them on the number "
        "you already have to check.",
        0.3,
        _rx(r"\b(this is|it'?s) my new (number|phone|mobile)\b", r"\b(lost|broke|dropped|damaged) my (phone|mobile)\b",
            r"\bmy new number\b", r"\b(save|delete) (this|my old) number\b",
            r"^\s*(hi|hello|hey)\s+(mum|mom|mummy|dad|papa|mama)\b", _NEW_NUMBER, _BROKEN_PHONE),
    ),
    "secrecy": (
        "Asks you to keep it secret",
        "Scammers isolate their targets so no one can warn them.",
        0.25,
        _rx(r"\b(don'?t|do not|never) (tell|inform|share this with) (anyone|anybody|your family|the bank|dad|mum|"
            r"mom|your (parents|wife|husband|family))\b",
            r"\bkeep (this|it) (confidential|secret|between us)\b", r"\bstrictly confidential\b"),
    ),
    "generic_greeting": (
        "Generic greeting instead of your name",
        "Mass scam messages can't use your real name.",
        0.08,
        _rx(r"\bdear (customer|user|client|member|valued (customer|member)|account ?holder|sir/madam|friend|"
            r"beneficiary|winner)\b", r"\bestimado cliente\b", r"\bcher client\b", r"\bsehr geehrter kunde\b",
            r"\bprezado cliente\b", r"प्रिय ग्राहक"),
    ),
}

# Phrases that make a message more likely to be genuine.
_GENUINE_OTP = re.compile(
    r"\b(do not|don'?t|never) share\b[^.\n]{0,40}\b(otp|code|pin|password)\b"
    r"|(ओटीपी|OTP|कोड|पिन|पासवर्ड)[^\n]{0,60}(साझा|शेयर) (न|ना|नहीं|मत)\b"
    r"|\b(otp|code|pin)\b[^\n]{0,50}\bshare (na|mat|nahi)\b", re.I)
_NEGATION = re.compile(r"\b(do not|don'?t|never|not|won'?t|will never)\b[^.\n]{0,30}$", re.I)


def text_signals(text: str, brands: list[str]) -> list[Signal]:
    signals: list[Signal] = []
    for sid, (title, detail, weight, pattern) in TEXT_RULES.items():
        evidence = []
        for m in pattern.finditer(text):
            # Skip warnings such as "never share your OTP" — they're what genuine services say.
            before = text[max(0, m.start() - 40):m.start()]
            if sid in ("credentials", "personal_info", "remote_access") and _NEGATION.search(before):
                continue
            snippet = m.group(0).strip()
            if snippet and snippet.lower() not in (e.lower() for e in evidence):
                evidence.append(snippet[:60])
            if len(evidence) >= 4:
                break
        if evidence:
            severity = "high" if weight >= 0.35 else "medium" if weight >= 0.2 else "low"
            signals.append(Signal(sid, title, detail, weight, severity, evidence))

    # A parent is addressed + new number or broken phone + "message me" or "send money": the full "Hi Mum" script.
    if any(s.id == "new_number" for s in signals) and re.search(f"{_NEW_NUMBER}|{_BROKEN_PHONE}", text, re.I):
        parent, ask = _PARENT.search(text), _CONTACT_OR_PAY.search(text)
        if parent and ask:
            signals.append(Signal("family_script", "Follows the 'Hi Mum / Hi Dad' scam script",
                                  "A 'child' with a new number who wants you to write or pay. Call the old number "
                                  "before you reply.", 0.35, "high", [parent.group(0), ask.group(0)]))

    letters = [c for c in text if c.isalpha()]
    upper = sum(c.isupper() for c in letters)
    if (len(letters) >= 20 and upper / len(letters) > 0.55) or re.search(r"[!?]{3,}", text):
        signals.append(Signal("shouting", "Lots of capitals or exclamation marks",
                              "Shouty formatting is typical of spam.", 0.08, "low",
                              re.findall(r"\b[A-Z]{4,}\b", text)[:3] or ["!!!"]))

    if brands and any(s.id in ("account_verify", "credentials", "threat", "payment", "prize") for s in signals):
        names = ", ".join(brand_label(b) for b in brands[:3])
        signals.append(Signal("brand_pressure", f"Uses a well-known name ({names}) to make demands",
                              "Scammers borrow trusted brands. Contact the company through its official app "
                              "or website instead.", 0.15, "medium", [brand_label(b) for b in brands[:3]]))

    if _GENUINE_OTP.search(text) and not any(s.id == "credentials" for s in signals):
        signals.append(Signal("genuine_otp", "Warns you never to share your code",
                              "Genuine one-time-code messages say this.", -0.3, "good",
                              [_GENUINE_OTP.search(text).group(0)]))
    return signals


def obfuscation_signal(tricks: list[str], examples: list[str]) -> Signal | None:
    if not tricks:
        return None
    names = {"hidden_characters": "invisible characters", "fancy_letters": "fancy letters",
             "lookalike_letters": "look-alike letters from another alphabet", "spaced_letters": "spaced-out letters",
             "leetspeak": "numbers in place of letters"}
    used = ", ".join(names.get(t, t) for t in tricks)
    return Signal("obfuscation", "Disguises words to sneak past filters",
                  f"Uses {used}. Genuine senders have no reason to do this.", 0.35, "high", examples[:4])


def link_signals(links: list[LinkReport]) -> list[Signal]:
    out = []
    danger = [lk for lk in links if lk.level == "danger"]
    caution = [lk for lk in links if lk.level == "caution"]
    if danger:
        out.append(Signal("dangerous_link", "Contains a dangerous link",
                          danger[0].reasons[0] if danger[0].reasons else "The link looks malicious.",
                          0.55, "high", [lk.display for lk in danger[:3]]))
    elif caution:
        out.append(Signal("risky_link", "Contains a suspicious link",
                          caution[0].reasons[0] if caution[0].reasons else "Be careful with this link.",
                          0.25, "medium", [lk.display for lk in caution[:3]]))
    if links and not danger and not caution and all(lk.official_for for lk in links):
        out.append(Signal("official_links", "Links go to official websites",
                          "Every link points to the real website of the company it names.", -0.4, "good",
                          [lk.domain for lk in links[:3]]))
    return out


# ============================================================== scam type
SCAM_TYPES: dict[str, dict] = {
    "prize": {"label": "Prize or lottery scam", "about": "Claims you've won something, then asks for a fee or "
              "your details to 'release' it.",
              "pattern": _rx(r"\b(won|winner|prize|lottery|jackpot|lucky draw|reward|selected|congratulation)",
                             r"\b(premio|ganado|gagné|gewonnen|ganhou)\b", r"इनाम|लॉटरी|\binaam\b")},
    "delivery": {"label": "Fake delivery or parcel fee", "about": "Pretends a parcel is waiting and asks for a "
                 "small fee or your card details.",
                 "pattern": _rx(r"\b(parcel|package|delivery|shipment|courier|redeliver\w*|tracking|customs "
                                r"(fee|duty)|held at|warehouse)\b", r"\b(dhl|fedex|usps|royal mail|india post|ups|"
                                r"evri|hermes)\b", r"\b(paquete|colis|paket|encomenda)\b")},
    "bank": {"label": "Bank or KYC scam", "about": "Pretends to be your bank and says your account or KYC needs "
             "urgent attention.",
             "pattern": _rx(r"\b(bank|kyc|debit card|credit card|net ?banking|upi|a/c|account holder|aadhaa?r|"
                            r"pan card|atm)\b", r"\b(sbi|hdfc|icici|axis|kotak|chase|barclays|hsbc|wells fargo|"
                            r"citibank|bank of america)\b", r"बैंक|केवाईसी", r"\b(banco|banque|konto)\b")},
    "phishing": {"label": "Account phishing", "about": "Pretends to be a company you use, to steal your login "
                 "on a fake website.",
                 "pattern": _rx(r"\b(sign[- ]?in|log[- ]?in|password|verify|account|apple id|mailbox|storage "
                                r"(full|limit)|email (quota|account)|security alert)\b")},
    "job": {"label": "Fake job or task scam", "about": "Offers easy, well-paid work, then asks you to pay or "
            "'invest' to unlock earnings.",
            "pattern": _rx(r"\b(job|hiring|recruit\w*|vacanc\w*|part[- ]time|work(ing)? from home|daily (salary|"
                           r"income|pay)|hr (team|department)|telegram|whatsapp)\b", r"\b(like|rate|review|watch)"
                           r"( \w+)? (videos|products|hotels|posts|ads)\b", r"\bghar baithe\b|घर बैठे|\bnaukri\b",
                           r"\b(trabajo|emploi|arbeit|emprego)\b")},
    "investment": {"label": "Investment or crypto scam", "about": "Promises big, guaranteed returns. The money "
                   "you send is never seen again.",
                   "pattern": _rx(r"\b(invest\w*|bitcoin|crypto\w*|btc|usdt|forex|trading|stock tips|returns|"
                                  r"profit|wallet|mining)\b")},
    "tech_support": {"label": "Tech-support scam", "about": "Claims your device is infected or hacked and asks "
                     "you to call, pay or install a remote-control app.",
                     "pattern": _rx(r"\b(virus|malware|infected|hacked|compromised|tech(nical)? support|"
                                    r"customer support|helpline|anydesk|teamviewer|refund (department|team))\b")},
    "government": {"label": "Government or tax impersonation", "about": "Pretends to be the tax office, police or "
                   "a government service to scare you into paying.",
                   "pattern": _rx(r"\b(irs|hmrc|tax (refund|rebate|return|office)|income tax|customs|police|"
                                  r"court|warrant|fine|penalt\w+|toll|traffic (fine|challan)|e-?challan|"
                                  r"government|ministry|social security|medicare|electricity board)\b")},
    "billing": {"label": "Fake bill or subscription", "about": "Says a payment failed or a subscription renewed, "
                "so you 'update' your card on a fake page.",
                "pattern": _rx(r"\b(subscription|payment (failed|declined|unsuccessful)|renew\w*|invoice|billing|"
                               r"netflix|spotify|prime|bill (is )?(unpaid|overdue|due)|electricity|power "
                               r"(supply|connection)|disconnect\w*)\b")},
    "gift_card": {"label": "Gift-card or 'boss' scam", "about": "Someone posing as your boss or a friend urgently "
                  "asks you to buy gift cards.",
                  "pattern": _rx(r"\bgift ?cards?\b", r"\b(are you|r u) (available|free|at your desk)\b",
                                 r"\bquick favou?r\b", r"\bscratch (off )?the (back|code)\b")},
    "romance": {"label": "Wrong-number or romance scam", "about": "Starts a friendly chat 'by mistake' and later "
                "steers you towards an investment or money request.",
                "pattern": _rx(r"^\s*(hi|hello|hey)[,!. ]+(is this|are you)\b", r"\bwrong number\b",
                               r"\b(lonely|sweetheart|my dear|beautiful lady|handsome)\b",
                               r"\bnice to (meet|know) you\b")},
    "extortion": {"label": "Blackmail or extortion", "about": "Claims to have embarrassing videos or data and "
                  "demands payment. These threats are almost always bluffs.",
                  "pattern": _rx(r"\b(recorded you|webcam|your (secrets|videos|contacts)|i hacked|i have access "
                                 r"to your|pay .{0,30}(bitcoin|btc).{0,60}(or|otherwise|else))\b")},
    "family": {"label": "Family-emergency ('Hi Mum') scam", "about": "Pretends to be a relative or friend on a "
               "new number and urgently asks for money.",
               "pattern": _rx(r"\bnew (number|phone)\b", r"\blost my phone\b", r"^\s*(hi|hello|hey)\s+(mum|mom|"
                              r"mummy|dad|papa)\b")},
    "marketing": {"label": "Pushy marketing", "about": "Unwanted promotional message. Annoying, but not "
                  "necessarily a scam.",
                  "pattern": _rx(r"\b(unsubscribe|opt[- ]out|reply stop|txt stop|stop to end|offer|discount|"
                                 r"\d+% off|sale|deal|promo|coupon|limited time)\b")},
}
_SIGNAL_TYPE_HINTS = {
    "prize": "prize", "too_good": "investment", "remote_access": "tech_support", "odd_payment": "gift_card",
    "account_verify": "phishing", "credentials": "phishing", "new_number": "family", "family_script": "family",
}


def classify_scam(text: str, signals: list[Signal]) -> dict | None:
    scores: dict[str, float] = {}
    for tid, info in SCAM_TYPES.items():
        hits = len(info["pattern"].findall(text))
        if hits:
            scores[tid] = min(hits, 4)
    for s in signals:
        tid = _SIGNAL_TYPE_HINTS.get(s.id)
        if tid:
            scores[tid] = scores.get(tid, 0) + 1.5
    if any(s.id == "too_good" for s in signals) and "job" in scores:
        scores["job"] += 1.5
    if "bank" in scores and re.search(r"\bkyc\b|केवाईसी", text, re.I):
        scores["bank"] += 2
    if "family" in scores:
        scores["family"] += 2
    if "marketing" in scores and any(s.weight >= 0.3 for s in signals):
        scores["marketing"] *= 0.3  # a scam dressed up as an offer is still a scam
    if not scores:
        return None
    best = max(scores, key=scores.get)
    info = SCAM_TYPES[best]
    return {"id": best, "label": info["label"], "about": info["about"]}


# ============================================================== advice
ADVICE_STEPS: dict[str, list[str]] = {
    "prize": ["Don't pay any 'release' or 'processing' fee – real prizes are free.",
              "Don't share your bank or card details to 'receive' winnings."],
    "delivery": ["Don't pay through the link. Check your parcel on the courier's official app or website.",
                 "Couriers don't ask for card details by text."],
    "bank": ["Don't use any link or number in the message.",
             "Call your bank on the number printed on the back of your card."],
    "phishing": ["Don't log in through the link. Open the app or type the website address yourself.",
                 "If you already entered your password, change it now and turn on two-step verification."],
    "job": ["Real employers never ask you to pay to start a job or to 'unlock' earnings.",
            "Don't move to Telegram or WhatsApp chats with 'recruiters' you don't know."],
    "investment": ["Never send money or crypto to someone promising guaranteed returns.",
                   "Check whether the firm is registered with your country's financial regulator."],
    "tech_support": ["Don't call the number and never install AnyDesk, TeamViewer or similar apps for a stranger.",
                     "Real tech companies don't send unsolicited virus warnings."],
    "government": ["Government offices don't demand payment by text, gift card or crypto.",
                   "Check on the official government website or call their published number."],
    "billing": ["Don't update your card through the link. Sign in to the service's official app to check.",
                "If you're unsure, contact the company using details from its official website."],
    "gift_card": ["Call the person on a number you already know to check it's really them.",
                  "Never buy gift cards to pay someone – no genuine business or boss asks for this."],
    "family": ["Call your family member on the number you already have before sending anything.",
               "Ask a question only the real person would know the answer to."],
    "romance": ["Be wary of strangers who message 'by mistake' and quickly get friendly.",
                "Never send money or invest on the advice of someone you've only met online."],
    "extortion": ["Don't pay and don't reply. These messages are almost always bluffs.",
                  "Change the password mentioned in the message if you still use it."],
    "marketing": ["If you didn't sign up, don't reply. Use the sender's official unsubscribe option."],
    "general": ["Don't click links, open attachments, or call numbers in the message.",
                "Never share passwords, PINs or one-time codes."],
}
REPORT_LINKS = [
    {"region": "India", "how": "Report at cybercrime.gov.in or call 1930. Report fraud SMS/calls on Sanchar Saathi "
                               "(Chakshu).", "url": "https://cybercrime.gov.in"},
    {"region": "USA", "how": "Report at ReportFraud.ftc.gov and forward scam texts to 7726 (SPAM).",
     "url": "https://reportfraud.ftc.gov"},
    {"region": "UK", "how": "Forward scam texts to 7726 and scam emails to report@phishing.gov.uk.",
     "url": "https://www.ncsc.gov.uk/collection/phishing-scams"},
]


def build_advice(level: str, scam_type: dict | None, signals: list[Signal], note: str | None = None) -> dict:
    if level == "safe" and any(s.id == "official_notice" for s in signals):
        return {"summary": "The sender's address and links belong to the real company. Addresses can be forged, "
                           "so to be sure, open the company's app or website yourself and check there.",
                "steps": [], "report": []}
    if any(s.id == "company_promotion" for s in signals):
        return {"summary": "This looks like advertising from a real company, not a scam.",
                "steps": ["Don't want these? Use the Unsubscribe option at the top or bottom of the email.",
                          "To be sure an offer is real, open the company's app or website yourself."], "report": []}
    if level == "safe":
        return {"summary": "This looks like a normal message. Even so, never share passwords, PINs or "
                           "one-time codes.", "steps": [], "report": []}
    tid = scam_type["id"] if scam_type else "general"
    steps = list(ADVICE_STEPS.get(tid, ADVICE_STEPS["general"]))
    if any(s.id in ("dangerous_link", "risky_link") for s in signals):
        steps.insert(0, "Don't open the links in this message.")
    if any(s.id == "risky_attachment" for s in signals):
        steps.insert(0, "Don't open the attachment.")
    if note:  # a known company's address, but not enough to trust the email: say why
        steps.insert(0, note)
        steps.append("If it isn't genuine, block the sender and delete the message.")
    else:
        steps.append("Block the sender and delete the message.")
    if level == "caution":
        summary = "Some things here look suspicious. Double-check with the sender through a channel you trust."
    elif tid == "marketing" and level == "danger":  # the headline says scam, so the advice must not say otherwise
        summary = "This is written like an advert, but it also reads a lot like a scam. Don't click, reply or pay."
    elif tid == "marketing" and scam_type.get("label") == "Promotional email":
        summary = "This looks like unwanted marketing rather than a scam."
    elif tid == "marketing":
        summary = "This looks like pushy marketing. Don't click or pay unless you know the sender."
    else:
        summary = "This has the hallmarks of a scam. Don't reply, click, call or pay."
    report = REPORT_LINKS if level == "danger" or (level == "spam" and tid != "marketing") else []
    # De-duplicate while keeping order.
    seen, uniq = set(), []
    for step in steps:
        if step not in seen:
            seen.add(step)
            uniq.append(step)
    return {"summary": summary, "steps": uniq[:5], "report": report}


def combine_signals(signals: list[Signal]) -> float:
    """1 - Π(1 - w) over the red flags."""
    keep = 1.0
    for s in signals:
        if s.weight > 0:
            keep *= 1 - min(s.weight, 0.95)
    return 1 - keep


def trust_credit(signals: list[Signal]) -> float:
    """How much genuine-looking signs (official links, 'never share your code') lower the risk, 0–0.6."""
    return min(0.6, sum(-s.weight for s in signals if s.weight < 0))
