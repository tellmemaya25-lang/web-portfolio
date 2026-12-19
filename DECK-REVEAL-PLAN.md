# Deck reveal plan — expand the hovered strip without swapping images

Status: **M1 implemented** (see `css/styles.css` `[data-active="N"]` rules, `styles.css?v=38`).
The 10% neighbour floor from §4 was chosen; `min visible collapsed strip = 10.00%`, `order
violations 0/5`, `worst own travel 15.92%`, all asserted by `/tmp/verify_deck.py` (19 checks).
M2 / M3 / M4 remain unimplemented — the tables above are kept for reference. Geometry only;
the trigger work (`data-active`, static columns) shipped in `40a9a0b` / `9a9a4fc` / `fc48d8a`
and was not re-opened.

## 1. What "swapping" actually is

Every model below was measured on the deck's own percentages (`left`/`width` of the five
strips, as a % of the deck's 55.13vw box). *Travel* = how far a strip's centre moves from
its resting place, i.e. how far its poster artwork slides sideways on screen. On the 1024
artboard the deck is 564px wide, so **1% of travel = 5.6px**.

The shipped table sends whichever strip is active to `left: 0`. That is not a squeeze, it
is a relocation: the active strip crosses over every strip that was to its left, and the
four survivors slide right to make room. So identity and position come apart, and the same
screen coordinate shows a different project before and after the hover.

| active | own centre travel | left-to-right order after | order violated? |
|---|---|---|---|
| 1 Poster design | 15.9% | 1 2 3 4 5 | no |
| 2 Video editing | 3.6% | **2** 1 3 4 5 | **yes** |
| 3 Photography | 23.1% | **3** 1 2 4 5 | **yes** |
| 4 Mobile dev | 42.6% | **4** 1 2 3 5 | **yes** |
| 5 Web design | **62.1%** (350px) | **5** 1 2 3 4 | **yes** |

Four of five states break the sequence, and the other four strips travel up to 48.2%
(272px) to the right. Strip 1 is the only state that keeps the order — nothing is to its
left to cross — which is why the Figma artboard depicts exactly that one, and why it has
looked correct only in that corner.

A second, smaller contributor: `object-fit: cover` + `object-position: top center` shows
17.3% of a poster's width at rest and 42.3% expanded. The crop is centre-anchored, so the
poster's centre rides the box's centre. Travel therefore *is* the image swap; hold the
centre and the reveal reads as the strip you pointed at opening up.

## 2. Acceptance criteria

1. The active strip is the only one revealed (colour, `filter: none`, no veil) — already true.
2. Left-to-right identity order `1 2 3 4 5` holds in **every** state. (Today: 1 of 5.)
3. No strip travels far enough to read as a different image at the same position.
4. Neighbours stay on their own side of the deck; the leftmost and rightmost strips stay pinned to the deck's edges, so the silhouette never changes shape.
5. Every collapsed strip keeps enough width to show its keyline, its label and some artwork.
6. Unchanged standing rules: one seam keyline (`width = pitch + 1`), no daylight, no upward translation, overlay filter on all five at all times, text lower-third and centred, expanded width 53.84% where the deck allows it.

## 3. Options

### M1 — centre-anchored squeeze · **recommended**

The active strip opens outward from its own resting centre, clamped inside the deck. The
strips to its left compress within the space left of it, the strips to its right compress
within the space right of it, and each group is anchored to its outer deck edge.

| active | 1 | 2 | 3 | 4 | 5 | own travel |
|---|---|---|---|---|---|---|
| 1 | `[0.00, 53.84]` | `[52.84, 65.38]` | `[64.38, 76.92]` | `[75.92, 88.46]` | `[87.46,100.00]` | 15.9% |
| 2 | `[0.00, 11.00]` | `[10.00, 63.84]` | `[62.84, 75.89]` | `[74.89, 87.95]` | `[86.95,100.00]` | 6.4% |
| 3 | `[0.00, 12.54]` | `[11.54, 24.08]` | `[23.08, 76.92]` | `[75.92, 88.46]` | `[87.46,100.00]` | **0.0%** |
| 4 | `[0.00, 13.05]` | `[12.05, 25.11]` | `[24.11, 37.16]` | `[36.16, 90.00]` | `[89.00,100.00]` | 6.4% |
| 5 | `[0.00, 12.54]` | `[11.54, 24.08]` | `[23.08, 35.62]` | `[34.62, 47.16]` | `[46.16,100.00]` | 15.9% |

