import { createScene } from "./scene.js";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];

const EXAMPLES = [
  ["Prize scam", "Congratulations! You've been selected to win a FREE iPhone 15. Click the link and claim your prize now before it expires!"],
  ["Fake bank alert", "URGENT: Your bank account has been suspended. Call 0800 123 456 immediately to verify your details."],
  ["Message from a friend", "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place."],
  ["Work email", "Hi team, please find attached the slides for Monday's review meeting. Comments welcome."],
];
const MIN_SCAN_MS = 1100; // let the scan animation play even when the API is instant
const HISTORY_KEY = "spam-finder-history";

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
const escapeHtml = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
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

function highlight(text, words) {
  const safe = escapeHtml(text);
  if (!words.length) return safe;
  // Words are stems (e.g. "claim"), so also match their endings ("claimed", "claiming").
  const re = new RegExp(`\\b(${words.map((w) => escapeRe(escapeHtml(w))).join("|")})[a-z]*`, "gi");
  return safe.replace(re, (m) => `<mark>${m}</mark>`);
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

// ------------------------------------------------------------ check a message
const message = $("#message");
EXAMPLES.forEach(([label, text]) => {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "example";
  b.textContent = label;
  b.addEventListener("click", () => {
    message.value = text;
    message.dispatchEvent(new Event("input"));
    message.focus();
  });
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
$("#clearBtn").addEventListener("click", () => {
  message.value = "";
  message.dispatchEvent(new Event("input"));
  message.focus();
});

function renderResult(r) {
  $("#emptyState").classList.add("hidden");
  const box = $("#result");
  box.classList.add("hidden");
  void box.offsetWidth; // restart entry animation
  box.classList.remove("hidden");

  const verdict = $("#verdict");
  verdict.textContent = r.is_spam ? "Looks like spam" : "Looks safe";
  verdict.className = `verdict-badge ${r.is_spam ? "spam" : "safe"}`;

  const fill = $("#meterFill");
  fill.className = `meter-fill ${r.is_spam ? "" : "safe"}`;
  fill.style.width = "0%";
  requestAnimationFrame(() => (fill.style.width = `${Math.max(2, r.spam_probability * 100)}%`));
  $("#meterMark").style.left = `${thresholdVal() * 100}%`;

  // Count-up animation for the percentage.
  const start = performance.now();
  const step = (now) => {
    const k = Math.min(1, (now - start) / 900);
    $("#gaugePct").textContent = `${Math.round(r.spam_probability * 100 * (1 - (1 - k) ** 3))}%`;
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);

  const advice = $("#verdictSub");
  advice.className = `advice ${r.is_spam ? "spam" : "safe"}`;
  advice.textContent = r.is_spam
    ? "Be careful. Don't click any links, call numbers in the message, or share personal details. It's safest to delete it."
    : "This looks like a normal message. Even so, never share passwords, PINs or one-time codes.";

  $("#spamWords").innerHTML = r.spam_words.length
    ? r.spam_words.map((w, i) => `<span class="chip" style="animation-delay:${i * 50}ms">${escapeHtml(w)}</span>`).join("")
    : `<span class="chip neutral">No warning signs found</span>`;
  $("#highlighted").innerHTML = highlight(r.text, r.spam_words);
}

// History (stored in this browser only).
let history = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
function renderHistory() {
  $("#historyWrap").classList.toggle("hidden", history.length === 0 || activeTab !== "check");
  $("#history").innerHTML = history.map((h, i) => `
    <li data-i="${i}" title="Load this message">
      <span class="dot" style="background:${h.is_spam ? "var(--spam)" : "#34a663"}"></span>
      <span class="txt">${escapeHtml(h.text)}</span>
      <span class="pct">${h.is_spam ? "Spam" : "Safe"} · ${Math.round(h.spam_probability * 100)}%</span>
    </li>`).join("");
}
$("#history").addEventListener("click", (e) => {
  const li = e.target.closest("li");
  if (!li) return;
  message.value = history[+li.dataset.i].text;
  message.dispatchEvent(new Event("input"));
  message.focus();
});
$("#clearHistory").addEventListener("click", () => {
  history = [];
  localStorage.removeItem(HISTORY_KEY);
  renderHistory();
});
renderHistory();

async function scanMessage() {
  const text = message.value.trim();
  if (!text) {
    toast("Paste a message first.");
    message.focus();
    return;
  }
  scene.scan();
  setVisual("scanning", "Checking your message…");
  try {
    const [r] = await Promise.all([api("/api/predict", { text, threshold: thresholdVal() }), sleep(MIN_SCAN_MS)]);
    scene.reveal(r.is_spam);
    setVisual(r.is_spam ? "spam" : "safe", r.is_spam ? "Spam detected" : "Looks safe");
    renderResult(r);
    history = [r, ...history.filter((h) => h.text !== r.text)].slice(0, 6);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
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
    const order = data.results.map((r, i) => i).sort((a, b) => data.results[b].spam_probability - data.results[a].spam_probability);
    const shown = order.slice(0, 500);
    $("#batchRows").innerHTML = shown.map((i) => {
      const r = data.results[i];
      return `<tr>
        <td><span class="tag ${r.is_spam ? "spam" : "safe"}">${r.is_spam ? "Spam" : "Looks safe"}</span></td>
        <td class="num">${Math.round(r.spam_probability * 100)}%</td>
        <td class="msg" title="${escapeHtml(r.text)}">${escapeHtml(r.text)}</td>
      </tr>`;
    }).join("") + (order.length > shown.length
      ? `<tr><td colspan="3" class="muted">…and ${(order.length - shown.length).toLocaleString()} more in the download</td></tr>` : "");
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
  const lines = [[...header, "result", "spam_chance", "warning_signs"].map(q).join(",")];
  batchResults.forEach((r, i) => {
    const base = batchTable ? batchTable.rows[i] : [r.text];
    lines.push([...base, r.is_spam ? "Spam" : "Not spam", `${Math.round(r.spam_probability * 100)}%`, r.spam_words.join(" ")].map(q).join(","));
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
  const m = metrics, b = m.best;
  const [[tn, fp], [fn, tp]] = m.best.confusion_matrix;
  const tested = tn + fp + fn + tp;
  $("#modelView").innerHTML = `
    <h2 class="card-title">How accurate is SpamFinder?</h2>
    <p class="acc-intro">We tested it on ${tested.toLocaleString()} real messages it had never seen before. Here's how it did.</p>
    <div class="stats acc-stats">
      <div class="stat good"><b>${pct(b.accuracy)}</b><span>of messages judged correctly</span></div>
      <div class="stat"><b>${pct(b.precision)}</b><span>of "spam" verdicts were really spam</span></div>
      <div class="stat"><b>${pct(b.recall)}</b><span>of all spam was caught</span></div>
      <div class="stat"><b>${fp.toLocaleString()} of ${(tn + fp).toLocaleString()}</b><span>genuine messages wrongly flagged</span></div>
    </div>
    <p class="acc-note">No checker is perfect. Use SpamFinder as a second opinion, and if a message asks for money, passwords or codes, be careful whatever the result.</p>`;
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
