import { createScene } from "./scene.js";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];

const SAMPLE_EMAIL = `From: "PayPal Security" <service@paypa1-support.com>
Reply-To: help@secure-mail.ru
To: you@example.com
Subject: Your account has been limited
Authentication-Results: mx.example.com; spf=fail smtp.mailfrom=paypa1-support.com; dkim=none; dmarc=fail
MIME-Version: 1.0
Content-Type: text/html; charset=utf-8

<p>Dear Customer,</p><p>We noticed unusual activity on your account. Please verify your account within 24 hours or it will be suspended.</p>
<p><a href="http://185.244.12.7/paypal/login">https://www.paypal.com/myaccount</a></p><p>PayPal Security Team</p>`;

const EXAMPLES = [
  ["Parcel fee", "USPS: Your package is on hold due to an unpaid delivery fee of $1.99. Pay within 24 hours to avoid return: https://usps-redeliver.top/pay"],
  ["Fake bank alert", "URGENT: Your SBI account will be blocked today. Update your KYC immediately at http://sbi-kyc-update.xyz/login"],
  ["Phishing email", SAMPLE_EMAIL],
  ["'Hi Mum' scam", "Hi Mum, I dropped my phone and this is my new number. Can you send me £250 for a bill? I'll pay you back tomorrow. Don't tell dad."],
  ["Disguised prize", "C0ngratulati0ns! U have w0n a FR33 g1ft card. Cl1ck bit.ly/3xK9pQ to cla1m"],
  ["Hinglish job scam", "Ghar baithe ₹5,000 daily kamayein, sirf YouTube videos like karo. Join karo https://t.me/earn_daily_cash"],
  ["Genuine OTP", "Your OTP for login is 482913. It is valid for 10 minutes. Do not share this code with anyone. - HDFC Bank"],
  ["Message from a friend", "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place."],
];
const MIN_SCAN_MS = 1100; // let the scan animation play even when the API is instant
const HISTORY_KEY = "spam-finder-history";
const TESSERACT_URL = "https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js";
const LEVEL_CLASS = { danger: "danger", spam: "spam", caution: "caution", safe: "safe" };

$("#year").textContent = new Date().getFullYear();

// ------------------------------------------------------------ 3D visual (optional if WebGL fails)
let scene = { scan() {}, reveal() {}, reset() {}, nudge() {}, setCoreScreen() {} };
try {
  scene = createScene($("#scene"));
} catch (err) {
  console.warn("3D scene unavailable:", err);
  $(".visual-card").classList.add("hidden");
}
const visualLabel = $("#visualLabel");
function setVisual(state, text) {
  visualLabel.className = `visual-label ${state}`;
  visualLabel.textContent = text;
}

// ------------------------------------------------------------ helpers
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const escapeHtml = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const pct = (p, d = 1) => `${(p * 100).toFixed(d)}%`;

function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(toast.t);
  toast.t = setTimeout(() => el.classList.add("hidden"), 4000);
}

async function api(path, body) {
  const res = await fetch(path, body ? {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  } : undefined);
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail ?? detail; } catch {}
    throw new Error(typeof detail === "string" ? detail : "Something went wrong");
  }
  return res.json();
}

/** Highlight warning words (stems), red-flag phrases and links in the message. */
function highlight(text, words, phrases, links) {
  const terms = [];
  links.forEach((u) => u && terms.push([u, "link"]));
  phrases.forEach((p) => p && p.length >= 3 && terms.push([p, "flag"]));
  if (!terms.length && !words.length) return escapeHtml(text);
  const parts = terms
    .sort((a, b) => b[0].length - a[0].length)
    .map(([t]) => escapeRe(t));
  // Words are stems ("claim"), so also match their endings ("claimed", "claiming").
  const wordPart = words.length ? `\\b(?:${words.map(escapeRe).join("|")})[a-z]*` : null;
  const re = new RegExp([...parts, wordPart].filter(Boolean).join("|"), "gi");
  const kind = new Map(terms.map(([t, k]) => [t.toLowerCase(), k]));
  let out = "", last = 0;
  for (const m of text.matchAll(re)) {
    if (!m[0]) continue;
    out += escapeHtml(text.slice(last, m.index));
    const k = kind.get(m[0].toLowerCase()) || "";
    out += `<mark class="${k}">${escapeHtml(m[0])}</mark>`;
    last = m.index + m[0].length;
  }
  return out + escapeHtml(text.slice(last));
}

