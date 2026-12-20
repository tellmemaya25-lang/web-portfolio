# About layering — profile on the bottom edge, readable copy, and the textured radial (plan)

Ask 37. Two instructions shipped, one planned. Branch `arena/bd6d9aca-web-portfolio`,
`styles.css?v=65` (`main.js` stays `?v=25` — this ask is CSS-only).

---

## 1. What was asked, and what the attachments actually were

> "Move the profile layer on top and shift it to the right by 20%, including the hobby and music
> text layer. Place the image at the bottom edge. Note: a black banner is at the bottom with the
> text 'I build simple and engaging visuals.' Also plan to put a textured radial background below
> the profile image. The texture is seen through the Musica text and the About Me logo."
>
> "Increase image-1.png to a standard readable size and increase the scale of the profile image to
> occupy 80% of the vertical space. Place the bottom of the image snug against the bottom edge."

**The filenames mislead, so both were opened rather than assumed:**

| File | What it is | Consequence |
| --- | --- | --- |
| `image-1.png` | 933 × 384, the Figma canvas **overview of three artboards** (`Light mode v2`, two `hovered/expanded`). Each artboard is scaled to ~300 px wide, so its body copy renders at ~3 px — no resampling can make that legible. | It is a *reference*, not an asset. It is not in the repo and there is nothing to "increase" on disk. The actionable reading is the one below. |
| `image-24.png` | 290 × 375 crop, **a screenshot of the live site's bio copy**, not a design export. Proof: every word is capitalised ("And", "About", "Crafting") which only happens because of `text-transform: capitalize` in our own CSS; Figma stores sentence case. | It is evidence that `.about__bio p` renders too small. "Increase … to a standard readable size" = raise the bio copy. |

The bio copy was `font-size: clamp(11px, 0.88vw, 13.5px)` — **11.3 px at 1280 vw**, and capped at
13.5 px at *any* width, at weight 300 with `-0.03em` tracking. That is under every body-text baseline
(16 px), which is what the crop is showing.

---

## 2. Shipped: the profile cluster

All of it lives in one new `@media (min-width: 1081px)` block in `css/styles.css`.

### 2.1 80% of the vertical space, aspect-locked
```css
.about__persona { width: calc(80vh * 0.8613); width: calc(80svh * 0.8613); }
```
`0.8613` is **not a taste number** — it is the cutout's own intrinsic 832/966. Keeping the box
*width-driven* (as the rest of the file already is) means the image height still resolves from the
asset, so `height: auto` on `.about__portrait-main` survives and the 1.287× vertical stretch Ask-35
removed cannot come back. The gate now recomputes the constant against the PNG's IHDR.

`svh` matches the `min-height: 100svh` that defines "the full viewport" for this section; `vh` is the
fallback line and comes first.

### 2.2 Snug against the bottom edge
The bottom edge in question is the **creed band's** bottom (that is the black banner the note refers
to: `.creed`, `aria-label="I build simple and engaging visuals"`, the last child of `.about`). Two
mechanisms had to change to make the edge reachable:

1. `.about__inner { align-content: stretch }` at ≥1081. Ask-34 centred the single grid row in the
   slack, which float the cluster 58–240 px above the edge depending on window height. Nothing else
   moves: `.about__bio-card` and `.skill-deck` are both `align-self: center`, and an item centred in a
   *stretched* row sits on exactly the same centre line as one in a *centred* row (both are `C/2`).
   Ask-34's `align-content: center` stays in force for 861–1080, where the grid has two rows and a
   row-bottom anchor would not be the section's bottom edge.
2. `.about__persona { margin-bottom: calc(-1 * var(--creed-h)) }`, where
   `--creed-h: calc(clamp(16px,2.1vw,30px)*2 + clamp(18px,4.3vw,56px)*1.08 + 1px)` is the banner's
   own height derived from the *same* declarations `.creed` uses (2×padding + line-height×font-size
   + the 1px top border). It is not a magic 114px, and the gate recomputes it from the `.creed` rule
   so the two cannot drift apart.

