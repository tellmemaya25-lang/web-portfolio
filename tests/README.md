# tests/

Static contract gates for this portfolio. There is no build step and no CI on this repo, so these
are run by hand:

```sh
python3 tests/verify_about.py            # against this repo (default)
python3 tests/verify_about.py /path/to/copy   # against a mutated copy, for negative probes
```

## `verify_about.py` — 81 checks

Covers the About section's Figma conformance (`Rectangle 60` ribbon paint, proportion, seat,
blend target, dark-theme parity, WCAG contrast), the follow-up items D2/D3, and the invariants the
user has already ruled on — no chromatic aberration of any form, the `hover-me` strip geometry
(`left: 50%`, `left: 39%` above 2400px), the frozen 25-rule `[data-active]` deck table, and the
`--about-bg` / `--bio-card-bg` palette.

Design values are **read from the committed Figma exports** (`assets/about/about-badge.svg`,
`assets/about/bio-card-union.svg`), not hard-coded, so editing the asset moves the target and
flags the CSS instead of silently disagreeing with it. Colour values are parsed out of the rule
bodies they live in rather than compared to constants; constants compared to constants pass
vacuously.

## `freeze_deck_table.py`

Regenerates the `DECK_TABLE` / `DECK_DIGEST` snapshot inside `verify_about.py`. Run it only when
the `[data-active]` geometry table is *intentionally* re-keyed — its purpose is to make an
unintended edit loud, so re-freezing to turn a red check green defeats it.

## Known gap

The earlier session's gates (`verify_deck.py`, `verify_tag.py`, `verify_lightbox.py`,
`verify_ca_removed.py`, `jstest/carousel.js` — 253 checks between them) lived in `/tmp` and were
lost when that sandbox went away; they were never committed. `verify_about.py` re-asserts the
invariants from those that could be reconstructed from the shipped CSS (CA absence, deck table,
`hover-me` left values, 2400px nudge), but the carousel/lightbox **behavioural** tests still need
a JS harness. `/tmp` is not durable; anything worth keeping lives here.