// ------------------------------------------------------------ tabs
let activeTab = "check";
const ACTION_LABEL = { check: "Check message", batch: "Check all messages" };

function setTab(tab) {
  activeTab = tab;
  $$(".seg").forEach((b) => {
    const on = b.dataset.tab === tab;
    b.classList.toggle("active", on);
    b.setAttribute("aria-selected", on);
  });
  $$("[data-body]").forEach((el) => el.classList.toggle("hidden", el.dataset.body !== tab));
  $$("[data-view]").forEach((el) => el.classList.toggle("hidden", el.dataset.view !== tab));
  $(".controls").classList.toggle("hidden", tab === "model");
  if (ACTION_LABEL[tab]) $(".btn-label").textContent = ACTION_LABEL[tab];
  renderHistory();
  if (tab === "model") loadMetrics();
}
$$(".seg").forEach((b) => b.addEventListener("click", () => setTab(b.dataset.tab)));

// ------------------------------------------------------------ strictness
const threshold = $("#threshold");
const thresholdVal = () => parseFloat(threshold.value);
function strictLabel(t) {
  if (t <= 0.25) return "Very strict";
  if (t < 0.5) return "Strict";
  if (t === 0.5) return "Balanced";
  if (t <= 0.75) return "Relaxed";
  return "Very relaxed";
}
threshold.addEventListener("input", () => ($("#thresholdVal").textContent = strictLabel(thresholdVal())));

// ------------------------------------------------------------ message input
const message = $("#message");
function setMessage(text) {
  message.value = text;
  message.dispatchEvent(new Event("input"));
  message.focus();
}
EXAMPLES.forEach(([label, text]) => {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "example";
  b.textContent = label;
  b.addEventListener("click", () => setMessage(text));
  $("#examples").appendChild(b);
});

let lastNudge = 0;
message.addEventListener("input", () => {
  const n = message.value.length;
  $("#charCount").textContent = `${n.toLocaleString()} character${n === 1 ? "" : "s"}`;
  const now = performance.now();
  if (now - lastNudge > 90) { scene.nudge(); lastNudge = now; }
});
message.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); runAction(); }
});
$("#clearBtn").addEventListener("click", () => setMessage(""));

// Screenshot -> text, entirely in the browser (Tesseract.js), so the image never leaves the device.
let tesseractLoading = null;
function loadTesseract() {
  if (window.Tesseract) return Promise.resolve(window.Tesseract);
  tesseractLoading ??= new Promise((resolve, reject) => {
    const s = Object.assign(document.createElement("script"), { src: TESSERACT_URL, async: true });
    s.onload = () => resolve(window.Tesseract);
    s.onerror = () => { tesseractLoading = null; reject(new Error("couldn't load the text reader")); };
    document.head.appendChild(s);
  });
  return tesseractLoading;
}

async function readScreenshot(file) {
  if (!file || !file.type.startsWith("image/")) return;
  const status = $("#ocrStatus");
  status.classList.remove("hidden");
  $("#ocrText").textContent = "Loading the text reader…";
  scene.scan();
  setVisual("scanning", "Reading your screenshot…");
  try {
    const T = await loadTesseract();
    const { data } = await T.recognize(file, "eng", {
      logger: (m) => {
        if (m.status === "recognizing text") $("#ocrText").textContent = `Reading screenshot… ${Math.round(m.progress * 100)}%`;
      },
    });
    const text = (data.text || "").replace(/\n{3,}/g, "\n\n").trim();
    if (!text) throw new Error("no text found in the image");
    setMessage(text);
    toast("Text read from your screenshot. Check it looks right, then press Check message.");
  } catch (err) {
    toast(`Sorry, we couldn't read that screenshot: ${err.message}`);
  } finally {
    status.classList.add("hidden");
    scene.reset();
    setVisual("", "Ready to check");
  }
}

