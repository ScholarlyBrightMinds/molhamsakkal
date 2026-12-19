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


def field():
    """Wells behind the portrait. They change from purple to yellow once, column by column."""
    rnd = random.Random(4)
    out = []
    for row in range(9):
        for c in range(8):
            alive = (row, c) in {(0, 6), (2, 1), (3, 7), (5, 0), (1, 3)}
            out.append(f'<circle cx="{50 + c * 100}" cy="{50 + row * 100}" r="36" class="{"alive" if alive else "gone"}" style="--d:{c * 130 + rnd.randrange(0, 260)}ms"/>')
    return f'<svg class="field" viewBox="0 0 800 900" preserveAspectRatio="xMidYMin slice" aria-hidden="true" focusable="false">{"".join(out)}</svg>'


# ── release curves, read from Figure 3 of the 2024 tablet paper ───────────
BRAND = [0, 15, 23, 33, 43, 52, 62, 70, 76, 84, 92, 97, 100]
GENERIC = [0, 95, 99, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100]


def release_chart(cls="", guess=False):
    x, y = lambda h: 56 + h * 44, lambda v: 300 - v * 2.7
    path = lambda d: "M" + " L".join(f"{x(i)},{y(v):.1f}" for i, v in enumerate(d))
    grid = "".join(f'<line class="grid" x1="56" x2="584" y1="{y(v):.0f}" y2="{y(v):.0f}"/><text class="tick" x="46" y="{y(v) + 5:.0f}" text-anchor="end">{v}%</text>' for v in (0, 50, 100))
    hours = "".join(f'<text class="tick" x="{x(h)}" y="326" text-anchor="middle">{h} h</text>' for h in (0, 2, 4, 6, 8, 10, 12))
    g = f'<g class="guess" hidden><circle cx="{x(1)}" cy="{y(10):.0f}" r="10"/><text x="{x(1) + 18}" y="{y(10) + 6:.0f}">your answer</text></g>' if guess else ""
    return f'''<svg class="release {cls}" viewBox="-22 0 642 340" role="img" aria-label="Drug released over 12 hours in water. The generic tablet had released about 95 percent after 1 hour. The branded tablet released about 15 percent after 1 hour and reached 100 percent at 12 hours.">
      {grid}{hours}<path class="line generic" pathLength="1" d="{path(GENERIC)}"/><path class="line brand" pathLength="1" d="{path(BRAND)}"/>
      <circle class="dot generic" cx="{x(1)}" cy="{y(95):.0f}" r="7"/><circle class="dot brand" cx="{x(1)}" cy="{y(15):.0f}" r="7"/>
      <text class="name generic" x="{x(2.2):.0f}" y="{y(100) + 26:.0f}">generic tablet</text><text class="name brand" x="{x(6.1):.0f}" y="{y(54):.0f}">branded tablet</text>{g}</svg>'''


# ── questions ─────────────────────────────────────────────────────────────
def paper_note(doi):
    p = BY_DOI[doi]
    part = f' Contribution: {p["part"][0].lower() + p["part"][1:]}.' if p["part"] else ""
    return f'<p class="source">Source: {doi_link(doi, E(p["title"]))}. {E(p["venue"])}, {p["year"]}.{E(part)}</p>'


def q_tablet(level="h2"):
    return f'''<article class="question" id="q-tablet" data-q="tablet">
  <form class="ask">
    <{level}>How much drug is released after one hour?</{level}>
    <p>A generic theophylline tablet is designed to release its drug over 12 hours. We tested it in water.</p>
    <div class="dial">
      <button type="button" class="step" data-step="-5" aria-label="5 percent less">&minus;</button>
      <input type="range" min="0" max="100" step="5" value="10" aria-label="Percent of the drug released after one hour" aria-valuetext="10 percent">
      <button type="button" class="step" data-step="5" aria-label="5 percent more">+</button>
      <output>10%</output>
    </div>
    <button class="btn" type="submit">Check answer</button> <button class="skip-guess" type="button">Show answer</button>
  </form>
  <figure class="live">{release_chart(guess=True)}<figcaption>Drug released over 12 hours</figcaption></figure>
  <div class="answer" tabindex="-1">
    <p class="verdict">Measured: about 95%</p>
    <p>The branded tablet released about 15% in the first hour and reached 100% at 12 hours. The two tablets contained different polymer grades and different hydration forms of the drug.</p>
    <p class="small">Values read from Figure 3 of the paper. Average of 3 tablets in water.</p>
    {paper_note(TABLET)}
  </div>
</article>'''


