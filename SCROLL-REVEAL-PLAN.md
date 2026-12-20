# Scroll reveal: hero → About

**Status: DECIDED (§9), implementing.** §1–§8 are the analysis; §9 is what was chosen and shipped. Branch `arena/bd6d9aca-web-portfolio`, HEAD `46f424e`.
Written 2026-12-20. Three asks, one mechanism decision, four open questions (§8).

| # | Ask | Restated as a spec |
|---|---|---|
| A | "scroll trigger to animate the transition from the hero page to the about section" | Something scrubs/plays as the About section enters the scrollport, so the hero hands off to it instead of the page just continuing. |
| B | "use the background strips from the about section to move up when I scroll down" | The About section's background columns translate **up** in lockstep with downward scroll — a parallax on the cream horizon. |
| C | "the About section to occupy the full viewport" | The section fills `100svh`, the way `.hero` already does, instead of ending where its content ends. |

## 0. Which strips

The codebase already calls them strips: `.about__steps` is *"10-column cream staircase … strip tops
(group units) are 16, 5, -6, 10, 15, 13, 22, 13, 5, -11 … peak at strip 3, valley at strip 7,
then a taller climb to strip 10"*. They are `aria-hidden`, `z-index: 1`, behind the content, painted
in `var(--about-bg)` — i.e. literally the about section's **background strips** (§B).

The other candidate is the hero's 5 `.deck-card` poster strips, which the deck comments also call
strips. They are foreground content, they live in the **hero**, and their geometry is under a
standing freeze (§6). Read B is therefore `.about__steps span` ×10 — confirm in D3.

## 1. Ground truth measured today

```
.about          margin-top: -48px; padding-top: 48px; z-index: 2; overflow: visible   (hero z-index: 1)
                -> the cream horizon already overlaps the hero by 64px and paints above it
.about__steps   position: absolute; left/right: 0; top: -64px; height: 80px;
                display: grid; grid-template-columns: repeat(10, 1fr); z-index: 1
.about__steps span   margin-top: var(--step-y, 40px)   /* 34 20 6 26 33 30 41 30 20 0 */
.hero           min-height: 100svh; display: flex; align-items: flex-end
.card-deck      height: 100svh
.about__inner   grid 0.95fr | 1.25fr | 0.95fr; align-items: end; padding-top clamp(32px,5vw,68px)
.creed          last child of .about, full-bleed, padding clamp(16px,2.1vw,30px) …
```

- **Silhouette arithmetic.** Each span stretches to `height − margin-top`, so a span occupies
  `[-64 + step, +16 + step]` relative to the section's top edge: tops run −64…−23 px, bottoms run
  **+16…+57 px inside the section**. A uniform rise beyond **+16 px** starts exposing the hero
  behind the shortest column (strip 10, `--step-y: 0`) — a notch, not a parallax. Travel budget
  must be bought before B can be more than a nudge (§4.1).
- **Section height estimate.** `48 + 64 + ~500 (tallest inner column) + ~98 (creed)` ≈ **700–720 px
  at 1280 vw**. So C wants ~80–100 px more on a 1280×800 window, and *nothing* on a 1280×600 one —
  which is why C must be `min-height`, never `height` (§3). This figure is arithmetic on clamps,
  not a measurement: no browser exists in this sandbox (§7).
- **Containment.** `.about__bio-card` is `container-type: inline-size` → paint containment → it is
  already its own blend group, which is why Ask-32's `mix-blend-mode: multiply` ribbon works. Adding
  `transform`/`opacity` to that card cannot change the ribbon's compositing. It *can* if the blend
  were moved above the card, so the reveal targets stay card-inclusive and section-exclusive.
- **Scroller.** `html, body { min-height: 100% }`, `body { overflow-x: hidden }` only → the document
  is the scroller, so `view()`/`scroll(root block)` resolve normally. No `scroll-behavior`, no
  `scroll-snap`, no `animation-timeline`, and **no `@supports` at all** in `styles.css` today.
- **Existing motion vocabulary.** 3 `@keyframes` (`theme-reveal`, `lb-focus`, `lb-focus-back`);
  `--deck-dur: 0.5s` + `--deck-ease: cubic-bezier(0.33,1,0.68,1)` are the page's one clock and one
  curve for the deck; `@media (prefers-reduced-motion: no-preference)` already gates `lb-focus`
  ("no animation is declared at all" — the pattern to copy), and a global reduce block sets
  `animation-duration: 0.01ms !important` on `*` (§2, trap T4).
