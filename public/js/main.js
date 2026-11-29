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

const year = document.getElementById("year");
if (year) year.textContent = new Date().getFullYear();