async function readEmailFile(file) {
  if (!file) return;
  if (file.size > 2_000_000) { toast("That email is too large (over 2 MB)."); return; }
  setMessage(await file.text());
  toast(`Loaded ${file.name}. Press Check message to inspect the sender, links and attachments.`);
}

$("#ocrBtn").addEventListener("click", () => $("#ocrInput").click());
$("#emlBtn").addEventListener("click", () => $("#emlInput").click());
$("#ocrInput").addEventListener("change", (e) => { readScreenshot(e.target.files[0]); e.target.value = ""; });
$("#emlInput").addEventListener("change", (e) => { readEmailFile(e.target.files[0]); e.target.value = ""; });
message.addEventListener("paste", (e) => {
  const img = [...(e.clipboardData?.files || [])].find((f) => f.type.startsWith("image/"));
  if (img) { e.preventDefault(); readScreenshot(img); }
});
message.addEventListener("dragover", (e) => e.preventDefault());
message.addEventListener("drop", (e) => {
  const f = e.dataTransfer?.files?.[0];
  if (!f) return;
  e.preventDefault();
  if (f.type.startsWith("image/")) readScreenshot(f);
  else readEmailFile(f);
});

// ------------------------------------------------------------ render a report
let lastReport = null;

function renderSignals(signals) {
  const list = $("#signals");
  if (!signals.length) {
    list.innerHTML = `<li><span class="sev good"></span><div><b>No red flags found</b><p>Nothing in the words, links or sender looks like a scam.</p></div></li>`;
    return;
  }
  list.innerHTML = signals.map((s, i) => `
    <li style="animation-delay:${i * 40}ms">
      <span class="sev ${s.severity}" title="${s.severity === "good" ? "Good sign" : `${s.severity} risk`}"></span>
      <div>
        <b>${escapeHtml(s.title)}</b>
        <p>${escapeHtml(s.detail)}</p>
        ${s.evidence?.length ? `<div class="evidence">${s.evidence.map((e) => `<code>${escapeHtml(e)}</code>`).join("")}</div>` : ""}
      </div>
    </li>`).join("");
}

function renderLinks(links) {
  $("#linksWrap").classList.toggle("hidden", !links.length);
  const LABEL = { danger: "Dangerous", caution: "Suspicious", safe: "Looks OK" };
  $("#links").innerHTML = links.map((l) => `
    <li class="${l.level}">
      <div class="top">
        <span class="dom">${escapeHtml(l.domain || l.display)}</span>
        <span class="tag ${l.level}">${LABEL[l.level]}</span>
      </div>
      <span class="url" title="Made safe to copy: dots and http are disguised">${escapeHtml(l.display)}</span>
      ${l.shown_as ? `<span class="url">Shown in the email as: ${escapeHtml(l.shown_as)}</span>` : ""}
      ${l.reasons.length ? `<ul>${l.reasons.map((r) => `<li>${escapeHtml(r)}</li>`).join("")}</ul>`
        : l.official_for ? `<ul><li>Official website</li></ul>` : ""}
      ${repLine(l.reputation)}
    </li>`).join("");
}

// Live link reputation (only present when "Also check links online" was on).
function repLine(rep) {
  if (!rep || !rep.checked) return "";
  const listed = rep.findings.filter((f) => f.listed).map((f) => f.source);
  const all = rep.findings.map((f) => f.source);
  return listed.length
    ? `<span class="rep bad">On a live list of dangerous sites: ${escapeHtml(listed.join(", "))}</span>`
    : `<span class="rep ok">Not on live phishing lists (${escapeHtml(all.join(", "))}). That doesn't prove it's safe.</span>`;
}

