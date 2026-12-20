# About section — texture, placement, design (Ask 31)

Plan written **before** any edit. Every number below comes from one of three
sources, tagged: **[JSON]** = Figma REST (`get_file`, file `1YFCFP5MQVPWWzAA6ILpp3`,
frame `Light mode v2` = `2042:8`, About group `2075:373`), **[PX-D]** = pixel sample
of `/tmp/arena-coding-uploads/image-22.png` (a Figma **canvas screenshot**, 1249×904,
frame rendered at 0.9219 px per design unit, frame top at y≈78, frame left at x≈305),
**[PX-L]** = pixel sample of the attached `Light mode v2-2.jpg`.

## 0. The attachment is not the design

`Light mode v2-2.jpg` (2048×2154 = 1280 CSS px @1.6) is a capture of the **live site**,
not an export of frame `2042:8`. Two proofs:

| region | capture [PX-L] | shipped code | design [PX-D] |
|---|---|---|---|
| ribbon plate | `#f07848` | old solid `#eb6040` (pre-`dc31297`) | `#e45430` |
| section field | `#FFF2D8` | `--about-bg: #fff2d9` ✓ | `#fff2d9` ✓ |

`#f07848` is the **pre-`dc31297`** plate, so this capture was taken before that commit
shipped. Judge it as "the site looked like this", not "the design looks like this".
Design truth for this pass = **[JSON]** + **[PX-D]**.

## 1. Findings, ordered by how much they change the render

### F1 — the stepped horizon is a monotone ramp; the design is a double hump (PLACEMENT)

The ten rects of `2073:334` **[JSON]** have tops (group units) `16, 5, −6, 10, 15, 13, 22, 13, 5, −11`
and heights `83, 83, 83, 83, 83, 83, 83, 101, 126, 150`. Anchored to the highest strip that is a
rise of `0, 11, 28, 17, 22, 20, 6?`… — the shape is: low, **peak at strip 3**, back down to a
**valley at strip 7**, then a second, taller climb to strip 10. A W, not a ramp.

Measured independently off the canvas screenshot — the first row whose colour is warm cream,
26 columns across x 305→1249 [PX-D]:

```
x        323 359 395 432 | 468 504 541 577 | 613 649 686 722 | 758 795 831 | 867 904 940 976 | 1013…1121 | 1158 1194 1230
top      184 184 184 184 | 169 169 169 169 | 155 155 155 155 | 176 176 176 | 182 182 182 182 | 167         | 154 154 154
rise      0   0   0   0  |  15  15  15  15 |  29  29  29  29 |   8   8   8 |   2   2   2   2 |  17         |  30  30  30
```

Peak → valley → peak, span **30 px = 32.5 design units = 40.7 CSS px @1280**. The two sources
agree on the shape and on the amplitude to within 1 px.

Shipped `index.html` uses `--step-y: 63, 52, 41, 57, 62, 50, 40, 20, 10, 0` — a **monotone
descent** (amplitude 63 CSS px = 1.55× the design) that never drops back at strip 7.

**Fix X1.** Keep the existing mechanism (`.about__steps` grid, uniform row, per-strip
`margin-top`, bottoms flush inside the cream so no tab ever floats) and replace only the ten
values with `t_i − t_min` scaled ×1.25: **34, 20, 6, 26, 33, 30, 41, 30, 20, 0**. Container
`top: −64px` / `height: 80px` and the `×0.45` mobile rule are untouched, so the section's box
and every element below it stay exactly where they are — only the skyline silhouette changes.

### F2 — the bio card's paper filter muddies a plate that the design paints flat (TEXTURE)

Design card plate [PX-D]: dominant bin `#fce4a8`/`#ffe5b3` holding 98 % of a 70×50 patch,
lumSD **14.7** (≈ flat once the 2 % of flame/text pixels are excluded).

Shipped: `.about__bio-union { fill: var(--bio-card-bg) }` = `#ffebc6`, then
`filter: url(#bio-paper-texture)` — `feColorMatrix` tint `0.86 0.62 0.24`, alpha row
`0 0 0 0.26 0`. The turbulence alpha is itself noise in `[0,1]`, so the effective overlay
alpha sweeps the **full** 0 → 0.26 range, mean 0.13:

