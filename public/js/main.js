// Small enhancements only. The site works fully without this file.
document.documentElement.classList.add("js");

// Reveal blocks as they scroll into view.
const reveals = document.querySelectorAll(".reveal");
if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  const io = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
    });
  }, { rootMargin: "0px 0px -8% 0px" });
  reveals.forEach((el) => io.observe(el));
} else {
  reveals.forEach((el) => el.classList.add("is-in"));
}

// Discipline filter on the home grid.
const filters = document.querySelector(".filters");
if (filters) {
  const grid = document.querySelector(".grid");
  const cards = grid.querySelectorAll(".card");
  const status = document.getElementById("filter-status");
  filters.hidden = false;
  filters.addEventListener("click", (ev) => {
    const btn = ev.target.closest("button");
    if (!btn) return;
    const tag = btn.dataset.filter;
    filters.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
    let shown = 0;
    cards.forEach((card) => {
      const match = tag === "all" || card.dataset.tags.split(" ").includes(tag);
      card.hidden = !match;
      if (match) { shown++; card.classList.add("is-in"); }
    });
    grid.classList.toggle("is-filtered", tag !== "all");
    if (status) status.textContent = `${shown} project${shown === 1 ? "" : "s"} shown`;
  });
}

// Project pages: open any piece full screen. Tall emails scroll, arrows step through.
const pieces = [...document.querySelectorAll(".project figure img")];
if (pieces.length && "HTMLDialogElement" in window) {
  const box = document.createElement("dialog");
  box.className = "lightbox";
  box.setAttribute("aria-label", "Image viewer");
  box.innerHTML = `
    <div class="lb-bar"><span class="lb-count" aria-live="polite"></span>
      <div class="lb-nav">
        <button class="lb-btn" data-step="-1" type="button" aria-label="Previous image">&larr;</button>
        <button class="lb-btn" data-step="1" type="button" aria-label="Next image">&rarr;</button>
        <button class="lb-btn" data-close type="button">Close</button>
      </div></div>
    <div class="lb-stage"><img alt=""></div>
    <p class="lb-caption"></p>`;
  document.body.append(box);
  const stage = box.querySelector(".lb-stage");
  const big = stage.querySelector("img");
  const count = box.querySelector(".lb-count");
  const caption = box.querySelector(".lb-caption");
  let at = 0, opener = null;

  const show = (i) => {
    at = (i + pieces.length) % pieces.length;
    const src = pieces[at];
    big.src = src.getAttribute("src");
    big.alt = src.alt;
    big.width = src.width; big.height = src.height;
    const ratio = src.naturalHeight / src.naturalWidth || src.getAttribute("height") / src.getAttribute("width");
    stage.classList.toggle("tall", ratio > 1.6);
    stage.scrollTop = 0;
    big.style.animation = "none"; big.offsetWidth; big.style.animation = "";
    const cap = src.closest("figure").querySelector("figcaption");
    caption.textContent = cap ? cap.textContent.replace(/^(\d{2})(?=\S)/, "$1  ") : src.alt;
    count.innerHTML = `<span class="num">${String(at + 1).padStart(2, "0")}</span> of ${String(pieces.length).padStart(2, "0")}`;
  };

  pieces.forEach((img, i) => {
    img.dataset.zoom = "";
    img.tabIndex = 0;
    img.setAttribute("role", "button");
    img.setAttribute("aria-label", `View larger: ${img.alt}`);
    const open = () => { opener = img; show(i); box.showModal(); box.querySelector("[data-close]").focus(); };
    img.addEventListener("click", open);
    img.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
  });

  box.addEventListener("click", (e) => {
    const step = e.target.closest("[data-step]");
    if (step) return show(at + Number(step.dataset.step));
    if (e.target.closest("[data-close]") || e.target === stage || e.target === box) box.close();
  });
  box.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight") { e.preventDefault(); show(at + 1); }
    if (e.key === "ArrowLeft") { e.preventDefault(); show(at - 1); }
  });
  let x0 = null;
  stage.addEventListener("touchstart", (e) => { x0 = e.touches[0].clientX; }, { passive: true });
  stage.addEventListener("touchend", (e) => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0; x0 = null;
    if (Math.abs(dx) > 60) show(at + (dx < 0 ? 1 : -1));
  });
  box.addEventListener("close", () => { if (opener) opener.focus(); });
}

