// SpamFinder task pane for Outlook (web, new Outlook, desktop, mobile).
// Reads the open email only when "Check this email" is pressed, and sends it to this same server.
(() => {
  const { CSS, LOGO, state, result, buildEmail } = globalThis.SFRender;
  const sheet = document.createElement("style");
  sheet.textContent = CSS;
  document.head.append(sheet);
  document.getElementById("logo").innerHTML = LOGO; // constant markup

  const out = document.getElementById("out");
  const btn = document.getElementById("check");
  const online = document.getElementById("online");
  const KEY = "spamfinder.onlineCheck";
  online.checked = localStorage.getItem(KEY) === "1";
  online.addEventListener("change", () => localStorage.setItem(KEY, online.checked ? "1" : "0"));

  const clean = (s) => String(s || "").replace(/[\r\n]+/g, " ").trim();
  const simplify = (html) => String(html || "")
    .replace(/<(script|style|head)[\s\S]*?<\/\1>/gi, "")
    .replace(/<img[^>]*>/gi, "")
    .replace(/<(?!\/?a[\s>]|br\s*\/?>)[^>]+>/gi, " ")
    .replace(/\s{2,}/g, " ")
    .slice(0, 150000);

  // Outlook "Safe Links" wrap every link; send where it really goes.
  const unwrapSafeLinks = (html) => html.replace(/href="([^"]+)"/gi, (m, href) => {
    try {
      const u = new URL(href.replace(/&amp;/g, "&"));
      if (/safelinks\.protection\.outlook\.com$/i.test(u.hostname) && u.searchParams.get("url")) {
        return `href="${u.searchParams.get("url").replace(/"/g, "%22")}"`;
      }
    } catch { /* keep as is */ }
    return m;
  });

  function bodyHtml(item) {
    return new Promise((resolve, reject) => {
      item.body.getAsync(Office.CoercionType.Html, (r) =>
        r.status === Office.AsyncResultStatus.Succeeded ? resolve(r.value) : reject(r.error));
    });
  }

  async function currentEmail() {
    const item = Office.context.mailbox.item;
    if (!item) return null;
    const from = item.from || item.sender || {};
    const name = clean(from.displayName).replace(/"/g, "");
    const addr = clean(from.emailAddress);
    const headers = [];
    if (addr) headers.push(`From: ${name ? `"${name}" ` : ""}<${addr}>`);
    headers.push(`Subject: ${clean(item.subject) || "(no subject)"}`);
    const files = (item.attachments || []).filter((a) => !a.isInline).map((a) => a.name || "file");
    return buildEmail(headers, simplify(unwrapSafeLinks(await bodyHtml(item))), files);
  }

  // Same fields the browser extension shows.
  function slim(r) {
    return {
      level: r.level, level_label: r.level_label, risk: Math.round((r.risk_score || 0) * 100),
      scam_type: r.scam_type ? { label: r.scam_type.label, about: r.scam_type.about } : null,
      promo: Boolean(r.promotion),
      knownSender: (r.signals || []).some((s) => s.id === "company_promotion"),
      good: (r.signals || []).filter((s) => s.weight < 0).slice(0, 3).map((s) => ({ title: s.title, detail: s.detail })),
      flags: (r.signals || []).filter((s) => s.weight > 0).slice(0, 4).map((s) => ({ title: s.title, detail: s.detail, severity: s.severity })),
      advice: r.advice ? { summary: r.advice.summary, steps: (r.advice.steps || []).slice(0, 4) } : null,
      links: (r.links || []).slice(0, 5).map((l) => ({ display: l.display, level: l.level, listed: Boolean(l.reputation && l.reputation.listed) })),
      online: r.online_check ? { checked: r.online_check.checked, listed: r.online_check.listed } : null,
    };
  }

  async function check() {
    btn.disabled = true;
    out.replaceChildren(state("working", "Checking this email…"));
    const slow = setTimeout(() => out.replaceChildren(
      state("working", "Waking up the checker. The first check after a quiet spell can take up to a minute.")), 6000);
    try {
      const text = await currentEmail();
      if (!text) throw new Error("no item");
      const res = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, threshold: 0.5, online_check: online.checked }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      out.replaceChildren(result(slim(await res.json())));
    } catch (e) {
      out.replaceChildren(state("error", e.message === "no item"
        ? "Open an email first."
        : "Couldn't check this email. The server may be waking up, so try again in a minute."));
    } finally {
      clearTimeout(slow);
      btn.disabled = false;
    }
  }

  btn.addEventListener("click", check);
  Office.onReady(() => {
    btn.disabled = false;
    // New email selected while the pane is pinned: clear the old result.
    if (Office.context.mailbox && Office.context.mailbox.addHandlerAsync) {
      Office.context.mailbox.addHandlerAsync(Office.EventType.ItemChanged, () => out.replaceChildren());
    }
  });
})();