def scratch_row(key, label, notes):
    figs = "".join(f'<figure><img src="assets/img/scratch-{key}-{h}.webp" width="720" height="400" loading="lazy" alt="{E(alt)}"><figcaption>{h} h: {E(txt)}</figcaption></figure>' for h, txt, alt in notes)
    return f'<div class="strip"><h3>{label}</h3><div class="frames">{figs}</div></div>'


def q_scratch():
    a = scratch_row("a", "Solvent only", [(24, "narrower", "Microscope image. The scratch is much narrower and closes towards the bottom."), (48, "closed", "Microscope image. Cells cover the whole field and no gap is left."), (72, "closed", "Microscope image. Cells cover the whole field.")])
    b = scratch_row("b", "With the compound (50 µM)", [(24, "open", "Microscope image. The scratch is still open from top to bottom."), (48, "open", "Microscope image. The scratch is a little narrower and still open from top to bottom."), (72, "open", "Microscope image. The scratch is still open after three days.")])
    return f'''<article class="question" id="q-scratch" data-q="scratch">
  <form class="ask">
    <h2>Which scratch should stay open?</h2>
    <p>Both wells contain lung cancer cells with a scratch through the middle. One is treated with a compound designed to block ERK5, a protein involved in cell growth and movement. The other receives solvent only. The cells are followed for 72 hours.</p>
    <div class="pair">
      <figure><img src="assets/img/scratch-a-0.webp" width="720" height="400" alt="Microscope image at 0 hours, solvent only. A clear strip without cells runs from top to bottom."><figcaption>Solvent only, 0 h</figcaption></figure>
      <figure><img src="assets/img/scratch-b-0.webp" width="720" height="400" alt="Microscope image at 0 hours, with the compound. A clear strip without cells runs from top to bottom."><figcaption>With the compound, 0 h</figcaption></figure>
    </div>
    <fieldset><legend>Your answer</legend>
      <label><input type="radio" name="scratch" value="b" required> The treated scratch</label>
      <label><input type="radio" name="scratch" value="a"> The scratch with solvent only</label>
    </fieldset>
    <button class="btn" type="submit">Check answer</button> <button class="skip-guess" type="button">Show answer</button>
  </form>
  <div class="answer" tabindex="-1">
    <p class="verdict" data-right="b" data-yes="Correct. The treated scratch should stay open." data-no="Incorrect. The treated scratch should stay open.">The treated scratch should stay open.</p>
    <p>A closing gap means the cancer cells moved or grew into it. The compound also slows growth at this dose, so this assay alone cannot separate growth from migration.</p>
    {a}{b}
    <p class="small">A549 cells, compound STK300222. The red dashed lines were drawn by the authors. Cropped from Figure 3b, {CCBY}.</p>
    {paper_note(ERK5)}
  </div>
</article>'''


def q_survey():
    return f'''<article class="question" id="q-survey" data-q="survey">
  <form class="ask">
    <h2>Does personal experience of cancer change acceptance of AI in treatment?</h2>
    <p>We asked 413 adults in Abu Dhabi if they would accept cancer treatment planned with the help of AI.</p>
    <fieldset><legend>Your answer</legend>
      <label><input type="radio" name="survey" value="more" required> Acceptance is higher</label>
      <label><input type="radio" name="survey" value="less"> Acceptance is lower</label>
      <label><input type="radio" name="survey" value="same"> No clear difference</label>
    </fieldset>
    <button class="btn" type="submit">Check answer</button> <button class="skip-guess" type="button">Show answer</button>
  </form>
  <div class="answer" tabindex="-1">
    <p class="verdict" data-right="same" data-yes="Correct. The survey found no clear difference." data-no="Incorrect. The survey found no clear difference.">The survey found no clear difference.</p>
    <p>Education showed no clear link either. People who were familiar with AI were more likely to accept it. People who were less familiar had more concerns about accuracy, safety, cost and privacy.</p>
    <p class="small">The participants were active online, so the sample does not represent all adults in Abu Dhabi.</p>
    {paper_note(SURVEY)}
  </div>
</article>'''


