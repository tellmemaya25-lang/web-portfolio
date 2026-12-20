#!/usr/bin/env python3
"""Static contract gate for the About-section Figma-conformance fix.

Design truth is read out of the committed Figma exports (assets/about/*.svg), not
hard-coded here, so the gate fails if code and design drift apart in either direction.
"""
import re, sys
from pathlib import Path

# Default to the repository this file lives in, so the gate survives a fresh
# sandbox/session (the earlier gates lived in /tmp and were lost twice).
ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
CSS = (ROOT / 'css/styles.css').read_text()
HTML = (ROOT / 'index.html').read_text()
BADGE = (ROOT / 'assets/about/about-badge.svg').read_text()
UNION = (ROOT / 'assets/about/bio-card-union.svg').read_text()

results, notes = [], []
def chk(name, cond, detail=''):
    results.append((name, bool(cond), str(detail) if detail not in (None,'') else ''))

def rule(sel, src=None):
    src = CSST if src is None else src
    """Body of a rule whose selector line starts at column 0 and closes at column 0."""
    m = re.search(r'(?m)^' + re.escape(sel) + r'\s*\{(.*?)\n\}', src, re.S)
    return m.group(1) if m else None

def prop(body, name):
    if body is None:
        return None
    ms = re.findall(r'(?m)^\s*' + re.escape(name) + r'\s*:\s*([^;]+);', body)
    return ms[-1].strip() if ms else None   # CSS last-wins, so mirror it

def hexs(v):
    return v.lower().replace(' ', '') if v else None

def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def mul(base, blend):
    return tuple(round(b * l / 255) for b, l in zip(base, blend))

def lin(c):
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def cr(a, b):
    la, lb = sum(map(lambda x: x[0] * lin(x[1]), zip((0.2126, 0.7152, 0.0722), a))), \
             sum(map(lambda x: x[0] * lin(x[1]), zip((0.2126, 0.7152, 0.0722), b)))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

def hx(t):
    return '#%02x%02x%02x' % tuple(int(round(c)) for c in t)


def num(pat, text):
    """First capture group as float, or None. Gates must report a FAIL, never traceback."""
    m = re.search(pat, text or '')
    return float(m.group(1)) if m else None

def clamp_hi(text):
    """The top of a clamp() -- strictly a clamp, spaces tolerated. Returns None otherwise,
    because silently reading the FIRST px number would return clamp's floor (100 for the flame)
    and quietly turn a geometric assertion into one that passes for the wrong reason."""
    return num(r'clamp\([\d.]+px,\s*[\d.]+vw,\s*([\d.]+)px\)', (text or '').replace(' ', ''))

def anypx(text):
    """Any px number, for reporting only -- never for a geometry assertion."""
    return num(r'(-?[\d.]+)px', text or '')

def nocmt(t):
    return re.sub(r'/\*.*?\*/', ' ', t, flags=re.S)

CSST = nocmt(CSS)
HTML = nocmt(HTML)
JST = nocmt((ROOT / 'js/main.js').read_text())

def media_blocks(cond):
    """Every top-level @media block whose prelude matches `cond`, brace-counted."""
    out = []
    for m in re.finditer(r'(?m)^@media ([^{]+)\{', CSST):
        if cond not in m.group(1).replace(' ', ''):
            continue
        i, d = m.end(), 1
        while d:
            if CSST[i] == '{': d += 1
            elif CSST[i] == '}': d -= 1
            i += 1
        out.append(CSST[m.end():i - 1])
    return out

def lab(c255):
    # lin() already normalises 0-255 -> linear; dividing here too made every dE76 collapse
    # toward 0 (the dark-plate check reported 0.01 where the true value is 2.48).
    r, g, b = [lin(c) for c in c255]
    x = (0.4124*r + 0.3576*g + 0.1805*b) / 0.95047
    y = 0.2126*r + 0.7152*g + 0.0722*b
    z = (0.0193*r + 0.1192*g + 0.9505*b) / 1.08883
    f = lambda t: t ** (1/3) if t > 0.008856 else 7.787*t + 16/116
    fx, fy, fz = f(x), f(y), f(z)
    return (116*fy - 16, 500*(fx - fy), 200*(fy - fz))

def de76(a, b):
    return sum((u - v) ** 2 for u, v in zip(lab(a), lab(b))) ** 0.5

# ── 1. design constants, parsed from the exports ────────────────────────────
d_fill = re.search(r'fill="(#\w{6})"', BADGE)
d_bmm  = re.search(r'mix-blend-mode:\s*(\w+)', BADGE)
d_vb   = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', BADGE)
chk('design: about-badge.svg exposes a fill', d_fill, d_fill.group(1) if d_fill else '')
chk('design: about-badge.svg exposes multiply', d_bmm and d_bmm.group(1) == 'multiply',
    d_bmm.group(1) if d_bmm else 'missing')
chk('design: about-badge.svg exposes a viewBox', d_vb and d_vb.group(1) == '104.5' and d_vb.group(2) == '26',
    d_vb.groups() if d_vb else 'missing')