- Order violations **0/5**. Own-centre travel **≤ 15.9%** (90px), and **0%** for the middle strip.
- Worst travel of any strip 28.6%, and it belongs to a *neighbour* compressing right — that
  is the unavoidable cost of a 53.84% reveal; the alternative is burying the neighbour.
- Narrowest visible collapsed strip **10.0%** (the clamp), vs 11.6% today. Nothing disappears.
- Card 1 always at `left: 0`, card 5 always ending at `left+width: 100` → the deck's outer
  edges are pinned in all five states.
- **The state the artboard draws is preserved**: active 1 gives siblings at
  52.84 / 64.38 / 75.92 / 87.46 @ 12.54 wide against the shipped 52.96 / 64.47 / 75.98 /
  87.50 @ 12.51 — a maximum difference of 0.12%, i.e. invisible. Only the four states the
  artboard never drew change.

### M2 — grow left in place, neighbours frozen *(the version undone in `cf6216c`)*

Active keeps its resting right edge and reaches back to 53.84 wide; nobody else moves.
Order violations **3/5** — a strip growing left still crosses the strips it grows over —
and the narrowest visible collapsed strip is **0.0%**: activating strip 2 hides strip 1
entirely. Lowest travel for the neighbours (0%) but it conceals artwork instead of
compressing it, and the expanded strip sits in a different place for each strip, so it
does not meet criteria 2 or 5. Listed for completeness because it was already tried.

### M3 — no expansion, reveal only

Geometry never moves: hover/focus only lifts the greyscale, adds the colour and bolds the
label. **0% travel, 0 order violations**, trivially meets every "do not swap" reading, and
it is the safest option. It abandons the expanded-to-53.84% motion in the artboard.

### M4 — keep the shipped table

Nothing changes; the swap stays. Only worth choosing if the relocation is actually wanted
for strips 2–5 and the complaint was only about the flicker, which is already fixed.

## 4. Implementation, for the chosen model

1. **Rewrite the 25 `[data-active="N"]` rules** in `css/styles.css` (l.791–828) with the
   chosen table. Structure is unchanged — the trigger plumbing exists, so **no JS edits**.
   Active `left` becomes `0 / 10 / 23.08 / 36.16 / 46.16` instead of `0` five times.
2. **Update the geometry comment** (l.766–790) so it states the invariant that now governs
   the numbers — order preserved, outer edges pinned, centre travel ≤ 16% — rather than
   "Figma x 461→765", which only describes the strip-1 state.
3. **Leave alone**: rest table, `height: 100%` when active, seam convention `width = pitch + 1`
   (still one keyline, 1% tucked under the neighbour to its right), the always-on overlay
   `::after`, the veil excluding `.is-active`, label position, breakpoints.
4. **Extend the gate** (`/tmp/verify_deck.py`, run against the *served* stylesheet) with the
   four criteria, so this cannot regress silently:
   - sorted-by-left identity order equals `1 2 3 4 5` in all five states;
   - `card--1` left == 0 and `card--5` right == 100 in all five states;
   - every collapsed strip's visible width (after the active card covers it) ≥ 10%;
   - the active strip's own centre travel ≤ 16%, plus the existing fixed-point test (0/1000
     oscillating positions), no-daylight seams, and `REST_EDGES == CSS rest lefts`.
   A model that fails any of these cannot be committed.
5. Bump `styles.css?v=37 → v38`, `node --check`, brace depth 0, curl the served bytes.
6. **One commit**, message stating which criteria the numbers satisfy → `git revert` restores
   the shipped table in a single step.

