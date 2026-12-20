import { createScene } from "./scene.js";

const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => [...document.querySelectorAll(sel)];

const EXAMPLES = [
  ["🎁 Prize scam", "Congratulations! You've been selected to win a FREE iPhone 15. Click the link and claim your prize now before it expires!"],
  ["🏦 Account alert", "URGENT: Your bank account has been suspended. Call 0800 123 456 immediately to verify your details."],
  ["👋 Friendly", "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place."],
  ["💼 Work", "Hi team, please find attached the slides for Monday's review meeting. Comments welcome."],
];
const MIN_SCAN_MS = 1200; // let the scan animation play even when the API is instant
const HISTORY_KEY = "spam-finder-history";

// ------------------------------------------------------------ 3D scene (optional if WebGL fails)
let scene = { scan() {}, reveal() {}, reset() {}, nudge() {}, setCoreScreen() {} };
try {
  scene = createScene($("#scene"));
} catch (err) {
  console.warn("3D scene unavailable:", err);
  document.body.style.background = "radial-gradient(circle at 50% 40%, #1b1850, #05060f 60%)";
}

// ------------------------------------------------------------ helpers
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const escapeHtml = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const pct = (p) => `${(p * 100).toFixed(1)}%`;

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
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return res.json();
}

function highlight(text, words) {
  const safe = escapeHtml(text);
  if (!words.length) return safe;
  const re = new RegExp(`\\b(${words.map((w) => escapeRe(escapeHtml(w))).join("|")})\\b`, "gi");
  return safe.replace(re, "<mark>$1</mark>");
}

// ------------------------------------------------------------ tabs
let activeTab = "check";
const ACTION_LABEL = { check: "Scan message", batch: "Scan all", model: "Refresh metrics" };

function setTab(tab) {
  activeTab = tab;
  $$(".tab").forEach((b) => {
    const on = b.dataset.tab === tab;
    b.classList.toggle("active", on);
    b.setAttribute("aria-selected", on);
  });
  $$("[data-body]").forEach((el) => el.classList.toggle("hidden", el.dataset.body !== tab));
  $$("[data-view]").forEach((el) => el.classList.toggle("hidden", el.dataset.view !== tab));
  $(".btn-label").textContent = ACTION_LABEL[tab];
  $(".controls").querySelectorAll("label, input, .row").forEach((el) => el.classList.toggle("hidden", tab === "model"));
  if (tab === "model") loadMetrics();
}
$$(".tab").forEach((b) => b.addEventListener("click", () => setTab(b.dataset.tab)));

// ------------------------------------------------------------ threshold
const threshold = $("#threshold");
const thresholdVal = () => parseFloat(threshold.value);
threshold.addEventListener("input", () => ($("#thresholdVal").textContent = thresholdVal().toFixed(2)));