const ONLINE_KEY = "spamfinder.onlineCheck";
const onlineBox = $("#onlineCheck");
onlineBox.checked = localStorage.getItem(ONLINE_KEY) === "1";
onlineBox.addEventListener("change", () => {
  try { localStorage.setItem(ONLINE_KEY, onlineBox.checked ? "1" : "0"); } catch {}
});
fetch("/api/reputation").then((r) => r.json()).then((s) => {
  const names = s.providers.filter((p) => p.enabled).map((p) => p.name);
  if (!s.available) {
    onlineBox.checked = false;
    onlineBox.disabled = true;
    $("#onlineNote").textContent = "Not available on this server right now.";
    return;
  }
  const sent = s.providers.filter((p) => p.enabled && p.id !== "openphish").map((p) => p.name);
  const local = s.providers.some((p) => p.enabled && p.id === "openphish");
  $("#onlineNote").textContent = sent.length
    ? `Sends only the links (never your message) to ${sent.join(" and ")}${local ? ", and checks OpenPhish's list" : ""}.`
    : "Checks the links against OpenPhish's live phishing list on our server. Nothing is sent to anyone else.";
}).catch(() => {});

function renderSender(email) {
  $("#senderWrap").classList.toggle("hidden", !email);
  if (!email) return;
  const auth = Object.entries(email.auth || {});
  const authHtml = auth.length
    ? `<span class="auth">${auth.map(([k, v]) => `<span class="${v === "pass" ? "pass" : ["fail", "softfail", "permerror"].includes(v) ? "fail" : ""}">${escapeHtml(k.toUpperCase())}: ${escapeHtml(v)}</span>`).join("")}</span>`
    : `<span class="muted">Not included in this email</span>`;
  const rows = [
    ["From", email.from_name ? `${email.from_name} <${email.from_address}>` : email.from_address],
    email.reply_to && email.reply_to !== email.from_address ? ["Reply-To", email.reply_to] : null,
    ["Subject", email.subject],
    email.attachments?.length ? ["Attachments", email.attachments.map((a) => a.filename).join(", ")] : null,
  ].filter(Boolean);
  $("#sender").innerHTML = rows.map(([k, v]) => `<div class="row2"><span class="k">${k}</span><span class="v">${escapeHtml(v || "—")}</span></div>`).join("")
    + `<div class="row2"><span class="k">Security checks</span><span class="v">${authHtml}</span></div>`;
}

function renderAdvice(r) {
  const a = r.advice;
  const box = $("#verdictSub");
  box.className = `advice ${r.level === "safe" ? "safe" : r.level === "caution" || r.promotion ? "caution" : "spam"}`;
  box.innerHTML = `<p>${escapeHtml(a.summary)}</p>`
    + (a.steps.length ? `<ol>${a.steps.map((s) => `<li>${escapeHtml(s)}</li>`).join("")}</ol>` : "")
    + (a.report.length ? `<details><summary>Where to report it</summary><ul class="report">${a.report.map((x) =>
      `<li><b>${escapeHtml(x.region)}:</b> ${escapeHtml(x.how)} <a href="${escapeHtml(x.url)}" target="_blank" rel="noopener noreferrer">Open</a></li>`).join("")}</ul></details>` : "");
}

