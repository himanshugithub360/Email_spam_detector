// Gmail + Outlook web: a "Check this email" button. Nothing is read or sent until it's clicked.
(() => {
  if (window.top !== window || document.getElementById("spamfinder-host")) return;
  const { CSS, LOGO, el, state, result, buildEmail } = globalThis.SFRender;
  const isGmail = location.hostname === "mail.google.com";
  const MAX_HTML = 150000;

  // ------------------------------------------------------------------ read the open email
  const visible = (n) => n && n.offsetParent !== null && n.getClientRects().length > 0;
  const lastVisible = (sel) => [...document.querySelectorAll(sel)].filter(visible).pop() || null;

  // Outlook "Safe Links" wrap every link; check where it really goes.
  function realHref(href) {
    try {
      const u = new URL(href, location.href);
      if (/safelinks\.protection\.outlook\.com$/i.test(u.hostname) && u.searchParams.get("url")) {
        return u.searchParams.get("url");
      }
      if (u.hostname === "www.google.com" && u.pathname === "/url" && u.searchParams.get("q")) {
        return u.searchParams.get("q");
      }
      return u.href;
    } catch {
      return "";
    }
  }

  // A copy of the body with only text and links kept (no images, styles or scripts).
  function bodyHtml(body) {
    const parts = [];
    const walk = (node) => {
      for (const child of node.childNodes) {
        if (child.nodeType === Node.TEXT_NODE) {
          parts.push(child.textContent.replace(/[<>&]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;" }[c])));
        } else if (child.nodeType === Node.ELEMENT_NODE) {
          const tag = child.tagName;
          if (["SCRIPT", "STYLE", "IMG", "SVG", "NOSCRIPT"].includes(tag)) continue;
          if (tag === "A" && child.getAttribute("href")) {
            const href = realHref(child.getAttribute("data-saferedirecturl") ? child.href : child.getAttribute("href"));
            parts.push(`<a href="${href.replace(/"/g, "%22")}">`);
            walk(child);
            parts.push("</a>");
          } else {
            walk(child);
            if (["P", "DIV", "BR", "LI", "TR", "TD", "TH", "H1", "H2", "H3"].includes(tag)) parts.push("<br>\n");
          }
        }
        if (parts.length > 20000) return;
      }
    };
    walk(body);
    return parts.join("").slice(0, MAX_HTML);
  }

  function readGmail() {
    const body = lastVisible("div.a3s");
    if (!body) return null;
    const msg = body.closest("div.adn, div.gs") || document;
    const from = msg.querySelector("span.gD[email]") || lastVisible("span.gD[email]");
    const subject = lastVisible("h2.hP");
    return {
      fromName: from ? from.getAttribute("name") || from.textContent : "",
      fromAddr: from ? from.getAttribute("email") : "",
      subject: subject ? subject.textContent : "",
      body,
      files: gmailFiles(body.closest("div.adn") || body.parentElement),
    };
  }

  // Attachment names only. Gmail marks each one as download_url="type:name:address".
  function gmailFiles(msg) {
    const names = [...msg.querySelectorAll("[download_url]")].map((n) => {
      const name = (n.getAttribute("download_url") || "").split(":")[1] || "file";
      try { return decodeURIComponent(name); } catch { return name; }
    });
    return [...new Set(names)];
  }

  function readOutlook() {
    const body = lastVisible('[aria-label="Message body"], [role="document"][aria-label*="Message"], div.allowTextSelection');
    if (!body) return null;
    const pane = body.closest('[role="main"], [data-app-section="ReadingPane"]') || document;
    const subject = pane.querySelector('[role="heading"][aria-level="2"], [role="heading"]');
    let fromName = "", fromAddr = "";
    const sender = [...pane.querySelectorAll("[title*='@'], [aria-label*='@']")].find(visible);
    if (sender) {
      const raw = sender.getAttribute("title") || sender.getAttribute("aria-label") || "";
      const m = raw.match(/[\w.+-]+@[\w-]+(\.[\w-]+)+/);
      fromAddr = m ? m[0] : "";
      fromName = (sender.textContent || "").replace(fromAddr, "").replace(/[<>]/g, "").trim();
    }
    return { fromName, fromAddr, subject: subject ? subject.textContent : "", body };
  }

  // Build a small email (headers + HTML) so SpamFinder can also check the sender and disguised links.
  function currentMessage() {
    const sel = String(window.getSelection() || "").trim();
    if (sel.length > 20) return { text: sel, what: "the text you selected" };
    const mail = isGmail ? readGmail() : readOutlook();
    if (!mail) return null;
    const clean = (s) => String(s || "").replace(/[\r\n]+/g, " ").trim();
    const headers = [];
    if (mail.fromAddr) headers.push(`From: ${clean(mail.fromName) ? `"${clean(mail.fromName).replace(/"/g, "")}" ` : ""}<${clean(mail.fromAddr)}>`);
    headers.push(`Subject: ${clean(mail.subject) || "(no subject)"}`);
    return { text: buildEmail(headers, bodyHtml(mail.body), mail.files), what: "this email" };
  }

  // ------------------------------------------------------------------ UI (closed shadow root)
  const host = document.createElement("div");
  host.id = "spamfinder-host";
  host.style.cssText = "position:fixed;right:20px;bottom:20px;z-index:2147483646;";
  const root = host.attachShadow({ mode: "closed" });
  const style = document.createElement("style");
  style.textContent = CSS + `
    .fab { display:inline-flex; align-items:center; gap:8px; padding:9px 14px 9px 9px; border-radius:999px; cursor:pointer;
      border:1px solid rgba(255,122,46,.45); background:#0b0b0d; color:#ffd2b3; font: 500 13px/1 Inter,"Segoe UI",system-ui,sans-serif;
      box-shadow: 0 10px 30px -10px rgba(255,106,31,.7), 0 2px 8px rgba(0,0,0,.4); transition: transform .2s, box-shadow .3s; }
    .fab:hover { transform: translateY(-1px); box-shadow: 0 14px 40px -10px rgba(255,106,31,.9), 0 2px 8px rgba(0,0,0,.4); }
    .fab .sf-logo { width:22px; height:22px; border-radius:999px; }
    .fab .sf-logo svg { width:12px; height:12px; }
    .wrap { display:flex; flex-direction:column; align-items:flex-end; gap:10px; }
    .panel { width:360px; max-height:min(620px, calc(100vh - 100px)); overflow:auto; padding:16px; border-radius:16px;
      background: radial-gradient(360px 180px at 50% -40px, rgba(255,106,31,.16), transparent 70%), #050506;
      border:1px solid rgba(255,255,255,.12); box-shadow: 0 30px 80px -20px rgba(0,0,0,.8), 0 0 0 1px rgba(0,0,0,.4); }
    .panel[hidden] { display:none; }
    .x { margin-left:auto; appearance:none; border:0; background:none; color:#a1a1aa; font-size:20px; line-height:1; cursor:pointer;
      width:28px; height:28px; border-radius:8px; }
    .x:hover { color:#fff; background: rgba(255,255,255,.06); }
    .body { margin-top:12px; }
    .note { margin-top:12px; }
    .hide { margin-left:6px; appearance:none; border:0; background:none; color:#6b6b75; cursor:pointer; font-size:12px; text-decoration:underline; }
  `;
  const wrap = el("div", "sf wrap");
  const panel = el("section", "panel");
  panel.hidden = true;
  panel.setAttribute("role", "dialog");
  panel.setAttribute("aria-label", "SpamFinder result");
  const head = el("div", "sf-head");
  const logo = el("span", "sf-logo");
  logo.innerHTML = LOGO; // constant markup
  const close = el("button", "x", "×");
  close.type = "button";
  close.setAttribute("aria-label", "Close SpamFinder");
  head.append(logo, el("span", "sf-title", "SpamFinder"), close);
  const body = el("div", "body");
  const note = el("p", "note sf-small sf-muted", "Sent only to SpamFinder to check, and not stored. A second opinion, not a guarantee.");
  const hide = el("button", "hide", "Hide button on this page");
  hide.type = "button";
  note.append(hide);
  panel.append(head, body, note);

  const fab = el("button", "fab");
  fab.type = "button";
  fab.setAttribute("aria-label", "Check this email with SpamFinder");
  const fabLogo = el("span", "sf-logo");
  fabLogo.innerHTML = LOGO;
  fab.append(fabLogo, el("span", "", "Check this email"));
  wrap.append(panel, fab);
  root.append(style, wrap);
  document.documentElement.append(host);

  let busy = false;
  let page = 0; // changes when another email is opened, so an old result is never shown for it
  let lastUrl = location.href;
  setInterval(() => {
    if (location.href === lastUrl) return;
    lastUrl = location.href;
    page += 1;
    busy = false;
    panel.hidden = true;
    body.replaceChildren();
  }, 500);
  async function run() {
    panel.hidden = false;
    if (busy) return;
    const msg = currentMessage();
    if (!msg) {
      body.replaceChildren(state("error", "Open an email first, or select the text you want to check."));
      close.focus();
      return;
    }
    busy = true;
    const mine = page;
    const show = (node) => { if (mine === page) body.replaceChildren(node); };
    body.replaceChildren(state("working", `Checking ${msg.what}…`));
    close.focus();
    const slow = setTimeout(() => show(
      state("working", "Waking up the checker. The first check after a quiet spell can take up to a minute.")), 6000);
    try {
      const res = await chrome.runtime.sendMessage({ type: "analyze", text: msg.text });
      show(res && res.ok ? result(res.result) : state("error", (res && res.error) || "Something went wrong."));
    } catch {
      show(state("error", "SpamFinder was updated. Reload this page and try again."));
    } finally {
      clearTimeout(slow);
      if (mine === page) busy = false;
    }
  }

  fab.addEventListener("click", run);
  close.addEventListener("click", () => { panel.hidden = true; fab.focus(); });
  hide.addEventListener("click", () => host.remove());
  root.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !panel.hidden) { panel.hidden = true; fab.focus(); }
  });
})();
