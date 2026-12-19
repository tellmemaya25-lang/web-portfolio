# Deck Reveal Plan

Parts A and B were the geometry questions. **Part C shipped the answer that beat them
(a lightbox).** Part D is the research into presenting the five works themselves, and it
found one real defect plus one cheap win, and Part E is what came of acting on it.

> **Status.** A, B, C are done. D1 (caption contrast) **shipped** in `a64a955`. **Part E shipped**
> (one-click activation, the carousel). **Part F shipped** — the treatments were taken *off* the
> photograph and the frame became aspect-derived, which also resolved D2 on the way.
> Still awaiting a go-ahead: **D3** (`object-position` on `ccs-pos`) and **D4** (device frames).

---

# Part A — the reveal model (shipped, `e512d6f`)

See git history for `DECK-REVEAL-PLAN.md` at `fe0e283`. Summary of what survives in the CSS:

* One active strip at a time, keyed to `.card-deck[data-active="N"]`; no `:hover`, no `:has()`.
* 25 generated rules (`5 × 5`), the active rule carrying a `transition-delay: 0s` override
  for the 50 ms neighbour-stagger tail that the hand-written table had.
* Active reveal capped at **53.84%**, neighbours floored at **10.00%**, order violations **0/5**,
  own-centre travel **15.92 / 6.42 / 0 / 6.42 / 15.92%** (old model: up to 62.1%).

# Part B — could the frame show the full width? (answered, rejected)

`cover` crops width only when `revealW% × deckW / deckH < artAspect`. On desktop the box
aspect is `0.2968 × A`, so a full 2:3 width needs **A ≥ 2.246** and the 600×1300 shots need
**A ≥ 1.556** (they already show 100% of their width). Strips 1–3 show 79.2% of width on 16:9
desktops, 71.2–72% on 16:10 laptops, 100%/98.2% at ≤860 — **the crop is caused by the deck
being `100svh` tall, not by the frame.** Closing to 68% (16:9) drops a neighbour to 8.0%; 75.6%
(1440×900) drops it to 6.1%. Both break the 10% floor.

# Part C — the lightbox (shipped, `f21d2da`)

Second activation of an already-pinned strip opens `#poster-lightbox`. Measured effect:
strips 1–3 poster **width** 79.2% → **100%**, strips 4–5 **height** 87.4% → **100%**, cost
**0 added bytes** of artwork, 0 change to the deck geometry table. Conventions copied from the
contact dialog (body-level node, `role="dialog"`, `aria-modal`, focus trap, GSAP entrance gated
on `prefersReducedMotion()`, Escape precedence lightbox → modal → deck).

---

# Part D — how to present the five images better

## D0. What the files actually are

Everything below is measured from the assets or from the rendered page, not assumed.

| # | file | px | aspect | what is in it | deck label |
|---|---|---|---|---|---|
| 1 | `flicker.jpg` | 760×1140 | 0.667 | film poster, "FLICKER", two faces, full billing block | Graphic design |
| 2 | `sungsong.jpg` | 760×1140 | 0.667 | film key art, tagline, 4 billed cast, festival + production logos | **Video editing** |
| 3 | `gryffindor.jpg` | 760×1140 | 0.667 | portrait/event poster, "Mr and Ms CCS Week" | Photography |
| 4 | `daymark.jpg` | 600×1300 | 0.462 | **raw Android screenshot** of the Daymark habit app | Mobile development |
| 5 | `ccs-pos.jpg` | 600×1300 | 0.462 | **raw Android screenshot** of a POS dashboard | **Web design** |

Two of these are not design artefacts, they are screenshots of a phone. That distinction
drives most of the recommendations.

## D1. Fix first: the caption was invisible — **SHIPPED**

Sampled from the rendered dialog: the blurred scrim under the caption reads `rgb(47, 40, 30)`,
so `--ink #1a1717` composited to **1.22:1** and `--accent #9a3333` to **1.62:1** against it.
WCAG AA asks 4.5:1; the project line was ~3× under the *minimum*, and ~13× under what the same
colours achieve on a solid card. That is why the strip label was legible in the screenshot while
the project name under it was not. `--ink` was never wrong — it was computed against `--bg-base`,
and a dialog scrim over live photography is not `--bg-base`.