- **JS inventory.** `js/vendor/gsap.min.js` is **GSAP 3.12.5 core, ScrollTrigger NOT bundled** —
  verified by grepping ScrollTrigger-only option names (`pinSpacing`, `toggleActions`, `scrub`,
  `markers`, `containerAnimation` → 0 hits each) and by a node probe
  (`gsap.plugins.scrollTrigger === false`). `main.js?v=24` has exactly one scroll listener,
  `syncScrollY`/`syncScrollNav` (line 1407, `{ passive: true }`).

## 2. The mechanism fork (D1)

| | **M1 CSS scroll-driven** `animation-timeline: view()` | **M2 IntersectionObserver + class** | **M3 GSAP ScrollTrigger** |
|---|---|---|---|
| JS written | none | ~30 lines in `main.js` (→ `v=25`) | ~15 lines + **new vendored file ~45 KB** |
| Behaviour | **scrubs** both ways — exactly "move up when I scroll down", reverses on scroll up | fires once at a threshold, then plays on a timer; scrubbing needs a manual `scroll` listener | scrubs + fires, easing, pins |
| Support | Chrome/Edge 115+, Safari 26+, **Firefox 159 (27 Oct 2026)** → *Baseline Newly available* | universal (IO 2019) | universal (it is JS) |
| Fails as | static, fully visible, zero shift if wrapped in `@supports` | static if JS is off | static if JS off, +45 KB to get there |
| Honest cost | needs the 6 rules below or it ships invisible content | new code path + a version bump you have kept frozen for 6 asks | biggest byte + dependency change |

The Ask is literally *scroll-triggered* motion, and M1 gives *scroll-driven* motion. Those differ:
M1 is lockstep (and reverses when you scroll back up, which is what "the strips move up when I
scroll down" reads like), M2/M3 can fire once and never rewind. **Recommendation: M1** — no JS, no
bytes, reverses correctly, and its support window (Baseline as of Oct 2026) covers every current
engine; the `@supports` fallback leaves Firefox ≤158 and Safari ≤18 users with the present, static
page. If you want a *one-shot* reveal, that is M2 and `main.js` must change.

### Six rules that decide whether M1 ships broken or safe

- **T1 — order.** The `animation` shorthand resets `animation-timeline` to `auto`. `animation-timeline`
  must be written **after** it, on a separate line, or the animation silently becomes time-based.
- **T2 — everything inside `@supports (animation-timeline: view())`.** A bare `animation:` outside it
  survives parsing and runs as a time-based animation whose duration resolves to `0s` → it jumps
  straight to its fill state on load, which is how "fade in on scroll" becomes "already faded" or
  "stuck hidden".
- **T3 — no `opacity: 0` in the base style.** The resting CSS state must be the finished, visible
  state; the keyframe's `from` is where the hidden/offset value lives. Unsupported browsers then
  never see T2's rules and show the content normally.
- **T4 — the global reduce rule is not a kill switch.** `@media (prefers-reduced-motion: reduce) { *
  { animation-duration: 0.01ms !important } }` (line 1460) is a *time*-based lever. On a scroll
  timeline, progress comes from the timeline; forcing the duration resolves the active range to a
  sliver at the start of `entry`, which most engines will show as the end state — probably fine,
  provably fragile. Gate the whole block with `@media (prefers-reduced-motion: no-preference)` as
  `lb-focus` does, so reduced-motion users have **no animation declared at all**.
- **T5 — never use the `contain` range here.** `contain` is the window in which the subject is
  entirely inside the scrollport. Ask C makes the About section ≥100 svh, so `contain` is empty and
  the animation would never run. Use `entry` (and at most `cover` for the exit side).
- **T6 — one property budget.** Animate only `transform` and `opacity`. `--step-y` is a `margin-top`,
  and margin is layout: 10 columns × every scroll frame = reflow. Chrome/Safari run transform-only
  scroll animations on the compositor (Safari 26.4 explicitly); a margin animation does not.

## 3. Ask C — full viewport (D2)

**V1 (recommended).**
```css
.about { min-height: 100svh; }              /* vh fallback line first for pre-2022 engines */
@media (min-width: 861px) {
  .about { display: flex; flex-direction: column; }
  .about__inner { flex: 1 1 auto; align-content: center; }   /* slack goes above + below content */
}
```
`.creed` stays the last child → lands flush on the section's bottom edge, which reads as the
"closing band" the markup comment already calls it. `margin-top: -48px` and the steps' `top: -64px`
are untouched, so the horizon overlap survives and Ask-33's `cqw` geometry cannot drift (no width or
padding changes → `card_at()` in the gate still derives 439.3 / 668.3 px).
Composition to verify when applied: `.about__inner` is `align-items: end` (columns bottom-aligned
*within* the row) and `align-content: center` (the row centered in the extra height) — the two are
independent axes of the grid, so they compose, but the bio card (`align-self: center`) and
`.skill-deck` (`align-self: center`) opt out of `end` and will centre inside the row instead.