function renderResult(r) {
  lastReport = r;
  $("#emptyState").classList.add("hidden");
  const box = $("#result");
  box.classList.add("hidden");
  void box.offsetWidth; // restart entry animation
  box.classList.remove("hidden");

  const verdict = $("#verdict");
  verdict.textContent = r.level_label;
  verdict.className = `verdict-badge ${r.promotion ? "caution" : LEVEL_CLASS[r.level]}`;

  const fill = $("#meterFill");
  fill.className = `meter-fill ${r.level === "safe" ? "safe" : r.level === "caution" || r.promotion ? "caution" : ""}`;
  fill.style.width = "0%";
  requestAnimationFrame(() => (fill.style.width = `${Math.max(2, r.risk_score * 100)}%`));
  $("#meterMark").style.left = `${thresholdVal() * 100}%`;

  const start = performance.now();
  const step = (now) => {
    const k = Math.min(1, (now - start) / 900);
    $("#gaugePct").textContent = `${Math.round(r.risk_score * 100 * (1 - (1 - k) ** 3))}%`;
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);

  const type = $("#scamType");
  type.classList.toggle("hidden", !r.scam_type);
  if (r.scam_type) {
    type.classList.toggle("mild", r.level === "caution" || r.scam_type.id === "marketing");
    $("#scamLabel").textContent = r.scam_type.label;
    $("#scamAbout").textContent = r.scam_type.about;
  }

  renderAdvice(r);
  const lang = r.language;
  const note = $("#langNote");
  note.classList.toggle("hidden", !lang || lang.code === "en");
  if (lang && lang.code !== "en") {
    note.textContent = lang.model_weight >= 0.7
      ? `Language: ${lang.name}. SpamFinder has learned ${lang.name} examples, and its scam-pattern checks understand common ${lang.name} phrases.`
      : `Language: ${lang.name}. The word model mostly knows English, so this result relies more on the link, sender and pattern checks.`;
  }

  renderSignals(r.signals);
  renderLinks(r.links);
  renderSender(r.email);

  const phrases = r.signals.filter((s) => s.weight > 0 && !["dangerous_link", "risky_link", "brand_pressure"].includes(s.id))
    .flatMap((s) => s.evidence.map((e) => (e.includes(" → ") ? e.split(" → ")[0] : e)));
  $("#highlighted").innerHTML = highlight(r.text, r.spam_words, phrases, r.links.map((l) => l.url));

  $("#feedback").innerHTML = `
    <span class="small muted">Was this right?</span>
    <button class="fb" type="button" data-fb="yes" aria-label="Yes, the verdict was right" title="Yes">👍</button>
    <button class="fb" type="button" data-fb="no" aria-label="No, the verdict was wrong" title="No – sends this message to help improve SpamFinder">👎</button>`;
}

// ------------------------------------------------------------ share + feedback
function reportText(r) {
  const lines = [`SpamFinder check: ${r.level_label} (${Math.round(r.risk_score * 100)}% risk)`];
  if (r.scam_type) lines.push(`Type: ${r.scam_type.label}`);
  const flags = r.signals.filter((s) => s.weight > 0).slice(0, 4);
  if (flags.length) lines.push("Red flags:", ...flags.map((s) => `- ${s.title}`));
  const bad = r.links.filter((l) => l.level !== "safe");
  if (bad.length) lines.push("Risky links (don't open):", ...bad.slice(0, 3).map((l) => `- ${l.display}`));
  if (r.advice.steps.length) lines.push("What to do:", ...r.advice.steps.slice(0, 3).map((s) => `- ${s}`));
  lines.push("", `Check a message yourself: ${location.origin}/app/`);
  return lines.join("\n");
}

$("#shareBtn").addEventListener("click", async () => {
  if (!lastReport) return;
  const text = reportText(lastReport);
  try {
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      await navigator.share({ title: "SpamFinder warning", text });
    } else {
      await navigator.clipboard.writeText(text);
      toast("Warning copied. Paste it to friends or family to warn them.");
    }
  } catch (err) {
    if (err.name !== "AbortError") toast("Couldn't share right now.");
  }
});

$("#feedback").addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-fb]");
  if (!btn || !lastReport) return;
  const wasRight = btn.dataset.fb === "yes";
  const flagged = lastReport.level !== "safe";
  const correct = wasRight ? (flagged ? "spam" : "ham") : (flagged ? "ham" : "spam");
  const box = $("#feedback");
  if (wasRight) {
    box.innerHTML = `<span class="thanks">Thanks! Glad it helped.</span>`;
    return;
  }
  try {
    await api("/api/feedback", { text: lastReport.text.slice(0, 20000), predicted_level: lastReport.level, correct_label: correct });
    box.innerHTML = `<span class="thanks">Thanks – we'll use this to improve SpamFinder.</span>`;
  } catch (err) {
    toast(`Couldn't send feedback: ${err.message}`);
  }
});