# ── shared page shell ─────────────────────────────────────────────────────
NAV = [("research.html", "Research"), ("publications.html", "Publications"), ("questions.html", "Quiz"), ("about.html", "CV")]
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


def contact():
    return f'''<section class="contact" id="contact"><div class="wrap">
  <h2>Contact</h2><p class="lede">{E(SITE["contact_line"])}</p>
  <p class="actions"><a class="btn" href="mailto:{EMAIL}">Email</a><a class="btn quiet" href="{CV_PDF}">Download CV</a></p>
  {profiles(True)}
</div></section>'''


def profiles(mail=False):
    first = f'<li><a href="mailto:{EMAIL}">{EMAIL}</a></li>' if mail else ""
    return f'''<ul class="links">{first}<li><a href="{E(LINKS['scholar'])}">Google Scholar</a></li><li><a href="{LINKS['scopus']}">Scopus</a></li><li><a href="{LINKS['orcid']}">ORCID</a></li><li><a href="{LINKS['linkedin']}">LinkedIn</a></li></ul>'''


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
<meta name="theme-color" content="#f5f4f8">
<meta property="og:type" content="{'profile' if fname == 'index.html' else 'website'}">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{URL}assets/img/share.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Portrait of Molham Sakkal with his name and role">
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
    bits = [f'<span class="role">{role}</span>' if role else "", f'<span>Cited {p["cites"]} time{"s" if p["cites"] != 1 else ""}</span>' if p["cites"] else "", "<span>Open access</span>" if p["open"] else ""]
    summary = f'<p class="what">{E(p["summary"])}</p>' if p["summary"] else ""
    part = f'<p class="part">Contribution: {E(p["part"][0].lower() + p["part"][1:])}.</p>' if p["part"] else ""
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


def lapse():
    """The four published time points of both wells, stacked. The script plays them in order."""
    def stack(k, label):
        imgs = "".join(f'<img src="assets/img/scratch-{k}-{h}.webp" width="720" height="400" loading="lazy" alt="{f"{label} after 72 hours. The scratch is " + ("closed" if k == "a" else "still open") + "." if h == 72 else ""}"{" class=on" if h == 72 else ""}>' for h in (0, 24, 48, 72))
        return f'<div><div class="stack">{imgs}</div><p>{label}</p></div>'
    return f'''<figure class="lapse"><div class="lapse-pair">{stack("a", "Solvent only")}{stack("b", "With the compound")}</div>
<p class="lapse-bar"><output>72 h</output><button class="replay" type="button" hidden>Replay</button></p>
<figcaption>Scratch assay on A549 lung cancer cells, images at 0, 24, 48 and 72 hours. {doi_link(ERK5, "Molecules, 2025")}, {CCBY}.</figcaption></figure>'''