**V2 — exactly `100svh` + scale to fit.** True one-screen, but the About content is ~700–720 px and
every viewport below that clips or scrolls internally; it would also force `overflow: hidden`
against the current `overflow: visible` (which the steps' −64 px overlap and the portrait's negative
margins both depend on). **Not recommended.**

**V3 — V1 + `scroll-snap-type: y proximity`** on the document so hero and About behave like slides.
Tempting, real risk: the About section is *taller* than the viewport whenever content exceeds it
(mobile always, desktop on short windows), and snap on an over-tall target fights the user. If you
want it, scope it to `@media (min-height: 800px)` and `proximity`, never `mandatory`.

Mobile: at ≤860 px the inner grid is one column (~1400 px of content) ≫ `100svh` → V1 is inert and
needs no override. The ≤860 block already re-tunes the steps (`top:-36px; height:44px`,
`--step-y × 0.45`), so the skirt fix in §4.1 must be restated there too.

## 4. Ask B — the strips rise

### 4.1 Buy the travel first (no visual change)
Increase `.about__steps` height so the columns' *bottoms* are buried deeper in the cream field,
leaving their **tops** (the design silhouette) exactly where Ask-31 put them:

```css
.about__steps { top: -64px; height: 200px; }   /* was 80px; tops are -64 + step either way */
```
Because the spans stretch to fill the container row minus their margin, `top = -64 + step` is
unchanged, and the extra 120 px of each column sits inside the section under its own cream — invisible
against `--about-bg` in **both** themes (the strips use the same variable as the section). This turns
the travel budget from +16 px to +136 px. Same change at ≤860: `height: 44px → 120px`.

### 4.2 The animation
```css
@keyframes about-horizon-rise { from { transform: none } to { transform: translateY(var(--rise)) } }
@keyframes about-enter        { from { opacity: 0; transform: translateY(24px) } to { opacity: 1; transform: none } }

@supports (animation-timeline: view()) {
  @media (prefers-reduced-motion: no-preference) {
    .about { view-timeline-name: --about-entry; view-timeline-axis: block; }
    .about__steps span {
      animation: about-horizon-rise linear both;      /* T1: timeline AFTER the shorthand */
      animation-timeline: --about-entry;
      animation-range: entry 0% entry 60%;             /* T5: entry, never contain */
      transform: translateY(0);                        /* T3: resting state is the finished one */
    }
    .about__bio-card, .about__persona, .skill-deck {
      animation: about-enter linear both;
      animation-timeline: --about-entry;
      animation-range: entry 8% entry 55%;
    }
  }
}
```
- One named subject (`--about-entry`) drives all 10 columns and the content blocks; named timelines
  are visible to **descendants**, and every target here is a descendant of `.about`, so no
  `timeline-scope` is needed. Anonymous `view()` per element would also work but would give each
  column a slightly different start (their tops differ by 41 px) — the shared subject is steadier.
- **The stagger comes from distance, not from `animation-range` arithmetic:**
  `--rise: calc(-1 * (12px + var(--step-y) * 1.9))` → strip 10 (`0 px`) rises 12 px, strip 7
  (`41 px`) rises 90 px. Taller humps travel further, so the ridge shears upward instead of sliding
  as a slab. Keeping per-strip variation in a custom property (already used by `--step-y`) avoids
  `calc()` inside `animation-range`, which I cannot test here.
- 10 `--rise` values can be set once on `.about__steps span` from `--step-y` (no markup change), or
  written per-column for art direction. Default: the formula.
- Speed/amount is D4. Reference points: 12–40 px = whisper; 60–90 px = unmistakable parallax;
  beyond ~136 px the columns' bottoms approach the section's top edge again.

