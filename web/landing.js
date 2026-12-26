// SpamFinder landing page: reveal-on-scroll, headline animation, live "typing" check,
// auto-cycling report tabs, cursor-lit cards, counters and the live demo.
(() => {
  const $ = (s, root = document) => root.querySelector(s);
  const $$ = (s, root = document) => [...root.querySelectorAll(s)];
  const pct = (v, d = 1) => `${(v * 100).toFixed(d).replace(/\.0$/, "")}%`;
  const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  document.documentElement.classList.add("js");
  $("#year").textContent = new Date().getFullYear();

  async function analyze(text) {
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, threshold: 0.5 }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  }
  const tone = (r) => (r.level === "safe" ? "safe" : r.level === "caution" ? "caution" : "spam");
  const flagsOf = (r) => (r.signals || []).filter((s) => s.weight > 0).map((s) => s.title);

  /* ---------------------------------------------------------- headline: word-by-word blur in */
  const title = $(".hero-title");
  let wi = 0;
  $$(".line", title).forEach((line) => {
    line.innerHTML = line.textContent.split(/(\s+)/).map((part) =>
      /\s+/.test(part) ? part : `<span class="w" style="--i:${wi++}">${esc(part)}</span>`).join("");
  });
  requestAnimationFrame(() => requestAnimationFrame(() => title.classList.add("in")));

  /* ---------------------------------------------------------- scroll reveal + nav */
  const io = new IntersectionObserver(
    (entries) => entries.forEach((e) => {
      if (!e.isIntersecting) return;
      e.target.classList.add("in");
      io.unobserve(e.target);
    }),
    { rootMargin: "0px 0px -8% 0px", threshold: 0.1 },
  );
  $$(".reveal").forEach((el) => {
    const sibs = [...el.parentElement.children].filter((c) => c.classList.contains("reveal"));
    el.style.setProperty("--d", `${Math.min(sibs.indexOf(el), 6) * 80 + (el.closest(".hero") ? 450 : 0)}ms`);
    io.observe(el);
  });
  const nav = $("#nav");
  const wordmark = $(".wordmark");
  const onScroll = () => {
    nav.classList.toggle("scrolled", scrollY > 8);
    if (wordmark) {
      const r = wordmark.getBoundingClientRect();
      const t = Math.min(1, Math.max(0, (innerHeight - r.top) / (r.height + innerHeight * 0.35)));
      wordmark.style.setProperty("--wm", t.toFixed(3));
    }
  };
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ---------------------------------------------------------- cursor-lit cards */
  document.addEventListener("pointermove", (e) => {
    const btn = e.target.closest?.(".btn, .sample");
    if (btn) {
      const b = btn.getBoundingClientRect();
      btn.style.setProperty("--bx", `${e.clientX - b.left}px`);
      btn.style.setProperty("--by", `${e.clientY - b.top}px`);
    }
    const card = e.target.closest?.(".glow-card");
    if (!card) return;
    const r = card.getBoundingClientRect();
    card.style.setProperty("--mx", `${e.clientX - r.left}px`);
    card.style.setProperty("--my", `${e.clientY - r.top}px`);
  }, { passive: true });

  /* ---------------------------------------------------------- feature spotlight (springy) */
  (function spotlight() {
    const grid = document.querySelector(".features");
    if (!grid || !matchMedia("(hover: hover)").matches) return;
    const cards = [...grid.querySelectorAll(".feature")];
    const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const pos = { x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0 };
    const glow = cards.map(() => ({ v: 0, t: 0 }));
    const edge = { v: 0, t: 0 };
    let running = false, first = true;

    grid.addEventListener("pointermove", (e) => {
      const r = grid.getBoundingClientRect();
      pos.tx = e.clientX - r.left;
      pos.ty = e.clientY - r.top;
      if (first) { pos.x = pos.tx; pos.y = pos.ty; pos.vx = pos.vy = 0; first = false; }
      const over = e.target.closest(".feature");
      cards.forEach((c, i) => (glow[i].t = c === over ? 1 : 0));
      edge.t = 1;
      start();
    });
    grid.addEventListener("pointerleave", () => {
      glow.forEach((g) => (g.t = 0));
      edge.t = 0;
      first = true;
      start();
    });

    function start() { if (!running) { running = true; requestAnimationFrame(tick); } }
    function tick() {
      if (still) { pos.x = pos.tx; pos.y = pos.ty; }
      else {
        // spring: a little overshoot, then it settles on the pointer
        pos.vx = (pos.vx + (pos.tx - pos.x) * 0.14) * 0.74;
        pos.vy = (pos.vy + (pos.ty - pos.y) * 0.14) * 0.74;
        pos.x += pos.vx; pos.y += pos.vy;
      }
      let moving = Math.abs(pos.tx - pos.x) + Math.abs(pos.ty - pos.y) + Math.abs(pos.vx) + Math.abs(pos.vy) > 0.3;
      edge.v += (edge.t - edge.v) * 0.12;
      if (Math.abs(edge.t - edge.v) > 0.005) moving = true;
      grid.style.setProperty("--gx", `${pos.x}px`);
      grid.style.setProperty("--gy", `${pos.y}px`);
      grid.style.setProperty("--go", edge.v.toFixed(3));
      cards.forEach((c, i) => {
        const g = glow[i];
        g.v += (g.t - g.v) * 0.12;
        if (Math.abs(g.t - g.v) > 0.005) moving = true;
        if (g.v < 0.002 && g.t === 0) { c.style.setProperty("--so", "0"); return; }
        c.style.setProperty("--sx", `${pos.x - c.offsetLeft}px`);
        c.style.setProperty("--sy", `${pos.y - c.offsetTop}px`);
        c.style.setProperty("--so", g.v.toFixed(3));
      });
      if (moving) requestAnimationFrame(tick); else running = false;
    }
  })();

  /* ---------------------------------------------------------- metrics + counters */
  function countUp(el) {
    const final = el.textContent.trim();
    const m = final.match(/^([\d,.]+)(.*)$/);
    if (!m || reduced) return;
    const target = parseFloat(m[1].replace(/,/g, ""));
    const decimals = (m[1].split(".")[1] || "").length;
    const comma = m[1].includes(",");
    const start = performance.now();
    const dur = 1400;
    const step = (now) => {
      const p = Math.min(1, (now - start) / dur);
      const v = target * (1 - Math.pow(1 - p, 3));
      let s = v.toFixed(decimals);
      if (comma) s = Math.round(v).toLocaleString("en-US");
      el.textContent = s + m[2];
      if (p < 1) requestAnimationFrame(step);
      else el.textContent = final;
    };
    requestAnimationFrame(step);
  }
  const countIO = new IntersectionObserver((entries) => entries.forEach((e) => {
    if (!e.isIntersecting) return;
    countUp(e.target);
    countIO.unobserve(e.target);
  }), { threshold: 0.6 });

  async function loadMetrics() {
    try {
      const res = await fetch("/api/metrics");
      if (res.ok) {
        const m = await res.json();
        const best = m.system || m.best || {};
        const values = {
          accuracy: best.accuracy != null ? pct(best.accuracy) : null,
          precision: best.precision != null ? pct(best.precision) : null,
          scams_caught: m.real_world ? `${Math.round(m.real_world.scams_caught * 100)}%` : null,
          n_messages: m.n_messages != null ? m.n_messages.toLocaleString("en-US") : null,
        };
        $$("[data-metric]").forEach((el) => {
          const v = values[el.dataset.metric];
          if (v) el.textContent = v;
        });
      }
    } catch { /* keep the built-in numbers */ }
    $$("[data-count]").forEach((el) => countIO.observe(el));
  }

  /* ---------------------------------------------------------- live check (types itself) */
  const PREVIEW = [
    { text: "Hi Mum, I dropped my phone and this is my new number. Can you send me £250 for a bill? Don't tell dad.",
      fallback: { level: "danger", level_label: "Likely a scam", risk_score: 0.91, scam_type: { label: "Family-emergency ('Hi Mum') scam" },
        flags: ["Claims to be family or a friend on a new number", "Asks you to pay a fee or send money", "Asks you to keep it secret"] } },
    { text: "Your OTP for login is 482913. It is valid for 10 minutes. Do not share this code with anyone. - HDFC Bank",
      fallback: { level: "safe", level_label: "Looks safe", risk_score: 0.01, scam_type: null, flags: [] } },
    { text: "USPS: Your package is on hold due to an unpaid fee of $1.99. Pay now: https://usps-redeliver.top/pay",
      fallback: { level: "danger", level_label: "Likely a scam", risk_score: 0.99, scam_type: { label: "Fake delivery / parcel fee" },
        flags: ["Contains a dangerous link", "Asks you to pay a fee or send money", "Pressure to act fast"] } },
    { text: "C0ngratulati0ns! U have w0n a FR33 g1ft card. Cl1ck bit.ly/3xK9pQ to cla1m",
      fallback: { level: "danger", level_label: "Likely a scam", risk_score: 0.99, scam_type: { label: "Fake prize or lottery" },
        flags: ["Uses tricks to hide words", "Says you've won something", "Contains a suspicious link"] } },
  ];
  const results = PREVIEW.map((p) => ({ ...p.fallback }));
  const body = $("#pvBody");
  let previewVisible = true;

  function showResult(r) {
    const badge = $("#pvBadge");
    badge.textContent = r.level_label;
    badge.className = `verdict-badge ${r.level}`;
    const meter = $("#pvMeter");
    meter.style.width = "2%";
    meter.className = `meter-fill ${tone(r)}`;
    requestAnimationFrame(() => requestAnimationFrame(() => (meter.style.width = `${Math.max(2, r.risk_score * 100)}%`)));
    $("#pvProb").textContent = pct(r.risk_score, 0);
    const type = $("#pvType");
    type.textContent = r.scam_type ? r.scam_type.label : "No red flags found";
    type.className = `pv-type ${r.scam_type ? "" : "safe"}`;
    const flags = r.flags.length ? r.flags.slice(0, 4) : ["Nothing asks for money, codes or a click"];
    $("#pvWords").innerHTML = flags.map((f, i) => `<li class="${r.flags.length ? "" : "ok"}" style="--i:${i}">${esc(f)}</li>`).join("");
  }

  async function typeText(el, text) {
    el.textContent = "";
    for (let i = 0; i < text.length; i++) {
      el.textContent += text[i];
      await sleep(text[i] === " " ? 12 : 22);
    }
  }

  async function runPreview() {
    if (reduced) return;
    let i = 0;
    while (true) {
      while (!previewVisible || document.hidden) await sleep(400);
      $("#pvIndex").textContent = `Example ${i + 1} of ${PREVIEW.length}`;
      $$("#pvDots i").forEach((d, j) => d.classList.toggle("on", j === i));
      body.classList.add("typing");
      await typeText($("#pvMessage"), PREVIEW[i].text);
      await sleep(350);
      body.classList.remove("typing");
      showResult(results[i]);
      await sleep(4800);
      i = (i + 1) % PREVIEW.length;
    }
  }
  new IntersectionObserver(([e]) => (previewVisible = e.isIntersecting), { threshold: 0.25 }).observe(body);

  async function initPreview() {
    // Use the real engine's answers when it's reachable; the built-in ones match them.
    PREVIEW.forEach(async (p, i) => {
      try {
        const r = await analyze(p.text);
        results[i] = { ...r, flags: flagsOf(r) };
      } catch { /* keep fallback */ }
    });
    await sleep(900);
    runPreview();
  }

  /* ---------------------------------------------------------- report tabs */
  const tabs = $(".tabs");
  const TAB_MS = 6000;
  tabs.style.setProperty("--tab-ms", `${TAB_MS}ms`);
  let tabTimer;
  function selectTab(name, user = false) {
    $$(".tab", tabs).forEach((t) => {
      const on = t.dataset.tab === name;
      t.classList.toggle("active", on);
      t.setAttribute("aria-selected", on);
      // restart the progress bar
      const bar = $(".tab-progress", t);
      bar.style.animation = "none";
      void bar.offsetWidth;
      bar.style.animation = "";
    });
    $$(".panel").forEach((p) => {
      const on = p.dataset.panel === name;
      p.hidden = !on;
      p.classList.toggle("active", on);
    });
    clearTimeout(tabTimer);
    if (!reduced && !user) tabTimer = setTimeout(nextTab, TAB_MS);
    if (user) tabs.classList.add("paused");
  }
  function nextTab() {
    if (tabs.classList.contains("paused")) return;
    const all = $$(".tab", tabs);
    const idx = all.findIndex((t) => t.classList.contains("active"));
    selectTab(all[(idx + 1) % all.length].dataset.tab);
  }
  tabs.addEventListener("click", (e) => {
    const t = e.target.closest(".tab");
    if (t) selectTab(t.dataset.tab, true);
  });
  new IntersectionObserver(([e]) => {
    if (e.isIntersecting && !tabs.classList.contains("paused") && !tabTimer) selectTab("links");
  }, { threshold: 0.4 }).observe(tabs);

  /* ---------------------------------------------------------- live demo */
  const SAMPLES = {
    "Fake bank": "URGENT: Your SBI account will be blocked today. Update your KYC immediately at http://sbi-kyc-update.xyz/login",
    "Parcel fee": "Your parcel is on hold. Pay the $1.99 redelivery fee within 24 hours: https://usps-redeliver.top/pay",
    "Hi Mum": "Hi Mum, I dropped my phone and this is my new number. Can you send me £250 for a bill? Don't tell dad.",
    "Prize scam": "WINNER!! You have been selected to receive a £1000 cash prize. Call 09061701461 now to claim. Valid 12 hours only.",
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
      const r = await analyze(text);
      $("#demoEmpty").classList.add("hidden");
      const demo = $("#demoBody");
      demo.classList.remove("hidden");
      demo.style.animation = "none"; void demo.offsetWidth; demo.style.animation = "";
      const badge = $("#dBadge");
      badge.textContent = r.level_label;
      badge.className = `verdict-badge ${r.level}`;
      const meter = $("#dMeter");
      meter.className = `meter-fill ${tone(r)}`;
      meter.style.width = "2%";
      requestAnimationFrame(() => requestAnimationFrame(() => (meter.style.width = `${Math.max(2, r.risk_score * 100)}%`)));
      $("#dProb").textContent = pct(r.risk_score, 0);
      let typeEl = $("#dType");
      if (!typeEl) {
        typeEl = Object.assign(document.createElement("p"), { id: "dType", className: "demo-type" });
        $("#dMeter").parentElement.after(typeEl);
      }
      typeEl.textContent = r.scam_type ? `⚠ ${r.scam_type.label}` : "";
      typeEl.classList.toggle("hidden", !r.scam_type);
      const advice = $("#dAdvice");
      advice.className = `demo-advice ${tone(r)}`;
      advice.textContent = r.advice.summary + (r.advice.steps[0] ? ` ${r.advice.steps[0]}` : "");
      $("#dText").innerHTML = highlight(r.text, r.spam_words || []);
      const f = flagsOf(r);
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
