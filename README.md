# Molham Sakkal

Website of Molham Sakkal, Research & Laboratory Supervisor at Al Ain University, Abu Dhabi.

https://scholarlybrightminds.github.io/molhamsakkal/

## Change something

Edit a file in `content/`, run the builder, and commit everything it changed.

| To change | Edit |
|---|---|
| A publication's summary, contribution and topics | `content/papers.json` |
| Introduction, role, teaching text, techniques, email and profile links | `content/site.json` |
| The Google Scholar numbers and yearly citations | `scholar` in `content/site.json`, read from the Scholar profile by hand. Change the date too |
| The CV page | `content/cv.json`, in the same words as the Word CV |
| The CV PDF | Save the Word CV as `Molham-Sakkal-CV.pdf`, without the phone number and the referees' contact details |
| Other page text | the page functions in `build_site.py` |
| Colours, type, spacing | `assets/site.css` (the reasons are in `DESIGN.md`) |

```bash
python3 build_site.py     # writes every page, then checks links, counts, stray email addresses and phone numbers
```

Do not edit the `.html` files. The builder overwrites them.

## What runs by itself

Every Monday a GitHub Action updates the count beside each paper from OpenAlex, Crossref and Semantic Scholar and rebuilds the pages. The Google Scholar numbers do not update by themselves. A new paper appears on the publications page without a summary until one is added to `content/papers.json`.

## Sources and licences

Microscope images: Atatreh et al., Molecules 2025, 30(21), 4181. Heat map: Al-Damook et al., PLOS ONE 2026, 21(6), e0350628. Both CC BY 4.0. Release curves redrawn from Sakkal et al., Pharmaceuticals 2024, 17(3), 271, CC BY 4.0. Fonts: Archivo and Atkinson Hyperlegible Next, SIL Open Font License.
