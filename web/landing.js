// SpamFinder landing page: live metrics, rotating product preview, demo, code tabs, scroll reveal.
(() => {
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const pct = (v, d = 1) => `${(v * 100).toFixed(d)}%`;
  const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  document.documentElement.classList.add("js");
  $("#year").textContent = new Date().getFullYear();

  async function predict(text) {
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, threshold: 0.5 }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }

  function chips(el, words) {
    el.innerHTML = words.length
      ? words.slice(0, 8).map((w) => `<span class="chip">${esc(w)}</span>`).join("")
      : `<span class="chip none">No spam signals</span>`;
  }

  function verdict(badge, meter, probEl, r) {
    badge.textContent = r.is_spam ? "Spam" : "Not spam";
    badge.className = `verdict-badge ${r.is_spam ? "spam" : "safe"}`;
    meter.className = `meter-fill ${r.is_spam ? "spam" : "safe"}`;
    meter.style.width = `${Math.max(2, r.spam_probability * 100)}%`;
    probEl.textContent = pct(r.spam_probability, 0);
  }

  /* ---------------------------------------------------------- scroll reveal + nav */
  const io = new IntersectionObserver(
    (entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add("in");
      io.unobserve(e.target);
    }),
    { rootMargin: "0px 0px -8% 0px", threshold: 0.08 },
  );
  $$(".fade").forEach((el, i) => {
    // Stagger siblings in the same grid slightly.
    const idx = [...el.parentElement.children].filter((c) => c.classList.contains("fade")).indexOf(el);
    el.style.transitionDelay = `${Math.min(idx, 5) * 60}ms`;
    io.observe(el);
  });
  const nav = $("#nav");
  const onScroll = () => nav.classList.toggle("scrolled", scrollY > 8);
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ---------------------------------------------------------- metrics */
  async function loadMetrics() {
    let m;
    try {
      const res = await fetch("/api/metrics");
      if (!res.ok) return;
      m = await res.json();
    } catch { return; }
    const best = m.best || {};
    const values = {
      accuracy: best.accuracy != null ? pct(best.accuracy) : null,
      precision: best.precision != null ? pct(best.precision) : null,
      n_messages: m.n_messages != null ? m.n_messages.toLocaleString("en-US") : null,
    };
    $$("[data-metric]").forEach((el) => {
      const v = values[el.dataset.metric];
      if (v) el.textContent = v;
    });
    if (m.best_model) $("#pillModel").textContent = m.best_model;

    const models = Object.entries(m.models || {}).sort((a, b) => b[1].f1 - a[1].f1);
    if (models.length) {
      $("#perfRows").innerHTML = models.map(([name, s]) => {
        const isBest = name === m.best_model;
        return `<tr class="${isBest ? "best" : ""}">
          <td><span class="model-name">${esc(name)}${isBest ? '<span class="deployed">Deployed</span>' : ""}</span></td>
          <td>${pct(s.accuracy)}</td>
          <td>${pct(s.precision)}</td>
          <td>${pct(s.recall)}</td>
          <td><span class="f1-cell"><b>${pct(s.f1)}</b><span class="f1-bar"><i style="width:${(s.f1 * 100).toFixed(1)}%"></i></span></span></td>
        </tr>`;
      }).join("");
    }
    if (m.n_messages) {
      const when = m.trained_at ? ` Last trained ${new Date(m.trained_at).toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" })}.` : "";
      $("#perfNote").textContent =
        `Dataset: SMS Spam Collection, ${m.n_messages.toLocaleString("en-US")} unique messages (${(m.n_spam || 0).toLocaleString("en-US")} spam), ${Math.round((m.test_size || 0.2) * 100)}% held out for testing.${when}`;
    }
  }

  /* ---------------------------------------------------------- hero preview */
  const PREVIEW = [
    "Congratulations! You've won a FREE iPhone. Click the link to claim your prize now.",
    "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place.",
    "URGENT: your account has been suspended. Call 0800 123 456 immediately to verify.",
  ];
  const previewResults = [];
  let pvIndex = 0;

  function showPreview(i) {
    const r = previewResults[i];
    if (!r) return;
    $("#pvMessage").textContent = PREVIEW[i];
    verdict($("#pvBadge"), $("#pvMeter"), $("#pvProb"), r);
    chips($("#pvWords"), r.spam_words || []);
    $("#pvIndex").textContent = `Example ${i + 1} of ${PREVIEW.length}`;
    $$("#pvDots i").forEach((d, j) => d.classList.toggle("on", j === i));
  }

  async function initPreview() {
    try {
      const results = await Promise.all(PREVIEW.map(predict));
      results.forEach((r, i) => (previewResults[i] = r));
    } catch { return; } // keep the static example if the API is unreachable
    showPreview(0);
    if (reduced) return;
    const body = $("#pvBody");
    setInterval(() => {
      if (document.hidden) return;
      body.classList.add("swap");
      setTimeout(() => {
        pvIndex = (pvIndex + 1) % PREVIEW.length;
        showPreview(pvIndex);
        body.classList.remove("swap");
      }, 350);
    }, 4200);
  }

  /* ---------------------------------------------------------- live demo */
  const SAMPLES = {
    "Prize scam": "WINNER!! You have been selected to receive a £1000 cash prize. Call 09061701461 now to claim. Valid 12 hours only.",
    "Fake bank": "URGENT: your account has been suspended. Call 0800 123 456 immediately to verify your details.",
    "From a friend": "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place.",
    "Work update": "Hi team, the quarterly review is moved to Thursday 3pm. Slides are in the shared folder.",
  };
  const ta = $("#tryText");
  $("#samples").innerHTML = Object.keys(SAMPLES)
    .map((k) => `<button type="button" class="sample" data-k="${esc(k)}">${esc(k)}</button>`)
    .join("");
  $("#samples").addEventListener("click", (e) => {
    const b = e.target.closest(".sample");
    if (!b) return;
    ta.value = SAMPLES[b.dataset.k];
    $("#tryForm").requestSubmit();
  });

  function highlight(text, words) {
    let html = esc(text);
    if (!words.length) return html;
    const stems = words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
    const re = new RegExp(`\\b(${stems.join("|")})[a-z]*`, "gi");
    return html.replace(re, (m) => `<mark>${m}</mark>`);
  }

  $("#tryForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = ta.value.trim();
    if (!text) { ta.focus(); return; }
    const btn = $("#tryBtn");
    btn.disabled = true;
    btn.textContent = "Analyzing…";
    try {
      const r = await predict(text);
      $("#demoEmpty").classList.add("hidden");
      $("#demoBody").classList.remove("hidden");
      verdict($("#dBadge"), $("#dMeter"), $("#dProb"), r);
      $("#dText").innerHTML = highlight(text, r.spam_words || []);
      chips($("#dWords"), r.spam_words || []);
    } catch {
      $("#demoEmpty").classList.remove("hidden");
      $("#demoBody").classList.add("hidden");
      $("#demoEmpty").textContent = "Couldn't reach the API. Start it with: uvicorn api:app --reload";
    } finally {
      btn.disabled = false;
      btn.textContent = "Analyze message";
    }
  });
  ta.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("#tryForm").requestSubmit();
  });

  /* ---------------------------------------------------------- code tabs */
  const tabs = $$(".code-tab");
  tabs.forEach((t) => t.addEventListener("click", () => {
    tabs.forEach((x) => {
      x.classList.toggle("active", x === t);
      x.setAttribute("aria-selected", String(x === t));
    });
    $$("pre.code").forEach((p) => p.classList.toggle("hidden", p.dataset.lang !== t.dataset.lang));
  }));
  $("#copyBtn").addEventListener("click", async () => {
    const code = $("pre.code:not(.hidden)").innerText;
    try {
      await navigator.clipboard.writeText(code);
      $("#copyBtn").textContent = "Copied";
    } catch {
      $("#copyBtn").textContent = "Press Ctrl+C";
    }
    setTimeout(() => ($("#copyBtn").textContent = "Copy"), 1600);
  });

  loadMetrics();
  initPreview();
})();
