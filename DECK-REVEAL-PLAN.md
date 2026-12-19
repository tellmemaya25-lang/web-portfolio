# Deck Reveal Plan

Parts A and B were the geometry questions. **Part C shipped the answer that beat them
(a lightbox).** Part D is the research into presenting the five works themselves, and it
found one real defect plus one cheap win, and Part E is what came of acting on it.

> **Status.** A, B, C are done. D1 (caption contrast) **shipped** in `a64a955`. **Part E shipped**
> (one-click activation, the carousel) — but **its lens treatment no longer exists**: the chromatic
> aberration was removed in Part H. What survives of the look is blur only. Everything else in D
> remains a **proposal, not applied** — D2 and D3 are still awaiting a go-ahead.
>
> Parts F and G were written, shipped and then reverted (asks 20 and 22), so their letters are
> deliberately skipped rather than reused. Part H is the current contract.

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

> **Superseded by Part H.** Everything below describes what shipped in `d9277b2`; the aberration half
> (`#lb-ch-cyan`, `#lb-ch-r`, `.lightbox__ca`, `lb-ca`, `.has-lens`) is gone from the tree. Read this
> section as the reason the removal had to take both filters and the isolation group with it.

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
* **`width: min(94vw, 640px)`** (D2) — +56% area on the three posters, no cost to the phone shots.
  Left at 520 deliberately: this turn changed the dialog's behaviour *and* its look, and stacking an
  unrequested size change on top makes it harder to tell which one you are reacting to.
* **Device frames for `daymark` / `ccs-pos`** and the `Web design` label contradiction (D4) — need
  new source art, so they are yours to produce.

---

# Part H — chromatic aberration, removed (shipped)

## H1. Why this letter, and why this time it is a deletion

The effect has now been asked away four separate ways: **19** wanted it gone and the photo re-framed,
**20** undid that, **21** asked for it relocated to the left and right edges, **22** undid that, and
**23** asked for it gone in the barest possible terms. That is a verdict, not a brief, so this part
does not propose a third location for the fringe. It deletes it and records what the deletion has to
take with it, which is more than the overlay itself.

F and G are not renumbered into H. Both were committed (`c5b8a07`, `1736444`) and both were reverted
byte-for-byte (`001e9bf`, `dc693a5`); reusing their letters for an unrelated change would make the
doc contradict its own history.

## H2. The coupling: why removing "the aberration" is four deletions, not one

The aberration was never one layer. It was a **recombination**, and the two halves are load-bearing
for each other:

| piece | what it did | consequence of removing only this |
|---|---|---|
| `.lightbox__ca` overlay | same bitmap through `#lb-ch-r` (red only), `mix-blend-mode: screen`, `scale(1.004)` | — this is the requested deletion |
| `filter: url(#lb-ch-cyan)` on `.lightbox__img` | zeroed the red channel of the *base* image | **every poster renders teal.** Its matrix is `0 0 0 / 0 1 0 / 0 0 1` — the red row is zero |

The cyan filter was not a tint. Screen-blending two channel-isolated copies is exact addition, so the
base had to be pre-stripped of red or the recombined image would be *doubled* in the red channel.
Remove the overlay and keep the filter and you have removed the addition but not the subtraction.
So both `feColorMatrix` defs, the overlay element and the `<img>` filter leave in the same commit.

Two more things go because their only consumer is gone:

* **`isolation: isolate` on the stage** — it existed to bound the blend group. With no
  `mix-blend-mode` in the dialog it does nothing, and leaving it in place advertises a blend that a
  future reader would go looking for.
* **`.has-lens`** — the JS capability probe. It was there because a `url(#id)` reference can fail to
  resolve, which would have left a full-colour photo under an un-stripped red copy. There is no
  `url(#…)` anywhere in the dialog now, so there is nothing left for it to protect, and a gate that
  gates nothing is a trap: `.lightbox__defocus` was `display: none` behind it, which means the
  fallback was *also* the off switch for a treatment that works fine on its own.

## H3. What survives, and why it is allowed to

Blur was never the thing being complained about, so it stays, untouched:

* **`.lightbox__defocus`** — a second copy of the bitmap, `blur(7px) saturate(1.06)`, radially masked
  (`transparent 52% → #000 100%`) so only the corners soften. It is now `display: block` outright.
  It needs no capability gate because everything it uses — `filter`, `mask-image`, `radial-gradient`
  — degrades on its own: an unsupporting engine shows a sharp, correct corner rather than a broken one.
* **`lb-focus` / `lb-focus-back`** — the 620 ms ramp out of `blur(16px)` + `opacity 0.35` ± 14px drift,
  restarted per step by the class/reflow dance in `refocus()`, still declared only inside
  `prefers-reduced-motion: no-preference`.
* **`backdrop-filter: blur(9px)`** on the scrim, and the fixed `width: min(92vw, 520px)` panel with its
  12px mat. No `--lb-ar`, no `fit-content`, no `data-frame` mount split: F's framing stays reverted.
* The variable the layer reads is now **`--art-src`** (was `--ca-src`). Renamed rather than left,
  because a name that cites a removed effect is a lie that outlives the diff. One writer
  (`paintLayer`), one reader.

Sizes moved −1.5 kB net: CSS 56,752 → 55,898, HTML 18,170 → 17,285, JS 51,648 → 51,870 (comments
grew as code shrank). Cache refs **v43 / v18**.

## H4. Verification

Standing rule: a gate that asserts a removed feature is a lie if left in, and silent coverage loss if
deleted. The L block has now been rewritten for the third time, so it is retired rather than edited
again — `verify_lightbox.py` keeps the dialog's **behaviour** (J) and its **caption contrast** (K),
both of which survive any change of look, and the look itself moved to a dedicated file named for the
claim it makes:

| gate | checks | covers |
|---|---|---|
| `verify_deck.py` | 19 | strip geometry, untouched by this change |
| `verify_tag.py` | 25 | the reveal trigger and cache refs |
| `verify_lightbox.py` | 37 | one-click open, carousel, focus ring, caption contrast |
| `verify_ca_removed.py` | **44** | **new** — H2's four deletions, H3's survivals, and that F/G stayed reverted |
| jsdom `carousel.js` | 100 | live DOM: C3–C5 track `--art-src`, D1–D23 the contract, I1–I2 that the layers are decoration |
| | **225** | |

`verify_ca_removed.py` is written so a *partial* removal fails, since that is the realistic mistake:
A3/A4 catch a surviving filter, A5 catches a filter left on the `<img>` (the teal bug), D17–D21 pin
the defocus layer's exact arithmetic (`inset: -24px` against `calc(100% - 48px)`), and D16/D17 assert
the reverted experiments have not crept back. Two instrumentation lessons from building it: substring
absence checks lie (`lb-ch` matched `--lb-chrome`, `.lightbox__ca` matched `.lightbox__caption`), so
selector tests use boundaries; and the `blur(16px)` the focus ramp starts from lives **inside the
`@keyframes`**, not on the `.is-focusing` rule, which the first draft of the gate had wrong.

## H5. Still open

Unchanged from E5, and unaffected by H: **D3** `object-position: 88% 50%` on `ccs-pos` (one line,
awaiting a go), **D4** device mockups for the 600×1300 shots (needs source art), and **D2** the panel
width, which is still `520px` by deliberate choice — this turn changed the look, so measuring the
look against a wider frame in the same step would confound the two.