def home():
    n, svg = plate()
    selected = [PLOS, "10.1007/s44446-025-00046-y", "10.1016/j.compbiomed.2025.110156", "10.3390/polym16050643"]
    body = f'''<section class="wrap hero">
  <div class="portrait">{field()}<img src="assets/img/molham-960.webp" srcset="assets/img/molham-560.webp 560w, assets/img/molham-960.webp 960w" sizes="(max-width: 860px) 92vw, 540px" width="960" height="925" alt="Portrait of Molham Sakkal" fetchpriority="high"></div>
  <div class="hero-words">
    <h1>{NAME}</h1>
    <p class="title">Research and Lab Supervisor<br>Al Ain University, Abu Dhabi</p>
    <p class="lede">I am a cancer biology researcher with a background in pharmacy. I study how cancer cells respond to treatment, chemotherapy resistance in breast cancer, and drug delivery.</p>
    <p class="actions"><a class="btn" href="{CV_PDF}">Download CV</a><a class="btn quiet" href="publications.html">Publications</a></p>
    {profiles()}
  </div>
</section>

<section class="wrap facts"><h2>About</h2><dl class="table">{dl([
        ("Positions", "Research and Lab Supervisor at the Health and Biomedical Research Center, Al Ain University, since October 2024. Collaborative Researcher at New York University Abu Dhabi since September 2026."),
        ("Education", "MSc in Pharmaceutical Sciences (GPA 3.94 of 4.00) and BSc in Pharmacy, Al Ain University. Licensed pharmacist in Abu Dhabi."),
        ("Publications", f'<a href="publications.html">{len(PAPERS)} peer-reviewed publications</a>, with {FIRST} as first author and {COFIRST} as co-first author.'),
        ("Teaching", "Advanced Biotechnology practical sessions. Research training for 30 students.")])}</dl></section>

<section class="wrap work"><h2>Research</h2>
  <div class="area">
    <figure class="bench">{svg}
      <div class="dose"><label for="dose">Dose</label><input id="dose" type="range" min="0" max="{STEPS}" step="1" value="{SHOWN}" aria-describedby="plate-says"><p id="plate-says">{n} of 96 wells alive</p></div>
      <figcaption>Simulated MTT plate. Purple wells contain living cells.</figcaption></figure>
    <div><h3>Cancer cell biology</h3><p>I test single drugs, combinations and new formulations on lung, breast and pancreatic cancer cells, and measure viability, migration and protein expression. At NYU Abu Dhabi I contribute to a project on metabolism and chemotherapy resistance in breast cancer.</p></div>
  </div>
  <div class="area">
    <div><h3>Bioinformatics</h3><p>I analyse public cancer data for gene expression, survival and drug targets, and use the results to support laboratory work. The {doi_link(PLOS, "PLOS ONE paper")} compares metabolic genes in lung and breast cancer.</p></div>
    <figure class="heat"><img src="assets/img/metabolic-heatmap.webp" width="900" height="1217" loading="lazy" alt="Heat map of metabolic genes in lung adenocarcinoma, lung squamous cell carcinoma, breast cancer and metastatic tumours. Red means more active than normal, blue means less."><figcaption>Metabolic genes in four tumour groups. Red is higher than normal and blue is lower. {doi_link(PLOS, "PLOS ONE, 2026")}, {CCBY}.</figcaption></figure>
  </div>
  <div class="area">
    <figure class="curve">{release_chart()}<figcaption>Theophylline release from a generic and a branded 12-hour tablet. Redrawn from {doi_link(TABLET, "Pharmaceuticals, 2024")}.</figcaption></figure>
    <div><h3>Drug delivery</h3><p>My master's research was on controlled-release systems. I developed a 12-hour theophylline capsule and compared generic and branded tablets.</p></div>
  </div>
  <p class="after"><a href="research.html">More about my research</a></p>
</section>

<section class="wrap picks"><h2>Selected publications</h2><ol class="papers">{"".join(paper_row(BY_DOI[d]) for d in selected)}</ol><p class="after"><a href="publications.html">All publications</a></p></section>'''
    page("index.html", f"{NAME} | Cancer biology researcher", f"Molham Sakkal is a cancer biology researcher and lab supervisor at Al Ain University, Abu Dhabi, with {len(PAPERS)} peer-reviewed publications.",
         body, [{"@type": "ProfilePage", "@id": URL + "#profilepage", "url": URL, "name": NAME, "dateModified": f"{UPDATED:%Y-%m-%d}", "mainEntity": {"@id": URL + "#person"}}], "home")