// ------------------------------------------------------------ check a message
const message = $("#message");
const examplesEl = $("#examples");
EXAMPLES.forEach(([label, text]) => {
  const b = document.createElement("button");
  b.className = "example";
  b.textContent = label;
  b.addEventListener("click", () => {
    message.value = text;
    message.dispatchEvent(new Event("input"));
    message.focus();
  });
  examplesEl.appendChild(b);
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

function renderResult(r) {
  $("#emptyState").classList.add("hidden");
  const box = $("#result");
  box.classList.add("hidden");
  void box.offsetWidth; // restart entry animation
  box.classList.remove("hidden");

  const color = r.is_spam ? "var(--spam)" : "var(--safe)";
  const arc = $("#gaugeArc");
  arc.style.stroke = color;
  arc.style.color = color;
  arc.style.strokeDashoffset = 326.7;
  requestAnimationFrame(() => (arc.style.strokeDashoffset = 326.7 * (1 - r.spam_probability)));

  // Count-up animation for the percentage.
  const start = performance.now();
  const step = (now) => {
    const k = Math.min(1, (now - start) / 1000);
    $("#gaugePct").textContent = `${Math.round(r.spam_probability * 100 * (1 - (1 - k) ** 3))}%`;
    if (k < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);

  const verdict = $("#verdict");
  verdict.textContent = r.is_spam ? "🚫 Spam" : "✅ Not spam";
  verdict.className = `verdict ${r.is_spam ? "spam" : "safe"}`;
  $("#verdictSub").textContent = r.is_spam
    ? `Spam probability ${pct(r.spam_probability)} is at or above your ${thresholdVal().toFixed(2)} threshold.`
    : `Spam probability ${pct(r.spam_probability)} is below your ${thresholdVal().toFixed(2)} threshold.`;

  const chips = $("#spamWords");
  chips.innerHTML = r.spam_words.length
    ? r.spam_words.map((w, i) => `<span class="chip" style="animation-delay:${i * 60}ms">${escapeHtml(w)}</span>`).join("")
    : `<span class="chip neutral">none found</span>`;
  $("#highlighted").innerHTML = highlight(r.text, r.spam_words);
}

// History (stored in this browser only).
let history = JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
function renderHistory() {
  $("#historyWrap").classList.toggle("hidden", history.length === 0);
  $("#history").innerHTML = history.map((h, i) => `
    <li data-i="${i}" title="Load this message">
      <span class="dot" style="background:${h.is_spam ? "var(--spam)" : "var(--safe)"}"></span>
      <span class="txt">${escapeHtml(h.text)}</span>
      <span class="mono small">${Math.round(h.spam_probability * 100)}%</span>
    </li>`).join("");
}
$("#history").addEventListener("click", (e) => {
  const li = e.target.closest("li");
  if (!li) return;
  message.value = history[+li.dataset.i].text;
  message.dispatchEvent(new Event("input"));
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
    toast("Type or paste a message first.");
    message.focus();
    return;
  }
  const rect = message.getBoundingClientRect();
  scene.scan({ x: rect.left + rect.width / 2, y: rect.top + rect.height / 2 });
  try {
    const [r] = await Promise.all([api("/api/predict", { text, threshold: thresholdVal() }), sleep(MIN_SCAN_MS)]);
    scene.reveal(r.is_spam);
    renderResult(r);
    history = [r, ...history.filter((h) => h.text !== r.text)].slice(0, 8);
    localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
    renderHistory();
  } catch (err) {
    scene.reset();
    toast(`Scan failed: ${err.message}`);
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
    const avg = rows.slice(0, 50).reduce((s, r) => s + (r[ci] || "").length, 0);
    if (avg > bestLen) { bestLen = avg; best = ci; }
  });
  return best;
}

function updateBatchTexts() {
  if (batchTable) {
    const ci = +$("#columnSelect").value;
    batchTexts = batchTable.rows.map((r) => r[ci] ?? "");
  }
  $("#batchInfo").textContent = `${batchTexts.length.toLocaleString()} messages ready.`;
}

async function loadFile(file) {
  if (!file) return;
  const raw = await file.text();
  $("#dropText").innerHTML = `<b>${escapeHtml(file.name)}</b> · click to change`;
  batchResults = null;
  if (file.name.toLowerCase().endsWith(".csv")) {
    const rows = parseCSV(raw);
    if (rows.length < 2) { toast("That CSV has no data rows."); return; }
    const [header, ...data] = rows;
    batchTable = { header, rows: data };
    const sel = $("#columnSelect");
    sel.innerHTML = header.map((h, i) => `<option value="${i}">${escapeHtml(h || `column ${i + 1}`)}</option>`).join("");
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
    toast("Upload a CSV or TXT file first.");
    return;
  }
  scene.scan();
  try {
    const [data] = await Promise.all([api("/api/batch", { texts: batchTexts, threshold: thresholdVal() }), sleep(MIN_SCAN_MS)]);
    batchResults = data.results;
    scene.reveal(data.spam > 0);
    $("#batchEmpty").classList.add("hidden");
    $("#batchResult").classList.remove("hidden");
    $("#bCount").textContent = data.count.toLocaleString();
    $("#bSpam").textContent = data.spam.toLocaleString();
    $("#bRate").textContent = data.count ? pct(data.spam / data.count) : "0%";
    const shown = data.results.slice(0, 500);
    $("#batchRows").innerHTML = shown.map((r) => `
      <tr>
        <td><span class="tag ${r.is_spam ? "spam" : "safe"}">${r.is_spam ? "SPAM" : "SAFE"}</span></td>
        <td class="mono">${Math.round(r.spam_probability * 100)}%</td>
        <td class="msg" title="${escapeHtml(r.text)}">${escapeHtml(r.text)}</td>
      </tr>`).join("") + (data.results.length > shown.length
        ? `<tr><td colspan="3" class="muted">…and ${data.results.length - shown.length} more in the download</td></tr>` : "");
  } catch (err) {
    scene.reset();
    toast(`Batch scan failed: ${err.message}`);
  }
}

$("#downloadBtn").addEventListener("click", () => {
  if (!batchResults) return;
  const q = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const header = batchTable ? batchTable.header : ["message"];
  const lines = [[...header, "prediction", "spam_probability", "spam_words"].map(q).join(",")];
  batchResults.forEach((r, i) => {
    const base = batchTable ? batchTable.rows[i] : [r.text];
    lines.push([...base, r.label, r.spam_probability, r.spam_words.join(" ")].map(q).join(","));
  });
  const blob = new Blob([lines.join("\n")], { type: "text/csv" });
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "spam_predictions.csv" });
  a.click();
  URL.revokeObjectURL(a.href);
});