// ------------------------------------------------------------ history (this browser only)
const LEVEL_DOT = { danger: "var(--spam)", spam: "var(--spam)", caution: "var(--warn)", safe: "var(--safe)" };
let history = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]").filter((h) => h && h.text);
function renderHistory() {
  $("#historyWrap").classList.toggle("hidden", history.length === 0 || activeTab !== "check");
  $("#history").innerHTML = history.map((h, i) => {
    const level = h.level || (h.is_spam ? "spam" : "safe");
    const risk = h.risk_score ?? h.spam_probability ?? 0;
    return `<li data-i="${i}" title="Load this message">
      <span class="dot" style="background:${LEVEL_DOT[level]}"></span>
      <span class="txt">${escapeHtml(h.text)}</span>
      <span class="pct">${escapeHtml(h.level_label || (h.is_spam ? "Spam" : "Safe"))} · ${Math.round(risk * 100)}%</span>
    </li>`;
  }).join("");
}
$("#history").addEventListener("click", (e) => {
  const li = e.target.closest("li");
  if (li) setMessage(history[+li.dataset.i].full || history[+li.dataset.i].text);
});
$("#clearHistory").addEventListener("click", () => {
  history = [];
  localStorage.removeItem(HISTORY_KEY);
  renderHistory();
});
renderHistory();

async function scanMessage() {
  const raw = message.value.trim();
  if (!raw) {
    toast("Paste a message first.");
    message.focus();
    return;
  }
  scene.scan();
  setVisual("scanning", "Checking words, links and sender…");
  try {
    const body = { text: raw, threshold: thresholdVal(), online_check: onlineBox.checked && !onlineBox.disabled };
    const [r] = await Promise.all([api("/api/analyze", body), sleep(MIN_SCAN_MS)]);
    const flagged = r.level !== "safe";
    scene.reveal(r.is_spam);
    setVisual(r.is_spam ? "spam" : flagged ? "scanning" : "safe", r.level_label);
    renderResult(r);
    const entry = { text: r.text.slice(0, 300), full: raw.slice(0, 20000), level: r.level, level_label: r.level_label, risk_score: r.risk_score, is_spam: r.is_spam };
    history = [entry, ...history.filter((h) => (h.full || h.text) !== entry.full)].slice(0, 6);
    try { localStorage.setItem(HISTORY_KEY, JSON.stringify(history)); } catch {}
    renderHistory();
  } catch (err) {
    scene.reset();
    setVisual("", "Ready to check");
    toast(`Sorry, we couldn't check that message: ${err.message}`);
  }
}

// ------------------------------------------------------------ batch
let batchTexts = [];
let batchTable = null; // { header: [...], rows: [[...]] } for CSV
let batchResults = null;

function parseCSV(text) {
  const rows = [];
  let row = [], field = "", inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (inQuotes) {
      if (c === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (c === '"') inQuotes = false;
      else field += c;
    } else if (c === '"') inQuotes = true;
    else if (c === ",") { row.push(field); field = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && text[i + 1] === "\n") i++;
      row.push(field); field = "";
      if (row.some((f) => f !== "")) rows.push(row);
      row = [];
    } else field += c;
  }
  row.push(field);
  if (row.some((f) => f !== "")) rows.push(row);
  return rows;
}

function pickTextColumn(header, rows) {
  // Choose the column with the longest average text.
  let best = 0, bestLen = -1;
  header.forEach((_, ci) => {
    const total = rows.slice(0, 50).reduce((s, r) => s + (r[ci] || "").length, 0);
    if (total > bestLen) { bestLen = total; best = ci; }
  });
  return best;
}

function updateBatchTexts() {
  if (batchTable) {
    const ci = +$("#columnSelect").value;
    batchTexts = batchTable.rows.map((r) => r[ci] ?? "");
  }
  $("#batchInfo").textContent = `${batchTexts.length.toLocaleString()} message${batchTexts.length === 1 ? "" : "s"} ready to check.`;
}

