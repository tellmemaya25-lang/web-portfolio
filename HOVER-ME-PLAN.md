# HOVER ME callout — measured placement plan + hover text hiding

Status: **implemented** (`styles.css?v=39`, no JS change). Both §6 decisions resolved as
recommended: the **revealed strip's label only** hides (`opacity: 0`, was 0.95), and the callout
is **always shown at rest**, fading out whenever `[data-active]` is present. `assets/hover-me.png`
re-added byte-identical (md5 `a4cfa6ff2a338a700310f5b175792e43`, 4,603 B, RGBA kept).

Verification: 43 checks pass across `/tmp/verify_deck.py` (geometry, unchanged) and
`/tmp/verify_tag.py` (callout, new). Feeding the shipped values back into the reference's
pixel space predicts centre (483.5, 299.7) against the measured (480.0, 300.5) — **+1.94% of
strip width, −0.17% of its height**, inside the error bar in §7.

## 1. How image-17.png was calibrated

`image-17.png` is 897×470, a crop of the deck region with the page background visible on the
left. The dash-keyline detector was useless on it (the posters are too dark and busy — it
returned 3 keylines for 5 expected, none evenly spaced), so the deck was calibrated off the
**strip labels** instead: bright glyph columns in the bottom band sit at **x 164, 325, 482** —
pitch 160.5, and the label is `left: 50%` of its card, so those are strip centres 1, 2, 3.

Fitting the shipped rest model (pitch 19.5%, width 22%) to centres 164 and 482:

```
0.78 × deckWidth  = 482 − 164 = 318   →  deckWidth = 407.7 × 2 = 819.2  (crop measures ~811 ✓)
deckLeft          = 164 − 0.11 × 819.2 = 73.9
strip 3           = x 393.4 .. 573.8, centre 483.6, width 180.2
strip 3 vertical  = top 21.9 (height 95.34% of the 470px deck), height 448.1
```

The label columns landing on 164 / 325 / 482 against predicted 164 / 324 / 484 is a
three-point match, so the reference is laid out on the **current live rest geometry** — the
placement percentages below will transfer.

## 2. The sticker, measured

Traced by luminance edges of its 51%-opaque pink fill (`hover-me.png` centre pixel reads
`srgba(214,159,161,0.51)` — the fill is semi-transparent, so it picks up the poster under it,
which is why colour-threshold searches return 0 matches on this reference):

| measured | value |
|---|---|
| fill extent | x 419 .. 541, y 277 .. 323 → **122 × 46 px** |
| centre | **(480.0, 300.5)** |
| tilt (top edge, slope −0.043) | **2.5° CCW**, bottom edge read 7.1° — the frame occludes the fill so the two disagree; the *sign* is CCW, matching the asset |
| centre vs strip 3 centre | −3.6px = **−2.0% of strip width** → effectively dead centre |
| centre as % of strip height | **62.2%** |
| width as % of strip width | **67.7%** (fill); the dark frame adds ~3% → **~70%** |

### Against the reverted attempt (`89fbc5f`, undone by `0448df3`)

| | reverted | measured now | delta |
|---|---|---|---|
| `top` | `46%` | **`62%`** | 16 points lower |
| `width` | `86%` | **`70%`** | 16 points narrower |
| `left` | `50%` | `50%` | unchanged (−2% is inside measurement error) |
| `rotate()` | none | none | the art is pre-tilted; do **not** add a rotation |
| `z-index` | 3 | 3 | above poster (0), veil `::before`/`::after` (1) and label (2) |

So the previous attempt placed the callout roughly a fifth of the strip too high and too wide.
That is the most likely reason it read wrong.

## 3. One collision the reference confirms

The active label `Photography` is `writing-mode: vertical-rl` at `top: 75%`, 11 glyphs at
~14.3px → ~157px = **35% of strip height**, so it spans **57.5% .. 92.5%**. The sticker spans
**56.2% .. 68.2%**. They overlap by ~11% of the strip height, and image-17 shows exactly that —
the sticker's dark frame cuts off the top of the label. Accepted as intended; if you would
rather they not touch, `top: 50%` clears it (the label starts at 57.5%).

