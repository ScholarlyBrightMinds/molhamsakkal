#!/usr/bin/env python3
"""Build every page of the site from content/*.json and data/serpapi/*.json.

Run: python3 build_site.py          (standard library only)
The weekly workflow runs it after the citation counts are refreshed.
Words live in content/site.json, content/papers.json and in this file's page functions.
"""
import html
import json
import math
import random
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = json.loads((ROOT / "content/site.json").read_text(encoding="utf-8"))
URL, NAME, EMAIL, LINKS = SITE["url"], SITE["name"], SITE["email"], SITE["links"]
E = html.escape
CV_PDF = "Molham-Sakkal-CV.pdf"


# ── papers ────────────────────────────────────────────────────────────────
def load_papers():
    notes = {k: v for k, v in json.loads((ROOT / "content/papers.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    live = json.loads((ROOT / "data/serpapi/serpapi.json").read_text(encoding="utf-8"))
    cites = {}
    out = []
    for p in live:
        doi = re.sub(r"^https?://(dx\.)?doi\.org/", "", (p.get("link") or "")).lower()
        cites[doi] = int(p.get("cited_by") or 0)
        if doi and doi not in notes:  # found by the weekly job, not described yet
            venue = re.sub(r",\s*\d{4}$", "", p.get("venue") or "")
            out.append(dict(doi=doi, title=p["title"], authors=p.get("authors", ""), venue=venue, year=int(p.get("year") or 0),
                            ref="", role="co-author", topics=[], open=False, summary="", part=""))
    out += [dict(doi=d, **n) for d, n in notes.items()]
    for i, p in enumerate(out):
        p["cites"] = cites.get(p["doi"], 0)
        p["n"] = i
    out.sort(key=lambda p: (-p["year"], p["n"]))
    return out


PAPERS = load_papers()
BY_DOI = {p["doi"]: p for p in PAPERS}
METRICS = json.loads((ROOT / "data/serpapi/metrics.json").read_text(encoding="utf-8"))
CITES, HINDEX = METRICS["total_citations"], METRICS["h_index"]
UPDATED = datetime.fromisoformat(METRICS["last_updated"].replace("Z", "+00:00"))
UPDATED_TXT = f"{UPDATED.day} {UPDATED:%B %Y}"
FIRST, COFIRST = (sum(p["role"] == r for p in PAPERS) for r in ("first", "co-first"))
LEAD = FIRST + COFIRST
REVIEWS = sum("review" in p["topics"] for p in PAPERS)
SPLIT = f"{len(PAPERS) - REVIEWS} studies and {REVIEWS} reviews"

ERK5, TABLET, SURVEY, PLOS = "10.3390/molecules30214181", "10.3390/ph17030271", "10.1007/s00520-026-10389-4", "10.1371/journal.pone.0350628"
CCBY = '<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>'


def doi_link(doi, text):
    return f'<a href="https://doi.org/{E(doi)}">{text}</a>'


def me(authors):
    return re.sub(r"(Sakkal MM?)(†?)", r"<b>\1</b>\2", E(authors))


# ── the plate on the first screen ─────────────────────────────────────────
STEPS = 12          # dose slider positions after "no drug"
SHOWN = 12          # dose drawn in the static page


def log_dose(step):
    return -0.1 + step * 0.2


def alive(tol, step):
    return 1.0 if step == 0 else 1 / (1 + 10 ** ((log_dose(step) - tol) * 1.8))


def plate():
    """96 wells. Each has its own tolerance (log10 dose that halves the signal). Seeded, so every build is the same."""
    rnd = random.Random(11)
    survivors = {(1, 2), (2, 9), (3, 5), (4, 10), (5, 1), (6, 7), (6, 4)}
    wells, n = [], 0
    for r in range(8):
        for c in range(12):
            tol = rnd.uniform(2.75, 3.1) if (r, c) in survivors else min(max(rnd.gauss(1.05, 0.36), 0.2), 1.75)
            v = alive(tol, SHOWN)
            n += v >= 0.5
            wells.append(f'<circle cx="{102 + c * 90}" cy="{92 + r * 89}" r="37" data-t="{tol:.2f}" style="--v:{v:.2f}"/>')
    cols = "".join(f'<text x="{102 + c * 90}" y="38">{c + 1}</text>' for c in range(12))
    rows = "".join(f'<text x="32" y="{100 + r * 89}">{"ABCDEFGH"[r]}</text>' for r in range(8))
    return n, f'''<svg class="plate" viewBox="0 0 1150 780" aria-hidden="true" focusable="false">
      <path class="body" d="M34 4H1114L1146 36V744L1114 776H34Q4 776 4 746V34Q4 4 34 4Z"/><g class="plate-labels">{cols}{rows}</g><g class="wells">{"".join(wells)}</g></svg>'''


# ── release curves, read from Figure 3 of the 2024 tablet paper ───────────
BRAND = [0, 15, 23, 33, 43, 52, 62, 70, 76, 84, 92, 97, 100]
GENERIC = [0, 95, 99, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100]


def release_chart(cls="", guess=False):
    x, y = lambda h: 56 + h * 44, lambda v: 300 - v * 2.7
    path = lambda d: "M" + " L".join(f"{x(i)},{y(v):.1f}" for i, v in enumerate(d))
    grid = "".join(f'<line class="grid" x1="56" x2="584" y1="{y(v):.0f}" y2="{y(v):.0f}"/><text class="tick" x="46" y="{y(v) + 5:.0f}" text-anchor="end">{v}%</text>' for v in (0, 50, 100))
    hours = "".join(f'<text class="tick" x="{x(h)}" y="326" text-anchor="middle">{h} h</text>' for h in (0, 2, 4, 6, 8, 10, 12))
    g = f'<g class="guess" hidden><circle cx="{x(1)}" cy="{y(10):.0f}" r="10"/><text x="{x(1) + 18}" y="{y(10) + 6:.0f}">your guess</text></g>' if guess else ""
    return f'''<svg class="release {cls}" viewBox="-22 0 642 340" role="img" aria-label="Drug released over 12 hours in water. The generic tablet had released about 95 percent after 1 hour. The branded tablet released about 15 percent after 1 hour and reached 100 percent at 12 hours.">
      {grid}{hours}<path class="line generic" pathLength="1" d="{path(GENERIC)}"/><path class="line brand" pathLength="1" d="{path(BRAND)}"/>
      <circle class="dot generic" cx="{x(1)}" cy="{y(95):.0f}" r="7"/><circle class="dot brand" cx="{x(1)}" cy="{y(15):.0f}" r="7"/>
      <text class="name generic" x="{x(2.2):.0f}" y="{y(100) + 26:.0f}">generic tablet</text><text class="name brand" x="{x(6.1):.0f}" y="{y(54):.0f}">branded tablet</text>{g}</svg>'''


# ── questions ─────────────────────────────────────────────────────────────
def paper_note(doi):
    p = BY_DOI[doi]
    part = f' My part: {p["part"][0].lower() + p["part"][1:]}.' if p["part"] else ""
    return f'<p class="source">From {doi_link(doi, E(p["title"]))}, {E(p["venue"])}, {p["year"]}.{E(part)}</p>'


def q_tablet(level="h2"):
    return f'''<article class="question" id="q-tablet" data-q="tablet">
  <form class="ask">
    <{level}>This tablet should last 12 hours. How much of its drug is out after one?</{level}>
    <p>Theophylline opens the airways. Too much at once can be dangerous, so it is sold in slow-release tablets. We put a generic one in water and measured.</p>
    <div class="dial">
      <button type="button" class="step" data-step="-5" aria-label="5 percent less">&minus;</button>
      <input type="range" min="0" max="100" step="5" value="10" aria-label="Your guess, in percent of the drug released after one hour" aria-valuetext="10 percent">
      <button type="button" class="step" data-step="5" aria-label="5 percent more">+</button>
      <output>10%</output>
    </div>
    <button class="btn" type="submit">Lock my guess</button> <button class="skip-guess" type="button">Just show me</button>
  </form>
  <figure class="live">{release_chart(guess=True)}<figcaption>Drug released over 12 hours</figcaption></figure>
  <div class="answer" tabindex="-1">
    <p class="verdict">About 95% was out after one hour.</p>
    <p>The branded tablet had let go of about 15%, and it kept going for the full 12 hours. The two tablets used different grades of polymer and different hydration forms of the drug.</p>
    <p class="small">Curves read from Figure 3 of the paper, average of 3 tablets in water.</p>
    {paper_note(TABLET)}
  </div>
</article>'''


def scratch_row(key, label, notes):
    figs = "".join(f'<figure><img src="assets/img/scratch-{key}-{h}.webp" width="720" height="400" loading="lazy" alt="{E(alt)}"><figcaption>{h} h: {E(txt)}</figcaption></figure>' for h, txt, alt in notes)
    return f'<div class="strip"><h3>{label}</h3><div class="frames">{figs}</div></div>'


def q_scratch():
    a = scratch_row("a", "Solvent only", [(24, "narrower", "Microscope image. The scratch is much narrower and closes towards the bottom."), (48, "closed", "Microscope image. Cells cover the whole field and no gap is left."), (72, "closed", "Microscope image. Cells cover the whole field.")])
    b = scratch_row("b", "With the compound, 50 µM", [(24, "open", "Microscope image. The scratch is still open from top to bottom."), (48, "open", "Microscope image. The scratch is a little narrower and still open from top to bottom."), (72, "still open", "Microscope image. The scratch is still open after three days.")])
    return f'''<article class="question" id="q-scratch" data-q="scratch">
  <form class="ask">
    <h2>Two layers of lung cancer cells, one scratch through each. Which one do you want to stay open?</h2>
    <p>One well gets a compound meant to block ERK5, a protein that helps these cells grow and move. The other gets only the solvent. Then we wait three days.</p>
    <div class="pair">
      <figure><img src="assets/img/scratch-a-0.webp" width="720" height="400" alt="Microscope image at 0 hours, solvent only. A clear strip without cells runs from top to bottom."><figcaption>Solvent only, 0 h</figcaption></figure>
      <figure><img src="assets/img/scratch-b-0.webp" width="720" height="400" alt="Microscope image at 0 hours, with the compound. A clear strip without cells runs from top to bottom."><figcaption>With the compound, 0 h</figcaption></figure>
    </div>
    <fieldset><legend>Your pick</legend>
      <label><input type="radio" name="scratch" value="b" required> The one with the compound</label>
      <label><input type="radio" name="scratch" value="a"> The one with solvent only</label>
    </fieldset>
    <button class="btn" type="submit">Lock my answer</button> <button class="skip-guess" type="button">Just show me</button>
  </form>
  <div class="answer" tabindex="-1">
    <p class="verdict" data-right="b" data-yes="Yes. The treated scratch should stay open, and it did." data-no="It is the other way round. You want the treated scratch to stay open, and it did.">You want the treated scratch to stay open, and it did.</p>
    <p>A gap that closes sounds like good news. Here it means cancer cells moved or grew into it. At this dose the compound also slows growth, so the scratch alone cannot tell the two apart. That is why it is read next to other tests.</p>
    {a}{b}
    <p class="small">Real images of A549 cells, compound STK300222. The red dashed lines were drawn by the authors to mark the edge of the scratch. Cropped from Figure 3b, {CCBY}.</p>
    {paper_note(ERK5)}
  </div>
</article>'''


def q_survey():
    return f'''<article class="question" id="q-survey" data-q="survey">
  <form class="ask">
    <h2>Does having been close to cancer change how people feel about AI in its treatment?</h2>
    <p>We asked 413 adults in Abu Dhabi whether they would accept treatment planned with the help of AI. Some had personal experience of cancer. Some had none.</p>
    <fieldset><legend>Your pick</legend>
      <label><input type="radio" name="survey" value="more" required> They accept it more</label>
      <label><input type="radio" name="survey" value="less"> They accept it less</label>
      <label><input type="radio" name="survey" value="same"> No clear difference</label>
    </fieldset>
    <button class="btn" type="submit">Lock my answer</button> <button class="skip-guess" type="button">Just show me</button>
  </form>
  <div class="answer" tabindex="-1">
    <p class="verdict" data-right="same" data-yes="Yes. The survey found no clear difference." data-no="The survey found no clear difference.">The survey found no clear difference.</p>
    <p>It found no clear link with education either. What did go with acceptance was how well people already knew AI. Those who knew it less worried more about accuracy, safety, cost and privacy.</p>
    <p class="small">The survey reached people who are active online, so it does not speak for everyone in Abu Dhabi. No clear link in 413 people is also not proof that there is none.</p>
    {paper_note(SURVEY)}
  </div>
</article>'''


# ── shared page shell ─────────────────────────────────────────────────────
NAV = [("research.html", "Research"), ("publications.html", "Publications"), ("questions.html", "Three questions"), ("about.html", "CV")]
SUN = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z"/></svg>'


def person():
    return {"@type": "Person", "@id": URL + "#person", "name": NAME, "alternateName": [SITE["full_name"], "Sakkal M", "Mohammad M. Sakkal"],
            "givenName": "Molham", "familyName": "Sakkal", "url": URL, "image": URL + "assets/img/molham-photo.jpg", "email": "mailto:" + EMAIL,
            "jobTitle": "Research and Lab Supervisor", "worksFor": {"@type": "CollegeOrUniversity", "name": "Al Ain University", "url": "https://aau.ac.ae/"},
            "alumniOf": {"@type": "CollegeOrUniversity", "name": "Al Ain University"},
            "address": {"@type": "PostalAddress", "addressLocality": "Abu Dhabi", "addressCountry": "AE"},
            "knowsAbout": ["Cancer cell biology", "Chemotherapy resistance", "Cancer metabolism", "Bioinformatics", "Drug delivery"],
            "knowsLanguage": ["ar", "en", "de"], "sameAs": [*LINKS.values(), "https://openalex.org/A5072660555"],
            "memberOf": {"@type": "Organization", "name": "Scholarly Bright Minds", "url": "https://scholarlybrightminds.github.io/"}}


def mailto(subject):
    return f"mailto:{EMAIL}?subject=" + subject.replace(" ", "%20")


def contact():
    a = SITE["availability"]
    return f'''<section class="contact" id="contact"><div class="wrap">
  <h2>{E(a["heading"])}</h2><p class="lede">{E(a["text"])}</p>
  <p class="actions"><a class="btn" href="mailto:{EMAIL}">Write to me</a><a class="btn quiet" href="{CV_PDF}">Download my CV (PDF)</a></p>
  <ul class="links"><li><a href="mailto:{EMAIL}">{EMAIL}</a></li><li><a href="{LINKS['linkedin']}">LinkedIn</a></li><li><a href="{E(LINKS['scholar'])}">Google Scholar</a></li><li><a href="{LINKS['scopus']}">Scopus</a></li><li><a href="{LINKS['orcid']}">ORCID</a></li></ul>
</div></section>'''


def page(fname, title, desc, body, schema=None, cls=""):
    nav = "".join(f'<li><a href="{h}"{" aria-current=page" if h == fname else ""}>{t}</a></li>' for h, t in NAV)
    canon = URL + ("" if fname == "index.html" else fname)
    graph = {"@context": "https://schema.org", "@graph": [person(), *(schema or [])]}
    head_extra = '<link rel="preload" as="font" type="font/woff2" href="assets/fonts/archivo.woff2" crossorigin>'
    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{canon}">
<meta name="theme-color" content="#f7d63e">
<meta property="og:type" content="{'profile' if fname == 'index.html' else 'website'}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{URL}assets/img/share.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="A 96-well plate on yellow with a few purple wells, and the name Molham Sakkal">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="assets/img/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="assets/img/icon-180.png">
{head_extra}
<link rel="stylesheet" href="assets/site.css">
<script>(function(d){{d.classList.add("js");try{{var t=localStorage.getItem("ms-theme");if(t)d.dataset.theme=t}}catch(e){{}}}})(document.documentElement)</script>
<script src="assets/site.js" defer></script>
<script type="application/ld+json">{json.dumps(graph, ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>
</head>
<body class="{cls}">
<a class="skip" href="#main">Skip to the content</a>
<header class="top"><div class="wrap">
  <a class="brand" href="index.html">{NAME}</a>
  <nav aria-label="Pages"><button class="menu" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
  <ul id="menu">{nav}<li><a href="#contact">Contact</a></li></ul></nav>
  <button class="theme" type="button" aria-label="Switch between light and dark">{SUN}</button>
</div></header>
<main id="main">
{body}
</main>
{contact()}
<footer class="foot"><div class="wrap"><p>{NAME}, Abu Dhabi. Part of <a href="https://scholarlybrightminds.github.io/">Scholarly Bright Minds</a>.</p><p>Citation counts from OpenAlex, Crossref and Semantic Scholar, {UPDATED_TXT}.</p></div></footer>
</body>
</html>
'''
    (ROOT / fname).write_text(doc, encoding="utf-8")


# ── pages ─────────────────────────────────────────────────────────────────
def paper_row(p, level="h3"):
    role = {"first": "First author", "co-first": "Co-first author"}.get(p["role"], "")
    bits = [f'<span class="role">{role}</span>' if role else "", f'<span>Cited {p["cites"]} time{"s" if p["cites"] != 1 else ""}</span>' if p["cites"] else "", "<span>Free to read</span>" if p["open"] else ""]
    summary = f'<p class="what">{E(p["summary"])}</p>' if p["summary"] else ""
    part = f'<p class="part">My part: {E(p["part"][0].lower() + p["part"][1:])}.</p>' if p["part"] else ""
    ref = f', {E(p["ref"])}' if p["ref"] else ""
    tags = " ".join(p["topics"] + (["lead"] if role else []))
    return f'''<li class="paper" data-tags="{tags}"><{level}>{doi_link(p["doi"], E(p["title"]))}</{level}>{summary}
<p class="by">{me(p["authors"])}. <cite>{E(p["venue"])}</cite> {p["year"]}{ref}.</p>{part}<p class="bits">{"".join(b for b in bits if b)}</p></li>'''


LINES = [("Lung", "A549, NCI-H292"), ("Breast", "MCF-7, MDA-MB-231, MDA-MB-468, SK-BR-3"), ("Pancreas", "PANC-1, MIA PaCa-2, Capan-1"), ("Control", "Fibroblasts")]
METHODS = [("Viability and death", "MTT, ROS assays, live-cell imaging on the Incucyte SX5 with fluorescent apoptosis and cytotoxicity assays"),
           ("Migration", "Wound-healing scratch assay"),
           ("Protein and RNA", "Western blot, protein extraction, BCA quantification, RNA extraction"),
           ("Metabolism", "Seahorse extracellular flux analysis, cold-methanol metabolite extraction"),
           ("Public cancer data", "UALCAN, Kaplan–Meier Plotter, cBioPortal, TIMER3, TISCH2, DGIdb, Open Targets, KEGG, Gene Ontology"),
           ("Drug delivery", "Controlled-release matrices, nanoformulation, cubosomes, dissolution testing, FTIR, DSC, TGA, XRD, SEM")]


def dl(rows):
    return "".join(f"<div><dt>{E(a)}</dt><dd>{b}</dd></div>" for a, b in rows)


def home():
    n, svg = plate()
    selected = [PLOS, "10.1007/s44446-025-00046-y", "10.1016/j.compbiomed.2025.110156", "10.3390/polym16050643"]
    body = f'''<section class="hero"><div class="wrap hero-grid">
  <div class="hero-top">
    <div class="id"><img src="assets/img/molham-560.webp" width="560" height="538" alt="Portrait of Molham Sakkal" fetchpriority="high"><p><b>{NAME}</b>Research and Lab Supervisor, Al Ain University, Abu Dhabi</p></div>
    <h1>I test how cancer cells respond to treatment</h1>
  </div>
  <div class="bench">
    {svg}
    <div class="dose"><label for="dose">Raise the dose</label><input id="dose" type="range" min="0" max="{STEPS}" step="1" value="{SHOWN}" aria-describedby="plate-says"></div>
    <p id="plate-says" class="says">At the top dose, {n} of 96 wells are still alive.</p>
    <p class="key"><span class="k alive">Purple: cells alive</span><span class="k dead">Yellow: few left</span><span class="sim">This is a simulation. Picture each well grown from a different cell of one tumour.</span></p>
  </div>
  <div class="hero-rest">
    <p class="lede">I supervise a cell culture lab and work with a team at NYU Abu Dhabi on breast cancer that resists chemotherapy. I trained as a pharmacist first, so I also know how a drug gets out of its tablet.</p>
    <p class="actions"><a class="btn" href="{CV_PDF}">Download my CV (PDF)</a><a class="btn quiet" href="research.html">See the research</a></p>
  </div>
</div></section>

<section class="wrap facts"><h2>In short</h2><dl class="table">{dl([
        ("Now", "Research and Lab Supervisor at the Health and Biomedical Research Center, Al Ain University, since October 2024. Collaborative researcher at NYU Abu Dhabi since September 2026."),
        ("Trained in", "MSc in Pharmaceutical Sciences, GPA 3.94 of 4.00. BSc in Pharmacy. Licensed pharmacist in Abu Dhabi."),
        ("Published", f'<a href="publications.html">{len(PAPERS)} peer-reviewed papers</a>: {SPLIT}. First author on {FIRST}, co-first author on {COFIRST}.'),
        ("Teaches", "Advanced Biotechnology practicals, and research skills to 30 students."),
        ("Won", "First place, postgraduate poster competition, First AAU International Conference on Pharmacy and Biomedical Sciences, 2023.")])}</dl></section>

<section class="band"><div class="wrap">{q_tablet()}<p class="after"><a href="questions.html">Two more questions from my papers</a></p></div></section>

<section class="wrap work"><h2>What I work on</h2>
  <div class="area">
    <figure class="two"><img src="assets/img/scratch-a-48.webp" width="720" height="400" loading="lazy" alt="Microscope image. Untreated cancer cells have closed the scratch after 48 hours."><img src="assets/img/scratch-b-48.webp" width="720" height="400" loading="lazy" alt="Microscope image. Treated cancer cells have left the scratch open after 48 hours."><figcaption>Lung cancer cells 48 hours after a scratch. Solvent only on the left, with a compound on the right. {doi_link(ERK5, "Molecules, 2025")}, {CCBY}.</figcaption></figure>
    <div><h3>Cancer cells under treatment</h3><p>I treat lung, breast and pancreatic cancer cells with single drugs and combinations, then check three things: whether they live, whether they move and which proteins change. At NYU Abu Dhabi I contribute to a project on metabolism and chemotherapy resistance in breast cancer.</p></div>
  </div>
  <div class="area">
    <div><h3>Public cancer data before the experiment</h3><p>Thousands of tumours have already been measured. I use that data to ask which genes change, whether they go with survival, and whether a drug already exists. That helps decide what is worth testing on cells.</p><p>{doi_link(PLOS, "The PLOS ONE paper on metabolism in lung and breast cancer")} came out of this.</p></div>
    <figure class="heat"><img src="assets/img/metabolic-heatmap.webp" width="900" height="1217" loading="lazy" alt="Heat map of metabolic genes in lung adenocarcinoma, lung squamous cell carcinoma, breast cancer and metastatic tumours. Red means more active than normal, blue means less."><figcaption>Metabolic genes in four groups of tumours. Red is higher than normal, blue is lower. {doi_link(PLOS, "PLOS ONE, 2026")}, {CCBY}.</figcaption></figure>
  </div>
  <div class="area">
    <figure>{release_chart()}<figcaption>Two tablets of the same drug, both meant to last 12 hours. Redrawn from {doi_link(TABLET, "Pharmaceuticals, 2024")}.</figcaption></figure>
    <div><h3>Getting the drug out at the right speed</h3><p>My master's thesis was about tablets and capsules that release a drug slowly. I still use it: a compound that works on a plate still has to reach the body in the right amount.</p></div>
  </div>
</section>

<section class="wrap bench-list"><h2>At the bench</h2><div class="cols">
  <div><h3>Cells I have worked with</h3><dl class="table">{dl(LINES)}</dl></div>
  <div><h3>Methods</h3><dl class="table">{dl(METHODS)}</dl></div></div></section>

<section class="wrap picks"><h2>Four papers to start with</h2><ol class="papers">{"".join(paper_row(BY_DOI[d]) for d in selected)}</ol><p class="after"><a href="publications.html">All {len(PAPERS)} papers</a></p></section>'''
    page("index.html", f"{NAME}, cancer cell biology and drug delivery", "Molham Sakkal studies how cancer cells respond to treatment and why some survive. Research and Lab Supervisor at Al Ain University, Abu Dhabi, with 17 peer-reviewed papers.".replace("17", str(len(PAPERS))),
         body, [{"@type": "ProfilePage", "@id": URL + "#profilepage", "url": URL, "name": f"{NAME}, researcher", "dateModified": f"{UPDATED:%Y-%m-%d}", "mainEntity": {"@id": URL + "#person"}}], "home")


def research():
    body = f'''<section class="wrap intro"><h1>I want to know why some cancer cells survive a treatment that kills the rest</h1>
<p class="lede">I come at it from three sides: living cells on a plate, public data from real tumours, and the way a drug is made and released.</p></section>

<section class="wrap chapter"><div><h2>Cancer cells under treatment</h2>
<p>I grow lung, breast and pancreatic cancer cells, with fibroblasts as the healthy control, and treat them with a single drug, a combination or a new formulation. Then I measure who is left.</p>
<p>No single test is enough. An MTT plate shows how active the cells are, which is close to how many are alive but not the same. So it is read next to a scratch assay, a Western blot and live imaging.</p>
<p>In the ERK5 study, the team screened 1.6 million compounds by computer, tested 40 on lung cancer cells and followed three. In the images from one of them, the scratch was still open after three days.</p>
<p>{doi_link(ERK5, "Read the ERK5 paper in Molecules")}, or {doi_link("10.2174/0115680096414298251201033358", "the study on CDK inhibitors in lung cancer")}.</p></div>
<figure><img src="assets/img/scratch-b-0.webp" width="720" height="400" loading="lazy" alt="Microscope image of a fresh scratch through a layer of lung cancer cells."><img src="assets/img/scratch-b-72.webp" width="720" height="400" loading="lazy" alt="Microscope image of the same treatment after 72 hours. The scratch is still open."><figcaption>A549 lung cancer cells with compound STK300222, at 0 and 72 hours. Cropped from Figure 3b, {CCBY}.</figcaption></figure></section>

<section class="wrap chapter"><div><h2>How resistant cells feed themselves</h2>
<p>Tumour cells can change how they make energy and building blocks. Since September 2026 I have contributed to a grant-funded project at NYU Abu Dhabi that looks at this in breast cancer, and at how it goes with resistance to chemotherapy.</p>
<p>My work there is cell culture and treatment, live imaging on the Incucyte, Seahorse runs, and extracting metabolites with cold methanol.</p>
<p>I have also worked on this with public data, as co-first author. We compared the metabolism of lung and breast cancers in public data and found a different pattern in each group. {doi_link(PLOS, "Read it in PLOS ONE")}.</p></div>
<figure class="heat"><img src="assets/img/metabolic-heatmap.webp" width="900" height="1217" loading="lazy" alt="Heat map of metabolic genes in four groups of tumours. Red means more active than normal, blue means less."><figcaption>Metabolic genes in lung adenocarcinoma, lung squamous cell carcinoma, breast cancer and metastatic tumours. Figure 2, {CCBY}.</figcaption></figure></section>

<section class="wrap chapter"><div><h2>Drugs that arrive at the right speed</h2>
<p>For my master's thesis I built a capsule that releases theophylline over 12 hours, from a wax, a gel-forming polymer and a surfactant. One recipe closely matched the approved product at every pH we tried.</p>
<p>The same questions come back in cancer. A drug has to reach the tumour, stay long enough and spare the rest of the body. I have reviewed nanoparticles that patients breathe in for lung cancer, and I have contributed to projects on nanoformulations and cubosomes.</p>
<p>{doi_link("10.3390/polym16050643", "The capsule, in Polymers")}. {doi_link("10.1007/s44446-025-00046-y", "The review of inhaled nanoparticles, in Saudi Pharmaceutical Journal")}.</p></div>
<figure>{release_chart()}<figcaption>Why it matters: two tablets of the same drug, both meant to last 12 hours. Redrawn from {doi_link(TABLET, "Pharmaceuticals, 2024")}.</figcaption></figure></section>

<section class="wrap" id="ongoing"><h2>What I am working on now</h2><p class="lede">Drug combinations and natural products in lung and breast cancer cells, metabolism in chemotherapy-resistant breast cancer, and studies of public cancer data. Results appear on the <a href="publications.html">publications page</a> once they are peer reviewed.</p></section>'''
    page("research.html", f"Research, {NAME}", "How Molham Sakkal studies cancer cells that survive treatment: cell assays, public tumour data, cancer metabolism and drug delivery.", body)


def publications():
    years = sorted({p["year"] for p in PAPERS}, reverse=True)
    groups = "".join(f'<section class="year"><h2>{y}</h2><ol class="papers">{"".join(paper_row(p) for p in PAPERS if p["year"] == y)}</ol></section>' for y in years)
    filters = [("all", "All"), ("lead", "First or co-first author"), ("cancer", "Cancer"), ("delivery", "Drug delivery"), ("data", "Data and AI"), ("review", "Reviews")]
    btns = "".join(f'<label><input type="radio" name="f" value="{k}"{" checked" if k == "all" else ""}><span>{t}</span></label>' for k, t in filters)
    body = f'''<section class="wrap intro"><h1>{len(PAPERS)} papers, in plain words</h1>
<p class="lede">{SPLIT[0].upper() + SPLIT[1:]}. I am first author on {FIRST} and co-first author on {COFIRST}. "My part" is taken from the contribution statement printed in the paper, where there is one.</p>
<p class="small">Cited {CITES} times, h-index {HINDEX}. Each paper's count is the highest reported by OpenAlex, Crossref or Semantic Scholar, checked {UPDATED_TXT}. <a href="{E(LINKS['scholar'])}">Google Scholar</a> and <a href="{LINKS['scopus']}">Scopus</a> count a little differently.</p></section>
<form class="wrap filter" aria-label="Filter the papers"><fieldset><legend class="vh">Show</legend>{btns}</fieldset><p class="count" role="status"></p></form>
<div class="wrap years">{groups}<p class="small">† These authors share first authorship.</p></div>'''
    items = [{"@type": "ScholarlyArticle", "headline": p["title"], "author": [{"@type": "Person", "name": a.strip().rstrip("†")} for a in p["authors"].split(",")], "isPartOf": {"@type": "Periodical", "name": p["venue"]},
              "datePublished": str(p["year"]), "sameAs": "https://doi.org/" + p["doi"], "identifier": {"@type": "PropertyValue", "propertyID": "DOI", "value": p["doi"]}} for p in PAPERS]
    page("publications.html", f"Publications, {NAME}", f"{len(PAPERS)} peer-reviewed papers by Molham Sakkal on cancer biology, drug delivery and data, each with a plain summary.", body,
         [{"@type": "CollectionPage", "url": URL + "publications.html", "name": f"Publications, {NAME}", "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": it} for i, it in enumerate(items)]}}])


def questions():
    body = f'''<section class="wrap intro"><h1>Guess first, then see the data</h1>
<p class="lede">Three questions, under a minute each. Every answer is a result from a paper I worked on.</p>
<p class="progress" role="status" data-total="3"></p></section>
<div class="wrap questions">{q_tablet()}{q_scratch()}{q_survey()}</div>
<section class="wrap done" hidden><h2>That was the main result of three papers</h2><p>If one of them made you curious, the links go to the papers, and I am happy to talk about any of it.</p><p class="actions"><a class="btn" href="{mailto("A question about your research")}">Write to me</a><button class="btn quiet again" type="button">Start again</button></p></section>'''
    page("questions.html", f"Three questions from my papers, {NAME}", "Guess first, then see the data. Three short questions on slow-release tablets, cancer cells that crawl, and AI in cancer care.", body)


JOBS = [("October 2024 to now", "Research and Lab Supervisor", "Health and Biomedical Research Center, Al Ain University, Abu Dhabi",
         ["Test anticancer compounds, combinations and formulations on lung and breast cancer cells: culture, MTT, scratch and ROS assays, Western blot, RNA extraction.",
          "Analyse gene expression, survival, biomarkers and pathways in public cancer data. One co-first-author paper so far.",
          "Contribute to planning, analysis, figures and writing across about 35 research projects.",
          "Teach Advanced Biotechnology practicals and train 30 students in research skills, safety and reporting.",
          "Coordinate the daily work of the centre and its cell culture lab."]),
        ("September 2026 to now", "Collaborative Researcher", "New York University Abu Dhabi",
         ["Grant-funded project on metabolic reprogramming and chemotherapy resistance in breast cancer.",
          "Cell culture, drug treatment and live-cell imaging on the Incucyte SX5, with fluorescent assays for cell death.",
          "Cold-methanol metabolite extraction, BCA protein quantification and Seahorse flux analysis."]),
        ("October to December 2025", "External Research Intern", "New York University Abu Dhabi, with Dr Mostafa Khair", ["Eight weeks of RNA extraction, Western blotting and MTT assays on treated cancer cells."]),
        ("July 2024 to January 2025", "Pharmacy Intern", "Al Thiqa Pharmacy, UAE", ["Prescriptions, dispensing and patient counselling."]),
        ("January 2022 to January 2024", "Laboratory and Research Assistant", "College of Pharmacy, Al Ain University",
         ["Dissolution testing and sample characterisation (SEM, XRD, FTIR, DSC, TGA), contributing to five papers in 2023 and 2024.", "Helped teach MSc and undergraduate labs."]),
        ("June to December 2021", "Pharmacy and industry training", "Burjeel Medical City, ADCAN Pharma and Burjeel pharmacies, UAE", ["Clinical, retail and manufacturing placements."])]


def about():
    jobs = "".join(f'<li><p class="when">{a}</p><div><h3>{b}</h3><p class="where">{c}</p><ul>{"".join(f"<li>{x}</li>" for x in d)}</ul></div></li>' for a, b, c, d in JOBS)
    body = f'''<section class="wrap intro cv-top"><img src="assets/img/molham-560.webp" width="560" height="538" alt="Portrait of Molham Sakkal"><div><h1>{SITE["full_name"]}</h1>
<p class="lede">Cancer biology researcher with four years in the lab, an MSc in Pharmaceutical Sciences and {len(PAPERS)} peer-reviewed papers. I test how cancer cells answer to treatment, and I use public tumour data to decide what to test next.</p>
<p class="actions"><a class="btn" href="{CV_PDF}">Download as PDF</a><a class="btn quiet" href="mailto:{EMAIL}">Email me</a></p>
<p class="print-only">{EMAIL}. {URL}</p></div></section>
<section class="wrap cv"><h2>Experience</h2><ol class="jobs">{jobs}</ol></section>
<section class="wrap cv"><h2>Education</h2><dl class="table">{dl([
        ("2022 to 2024", "<b>MSc in Pharmaceutical Sciences</b>, Al Ain University. GPA 3.94 of 4.00, on a Postgraduate Research Scholarship. Thesis: a controlled-release system for a BCS Class I drug in a poloxamer-based matrix."),
        ("2016 to 2021", "<b>BSc in Pharmacy</b>, Al Ain University. GPA 3.63 of 4.00, honour student."),
        ("Licence", "Department of Health licensed pharmacist, Abu Dhabi."),
        ("Languages", "Arabic (native), English (IELTS 7.0), German (A1, Goethe-Institut).")])}</dl></section>
<section class="wrap cv bench-list"><h2>Skills</h2><div class="cols"><div><h3>Cell lines</h3><dl class="table">{dl(LINES)}</dl></div><div><h3>Methods</h3><dl class="table">{dl(METHODS + [("Analysis and writing", "GraphPad Prism, Excel, scientific figures, manuscripts"), ("Lab", "Training students, safety, coordinating a shared cell culture lab")])}</dl></div></div></section>
<section class="wrap cv"><h2>Awards</h2><dl class="table">{dl([
        ("2023", "First place, postgraduate poster competition, First AAU International Conference on Pharmacy and Biomedical Sciences."),
        ("2022", "Postgraduate Research Scholarship Scheme, Al Ain University."),
        ("2018", "Honour student, BSc in Pharmacy, Al Ain University."),
        ("2014", "First place, scientific research category, Environmental Awareness Competition 13, Environment Agency – Abu Dhabi.")])}</dl></section>
<section class="wrap cv" id="conferences"><h2>Conferences</h2><dl class="table">{dl([
        ("2025", "Second AAU International Conference on Pharmacy and Biomedical Sciences. 10th UAE Graduate Students Research Conference, American University of Sharjah."),
        ("2024", "Second AAU Health and Biomedical Postgraduate Symposium."), ("2023", "Sharjah University Pharmacy Students Conference."),
        ("2022", "Ninth Undergraduate Research Competition."), ("2020", "DUPHAT.")])}</dl></section>
<section class="wrap cv"><h2>Service at Al Ain University</h2><dl class="table">{dl([
        ("2025 to 2026", "Curriculum Committee, member. Also 2020 to 2021."), ("2022 to 2024", "Student Activities Committee, coordinator."),
        ("2023", "Professional Development Committee, organiser."), ("2019 to 2020", "Research and Laboratories Committee, member."), ("2018 to 2020", "Pharmacy Student Council, member.")])}</dl></section>
<section class="wrap cv"><h2>Papers</h2><p><a href="publications.html">All {len(PAPERS)} papers with summaries</a>. {SPLIT[0].upper() + SPLIT[1:]}. First author on {FIRST}, co-first author on {COFIRST}. References on request.</p>
<ol class="print-only refs">{"".join(f'<li>{me(p["authors"])}. {E(p["title"])}. <cite>{E(p["venue"])}</cite>. {p["year"]}. doi:{E(p["doi"])}</li>' for p in PAPERS)}</ol></section>'''
    page("about.html", f"CV, {NAME}", "Experience, education, lab skills, awards and service of Molham Sakkal, cancer biology researcher in Abu Dhabi.", body, None, "cv-page")


def extras():
    for old, new in {"projects.html": "research.html#ongoing", "talks.html": "about.html#conferences", "arc.html": "about.html", "blog.html": "index.html", "contact.html": "index.html#contact"}.items():
        target = new.split("#")[0]
        (ROOT / old).write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>This page has moved</title><link rel="canonical" href="{URL}{"" if target == "index.html" else target}"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={new}"></head><body><p>This page has moved to <a href="{new}">{new}</a>.</p></body></html>\n', encoding="utf-8")
    (ROOT / "404.html").write_text(f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Page not found, {NAME}</title><meta name="robots" content="noindex"><link rel="stylesheet" href="/molhamsakkal/assets/site.css"></head><body><main class="wrap intro"><h1>There is no page at this address</h1><p class="lede">It may have moved when the site was rebuilt.</p><p class="actions"><a class="btn" href="/molhamsakkal/">Go to the home page</a></p></main></body></html>\n''', encoding="utf-8")
    day = f"{UPDATED:%Y-%m-%d}"
    urls = "".join(f"  <url><loc>{URL}{'' if p == 'index.html' else p}</loc><lastmod>{day}</lastmod></url>\n" for p in ("index.html", *[h for h, _ in NAV]))
    (ROOT / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', encoding="utf-8")


def check():
    """Stop the build, and so the weekly job, when a page is wrong."""
    bad = []
    pages = sorted(ROOT.glob("*.html"))
    ids = {p.name: set(re.findall(r'\bid="([^"]+)"', p.read_text(encoding="utf-8"))) for p in pages}
    for p in pages:
        t = p.read_text(encoding="utf-8")
        for ref in re.findall(r'(?:href|src)="([^"]+)"', t):
            if re.match(r"(https?:|mailto:|/molhamsakkal/)", ref):
                continue
            path, _, frag = ref.partition("#")
            if path and not (ROOT / path).exists():
                bad.append(f"{p.name}: {ref} does not exist")
            elif frag and frag not in ids.get(path or p.name, ()):
                bad.append(f"{p.name}: no #{frag} in {path or p.name}")
    for f in [*pages, *(ROOT / "data/serpapi").glob("*.json"), *(ROOT / "content").glob("*.json")]:
        mails = {m.lower() for m in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", f.read_text(encoding="utf-8"))} - {EMAIL.lower(), EMAIL.lower() + "."}
        if mails:
            bad.append(f"{f.name}: holds {len(mails)} email address(es) that are not Molham's")
    if f"Cited {CITES} times, h-index {HINDEX}" not in (ROOT / "publications.html").read_text(encoding="utf-8"):
        bad.append("publications.html does not show the counts in metrics.json")
    if bad:
        raise SystemExit("build stopped:\n  " + "\n  ".join(bad))


if __name__ == "__main__":
    assert len(PAPERS) >= 17 and math.isfinite(CITES), "paper data looks wrong, not writing pages"
    home(); research(); publications(); questions(); about(); extras(); check()
    for p in PAPERS:
        if not p["summary"]:
            print(f"note: {p['doi']} has no summary yet, add it to content/papers.json")
    print(f"built: {len(PAPERS)} papers, {LEAD} as first or co-first, {CITES} citations, h-index {HINDEX}")