* mean composite = `#fadfb2` → ΔE76 **3.1** from the design's `#ffe5b3`;
* the blue channel alone swings 162 → 198 (**±18**, ≈ 9 % of the plate) — coarse blotching,
  the "dirty paper" look, and `--about-bg` next to it is deliberately flat.

**Fix X2.** Retune the same filter (no asset, no var, no markup-structure change):
alpha row `0 0 0 0.13 0.13` (so α ∈ [0.13, 0.26], mean 0.195, half the swing) and tint
`1.0 / 0.867 / 0.508`. The mean factor per channel becomes `1 − α(1 − T)` = 1.000 / 0.974 /
0.904 → `#ffebc6` × that = **(255, 229, 179) = `#ffe5b3`**, i.e. the design's plate exactly,
with the mottle reduced to G ±2 / B ±6.

### F3 — the warm wash is drawn to the wrong ellipse (PLACEMENT + TEXTURE)

Node `2075:372` "radial texture" **[JSON]**: 362×422 at (−115, 49), `cornerRadius 15`,
`GRADIENT_RADIAL` fill at **opacity 0.42**, handles center (0.5, 0.5) → (0.5, 1.0), stops
`#eeab2b` → `#f5f0e0`. Figma maps the unit circle onto the box, so the gradient's ellipse is
**inscribed** (rx = 50 % of the width, ry = 50 % of the height).

Shipped `.about__aura` writes `radial-gradient(ellipse at 50% 50%, …)`, and CSS's default size
keyword is **farthest-corner**: for the ~316×400 box the radius reaches √(158² + 200²) = 255
instead of 158/200 — the amber bleeds ~1.6× past the design's pool, into the wordmark and the
deck, which is why the wash reads as a page-wide haze rather than a warm pool. It also fades to
`transparent` at 78 % instead of the design's `#f5f0e0` end stop.