def research():
    body = f'''<section class="wrap intro"><h1>Research</h1>
<p class="lede">My research covers cancer cell biology, cancer metabolism and drug delivery.</p></section>

<section class="wrap chapter"><div><h2>Cancer cell biology</h2>
<p>I grow lung, breast and pancreatic cancer cells, with fibroblasts as controls, and treat them with single drugs, combinations or new formulations. I then measure viability, migration and protein expression.</p>
<p>The MTT assay measures metabolic activity, which is related to the number of living cells but is not a direct count. Results are read together with scratch assays, Western blots and live-cell imaging.</p>
<p>In the ERK5 study, the team screened 1.6 million compounds by computer, tested 40 on lung cancer cells and selected three for further work.</p>
<p>Publications: {doi_link(ERK5, "ERK5 inhibitors in lung cancer")} and {doi_link("10.2174/0115680096414298251201033358", "CDK inhibition in lung cancer")}.</p></div>
{lapse()}</section>

<section class="wrap chapter"><div><h2>Cancer metabolism</h2>
<p>Tumour cells can change how they produce energy and building blocks. Since September 2026 I have contributed to a grant-funded project at New York University Abu Dhabi on metabolic reprogramming and chemotherapy resistance in breast cancer.</p>
<p>My work includes cell culture, drug treatment, live-cell imaging on the Incucyte, Seahorse analysis and metabolite extraction.</p>
<p>I am co-first author of a study that compared metabolic genes in lung and breast cancer using public data. Each cancer type had a different pattern.</p>
<p>Publication: {doi_link(PLOS, "Metabolic reprogramming in lung and breast cancer")}.</p></div>
<figure class="heat"><img src="assets/img/metabolic-heatmap.webp" width="900" height="1217" loading="lazy" alt="Heat map of metabolic genes in four groups of tumours. Red means more active than normal, blue means less."><figcaption>Metabolic genes in lung adenocarcinoma, lung squamous cell carcinoma, breast cancer and metastatic tumours. Figure 2, {CCBY}.</figcaption></figure></section>

<section class="wrap chapter"><div><h2>Drug delivery</h2>
<p>For my master's thesis I developed a capsule that releases theophylline over 12 hours, made from poloxamer 407, stearyl alcohol and HPMC. One formulation closely matched an FDA-approved product at every pH tested.</p>
<p>I have also reviewed inhalable nanoparticles for lung cancer and contributed to nanoformulation and cubosome projects.</p>
<p>Publications: {doi_link("10.3390/polym16050643", "Theophylline controlled-release matrix")} and {doi_link("10.1007/s44446-025-00046-y", "Inhalable nanoparticles for lung cancer")}.</p></div>
<figure class="curve">{release_chart()}<figcaption>Theophylline release from a generic and a branded 12-hour tablet. Redrawn from {doi_link(TABLET, "Pharmaceuticals, 2024")}.</figcaption></figure></section>

<section class="wrap" id="ongoing"><h2>Current work</h2><p class="lede">Drug combinations and natural products in lung and breast cancer cells, metabolism in chemotherapy-resistant breast cancer, and analysis of public cancer data.</p></section>'''
    page("research.html", f"Research | {NAME}", "Research by Molham Sakkal on cancer cell biology, cancer metabolism and drug delivery.", body)