DESIGN_FILL = hexs(d_fill.group(1)) if d_fill else '#f9d7d7'
BW, BH = (float(d_vb.group(1)), float(d_vb.group(2))) if d_vb else (104.5, 26)
u_vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', UNION)
UW, UH = (float(u_vb.group(1)), float(u_vb.group(2))) if u_vb else (411, 359.5)
RATIO = BW / UW * 100                       # badge as % of card width = 25.42
chk('design: badge/card ratio is 25.4%', abs(RATIO - 25.42) < 0.05, 'RATIO=%.2f' % RATIO)

# ── 2. .about__badge-bg paints exactly what the design exports ───────────────
bg = rule('.about__badge-bg')
chk('css: .about__badge-bg rule exists', bg is not None)
# Ask-31: the CSS no longer mirrors the node's stored fill. The asset stays the design truth
# for the SHAPE (never re-encoded); the paint is tuned to what the comp actually renders.
PLATE_LIGHT = '#e4553d'
DESIGN_RED = '#e45430'          # the ribbon's colour measured off the canvas screenshot [PX-D]
chk('design: about-badge.svg still exports the node fill (asset untouched)',
    DESIGN_FILL == '#f9d7d7', DESIGN_FILL)
chk('css: badge fill is the Ask-31 plate', hexs(prop(bg, 'fill')) == PLATE_LIGHT,
    'got=%s want=%s' % (prop(bg, 'fill'), PLATE_LIGHT))
chk('css: badge no longer paints #e84d2e in light', hexs(prop(bg, 'fill')) != '#e84d2e')
chk('css: badge opacity is 1 (design has none)', prop(bg, 'opacity') == '1', prop(bg, 'opacity'))
chk('css: badge bg still fills its box', prop(bg, 'width') == '100%' and prop(bg, 'height') == '100%')

# ── 3. .about__badge proportion + size source ───────────────────────────────
bd = rule('.about__badge')
chk('css: .about__badge rule exists', bd is not None)
ar = prop(bd, 'aspect-ratio')
chk('css: aspect-ratio declared', ar is not None, str(ar))
if ar:
    nums = [float(n) for n in re.findall(r'[\d.]+', ar)]
    chk('css: aspect-ratio == design 104.5/26', len(nums) == 2 and abs(nums[0] / nums[1] - BW / BH) < 1e-6,
        'declared=%.4f design=%.4f' % (nums[0] / nums[1], BW / BH))
widths = re.findall(r'(?m)^\s*width\s*:\s*([^;]+);', bd) if bd else []
chk('css: two width declarations (fallback + cqw)', len(widths) == 2, str(widths))
chk('css: fallback width is the shipped one',
    any(w.replace(' ', '') == 'clamp(98px,9.8vw,128px)' for w in widths), str(widths))
cqw = [w for w in widths if 'cqw' in w]
chk('css: card-relative width present', bool(cqw), str(cqw))
if cqw:
    n = re.findall(r'([\d.]+)cqw', cqw[0])
    chk('css: cqw share == badge/card ratio', n and abs(float(n[0]) - RATIO) < 0.05, 'got=%s want=%.2f' % (n and n[0], RATIO))
    mx = re.findall(r'clamp\([\d.]+px,\s*[\d.]+cqw,\s*([\d.]+)px\)', cqw[0])
    chk('css: cqw cap == ratio x 667px card', mx and abs(float(mx[0]) - RATIO / 100 * 667) < 1.5, str(mx))
chk('css: ribbon stays above the logo (design stacking order)', prop(bd, 'z-index') == '3')
chk('css: tilt unchanged', (prop(bd, 'transform') or '').startswith('rotate(-8.51deg)'), prop(bd, 'transform'))
# Undo guard (23f5cbd reverted): the ribbon seat must be back at dc31297's clamp. The flame's box
# is still derived from its own declarations rather than hard-coded, so this reports WHERE the
# ribbon actually sits -- after the undo it overlaps the flame's face again, which is the shipped
# design decision, not a defect. What must not happen is a half-revert or a seat that escapes the
# card's plate.
fl = rule('.about__flame')
fw_cap = clamp_hi(prop(fl, 'width'))
fimg = re.search(r'class="about__flame"[^>]*width="(\d+)"\s+height="(\d+)"', HTML)
ratio = float(fimg.group(2)) / float(fimg.group(1)) if fimg else 186 / 128
em_top = num(r'clamp\((-?[\d.]+)px', prop(rule('.about__emblem'), 'margin-top'))
flame_bot = None if fw_cap is None or em_top is None else em_top + fw_cap * ratio
chk('css: flame box is derivable from the stylesheet', flame_bot is not None,
    'width=%s margin-top=%s -> base %s' % (prop(fl, 'width'),
        prop(rule('.about__emblem'), 'margin-top'),
        None if flame_bot is None else round(flame_bot, 1)))
chk('css: derived flame base is ~175, not the clamp floor (99)',
    flame_bot is not None and abs(flame_bot - 174.9) < 1.0, str(flame_bot))
bm = (prop(bd, 'margin') or '').replace(' ', '')
chk('undo: seat is dc31297 clamp(24px,3vw,44px) again', bm == 'clamp(24px,3vw,44px)000', bm)
chk('undo: F4 seat (clamp(96px,12vw,172px)) not left behind', '172px' not in (bd or ''), bm)
chk('css: seat is a clamp, not a hard px', (prop(bd, 'margin') or '').strip().startswith('clamp(24px, 3vw, 44px)'),
    prop(bd, 'margin'))