**Fix X3.** `ellipse closest-side at 50% 50%` in both themes, and the light variant's outer
stop becomes `rgba(245, 240, 224, …)` (the design's `#f5f0e0`). Colours/alphas per theme stay as
shipped.

### F4 — the field needs **no** grain (hypothesis rejected by measurement)

My first hypothesis was "the page-wide `.bg-texture` is `position: fixed; z-index: 0`, the
section is `z-index: 2`, so the About cream never gets grained — add an About-local grain
layer". The design says otherwise: a 50×60 patch of the About field **away from every node**
measures `#fff2d9` with **lumSD 0.00 and edge gradient 0.00** [PX-D] — the comp's cream is
perfectly flat, and the only `TEXTURE` effects in the group belong to the wash node
(`noiseSize 4, radius 38.02, clipToShape false`) and the wordmark. Shipping a section-wide grain
film would *create* a difference from the design. **Not doing it.** Recorded so nobody
re-litigates it, and pinned by a gate check that `--texture-image` still has exactly one
consumer.

### F5 — the wordmark is already right

Design MUSIKA ink = dominant bin `#d0c0a0` on `#f8e8c8` [PX-D]; capture = `#d0c0a8` on `#f8e8d0`
[PX-L]. ΔE76 18.2, contrast 1.62:1 in both. No change.

### F6 — the ribbon plate: the JSON and the pixels disagree (needs a call, see §3)

**[JSON]** `2119:235` (the plate inside `2119:237`, rotation −8.51°): fill `#f9d7d7`,
`blendMode MULTIPLY`; text `2081:624` fill `#fff2d9`, `blendMode SCREEN`.
**[PX-D]** the rendered ribbon: dominant bins `#e45430` / `#e4543c`.

`#f9d7d7` **cannot** multiply to `#e45430` over any backdrop the ribbon actually crosses:
over the card `#fce4a8` → `#f6c08e`; over the field `#fff2d9` → `#f9ccb7`; over the flame's
`#9a3333` → `#962b2b`. `#e45430` is a solid painted stroke (the layers panel shows the group's
thumbnail as a raster), so `dc31297`'s multiply plate — right for the geometry, wrong for the
hue — is what makes the shipped ribbon look pale. Numbers for both options are in §3.

## 2. What ships in this pass

X1 (ten inline values), X2 (one `feColorMatrix`), X3 (two gradient declarations), X5 (the
`#e4553d` ribbon plate, §3), cache bump `styles.css?v=60 → 61 → 62`. No asset edits, no JS, no
change to `.about__steps` geometry, `.deck-card__tag`, or any `min()`/`object-position` value
that the "undo" reverted.

## 3. Ribbon plate — DECIDED: option (c), shipped as X5

The three options were (a) keep `#f9d7d7` × multiply, (b) solid comp red with no blend, (c) keep
the node's multiply and deepen the plate. **The user chose (c)** on 2026-12-20:
`.about__badge-bg { fill: #e4553d }`, `mix-blend-mode: multiply` and the ink label exactly as
`dc31297` shipped them. `assets/about/about-badge.svg` is untouched and still exports `#f9d7d7`
— the asset stays the design truth for the *shape*, and the gate now asserts it (`design:
about-badge.svg still exports the node fill`), so re-encoding it is a failing state. This is the
same split as X2: the var/asset is history, the composite is what the eye sees.

| backdrop | composite | ΔE76 vs the comp's `#e45430` | ink `#1d1d1d` | cream `#fff2d9` |
|---|---|---|---|---|
| union plate `#ffe5b3` | `#e44c2b` | **3.60** | 4.31:1 | 3.53:1 |
| page field `#fff2d9` | `#e45134` | **2.85** | 4.44:1 | 3.43:1 |
| flame `#9a3333` | `#8a110c` | 29.6 | **1.74:1** | 8.75:1 |
| flame stroke `#1a1717` | `#170806` | 85.3 | **1.16:1** | 17.65:1 |

The old `#f9d7d7` plate measured ΔE76 **52.0** from `#e45430` over the union — a visually
different ribbon, which is the disagreement that made the question worth asking.

**Cost of (c), stated plainly.** `.about__badge-text` is `clamp(11px, 1.1vw, 15px)` at weight
800, i.e. *not* WCAG-large (that needs ≥ 18.66 px bold), so 4.31:1 sits a hair under the 4.5:1
AA-normal bar rather than clearing it. And where the ribbon crosses the flame the ink drops to
**1.74:1** (1.16:1 on the dark stroke paths) — soft-to-invisible lettering in that band. That is
not new (`#f9d7d7` over `#9a3333` was already 2.15:1) but the deeper plate makes it worse, and
the flame backs most of the ribbon's box in the shipped layout: `.about__badge` is
`clamp(98px, 25.4cqw, 169px)` against a 152 px `.about__flame`, same grid column and row, so the
overlap is real rather than theoretical.

Two checks pin the decision instead of approving it: `a11y: ink is NOT AA-normal at 15px` and
`a11y: KNOWN RISK ink over the flame crossing is ~1.74:1 (tripwire)`, which fails if the figure
moves so the choice gets re-read. The one-line alternative, if you want it:
`.about__badge-text { color: #fff2d9 }` — the design's own answer (node `2081:624`, cream with
`blendMode SCREEN`), 8.75:1 over the flame, 3.53:1 over the plate.


## 3b. Ask-32 — proportions, and the padding trap

"Fix proportion" had no new attachment, so the target came from the node geometry: for each
About element, compare its Figma offset **from the card's border box** against what the shipped
CSS produces. The card (`2119:231`) is 411×359.5 units at (92, 63.5); the shipped
`.about__bio-card` is 439 px wide at 1280 vw — derived by the gate from
`--hero-margin-left: clamp(22px, 4.07vw, 76px)`, `--hero-margin-right: clamp(22px, 3.84vw, 72px)`,
`gap: clamp(18px, 2.8vw, 44px)` and the `0.95fr / 1.25fr / 0.95fr` track, **not** typed: my first
hand-computation said 419 px because I subtracted `.about__inner`'s `clamp(32px, 5vw, 68px)`,
which is its *vertical* padding only (the horizontal padding is the two hero-margin vars).

Every design offset is expressed as % of the card's **width**, because the container is
`container-type: inline-size` — `cqh` would resolve against the small viewport, and switching to
`container-type: size` needs a definite card height, which is the F3 call already declined. So
`(design units ÷ 411) × 100 cqw`, exact while the card keeps its designed 411 : 359.5.