`.about__portrait` loses its own overlap (`margin: 0`, `width: 100%`) — the cluster box now owns it.
`.about__portrait-shadow` moves from `bottom: -2%` to `0`, because `.about` is the last section with
`overflow: visible`, and that sliver would otherwise paint below the page edge onto `--bg-base`.

### 2.3 The 20% shift — `left`, not `transform`
```css
.about__persona { left: 20%; }
```
Two deliberate reasons:
- **`transform` is not available here.** `initAboutReveal()` animates `.about__persona`'s transform
  for the entry reveal (Ask-34), and GSAP overwrites the *whole* `transform` property — a CSS
  transform would be erased on the first scroll. `left` on a `position: relative` grid item is
  permanent, causes no reflow, and carries the aura, the HOBBY label and the MUSIKA wordmark along
  with the portrait ("including the hobby and music text layer").
- **Percentages resolve against the grid column**, so it scales: 67 px at 1280, 75 px at 1440,
  102 px at 1920.

**Decision made without you (the question dialog was skipped):** 20% of the *column*, not of the
section (256 px at 1280, which would put her over the skill deck) and not of her own width
(110 px). If you want either, it is a one-line change: `left: 20%` → `left: 256px` (section-relative)
or move it to `margin-left: calc(-1 * ...)`.

### 2.4 On top
`.about__persona { z-index: 6 }`, above `.about__bio-card` (3) and `.skill-deck` (4). The persona
becomes a stacking context, which is harmless: its children keep their own order (aura 1, hobby 2,
portrait 5). `pointer-events: none` is already on `.about__portrait`, so covering the card costs no
clicks.

### 2.5 Scope
| Range | Behaviour |
| --- | --- |
| ≥1081 | new: 80 % height, bottom flush, `left: 20%`, `z-index: 6` |
| 861–1080 | **untouched** — two-row grid, Ask-34 centring, `margin-bottom: 0` |
| ≤860 | **untouched** — stacked, `margin: 0 auto`, `width: min(74vw, 300px)` |

---

## 3. Shipped: the bio copy

```css
.about__bio p { font-size: clamp(15px, 1.25vw, 17px); line-height: 1.6; letter-spacing: -0.01em; }
```
15 px floor (so nothing renders below a readable size), 16 px at 1280, 17 px from ~1360 up.
`line-height` 1.7 → 1.6 and the tracking halved, because the card's *height* comes from this copy:
with the old ratios the block would have grown ~45% and pushed the About section past the viewport;
this way it grows ~15% (≈516 px of copy at 1280 → a ≈617 px card).

`font-weight: 300` and `text-transform: capitalize` were **left alone** — you asked for size. Both are
cheap follow-ups if 300 still reads thin at 16 px (`400` is the next lever; the Title Case is Figma's
own intent).

### Measured collision (alpha silhouette vs the text column, not eyeballed)
Scanned `assets/about/portrait-cutout.png`'s own alpha and projected it through the layout model:

| viewport | image | worst overhang into the copy column |
| --- | --- | --- |
| 1280 × 800 | 551 × 640 | **5 px** (≈2 characters) on the lowest lines; 29 px only in the band that sits over the black banner, where there is no copy |
| 1440 × 800 | 551 × 640 | 0 px |
| 1920 × 1080 | 744 × 864 | 0 px |

So she stands in front of the banner and the card's padding, and the sentences stay clear.

### 3.1 But the ABOUT ME ribbon does get grazed — measured, indicative

The same scan against the ribbon's box (`x = card content start + 13.4cqw`, its vertical band taken
from the card's two grid rows rather than rendered, so ±):

| viewport | rightmost silhouette edge in the ribbon's band | overlap into the plate |
| --- | --- | --- |
| 1280 × 800 | 538 | **≈57 px** of a ~145 px plate |
| 1440 × 800 | 552 | ≈12 px |
| 1920 × 1080 | 743 | ≈25 px of a ~220 px plate |

That is the direct cost of "on top" + 80% scale + a 20% right shift, and it matters for §4: you asked
for the texture to be seen **through the About Me logo**, which needs the logo visible. Levers, in
ascending order of disruption: `left: 20%` → `left: 8%` (≈13 px, removes most of it at 1280);
`80svh` → `70svh`; or drop the cluster's `z-index` below the card's 3 (contradicts "on top").