## 5. Optional refinements, not included above

- **`object-position` compensation.** Strips 1 and 5 still slide 15.9% because the deck edge
  stops the frame from being centred. Two extra declarations per state could hold the
  poster's centre at the strip's resting centre instead. Needs its own arithmetic gate before
  shipping; proposed only if the residual slide reads wrong after M1 is live.
- **Exact dash rhythm.** `border-style: dashed` cannot reproduce Figma's `[12,12]`
  (`130:1046`); a `repeating-linear-gradient` keyline would. Separate change, separate commit.

## 6. Honest limits

No browser here: every number above is computed from the stylesheet, not rendered. The
order-preservation and travel claims are arithmetic and safe; how M1 *feels* — five strips
compressing around the pointer instead of one strip flying to the corner — still needs a
look on the live preview, and strips 2 and 4 do push a neighbour to the 10% clamp, which is
the tightest the design gets.

---

# PART B — Can the reveal show the image's full width?

Short answer: **strips 4 and 5 already do, on every viewport. Strips 1–3 do not, and cannot
at the shipped frame** — the box is narrower in aspect than the art, so `cover` eats width.
Closing it is possible, at a price that lands squarely on the 10% neighbour floor set in Part A.

## B1. The rule

Under `object-fit: cover`, width is cropped iff the box is narrower in aspect than the art:

```
boxAspect = revealWidth% × deckWidth / deckHeight  ≥  artAspect   →   no width crop
```

With the desktop deck (`55.13vw × 100svh`) and the shipped 53.84% frame, `boxAspect = 0.2968 × A`,
where `A` is the viewport aspect. Solving for the art in the repo:

| art | files | aspect | needs viewport ≥ |
|---|---|---|---|
| 760×1140 | flicker, sungsong, gryffindor (strips 1–3) | 0.667 | **A ≥ 2.246** |
| 600×1300 | daymark, ccs-pos (strips 4–5) | 0.462 | A ≥ 1.556 |

No mainstream screen is 2.246:1 except 21:9 ultrawides, so **1–3 are cropped on essentially every
desktop; 4–5 are not cropped anywhere** (1.556 sits below 16:9).

## B2. Measured, breakpoint-aware

`frac` = fraction of the poster's width visible inside the shipped 53.84% frame; `need` = frame
width (% of deck) that first removes the crop.

| viewport | band | deck px | strips 1–3 frac | need | strips 4–5 frac | need |
|---|---|---|---|---|---|---|
| 1280×720 · 1366×768 · 1536×864 · 1920×1080 · 2560×1440 | >1080 | 706–1411 × full | **79.2%** | **68.0%** | 100% ✓ | 47.1% |
| 1440×900 · 1920×1200 (16:10) | >1080 | 794 × 900 | **71.2%** | **75.6%** | 100% ✓ | 52.3% |
| 1512×982 · 1728×1117 (MacBook Pro, 16:10) | >1080 | 834–953 | ~72% | ~78% | 100% ✓ | ~53% |
| 3440×1440 (21:9) | >1080 | 1896 × 1440 | **100% ✓** | 50.6% | 100% ✓ | 35.0% |
| 900×1600 · 1024×1366 · 1080×1920 | 861–1080 | 423–508 × ~500 | 73.0% | 73.8% | 100% ✓ | 51.1% |
| 768×1024 · 834×1112 | ≤860 | 560 × 380 | **100% ✓** | 45.2% | 100% ✓ | 31.3% |
| 390×844 · 430×932 | ≤860 | 390–430 × ~330 | 98.2% | 54.8% | 100% ✓ | 38.0% |

Worth stating plainly: **the crop is a side-effect of the desktop deck being `100svh` tall.** The
≤1080 breakpoint shortens the deck to `min(68svh, 52vw)`, which is much closer to the posters'
aspect, so tablets already show the full width at the same frame.

## B3. Four ways to close the gap on strips 1–3

**A — widen the frame, keep it full height.** `--reveal-w: max(53.84%, min(CAP, calc(var(--deck-h) * var(--img-r))))`