// ------------------------------------------------------------ model metrics
let metrics = null;
async function loadMetrics(force = false) {
  if (metrics && !force) return renderMetrics();
  try {
    metrics = await api("/api/metrics");
    $("#modelPill").textContent = `${metrics.best_model} · F1 ${pct(metrics.best.f1)}`;
    renderMetrics();
  } catch (err) {
    $("#modelPill").textContent = "model metrics unavailable";
    $("#modelView").innerHTML = `<p class="muted">${escapeHtml(err.message)}</p>`;
  }
}

function renderMetrics() {
  if (!metrics) return;
  const m = metrics, b = m.best;
  const models = Object.entries(m.models).sort((x, y) => y[1].f1 - x[1].f1);
  const [[tn, fp], [fn, tp]] = m.models[m.best_model].confusion_matrix;
  $("#modelView").innerHTML = `
    <h3 style="margin-top:0">Active model</h3>
    <div class="verdict" style="font-size:1.6rem">${escapeHtml(m.best_model)}</div>
    <p class="muted small">Trained on ${m.n_messages.toLocaleString()} unique messages (${m.n_spam.toLocaleString()} spam),
      ${Math.round(m.test_size * 100)}% held out for testing.</p>
    <div class="stats" style="grid-template-columns:repeat(2,1fr)">
      <div class="stat good"><span>${pct(b.accuracy)}</span><small>accuracy</small></div>
      <div class="stat"><span>${pct(b.precision)}</span><small>precision</small></div>
      <div class="stat"><span>${pct(b.recall)}</span><small>recall</small></div>
      <div class="stat"><span>${pct(b.f1)}</span><small>F1</small></div>
    </div>
    <h3>F1 score by model</h3>
    <div class="bars">
      ${models.map(([name, s]) => `
        <div class="bar-row ${name === m.best_model ? "best" : ""}">
          <span class="bar-name">${escapeHtml(name)}</span>
          <div class="bar-track"><div class="bar-fill" data-w="${(s.f1 * 100).toFixed(1)}"></div></div>
          <span class="mono">${pct(s.f1)}</span>
        </div>`).join("")}
    </div>
    <h3>Confusion matrix (test set)</h3>
    <div class="cm">
      <div class="h"></div><div class="h">predicted safe</div><div class="h">predicted spam</div>
      <div class="h">actual safe</div><div class="ok">${tn}</div><div class="bad">${fp}</div>
      <div class="h">actual spam</div><div class="bad">${fn}</div><div class="ok">${tp}</div>
    </div>
    <h3>Top spam-indicator words</h3>
    <div class="chips">${Object.keys(m.top_spam_terms).map((w) => `<span class="chip">${escapeHtml(w)}</span>`).join("")}</div>`;
  requestAnimationFrame(() => $$(".bar-fill").forEach((el) => (el.style.width = `${el.dataset.w}%`)));
}

// ------------------------------------------------------------ main action button
const actionBtn = $("#actionBtn");
async function runAction() {
  if (actionBtn.disabled) return;
  actionBtn.disabled = true;
  actionBtn.classList.add("loading");
  try {
    if (activeTab === "check") await scanMessage();
    else if (activeTab === "batch") await scanBatch();
    else await loadMetrics(true);
  } finally {
    actionBtn.disabled = false;
    actionBtn.classList.remove("loading");
  }
}
actionBtn.addEventListener("click", runAction);

// Keep the 3D core in the open space next to the panels.
function placeCore() {
  const w = window.innerWidth, h = window.innerHeight;
  const left = $(".panel-left").getBoundingClientRect();
  const right = $(".panel-right").getBoundingClientRect();
  if (w <= 760) return scene.setCoreScreen(w / 2, h * 0.2);
  const threeCol = right.left > left.right + 40;
  const freeRight = threeCol ? right.left : w;
  scene.setCoreScreen((left.right + freeRight) / 2, h * 0.5);
}
window.addEventListener("resize", placeCore);
placeCore();

loadMetrics();
