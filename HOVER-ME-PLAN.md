# HOVER ME callout — measured placement plan + hover text hiding

Status: **implemented, then re-placed twice** (`styles.css?v=45`, no JS change). §1–§5 shipped as
planned; §8 moves the sticker off the artboard's chest position onto her mouth and §9 centres it, so
§8–§9 together supersede the `left`/`top` values in §2. Both §6 decisions resolved as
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

---

## 8. Moved onto the mouth (`styles.css?v=44`)

> **Superseded on one axis by section 9:** `left` went from `38%` to `50%`. The measurement in
> section 8 still stands and `top: 43%` is unchanged; only the horizontal judgement call moved.

**The ask.** Two screenshots — one of the callout as shipped, one of the mouth — and *"move the hover
me to cover the mouth."* That is a deliberate departure from the Light mode v2 artboard, so §1–§2 stay
in this file as the record of what the design asked for and this section replaces their placement.

### Why 62% is the chest

The artboard measured the sticker's centre **62.2% down strip 3**. Because the strip crops the poster
with no vertical offset at all (see below), that maps straight back into the source:
`0.62 × 1140 = y 707` — her chest, 219 source px below the mouth. The mockup's own crop and the site's
happen to agree exactly, so the artboard's percentage was never the problem; the artboard is just
pointing at the collar.

### Finding the mouth by colour, not by eye

`assets/works/gryffindor.jpg`, 760×1140, every pixel dumped with
`convert … -depth 8 txt:` and scored on

```
M = R + B − 2G        # pink has B ≈ G, skin is yellow so B < G
```

Skin scores ~10 on M, hair ~15, the lip band 55–70. Restricted to the face column `x 270..430`, the
`M ≥ 55` pixels form **one contiguous band, y 476..501**, centroid **(348, 488)**. No second region in
the frame passes that threshold inside that column, which is what makes the metric safe here: it is
picking the lips, not the warm tones in the backdrop. Whole mouth including the upper-lip edge:
**y 472..507**, so `cy = 488`, `cx = 348`.

### The mapping: `top` is free, `left` is not

Strips are `object-fit: cover; object-position: top center`. At rest strip 3 is
`0.22 × deckW` wide by `0.9534 × deckH` tall → box aspect **0.204–0.517** against the image's
**0.667**, so **height always governs**: the image is scaled until it fills the box vertically, then
cut down the width. With `top` anchoring, the crop's vertical offset is zero, therefore

> a fraction down the strip **is** the same fraction down the poster — at every viewport, no correction.

`488 / 1140 = 42.81%` → **`top: 43%`**. That axis cannot drift.

Horizontal is the opposite: cover is cutting *width*, and the visible slice is
`263 × (deckW / deckH)` source px wide centred on `x = 380`, so the mouth's position inside the strip
moves with the viewport:

| viewport | strip box | mouth at | mouth width | sticker, as % of strip |
|---|---|---|---|---|
| 1440×900 | 174.7 × 858.1 | **36.2%** | 51.7% | 122px = **70%** |
| 1920×1080 / 16:9 | 232.9 × 1028 | 37.6% | 46.5% | 163px = 70% |
| 2560×1440 | 310.5 × 1373 | 37.6% | 46.5% | 174px = 56% (cap) |
| 1024×768 | 105.9 × 497.8 | 36.8% | 49.5% | 88px = 83% (floor) |
| ≤860, deck goes landscape | 123.2 × 362.3 | **44.6%** | 20.4% | 88px = 71% |
| 390×844 phone | 85.8 × 305.7 | 40.0% | 37.5% | 88px = **103%**, clipped |

Sweep of eleven sizes: **36.2% .. 44.6%**. `left: 38%` is chosen for the desktop cluster (36.2–37.6),
where the deck is the hero, and the slop absorbs the rest: the sticker's half-width is 28–51% of the
strip while the mouth's half-width is 10–26%, so the mouth sits inside the sticker at every row above.
Tightest case is 1440×900, mouth spanning 10.3–62.1% inside a sticker spanning 3.1–72.9%.

Vertically, height governing has a corollary worth stating: the mouth is always `35 / 1140` = **3.07%**
of the strip tall at any viewport, while the sticker is 6.1% (1440×900) up to 12.2% (phone). So the
covering window is `43% ± (sticker% − 3.07%)/2` = **41.3% .. 44.3%** on desktop and wider everywhere
else. Note `clamp(88px, 70%, 174px)` means the sticker is not 70% at the extremes: it hits the 174px
cap on a 2560-wide screen (56% of the strip) and the 88px floor on a phone, where it is wider than the
strip and `overflow: hidden` clips it — pre-existing behaviour, and it only ever makes coverage better.


### Two side effects

