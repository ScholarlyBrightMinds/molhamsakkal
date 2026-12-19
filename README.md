# Molham Sakkal

Website of Molham Sakkal, Research and Lab Supervisor at Al Ain University, Abu Dhabi.

https://scholarlybrightminds.github.io/molhamsakkal/

## Change something

Edit a file in `content/`, run the builder, and commit everything it changed.

| To change | Edit |
|---|---|
| A paper's summary, your part in it, its topics | `content/papers.json` |
| The line about research positions, email, profile links | `content/site.json` |
| Jobs, education, awards, page text | the page functions in `build_site.py` |
| Colours, type, spacing | `assets/site.css` (the reasons are in `DESIGN.md`) |

```bash
python3 build_site.py     # writes every page, then checks links, counts and stray email addresses
./build_cv_pdf.sh         # prints the CV page to Molham-Sakkal-CV.pdf, needs Chrome
```

Do not edit the `.html` files. The builder overwrites them.

## What runs by itself

Every Monday a GitHub Action updates the citation counts from OpenAlex, Crossref and Semantic Scholar and rebuilds the pages. A new paper appears on the publications page without a summary until one is added to `content/papers.json`. The CV PDF is not rebuilt by the Action.

## Sources and licences

Microscope images: Atatreh et al., Molecules 2025, 30(21), 4181. Heat map: Al-Damook et al., PLOS ONE 2026, 21(6), e0350628. Both CC BY 4.0. Release curves redrawn from Sakkal et al., Pharmaceuticals 2024, 17(3), 271, CC BY 4.0. Fonts: Archivo and Atkinson Hyperlegible Next, SIL Open Font License.