## 4. Hiding the text in the hover state

Today: `.deck-card.is-active .deck-card__label { opacity: 0.95 }` — the revealed strip's label
gets *brighter*. Invert that:

```css
/* The revealed strip is 53.84% wide, so its vertical label lands dead centre over the
   poster's face — the exact thing the callout sits on at rest. */
.card-deck[data-active] .deck-card.is-active .deck-card__label { opacity: 0; }
```

- **Only the revealed strip's label disappears**; the four collapsed strips keep theirs, because
  at 10–13% wide a strip has no other identity cue than its discipline name.
- Safe for assistive tech: `.deck-card__label` is already `aria-hidden="true"`, and `initCardDeck`
  now announces the discipline through the `role="status"` region, so nothing is lost by removing
  the pixels.
- The fade rides `--deck-dur` / `--deck-ease` (unified in `fc48d8a`), so it lands with the geometry.
- The callout hides with the same trigger: `.card-deck[data-active] .deck-card__tag { opacity: 0 }`
  covers both cases that matter — strip 3 itself expanding, *and* strip 3 being squeezed to 12.54%
  while another strip opens, where a 70%-of-card sticker would be crushed into a 112px sliver.

## 5. Implementation steps, on approval

1. `cp /tmp/arena-coding-uploads/hover-me.png assets/hover-me.png` — unmodified, 174×74,
   4,603 B, alpha preserved (do not re-encode; the 51% fill is the design).
2. `index.html`: inside `.deck-card--3`, after the poster —
   `<img class="deck-card__tag" src="./assets/hover-me.png" alt="" width="174" height="74"
   decoding="async" aria-hidden="true" />`. Explicit `width`/`height` so it cannot cause a
   layout shift; empty `alt` because the strip's `aria-label` already says Photography.
3. `css/styles.css`: add a `.deck-card__tag` rule —
   `position: absolute; left: 50%; top: 62%; width: clamp(88px, 70%, 174px);
   transform: translate(-50%, -50%); z-index: 3; pointer-events: none;` plus
   `height: auto` and `transition: opacity var(--deck-dur) var(--deck-ease)`.
   `max-width: 174px` keeps it from upsampling past its natural size on wide viewports
   (at a 2560 viewport 70% of a 264px strip = 185px); the 88px floor keeps HOVER ME legible
   at the 860px breakpoint where a strip is only ~123px wide.
4. The two hide rules from §4.
5. Bump `styles.css?v=38 → v39`, `index.html` only (no JS change → `main.js?v=15` stays).
6. Gate additions to `/tmp/verify_deck.py`: `.deck-card__tag` has no `rotate()`; the sticker
   hides whenever `[data-active]` is present; the active label goes to `opacity: 0` while the
   collapsed ones stay non-zero; `alt=""` + `aria-hidden` on a decorative img; no `width` without
   `height` on any img; brace depth 0 and the existing 19 checks still pass.
7. One commit (`git revert` removes the whole callout in a step, as `0448df3` demonstrated).

## 6. Open decisions

- **Which text hides.** Recommended: the revealed strip's label only. Alternative: all five
  labels (cleaner gallery look, but the four slivers then have no name at all).
- **How long the callout lives.** Recommended: always visible at rest, hidden while any strip
  is active — faithful to the artboard and needs no state. Alternatives: fade out permanently
  after the first hover, or after the first hover until reload (3 lines of JS, arguably the more
  polished product, but a deviation from the design file).

## 7. Limits

Placement percentages come from a 897×470 reference whose fill edges are partly occluded by its
own dark frame, so ±1–2 points on `top` and `width` is the honest error bar; the tilt could not
be measured to better than a few degrees because the top and bottom edge traces disagree. No
browser here — the collision figure in §3 is arithmetic from the CSS `top: 75%` and glyph metrics,
not a render.