- **§3's collision is gone.** At 1440×900 the sticker spans **40.0%..46.0%** of the strip; the vertical
  `Photography` label starts at 57.5%. Eleven points of daylight, so nothing clips the label's top.
- **Nothing else moves.** Geometry, the `[data-active]` table, the veil, the fade-out rule and the
  asset itself are untouched — this is two declarations inside `.deck-card__tag`.

### Gate

`/tmp/verify_tag.py` §**H** (10 checks) now *re-derives* the placement instead of asserting it:
the JPEG's SOF header must still be 760×1140, the poster rule must still be `cover` + `top center`,
the seven deck-box declarations the sweep depends on must still read as written, height must govern
at all eleven viewports, and the `top`/`left` percentages are **parsed out of the CSS** and compared
against the measured centroid and the swept band.

That last part is the reason this section exists. The first draft compared hardcoded `43.0`/`38.0`
literals to each other and passed a copy of the stylesheet that still said `top: 62%` — only `E2`
caught it, and only because `E2` is a dumb string check. Re-running the stale values against the gate
now fails `H7`, `H8` and `H8b`, which is the negative test that proves it has teeth.

Verification totals after the move: `verify_deck.py` 19 · `verify_tag.py` 44 · `verify_lightbox.py` 37
· `verify_ca_removed.py` 44 · jsdom 100 = **244 checks, all passing**.

---

## 9. Centred in the strip (`styles.css?v=45`)

**The ask:** *"center the hover me."* `left: 38% -> 50%`; `top: 43%` stays, so it still sits on the
mouth. The 38% was always the weaker of the two numbers -- section 8 derived it from a *centroid*, then
picked a value inside a 36.2..44.6% spread by preference for the desktop cluster, which is not a
measurement. Dead centre is at least one fewer judgement.

### The measurement got refined while doing this

Section 8 used the centroid of the strongly pink pixels (348, 488). Reading the **lip corners** off the
same crop at 4x gives the mouth's real bounding box: **x 297..407 by y 474..509**, centre **(352, 491)**.
The pink core is x 304..392 by y 476..501. The two centres differ by 4x3 px -- 0.3% of the strip, well
inside every tolerance here -- which is why `top` did not move: 491/1140 = 43.07%, still 43%.

### Does centring still cover the mouth?

It does, but not for the reason section 8 implied. The crop band is centred on source `x 380` while the
mouth is at `x 352`, so **the mouth is not centred in the strip** -- centring the *sticker* works only
because the sticker is wide relative to the mouth. Measured at fourteen window sizes (`left: 50%`, with
`clamp(88px, 70%, 174px)` applied at each):

| viewport | band width | mouth spans | sticker spans | exposed |
|---|---|---|---|---|
| 1440x900 | 232 src px | 14.2 .. 61.6% | 15.1 .. 84.9% (122px) | 1.8 px -- the corner tip |
| 1920x1080 | 258 | 17.8 .. 60.5% | 15.0 .. 85.0% (163px) | none |
| 2560x1440 | 258 | 17.8 .. 60.5% | 22.0 .. 78.0% (174px **cap**) | 10.8 px of the left corner |
| 1152x864 | 193 | 7.1 .. 64.0% | 14.9 .. 85.1% (98px) | 15.3 px of the left corner |
| 820x600 (landscape deck) | 589 | 35.9 .. 54.6% | 14.3 .. 85.7% (88px) | none |
| 390x844 | 320 | 24.1 .. 58.4% | -1.3 .. 101.3% (88px **floor**) | none |

Worst case across all fourteen is **15.3 source px**, and it is always the outer corner: the pink core
never loses more than 8.3 px. Two of those rows are the clamp's extremes doing their job -- the 174px
cap is what costs 2560 its corner, and the 88px floor is what makes the phone case over-wide (103% of
the strip, clipped by `overflow: hidden`). Both are pre-existing and were left alone: raising the cap to
buy back a corner sliver at 2560 would scale the lettering past its designed size on every screen above
2400.

### Gate changes, and the bug that forced one