// Carousels: arrows, tabs and keys drive a scroll snapped track; the ground follows the active slide.
document.querySelectorAll("[data-carousel]").forEach((car) => {
  const track = car.querySelector(".car-track");
  const slides = [...car.querySelectorAll(".car-slide")];
  const tabs = [...car.querySelectorAll(".car-tab")];
  const [prev, next] = car.querySelectorAll(".car-arrow");
  let at = -1;
  const go = (i) => {
    i = Math.max(0, Math.min(slides.length - 1, i));
    track.scrollTo({ left: slides[i].offsetLeft - track.offsetLeft, behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
  };
  const sync = () => {
    const i = Math.round(track.scrollLeft / track.clientWidth);
    if (i === at || !slides[i]) return;
    at = i;
    car.style.setProperty("--ground", slides[i].dataset.ground);
    car.style.setProperty("--car-ink", slides[i].dataset.ink || "#f6f2ea");
    tabs.forEach((t, k) => t.setAttribute("aria-current", String(k === i)));
    slides.forEach((s, k) => s.inert = k !== i);
    prev.disabled = i === 0; next.disabled = i === slides.length - 1;
  };
  track.addEventListener("scroll", () => requestAnimationFrame(sync), { passive: true });
  tabs.forEach((t) => t.addEventListener("click", () => go(Number(t.dataset.go))));
  car.querySelectorAll(".car-arrow").forEach((b) => b.addEventListener("click", () => go(at + Number(b.dataset.step))));
  car.addEventListener("keydown", (e) => {
    if (e.target.closest(".lightbox")) return;
    if (e.key === "ArrowRight") { e.preventDefault(); go(at + 1); }
    if (e.key === "ArrowLeft") { e.preventDefault(); go(at - 1); }
  });
  sync();
});

// Looping ads: play only while on screen, never on their own with reduced motion. Always pausable.
const clips = document.querySelectorAll(".video video");
if (clips.length) {
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const icon = { pause: '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M4 2h3v12H4zM9 2h3v12H9z"/></svg>',
                 play: '<svg viewBox="0 0 16 16" aria-hidden="true"><path fill="currentColor" d="M4 2l10 6-10 6z"/></svg>' };
  clips.forEach((v) => {
    const btn = document.createElement("button");
    btn.type = "button"; btn.className = "vid-toggle";
    const set = (playing) => {
      btn.setAttribute("aria-pressed", String(playing));
      btn.setAttribute("aria-label", playing ? "Pause animation" : "Play animation");
      btn.innerHTML = playing ? icon.pause : icon.play;
    };
    v.dataset.wanted = still ? "no" : "yes";
    set(false);
    btn.addEventListener("click", () => {
      if (v.paused) { v.dataset.wanted = "yes"; v.play(); } else { v.dataset.wanted = "no"; v.pause(); }
    });
    v.addEventListener("play", () => set(true));
    v.addEventListener("pause", () => set(false));
    v.parentElement.append(btn);
  });
  if ("IntersectionObserver" in window) {
    const vo = new IntersectionObserver((entries) => entries.forEach((e) => {
      const v = e.target;
      if (e.isIntersecting && v.dataset.wanted === "yes") { v.preload = "auto"; v.play().catch(() => {}); }
      else if (!e.isIntersecting) v.pause();
    }), { threshold: 0.35 });
    clips.forEach((v) => vo.observe(v));
  }
}

const year = document.getElementById("year");
if (year) year.textContent = new Date().getFullYear();

// Follow the line: on wide screens, vertical scroll slides the bays across.
document.querySelectorAll("[data-pan]").forEach((pan) => {
  const track = pan.querySelector(".pan-track");
  const wide = matchMedia("(min-width: 48rem)");
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  let dist = 0;
  const measure = () => {
    const on = wide.matches && !still.matches;
    pan.classList.toggle("pinned", on);
    if (!on) { pan.style.removeProperty("--pan-h"); track.style.removeProperty("--pan-x"); return; }
    dist = Math.max(0, track.scrollWidth - innerWidth);
    pan.style.setProperty("--pan-h", `${innerHeight + dist}px`);
    update();
  };
  const update = () => {
    if (!pan.classList.contains("pinned")) return;
    const r = pan.getBoundingClientRect();
    const p = Math.min(1, Math.max(0, -r.top / Math.max(1, r.height - innerHeight)));
    track.style.setProperty("--pan-x", `${-p * dist}px`);
  };
  addEventListener("scroll", update, { passive: true });
  addEventListener("resize", measure);
  wide.addEventListener("change", measure);
  track.querySelectorAll("img").forEach((im) => im.complete || im.addEventListener("load", measure, { once: true }));
  measure();
});

// Home cards with a clip: play it while hovered or focused, never with reduced motion.
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
  document.querySelectorAll(".card .hover-clip").forEach((v) => {
    const a = v.closest("a");
    const on = () => { v.preload = "auto"; v.play().then(() => v.classList.add("ready")).catch(() => {}); };
    const off = () => { v.classList.remove("ready"); setTimeout(() => { if (!v.classList.contains("ready")) { v.pause(); v.currentTime = 0; } }, 400); };
    a.addEventListener("mouseenter", on); a.addEventListener("focus", on);
    a.addEventListener("mouseleave", off); a.addEventListener("blur", off);
  });
}

// Rotating spreads: advance every few seconds, pause on hover or focus, never auto with reduced motion.
document.querySelectorAll("[data-rotator]").forEach((r) => {
  const slides = r.querySelectorAll(".rot-slide"), dots = r.querySelectorAll(".rot-dot");
  let at = 0, timer = null, held = false;
  const go = (i) => { at = (i + slides.length) % slides.length;
    slides.forEach((s, j) => { s.classList.toggle("is-on", j === at); s.setAttribute("aria-hidden", String(j !== at)); });
    dots.forEach((d, j) => { d.classList.toggle("is-on", j === at); d.setAttribute("aria-pressed", String(j === at)); }); };
  dots.forEach((d) => d.addEventListener("click", () => { go(Number(d.dataset.go)); }));
  go(0);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const start = () => { if (!timer && !held) timer = setInterval(() => go(at + 1), 3500); };
  const stop = () => { clearInterval(timer); timer = null; };
  r.addEventListener("mouseenter", () => { held = true; stop(); }); r.addEventListener("mouseleave", () => { held = false; start(); });
  r.addEventListener("focusin", () => { held = true; stop(); }); r.addEventListener("focusout", () => { held = false; start(); });
  start();
});

/* Home: show the header logo only after the big hero logo scrolls away */
(() => {
  const mark = document.querySelector(".hero-mark");
  if (!mark || !("IntersectionObserver" in window)) { document.body.classList.add("past-hero"); return; }
  new IntersectionObserver(([e]) => document.body.classList.toggle("past-hero", !e.isIntersecting)).observe(mark);
})();

/* Hamburger menu with every project */
(() => {
  const btn = document.querySelector(".menu-btn"), menu = document.getElementById("menu");
  if (!btn || !menu) return;
  const root = document.documentElement;
  const set = (open) => {
    menu.hidden = !open; root.classList.toggle("menu-open", open); document.body.classList.toggle("menu-open", open);
    btn.setAttribute("aria-expanded", String(open)); btn.setAttribute("aria-label", open ? "Close menu" : "Open menu");
    if (open) menu.querySelector("a")?.focus({ preventScroll: true }); else btn.focus({ preventScroll: true });
  };
  btn.addEventListener("click", () => set(menu.hidden));
  addEventListener("keydown", (e) => { if (e.key === "Escape" && !menu.hidden) set(false); });
  menu.addEventListener("click", (e) => { if (e.target.closest("a")) { menu.hidden = true; root.classList.remove("menu-open"); document.body.classList.remove("menu-open"); } });
})();

/* Menu: stagger order and hover preview */
(() => {
  const menu = document.getElementById("menu"); if (!menu) return;
  menu.querySelectorAll(".menu-work li").forEach((li, i) => li.style.setProperty("--i", i + 1));
  const more = menu.querySelector(".menu-more"); if (more) more.style.setProperty("--i", 14);
  const peek = menu.querySelector(".menu-peek"), img = peek && peek.querySelector("img");
  if (!img) return;
  const show = (a) => { if (img.getAttribute("src") !== a.dataset.cover) img.src = a.dataset.cover; peek.classList.add("is-on"); };
  menu.querySelectorAll("[data-cover]").forEach((a) => {
    a.addEventListener("mouseenter", () => show(a)); a.addEventListener("focus", () => show(a));
  });
  const btn = document.querySelector(".menu-btn"); let warmed = false;
  if (btn) btn.addEventListener("click", () => { if (warmed) return; warmed = true;
    menu.querySelectorAll("[data-cover]").forEach((a) => { new Image().src = a.dataset.cover; }); });
  menu.querySelector(".menu-work").addEventListener("mouseleave", () => peek.classList.remove("is-on"));
})();

/* Home cover: project images orbit the name on an ellipse; hover or focus pauses; reduced motion holds them still */
(() => {
  const stage = document.querySelector(".orbit-stage"); if (!stage) return;
  const orbs = [...stage.querySelectorAll(".orb")]; if (!orbs.length) return;
  const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
  let rx = 0, ry = 0, t = 0, paused = false, last = performance.now(), visible = true;
  const size = () => { const r = stage.getBoundingClientRect(), o = orbs[0].offsetWidth;
    rx = Math.min(r.width / 2 - o / 2 - 4, r.width * 0.44); ry = r.height / 2 - o * 0.625 - 2; };
  const place = () => { const n = orbs.length;
    orbs.forEach((el, i) => { const a = t + (i / n) * Math.PI * 2;
      const x = Math.cos(a) * rx, y = Math.sin(a) * ry, d = (Math.sin(a) + 1) / 2;
      el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`; el.style.opacity = (0.45 + 0.55 * d).toFixed(3); }); };
  size(); place(); addEventListener("resize", () => { size(); place(); });
  if (still) return;
  stage.addEventListener("mouseover", (e) => { if (e.target.closest(".orb")) paused = true; });
  stage.addEventListener("mouseout", (e) => { if (e.target.closest(".orb")) paused = false; });
  stage.addEventListener("focusin", () => { paused = true; }); stage.addEventListener("focusout", () => { paused = false; });
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(stage);
  const tick = (now) => { const dt = Math.min(now - last, 50); last = now;
    if (!paused && visible && !document.hidden) { t += dt * 0.00007; place(); } requestAnimationFrame(tick); };
  requestAnimationFrame(tick);
})();