async function loadFile(file) {
  if (!file) return;
  const raw = await file.text();
  $("#dropText").innerHTML = `<b>${escapeHtml(file.name)}</b> · choose a different file`;
  batchResults = null;
  if (file.name.toLowerCase().endsWith(".csv")) {
    const rows = parseCSV(raw);
    if (rows.length < 2) { toast("That file doesn't seem to have any messages."); return; }
    const [header, ...data] = rows;
    batchTable = { header, rows: data };
    const sel = $("#columnSelect");
    sel.innerHTML = header.map((h, i) => `<option value="${i}">${escapeHtml(h || `Column ${i + 1}`)}</option>`).join("");
    sel.value = pickTextColumn(header, data);
    $("#columnWrap").classList.remove("hidden");
  } else {
    batchTable = null;
    batchTexts = raw.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    $("#columnWrap").classList.add("hidden");
  }
  updateBatchTexts();
}

$("#fileInput").addEventListener("change", (e) => loadFile(e.target.files[0]));
$("#columnSelect").addEventListener("change", updateBatchTexts);
const drop = $("#drop");
["dragenter", "dragover"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add("over"); }));
["dragleave", "drop"].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove("over"); }));
drop.addEventListener("drop", (e) => loadFile(e.dataTransfer.files[0]));

const SHORT_LEVEL = { danger: "Scam", spam: "Spam", caution: "Careful", safe: "Looks safe" };

async function scanBatch() {
  if (!batchTexts.length) {
    toast("Choose a file with your messages first.");
    return;
  }
  scene.scan();
  setVisual("scanning", `Checking ${batchTexts.length.toLocaleString()} messages…`);
  try {
    const [data] = await Promise.all([api("/api/batch", { texts: batchTexts, threshold: thresholdVal() }), sleep(MIN_SCAN_MS)]);
    batchResults = data.results;
    scene.reveal(data.spam > 0);
    setVisual(data.spam > 0 ? "spam" : "safe", data.spam > 0 ? `${data.spam.toLocaleString()} spam found` : "No spam found");
    $("#batchEmpty").classList.add("hidden");
    $("#batchResult").classList.remove("hidden");
    $("#bCount").textContent = data.count.toLocaleString();
    $("#bSpam").textContent = data.spam.toLocaleString();
    $("#bRate").textContent = data.count ? pct(data.spam / data.count, 0) : "0%";
    // Show the most suspicious messages first.
    const order = data.results.map((r, i) => i).sort((a, b) => data.results[b].risk_score - data.results[a].risk_score);
    const shown = order.slice(0, 500);
    $("#batchRows").innerHTML = shown.map((i) => {
      const r = data.results[i];
      const tag = r.level === "safe" ? "safe" : r.level === "caution" ? "caution" : "spam";
      return `<tr>
        <td><span class="tag ${tag}">${SHORT_LEVEL[r.level]}</span></td>
        <td class="num">${Math.round(r.risk_score * 100)}%</td>
        <td class="type">${escapeHtml(r.scam_type?.label || "—")}</td>
        <td class="msg" title="${escapeHtml([r.text, ...r.reasons].join("\n"))}">${escapeHtml(r.text)}</td>
      </tr>`;
    }).join("") + (order.length > shown.length
      ? `<tr><td colspan="4" class="muted">…and ${(order.length - shown.length).toLocaleString()} more in the download</td></tr>` : "");
  } catch (err) {
    scene.reset();
    setVisual("", "Ready to check");
    toast(`Sorry, we couldn't check that list: ${err.message}`);
  }
}

$("#downloadBtn").addEventListener("click", () => {
  if (!batchResults) return;
  const q = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const header = batchTable ? batchTable.header : ["message"];
  const lines = [[...header, "result", "risk", "scam_type", "red_flags", "warning_words"].map(q).join(",")];
  batchResults.forEach((r, i) => {
    const base = batchTable ? batchTable.rows[i] : [r.text];
    lines.push([...base, r.level_label, `${Math.round(r.risk_score * 100)}%`, r.scam_type?.label || "",
      r.reasons.join("; "), r.spam_words.join(" ")].map(q).join(","));
  });
  const blob = new Blob([lines.join("\n")], { type: "text/csv" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "spamfinder_results.csv" });
  a.click();
  URL.revokeObjectURL(a.href);
});