`/tmp/verify_tag.py` section H stood at 20 checks after this change (21 with §10's override); the placement-specific ones:

| check | asserts |
|---|---|
| H7 | parsed `top` is within 0.6% of `491/1140` |
| H8 | parsed `left` **is** 50% -- the instruction, not my inference |
| H8c | centring exposes <= 16 source px of mouth, at all fourteen sizes |
| H8d | and <= 9 source px of the lips themselves |
| H6d | **no duplicated declaration in the rule** |
| H9 | width is a floor/percent/cap clamp (parsed, then used in the sweep) |

H6d exists because splicing the new comment in replaced *one line too few* and left the rule reading
`left: 50%; top: 43%; left: 38%; top: 43%;`. Brace depth stayed 0, the file looked clean, and a
first-match regex reported 50% -- while the browser, cascading within the block, rendered 38%. The gate
now parses the **last** declaration of each property and fails on any duplicate. Negative tested both
ways: reverting to 38% fails E2 + H8, and re-introducing the duplicate fails H6d + H8.

An earlier draft of the exposure loop also failed on units -- it subtracted a strip-percentage from a
source-pixel coordinate and reported 166 px -- so H8c states its tolerance in source px and the
conversion (`/ 100 * Wv`) is written out rather than implied.

Totals: `verify_deck.py` 19 - `verify_tag.py` 47 - `verify_lightbox.py` 37 - `verify_ca_removed.py` 44 -
jsdom 100 = **247 checks, all passing**. Refs **v45** / v18 (no JS change). Composites were rendered from
the parsed CSS at 1440x900, 1152x864, 2560x1440 and 390x844 to confirm coverage, not just arithmetic.

---

## 10. Wide screens: nudge, don't resize (`styles.css?v=46`)

**The decision.** Section 9 left 10.8 source px of the mouth's left corner outside the callout at
2560×1440, caused by `clamp(88px, 70%, 174px)`'s ceiling: past a certain strip width the sticker stops
growing, so it is no longer wide enough to reach the corner from the strip's centre. Offered three
responses — leave it, raise the cap, or nudge only at wide widths — **the third was chosen**, which
keeps the lettering at its designed size.

**Where the cap starts binding.** `70% × strip > 174px` when `strip > 248.6px`, i.e. `vw ≈ 2050` at
16:9. The query is set at **2400px** rather than exactly there, so the first breakpoint sizes stay
cleanly centred, and the corner sliver that grows across 2050→2400 (0 to ~5.9 px at 16:9) is left to
the base rule, where it costs the outer corner tip and nothing else.

```css
@media (min-width: 2400px) {
  .deck-card__tag { left: 39%; }   /* the mouth's own centre at 16:9 and 16:10 */
}
```

**Why 39%.** Not a taste value this time. The crop band is centred on source `x 380` and the mouth is at
`x 352`; the band is `263 × (deckW/deckH)` = `145 × aspect` source px wide, so that 28 px shortfall is
`19.3 / aspect` percent of the strip — **39.1% at 16:9, 37.9% at 16:10, 41.9% at 21:9**. The override
declares `left` and nothing else: `top` and the width clamp are untouched, and the base rule still
reads 50%, which is what the page was asked for.

**Measured before and after, source px of mouth left outside the sticker:**

| window | aspect | sticker/strip | at 50% | at 39% |
|---|---|---|---|---|
| 2400×1350 | 1.78 | 59.8% | 5.9 | **0** |
| 2560×1440 | 1.78 | 56.0% | 10.8 | **0** |
| 2880×1620 | 1.78 | 49.8% | 18.8 | **0** |
| 2560×1080 | 2.37 | 56.0% | 0 | 0 |
| 3440×1440 | 2.39 | 41.7% | 10.8 | **0** |
| 2400×2000 | 1.20 | 59.8% | 31.0 | 11.8 |
| 3840×2160 | 1.78 | **37.4%** | 34.8 | 13.7 |

The last two are the honest limits, and they are stated rather than hidden behind a loosened
tolerance. At 3840×2160 the 174px sticker is 37.4% of a 466px strip while the mouth is 42.7% of it —
**the sticker is narrower than the mouth, so no `left` value covers it**, and 39% is the position that
minimises the miss (7 px of each corner instead of 35 px of one). `H8j` exists precisely to keep that
case counted: it asserts the sweep never grows the set of windows where covering is impossible.

**Gate.** `verify_tag.py` section H is now 21 checks; the override-specific ones are H8e (it exists and
moves left toward the mouth), H8f (it declares `left` and nothing else), H8g (breakpoint is 2400px),
H8h (removes the exposure entirely wherever the sticker is wide enough to cover), H8i (never makes any
≥2400 window worse), H8j (the uncoverable cases stay counted). Two parsing bugs surfaced building it,
both recorded because they are the general kind: a media block matched with `\}\s*\}` as its terminator
eats the inner rule's own closing brace, so the breakpoint parses while the rule silently reads as
empty — the terminator has to be the block's brace at the start of a line (`\n\}`); and the exposure
predicate needed the sticker-vs-mouth width test above, or `H8h` would have been "loosened" into
meaninglessness at 4K.

Negative-tested against the copy in `/tmp/neg`: deleting the query fails H8c/H8d/H8e/H8f/H8g; setting
the override back to 50% fails H8c/H8d/H8e/H8h; adding a `top` to it fails H8f only; moving the
breakpoint to 600px fails H8g only.

Totals: `verify_deck.py` 19 · `verify_tag.py` 53 · `verify_lightbox.py` 37 · `verify_ca_removed.py` 44 ·
jsdom 100 = **253 checks, all passing**. Refs **v46** / v18.
