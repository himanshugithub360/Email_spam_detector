"""Full scam analysis: ML model + rule-based signals + link and email checks.

    from analyzer import Analyzer
    report = Analyzer().analyze("URGENT: your SBI account is blocked, update KYC at http://sbi-kyc.xyz")
    report["level"]        # "danger"
    report["scam_type"]    # {"id": "bank", "label": "Bank or KYC scam", ...}
    report["signals"]      # why: each red flag, with evidence
    report["links"]        # every link, where it really goes and why it's risky

How the final risk score is built
---------------------------------
* `ml`  – the model's spam probability, weighted by how well the model knows the
          message's language (1.0 for English, less for other languages).
* `rules` – red flags combined as 1 - Π(1 - weight).
* `credit` – genuine-looking signs (links to official sites, "never share your code",
          passed SPF/DKIM/DMARC) lower the result: risk × (1 - credit).
* risk = (1 - (1 - ml) × (1 - rules)) × (1 - credit)

So either strong evidence alone can raise the alarm, and both together raise it further.
"""

from __future__ import annotations

from email_tools import ParsedEmail, looks_like_email, parse_email
from scam_signals import (
    CAREFUL_EXT,
    FREE_MAIL,
    PROGRAM_EXT,
    RISKY_FILE_EXT,
    Signal,
    analyze_url,
    brand_label,
    brands_mentioned,
    build_advice,
    classify_scam,
    combine_signals,
    detect_language,
    find_urls,
    is_official,
    link_signals,
    lookalike_brand,
    obfuscation_signal,
    registrable_domain,
    text_signals,
    trust_credit,
)
from sender_trust import WORDING_ONLY, company_promotion, official_notice, plain_advert
from spam_utils import DEFAULT_THRESHOLD, SpamDetector
from text_normalize import normalize_text

LEVEL_LABELS = {
    "danger": "Likely a scam",
    "spam": "Looks like spam",
    "caution": "Be careful",
    "safe": "Looks safe",
}
_FAIL = {"fail", "softfail", "permerror", "hardfail"}


def risk_level(risk: float, threshold: float) -> str:
    if risk >= max(threshold, 0.75):
        return "danger"
    if risk >= threshold:
        return "spam"
    if risk >= threshold * 0.6:
        return "caution"
    return "safe"


def sender_signals(mail: ParsedEmail, text_brands: list[str]) -> list[Signal]:
    out: list[Signal] = []
    domain = mail.from_domain
    sender = f'"{mail.from_name}" <{mail.from_address}>' if mail.from_name else mail.from_address

    if domain:
        look = lookalike_brand(domain)
        if look:
            out.append(Signal("lookalike_sender", f"Sender's address imitates {brand_label(look)}",
                              f"'{domain}' is made to look like {brand_label(look)}'s real address.", 0.5,
                              "high", [mail.from_address]))
        for brand in brands_mentioned(mail.from_name):
            if not is_official(domain, brand):
                out.append(Signal("spoofed_sender", f"Sender pretends to be {brand_label(brand)}",
                                  f"The name says {brand_label(brand)}, but the email came from '{domain}'.",
                                  0.45, "high", [sender]))
                break
        if domain in FREE_MAIL and text_brands and not any(s.id == "spoofed_sender" for s in out):
            names = ", ".join(brand_label(b) for b in text_brands[:2])
            out.append(Signal("free_mail_company", "A 'company' writing from a free email account",
                              f"The message mentions {names} but was sent from a free {domain} address.", 0.3,
                              "medium", [mail.from_address]))

    reply_domain = mail.reply_to.rsplit("@", 1)[-1] if "@" in mail.reply_to else ""
    if reply_domain and domain and registrable_domain(reply_domain) != registrable_domain(domain):
        out.append(Signal("reply_to_mismatch", "Replies go to a different address",
                          f"The email is from '{domain}', but replies would go to '{reply_domain}'.", 0.25,
                          "medium", [mail.reply_to]))

    failed = [k.upper() for k, v in mail.auth.items() if v in _FAIL]
    if failed:
        out.append(Signal("auth_failed", "Failed email security checks",
                          f"{', '.join(failed)} failed: the sender's address may be forged.", 0.35, "high",
                          [f"{k}={v}" for k, v in mail.auth.items()]))
    elif mail.auth.get("dmarc") == "pass" or (mail.auth.get("spf") == "pass" and mail.auth.get("dkim") == "pass"):
        out.append(Signal("auth_passed", "Passed email security checks",
                          "SPF/DKIM/DMARC show the email really came from the sender's domain (but the domain "
                          "itself can still be a scammer's).", -0.08, "good",
                          [f"{k}={v}" for k, v in mail.auth.items()]))

    risky = [a for a in mail.attachments if a.extension in RISKY_FILE_EXT]
    if risky:
        worst = risky[0]
        archive = worst.extension in ("zip", "rar", "7z")
        out.append(Signal("risky_attachment", "Has a risky attachment",
                          f"'{worst.filename}' is {RISKY_FILE_EXT[worst.extension]}. "
                          + ("Archives are often used to hide malware." if archive
                             else "Opening it could install malware or steal your password."),
                          0.3 if archive else 0.5, "medium" if archive else "high",
                          [a.filename for a in risky[:3]]))
    return out