### 4.3 Hero side (ask A) — deliberately minimal
The hero→About handoff is carried by the horizon rising plus `about-enter`. **Do not animate
`.card-deck` / `.deck-card`**: their `left: 50%` geometry, the ≥2400 px 39 % tag nudge, the frozen
25-row `[data-active]` table and `main.js layoutDeck()` (which reads CSS geometry) are all standing
constraints, and `object-position` per strip was already rejected. If you want the hero to recede,
the only low-risk knob is `opacity`/`translateY` on `.hero-content` (the title + CTA block, no
layout dependents) driven by `exit 0% exit 40%` of the hero — flagged as D4b.

## 5. Files touched on the recommended path

| File | Change | Cache |
|---|---|---|
| `css/styles.css` | ~45 lines: `.about` sizing + flex, steps skirt + 2 keyframes + `@supports` block | `?v=63 → 64` |
| `index.html` | only the stylesheet bump (no markup change — the named timeline needs no wrapper) | — |
| `js/main.js` | **untouched, stays `?v=24`** | — |
| `tests/verify_about.py` | new §13 (~10 checks) + `ALLOW_DELTA` regeneration | — |
| `SCROLL-REVEAL-PLAN.md` | this file, updated with what shipped | — |

## 6. Regression guards (what the gate will assert)

Existing checks that must stay green: the 10 `--step-y` values, Ask-33's badge/emblem/flame `cqw`
margins at 1280 and 1920, the `#e4553d` plate + `multiply` + ink text, the frozen deck table
(`tests/freeze_deck_table.py`), portrait 832×966 intrinsic == attributes, `main.js?v=24`.

New §13 checks, each derived from a trap above:
1. `@supports (animation-timeline: view())` present and wrapping every `animation-timeline`.
2. Every `animation:` shorthand inside that block is followed by its `animation-timeline:` line (T1).
3. No `opacity: 0` / `translateY` outside the `@supports` block for the animated selectors (T3).
4. A `prefers-reduced-motion: no-preference` (or `not … reduce`) wrapper exists (T4).
5. No `animation-range: contain` on `.about` descendants (T5).
6. Only `transform`/`opacity` are animated in the new keyframes — no `margin`, no `height` (T6).
7. `.about__steps` still `top: -64px` (silhouette anchor) and spans still `margin-top: var(--step-y…)`.
8. `.about` uses `min-height` with an `svh` unit and a preceding `vh` fallback (V1, never V2).
9. `js/main.js` untouched and `index.html` still points at `main.js?v=24` (if D1 = M1).
10. `styles.css?v=64` referenced, and `card_at()` still derives 439.3 / 668.3 px (proportions intact).
9. Negative probes in `/tmp/neg8` mirror these: move `animation-timeline` before the shorthand; drop
   the `@supports`; put `opacity: 0` on `.about__bio-card` base; use `animation-range: contain`;
   animate `margin-top`; change `top: -64px`; set `height: 100svh`; stale `?v=63`.

## 7. What this cannot be verified with here

No chromium, no Playwright, no `pip install pillow`-adjacent browser in the sandbox (`which
playwright chromium google-chrome` → nothing). So:
- **Can verify statically:** cascade order, `@supports`/`@media` nesting, that the resting state is
  visible, that the silhouette tops are arithmetically unchanged, unit/fallback correctness, and that
  no frozen value moved. Plus the geometry math above.
- **Cannot verify:** how the scrub *feels*, whether 90 px reads as elegant or as a jump, whether
  `align-content: center` composes with `align-items: end` the way the spec says in each engine, and
  the true About height. You will have to judge motion in the live preview (port 8000, already
  running) and I will tune from your description.
- Ship order is therefore **three gated commits** — C alone, then B's skirts (still no motion), then
  the animation — so a bad feel is one revert, not a rebuild.

## 8. Decisions needed

- **D1 mechanism:** M1 CSS scroll-driven (recommended, no JS) / M2 IntersectionObserver (one-shot,
  `main.js → v=25`) / M3 GSAP ScrollTrigger (+~45 KB vendored, JS).
- **D2 full viewport:** V1 `min-height: 100svh` + centred (recommended) / V2 hard `100svh` /
  V3 V1 + `scroll-snap` proximity.
- **D3 strips:** confirm B means the 10 cream horizon columns, not the 5 hero poster strips.
- **D4 amount:** whisper (12–40 px) / pronounced (60–90 px, recommended) / dramatic (~120 px), and
  whether the hero's own content should recede too (D4b).


## 9. DECIDED (user, 2026-12-20) and what shipped

