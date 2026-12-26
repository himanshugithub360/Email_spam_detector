// SpamFinder service worker: the only part of the extension that talks to the network.
// It sends a message to the SpamFinder API only when the person asks for a check.

const API = "https://spamfinder-jeko.onrender.com";
const MAX_TEXT = 20000;
const MAX_EMAIL = 200000; // an email with headers + simplified HTML body
const TIMEOUT_MS = 70000; // the free server can take ~50 s to wake up

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "spamfinder-check",
    title: "Check with SpamFinder",
    contexts: ["selection"],
  });
});

chrome.contextMenus.onClicked.addListener(async (info) => {
  if (info.menuItemId !== "spamfinder-check" || !info.selectionText) return;
  // Held in memory only (storage.session) until the result window reads and deletes it.
  await chrome.storage.session.set({ pending: info.selectionText.slice(0, MAX_TEXT) });
  chrome.windows.create({ url: "popup.html?from=selection", type: "popup", width: 420, height: 680 });
});

async function onlineCheckEnabled() {
  const { onlineCheck } = await chrome.storage.sync.get({ onlineCheck: false });
  return onlineCheck === true;
}

// Keep only the fields the UI shows.
function slim(r) {
  const flags = (r.signals || []).filter((s) => s.weight > 0).slice(0, 4).map((s) => ({
    title: String(s.title || ""), detail: String(s.detail || ""), severity: String(s.severity || "low"),
  }));
  const good = (r.signals || []).filter((s) => s.weight < 0).slice(0, 3).map((s) => ({
    title: String(s.title || ""), detail: String(s.detail || ""),
  }));
  return {
    good,
    promo: Boolean(r.promotion),
    knownSender: (r.signals || []).some((s) => s.id === "company_promotion"),
    level: String(r.level || "safe"),
    level_label: String(r.level_label || ""),
    risk: Math.round(Number(r.risk_score || 0) * 100),
    scam_type: r.scam_type ? { label: String(r.scam_type.label || ""), about: String(r.scam_type.about || "") } : null,
    flags,
    advice: r.advice ? { summary: String(r.advice.summary || ""), steps: (r.advice.steps || []).slice(0, 4).map(String) } : null,
    links: (r.links || []).slice(0, 5).map((l) => ({
      display: String(l.display || ""), level: String(l.level || "safe"),
      listed: Boolean(l.reputation && l.reputation.listed),
    })),
    online: r.online_check ? { checked: Number(r.online_check.checked || 0), listed: Number(r.online_check.listed || 0) } : null,
  };
}

async function analyze(text) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const res = await fetch(`${API}/api/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, threshold: 0.5, online_check: await onlineCheckEnabled() }),
      signal: controller.signal,
      credentials: "omit",
    });
    if (res.status === 422) return { ok: false, error: "That message is empty or too long to check." };
    if (!res.ok) return { ok: false, error: `The checker had a problem (error ${res.status}). Try again in a moment.` };
    return { ok: true, result: slim(await res.json()) };
  } catch (e) {
    return {
      ok: false,
      error: e.name === "AbortError"
        ? "The checker took too long to answer. It may be waking up, so try again."
        : "Couldn't reach SpamFinder. Check your internet connection and try again.",
    };
  } finally {
    clearTimeout(timer);
  }
}

chrome.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  // Only our own pages and content scripts may ask, and only for this one operation.
  if (sender.id !== chrome.runtime.id || !msg || msg.type !== "analyze") return false;
  if (typeof msg.text !== "string" || !msg.text.trim()) {
    sendResponse({ ok: false, error: "There's no message text to check." });
    return false;
  }
  const isEmail = /^(From|Subject): /m.test(msg.text.slice(0, 2000)) && /\r?\n\r?\n/.test(msg.text);
  analyze(msg.text.slice(0, isEmail ? MAX_EMAIL : MAX_TEXT)).then(sendResponse);
  return true; // async response
});
