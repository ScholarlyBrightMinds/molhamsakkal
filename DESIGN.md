# Design

The look comes from one lab test Molham runs, the MTT assay. A yellow dye goes on the cells, and living cells turn it purple.

## Colour

| Token | Light | Dark | Use |
|---|---|---|---|
| dye | `#F7D63E` | `#F7D63E` | Ground of the first screen in light mode, buttons on purple |
| formazan | `#4F1A6B` | `#4F1A6B` | Living cells in a plate |
| link, btn | `#5B1F7A`, `#4F1A6B` | `#DBB4F5` | Anything you can press |
| ground | `#F5F4F8` | `#1B0A26` | Reading pages |
| paper | `#FFFFFF` | `#28123A` | The question band, form fields |
| ink, soft | `#1E0A2B`, `#5B4C68` | `#F3EEF7`, `#C3B4D1` | Text, captions |
| generic, brand | `#B3470B`, `#4F1A6B` | `#FFAB6B`, `#DBB4F5` | The two release curves |

Inside a plate, purple means cells alive. In those tests that is the drug failing, so purple is never used as a reward. Outside a plate, purple means "you can press this". Yellow never carries text or an outline on a light ground.

## Type

Archivo, weight 750 to 800 at 88% width, for headings. Atkinson Hyperlegible Next for everything else, with digits from Archivo because Atkinson slashes its zeros. Sentence case everywhere.

## Motion

Three moments: the plate runs once from no drug to the top dose, the curves draw when a guess is locked, and the theme change wipes from its button. All three are skipped when the visitor asks for reduced motion. Nothing fades in on scroll.

## Content rules

- Every claim is in the CV or in a published paper. "My part" follows the paper's own contribution statement.
- No unpublished manuscripts, no phone number, no contact details of other people.
- Simulations say so beside the picture.
- Every question can be skipped with "Just show me", and all text is in the HTML without JavaScript.