| | choice | consequence |
|---|---|---|
| D1 | **M3 — GSAP ScrollTrigger** | `main.js` changes for the first time this session → `?v=24 → v=25`; new vendored `js/vendor/ScrollTrigger.min.js` |
| D2 | **V1 — `min-height: 100svh`, content centred** | layout-only CSS, no `overflow` change, mobile inert |
| D3 | **the 10 cream horizon columns** | `.about__steps span` only; `.deck-card` stays untouched (frozen) |
| D4 | **subtle, 12–40 px** | per-strip travel derived from measured geometry, capped at 40 px |

### 9.1 The plugin is real, not assumed
`ScrollTrigger` is **not** in the vendored core (grepped `pinSpacing`/`toggleActions`/`scrub`/
`markers`/`containerAnimation` → 0 hits; node probe `gsap.plugins.scrollTrigger` → false). Pulled
from `gsap@3.12.5` on the npm registry: tarball sha1 **`136c02da…e7f4` matches the registry
`dist.shasum`** exactly, and the plugin's own header reads **`ScrollTrigger 3.12.5`** — identical to
the vendored core's version string, which matters because a plugin/core skew is a silent failure.
`package/dist/ScrollTrigger.min.js` = 43,380 bytes, same GreenSock "no charge" licence as the core
file already in the repo.

### 9.2 Why the row height grows (the +16 px wall)
Every span stretches from `container top + margin` to `container bottom`, so **all ten bottoms land
flush at +16 px inside the section** regardless of `--step-y` (that is what the Ask-31 comment means
by "the bottoms stay flush"). A uniform rise is therefore capped at **16 px** — below the 12–40 px
band D4 picked, and any more tears a sliver of hero along the section's top edge. So
`.about__steps { height: 80px → 200px }` (and `44px → 120px` at ≤860). That is inert: the container
is `position: absolute` inside `overflow: visible`, so it affects no layout, the silhouette tops
(`-64 + step`) are untouched, and the extra column is `var(--about-bg)` over `var(--about-bg)` in
both themes. Gate check `steps: container box unchanged` is retargeted deliberately, not deleted.

### 9.3 Travel is measured, not hard-coded
```js
const rise = -(12 + Math.min(visibleAboveSectionTop * 0.45, 28));   // 12px … 40px
// visibleAboveSectionTop = sectionTop - stripTop, i.e. how far the hump sticks up
```
Desktop `--step-y` 0 → 64 px visible → **40 px**; `--step-y` 41 → 23 px visible → **22.4 px**. So the
tall humps climb further and the ridge *sharpens* rather than sliding as a slab. Reading the geometry
with `getBoundingClientRect` (instead of the `-64/200` numbers) means the same code is correct at the
≤860 breakpoint, where the container is `-36/120` and the offsets are scaled by 0.45.
`invalidateOnRefresh: true` re-evaluates it on resize.

### 9.4 The two triggers
- **horizon** — `scrub: 0.6`, `start: 'top 85%'`, `end: 'top 25%'`, `ease: 'none'` → lockstep with
  scroll direction, so scrolling back up lowers the ridge again (this is Ask B).
- **content** — one-shot (`once: true`), 18 px rise + opacity on
  `.about__persona` / `.about__bio-card` / `.skill-deck` (this is Ask A). `once` is deliberate:
  scrolling back to the hero must not re-hide the section's content.
  Not `.deck-card`/`.card-deck` — frozen. Transform on the card is safe for the Ask-32 ribbon because
  `container-type: inline-size` already gives the card paint containment, i.e. its own blend group.

### 9.5 Bail order (the page must not depend on any of it)
Exactly the order in `initAboutReveal()`, each before any DOM write: no `.about` → no
`.about__steps > span` → `prefersReducedMotion()` → `!window.gsap || !window.ScrollTrigger`. The last
one is reached *after* `ensureScrollTriggerThen()` has already tried the same two CDNs
`ensureGsapAndStart` uses (cdnjs, then jsDelivr), and after two consecutive misses it returns
**without calling the reveal at all**. The resting state of every animated property is the finished
state, so a JS failure yields exactly the pre-Ask-34 page. `bootstrap()` is the only wiring point —
no second `DOMContentLoaded` listener.

### 9.6 Verification (what actually ran)
- `python3 tests/verify_about.py` → **193 PASS / 193 checks**.
- `node tests/verify_scroll_reveal.js` (jsdom, runs the three real JS files) → **26 PASS / 26 checks**.
  It boots `index.html`, patches the ten span rects to the shipped desktop geometry
  (`top = -64 + step`, `section top = 2000`) *before* `main.js` runs, then drives the tween GSAP
  itself created: `progress(0)` → y = 0 for all ten; `progress(1)` → −25.5 / −22.35 / −40 px for
  `--step-y` 34 / 41 / 0; `progress(0.4)` → 40 % of the travel; back to `progress(0)` → y = 0 again.
  Those last two are the proof of *scrub*, which no substring test of the source can give.
