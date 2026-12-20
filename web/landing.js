// Spam Finder landing page: cinematic scroll timeline (GSAP + ScrollTrigger) and a live demo.
(() => {
  const $ = (s, root = document) => root.querySelector(s);
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const hasGsap = typeof window.gsap !== "undefined" && typeof window.ScrollTrigger !== "undefined";

  // Real numbers from the trained model (falls back to the defaults in the HTML).
  const stats = { accuracy: 98.7, precision: 98.4, n: 5169 };

  const fmtPct = (v) => `${v.toFixed(1)}%`;

  fetch("/api/metrics")
    .then((r) => (r.ok ? r.json() : null))
    .then((m) => {
      if (!m) return;
      stats.accuracy = m.best.accuracy * 100;
      stats.precision = m.best.precision * 100;
      stats.n = m.n_messages;
      $("#badgePrecision").textContent = `${Math.round(stats.precision)}% precision`;
      $("#statSub").textContent = `${m.best_model} · ${stats.n.toLocaleString()} messages`;
      document.querySelectorAll(".js-n").forEach((el) => (el.textContent = stats.n.toLocaleString()));
      if (!hasGsap || reduceMotion) setFinalStats();
    })
    .catch(() => {});

  function setFinalStats() {
    $("#counter").textContent = fmtPct(stats.accuracy).replace("%", "");
    $("#ringFg").style.strokeDashoffset = 119.4 * (1 - stats.accuracy / 100);
  }

  // ------------------------------------------------------------ cinematic hero
  if (!hasGsap || reduceMotion) {
    document.documentElement.classList.remove("motion");
    setFinalStats();
  } else {
    initCinematic();
  }

  function initCinematic() {
    const { gsap, ScrollTrigger } = window;
    gsap.registerPlugin(ScrollTrigger);
    document.documentElement.classList.add("motion");

    const card = $("#card");
    const device = $("#device");
    const deviceScale = () => (window.innerWidth < 1024 ? 0.66 : 1);

    // Mouse: card sheen follows the cursor, device tilts in 3D.
    let raf = 0;
    window.addEventListener("mousemove", (e) => {
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const r = card.getBoundingClientRect();
        card.style.setProperty("--mx", `${e.clientX - r.left}px`);
        card.style.setProperty("--my", `${e.clientY - r.top}px`);
        if (window.scrollY < window.innerHeight * 3) {
          const x = (e.clientX / window.innerWidth - 0.5) * 2;
          const y = (e.clientY / window.innerHeight - 0.5) * 2;
          gsap.to(device, { rotationY: x * 12, rotationX: -y * 12, ease: "power3.out", duration: 1.2 });
        }
      });
    });

    const collapsed = () => {
      const vw = window.innerWidth, vh = window.innerHeight, mobile = vw < 768;
      return { width: vw * (mobile ? 0.92 : 0.85), height: vh * (mobile ? 0.9 : 0.85), radius: mobile ? 26 : 36 };
    };

    // Initial states.
    gsap.set(".line1", { autoAlpha: 0, y: 60, scale: 0.88, filter: "blur(18px)", rotationX: -20 });
    gsap.set(".line2", { autoAlpha: 1, clipPath: "inset(-30% 100% -30% -10%)" });
    gsap.set(".reveal-intro", { autoAlpha: 0, y: 20 });
    const c0 = collapsed();
    gsap.set(card, { y: window.innerHeight + 200, width: c0.width, height: c0.height, borderRadius: c0.radius, autoAlpha: 1 });
    gsap.set(device, { scale: deviceScale() });
    gsap.set([".card-left", ".card-right", ".mock-wrap", ".badge", ".w"], { autoAlpha: 0 });
    gsap.set(".stamp", { autoAlpha: 0, scale: 2.4 });
    gsap.set(".cta", { autoAlpha: 0, scale: 0.85, filter: "blur(24px)" });

    // Intro (plays once on load).
    gsap.timeline({ delay: 0.25 })
      .to(".line1", { duration: 1.7, autoAlpha: 1, y: 0, scale: 1, filter: "blur(0px)", rotationX: 0, ease: "expo.out" })
      .to(".line2", { duration: 1.3, clipPath: "inset(-30% -10% -30% -10%)", ease: "power4.inOut" }, "-=1.0")
      .set(".line2", { clearProps: "clipPath" })
      .to(".reveal-intro", { autoAlpha: 1, y: 0, duration: 1, stagger: 0.12, ease: "power3.out" }, "-=0.6");

    // Scroll timeline.
    const counter = { v: 0 };
    const tl = gsap.timeline({
      scrollTrigger: { trigger: "#track", start: "top top", end: "bottom bottom", scrub: 1, invalidateOnRefresh: true },
    });

    tl
      // 1. Hero text recedes as the card rises.
      .to([".hero-text", ".ruled"], { scale: 1.12, filter: "blur(16px)", opacity: 0.15, ease: "power2.inOut", duration: 2 }, 0)
      .to(card, { y: 0, ease: "power3.inOut", duration: 2 }, 0)
      .to({}, { duration: 0.4 })
      // 2. Card expands to fill the screen.
      .to(card, { width: "100%", height: "100%", borderRadius: 0, ease: "power3.inOut", duration: 1.5 }, "expand")
      // 3. Device flies in, widgets settle.
      .fromTo(".mock-wrap",
        { y: 300, z: -500, rotationX: 50, rotationY: -30, autoAlpha: 0, scale: 0.6 },
        { y: 0, z: 0, rotationX: 0, rotationY: 0, autoAlpha: 1, scale: 1, ease: "expo.out", duration: 2.5 }, "-=0.8")
      .fromTo(".w", { y: 30, autoAlpha: 0, scale: 0.96 }, { y: 0, autoAlpha: 1, scale: 1, stagger: 0.12, ease: "back.out(1.2)", duration: 1.3 }, "-=1.6")
      .to("#ringFg", { strokeDashoffset: () => 119.4 * (1 - stats.accuracy / 100), duration: 2, ease: "power3.inOut" }, "-=1.1")
      .to(counter, {
        v: () => stats.accuracy, duration: 2, ease: "expo.out",
        onUpdate: () => ($("#counter").textContent = counter.v.toFixed(1)),
      }, "<")
      // 4. Messages get stamped — spam fades back.
      .to(".stamp", { autoAlpha: 1, scale: 1, stagger: 0.25, ease: "back.out(2.2)", duration: 0.8 }, "-=1.2")
      .to(".spam-row .subj, .spam-row .from", { opacity: 0.4, textDecoration: "line-through", stagger: 0.1, duration: 0.6 }, "<+0.4")
      .fromTo(".badge", { y: 90, autoAlpha: 0, scale: 0.75, rotationZ: -8 }, { y: 0, autoAlpha: 1, scale: 1, rotationZ: 0, ease: "back.out(1.5)", duration: 1.4, stagger: 0.2 }, "-=1.8")
      .fromTo(".card-left", { x: -50, autoAlpha: 0 }, { x: 0, autoAlpha: 1, ease: "power4.out", duration: 1.4 }, "-=1.4")
      .fromTo(".card-right", { x: 50, autoAlpha: 0, scale: 0.85 }, { x: 0, autoAlpha: 1, scale: 1, ease: "expo.out", duration: 1.4 }, "<")
      .to({}, { duration: 2.2 })
      // 5. Swap the background text for the CTA, then pull the card away.
      .set(".hero-text", { autoAlpha: 0 })
      .set(".cta", { autoAlpha: 1 })
      .to({}, { duration: 1.2 })
      .to([".mock-wrap", ".card-left", ".card-right"], { scale: 0.9, y: -40, z: -200, autoAlpha: 0, ease: "power3.in", duration: 1.2, stagger: 0.05 }, "outro")
      .to(".badge", { scale: 0.9, y: -40, autoAlpha: 0, ease: "power3.in", duration: 1.2, stagger: 0.05 }, "outro")
      .to(card, {
        width: () => collapsed().width, height: () => collapsed().height, borderRadius: () => collapsed().radius,
        ease: "expo.inOut", duration: 1.8,
      }, "pullback")
      .to(".cta", { scale: 1, filter: "blur(0px)", ease: "expo.inOut", duration: 1.8 }, "pullback")
      .to({}, { duration: 0.4 })
      .to(card, { y: () => -window.innerHeight - 300, ease: "power3.in", duration: 1.5 })
      .to({}, { duration: 0.8 });

    window.addEventListener("resize", () => gsap.set(device, { scale: deviceScale() }));
    requestAnimationFrame(() => ScrollTrigger.refresh());
  }

  // ------------------------------------------------------------ live demo
  const SAMPLES = [
    ["Prize scam", "Congratulations! You've won a £1000 gift card. Reply WIN now to claim your prize."],
    ["Fake bank", "URGENT: your account has been suspended. Call 0800 123 456 immediately to verify."],
    ["From a friend", "Running 10 min late, grab us a table? Want the usual?"],
  ];
  const form = $("#tryForm");
  const text = $("#tryText");
  const btn = $("#tryBtn");
  const samplesEl = $("#samples");

  SAMPLES.forEach(([label, msg]) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "sample";
    b.textContent = label;
    b.addEventListener("click", () => { text.value = msg; text.focus(); });
    samplesEl.appendChild(b);
  });

  const escapeHtml = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const escapeRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

  function stampLetter(r) {
    $("#letterEmpty").classList.add("hidden");
    $("#letterBody").classList.remove("hidden");
    let html = escapeHtml(r.text);
    if (r.spam_words.length) {
      const re = new RegExp(`\\b(${r.spam_words.map((w) => escapeRe(escapeHtml(w))).join("|")})\\b`, "gi");
      html = html.replace(re, "<mark>$1</mark>");
    }
    $("#letterText").innerHTML = html;
    $("#letterProb").textContent = `Spam probability: ${(r.spam_probability * 100).toFixed(1)}%`;
    $("#letterWords").textContent = r.spam_words.length
      ? `Gave it away: ${r.spam_words.join(", ")}`
      : "No typical spam words found.";
    const stamp = $("#bigStamp");
    stamp.classList.add("hidden");
    void stamp.offsetWidth; // restart the thump animation
    stamp.className = `big-stamp ${r.is_spam ? "" : "ok"}`;
    stamp.innerHTML = r.is_spam ? "Spam<small>return to sender</small>" : "Delivered<small>looks genuine</small>";
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const msg = text.value.trim();
    if (!msg) { text.focus(); return; }
    btn.disabled = true;
    try {
      const res = await fetch("/api/predict", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text: msg }),
      });
      if (!res.ok) throw new Error((await res.json()).detail || res.statusText);
      stampLetter(await res.json());
    } catch (err) {
      $("#letterEmpty").classList.remove("hidden");
      $("#letterBody").classList.add("hidden");
      $("#bigStamp").classList.add("hidden");
      $("#letterEmpty").textContent = `Couldn't reach the model: ${err.message}. Is the server running?`;
    } finally {
      btn.disabled = false;
    }
  });
  text.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) form.requestSubmit();
  });
})();
