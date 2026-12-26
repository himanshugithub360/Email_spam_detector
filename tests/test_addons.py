"""Checks for the browser extension, Gmail add-on and Outlook add-in files."""

import json
import xml.dom.minidom
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
EXT = ROOT / "extension"
API_HOST = "https://spamfinder-jeko.onrender.com"


def test_extension_manifest_is_minimal():
    m = json.loads((EXT / "manifest.json").read_text(encoding="utf-8"))
    assert m["manifest_version"] == 3
    assert sorted(m["permissions"]) == ["contextMenus", "storage"]
    assert m["host_permissions"] == [f"{API_HOST}/*"]
    matches = m["content_scripts"][0]["matches"]
    assert all(u.startswith(("https://mail.google.com/", "https://outlook.")) for u in matches)
    for path in m["icons"].values():
        assert (EXT / path).exists()
    for script in m["content_scripts"][0]["js"] + [m["background"]["service_worker"]]:
        assert (EXT / script).exists()


def test_extension_has_no_remote_code():
    for js in EXT.glob("*.js"):
        src = js.read_text(encoding="utf-8")
        assert "eval(" not in src and "new Function" not in src, js.name
    for html in EXT.glob("*.html"):
        assert "http" not in "".join(l for l in html.read_text(encoding="utf-8").splitlines() if "<script" in l), html.name


def test_renderer_copies_match():
    # The Outlook task pane reuses the extension's renderer; keep the two copies identical.
    assert (EXT / "render.js").read_bytes() == (ROOT / "web" / "outlook" / "render.js").read_bytes()


def test_outlook_manifest_points_at_live_task_pane():
    doc = xml.dom.minidom.parse(str(ROOT / "addons" / "outlook" / "manifest.xml"))
    assert doc.getElementsByTagName("Permissions")[0].firstChild.data == "ReadItem"
    urls = [n.getAttribute("DefaultValue") for n in doc.getElementsByTagName("SourceLocation") if n.getAttribute("DefaultValue")]
    urls += [n.getAttribute("DefaultValue") for n in doc.getElementsByTagName("bt:Url")]
    assert urls and all(u == f"{API_HOST}/outlook/taskpane.html" for u in urls)
    for img in doc.getElementsByTagName("bt:Image"):
        url = img.getAttribute("DefaultValue")
        if url:
            assert (ROOT / "web" / url.removeprefix(API_HOST + "/")).exists(), url


def test_gmail_addon_manifest_limits_fetches():
    m = json.loads((ROOT / "addons" / "gmail" / "appsscript.json").read_text(encoding="utf-8"))
    assert m["urlFetchWhitelist"] == [f"{API_HOST}/"]
    assert "https://www.googleapis.com/auth/gmail.addons.current.message.readonly" in m["oauthScopes"]
    assert not any(s.endswith("/gmail.readonly") or s.endswith("mail.google.com/") for s in m["oauthScopes"])


def test_server_serves_add_on_pages():
    import api

    client = TestClient(api.app)
    for path in ("/outlook/taskpane.html", "/outlook/taskpane.js", "/outlook/render.js",
                 "/outlook/icon-80.png", "/app/icon-128.png"):
        assert client.get(path).status_code == 200, path


def _email(files):
    """What extension/render.js buildEmail() produces for a Google Play notice with these attachments."""
    head = ('From: "Google Play" <googleplay-noreply@google.com>\r\nSubject: आपका subscription suspended: payment issue\r\n'
            'MIME-Version: 1.0\r\n')
    html = ('<p>Your subscription was suspended – update your payment method. भुगतान</p>'
            '<a href="https://play.google.com/store/account/subscriptions">Update</a>')
    if not files:
        return head + "Content-Type: text/html; charset=utf-8\r\n\r\n" + html
    parts = "".join('--b1\r\nContent-Type: application/octet-stream\r\nContent-Disposition: attachment; '
                    f'filename="{f}"\r\n\r\n' + "\r\n" for f in files)
    return (head + 'Content-Type: multipart/mixed; boundary="b1"\r\n\r\n--b1\r\nContent-Type: text/html; charset=utf-8'
            "\r\n\r\n" + html + "\r\n" + parts + "--b1--\r\n")


def test_attachment_names_from_the_extension_are_checked():
    import api

    client = TestClient(api.app)
    check = lambda files: client.post("/api/analyze", json={"text": _email(files)}).json()  # noqa: E731
    clean, risky = check([]), check(["invoice.pdf.exe", "बिल.pdf"])
    assert clean["level"] == "safe" and clean["official_notice"]
    assert risky["is_spam"] and "official_notice" not in risky
    assert "risky_attachment" in {s["id"] for s in risky["signals"]}
    assert len(risky["email"]["attachments"]) == 2 and "भुगतान" in risky["text"]


def test_attachments_that_run_code_are_never_safe():
    from analyzer import Analyzer

    def level(name):
        return Analyzer().analyze(
            "From: Sam <sam@example.org>\r\nSubject: Photos\r\nMIME-Version: 1.0\r\nContent-Type: multipart/mixed; "
            'boundary="b"\r\n\r\n--b\r\nContent-Type: text/plain; charset=utf-8\r\n\r\nHi, here are the photos from '
            "Sunday.\r\n--b\r\nContent-Type: application/octet-stream\r\nContent-Disposition: attachment; "
            f'filename="{name}"\r\n\r\n\r\n--b--\r\n')["level"]

    assert level("photos.exe") in ("spam", "danger")
    assert level("photos.html") == "caution"
    assert level("photos.jpg") == "safe"


def test_email_text_keeps_every_script_and_encoding():
    import base64
    import quopri

    from email_tools import parse_email

    want = "आपका खाता – don’t wait, 5 € für dich"
    head = "From: a@example.org\r\nSubject: x\r\nMIME-Version: 1.0\r\nContent-Type: text/plain; charset=utf-8\r\n"
    b64 = base64.b64encode(want.encode()).decode()
    qp = quopri.encodestring(want.encode()).decode()
    assert parse_email(head + "\r\n" + want).body == want
    assert parse_email(head + "Content-Transfer-Encoding: 8bit\r\n\r\n" + want).body == want
    assert parse_email(head + "Content-Transfer-Encoding: base64\r\n\r\n" + b64).body == want
    assert parse_email(head + "Content-Transfer-Encoding: quoted-printable\r\n\r\n" + qp).body == want


def test_extension_and_outlook_pane_know_the_promotion_signal():
    for path in (EXT / "background.js", ROOT / "web" / "outlook" / "taskpane.js", ROOT / "sender_trust.py"):
        assert '"company_promotion"' in path.read_text(encoding="utf-8")
    for path in (EXT / "background.js", ROOT / "web" / "outlook" / "taskpane.js", ROOT / "web" / "app" / "app.js"):
        assert "r.promotion" in path.read_text(encoding="utf-8")
    assert "r.promo" in (EXT / "render.js").read_text(encoding="utf-8")
