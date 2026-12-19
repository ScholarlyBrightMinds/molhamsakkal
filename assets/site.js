/* Everything on the site reads without this file. It adds the dose slider, the guessing, the filter and the theme switch. */
(() => {
  const root = document.documentElement, $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

  // run once when at least `part` of the element is on screen. Not at all with reduced motion
  function onView(el, run, part) {
    if (!el || calm || !("IntersectionObserver" in window)) return;
    const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); run(); } }, { threshold: part });
    io.observe(el);
  }

  // theme
  $(".theme")?.addEventListener("click", e => {
    const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    const set = () => { root.dataset.theme = dark ? "light" : "dark"; try { localStorage.setItem("ms-theme", root.dataset.theme); } catch {} };
    if (calm || !document.startViewTransition) return set();
    const b = e.currentTarget.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2;
    root.classList.add("wipe");
    const vt = document.startViewTransition(set);
    vt.finished.finally(() => root.classList.remove("wipe"));
    vt.ready.then(() => root.animate(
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
      says.textContent = `${n} of ${wells.length} wells alive`;
      dose.setAttribute("aria-valuetext", step === 0 ? "no drug" : `dose ${step} of ${max}, ${n} of ${wells.length} wells alive`);
    };
    let timer = 0;
    const stop = () => clearInterval(timer);
    dose.addEventListener("input", () => { stop(); show(+dose.value); });
    dose.addEventListener("pointerdown", stop);
    const run = () => { // no drug to top dose
      let s = 0;
      dose.value = 0; show(0);
      timer = setInterval(() => { s++; dose.value = s; show(s); if (s >= max) stop(); }, 200);
    };
    onView($(".bench"), run, 0.5);
  }

  // scratch images: 0, 24, 48, 72 h in order, once, then on request
  const lapse = $(".lapse");
  if (lapse) {
    const stacks = $$(".stack", lapse).map(s => $$("img", s)), out = $("output", lapse), again = $(".replay", lapse), hours = [0, 24, 48, 72];
    let timer = 0;
    const frame = i => { stacks.forEach(s => s.forEach((img, k) => img.classList.toggle("on", k <= i))); out.textContent = hours[i] + " h"; };
    const play = () => { clearInterval(timer); let i = 0; frame(0); timer = setInterval(() => { frame(++i); if (i === 3) clearInterval(timer); }, 1100); };
    again.hidden = false; again.addEventListener("click", play);
    onView(lapse, play, 0.5);
  }

  // curves draw and the heat map unrolls as they come into view
  $$("figure.curve,figure.heat,figure.cites").forEach(f => onView(f, () => f.classList.add("play"), 0.15));

  // paper and table rows below the first screen rise once. They stay visible if this never runs
  if (!calm && "IntersectionObserver" in window) {
    const io = new IntersectionObserver(es => {
      es.filter(e => e.isIntersecting).forEach((e, i) => {
        io.unobserve(e.target);
        e.target.animate([{ opacity: 0, transform: "translateY(14px)" }, { opacity: 1, transform: "none" }], { duration: 420, delay: [0, 50, 90, 120][Math.min(i, 3)], easing: "cubic-bezier(.23,1,.32,1)", fill: "backwards" });
      });
    });
    $$(".paper,.table>div,.jobs>li,.area h3,.area h3+p,.tech,.stats li,main section>h2").forEach(e => { if (e.getBoundingClientRect().top > innerHeight) io.observe(e); });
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
        v.textContent = Math.abs(off) <= 5 ? `Correct. Measured: about 95%.` : `Your answer: ${guess}%. Measured: about 95%.`;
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
    filter.addEventListener("change", () => { apply(); if (!calm) $$(".paper:not([hidden])").slice(0, 8).forEach(p => p.animate([{ opacity: 0, transform: "translateY(8px)" }, { opacity: 1, transform: "none" }], { duration: 220, easing: "cubic-bezier(.23,1,.32,1)" })); }); filter.addEventListener("submit", e => e.preventDefault()); apply();
  }
})();