| cap | 1920×1080 | 1440×900 | 1512×982 | sibling band |
|---|---|---|---|---|
| 53.84% (today) | 79.2% | 71.2% | ~72% | 11.5% = 122px |
| 65% | 95.6% | 86.0% | 87% | 8.8% = 93px |
| **68%** | **100%** | 90.0% | **86.6%** | 8.0% = 85px |
| 75.6% | 100% | **100%** | 96% | 6.1% = 65px |

Silhouette unchanged, one number to tune. But it only *reaches* 100% on 16:9; **16:10 laptops still
crop**, and pushing the cap high enough for them makes the four slivers 6.1% (~50px) wide.

**B — aspect-fit the revealed card.** `width: min(68%, calc(var(--deck-h) * var(--img-r)));
height: auto; aspect-ratio: var(--img-r)` with `bottom: 0` kept, so the strip grows down-anchored
and the box aspect equals the art's — **zero crop, zero letterbox, at every viewport, by construction.**

| viewport | box | poster width shown | empty band above | siblings |
|---|---|---|---|---|
| 1920×1080 | 720×1080 | 720px (was 570) | 0px | 8.0% |
| 1512×982 | 567×850 | 567px (was 449) | 132px (13.4%) | 8.0% |
| 1440×900 | 540×810 | 540px | 90px (10.0%) | 8.0% |
| 1024×1366 | 327×491 | 327px (was 259) | 42px (7.8%) | 8.0% |
| 390×844 | 214×321 | 214px | 0px | 11.3% |

It shows **more poster pixels than today at every size**, but the revealed strip stops short of the
deck's top edge by up to 13.4%, so the five strips are no longer top-aligned — which is what the
artboard draws, and it means animating `height`, contradicting the standing no-height-animation
instruction. Explicit sign-off needed.

**C — `object-fit: contain` on the active poster only.** Three lines, geometry untouched, 100% width
guaranteed everywhere. Cost is a letterbox: 225px (20.9%) empty at 1920×1080, 309px (31.5%) at
1512×982, filled by `--card-bg` under the maroon gradient. Also makes the art render *smaller* than
the crop did — it reads as the image shrinking when it opens.

**D — re-export the three 760×1140 posters to the reveal's aspect** (~0.53 → 604×1140). No CSS at
all, and the only option that keeps both the full-bleed silhouette and 100% of the *new* art — but
it permanently discards the posters' sides, and the strip is meant to tease a crop.

## B4. If A or B is chosen, the table should become formulas

Both need a viewport-derived width, which the 25 hard-coded rules cannot express. Proposal:
add `--deck-h` (the deck's height, overridden at each breakpoint — this also removes the duplicated
`min(68svh, 52vw)` literals) and `--img-r` per card, then replace the table with ~9 generic rules:

```css
.card-deck[data-active="1"], .card-deck[data-active="2"], .card-deck[data-active="3"] { --r: 0.6667; }
.card-deck[data-active="4"], .card-deck[data-active="5"]                 { --r: 0.4615; }
.card-deck[data-active] { --w: max(53.84%, min(68%, calc(var(--deck-h) * var(--r)))); }
/* active card centres on its own rest centre, clamped inside the neighbours' floors:
   left = clamp(10% * kL, var(--c) - var(--w)/2, 100% - var(--w) - 10% * kR)  */
```

Two traps to note: centring must **not** use `transform` (GSAP writes inline `x`/`scale` on every
card, which would clobber it) — use `left` + `margin-left`, or `left: 50%` with `margin-inline:auto`.
And per-card ratios mean the reveal is no longer one uniform width: strips 4–5 need only 47.1%, so
`max(53.84%, …)` must stay in the formula or those two would open *narrower* than today.

The gate extends accordingly: parse the formulas and evaluate them at the 16 viewports in §B2,
asserting the Part A invariants (order, pinned edges, ≥floor neighbours, no daylight) plus the new
one — `boxAspect ≥ --img-r`, i.e. zero width crop.

## B5. Decisions needed

