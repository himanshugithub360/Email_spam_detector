// Popup (and the right-click result window, opened as popup.html?from=selection).
const { state, result, LOGO, CSS } = globalThis.SFRender;
const sheet = document.createElement("style");
sheet.textContent = CSS;
document.head.append(sheet);
const $ = (id) => document.getElementById(id);
const text = $("text");
const out = $("out");
const btn = $("check");
const online = $("online");

$("logo").innerHTML = LOGO; // constant markup from render.js, not server data

chrome.storage.sync.get({ onlineCheck: false }).then(({ onlineCheck }) => (online.checked = onlineCheck === true));
online.addEventListener("change", () => chrome.storage.sync.set({ onlineCheck: online.checked }));

async function check() {
  const value = text.value.trim();
  if (!value) {
    out.replaceChildren(state("error", "Paste a message first."));
    text.focus();
    return;
  }
  btn.disabled = true;
  btn.textContent = "Checking…";
  out.replaceChildren(state("working", "Checking the words, links and sender…"));
  const slow = setTimeout(() => out.replaceChildren(
    state("working", "Waking up the checker. The first check after a quiet spell can take up to a minute.")), 6000);
  try {
    const res = await chrome.runtime.sendMessage({ type: "analyze", text: value });
    out.replaceChildren(res && res.ok ? result(res.result) : state("error", (res && res.error) || "Something went wrong."));
  } catch {
    out.replaceChildren(state("error", "Something went wrong. Try again."));
  } finally {
    clearTimeout(slow);
    btn.disabled = false;
    btn.textContent = "Check message";
  }
}

btn.addEventListener("click", check);
text.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) check();
});

// Opened from the right-click menu: pick up the selected text, then forget it.
if (new URLSearchParams(location.search).get("from") === "selection") {
  document.body.classList.add("window");
  chrome.storage.session.get("pending").then(async ({ pending }) => {
    await chrome.storage.session.remove("pending");
    if (pending) {
      text.value = pending;
      check();
    }
  });
} else {
  text.focus();
}
