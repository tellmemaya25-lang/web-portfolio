#!/usr/bin/env python3
"""Regenerate DECK_TABLE / DECK_DIGEST inside tests/verify_about.py.

Only run this when the 25-rule [data-active] geometry table is *intentionally* re-keyed.
It exists so the frozen snapshot can never be quietly edited to make a red gate go green:
the diff it produces is visible, and the table it guards is the thing the reveal depends on.

    python3 tests/freeze_deck_table.py
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / 'tests' / 'verify_about.py'
css = (ROOT / 'css' / 'styles.css').read_text()

RULE = re.compile(r'\.card-deck\[data-active="(\d)"\] \.deck-card--(\d)\s*\{([^}]*)\}')
LEFT = re.compile(r'left:\s*([\d.]+)%')
WIDTH = re.compile(r'width:\s*([\d.]+)%')

rows = []
for m in RULE.finditer(css):
    left, width = LEFT.search(m.group(3)), WIDTH.search(m.group(3))
    rows.append((int(m.group(1)), int(m.group(2)),
                 left.group(1) if left else '-', width.group(1) if width else '-'))
rows.sort()
digest = hashlib.sha256(repr(rows).encode()).hexdigest()[:16]

src = GATE.read_text()
pat_tab = re.compile(r'(?m)^DECK_TABLE = .*$', re.M)
pat_dig = re.compile(r"(?m)^DECK_DIGEST = '.*'$")
if not (pat_tab.search(src) and pat_dig.search(src)):
    sys.exit('could not find DECK_TABLE / DECK_DIGEST literals in %s' % GATE)
src = pat_tab.sub('DECK_TABLE = ' + repr(rows), src, count=1)
src = pat_dig.sub("DECK_DIGEST = '" + digest + "'", src, count=1)
GATE.write_text(src)
print('froze %d rules -> sha256 %s' % (len(rows), digest))
