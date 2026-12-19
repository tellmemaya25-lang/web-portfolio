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
