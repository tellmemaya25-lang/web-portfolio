# tests/

Static contract gates for this portfolio. There is no build step and no CI on this repo, so these
are run by hand:

```sh
python3 tests/verify_about.py                # against this repo (default)
python3 tests/verify_about.py /path/to/copy  # against a mutated copy, for negative probes
```

## `verify_about.py` — 215 checks

Covers three things at once, in this order:

1. **The About section's Figma conformance** (`dc31297`, still shipped): the `Rectangle 60` ribbon's
   paint, proportion, blend target, dark-theme parity and WCAG contrast.
2. **The reverted follow-up** (`23f5cbd`, undone): F4 ribbon seat, D3 `ccs-pos` strip crop, D2
   lightbox panel width. These are *undo guards* — they assert the reverted values, so a
   half-revert that leaves one declaration behind fails. See `ABOUT-PROPORTIONS-PLAN.md` §9.
3. **Standing rulings that must never regress**: no chromatic aberration in any form (`lb-ch-*`,
   `.lightbox__ca`, `.has-lens`), the `hover-me` strip geometry (`left: 50%`, `left: 39%` above
   2400px), the frozen 25-rule `[data-active]` deck table, the `--about-bg` / `--bio-card-bg`
   palette, and the portrait's intrinsic aspect.
4. **Ask-34 — the scroll reveal** (§13): the vendored `ScrollTrigger` provenance (sha256 + a
   plugin/core version match, since a skew fails silently), script order and `defer`, `min-height`
   not `height`, the single scroll mechanism (no competing `animation-timeline`), the bail order,
   measured-not-hard-coded travel, `--deck-dur` reuse, the 12–40px travel cap, and that the ridge
   *scrubs* rather than playing once.
5. **Ask-37 — the profile on the bottom edge** (§14): the 80vh/80svh pair in fallback order, the
   `0.8613` constant re-derived from the PNG's own IHDR, `--creed-h` recomputed from `.creed`'s
   declarations so the two cannot drift, the shift living on `left` and never `transform` (GSAP owns
   transform on that element), the z-order, and that 861–1080 / ≤860 were left alone. Two checks
   exist purely so Ask-37 cannot silently undo Ask-34.

### Conventions that keep the gate honest

* **Design values are read, not typed.** Hex and viewBox come out of `assets/about/about-badge.svg`
  and `assets/about/bio-card-union.svg`, so editing the design asset moves the target and flags the
  CSS instead of silently disagreeing with it.
* **Geometry is parsed from the rule bodies.** `prop()` mirrors CSS last-wins by taking the final
  declaration, so a duplicate `left:` cannot hide behind an earlier one.
* **Clamp tops, not floors.** `clamp_hi()` refuses to fall back to the first px number it sees —
  that would read the flame's `100px` floor instead of its `152px` cap and turn a geometric
  assertion into one that passes for the wrong reason.
* **Comment-stripped matching.** `lb-ch-` and `.has-lens` survive in prose comments explaining their
  own removal, and `.lightbox__ca` is a prefix of `.lightbox__caption`, so both a strip and a word
  boundary are required.
* **Negative probes are mandatory.** A gate nobody has seen fail is a gate nobody trusts.
* **Portability.** Outside a git checkout the blob-pin checks are *reported as skipped* rather than
  failed — content assertions carry the load, and false alarms train people to ignore red.

### Probes

Run against mutated copies: `half-d2`, `half-d3`, `half-seat`, `half-v61`, `hard-px-seat`,
`escapes-plate`, `flame-widened`, `ribbon-reverted`, `no-aspect`, `blend-on-child`, `cream-text`,
`nudge-gone`, `ca-back`, `deck-touched`, `dark-gone`, `doc-drift`, `full-reapply`, plus the Ask-34
batch (`svh-removed`, `svh-vh-swapped`, `height-not-min`, `about-overflow-hidden`, `inner-uncentered`,
`mobile-44`, `css-timeline`, `plugin-tag-removed`, `plugin-from-cdn`, `plugin-tampered`, `stale-v65`,
`main-v24`, `storage-in-reveal`, `hardcoded-200`, `deck-card-target`, `no-registerPlugin`,
`not-wired`, `scrub-removed`, `scrub-true`, `ease-none`, `rise-positive`, `cap-80`, `once-on-horizon`)
and the Ask-37 batch (`width-vw-only`, `aspect-1.287`, `aspect-0.9`, `magic-114px`, `shift-transform`,
`shift-removed`, `z-under`, `figure-keeps-margin`, `no-stretch-row`, `creed-861-deleted`,
`alignself-lost`, `creedh-stale`, `bio-still-tiny`, `bio-lh-px`, `bio-lh-2.2`, `tablet-anchored`,
`mobile-74vw-gone`, `shadow-leaks`, `jsdom-stretch`) — all caught, all with named failures (no
tracebacks), including with `.git` removed.

Two probe-harness bugs are worth remembering, because both produced *false* "NOT CAUGHT" results and
could have led to deleting working checks: the FAIL matcher required a `| detail` suffix (checks with
an empty detail were invisible), and copying the tree with `.git` excluded silently skipped the
git-guarded section. Always confirm a probe actually changes the measured quantity.

## `verify_scroll_reveal.js` — 26 checks (jsdom, optional)

```sh
npm i jsdom          # not vendored, on purpose
node tests/verify_scroll_reveal.js
```

The only behavioural gate in the repo: it boots the real `index.html`, evaluates the three real JS
files in order, patches the ten span rects to the shipped desktop geometry **before** `main.js` runs
(jsdom reports every rect as 0×0, which would collapse the measured travel to its floor), then drives
the tween GSAP itself created — `progress(0)` → y = 0, `1` → the shipped −25.5 / −22.35 / −40 px,
`0.4` → 40% of the travel, back to `0` → y = 0. Those last two are the *reversibility* proof, which
no substring test of the source can give. Also covers the reduced-motion and no-plugin bail-outs, and
asserts nothing is left invisible.

Exits 0 with a `SKIP` line when jsdom is absent, so a fresh clone never sees a red gate over a missing
optional dependency. Two harness gotchas: call `window.close()` per scenario or the ScrollTrigger rAF
ticker keeps Node alive forever, and only dispatch `DOMContentLoaded` when `readyState === 'loading'`
or the whole bootstrap runs twice and the trigger counts double.

## `freeze_deck_table.py`

Regenerates the `DECK_TABLE` / `DECK_DIGEST` snapshot inside `verify_about.py`. Run it only when
the `[data-active]` geometry table is *intentionally* re-keyed — its purpose is to make an
unintended edit loud, so re-freezing to turn a red check green defeats it. Verified idempotent.

## Known gap

The earlier session's gates (`verify_deck.py`, `verify_tag.py`, `verify_lightbox.py`,
`verify_ca_removed.py`, `jstest/carousel.js` — 253 checks between them) lived in `/tmp` and were
lost when that sandbox went away; they were never committed, and that is why the gate now lives
here. `verify_about.py` re-asserts the invariants from those that can be reconstructed from the
shipped CSS (CA absence, deck table, `hover-me` left values, the 2400px nudge). The carousel and
lightbox **behavioural** tests still need a JS harness — `verify_scroll_reveal.js` proves the jsdom
approach works and is the template for them, but neither is covered yet.

There is also no browser in this sandbox (`chromium`, `google-chrome`, `firefox`,
`~/.cache/ms-playwright`, the `playwright` npm module — all absent, and the CDN is unreachable), so
everything here verifies a **source contract**, not a rendered frame. Visual confirmation still
means loading the preview at 1920px and ≤860px, light and dark.
