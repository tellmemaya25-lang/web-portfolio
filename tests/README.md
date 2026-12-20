# tests/

Static contract gates for this portfolio. There is no build step and no CI on this repo, so these
are run by hand:

```sh
python3 tests/verify_about.py                # against this repo (default)
python3 tests/verify_about.py /path/to/copy  # against a mutated copy, for negative probes
```

## `verify_about.py` — 91 checks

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
`nudge-gone`, `ca-back`, `deck-touched`, `dark-gone`, `doc-drift`, `full-reapply` — all caught, all
with named failures (no tracebacks), including with `.git` removed.

## `freeze_deck_table.py`

Regenerates the `DECK_TABLE` / `DECK_DIGEST` snapshot inside `verify_about.py`. Run it only when
the `[data-active]` geometry table is *intentionally* re-keyed — its purpose is to make an
unintended edit loud, so re-freezing to turn a red check green defeats it. Verified idempotent.

## Known gap

The earlier session's gates (`verify_deck.py`, `verify_tag.py`, `verify_lightbox.py`,
`verify_ca_removed.py`, `jstest/carousel.js` — 253 checks between them) lived in `/tmp` and were
lost when that sandbox went away; they were never committed, and that is why the gate now lives
here. `verify_about.py` re-asserts the invariants from those that can be reconstructed from the
shipped CSS (CA absence, deck table, `hover-me` left values, the 2400px nudge), but the
carousel/lightbox **behavioural** tests still need a JS harness.

There is also no browser in this sandbox (`chromium`, `google-chrome`, `firefox`,
`~/.cache/ms-playwright`, the `playwright` npm module — all absent, and the CDN is unreachable), so
everything here verifies a **source contract**, not a rendered frame. Visual confirmation still
means loading the preview at 1920px and ≤860px, light and dark.