- `python3 tests/freeze_deck_table.py` → 25 rules, `sha256 a598f74315739e2b` (unchanged: the frozen
  hero geometry did not move).
- 12 negative probes, each applied to a copy of the repo and each caught by at least one gate:
  `scrub: 0.6` removed / replaced by `toggleActions`, `scrub: true`, `once: true` on the horizon,
  `once` removed from the content reveal, positive rise, cap raised to 68, `ease: 'none'` →
  `power2.out`, `top: -36px` → `-20px`, mobile scale `0.45` → `0.6`, `.deck-card` added to the
  reveal targets, plus the earlier CSS/HTML probes (svh order, `height:` not `min-height:`,
  `align-content` removed, `overflow: hidden`, mobile 120→44, `animation-timeline` added, plugin tag
  removed / CDN-hosted / byte-tampered, cache refs, `localStorage` in the reveal, hard-coded travel,
  plan-doc erasure).

**Gate bugs this pass found and fixed (mine, not the code's).** (1) `chk('ask34: no localStorage in
main.js')` was **vacuous** — `main.js` has used `localStorage` for the theme toggle since the branch
base, so the check would have failed correct code; it is now two checks that can actually fail: the
reveal function must not mention storage, and the whole-file count must equal `git show
c786c99:js/main.js`'s. (2) `'height: 100svh' not in ab` was a **self-match** — the substring lives
inside `min-height: 100svh`, so the "never use height" guard could never fire; now a
`(?<![a-z-])height:` regex. (3) `assert 'min-height' in index.html` tested the wrong file. (4) The
jsdom probe `!horizon.vars.toggleActions` **failed on correct code**: ScrollTrigger writes its
default `toggleActions: "play none none none"` onto every instance and `scrub` overrides it, so the
absence test is meaningless — replaced by the behavioural progress-0.4/progress-0 checks above.
(5) `undo: plan doc pinned to its post-undo blob` (a `git hash-object` equality check) went red the
moment `ABOUT-PROPORTIONS-PLAN.md` recorded the F7 correction — a doc punished for doing its job,
shipped red in `46f424e`. Replaced by content-scoped guards (the "Not doing:" list, the rejected
items, the F7 reversal) that fail only if the decision record is erased.
(6) My first negative-probe harness reported three honest checks as "NOT CAUGHT": it required a `|`
detail suffix on FAIL lines (checks with empty details were invisible) and copied the tree with
`.git` excluded, which silently skipped the git-guarded section. Both fixed; a negative probe that
fails silently is worse than none.

**jsdom is deliberately not vendored.** `tests/verify_scroll_reveal.js` prints
`SKIP jsdom not installed` and exits 0 when the module is absent (throwing inside the try would
abort the file; returning 1 would punish a fresh clone). The static gate stays the zero-dependency
one.

### 9.7 Known costs (accepted, not hidden)
- One new vendored file, **+43,380 bytes** (GSAP 3.12.5 standard licence, same as the core).
- `main.js` +119 lines; **cache refs now `styles.css?v=64` / `main.js?v=25`**.
- GSAP now runs on **every** scroll frame inside the About↔hero overlap, where previously the deck's
  own handlers did. Two scrubbed/once triggers, transform+opacity only, `scrub: 0.6` smooths
  over-reads; no `pin`, so no `pinSpacing` reflow and no layout thrash.
- The About section is now `min-height: 100svh`, so on a short landscape phone the cream field is
  taller than the copy: `min-height` (not `height`) is what prevents clipping, and the flex centring
  is limited to `≥861px` so mobile stacking is untouched.
- `.about__steps` `height: 200px` means the *container* box no longer matches the Figma node's 80 px.
  Intentional and inert (absolute + `overflow: visible`), but it is a deviation from the node box and
  the gate now says so out loud rather than pretending the box is unchanged.
- **Not verified in-sandbox:** there is no browser here, so the *feel* of the scrub (whether 0.6 s of
  lag reads as smooth or as laggy, and whether 12–40 px is subtle enough at real scroll speeds) is
  yours to judge in the live preview. The DOM gate proves the geometry and the reversibility; it
  cannot prove taste.
