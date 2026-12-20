# ABOUT Section — Figma Proportion Audit & Fix Plan

Branch `arena/bd6d9aca-web-portfolio` · base `c786c99` (merge of PR #3 `feat/light-mode-v2-about`)
Design source: `Mood Board(Porfolio)` `1YFCFP5MQVPWWzAA6ILpp3`, **Page 2** (`2001:82`),
**`Light mode v2`** frame (`2042:8`) — the frame selected in the user's `image-22.png`.
Render under review: `image-21.png` (live About section).

---

## 1. What the design actually told us, and how far the connector got

| Probe | Result |
| --- | --- |
| `get_file_nodes` on the whole canvas `2001-82` (depth 2, then depth 1) | **Truncated both times** — the payload exceeds the connector's response cap. Top-level frame inventory recovered (see 1a). |
| `get_file_nodes` on `2042:8` / `2073:219` alone | **Figma rate-limited** (`Rate limit exceeded after 3 retries`). Not retried a third time. |
| `get_images` on `2042:8` at scale 2 | **Succeeded** — URL returned, but `figma-alpha-api.s3.us-west-2.amazonaws.com` is **outside this sandbox's egress allowlist** (curl exit 35), so no PNG could be downloaded or pixel-overlaid. |
| Design-exported assets already committed in the repo | **`assets/about/bio-card-union.svg`, `assets/about/about-badge.svg`** — direct Figma exports carrying the nodes' exact geometry, fill and blend mode. These are the authoritative numbers used below. |

So: the audit is built on **node data the connector did return + the two exported SVGs**, not on
measured pixels from `image-21.png`. That last point matters — `image-21.png` is a
1728 × 1035 transparent-background crop whose device scale is not recorded anywhere in the file,
so any "the badge is N CSS px" claim taken from it would be a guess dressed as data.
Every number below is therefore either (a) from the design, or (b) read out of `css/styles.css`.
Nothing is inferred from the screenshot's pixel positions.

### 1a. Frame inventory recovered (Page 2, `2001:82`)

| Node | Name | W × H | x, y |
| --- | --- | --- | --- |
| `2042:8` | **Light mode v2** | 1024 × 1077 | −169, −533 |
| `2073:219` | About Me | 1136 × 437 | −2039, −1872 |
| `2001:84` | Light mode | 1024 × 486 | −1245, −533 |
| `2006:358` | Dark Mode | 1024 × 486 | −2279, −533 |

`Light mode v2` layout grid: **5 columns, `sectionSize 174`, `gutter 19`, `offset 39`, STRETCH.**
→ content margins = 39 / 1024 = **3.81 %** of the board.
Shipped: `--hero-margin-right: clamp(22px, 3.84vw, 72px)` → **3.84 %** ✅ already conforms.

### 1b. Design constants taken from the exported SVGs

| Node | Name | Geometry | Paint |
| --- | --- | --- | --- |
| `2119:231` | **Union** (bio card) | `411 × 359.5` → aspect **1.1433** | `mix-blend-mode: overlay` in the export; card colour lives in `--bio-card-bg` |
| `2119:237` | **Rectangle 60** (the `About me` ribbon) | `104.5 × 26` → aspect **4.0192** | `fill="#F9D7D7"`, **no opacity**, `mix-blend-mode: multiply` |
| — | notch depth | `34.5` = **9.6 %** of card height, `117` wide | — |

Derived ratio the fix is built on: **badge width ÷ card width = 104.5 / 411 = 25.42 %**,
and **badge width ÷ its own grid column = 104.5 / 117 ≈ 89.3 %**.

---

## 2. Shipped vs design — the `About me` badge

`css/styles.css` L1959-1990 at `c786c99`:

```css
.about__badge      { width: clamp(98px, 9.8vw, 128px); }        /* no height */
.about__badge-bg   { width:100%; height:100%; fill:#e84d2e; opacity:0.88; }
.about__badge-text { padding: 6px 10px; font-size: clamp(11px,1.1vw,15px); color:#fff2d9; }
```

| Property | Design (`Rectangle 60`) | Shipped | Verdict |
| --- | --- | --- | --- |
| Fill | `#f9d7d7` | `#e84d2e` | ❌ wrong hue, ~48 units too saturated |
| Compositing | `mix-blend-mode: multiply` | `opacity: 0.88`, normal | ❌ flat sticker instead of ink-on-paper |
| Resulting plate | `#f9c6a7` (peach) | `#eb6040` (red-orange) | ❌ |
| Text colour | dark ink (`#1d1d1d`, board ink) | `#fff2d9` cream | ✅ *only because* the fill is wrong |
| Text contrast | — | **3.02 : 1** @ 15 px bold → **fails WCAG AA** | ❌ |
| Badge ÷ card | **25.4 %** | 128 / 667 = **19.2 %** at 1920 vw | ❌ 24 % too small relative to its card |
| Badge aspect | **4.019 : 1** | 128 / 27 = **4.74 : 1** | ❌ 18 % too flat |
| What sets the height | the shape itself | **the text box** (`font-size` + `6px` pad, via `height:100%` on an auto-height box) | ❌ proportion is an accident of typography |
| Size unit | proportion of the card (`about-me-container`) | `9.8vw` — a **viewport** unit | ❌ badge and card drift apart on resize |
| Tilt | −8.51° | −8.51° | ✅ |
| Stacking | `logo` → `about-me-container` → `About me` → `Rectangle 60` (badge **above** logo) | `emblem z2`, `badge z3` (badge above) | ✅ conforms — do **not** re-order |

Two findings follow directly from the table:

* **F1 — the fill is not the design's fill.** The repo already contains the answer
  (`about-badge.svg` → `#F9D7D7` + multiply), and the creed block in the same stylesheet already
  states the board convention in prose: *"`#e84d2e` is too hot next to the pastel chips —
  `#f9d7d7` reads as the light board's pink."* The badge never got that treatment.
* **F2 — the proportion is viewport-driven and text-driven instead of card-driven.** Because
  `.about__badge` has no height, `preserveAspectRatio="none"` + `height: 100%` makes the ribbon's
  shape a function of the font size; and `9.8vw` caps at 128 px at **1306 px** viewport while the
  card keeps growing to 667 px, so the badge shrinks relative to its own card on every wide screen.

### 2a. Contrast, computed (`WCAG 2.x`)

| Plate | Text | Ratio | AA 15 px bold |
| --- | --- | --- | --- |
| shipped `#eb6040` | `#fff2d9` | **3.02 : 1** | fail |
| design `#f9c6a7` | `#fff2d9` | **1.39 : 1** | fail — worse |
| design `#f9c6a7` | **`#1d1d1d`** | **10.97 : 1** | pass |
| design `#f9ccb7` (over page bg, mobile) | `#1d1d1d` | **11.52 : 1** | pass |

⇒ Conforming the fill **forces** flipping the text to dark ink; keeping cream text on the design
pink would be a regression to 1.39:1. That pairing is the fix — design-correct *and* accessible.

---

## 3. Findings about the rest of the section

| # | Finding | Disposition |
| --- | --- | --- |
| **F3** | `Union 411 × 359.5` is stretched to `667 × 409` (**1.63 : 1** vs **1.14 : 1**): `preserveAspectRatio="none"` + `inset:0` means the torn-paper notch is drawn **1.63× too wide and ~12 % too shallow**. | **Not fixed — needs your call.** See §4 for why an `aspect-ratio` pin is the wrong tool here. |
| **F4** | Badge sits over the flame's face (red at 0.88 α hides the logo). | **Resolved as a side-effect, position untouched.** Layer order proves the badge *is* meant to sit above the logo; the occlusion was a paint problem, not a z-order problem. Multiply + pale pink lets the flame read through it. A vertical nudge is offered as a one-line follow-up, deliberately not shipped blind. |
| **F5** | `--max-width: 1440px` on the board vs a 1024-px artboard (board content 946 → 1.52×). | Correct by design; the site is fluid. No change. |
| **F6** | `.skill-deck` rest width `22 %`. | **Out of scope** — deck geometry is frozen by standing instruction. |
| **F7** | Portrait aspect. | ~~No defect~~ **WRONG — reopened and fixed (Ask-33).** That check read the *attributes* (`784 × 910`) instead of the file, which was **685 × 1024**. The attributes were the design box; the asset was not. See F7-fix below. The lesson: an attribute is a claim about a file, not the file. |
| **F8** | Dark theme. | Must not regress: `multiply` of `#f9d7d7` over `--bio-card-bg: #1e1914` gives `#1d1511` (ΔE76 ≈ 1.9 against the card) — the ribbon would **disappear**, even though cream-on-that-plate still measures 16:1. Contrast is the wrong instrument for a *visibility* failure, so the gate asserts colour distance instead. A dark override restoring today's exact declarations is part of the fix. |
| **F9** | Blend target: `mix-blend-mode` on the inner `<svg>` would have been inert. | **Fixed during review** — see §5a. Shipped on `.about__badge`, guarded by two gate checks and two negative probes. |

---

## 4. Why the card's aspect is *not* pinned (and why that is not a cop-out)

The tempting fix is `.about__bio-card { aspect-ratio: 411 / 359.5 }`. It was measured and rejected:

* card box at 1920 vw ≈ `667 × 409`; forcing 1.1433 makes the height **583**, i.e. **174 px of empty
  golden card under the copy** (30 % of the plate) — that reads broken, not designed.
* the reverse (shrinking the card to `467 × 409`) detaches it from its grid column and moves the
  right-hand rail.
* the design's own numbers show the mismatch is **copy volume, not geometry**: `789` characters into
  a `242 × 290` text area implies ~8 px type, so the shipped three paragraphs are longer than what
  `Light mode v2` was designed to hold. Conforming the aspect without conforming the copy trades one
  proportion error for a hole.

⇒ Recorded as **F3, open**: the honest fix is either *trim the copy to two short paragraphs* or
*accept the flatter notch*. Both are editorial decisions, so they are yours, not mine.

---

## 5. The fix

**`css/styles.css`**

1. `.about__bio-card` — add `container-type: inline-size; container-name: about-card;`
   so the ribbon can be sized as a share of the card. (Inline-size containment only; the card's
   height still resolves from content, and it is already `position: relative`, so the absolutely
   positioned `Union` is unaffected.)
2. `.about__badge` — size from the design ratio, pin the shape's proportion, and **blend here**:
   ```css
   width: clamp(98px, 9.8vw, 128px);   /* fallback, unchanged; used if cqw is unsupported */
   width: clamp(98px, 25.4cqw, 169px); /* 104.5 / 411 of the card */
   aspect-ratio: 104.5 / 26;           /* Rectangle 60's own ratio */
   mix-blend-mode: multiply;           /* on THIS element — see 5a */
   ```
   169 px = 25.4 % of the 667 px card at 1920 vw. The 98 px floor and the ≤860 override are kept,
   so **mobile is pixel-identical**; the size change only bites above ~1440 vw.
3. `.about__badge-bg` — `fill: #f9d7d7; opacity: 1;` (the blend moved to the parent, see 5a).
4. `.about__badge-text` — `color: #1d1d1d`, `padding: 0 10px` (the vertical padding existed only to
   drive the box height, which is now `aspect-ratio`'s job).
5. New `html[data-theme='dark']` rules restoring today's `#e84d2e` / `opacity 0.88` / `#fff2d9`
   verbatim, plus `mix-blend-mode: normal` on `.about__badge`.

### 5a. Where the blend has to sit (a bug the first draft of this fix shipped with)

`mix-blend-mode` composites an element into the backdrop of its **nearest ancestor group**
(the closest stacking context). `.about__badge` is such a group — `position: relative` plus
`z-index: 3` — so putting `multiply` on the child `<svg class="about__badge-bg">` would have
blended it against the badge's own *transparent* contents, i.e. done nothing at all: the plate
would have rendered flat `#f9d7d7` instead of multiplying into the card. For the same reason the
rule must **not** gain `isolation: isolate`.

Applied on `.about__badge` itself the whole ribbon — plate and ink glyph edges composited as one
layer — multiplies into the card's group, whose painted backdrop is the `Union` (`z-index: 1`)
and, where they overlap, the flame (`z-index: 2`). That is precisely the Figma semantics of the
exported asset, where `mix-blend-mode: multiply` sits on the `Rectangle 60` group. Because multiply
is monotonic per channel against a fixed backdrop, the ink-vs-plate contrast measured in §2a is
preserved rather than degraded by the blend.

The gate now pins this down from both directions: `ribbon multiplies at the stacking element`,
`inner svg carries no blend (would be inert)`, `no isolation on the ribbon`, and
`blend backdrop intact (card positioned + z-index 3, union z-index 1)` — the negative probes
`blend-on-child` and `isolation-added` both fail it, as they must.

**`index.html`**

6. Drop `preserveAspectRatio="none"` from `.about__badge-bg` (viewBox `0 0 104.5 26`). With the
   aspect pinned, `xMidYMid meet` fills the box exactly — and if a future edit changes the box,
   the ribbon scales instead of distorting. The `Union`'s `preserveAspectRatio="none"` stays (F3).
7. `styles.css?v=59` → **`v=60`**. `main.js?v=24` untouched — no JS in this change.
8. Comment above the badge corrected to name the real source node and its paint.

**Not doing:** no JS, no localStorage, no asset re-encode, no deck geometry, no `lb-ch-*`/chromatic
aberration of any kind, no change to `--about-bg`/`--bio-card-bg`, no `height` animation.

---

## 6. Verification

Gate: `/tmp/verify_about.py` (static contract over `index.html` + `css/styles.css` + the two
exported SVGs), plus the untouched regression probes `grep -c lb-ch-` and the deck tag rules.

Asserted (64 checks, all green):

* badge `fill` equals the hex in `assets/about/about-badge.svg` (design is the source of truth, not a literal in the gate — a probe that edits only the SVG proves the gate follows it)
* `mix-blend-mode: multiply` lives on `.about__badge`, **not** on `.about__badge-bg`; `opacity` is `1` in the light rule; `.about__badge` carries no `isolation`
* the blend's backdrop is real: `.about__bio-card` stays `position: relative` + `z-index: 3` and the `Union` stays `z-index: 1` inside it
* `.about__badge` has `aspect-ratio: 104.5 / 26` (compared against the asset's viewBox, not a literal) and a `25.4cqw` width whose share and cap are re-derived from the design ratio
* `.about__bio-card` declares `container-type: inline-size`
* badge text is ink in light, cream in dark; the *rejected* pairing (cream on design pink) is asserted to **fail**
* dark-theme overrides exist for `.about__badge`, `.about__badge-bg` and `.about__badge-text`, reproducing the pre-fix declarations verbatim
* `about__badge-bg` no longer carries `preserveAspectRatio="none"`; the `Union` still does (F3 open on purpose)
* badge z-order unchanged (ribbon above logo, per the layer tree); tilt still −8.51°; vertical margin unchanged
* ≤860 px override still only sets `margin`, so mobile rendering is untouched
* `index.html` cache refs are `v60` / `v24`; CSS braces and `<svg>` tags balanced

**Negative probes.** The gate is run against 14 mutated copies of the tree in `/tmp/neg/` —
`fill-reverted`, `no-aspect-ratio`, `no-container`, `single-vw-width`, `dark-overrides-gone`,
`blend-dropped`, `blend-on-child`, `isolation-added`, `cream-text-back`, `nudge-deleted`,
`ca-reintroduced`, `preserveAR-back`, `union-pinned`, `v60-lost` — plus `asset-drift`.
All 14 are caught; none passes vacuously.

**Honest limits.** No headless browser exists in this sandbox (checked: `chromium`,
`google-chrome`, `firefox`, `~/.cache/ms-playwright`, `playwright` npm module — all absent, and the
CDN is not reachable), so the fix is verified as a **source contract**, not as a rendered frame.
Figma rate limits plus the S3 egress block also prevented a pixel overlay of `Light mode v2`
against `image-21.png`. The live preview at port 8000 is up — load `#about` at **1920 px** and
**≤860 px** to confirm visually; if the 169 px ribbon reads too large, the revert is one line
(`width: clamp(98px, 9.8vw, 128px)`), keeping the paint and contrast fixes.

## 7. Open items handed back

1. **F3** — trim the bio copy to two paragraphs *or* accept the stretched notch; then the card's
   aspect can be pinned honestly.
2. **F4 follow-up** — if the ribbon should clear the flame entirely: `margin-top: clamp(96px, 12vw, 172px)`.
3. Carried from PR #2: **D3** `object-position: 88% 50%` on `ccs-pos`, **D2** panel
   `520 → min(94vw, 640px)`, **D4** device mockups for the 600 × 1300 shots, and committing the
   gate scripts under `tests/`.
4. Re-run the Figma probes for `2042:8`'s About band once the rate limit clears to replace the
   §1b derived ratios with direct node coordinates.

---

## 9. Undo record — `23f5cbd` reverted

The follow-up commit that implemented **F4** (ribbon seat), **D3** (`ccs-pos` strip crop), **D2**
(lightbox panel width) and the `tests/` gate move was reverted on request.

| | State after the undo |
| --- | --- |
| `css/styles.css` | **byte-identical to `dc31297`** — blob `327d37a`, 70,722 bytes |
| `index.html` | **byte-identical to `dc31297`** — blob `42a1525`, cache refs `?v=60` / `?v=24` |
| `dc31297` (ribbon paint, proportion, ink text, blend target, dark parity) | **untouched** — this undo is one commit deep |
| `.lightbox__panel` | back to `min(92vw, 520px)`; `max-height` and `padding` never changed |
| `.deck-card__poster` | back to a single `object-position: top center`; no per-strip rule exists |
| `.about__badge` seat | back to `clamp(24px, 3vw, 44px)` — so the ribbon again crosses the flame's face. §2's paint fix is what makes that readable now: a multiply pastel plate instead of saturated red at 0.88 α |
| `tests/` | **kept.** Deleting the gate with the change would leave the revert unguarded, so `tests/verify_about.py` was re-pointed at the reverted state instead — the standing rule for an undo is that gates move to what exists, never that they vanish |

### To re-apply any of it

Each was one declaration, and all three are derived rather than eyeballed:

```css
/* F4 — ribbon clear of the flame's face (flame base sits at y 175) */
.about__badge    { margin: clamp(96px, 12vw, 172px) 0 0 0; }   /* was clamp(24px, 3vw, 44px) */

/* D2 — portrait posters 0.653x -> 0.811x, still downscaled (640 - 24 = 616 < 760 source) */
.lightbox__panel { width: min(94vw, 640px); }                  /* was min(92vw, 520px) */

/* D3 — ccs-pos strip leads with its KPI row; portraits and daymark stay at 50% */
.deck-card--5 .deck-card__poster { object-position: 88% 50%; } /* new rule */
```

§7's other two items — **F3** (the card's aspect, which needs your copy cut) and **D4** (device
mockups, i.e. new artwork) — were never implemented, so nothing about them changed.

### Gate after the undo

`python3 tests/verify_about.py` → **87 PASS / 87 checks**, and **15/15 negative probes caught with
named failures** (no tracebacks). New in this revision: the three source trees are pinned by blob
hash, a half-revert of any single piece fails, `seat`/`flame` geometry is parsed from the clamp
tops rather than their floors, and a hard-px seat is rejected by an assertion rather than a crash.


## F7-fix (Ask-33): the shipped portrait was vertically stretched

`assets/about/portrait-cutout.png` measured **685×1024** (canvas aspect 0.6689) while the
markup declared **784×910** (0.8615). Decoding the PNG's alpha channel and comparing the
subject silhouette against the user's replacement file:

| | old asset | replacement (832×1244 raw) |
|---|---|---|
| canvas aspect | 0.6689 | 0.6688 |
| subject bbox **width** / canvas width | **0.838** | **0.839** |
| subject bbox x-extent | 0.099..0.936 | 0.099..0.936 |
| subject bbox aspect (w/h) | **0.567** | **0.730** |
| crown y (top of head) | 1.1% of height | 23.2% |

Identical canvas aspect, identical subject **width**, identical horizontal framing — but 29%
more height. Same photo, same pose, one resampled non-uniformly: the old asset carries a
**1.287× vertical stretch**, so the person rendered ~22% too tall and narrow. The replacement
crop (832×966, aspect 0.8613) restores the design box the markup had been asserting all along,
and 784/910 is independently corroborated by the design's aura node `2075:372` (362×422 = 0.858).

Applied: lossless crop of the delivered PNG (the 278px discarded band's **max alpha was 2/255**,
i.e. nothing visible), attributes set to the file's real intrinsic size, `?v=2` on both `src`s.
No CSS changed: with `width: 100%; height: auto` the box aspect now follows the corrected file,
so `.about__persona` (`align-items: flex-end`, `min-height: clamp(320px,34vw,470px)`) becomes
min-height-driven at desktop — the figure sits ~127px shorter, which is the de-stretching, not a
regression. 11 new gate checks (§12b) decode the PNG with the stdlib only; 9 negative probes.