// ------------------------------------------------------------ accuracy (plain language)
let metrics = null;
async function loadMetrics() {
  if (metrics) return renderMetrics();
  try {
    metrics = await api("/api/metrics");
    $("#status").className = "status ok";
    $("#statusText").textContent = "Ready";
    renderMetrics();
  } catch {
    $("#status").className = "status err";
    $("#statusText").textContent = "Offline";
    $("#modelView").innerHTML = `<p class="muted">Accuracy details aren't available right now.</p>`;
  }
}

function renderMetrics() {
  if (!metrics) return;
  const m = metrics;
  const sys = m.system || m.best;
  const [[tn, fp], [fn, tp]] = sys.confusion_matrix;
  const tested = tn + fp + fn + tp;
  const row = (label, r, hl) => r ? `<tr class="${hl ? "hl" : ""}"><td>${label}</td><td class="num">${pct(r.accuracy)}</td><td class="num">${pct(r.f1)}</td></tr>` : "";
  $("#modelView").innerHTML = `
    <h2 class="card-title">How accurate is SpamFinder?</h2>
    <p class="acc-intro">We tested it on ${tested.toLocaleString()} messages it had never seen before. Here's how it did.</p>
    <div class="stats acc-stats">
      <div class="stat good"><b>${pct(sys.accuracy)}</b><span>of messages judged correctly</span></div>
      <div class="stat"><b>${pct(sys.precision)}</b><span>of "spam" verdicts were really spam</span></div>
      <div class="stat"><b>${pct(sys.recall)}</b><span>of all spam was caught</span></div>
      <div class="stat"><b>${fp.toLocaleString()} of ${(tn + fp).toLocaleString()}</b><span>genuine messages wrongly flagged</span></div>
    </div>
    ${sys.sms && sys.modern ? `
    <h3 class="acc-section">By type of message</h3>
    <div class="acc-compare"><table>
      <thead><tr><th>Messages</th><th>Correct</th><th>F1 score</th></tr></thead>
      <tbody>
        ${row(`Classic text messages (${m.datasets?.sms?.test?.toLocaleString() ?? ""})`, sys.sms)}
        ${row(`Modern &amp; multilingual scams (${m.datasets?.modern?.test?.toLocaleString() ?? ""})`, sys.modern, true)}
      </tbody>
    </table></div>` : ""}
    ${m.real_world ? `
    <h3 class="acc-section">On messages from real people</h3>
    <div class="stats acc-stats">
      <div class="stat good"><b>${pct(m.real_world.scams_caught)}</b><span>of ${m.real_world.scam_reports.toLocaleString()} scam texts reported by real users were caught</span></div>
      <div class="stat"><b>${m.real_world.false_alarms} of ${m.real_world.genuine_texts.toLocaleString()}</b><span>real genuine texts wrongly flagged</span></div>
    </div>
    <p class="acc-note">"Wrong number" openers such as "Hi, is this Anna?" are the hardest: most are not caught, because the first message looks just like a genuine one.</p>` : ""}
    <p class="acc-note">No checker is perfect. Use SpamFinder as a second opinion, and if a message asks for money, passwords or codes, be careful whatever the result. Spotted a mistake? Use 👎 on a result to help us improve.</p>`;
}

// ------------------------------------------------------------ main action button
const actionBtn = $("#actionBtn");
async function runAction() {
  if (actionBtn.disabled || activeTab === "model") return;
  actionBtn.disabled = true;
  actionBtn.classList.add("loading");
  try {
    if (activeTab === "check") await scanMessage();
    else await scanBatch();
  } finally {
    actionBtn.disabled = false;
    actionBtn.classList.remove("loading");
  }
}
actionBtn.addEventListener("click", runAction);

loadMetrics();

// Orange glow that follows the cursor on buttons (same as the landing page).
document.addEventListener("pointermove", (e) => {
  const el = e.target.closest?.(".btn, .example, .tool, .seg, .fb");
  if (!el) return;
  const b = el.getBoundingClientRect();
  el.style.setProperty("--bx", `${e.clientX - b.left}px`);
  el.style.setProperty("--by", `${e.clientY - b.top}px`);
}, { passive: true });