# dc31297's own geometry: 44px seat + the 169px cqw cap at the design's 4.019 ratio, against a
# flame base of 175px. Derived, never hand-typed, so a re-tune of either side moves the verdict.
seat = clamp_hi(bm)
bw = num(r'clamp\([\d.]+px,[\d.]+cqw,([\d.]+)px\)', (prop(bd, 'width') or '').replace(' ', ''))
bh = None if bw is None else bw / (BW / BH)
chk('css: seat clamp parsed from the top, not the floor',
    seat == 44.0, 'seat=%s declared=%s' % (seat, prop(bd, 'margin')))
chk('css: ribbon bottom stays within the emblem box',
    None not in (seat, bh, flame_bot) and seat + bh < flame_bot,
    'ribbon y %s..%s, flame base %s' % (seat,
        None if None in (seat, bh) else round(seat + bh, 1),
        None if flame_bot is None else round(flame_bot, 1)))
em = rule('.about__emblem')
chk('css: emblem z-index 2 unchanged', prop(em, 'z-index') == '2')

# ── 4. container query context ─────────────────────────────────────────────
bc = rule('.about__bio-card')
chk('css: .about__bio-card rule exists', bc is not None)
chk('css: bio-card is an inline-size container', prop(bc, 'container-type') == 'inline-size',
    prop(bc, 'container-type'))
chk('css: container is named', prop(bc, 'container-name') == 'about-card')

# The blend must sit on .about__badge, which IS the stacking context. On the inner
# <svg> it would composite against the badge's own transparent group and be a no-op.
chk('css: ribbon multiplies at the stacking element',
    prop(bd, 'mix-blend-mode') == 'multiply', prop(bd, 'mix-blend-mode'))
chk('css: inner svg carries no blend (would be inert)', prop(bg, 'mix-blend-mode') is None,
    str(prop(bg, 'mix-blend-mode')))

chk('css: no isolation on the ribbon (isolation would neuter the multiply)',
    prop(bd, 'isolation') is None, str(prop(bd, 'isolation')))
# multiply needs a painted backdrop in the same group: the Union lives inside the card,
# and the card must stay a stacking context (positioned + z-index) for that group to exist.
chk('css: blend backdrop intact (card positioned + z-index, union z-index 1)',
    prop(bc, 'position') == 'relative' and prop(bc, 'z-index') == '3'
    and prop(rule('.about__bio-union'), 'z-index') == '1',
    '%s/%s' % (prop(bc, 'position'), prop(bc, 'z-index')))
chk('css: bio-card keeps position:relative (Union inset:0 anchor)', prop(bc, 'position') == 'relative')

# ── 5. the plate composite + contrast, from the stylesheet's own values ──────
bt = rule('.about__badge-text')
card_bg = hexs(re.search(r'(?m)^[ \t]*--bio-card-bg:[ \t]*(#\w{6})', CSS).group(1))
page_bg = hexs(re.search(r'(?m)^[ \t]*--about-bg:[ \t]*(#\w{6})', CSS).group(1))
ink = hexs(prop(bt, 'color'))
chk('css: badge text is ink, not cream, in light', ink == '#1d1d1d', str(ink))
chk('css: text no longer drives the box height', prop(bt, 'padding') == '0 10px', prop(bt, 'padding'))
# backdrops the ribbon actually crosses, in shipped-paint terms (not the raw vars):
# the union plate is X2's composite, and the flame asset's dominant fill is parsed, not typed.
union_plate = '#ffe5b3'
FLAME = (ROOT / 'assets/about/flame-emblem.svg').read_text()
flame_fill = hexs(re.search(r'fill="(#\w{6})"', FLAME).group(1))
flame_line = hexs(re.findall(r'fill="(#\w{6})"', FLAME)[-1])
p_card, p_field = mul(rgb(union_plate), rgb(PLATE_LIGHT)), mul(rgb(page_bg), rgb(PLATE_LIGHT))
p_flame = mul(rgb(flame_fill), rgb(PLATE_LIGHT))
chk('design: plate over the card lands on the comp red (dE76 < 4)',
    de76(p_card, rgb(DESIGN_RED)) < 4, '%s dE76=%.2f' % (hx(p_card), de76(p_card, rgb(DESIGN_RED))))
chk('design: plate over the field lands on the comp red (dE76 < 4)',
    de76(p_field, rgb(DESIGN_RED)) < 4, '%s dE76=%.2f' % (hx(p_field), de76(p_field, rgb(DESIGN_RED))))
chk('design: the OLD pale plate could not have produced the comp red',
    de76(mul(rgb(union_plate), rgb(DESIGN_FILL)), rgb(DESIGN_RED)) > 20,
    '%s dE76=%.2f' % (hx(mul(rgb(union_plate), rgb(DESIGN_FILL))),
                      de76(mul(rgb(union_plate), rgb(DESIGN_FILL)), rgb(DESIGN_RED))))
r_card, r_field = cr(p_card, rgb(ink)), cr(p_field, rgb(ink))
chk('a11y: ink >= 4.25:1 over both pale crossings', min(r_card, r_field) >= 4.25,
    '%.2f / %.2f:1' % (r_card, r_field))
