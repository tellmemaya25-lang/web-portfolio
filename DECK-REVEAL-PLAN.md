# Deck Reveal Plan

Parts A and B were the geometry questions. **Part C shipped the answer that beat them
(a lightbox).** Part D is the research into presenting the five works themselves, and it
found one real defect plus one cheap win.

> **Status.** A, B, C are done. D1 (caption contrast) **shipped** in `a64a955`. Everything
> else in D is a **proposal, not applied** — awaiting a go-ahead.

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

* **Prev/next inside the lightbox.** Research consensus is that a 5-item gallery still earns
  arrow-key navigation, a wrapped-at-the-ends pair of buttons and an `aria-live` "3 of 5" counter,
  with the neighbouring image preloaded. But the deck is already the navigator — the strips are the
  index, and clicking a strip is one move away. Adding a second navigation model on top of the deck
  doubles the states `initNavigation` must unwind and invites focus bugs for ~zero discovery gain.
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