def publications():
    years = sorted({p["year"] for p in PAPERS}, reverse=True)
    groups = "".join(f'<section class="year"><h2>{y}</h2><ol class="papers">{"".join(paper_row(p) for p in PAPERS if p["year"] == y)}</ol></section>' for y in years)
    filters = [("all", "All"), ("lead", "First or co-first author"), ("cancer", "Cancer"), ("delivery", "Drug delivery"), ("data", "Bioinformatics and AI"), ("review", "Reviews")]
    btns = "".join(f'<label><input type="radio" name="f" value="{k}"{" checked" if k == "all" else ""}><span>{t}</span></label>' for k, t in filters)
    body = f'''<section class="wrap intro"><h1>Publications</h1>
<p class="lede">{len(PAPERS)} peer-reviewed publications, with {FIRST} as first author and {COFIRST} as co-first author.</p>
<p class="small">Cited {CITES} times, h-index {HINDEX}. Counts are the highest reported by OpenAlex, Crossref or Semantic Scholar, checked {UPDATED_TXT}. Contributions follow the statements printed in the papers. Full lists: <a href="{E(LINKS['scholar'])}">Google Scholar</a>, <a href="{LINKS['scopus']}">Scopus</a>.</p></section>
<form class="wrap filter" aria-label="Filter publications"><fieldset><legend class="vh">Show</legend>{btns}</fieldset><p class="count" role="status"></p></form>
<div class="wrap years">{groups}<p class="small">† Equal contribution.</p></div>'''
    items = [{"@type": "ScholarlyArticle", "headline": p["title"], "author": [{"@type": "Person", "name": a.strip().rstrip("†")} for a in p["authors"].split(",")], "isPartOf": {"@type": "Periodical", "name": p["venue"]},
              "datePublished": str(p["year"]), "sameAs": "https://doi.org/" + p["doi"], "identifier": {"@type": "PropertyValue", "propertyID": "DOI", "value": p["doi"]}} for p in PAPERS]
    page("publications.html", f"Publications | {NAME}", f"{len(PAPERS)} peer-reviewed publications by Molham Sakkal on cancer biology, drug delivery and bioinformatics.", body,
         [{"@type": "CollectionPage", "url": URL + "publications.html", "name": f"Publications, {NAME}", "mainEntity": {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": it} for i, it in enumerate(items)]}}])


def questions():
    body = f'''<section class="wrap intro"><h1>Quiz</h1>
<p class="lede">Three short questions based on my publications.</p>
<p class="progress" role="status" data-total="3"></p></section>
<div class="wrap questions">{q_tablet()}{q_scratch()}{q_survey()}</div>
<p class="wrap done" hidden><button class="btn quiet again" type="button">Start again</button></p>'''
    page("questions.html", f"Quiz | {NAME}", "Three short questions based on publications by Molham Sakkal.", body)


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
<p class="lede">Cancer biology researcher with four years of laboratory experience, an MSc in Pharmaceutical Sciences and {len(PAPERS)} peer-reviewed publications.</p>
<p class="actions"><a class="btn" href="{CV_PDF}">Download PDF</a><a class="btn quiet" href="mailto:{EMAIL}">Email</a></p>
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
<section class="wrap cv"><h2>Academic service</h2><dl class="table">{dl([
        ("2025 to 2026", "Curriculum Committee, member. Also 2020 to 2021."), ("2022 to 2024", "Student Activities Committee, coordinator."),
        ("2023", "Professional Development Committee, organiser."), ("2019 to 2020", "Research and Laboratories Committee, member."), ("2018 to 2020", "Pharmacy Student Council, member.")])}</dl></section>
<section class="wrap cv"><h2>Publications</h2><p>{len(PAPERS)} peer-reviewed publications, with {FIRST} as first author and {COFIRST} as co-first author. <a href="publications.html">Full list</a>. References on request.</p>
<ol class="print-only refs">{"".join(f'<li>{me(p["authors"])}. {E(p["title"])}. <cite>{E(p["venue"])}</cite>. {p["year"]}. doi:{E(p["doi"])}</li>' for p in PAPERS)}</ol></section>'''
    page("about.html", f"CV | {NAME}", "Experience, education, lab skills, awards and service of Molham Sakkal, cancer biology researcher in Abu Dhabi.", body, None, "cv-page")


def extras():
    for old, new in {"projects.html": "research.html#ongoing", "talks.html": "about.html#conferences", "arc.html": "about.html", "blog.html": "index.html", "contact.html": "index.html#contact"}.items():
        target = new.split("#")[0]
        (ROOT / old).write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>This page has moved</title><link rel="canonical" href="{URL}{"" if target == "index.html" else target}"><meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={new}"></head><body><p>This page has moved to <a href="{new}">{new}</a>.</p></body></html>\n', encoding="utf-8")
    (ROOT / "404.html").write_text(f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Page not found | {NAME}</title><meta name="robots" content="noindex"><link rel="stylesheet" href="/molhamsakkal/assets/site.css"></head><body><main class="wrap intro"><h1>Page not found</h1><p class="actions"><a class="btn" href="/molhamsakkal/">Home page</a></p></main></body></html>\n''', encoding="utf-8")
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