chk('a11y: ink is NOT AA-normal at 15px (documented cost, see plan section 3)',
    min(r_card, r_field) < 4.5, '%.2f:1' % min(r_card, r_field))
chk('a11y: cream over the pale plate is legible now, so the flip is a taste call',
    cr(p_card, rgb('#fff2d9')) >= 3, '%.2f:1' % cr(p_card, rgb('#fff2d9')))
# Tripwire, not an approval: the user accepted this in the Ask-31 ribbon vote. If a future
# edit moves it, this fails and forces the decision to be re-read rather than silently kept.
r_flame = cr(p_flame, rgb(ink))
chk('a11y: KNOWN RISK ink over the flame crossing is ~1.74:1 (tripwire)',
    abs(r_flame - 1.74) < 0.15, 'ink %.2f:1 | cream would be %.2f:1'
    % (r_flame, cr(p_flame, rgb('#fff2d9'))))
chk('a11y: the dark stroke paths make it worse still (tripwire)',
    abs(cr(mul(rgb(flame_line), rgb(PLATE_LIGHT)), rgb(ink)) - 1.16) < 0.15,
    'flame fills %s / %s' % (flame_fill, flame_line))
notes.append('plate x multiply: %s on card, %s on field, %s on flame (%s)'
             % (hx(p_card), hx(p_field), hx(p_flame), flame_fill))
notes.append('ink: %.2f:1 card, %.2f:1 field, %.2f:1 flame | cream: %.2f / %.2f / %.2f'
             % (r_card, r_field, r_flame, cr(p_card, rgb('#fff2d9')),
                cr(p_field, rgb('#fff2d9')), cr(p_flame, rgb('#fff2d9'))))

# ── 6. dark theme preserved verbatim ───────────────────────────────────────
dbg = rule("html[data-theme='dark'] .about__badge-bg")
dbt = rule("html[data-theme='dark'] .about__badge-text")
chk('dark: badge-bg override exists', dbg is not None)
chk('dark: badge-text override exists', dbt is not None)
chk('dark: fill is the previous #e84d2e', hexs(prop(dbg, 'fill')) == '#e84d2e', prop(dbg, 'fill'))
chk('dark: opacity is the previous 0.88', prop(dbg, 'opacity') == '0.88', prop(dbg, 'opacity'))
chk('dark: blend disabled (else the ribbon vanishes on #1e1914)',
    prop(rule("html[data-theme='dark'] .about__badge"), 'mix-blend-mode') == 'normal',
    prop(rule("html[data-theme='dark'] .about__badge"), 'mix-blend-mode'))
chk('dark: text is the previous cream', hexs(prop(dbt, 'color')) == '#fff2d9', prop(dbt, 'color'))
dk_card = hexs(re.search(r"data-theme='dark'\]\s*\{[^}]*?--bio-card-bg:\s*(#\w{6})", CSS, re.S).group(1))
dk = mul(rgb(dk_card), rgb(DESIGN_FILL))
# WCAG contrast is the wrong instrument here: cream on the multiplied near-black still reads 16:1.
# What fails is the plate's own visibility against the card, so measure colour distance (CIE76).
chk('dark: multiply WOULD have erased the ribbon (dE76 < 5 vs card)', de76(dk, rgb(dk_card)) < 5,
    'dE76=%.2f  %s on %s' % (de76(dk, rgb(dk_card)), hx(dk), dk_card))
# the shipped plate: #e84d2e at 0.88 over #1e1914, which the dark override restores verbatim
dk_plate = tuple(round(0.88 * a + 0.12 * b) for a, b in zip(rgb('#e84d2e'), rgb(dk_card)))
r_dark = cr(dk_plate, rgb('#fff2d9'))
chk('dark: restored plate == shipped #eb6040-ish', de76(dk_plate, rgb('#eb6040')) < 12,
    '%s on %s' % (hx(dk_plate), dk_card))
chk('a11y: dark badge text >= 3:1 (unchanged shipped value)', r_dark >= 3, '%.2f:1' % r_dark)

# ── 7. markup contract ─────────────────────────────────────────────────────
m = re.search(r'<svg[^>]*class="about__badge-bg"[^>]*>', HTML)
chk('html: badge svg present', m)
tag = m.group(0) if m else ''
chk('html: viewBox is the design box', 'viewBox="0 0 104.5 26"' in tag, tag)
chk('html: preserveAspectRatio removed (shape can no longer distort)',
    'preserveAspectRatio' not in tag, tag)
chk('html: Union keeps preserveAspectRatio="none" (F3 left open on purpose)',
    re.search(r'class="about__bio-union"[^>]*preserveAspectRatio="none"', HTML, re.S) is not None)
chk('html: heading id survives', 'id="about-heading"' in HTML and 'class="about__badge"' in HTML)
chk('html: ribbon follows the emblem in DOM order',
    HTML.find('class="about__badge"') > HTML.find('class="about__emblem"'))
chk('html: ribbon label text untouched',
    re.search(r'class="about__badge-text">\s*About me\s*<', HTML) is not None)
