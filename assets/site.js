/* Everything on the site reads without this file. It adds the dose slider, the guessing, the filter and the theme switch. */
(() => {
  const root = document.documentElement, $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // theme
  $(".theme")?.addEventListener("click", e => {
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    const set = () => { root.dataset.theme = dark ? "light" : "dark"; try { localStorage.setItem("ms-theme", root.dataset.theme); } catch {} };
    if (calm || !document.startViewTransition) return set();
    const b = e.currentTarget.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2;
    document.startViewTransition(set).ready.then(() => root.animate(
      { clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y))}px at ${x}px ${y}px)`] },
      { duration: 420, easing: "cubic-bezier(.3,0,.2,1)", pseudoElement: "::view-transition-new(root)" })).catch(() => {});
  });

  // menu
  const menu = $(".menu"), nav = menu?.parentElement;
  const open = on => { nav.classList.toggle("open", on); menu.setAttribute("aria-expanded", on); };
  menu?.addEventListener("click", () => open(!nav.classList.contains("open")));
  nav?.addEventListener("click", e => e.target.closest("a") && open(false));
  nav?.addEventListener("keydown", e => { if (e.key === "Escape" && nav.classList.contains("open")) { open(false); menu.focus(); } });

  // the plate: each well has its own tolerance, as a log10 dose
  const dose = $("#dose");
  if (dose) {
    const wells = $$(".wells circle").map(c => [c, +c.dataset.t]), says = $("#plate-says"), max = +dose.max;
    const show = step => {
      let n = 0;
      for (const [c, t] of wells) {
        const v = step === 0 ? 1 : 1 / (1 + 10 ** ((-0.1 + step * 0.2 - t) * 1.8));
        if (v >= 0.5) n++;
        c.style.setProperty("--v", v.toFixed(2));
      }
      says.textContent = step === 0 ? `No drug: all ${wells.length} wells are alive.` : step === max ? `At the top dose, ${n} of ${wells.length} wells are still alive.` : `At dose ${step} of ${max}, ${n} of ${wells.length} wells are still alive.`;
      dose.setAttribute("aria-valuetext", step === 0 ? "no drug" : `dose ${step} of ${max}, ${n} of ${wells.length} wells alive`);
    };
    let timer = 0;
    const stop = () => clearInterval(timer);
    dose.addEventListener("input", () => { stop(); show(+dose.value); });
    dose.addEventListener("pointerdown", stop);
    if (!calm) { // one run on load, from no drug to the top dose
      let s = 0;
      dose.value = 0; show(0);
      timer = setInterval(() => { s++; dose.value = s; show(s); if (s >= max) stop(); }, 190);
    }
    says.setAttribute("aria-live", "off");
  }

  // questions
  const KEY = "ms-answers";
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(KEY)) || {}; } catch {}
  const store = () => { try { localStorage.setItem(KEY, JSON.stringify(saved)); } catch {} };
  const questions = $$(".question"), progress = $(".progress"), done = $(".done");

  const count = () => {
    if (!progress) return;
    const n = questions.filter(q => q.classList.contains("answered")).length;
    progress.textContent = n ? `${n} of ${questions.length} answered` : "";
    done.hidden = n < questions.length;
  };
  const answer = (q, guess, fresh) => {
    const v = $(".verdict", q), range = $("input[type=range]", q);
    q.classList.add("answered"); q.classList.toggle("fresh", fresh);
    if (range) {
      range.disabled = true;
      if (guess !== null) {
        const off = 95 - guess;
        range.value = guess; range.dispatchEvent(new Event("input"));
        v.textContent = Math.abs(off) <= 5 ? `You said ${guess}%. Right: about 95% was out after one hour.` : `You said ${guess}%. It was about 95%.`;
      } else $(".guess", q).setAttribute("hidden", "");
      $(".release", q).removeAttribute("aria-hidden");
    } else {
      $$("input", q).forEach(i => { i.disabled = true; i.checked = i.value === guess; });
      if (guess !== null) v.textContent = guess === v.dataset.right ? v.dataset.yes : v.dataset.no;
    }
    if (fresh) { saved[q.dataset.q] = guess; store(); const a = $(".answer", q); a.focus({ preventScroll: true }); a.scrollIntoView({ block: "nearest", behavior: calm ? "auto" : "smooth" }); }
    count();
  };
  for (const q of questions) {
    const form = $("form", q), range = $("input[type=range]", q);
    if (range) {
      const out = $("output", q), g = $(".guess", q), sync = () => {
        const y = 300 - range.value * 2.7;
        out.textContent = range.value + "%"; range.setAttribute("aria-valuetext", range.value + " percent");
        $("circle", g).setAttribute("cy", y); $("text", g).setAttribute("y", y + 6);
      };
      g.removeAttribute("hidden"); $(".release", q).setAttribute("aria-hidden", "true"); // the label gives the answer away
      range.addEventListener("input", sync); sync();
      $$(".step", q).forEach(b => b.addEventListener("click", () => { if (!range.disabled) { range.value = +range.value + +b.dataset.step; sync(); } }));
    }
    form.addEventListener("submit", e => { e.preventDefault(); answer(q, range ? +range.value : $("input:checked", q).value, true); });
    $(".skip-guess", q).addEventListener("click", () => answer(q, null, true));
    if (q.dataset.q in saved) answer(q, saved[q.dataset.q], false);
  }
  count();
  $(".again")?.addEventListener("click", () => { saved = {}; store(); location.hash = ""; scrollTo(0, 0); location.reload(); });

  // publications filter
  const filter = $(".filter");
  if (filter) {
    const papers = $$(".paper"), status = $(".count");
    const apply = () => {
      const f = $("input:checked", filter).value; let n = 0;
      for (const p of papers) { p.hidden = f !== "all" && !p.dataset.tags.split(" ").includes(f); n += !p.hidden; }
      $$(".year").forEach(y => { y.hidden = !$(".paper:not([hidden])", y); });
      status.textContent = f === "all" ? `Showing all ${papers.length} papers` : `Showing ${n} of ${papers.length} papers`;
    };
    filter.addEventListener("change", apply); filter.addEventListener("submit", e => e.preventDefault()); apply();
  }
})();