The fix puts the caption **inside a solid `--card-bg` / `--card-border` panel**, mirroring
`.contact-modal__panel`, so the ratio is deterministic in both themes rather than dependent on
whatever happens to be behind the page:

| pair | before (scrim) | after (panel) |
|---|---|---|
| `--ink` on light panel | 1.22:1 | **15.56:1** |
| `--accent` on light panel | 1.62:1 | **7.88:1** |
| `--accent #f28b82` on dark panel | ~1.9:1 | **6.53:1** |
| project line (0.82 opacity composite) | — | **9.25:1** |

No text-shadow, no backdrop blur, no `color-mix` — all three would leave the number dependent
on the page content underneath.

## D2. The cheap win: the poster panel is leaving half the available detail on the table

> **Resolved by Part F**, and delivered larger: the panel is no longer a constant at all, so the
> posters reach 620×930 (0.816× native, +56%) while the screenshots stop sitting in 90–234px of
> empty mat. Kept here as the reasoning that got there.

The panel is `min(92vw, 520px)` less `2 × 12px` padding = **496 px of image width**, while the
source is 760 px. The three posters are **width-bound** in the dialog, so they render at 0.653×
native when the viewport has height to spare:

| art | now (496 panel) | at a 616 panel | binding |
|---|---|---|---|
| flicker / sungsong / gryffindor | 496×744, 0.653× | **616×925, 0.811×** | width → **+56% area** |
| daymark / ccs-pos | 429×930, 0.715× | 429×930, 0.715× | **height → unchanged** |

One line — `width: min(94vw, 640px)` — with `max-height` left exactly as it is. It is free
because 616 < 760, so the posters gain **real pixels, not resampling**, and because the phone
shots are height-bound they cannot get worse. The 520 cap came from `.contact-modal__panel`
being a *form*; a dialog whose whole job is one image should size to the image. Worth checking
against the theme toggle's own visual balance before shipping, since it is the most visible
number in the change.

## D3. The strip crop is doing more damage than good — but the fix is per-file, not global

Simulated at the real rest window (233×979 at 1920×1080) in `docs/gallery-crop-comparison.png`.
A 760×1140 poster displays at 653×979 under `cover`, so the strip shows **35.7% of the width**
(`object-position: 50%` → poster x 32.2–67.8%). A 600×1300 shot displays at 452×979 → **51.6%**
(x 24.2–75.8%).

What that produces today, read off the simulation:

| strip | what the visitor sees at rest | verdict |
|---|---|---|
| flicker | `LICKE` | the title is destroyed — and unfixable here, it spans the full poster width |
| sungsong | `LD OF SURVIVAL, DECEPTION` / `NGSU` | tagline and title both cut mid-word |
| gryffindor | face + `MS.` / `GR` / `KATE CA` | face survives (it is a portrait), text does not |
| daymark | `ark` / `today count.` / `5 steps to go.` | mid-word, and illegible regardless (see below) |
| ccs-pos | `y` / `Revenue ₱120.00` / `00` / partial `Food cost` | one card cut, one orphan digit |

Per-strip `object-position` was tested (30 / 50 / 46 / 25 / 88%). Results split honestly in two:

* **`ccs-pos` at 88% is a clear win** — `Revenue ₱120.00`, `Food cost 22.2%`, `Made 0 / Sold 4 /
  Left 44`, both line items. Big numerals survive a narrow window; this is the one crop worth
  changing. **Recommend adopting.**
* **`daymark` at 25% trades one truncation for another** (`h start, Jeremiah.` / `ake today cou`).
  The strip is 17.9% of the screenshot's display width; the whole frame would need
  `min(233/600, 979/1300) = 0.388×` to fit, turning a 14 px UI label into 5.4 px. **No crop
  offset rescues a UI at that scale** — which is the argument for D4, not for a better `object-position`.
* **`flicker` / `sungsong` / `gryffindor`: leave at 50%.** They are portraits-with-type; the face
  is the right thing to lead with, the title is the lightbox's job, and shifting the window only
  swaps which word is cut.

## D4. The two screenshots are the actual problem