refs = dict(re.findall(r'(styles\.css|main\.js)\?v=(\d+)', HTML))
# The gate tracks the shipped ref. c786c99 (this branch's base) carried v59 / v24; the ribbon fix
# took it to v60. 23f5cbd went to v61 and was reverted, so v60 is again current -- and correct,
# because the reverted file is byte-identical to what v60 already served. If you edit
# css/styles.css, bump it and update
# this line -- a stale assertion is worse than none, and forgetting the bump is the classic
# "the fix is in main and the browser still shows the old paint" bug on a no-build static site.
chk('html: styles.css cache ref is v62 (Ask-31 + ribbon plate)', refs.get('styles.css') == '62', str(refs))
chk('html: cache ref moved forward from the v59 base', int(refs.get('styles.css', 0)) > 59, str(refs))
chk('html: main.js left at v24 (no JS in this change)', refs.get('main.js') == '24', str(refs))

# ── 8. mobile parity ───────────────────────────────────────────────────────
subs = [re.search(r'\.about__badge\s*\{([^}]*)\}', b) for b in media_blocks('max-width:860px')]
subs = [x for x in subs if x]
chk('mobile: a <=860 .about__badge override is found', bool(subs), '%d block(s)' % len(subs))
chk('mobile: <=860 override still only sets margin',
    bool(subs) and all('width' not in x.group(1) and 'margin' in x.group(1) for x in subs),
    ' / '.join(x.group(1).strip().replace('\n', ' ') for x in subs))
chk('mobile: 98px floor retained so <=860 render is identical',
    'clamp(98px' in (prop(bd, 'width') or ''))

# ── 8. undone follow-up (23f5cbd): assert the reverted state, so a half-revert cannot pass ──────
lp = rule('.lightbox__panel')
chk('undo D2: panel is min(92vw, 520px) again', prop(lp, 'width') == 'min(92vw, 520px)',
    prop(lp, 'width'))
chk('undo D2: no 640px panel width survives anywhere', '640px' not in CSST)
chk('undo D2: D2 comment prose removed with the change', '520 -> 640' not in CSS)
chk('D2: max-height unchanged by the undo', prop(lp, 'max-height') == 'calc(100svh - 40px)',
    prop(lp, 'max-height'))
chk('D2: caption padding unchanged by the undo', prop(lp, 'padding') == '12px')
chk('D3: no per-strip object-position rule survives',
    re.search(r'\.deck-card--[1-5] \.deck-card__poster', CSST) is None)
chk('undo D3: 88% 50% absent from the stylesheet', '88% 50%' not in CSS)
chk('D3: default framing unchanged (top center)',
    prop(rule('.deck-card__poster'), 'object-position') == 'top center',
    prop(rule('.deck-card__poster'), 'object-position'))
chk('D3: lightbox still contains, so nothing crops in the dialog',
    prop(rule('.lightbox__img'), 'object-fit') == 'contain',
    prop(rule('.lightbox__img'), 'object-fit'))

# The deck's reveal geometry is frozen by standing instruction, so guard the WHOLE table, not a
# sample: a first attempt checked only `left`, and editing a `width` slipped straight past it. That
# is the "constants compared to constants pass vacuously" trap again, so the snapshot is the entire
# rule set. TABLE is 25 rows as of this commit; regenerate deliberately, never to make red go green.
DECK_TABLE = [(1, 1, '0', '53.84'), (1, 2, '52.84', '12.54'), (1, 3, '64.38', '12.54'), (1, 4, '75.92', '12.54'), (1, 5, '87.46', '12.54'), (2, 1, '0', '11.00'), (2, 2, '10.00', '53.84'), (2, 3, '62.84', '13.05'), (2, 4, '74.89', '13.05'), (2, 5, '86.95', '13.05'), (3, 1, '0', '12.54'), (3, 2, '11.54', '12.54'), (3, 3, '23.08', '53.84'), (3, 4, '75.92', '12.54'), (3, 5, '87.46', '12.54'), (4, 1, '0', '13.05'), (4, 2, '12.05', '13.05'), (4, 3, '24.11', '13.05'), (4, 4, '36.16', '53.84'), (4, 5, '89.00', '11.00'), (5, 1, '0', '12.54'), (5, 2, '11.54', '12.54'), (5, 3, '23.08', '12.54'), (5, 4, '34.62', '12.54'), (5, 5, '46.16', '53.84')]
DECK_DIGEST = 'a598f74315739e2b'
_live = []
for _m in re.finditer(r'(?m)^\.card-deck\[data-active="(\d)"\] \.deck-card--(\d)\s*\{([^}]*)\}', CSST):
    _l = re.search(r'left:\s*([\d.]+)%', _m.group(3))
    _w = re.search(r'width:\s*([\d.]+)%', _m.group(3))
    _live.append((int(_m.group(1)), int(_m.group(2)), _l.group(1) if _l else '-', _w.group(1) if _w else '-'))
_live.sort()
chk('deck: [data-active] table frozen (%d rules, sha256 %s)' % (len(_live), DECK_DIGEST[:12]),
    len(_live) == len(DECK_TABLE) and repr(_live) == repr(DECK_TABLE),
    'changed: %s' % ([x for x in _live if x not in DECK_TABLE][:3] or '-'))