class Analyzer:
    def __init__(self, detector: SpamDetector | None = None, reputation=None, combiner="auto"):
        self.detector = detector or SpamDetector()
        self.reputation = reputation  # url_reputation.ReputationService, used only when asked
        # Learned score combination (models/combiner.json); None = use the hand-made formula only.
        if combiner == "auto":
            from combiner import Combiner
            combiner = Combiner.load()
        self.combiner = combiner

    # ------------------------------------------------------------------ helpers
    @staticmethod
    def _prepare(text: str) -> tuple[ParsedEmail | None, str]:
        text = "" if text is None else str(text)
        if looks_like_email(text):
            mail = parse_email(text)
            content = "\n\n".join(p for p in (mail.subject, mail.body) if p).strip()
            return mail, content
        return None, text

    def _report(self, mail: ParsedEmail | None, content: str, ml_prob: float, threshold: float,
                compact: bool = False, parts: tuple[float, float | None] | None = None,
                online: bool = False) -> dict:
        norm = normalize_text(content)
        clean = norm.text
        language = detect_language(clean)
        brands = brands_mentioned(clean)

        signals = text_signals(clean, brands)
        obf = obfuscation_signal(norm.tricks, norm.examples)
        if obf:
            signals.append(obf)

        links = [analyze_url(u) for u in find_urls(content)]
        if mail:
            # A URL that is only the visible text of an HTML link isn't where the link goes: drop it,
            # the real destination is analysed below (and compared with that text).
            disguises = {shown.strip().lower() for href, shown in mail.html_links
                         if shown and href and shown.strip().lower() != href.strip().lower()}
            links = [lk for lk in links if lk.url.lower() not in disguises]
            seen = {lk.url.lower() for lk in links}
            for href, shown in mail.html_links:
                if href and href.lower().startswith(("http", "hxxp", "www.")) and href.lower() not in seen:
                    seen.add(href.lower())
                    links.append(analyze_url(href, shown_as=shown))
            signals.extend(sender_signals(mail, brands))
        online_info = None
        if online:
            online_info = self._check_online(links, signals)
        signals.extend(link_signals(links))
        if any(s.id == "known_bad_link" for s in signals):
            # The live-list warning already covers the link; don't repeat it as a second warning.
            signals = [s for s in signals if s.id != "dangerous_link"]

        rules = combine_signals(signals)
        credit = trust_credit(signals)
        ml = ml_prob * language["model_weight"]
        formula = (1 - (1 - ml) * (1 - rules)) * (1 - credit)
        n_flags = sum(1 for s in signals if s.weight > 0)
        risk = formula
        if self.combiner is not None and parts is not None:
            learned = self.combiner.risk(parts[0], parts[1], formula, rules, credit, n_flags,
                                         language["model_weight"], parts[2] if len(parts) > 2 else None)
            if learned is not None:
                risk = learned
        if online_info and online_info.get("listed"):
            risk = max(risk, formula)  # a link on a live phishing list always counts in full
        notice, notice_note = official_notice(mail, clean, links, signals)
        # A company's own advert is spam: not a scam however sure the wording models are, and not a normal message.
        promo = company_promotion(mail, clean, links, signals)
        advert = not promo and not notice and risk >= threshold and plain_advert(mail, clean, signals) \
            and all(lk.level == "safe" for lk in links)
        if advert:
            risk = min(risk, max(threshold, 0.7))
        if promo:
            notice = None
            risk = max(threshold, min(risk, 0.6))
            signals = [s for s in signals if s.weight <= 0 and s.id != "official_links"] + [promo]
            n_flags = 0
        if notice:
            # A company's own notice: alarming words ("suspended", "update your payment") are normal in these.
            risk = min(risk, 0.3 * threshold)
            signals = [s for s in signals if s.id not in WORDING_ONLY and s.id != "official_links"] + [notice]
            n_flags = 0
        if mail:
            files = {a.extension for a in mail.attachments}
            if files & PROGRAM_EXT:
                risk = max(risk, threshold)
            elif files & CAREFUL_EXT:
                risk = max(risk, 0.7 * threshold)
        level = "spam" if promo or advert else risk_level(risk, threshold)
        is_spam = risk >= threshold

        red_flags = [s for s in signals if s.weight > 0]
        scam_type = None
        if level in ("danger", "spam") or (level == "caution" and red_flags):
            scam_type = classify_scam(clean, signals)
        if level in ("danger", "spam") and scam_type is None:
            scam_type = {"id": "general", "label": "General spam", "about": "Unwanted or suspicious message."}

        if advert:
            scam_type = {"id": "marketing", "label": "Promotional email",
                         "about": "Advertising from a sender we don't know. No serious warning signs, but check the seller before you pay."}
            notice_note = None
        if promo:
            scam_type = {"id": "marketing", "label": "Promotional email",
                         "about": "Advertising from a real company. Maybe unwanted, but not a scam."}

        signals.sort(key=lambda s: (s.severity == "good", -s.weight))
        report = {
            "text": content,
            "label": "Spam" if is_spam else "Not Spam",
            "is_spam": is_spam,
            "spam_probability": round(ml_prob, 4),
            "rule_score": round(rules, 4),
            "trust_credit": round(credit, 4),
            "red_flag_count": n_flags,
            "risk_score": round(risk, 4),
            "level": level,
            "level_label": LEVEL_LABELS[level],
            "scam_type": scam_type,
            "language": language,
            "spam_words": self.detector.find_spam_words(content),
        }
        if online_info is not None:
            report["online_check"] = online_info
        if parts is not None and not compact:
            report["model_scores"] = {"classic": round(parts[0], 4),
                                      "transformer": None if parts[1] is None else round(parts[1], 4),
                                      "extra": None if len(parts) < 3 or parts[2] is None else round(parts[2], 4)}
        if notice:
            report["official_notice"] = True
        if promo or advert:
            report["promotion"] = True  # shown in a milder colour than a scam
        if compact:
            report["reasons"] = [s.title for s in signals if s.weight > 0][:3]
            report["links"] = len(links)
            return report
        report.update({
            "signals": [s.to_dict() for s in signals],
            "links": [lk.to_dict() for lk in links],
            "obfuscation": {"tricks": norm.tricks, "examples": norm.examples},
            "clean_text": clean if clean != content else None,
            "email": mail.to_dict() if mail else None,
            "advice": build_advice(level, scam_type, signals, notice_note),
        })
        return report

    def _check_online(self, links: list, signals: list) -> dict:
        """Look the links up in live phishing/malware lists and mark the ones that are listed."""
        status = self.reputation.status() if self.reputation else {"available": False, "providers": []}
        info = {"requested": True, "available": status["available"], "checked": 0, "listed": 0,
                "providers": [p["name"] for p in status["providers"] if p["enabled"]]}
        if not links or not status["available"]:
            return info
        reps = self.reputation.check([lk.url for lk in links])
        listed = []
        for lk in links:
            rep = reps.get(lk.url)
            if rep is None:
                continue
            lk.reputation = rep.to_dict()
            info["checked"] += int(rep.checked)
            if rep.listed:
                listed.append(lk)
                lk.level, lk.score = "danger", max(lk.score, 1.0)
                lk.reasons.insert(0, next(f.detail for f in rep.findings if f.listed))
        info["listed"] = len(listed)
        if listed:
            sources = sorted({f.source for lk in listed for f in reps[lk.url].findings if f.listed})
            signals.append(Signal(
                "known_bad_link", "A link is on a live list of dangerous sites",
                f"{' and '.join(sources)} already know{'s' if len(sources) == 1 else ''} this link as phishing "
                "or malware. Don't open it.", 0.85, "high", [lk.display for lk in listed[:3]]))
        return info

    # ------------------------------------------------------------------ public API
    def analyze(self, text: str, threshold: float = DEFAULT_THRESHOLD, online: bool = False) -> dict:
        mail, content = self._prepare(text)
        p, classic, neural = self.detector.scored([content])[0]
        extra = (self.detector.extra_probabilities([content]) or [None])[0]
        return self._report(mail, content, p, threshold, parts=(classic, neural, extra), online=online)

    def analyze_many(self, texts: list[str], threshold: float = DEFAULT_THRESHOLD, compact: bool = True) -> list[dict]:
        prepared = [self._prepare(t) for t in texts]
        contents = [c for _, c in prepared]
        scored = self.detector.scored(contents) if prepared else []
        extras = self.detector.extra_probabilities(contents) or [None] * len(contents)
        return [self._report(m, c, p, threshold, parts=(classic, neural, extra), compact=compact)
                for (m, c), (p, classic, neural), extra in zip(prepared, scored, extras)]