Raw phone screenshots are the one presentation choice every portfolio source warns against:
"Raw screenshots without any framing. Looks like you didn't try", and the fix is mechanical —
**web work in a browser/MacBook frame, mobile in an iPhone/Android frame, one background style
across all projects**, because "different backgrounds, different frames, different crops. Looks
unprofessional" (screenhance). Two further findings from the same research thread apply directly:

* **`ccs-pos` is labelled "Web design" but is unmistakably a phone app.** That is the single
  clearest mislabel on the page, and it is the kind of thing a reviewer notices in seconds. Either
  the label moves to Mobile/UI or the asset gets a desktop frame — as it stands the two contradict
  each other.
* **The screenshots are dirty.** `daymark` shows a status bar at 12:50 with **battery 53** and
  notification icons; `ccs-pos` shows 3:21, **battery 46**, and unread-message badges. Both name a
  real user ("Jeremiah"). Research guidance is to strip exactly this before capture, and to keep
  to "one strong screen, not a collage" — the 4-item POS list proves nothing, while the KPI row
  (`Revenue ₱120.00`, `Food cost 22.2%`) is the actual outcome and should be what is visible.
  `Made 0` sitting next to `Sold 4` is a visible internal inconsistency in the data too.

Suggested, in order of value per unit of work:
1. Re-capture both inside a device frame on one shared background, at 2× the displayed size,
   cropped to the one screen that carries the result (daymark's onboarding/momentum, the POS KPI row).
2. Reframe `ccs-pos` as **Product / UI design** so label and asset agree.
3. Until then, `object-position: 88%` on `ccs-pos` (D3) is a one-line improvement.

## D5. Labels vs artefacts, and what the deck cannot do

`sungsong` is billed as **Video editing**, but what the card shows is a **film poster** — a
still cannot evidence motion work. Multiple sources converge on this: motion/GIF walkthroughs
"evidence that you ship working software", and static images should be supplemented with video
where the discipline is time-based (madegooddesigns, toptal). Same asymmetry as D4 in the other
direction: the deck claims a discipline the artefact cannot prove. Options, cheapest first:
a short silent loop of the edit as the strip's `src`; a play affordance on the strip that deep-links
to a hosted clip; or relabel to "Film poster / key art", which is what is actually shown. Note that
a looping strip would need pause/stop control to stay WCAG-conformant, and it costs bytes the
760 px cap has no headroom for.

## D6. Things deliberately not recommended

* ~~**Prev/next inside the lightbox.**~~ **Reversed on request; shipped as Part E.** The reasoning
  that rejected it was that the deck is already the navigator, so a second navigation model doubles
  the states `initNavigation` must unwind for little discovery gain. That argument held only while
  the dialog was a static single image; once the owner asked for a slideshow, the ask outranked it.
  What the research prescribed was adopted rather than improvised: a live `N of 5` counter, wrapped
  ends instead of disabled ones, preloaded neighbours, a distance-or-velocity swipe threshold,
  controls outside the caption, and a real three-control focus ring.
* **Zoom/pan.** Capped by the source: 760 px native at a 616 px panel leaves under 1.2× headroom
  before upscaling, well below the 4–8× zoom convention. Zoom is only defensible for genuinely
  high-resolution media, and the `664f3ca` pass (12.9 MB → 556 KB) means **there is no higher tier
  to load**; `convert -resize '1200x>'` returns byte-identical output.
* **Shared-element morph.** `startViewTransition` is Chrome/Edge 111, Safari 18, FF 144 — a
  cross-browser dependency for a nicety, and the deck's own reveal already animates.
* **Widening the deck frame** — settled in B, rejected in C. The 53.84% cap and 10% neighbour floor
  stay.

## D7. Standing risks carried into D

* `object-position` changes must be **strip-specific, not `.deck-card img`-wide** — the same
  selector governs the active and collapsed states, and the reveal caps at 53.84%, so a single
  global value changes what every state shows.
* The strip's decoded URL is reused by the lightbox; any per-strip crop lives on the strip only,
  so the dialog keeps showing the whole frame. No new tiers, so no `srcset`.
* Both screenshots name a real person ("Jeremiah") in production UI. If that is not the visitor,
  it is a live data disclosure and worth resolving before the site is public, independent of layout.

---

# Part E — one click, a carousel, and a lens (shipped)

## E1. Two-step activation is gone

One click on any strip now pins it **and** opens the dialog on that poster. The pin is written
before the dialog appears, so the deck is already on the right strip while the panel animates in.

The trade: a strip press no longer *releases* a pin, because with a dialog arriving on top of it,
a same-press unpin was unreachable anyway. Release now belongs to Escape, the outside click, and
`deck.reset()` — all three already existed.

That exposed a latent bug worth recording: the deck's click-outside handler ran on any click
outside `#works`, and the dialog is a **body-level** node by design, so every press inside the
lightbox — an arrow, a swipe, the scrim — was read as "clicked away" and collapsed the strip being
viewed. It went unnoticed while the dialog had exactly one control (close, which resets anyway).
With a carousel it becomes visible: stepping could unpin the deck under your feet. Now guarded by
`modal-open`, which both dialogs already set.

## E2. The carousel

`prev / counter + dots / next` sits in a **bar under the art**, not over it. The panel is 520px and
the dialog exists to show a whole poster, so overlaying arrows would cover the thing being revealed
— and a bar on `--card-bg` keeps the glyphs at 14.87:1 instead of placing controls over artwork of
unknown luminance, the exact mistake D1 fixed.

| affordance | behaviour | why |
|---|---|---|
| arrows | wrap around | 5 items with an always-visible counter; a dead end is the worse convention |
| `←` `→` `Home` `End` | same ring | lightbox consensus: keyboard parity with the buttons |
| counter `3 of 5` | `role="status"` + `aria-live="polite"` | swipe and arrow steps must be announced like a click's |
| dots | static, `aria-hidden` | 5 extra tab stops for no information the counter lacks |
| swipe | `\|dx\| >= 44` **or** `\|dx\| >= 18 and dx/dt >= 0.5` | distance *or* velocity: a slow drag and a flick both count, a tap does not |
| neighbours | `new Image()` at both ends | costs 0 bytes — same URLs the strips already loaded |

Focus: the dialog is still the entry point (so its `aria-labelledby` reads the project name aloud),
and Tab rotates `prev → next → close → prev`. Three controls, and `focusin` is watched to prove no
press escapes onto the page behind.

## E3. Blur and chromatic aberration

> **Superseded by Part F** for everything affecting the photo: the channel-split overlay, the corner
> defocus duplicate and both filter defs were removed, and the separation moved onto the mount. The
> one-click and carousel parts (E1, E2) stand unchanged.

The effect is **two layers of one bitmap**, not a recolour. `#lb-ch-cyan` reduces the `<img>` to its
green+blue channels; `#lb-ch-r` draws the same pixels red-only, screen-blended, at `scale(1.004)`.
Screen-blending channel-isolated copies is exact addition, so **at scale(1) the two recombine to the
original image** — which is why the treatment can sweep from a ~15px fringe down to ~1px and never
read as a colour tint. Scaling (rather than translating) also means the displacement **grows with
radius, which is how transverse chromatic aberration behaves in a real lens** — nil in the centre,
worst in the corners.

* `lb-ca` sweeps `scale(1.06) → 1.004` on open and on every step.
* `lb-focus` pulls the stage out of `blur(16px)`, `opacity 0.35` and a 14px directional drift, with
  `is-back` mirroring it, so a poster visibly *comes into focus* from the side you came from.
* A third copy is blurred 7px and radially masked so only the corners soften — lens defocus, and it
  hides the red layer's own edge.
* The scrim went 4px → 9px so the page behind reads as out-of-field.
* All animation is declared only inside `prefers-reduced-motion: no-preference`; the faint resting
  fringe survives because a colour treatment is not motion. Nothing loops, so WCAG 2.2.2 stays moot.

Two failure modes closed while building it. `color-interpolation-filters="sRGB"` is required on both
filters — the SVG default is linearRGB, which would gamma-round-trip the pixels and break the exact
recombination. And because a `url(#id)` reference that fails to resolve would leave a full-colour
image with a red copy screen-blended across it, `.has-lens` is applied **only after JS confirms both
defs exist**; the fallback is a plain poster.

## E4. Verification

A jsdom harness (`/tmp/jstest/carousel.js`) now *drives* the real functions extracted from
`main.js` — 78 behavioural checks: one-click open plus pin in the same press, wrap in both
directions from every entry point, counter and dot sync, the three-control focus ring with a
`focusin` tripwire, the exact swipe thresholds (a 3px drag and a slow 20px drag must do nothing),
layer re-pointing per slide, the `has-lens` fallback, and focus restoration to the originating strip.
Static gates add 60 (`L1–L21` cover what jsdom cannot see: filter defs, blend isolation, mask
prefixes, the `inset`/`background-size` arithmetic) plus the untouched deck (19) and callout (24)
gates. **181 checks, all passing.**

Caught by reading the numbers back rather than by luck: the defocus layer was first written as
`inset: -12px` with `calc(100% + 24px)` — the inset had *already* grown the box by 24px, so the copy
rendered 8% oversized and misregistered against the sharp centre. `L10b` now asserts the two numbers
cancel out.

## E5. Still open

* **`object-position: 88%` on `ccs-pos`** (D3) — one line, still awaiting a go.
* ~~**`width: min(94vw, 640px)`** (D2)~~ — overtaken by Part F's derived frame, which gives the
  posters more than that and takes the screenshots out of their empty mat.
* **Device frames for `daymark` / `ccs-pos`** and the `Web design` label contradiction (D4) — need
  new source art, so they are yours to produce.

---

# Part F — the photo goes clean, the frame follows the artwork (shipped)

## F1. What was removed, and why that was the right call

Part E put three treatments *on the photograph*: a red channel-split overlay screen-blended across
it, a radially-masked blurred duplicate over its corners, and an SVG colour filter pair. All three
were my choice, not a requirement, and all three altered the thing a visitor is there to judge. For a
design portfolio that is the wrong trade: the artefact should be the only unfiltered thing on screen.

Removed completely — the two overlay elements, both `feColorMatrix` defs, the `--ca-src` plumbing,
the `lb-ca` scale keyframes, and the `.has-lens` capability gate (which existed only because a
`url(#id)` reference that fails to resolve would have left a red duplicate screen-blended across the
art; with no filters there is no such failure mode to guard).

`verify_frame.py` A1–A8 now assert the absence positively: no `filter:` on the photo, no
`mix-blend-mode` anywhere in the dialog, no overlay selectors, no `--ca-src` in any shipped file,
and no animation or transform ever applied to `.lightbox__img`.

## F2. The framing was the real problem, and it was one number

The dialog had a single constant — `width: min(92vw, 520px)` — serving two different aspect families
(0.667 posters, 0.462 screenshots). A fixed box can only suit one of them, and it was tuned for
neither:

| at 1920×1080 | before | after | gain |
|---|---|---|---|
| posters (2:3) | 496×744, 0.653× native | **620×930, 0.816×** | **+56% area** |
| phone shots (0.46) | 406×880 painted inside a 496 box | **429×930** | +12% area |
| dead mat beside the art | 0px / **90px** | 0px / **0px** | — |

The right-hand column of that last row is the part a fixed box could never fix. Measured at
1280×800 and 1024×768 — ordinary laptop heights — the phone shots were sitting in a 496px frame with
**219px and 234px of empty mat** respectively, because the art is height-bound and the box was
width-driven. So the improvement is not "make the panel bigger" (that was D2, +56%): it is *derive*
the size, and D2 came out of it automatically and larger.

One formula, three ceilings, and the file's own ratio picks which binds:

```
width: min(
  calc((100svh - 150px) * var(--lb-ar)),   /* height the dialog can afford × the art's ratio  */
  calc(min(94vw, 780px) - 2*mat - border), /* the viewport, so nothing overflows on a phone   */
  var(--lb-nat)                            /* the file's native width: never upscale            */
);
```

`--lb-ar` and `--lb-nat` are written per slide from the strip's intrinsic size — which each deck
`<img>` already declares as HTML attributes, so they are readable before any decode and need no
`getBoundingClientRect()` probe. This matters because the deck's standing rule is that geometry lives
in CSS, not JS: the script supplies *data about the artwork*, and the stylesheet still owns every
layout decision. There is no per-file table and no resize handler.

## F3. Two frame languages, chosen by ratio

`data-frame` is set from `ar >= 0.6`: the three 0.667 works are **prints** (3px corners, a 1px
hairline, contact shadow), the two 0.462 works are **screens** (22px corners matching the device's
own radius, a two-ring bezel highlight). It reads the geometry rather than the filename, so a fourth
screenshot dropped into the deck is classified correctly without touching code. Rounding a screenshot
like a screen is the cheap half of D4's device-frame advice; the expensive half still needs new art.

## F4. What survived, and where the colour beat went

* **Blur stays, but never at rest.** `lb-focus` still pulls each poster out of `blur(16px)` and ends
  at `blur(0)`; the scrim went to 9px behind the dialog. So the transition reads as a lens focusing
  while the settled image is exactly the file.
* **Chromatic aberration moved onto the mount.** The stage now carries `2px 0 0` red and `-2px 0 0`
  cyan offset shadows — no blur, no spread — so the fringing sits on the mat *outside* the image box
  instead of across its pixels, and `lb-fringe` sweeps 9px → 2px on every step. Same gesture, zero
  pixel cost. `verify_frame.py` E8 asserts the shadows are offset-only, which is what guarantees they
  cannot cover artwork.
* Still gated on `prefers-reduced-motion: no-preference`; nothing loops, so WCAG 2.2.2 stays moot.

If even the transient blur is unwanted, it is one deletion: the `lb-focus` entry in that media query.
Not applied, because they asked for blur and this is the reading that keeps the photo clean at rest.

## F5. Verification

`verify_frame.py` is new: 49 checks. A1–A8 the absence of the lens; B1–B9 the derived-width formula,
its three ceilings and the removal of the 520px box; C1–C4 that `--lb-chrome` (150px) exactly covers
the dialog's vertical chrome (2×20 outer + 2×12 mat + 2×1.5 border + 2×10 gaps + 20 caption + 40 bar
= 150) so the stack can never overflow a viewport; D1–D5 replays the formula over **the five real
files × 11 viewports** — dimensions parsed from `index.html`, not hardcoded — asserting no upscaling
(worst 0.844×), no height overflow, no 94vw breach; E1–E8b the two mounts and the shadow shape;
F1–F8b the animation contract. The jsdom harness grew to 90 checks: it now proves the per-slide
properties (`0.6667`/`760px` → print, `0.4615`/`600px` → screen), that stepping **between** families
re-derives rather than latches, and that an asset with no intrinsic size falls back to the print
frame and the CSS default instead of collapsing. Total **220 checks passing**, plus the deck (19) and
callout (25) gates unchanged.