| element | node coords | % of card width | shipped before | delta @1280 |
|---|---|---|---|---|
| ribbon left edge | 147.09 | 13.40 % → 58.8 px | padding 56.3 + margin 0 = 56.3 | −2.5 px |
| ribbon top edge | 136.93 | 17.87 % → 78.4 px | padding 66.6 + margin 44 = 110.6 | **+32.2 px too low** |
| flame left edge | 124.02 | 7.79 % → 34.2 px | padding 56.3 − 5.1 = 51.2 | +17.0 px too far right |
| flame top edge | 72.47 | 2.18 % → 9.6 px | padding 66.6 − 46 = 20.6 | +11.0 px too low |
| flame width | asset 136.073 | 33.11 % → 145.4 px | 11 vw = 140.8 px ✓, capped 152 @1920 vs 221 needed | −3 % @1280, **−31 % @1920** |

**The trap that made this worth measuring:** the card already has ~56–66 px of padding on the
same axes. Writing `margin-left: 13.4cqw` — the obvious reading of "13.4 % from the card's left
edge" — would have put the ribbon at 115 px instead of 58.8 px, doubling the inset. So each
margin is `calc(<design %>cqw − <the card's own padding clamp>)`, and a named check asserts the
subtracted clamp is *literally* the one in `.about__bio-card`'s padding:

```css
margin-top:  calc(17.87cqw - clamp(52px, 5.2vw, 72px));  /* .about__badge  */
margin-left: calc(13.4cqw  - clamp(44px, 4.4vw, 66px));
margin-top:  calc(2.18cqw  - clamp(52px, 5.2vw, 72px));  /* .about__emblem */
margin-left: calc(7.79cqw  - clamp(44px, 4.4vw, 66px));
width:       clamp(100px, 33.11cqw, 220px);              /* .about__flame  */
```

The viewport-unit lines stay as the first declaration in each pair, so a browser without `cqw`
falls back to exactly what shipped before. `dc31297`'s `25.4cqw` ribbon width and the reverted
`F4`/`D2`/`D3` decisions are untouched — F4 was `clamp(96px, 12vw, 172px)` in viewport units,
which is not this model and not this number.

Verified geometrically at both 1280 vw and 1920 vw: the ribbon's rotated box stays inside the
flame's box (which the multiply depends on, §3), and clears the union's real top edge (34.5 units,
the notch side) by 27 px / 50 px.

## 4. Verification, and its limits

There is no browser in this sandbox (no chromium/firefox/playwright) and Figma's export host is
outside the egress allowlist, so nothing here is a screenshot diff: **[PX-D]** numbers are pixel
values read off the attached Figma canvas screenshot with ImageMagick, **[JSON]** numbers are the
REST API's own geometry, and the shipped side is verified statically — `tests/verify_about.py`
grows to cover X1/X2/X3/X5 plus negative probes (old ramp values absent, ramp is not monotone, no
new `--texture-image` consumer, no farthest-corner gradient left in the About block, ΔE of the
predicted composite vs the design plate, cache ref). Served-vs-disk is checked with `cmp`.
Actual rendered pixels still need one human look at the live preview.

Gate result: **145 / 145 PASS** (Ask-31 ended at 119; Ask-32 added the proportion engine) (was 91; +28 for X1–X5, the F4 rejection guards, and the delta
allow-list). 23 negative probes across `/tmp/neg4`, `/tmp/neg5` and `/tmp/neg6`, each exiting non-zero with a
named check. `/tmp/neg4`: old ramp restored, monotone ramp, flat horizon, tint reverted, coarse
mottle, farthest-corner reverted, a `.about::after` grain layer added, `--bio-card-bg` changed,
stale cache ref, band box moved, deck-tag touched, wash stops altered. `/tmp/neg5`: plate
reverted, plate set to an arbitrary red, **badge asset re-encoded** (three checks), label flipped
to cream, second stale cache ref, blend mode removed.

One probe failed to fire at first and the *probe* was wrong, not the gate: `n4-text-cream`
prepended a `color` declaration, and `prop()` reads the last one (CSS last-wins), so the
stylesheet genuinely still said ink. Rewritten to edit the declaration in place it fails three.

**A gate bug found while writing this:** `lab()` in `tests/verify_about.py` divided each
channel by 255 and then called `lin()`, which divides again — so every ΔE76 the suite reports
was compressed toward 0 (the dark-plate check printed `dE76=0.01` where the true value is
**2.48**). Fixed, and the whole suite re-validated: the conclusions do not change (2.48 is still
well under the `< 5` "the multiply would have erased the ribbon" threshold), but X2's `< 2`
threshold would have been toothless without the fix — probe 03 only started failing
`card: composited plate == design` once the maths was correct.