---

## 4. PLANNED, NOT SHIPPED: the textured radial below the profile

> "plan to put a textured radial background below the profile image. The texture is seen through the
> Musica text and the About Me logo."

Reading: one radial field sits **behind** the profile; where the MUSIKA wordmark and the ABOUT ME
ribbon overlap it, their letterforms/plate act as *windows* onto the texture instead of solid fills.

### 4.1 Two hard constraints already on the books
- **F4 was rejected by measurement** — the About section must not gain a section-wide grain film
  (`tests/verify_about.py` pins `--texture-image` to exactly one consumer and forbids `.about::before/after`).
  Any grain therefore has to be *contained to the radial patch*, not tiled across the section. This
  is the single biggest risk in the plan: the cheapest implementations are exactly the ones that add
  a broad overlay.
- **The ribbon's paint is a standing decision** (Ask 32): `fill: #e4553d` + `mix-blend-mode: multiply`
  + dark ink, with the accepted 10.97 → ~4.3–4.4:1 contrast drop. If the plate becomes a window onto
  a texture, that rendered colour changes and the gate's colour pins (`card: ribbon plate`, the dE76
  checks against the comp) must be re-derived, not deleted.
- `--texture-image` has exactly one consumer **by gate design**; a second one needs that check
  retargeted on purpose.

### 4.2 Where the radial lives
`.about__aura` is already a radial *inside the cluster* (`ellipse closest-side`, `#eeab2b` stops, its
own dark-theme variant, `z-index: 1` — below the wordmark at 2 and the portrait at 5). After §2 it now
moves and scales with the profile, so "below the profile image" is already its position. Recommended:
**evolve `.about__aura` into the textured field** rather than adding a fifth layer — no new element,
no new stacking context, and the Ask-37 shift carries it for free.

### 4.3 Mechanism options

| id | mechanism | registration between the two windows | grain risk | cost / risk |
| --- | --- | --- | --- | --- |
| **T1** | `background-clip: text; color: transparent` on `.about__wordmark` + `.about__badge-text`, painting the radial into the glyphs with `background-attachment: fixed` so both sample one viewport-space field | good on desktop; **iOS Safari treats `fixed` attachment as scroll-local** | contained ✓ | cheapest, but loses the existing `filter: url(#musika-grain)` edge (a displaced `background-clip: text` is not the same render path) and the fallback for unsupported `background-clip: text` must keep the text visible (`color: transparent` outside a `@supports` = invisible headline) |
| **T2** | CSS `mask-image` with an SVG `<mask>` built from `<text>`/`<path>`, over a separate radial layer | needs `maskUnits: userSpaceOnUse` and identical placement math | contained ✓ | the string is duplicated into an SVG (a11y fine — the whole block is `aria-hidden`), but responsive font sizing has to be re-derived in SVG units |
| **T3 (recommended)** | Render **MUSIKA as SVG `<text>`** in a small inline SVG and cut it out of a textured `<rect>` with `<mask>`; do the same for the ribbon by putting the texture `<rect>` inside the existing `.about__badge-bg` SVG and clipping it to the plate path | one `<defs>` radial + `patternUnits="userSpaceOnUse"` gives a single continuous field across both columns | `feTurbulence` at a contained `<filter>` region — the file already ships four such filters (`#musika-grain`, `#hobby-grain`, `#bio-paper-texture`, `#flame-watercolor`), so the idiom is established | biggest diff; must keep the visible text node for a11y or make the SVG copy the accessible one, and the wordmark's `writing-mode: vertical-rl` + `rotate(180deg)` become SVG transforms |
| **T4** | Texture layer *above* the text with `mix-blend-mode: multiply/screen` scoped to `.about__persona` | n/a (it is an overlay, not a knockout) | **fails F4's spirit** — a blend film over the cluster | cheapest visual but not what "seen through" describes |

