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
