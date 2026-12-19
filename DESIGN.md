# Design

The look comes from one lab test Molham runs, the MTT assay. A yellow dye goes on the cells, and living cells turn it purple.

## Colour

| Token | Light | Dark | Use |
|---|---|---|---|
| ground | `#F5F4F8` | `#1B0A26` | Every page |
| ink, soft | `#1E0A2B`, `#5B4C68` | `#F3EEF7`, `#C3B4D1` | Text, captions |
| link, btn | `#5B1F7A`, `#4F1A6B` | `#DBB4F5` | Anything you can press |
| panel | `#E7E1EE` | `#D9CFE3` | Behind the portrait |
| dye, formazan | `#EAD38A`, `#5F3180` | same | Wells only |
| generic, brand | `#B3470B`, `#4F1A6B` | `#FFAB6B`, `#DBB4F5` | The two release curves |

Yellow appears only inside wells. It is never a page ground, a button or text. Purple wells hold living cells.

## Type

Archivo, weight 750 to 800 at 88% width, for headings. Atkinson Hyperlegible Next for everything else, with digits from Archivo because Atkinson slashes its zeros. Sentence case everywhere.

## Motion

Each element plays once. With reduced motion everything shows its final state.

| Where | What happens |
|---|---|
| First screen | Name, role, text and buttons rise in order. The portrait moves up. The wells behind it change from purple to yellow, column by column |
| Plate | The dose runs from zero to the top when the plate comes into view |
| Curves, heat map and citation bars | Draw, unroll and grow when they come into view |
| Scratch images | 0, 24, 48 and 72 hours play in order, with a Replay button |
| Rows further down | Rise slightly as they come into view |
| Between pages | Short crossfade |

## Content rules

- Headings name the section in one to three words, without commas or slogans: Publications, Research, Quiz.
- The CV page uses the words of the Word CV. Google Scholar numbers always carry the date they were read.
- Every claim is in the CV or in a published paper. "Contribution" follows the paper's own contribution statement.
- No unpublished manuscripts, no phone number, no contact details of other people.
- Simulations say so beside the picture.
- Every question can be skipped with "Show answer", and all text is in the HTML without JavaScript.
