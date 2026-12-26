// Shared result rendering + styles for the popup and the Gmail/Outlook panel.
// Everything is built with createElement/textContent: text from the server is never parsed as HTML.
(() => {
  const CSS = `
  :host, .sf-root { all: initial; }
  .sf { --bg:#050506; --card:#0b0b0d; --card2:#111114; --line:rgba(255,255,255,.08); --line2:rgba(255,255,255,.14);
    --text:#ededef; --muted:#a1a1aa; --faint:#6b6b75; --orange:#ff6a1f; --peach:#ffd2b3;
    --danger:#ff6159; --caution:#f5b14c; --safe:#3ecf8e;
    font: 14px/1.5 Inter, "Segoe UI", system-ui, -apple-system, sans-serif; color: var(--text);
    -webkit-font-smoothing: antialiased; box-sizing: border-box; }
  .sf *, .sf *::before, .sf *::after { box-sizing: border-box; }
  .sf-head { display:flex; align-items:center; gap:10px; }
  .sf-logo { width:26px; height:26px; border-radius:8px; flex:none; display:grid; place-items:center;
    background: linear-gradient(135deg,#f6a531,#ef6b3a 48%,#c8346b); box-shadow:0 0 16px -4px rgba(255,106,31,.8); }
  .sf-logo svg { width:15px; height:15px; fill:none; stroke:#fff; stroke-width:2; stroke-linecap:round; stroke-linejoin:round; }
  .sf-title { font-weight:600; letter-spacing:-.01em; }
  .sf-muted { color: var(--muted); }
  .sf-small { font-size: 12px; }
  .sf-btn { appearance:none; border:0; cursor:pointer; font: 500 14px/1 inherit; font-family: inherit;
    padding: 12px 16px; border-radius: 10px; background:#f4f4f5; color:#09090b; width:100%;
    box-shadow: 0 0 0 1px rgba(255,255,255,.2), 0 8px 30px -10px rgba(255,255,255,.35); transition: background .3s, color .3s, box-shadow .3s; }
  .sf-btn:hover, .sf-btn:focus-visible { background:#0b0b0d; color:var(--peach);
    box-shadow: 0 0 0 1px rgba(255,122,46,.6), 0 10px 40px -10px rgba(255,106,31,.75); }
  .sf-btn:disabled { opacity:.7; cursor:progress; }
  .sf :focus-visible { outline: 2px solid var(--orange); outline-offset: 2px; }
  .sf-state { display:flex; align-items:center; gap:10px; padding:14px; border-radius:12px; border:1px solid var(--line);
    background: var(--card2); color: var(--muted); }
  .sf-spin { width:16px; height:16px; flex:none; border-radius:50%; border:2px solid rgba(255,122,46,.3); border-top-color:var(--orange);
    animation: sf-spin .8s linear infinite; }
  @keyframes sf-spin { to { transform: rotate(360deg); } }
  .sf-error { border-color: rgba(255,97,89,.35); color:#ffb4ae; background: rgba(255,97,89,.08); }
  .sf-verdict { display:flex; align-items:center; justify-content:space-between; gap:10px; margin-bottom:10px; }
  .sf-pill { display:inline-flex; align-items:center; gap:7px; font-weight:600; padding:6px 12px; border-radius:999px; border:1px solid transparent; }
  .sf-pill::before { content:""; width:7px; height:7px; border-radius:50%; background: currentColor; box-shadow:0 0 8px currentColor; }
  .sf-pill.danger { color:#fff; background: rgba(255,97,89,.85); border-color: var(--danger); }
  .sf-pill.spam { color: var(--danger); background: rgba(255,97,89,.1); border-color: rgba(255,97,89,.3); }
  .sf-pill.caution { color: var(--caution); background: rgba(245,177,76,.1); border-color: rgba(245,177,76,.3); }
  .sf-pill.safe { color: var(--safe); background: rgba(62,207,142,.1); border-color: rgba(62,207,142,.3); }
  .sf-risk b { font: 400 26px/1 Georgia, "Instrument Serif", serif; color: var(--text); }
  .sf-bar { height:6px; border-radius:999px; background:#17171b; border:1px solid var(--line); overflow:hidden; }
  .sf-bar i { display:block; height:100%; border-radius:inherit; background: linear-gradient(90deg,#f6a531,#ef6b3a,#ff6159);
    box-shadow:0 0 12px rgba(255,106,31,.6); transition: width .8s cubic-bezier(.2,.8,.2,1); }
  .sf-bar i.safe { background: var(--safe); } .sf-bar i.caution { background: var(--caution); }
  .sf-box { margin-top:12px; padding:12px; border-radius:12px; border:1px solid var(--line); background: var(--card2); }
  .sf-box b { display:block; font-weight:600; }
  .sf-box p { margin:3px 0 0; color: var(--muted); font-size: 13px; }
  .sf-advice.danger, .sf-advice.spam { border-color: rgba(255,97,89,.3); background: rgba(255,97,89,.07); color:#ffb4ae; }
  .sf-advice.caution { border-color: rgba(245,177,76,.3); background: rgba(245,177,76,.07); color:#f8d39a; }
  .sf-advice.safe { border-color: rgba(62,207,142,.3); background: rgba(62,207,142,.07); color:#9de8c4; }
  .sf-advice ol { margin:6px 0 0; padding-left:18px; color: var(--text); font-size:13px; }
  .sf-h { margin:16px 0 8px; font: 500 10.5px/1 ui-monospace, "JetBrains Mono", Consolas, monospace; letter-spacing:.14em;
    text-transform: uppercase; color: var(--faint); }
  .sf-flags { list-style:none; margin:0; padding:0; display:grid; gap:6px; }
  .sf-flags li { display:flex; gap:10px; padding:10px 12px; border-radius:10px; border:1px solid var(--line); background: var(--card2); }
  .sf-dot { width:8px; height:8px; flex:none; border-radius:50%; margin-top:6px; background: var(--faint); }
  .sf-dot.good { background: var(--safe); box-shadow:0 0 8px var(--safe); }
  .sf-dot.high { background: var(--danger); box-shadow:0 0 8px var(--danger); }
  .sf-dot.medium { background: var(--caution); box-shadow:0 0 8px var(--caution); }
  .sf-flags b { font-weight:500; font-size:13px; } .sf-flags p { margin:2px 0 0; color: var(--muted); font-size:12.5px; }
  .sf-link { display:flex; justify-content:space-between; gap:8px; font: 12px/1.5 ui-monospace, Consolas, monospace;
    color: var(--muted); word-break: break-all; padding:6px 0; border-top:1px solid var(--line); }
  .sf-link:first-child { border-top:0; }
  .sf-tag { flex:none; font-size:10.5px; padding:2px 8px; border-radius:999px; height:fit-content; }
  .sf-tag.danger { color:#fff; background: rgba(255,97,89,.8); } .sf-tag.caution { color: var(--caution); background: rgba(245,177,76,.12); }
  .sf-tag.safe { color: var(--safe); background: rgba(62,207,142,.12); }
  .sf-toggle { display:flex; gap:10px; align-items:flex-start; padding:12px; border-radius:12px; border:1px solid var(--line);
    background: var(--card2); cursor:pointer; }
  .sf-toggle input { position:absolute; opacity:0; pointer-events:none; }
  .sf-switch { flex:none; position:relative; width:34px; height:20px; border-radius:999px; background:#2a2a30; border:1px solid var(--line2); transition: background .25s; }
  .sf-switch::after { content:""; position:absolute; top:2px; left:2px; width:14px; height:14px; border-radius:50%; background:#a1a1aa; transition: transform .25s, background .25s; }
  .sf-toggle input:checked + .sf-switch { background: rgba(255,106,31,.35); border-color: rgba(255,122,46,.7); }
  .sf-toggle input:checked + .sf-switch::after { transform: translateX(14px); background:#fff; }
  .sf-toggle input:focus-visible + .sf-switch { outline:2px solid var(--orange); outline-offset:2px; }
  .sf-toggle b { display:block; font-weight:500; font-size:13px; } .sf-toggle small { display:block; color: var(--muted); font-size:12px; }
  .sf-a { color: var(--peach); text-decoration: underline; text-decoration-color: rgba(255,122,46,.5); text-underline-offset:3px; font-size:13px; }
  @media (prefers-reduced-motion: reduce) { .sf *, .sf *::before, .sf *::after { animation-duration:.01ms !important; transition-duration:.01ms !important; } }
  `;

  const LOGO = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m3.5 7 8.5 6 8.5-6"/></svg>';

  function el(tag, cls, text) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  }

  function state(kind, message) {
    const box = el("div", `sf-state${kind === "error" ? " sf-error" : ""}`);
    box.setAttribute("role", kind === "error" ? "alert" : "status");
    if (kind === "working") box.append(el("span", "sf-spin"));
    box.append(el("span", "", message));
    return box;
  }

  function result(r) {
    const level = ["danger", "spam", "caution", "safe"].includes(r.level) ? r.level : "safe";
    const tone = r.promo && level === "spam" ? "caution" : level; // advertising is unwanted, not dangerous
    const root = el("div");
    const head = el("div", "sf-verdict");
    head.append(el("span", `sf-pill ${tone}`, r.level_label || level));
    const risk = el("span", "sf-risk sf-muted");
    risk.append(el("b", "", `${Math.max(0, Math.min(100, r.risk))}%`), document.createTextNode(" risk"));
    head.append(risk);
    root.append(head);
    const bar = el("div", "sf-bar");
    const fill = el("i", tone === "safe" ? "safe" : tone === "caution" ? "caution" : "");
    fill.style.width = "0%";
    bar.append(fill);
    root.append(bar);
    requestAnimationFrame(() => requestAnimationFrame(() => (fill.style.width = `${Math.max(2, r.risk)}%`)));

    if (r.scam_type && r.scam_type.label) {
      const box = el("div", "sf-box");
      box.append(el("b", "", r.scam_type.label), el("p", "", r.scam_type.about));
      root.append(box);
    }
    if (r.advice && r.advice.summary) {
      const box = el("div", `sf-box sf-advice ${tone}`);
      box.append(el("b", "", r.advice.summary));
      if (r.advice.steps.length) {
        const ol = el("ol");
        r.advice.steps.forEach((s) => ol.append(el("li", "", s)));
        box.append(ol);
      }
      root.append(box);
    }
    const list = (heading, items, dot) => {
      if (!items || !items.length) return;
      root.append(el("p", "sf-h", heading));
      const ul = el("ul", "sf-flags");
      items.forEach((f) => {
        const li = el("li");
        const body = el("div");
        body.append(el("b", "", f.title), el("p", "", f.detail));
        li.append(el("span", `sf-dot ${dot || f.severity}`), body);
        ul.append(li);
      });
      root.append(ul);
    };
    const good = () => list(r.knownSender ? "Why it's not a scam" : "Good signs", r.good, "good");
    if (level === "safe") good();
    list(level === "safe" ? "Worth knowing" : "Why we think so", r.flags);
    if (level !== "safe") good();
    if (r.links.length) {
      root.append(el("p", "sf-h", "Links (made safe to copy)"));
      const box = el("div", "sf-box");
      const LABEL = { danger: "Dangerous", caution: "Suspicious", safe: "Looks OK" };
      r.links.forEach((l) => {
        const row = el("div", "sf-link");
        const lv = ["danger", "caution", "safe"].includes(l.level) ? l.level : "safe";
        row.append(el("span", "", l.display), el("span", `sf-tag ${lv}`, l.listed ? "On phishing list" : LABEL[lv]));
        box.append(row);
      });
      root.append(box);
    }
    if (r.online) {
      root.append(el("p", "sf-muted sf-small", r.online.checked
        ? `Links checked online: ${r.online.listed ? `${r.online.listed} found on a phishing list` : "none on phishing lists"}.`
        : "Online link check was on, but no links could be checked."));
    }
    return root;
  }

  // A small email for the API. Attachments go as names only, never their contents.
  function buildEmail(headers, html, files) {
    const head = [...headers, "MIME-Version: 1.0"];
    const type = "Content-Type: text/html; charset=utf-8";
    if (!files || !files.length) return [...head, type, "", html].join("\r\n");
    const mark = `spamfinder-${Math.random().toString(36).slice(2)}${Date.now().toString(36)}`;
    const parts = files.slice(0, 20).map((name) => {
      const safe = String(name).replace(/[\r\n"\\]+/g, " ").trim().slice(-120) || "file";
      return [`--${mark}`, "Content-Type: application/octet-stream", `Content-Disposition: attachment; filename="${safe}"`, "", ""].join("\r\n");
    });
    return [...head, `Content-Type: multipart/mixed; boundary="${mark}"`, "", `--${mark}`, type, "", html, ...parts, `--${mark}--`, ""].join("\r\n");
  }

  globalThis.SFRender = { buildEmail, CSS, LOGO, el, state, result, SITE: "https://spamfinder-jeko.onrender.com/app/" };
})();