1. Which guarantee: **B/C** are full width everywhere; **A** is full width only on 16:9 and 21:9;
   **D** needs new artwork; and doing nothing leaves a 20.8% width crop on 16:9 desktops.
2. If B: is an empty band of up to 13.4% above the revealed strip acceptable, and may I animate its
   height? Both are standing-rule deviations, so I want them in writing before touching it.

---

# PART C — Resolved with a lightbox instead of a wider frame

## C1. Why this beats A/B/C from Part B

Part B ended on a forced choice: full width *or* the 10% neighbour floor. A lightbox removes the
choice, because inside a dialog the image no longer competes with four siblings for a fixed-width
deck. What that buys, measured:

| | deck reveal today | lightbox |
|---|---|---|
| poster width shown (16:9 desktop) | 79.2% | **100%** |
| poster height shown (strips 4–5) | 87.4% | **100%** |
| cost to the collapsed strips | — floor 10% | **none, geometry untouched** |
| extra bytes on the wire | — | **0** (same already-decoded URL) |
| artboard's 53.84% frame | — | **kept exactly** |

## C2. Interaction, chosen to be purely additive

**First** activation of a strip pins it open (unchanged — that is what makes the deck usable on
touch, where there is no hover to preview with). **Second** activation of the already-pinned strip
opens the poster. Nothing that a click used to do was removed, so this cannot regress the Part A
geometry or the pin semantics `reset()`/`ripple()` depend on.

Escape unwinds one layer per press, outermost first: poster → contact form → pinned strip. The
existing chain in `initNavigation()` already did modal-then-deck; the lightbox is simply prepended.
Closing the poster releases the pin through `onClose`, so the deck is back at rest.

`initCardDeck(onReveal)` and `initPosterLightbox(onClose)` are wired late-bound in `bootstrap()`
to keep the two from depending on each other at construction time.

## C3. Conventions deliberately copied from the contact dialog

`role="dialog"` + `aria-modal` + `aria-labelledby`, `hidden` attribute plus a scoped
`.lightbox[hidden] { display: none }` (the generic `[hidden]` loses to `display: grid`),
`z-index: 60`, `--modal-backdrop`, the `body.modal-open` scroll lock, focus restore to the trigger,
and a GSAP entrance gated on `prefers-reduced-motion`. One modal language, not two.

Naming has one source of truth: the caption is the strip button's own `aria-label` split on the em
dash — `Photography — Mr and Ms CCS Week, Gryffindor` → discipline + project. No duplicated strings
in HTML or JS, so renaming a project stays a one-place edit.

Alt text flips meaning between the two contexts, on purpose: inside a strip the poster is
`alt=""` (the button is already labelled); in the dialog the image **is** the content, so it carries
the label. `width`/`height` are copied from the strip's declared intrinsic size at open, so the
panel never reflows mid-animation.

## C4. Limits of this approach

- **Panel is `min(92vw, 520px)`** — deliberately below the smallest source (600px wide), so the
  poster is always downscaled, never resampled up. Going larger needs bigger masters: the five
  files were optimised 12.9MB → 556KB at `-resize '760x1300>'`, and the originals are not in the
  repo, so nothing above ~760px wide can be shown without a fresh export from Figma/the source PSDs.
- **Second-click discovery.** A first-time visitor sees one click pin the strip and must click
  again. Mitigated in the `role="status"` live region ("Photography expanded. Activate again for
  the full poster."), but that is screen-reader-only. A visible hint on the pinned strip is the
  obvious follow-up if it tests poorly — and note the HOVER ME callout already occupies that strip.
- **Not a shared-element morph.** The poster jumps to the dialog rather than growing out of the
  strip. Doing it properly means `view-transition-name` per card with the strip's own `<img>`
  hidden during the transition — the API is already used for the theme toggle, so the pattern is
  in the codebase, but it is a separate, riskier pass.
- Still unverified in a browser: 73 static checks pass across the three gates, but the focus
  order, the GSAP entrance and the caption split need one look on the live preview.