Two gate bugs and one CSS-cleanup miss were caught on the way, all in my own tooling rather than the
site: the comment-strip step deletes the `/* ===` section separators, so slicing the lightbox block on
them crashed; `'lb-ch' in css` matched `--lb-chrome` and `'.lightbox__ca' in css` matched
`.lightbox__caption`, so those absence checks needed `lb-ch-` and `\.lightbox__ca[ ,{]`; and my
span-replacement left the *original* `.lightbox__img` rule alive behind the new one, which is exactly
the kind of thing a brace-depth count won't tell you.

## F6. Known edges

* **`svh` on mobile.** The height ceiling uses `100svh`, so as a browser's URL bar hides, the frame
  grows. Because the panel is now `fit-content`, it re-hugs rather than leaving a gap — but the
  poster will visibly resize mid-scroll-on-first-tap. `lvh` would be stable and smaller; `dvh` wrong.
* **`fit-content` fallback.** Unsupported (pre-13 Safari) → the panel takes its `max-width` of 94vw
  and behaves like the old fixed box. Degraded, not broken.
* **Nested `min()` inside `calc()`.** Valid CSS and widely supported, but it is the one construct here
  a very old engine could drop; if it fails, the `width` declaration is discarded and the image falls
  back to its intrinsic 760px capped by nothing — worth a glance on a real device before publishing.
* **A frame is not a device.** The 22px radius says "screen" but there is no bezel, no notch, no
  shadow depth. It is matting, not the framing that D4 asks for.