Recommendation: **T3**, with T1 as the fallback if you want it without touching the markup. Either
way the texture should be a *new* self-contained radial (its own vars), so `--texture-image`, the
`#fff2d9` / `#ffebc6` palette pins and the ribbon's multiply stay untouched.

### 4.4 Interaction with what already moves
- Ask-34 scrubs the ten ridge columns; a knockout wordmark over a moving field means the texture
  shifts under the letters as you scroll. Test that it reads as depth, not shimmer — `scrub: 0.6`
  makes it slow, and the ridge is behind the cluster (`z-index: 1` vs `6`).
- Dark theme needs its own radial stops (`.about__aura`'s dark variant is much weaker: 0.2 → 0).
- The reveal fades `.about__persona` from `opacity: 0` — a masked SVG inherits that fine.
- No `prefers-reduced-motion` implications: the texture is static.

### 4.5 What I need from you before building it
1. **T1 or T3** (viewport-locked background-clip, or a real SVG knockout).
2. Should the **ABOUT ME plate** lose its `#e4553d` fill where the texture shows through, or should
   the texture only replace the *text* ("About me") inside the ribbon?
3. Radial extent and centre: centred on her chest (as `.about__aura` is now) or larger, spanning to
   the ribbon in the next column?

---

## 4bis. Ask-38 — the same composition on mobile (shipped, `styles.css?v=66`)

You sent `image-25.png` (573 × 752, a 1:1 CSS-px screenshot of the current build — the bio lines
measure 23–24 px apart, which is `line-height: 1.6` at the 15 px floor) with two red annotations.
Decoded by pixel measurement, not by eye:

| annotation | measured | meaning |
| --- | --- | --- |
| horizontal line at **y ≈ 499**, arrow from the cutout's bottom | the cutout's canvas bottom is **y = 462**, the bio card's top edge is **y = 494** (`#fff2d9` → `#ffebc6`) | the profile should stand **on** the card's top edge instead of floating 28 px (the grid `gap`) above it |
| vertical line at **x ≈ 153**, y 132–325, arrow from the MUSIKA ink (x 23–80) | the cutout's canvas left edge is **x = 137** (`width: min(74vw, 300px)`, `margin: 0 auto` in a 527.7 px column) | the wordmark should move right to sit against the figure — line = canvas edge **+16 px** |

Two tokens make that non-drifting:

```css
--inner-gap: 28px;                              /* read by .about__inner's gap AND the drop */
--fig-w: min(74vw, 300px);                      /* read by the figure AND the wordmark anchor */
.about__persona { top: var(--inner-gap); }
.about__hobby  { left: calc(50% - var(--fig-w) / 2 + 16px); }
```

* **`top`, not `transform`** — the same GSAP trap as §2.3: `initAboutReveal()` owns this element's
  `transform`. Probed: replacing `top` with `transform: translateY(28px)` fails the gate.
* Shifting the **persona** (not the figure) carries the aura, HOBBY and MUSIKA together, so they
  cannot drift from each other; a relative offset leaves the row height — and therefore the card's
  position — completely alone.
* `50% - var(--fig-w)/2` **is** the figure's centred left edge (it is `margin: 0 auto`), so the
  wordmark stays glued to the cutout at any width instead of hard-coding 153.
* **No size change on mobile.** You asked for 80 % of the vertical space on desktop; at 573 px that
  would be a 602 px figure inside a section that is already ~2500 px tall, colliding with the card
  and the deck. Say the word if you want a mobile scale ramp too.
* Scope is **≤860 only**. 861–1080 (two-row grid) and the Ask-37 desktop block are untouched — both
  asserted by the gate so a future edit cannot drift them.
* Not done: bumping the cluster's `z-index` at ≤860. Nothing overlaps it there today (the figure is
  already `z-index: 5` against the card's `3`), and after a 28 px drop the aura and wordmark still
  stop short of the card's edge.

---

## 4ter. Ask-39 — the dark-theme crop, and pushing her INTO the card (`v67`)

`image-26.png` is 368 × 442. It is **not** a 1:1 CSS-px screenshot: the flame's rendered height is
fixed by CSS (`clamp(100px, 33.11cqw, 220px)` × 186/128) at ≈156–186 CSS px, but its pink pixels run
≥200 in the crop — so the capture is **2× DPR**, i.e. ~368–430 CSS px wide.

With that, two facts fall out:

| measured (device px) | in CSS px | what it is |
| --- | --- | --- |
| cutout hem at y=171 → card top at y=226 | **27.5** | exactly the 28px `gap` that **Ask-38 / `v66` already removed** — so this crop predates the fix that is now live |
| the band y=172–225 reads (17,15,13) against page `#141210` (20,18,16) | 3–4 units darker | **not layout space**: it is `.about__portrait-main`'s `filter: drop-shadow(0 28px 24px rgba(0,0,0,0.25))`, which on a near-black background reads as an empty strip rather than a shadow |

So the crop showed a stale paint *and* a dark-theme artifact. Both worth knowing before changing
geometry.

**The change:** she no longer stops flush with the card's top edge, she stands into it —

```css
--profile-overlap: 12px;                                   /* new token, declared once */
.about__persona { top: calc(var(--inner-gap) + var(--profile-overlap)); }   /* 28 + 12 = 40 */
```

12 is budgeted, not guessed. In `image-25.png` (573 CSS px, 1×) her hem was at y=462 and the ABOUT ME
plate's top at y=509 — **47px of clearance**. Ask-38 spends 28 of it; 12 more still leaves the plate
7px clear. `tests/verify_about.py` asserts `28 + overlap ≤ 47`, so raising this knob cannot silently
cover the logo you also want the texture seen through. Still `top`, never `transform` (GSAP owns it),
still no re-scaling on mobile (`width: var(--fig-w)`), still `≤860` only.

**Not done, deliberately:**
- No dark-theme rule for the drop-shadow. The shadow is a light-cream affordance; on `#141210` it is
  invisible as a shadow and only smears the background. The honest fix is a theme-scoped
  `--portrait-shadow`, which belongs with the textured radial below her (§4) — that radial is exactly
  what stops the black shirt dissolving into a black field. Say the word and I'll do both together.
- No mobile size change (see §4bis).

---

## 5. Verification

- `python3 tests/verify_about.py` → **237 PASS / 237** (§14 Ask-37, §15 Ask-38, §16 Ask-39 (section 14 = Ask-37, section 15 = Ask-38;
  the `v64 → v65 → v66 → v67` pin and its `ALLOW_DELTA` were regenerated from `git diff -U0 dc31297`).
- **9 Ask-39 probes**, each caught by a named check: overlap 0 / 40 / declared twice / written as a
  literal in `top` / written as a `transform` / leaked into the 861–1080 block, the figure re-scaled,
  a stale cache ref, and a dark-theme `.about__persona` override.
  Two of my own checks were broken by that round and fixed: one ended in `or True` (could never
  fail), and the dark-theme guard scanned *inside* the braces when the selector it must catch sits
  *before* them — it passed on the very probe written to fail it.
- **17 Ask-38 negative probes**, each caught by a named check: `top` → literal 28px, `gap` → literal,
  `--inner-gap` declared twice, `top` → `transform`, hobby `left` → hard-coded 153px, the +16px inset
  removed, `--fig-w` resized to 340px, the figure's width re-inlined, `min-height` dropped, a `top`/
  `left` override added in the 861–1080 range, a grain pseudo-element re-added, the desktop shift
  removed, stale cache refs.
- `node tests/verify_scroll_reveal.js` → **26 PASS / 26** (Ask-34's reveal is unaffected; the block is
  CSS-only, `main.js` unchanged).
- `python3 tests/freeze_deck_table.py` → unchanged (`a598f74315739e2b`).
- Section 14 deliberately keeps two **ask34-intact** checks so this change cannot silently undo the
  previous one: the 861–1080 centring still exists, and both centred columns still carry
  `align-self: center`.
- **Not verified in-sandbox:** there is no browser here. Every number above is derived from the CSS
  clamp arithmetic plus the PNG's own alpha, which is sound for geometry but says nothing about how
  the composition *looks*. Judge that in the live preview.