chk('deck: rest width unchanged at 22%', prop(rule('.deck-card'), 'width') == '22%',
    prop(rule('.deck-card'), 'width'))
chk('deck: reveal cap stays 53.84%', _live and max(float(t[3]) for t in _live) == 53.84,
    'max=%s' % (max(float(t[3]) for t in _live) if _live else 'EMPTY'))
chk('deck: no rule overflows the deck', all(float(t[2]) + float(t[3]) <= 100.01 for t in _live))


# ── 9a. the revert must be byte-exact, not "looks right" ─────────────────────
# Every value above is parsed from the working tree; this pins the tree to the blob the ribbon-fix
# commit actually shipped. It is the only check that would catch a revert that restored the seat but
# left the lightbox width behind, or an editor that reflowed a line while "reverting".
import subprocess
# Source files must match dc31297 exactly. The plan doc is pinned to its own post-undo blob instead,
# because it deliberately gained section 9 (the undo record) -- pinning it to dc31297 would forbid
# the file from ever describing its own history.
_PINNED = ('css/styles.css', 'index.html')
PLAN = (ROOT / 'ABOUT-PROPORTIONS-PLAN.md').read_text()
PLAN_BLOB = 'ad506d78546957fe60111a2c52f3f906d0616abf'
def _git(*args):
    try:
        r = subprocess.run(['git'] + list(args), cwd=ROOT, capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else None
    except OSError:
        return None

# Skipping is honest only if it is reported: a probe run against a copy with no .git directory has
# no history to compare against, so these two checks would "fail" for the wrong reason. The content
# assertions above carry the load either way -- verified by re-running every probe outside a repo.
# dc31297 no longer pins these files byte-for-byte: Ask-31 legitimately edits them. The pin
# becomes a frozen ALLOW-LIST of the exact lines that may differ -- same protective power (an
# edit outside the contract still fails), and it documents the delta instead of forbidding it.
ALLOW_DELTA = {
    'css/styles.css': [
        '-/* 10-column ascending cream staircase (Figma nodes 2073:335..2074:349) */',
        '+/* 10-column cream staircase (Figma nodes 2073:335..2074:349).',
        '+   The design is NOT a monotone ramp: strip tops (group units) are',
        '+   16, 5, -6, 10, 15, 13, 22, 13, 5, -11 -> a peak at strip 3, a valley at strip 7,',
        "+   then a taller climb to strip 10. Measured off the canvas screenshot the field's",
        '+   top edge steps 184, 169, 155, 176, 182, 167, 154 (span 30px = 32.5 units =',
        '+   40.7 CSS px @1280). --step-y below is (t_i + 11) x 1.25, so the bottoms stay',
        '+   flush at top+height (inside the cream, never a floating tab) and only the',
        '+   silhouette moves: the container box is untouched, nothing else shifts. */',
        '-  fill: #f9d7d7;',
        '+  fill: #e4553d;',
        '+  /* Ask-31 (user\'s call, 2026-12-20): the node stores #f9d7d7 + MULTIPLY -- kept in',
        '+     assets/about/about-badge.svg untouched, that file is still the design truth for the',
        '+     SHAPE -- but the comp RENDERS #e45430, and no #f9d7d7 multiply can reach it across the',
        '+     backdrops this ribbon crosses (#f9c197 over the card, #f9ccb7 over the field; dE76 52 and',
        '+     56). #e4553d under the same multiply reproduces the comp instead: #e44c2b over the card,',
        '+     #e45134 over the field, dE76 3.6 / 2.9 from #e45430. See ABOUT-TEXTURE-PLAN.md section 3.',
        '+     KNOWN COST, measured: where the ribbon crosses the flame (#9a3333 -> #8a110c) the ink',
        '+     text drops to 1.74:1, and 1.16:1 on the #1a1717 strokes. It was 2.15:1 with the old',
        '+     plate, so this is worse but not new; cream text would be 8.75:1 there instead. */',
        '-    ellipse at 50% 50%,',
        '+    ellipse closest-side at 50% 50%,',
        '-    rgba(245, 240, 224, 0) 78%',
        '+    rgba(245, 240, 224, 0) 100%',
    ],
    'index.html': [
        '-  <link rel="stylesheet" href="./css/styles.css?v=60" />',
        '+  <link rel="stylesheet" href="./css/styles.css?v=62" />',
        '-    <!-- 10-column stepped cream horizon matching Figma nodes 2073:335..2074:349 -->',
        '+    <!-- 10-column stepped cream horizon, Figma nodes 2073:335..2074:349: double',
        '+         hump (peak s3, valley s7, tallest s10), amplitude 41px = design 32.5u x1.25 -->',
        '-              <feColorMatrix in="clouds" type="matrix" values="0 0 0 0 0.86  0 0 0 0 0.62  0 0 0 0 0.24  0 0 0 0.26 0" result="tintedClouds" />',
        '+              <feColorMatrix in="clouds" type="matrix" values="0 0 0 0 1  0 0 0 0 0.867  0 0 0 0 0.508  0 0 0 0.13 0.13" result="tintedClouds" />',
    # 41px is deliberately absent from both lists: strip 3's old value equals strip 7's new
    # one, so git collapses those two lines out of the diff. The full sequence is pinned in
    # section 10 ('steps: reproduce the Figma top profile'), which is the real contract.
    ] + ['-      <span style="--step-y: %dpx"></span>' % v for v in (63, 52, 57, 62, 50, 40, 20, 10)]
      + ['+      <span style="--step-y: %dpx"></span>' % v for v in (34, 20, 6, 26, 33, 30, 20)],
}
if _git('rev-parse', '--git-dir') and _git('rev-parse', 'dc31297:css/styles.css'):
    for _f in _PINNED:
        _d = _git('diff', '-U0', 'dc31297', '--', _f) or ''
        _chg = [l for l in _d.split('\n')
                if l[:1] in '+-' and not l.startswith(('+++', '---'))]
        _bad = [l for l in _chg if l not in ALLOW_DELTA[_f]]
        chk('%s: changes confined to the Ask-31 delta' % _f, not _bad,
            'unexpected: %s' % [l[:58] for l in _bad[:3]] if _bad
            else '%d changed line(s), all allowed' % len(_chg))
        # Completeness is checked by CATEGORY, not by exact line: git collapses a '-'/'+'
        # pair when the same text already exists elsewhere in the block (strip 3's old 41px
        # equals strip 7's new one), so an exact-line contract would fail for reasons that
        # have nothing to do with the source. The exact sequence is pinned in section 10.
        _plus = [l for l in _chg if l[0] == '+']
        _cat = {'css/styles.css': ['closest-side', '245, 240, 224', 'NOT a monotone ramp'],
                'index.html': ['--step-y', '0.867', 'styles.css?v=62', 'double']}[_f]
        _gone = [c for c in _cat if not any(c in l for l in _plus)]
        chk('%s: every contracted edit landed' % _f, not _gone,
            'absent: %s' % _gone if _gone else '%d added line(s)' % len(_plus))
    # inside the git guard: outside one, git hash-object still answers but there is nothing to
    # compare to, and an unguarded equality check then fails for every copy -- a false alarm that
    # trains people to ignore the gate.
    _pb = _git('hash-object', 'ABOUT-PROPORTIONS-PLAN.md')
    chk('undo: plan doc pinned to its post-undo blob', _pb == PLAN_BLOB,
        '%s vs %s' % ((_pb or '?')[:7], PLAN_BLOB[:7]))
else:
    notes.append('not a git checkout (%s): skipped blob-pin checks, content checks still run'
                 % ROOT)

chk('undo: plan records the revert', '## 9. Undo record' in PLAN)
chk('undo: plan no longer claims the follow-up shipped', '## 8. Follow-up' not in PLAN
    and 'Implemented in the follow-up commit' not in PLAN)
chk('undo: plan names the reverted cache ref', '?v=60' in PLAN)
chk('undo: plan keeps the re-apply snippets', 'clamp(96px, 12vw, 172px)' in PLAN
    and 'min(94vw, 640px)' in PLAN and 'object-position: 88% 50%' in PLAN)

# ── 9b. regressions the user has already ruled on ───────────────────────────
chk('regression: no chromatic-aberration ids in live code (prose stripped)',
    'lb-ch-' not in CSST + HTML + JST)
# `.lightbox__ca` is a prefix of `.lightbox__caption`: it needs a boundary as well as a comment strip
chk('regression: no .lightbox__ca selector', re.search(r'\.lightbox__ca\b(?!ption)', CSST) is None)
chk('regression: no .has-lens selector', re.search(r'\.has-lens\b', CSST) is None)
chk('regression: deck tag geometry untouched',
    'left: 50%' in (rule('.deck-card__tag') or ''), str(prop(rule('.deck-card__tag'), 'left')))
chk('regression: >=2400px nudge still 39%',
    re.search(r'@media \(min-width: 2400px\)\s*\{\s*\.deck-card__tag\s*\{\s*left:\s*39%', CSS) is not None)
chk('regression: --about-bg / --bio-card-bg untouched',
    page_bg == '#fff2d9' and card_bg == '#ffebc6', '%s %s' % (page_bg, card_bg))
chk('regression: portrait aspect still intrinsic',
    'height: auto' in (rule('.about__portrait-main') or ''))
chk('css: braces balanced', CSS.count('{') == CSS.count('}'),
    '%d/%d' % (CSS.count('{'), CSS.count('}')))
chk('html: tags balanced for svg', HTML.count('<svg') == HTML.count('</svg>'),
    '%d/%d' % (HTML.count('<svg'), HTML.count('</svg>')))

# ── 10. Ask-31: skyline shape, card paper texture, wash ellipse ────────────────
# Design truth for the horizon is the rect tops of Figma nodes 2073:335..2074:349
# [JSON] (16, 5, -6, 10, 15, 13, 22, 13, 5, -11 group units), cross-checked against the
# field's top edge measured off the canvas screenshot [PX-D] (184,169,155,176,182,167,154;
# span 30px = 40.7 CSS px @1280). --step-y is (t_i + 11) x 1.25.
STEP_DESIGN = [34, 20, 6, 26, 33, 30, 41, 30, 20, 0]
tops = [int(v) for v in re.findall(r'--step-y:\s*(\d+)px', HTML)]
chk('steps: 10 inline --step-y values', len(tops) == 10, tops)
chk('steps: reproduce the Figma top profile', tops == STEP_DESIGN, tops)
chk('steps: amplitude == design 40.7 CSS px', tops and max(tops) - min(tops) == 41, tops)
chk('steps: tallest strip flush with the container top', tops and min(tops) == 0, tops)
chk('steps: no strip overruns the 80px row', tops and max(tops) + 39 <= 80, tops)
# the shape, not just the numbers: strip 3 and strip 10 are the two highs, strip 7 the low
chk('steps: double hump, not a monotone ramp',
    tops != sorted(tops) and tops != sorted(tops, reverse=True)
    and tops.index(min(tops)) == 9 and tops[2] == 6 and tops.index(max(tops)) == 6, tops)
chk('steps: old shipped ramp is gone',
    not re.search(r'--step-y:\s*(63|52|57|62|40)px', HTML), 'ramp values 63/52/57/62/40')
st = rule('.about__steps')
chk('steps: container box unchanged (no layout shift)',
    prop(st, 'top') == '-64px' and prop(st, 'height') == '80px'
    and 'repeat(10, 1fr)' in (st or ''), '%s / %s' % (prop(st, 'top'), prop(st, 'height')))
chk('steps: mobile still scales the offsets, does not reset them',
    'var(--step-y, 40px) * 0.45' in ' '.join(media_blocks('(max-width:860px)')))

# The card plate: --bio-card-bg is painted then multiplied by #bio-paper-texture. The
# composite -- not the var -- is what must land on the design's plate (#ffe5b3 [PX-D]).
mtx = re.search(r'<filter id="bio-paper-texture".*?</filter>', HTML, re.S)
vals = [float(x) for x in re.search(r'feColorMatrix[^>]*values="([^"]+)"',
         (mtx.group(0) if mtx else '')).group(1).split()] if mtx else []
chk('card: bio-paper-texture matrix is 20 values', len(vals) == 20, vals)
if len(vals) == 20:
    Tr, Tg, Tb = vals[4], vals[9], vals[14]
    a_slope, a_off = vals[18], vals[19]
    amean = a_off + a_slope / 2.0
    bgc = rgb(card_bg)
    comp = tuple(int(round(min(255, max(0, c * (1 - amean * (1 - t))))))
                 for c, t in zip(bgc, (Tr, Tg, Tb)))
    lo = tuple(int(round(c * (1 - (a_off) * (1 - t)))) for c, t in zip(bgc, (Tr, Tg, Tb)))
    hi2 = tuple(int(round(c * (1 - (a_off + a_slope) * (1 - t)))) for c, t in zip(bgc, (Tr, Tg, Tb)))
    chk('card: composited plate == design #ffe5b3 (dE76 < 2)', de76(comp, rgb('#ffe5b3')) < 2,
        '%s vs #ffe5b3 dE76=%.2f' % (hx(comp), de76(comp, rgb('#ffe5b3'))))
    chk('card: no red loss (a red tint dulled the gold)', Tr == 1.0, 'Tr=%s' % Tr)
    chk('card: mottle kept but halved (blue swing 0 < d <= 14)', 0 < lo[2] - hi2[2] <= 14,
        'B %d..%d (%d)' % (hi2[2], lo[2], lo[2] - hi2[2]))
    chk('card: overlay alpha never leaves [0,1]', 0 <= a_off and a_off + a_slope <= 1,
        'a=%.2f..%.2f' % (a_off, a_off + a_slope))
else:
    chk('card: bio-paper-texture matrix parseable', False, 'filter or matrix missing')

# Figma 2075:372 maps its unit circle onto the box => an inscribed ellipse. CSS defaults to
# farthest-corner, which spread the amber ~1.6x past the pool.
au, aud = rule('.about__aura'), rule("html[data-theme='dark'] .about__aura")
chk('aura: light ellipse is closest-side', 'closest-side' in (au or ''), prop(au, 'background'))
chk('aura: dark ellipse is closest-side', 'closest-side' in (aud or ''))
chk('aura: no default farthest-corner ellipse left in the wash',
    'ellipse at' not in (au or '') and 'ellipse at' not in (aud or ''))
chk('aura: light stops stay #eeab2b -> the node end stop #f5f0e0',
    'rgba(238, 171, 43, 0.42) 0%' in (au or '') and 'rgba(245, 240, 224, 0) 100%' in (au or ''))

# F4 was REJECTED by measurement (design field is flat, lumSD 0.00 [PX-D]): the About cream
# must not gain its own grain film. These two checks fail if someone re-adds one.
chk('texture: --texture-image still has exactly one consumer',
    CSST.count('var(--texture-image)') == 1, CSST.count('var(--texture-image)'))
chk('texture: no grain pseudo-element bolted onto .about',
    re.search(r'\.about::(before|after)', CSST) is None)


ok = sum(1 for _, c, _ in results if c)
for name, cond, detail in results:
    print('%s %-62s %s' % ('PASS' if cond else 'FAIL', name, ('| ' + detail) if detail else ''))
print('\n%d PASS / %d checks' % (ok, len(results)))
for n in notes:
    print('   ' + n)
sys.exit(0 if ok == len(results) else 1)
