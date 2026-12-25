// SpamFinder landing page: live stats, rotating example results, live demo, scroll reveal.
(() => {
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const pct = (v, d = 1) => `${(v * 100).toFixed(d)}%`;
  const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  document.documentElement.classList.add("js");
  $("#year").textContent = new Date().getFullYear();

  async function predict(text) {
    const res = await fetch("/api/analyze", {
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
      : `<span class="chip none">No warning signs found</span>`;
  }

  const tone = (r) => (r.level === "safe" ? "safe" : r.level === "caution" ? "caution" : "spam");
  const flags = (r) => (r.signals || []).filter((s) => s.weight > 0).map((s) => s.title);

  function verdict(badge, meter, probEl, r) {
    badge.textContent = r.level_label;
    badge.className = `verdict-badge ${r.level === "danger" ? "danger" : tone(r)}`;
    meter.className = `meter-fill ${tone(r)}`;
    meter.style.width = `${Math.max(2, r.risk_score * 100)}%`;
    probEl.textContent = pct(r.risk_score, 0);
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
  $$(".fade").forEach((el) => {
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
    const best = m.system || m.best || {};
    const values = {
      accuracy: best.accuracy != null ? pct(best.accuracy) : null,
      precision: best.precision != null ? pct(best.precision) : null,
      n_messages: m.n_messages != null ? m.n_messages.toLocaleString("en-US") : null,
    };
    $$("[data-metric]").forEach((el) => {
      const v = values[el.dataset.metric];
      if (v) el.textContent = v;
    });
  }

  /* ---------------------------------------------------------- hero preview */
  const PREVIEW = [
    "Congratulations! You've won a FREE iPhone. Click the link to claim your prize now.",
    "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place.",
    "USPS: Your package is on hold due to an unpaid fee of $1.99. Pay now: https://usps-redeliver.top/pay",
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
    "Fake bank": "URGENT: Your SBI account will be blocked today. Update your KYC immediately at http://sbi-kyc-update.xyz/login",
    "Parcel fee": "Your parcel is on hold. Pay the $1.99 redelivery fee within 24 hours: https://usps-redeliver.top/pay",
    "Hi Mum": "Hi Mum, I dropped my phone and this is my new number. Can you send me £250 for a bill? Don't tell dad.",
    "From a friend": "Hey, are we still on for lunch tomorrow at 1? Let me know if you want to change the place.",
    "From work": "Hi team, the quarterly review is moved to Thursday 3pm. Slides are in the shared folder.",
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
    btn.textContent = "Checking…";
    try {
      const r = await predict(text);
      $("#demoEmpty").classList.add("hidden");
      $("#demoBody").classList.remove("hidden");
      verdict($("#dBadge"), $("#dMeter"), $("#dProb"), r);
      const advice = $("#dAdvice");
      advice.className = `demo-advice ${tone(r)}`;
      advice.textContent = r.advice.summary + (r.advice.steps[0] ? ` ${r.advice.steps[0]}` : "");
      let typeEl = $("#dType");
      if (!typeEl) {
        typeEl = Object.assign(document.createElement("p"), { id: "dType", className: "demo-type" });
        $("#dMeter").parentElement.after(typeEl);
      }
      typeEl.textContent = r.scam_type ? `⚠ ${r.scam_type.label}` : "";
      typeEl.classList.toggle("hidden", !r.scam_type);
      $("#dText").innerHTML = highlight(r.text, r.spam_words || []);
      const f = flags(r);
      $("#dWords").innerHTML = f.length
        ? f.slice(0, 5).map((w) => `<span class="chip">${esc(w)}</span>`).join("")
        : `<span class="chip none">No red flags found</span>`;
    } catch {
      $("#demoEmpty").classList.remove("hidden");
      $("#demoBody").classList.add("hidden");
      $("#demoEmpty").textContent = "Sorry, the checker isn't available right now. Please try again in a moment.";
    } finally {
      btn.disabled = false;
      btn.textContent = "Check this message";
    }
  });
  ta.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) $("#tryForm").requestSubmit();
  });

  loadMetrics();
  initPreview();
})();
