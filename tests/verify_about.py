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

# ── 1b. Ask-32 proportion table, card-relative (Figma 2042:8, About group 2075:373) ──
# Coordinates are the nodes' own; percentages are always of the CARD's WIDTH, because the
# container is `container-type: inline-size` -- cqh is not available there (it would resolve
# against the small viewport), and switching to `container-type: size` needs a definite card
# height, which is the F3 editorial call the user has already declined. So every vertical
# inset is (design units / 411) x 100 cqw, exact while the card keeps its designed 411:359.5.
FLAME_SVG = (ROOT / 'assets/about/flame-emblem.svg').read_text()
_fm = re.search(r'width="([\d.]+)"\s+height="([\d.]+)"', FLAME_SVG)
FLAME_W, FLAME_H = (float(_fm.group(1)), float(_fm.group(2))) if _fm else (0.0, 0.0)
CARD_X, CARD_Y = 92.0, 63.5          # node 2119:231 about-me-container origin
PROP = {
    'badge.left':  (147.09 - CARD_X) / UW * 100,   # node 2119:235 plate bbox x
    'badge.top':   (136.93 - CARD_Y) / UW * 100,   # node 2119:235 plate bbox y
    'badge.width': BW / UW * 100,                  # 104.5 / 411, both parsed from the assets
    'flame.left':  (124.02 - CARD_X) / UW * 100,   # node 2119:200 logo group main vector
    'flame.top':   (72.47 - CARD_Y) / UW * 100,
    'flame.width': FLAME_W / UW * 100,             # 136.073 / 411 from the committed export
}
chk('design: flame asset parsed from the export', FLAME_W > 100, '%sx%s' % (FLAME_W, FLAME_H))
chk('design: badge width is the 25.42%% already shipped',
    abs(PROP['badge.width'] - RATIO) < 0.02, '%.2f' % PROP['badge.width'])
chk('design: flame width is a third of the card',
    abs(PROP['flame.width'] - 33.11) < 0.05, '%.2f%%' % PROP['flame.width'])
chk('design: plate sits 1/5 down the card, notch side',
    abs(PROP['badge.top'] - 17.87) < 0.05 and abs(PROP['badge.left'] - 13.40) < 0.05,
    'top %.2f left %.2f' % (PROP['badge.top'], PROP['badge.left']))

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
# Seat / box geometry, derived from the stylesheet's own declarations. Ask-32 moved the model
# from viewport units to card-relative calc(<design%>cqw - <the card's own padding>), so the old
# reader (clamp_hi on a vw clamp) would silently read the fallback line instead of the live one.
def cqw_calc(text):
    """calc(<a>cqw - clamp(l, m, h)) -> (a, l, m, h) or None."""
    m = re.search(r'calc\(([\d.]+)cqw\s*-\s*clamp\(([\d.]+)px,\s*([\d.]+)vw,\s*([\d.]+)px\)',
                   (text or '').replace(' ', ''))
    return tuple([float(m.group(1))] + [float(m.group(i)) for i in (2, 3, 4)]) if m else None

def eval_clamp(l, m, h, vw):
    return max(l, min(h, m * vw / 100.0))

_IN = rule('.about__inner')
_FR = [float(x) for x in re.findall(r'([\d.]+)fr', (prop(_IN, 'grid-template-columns') or ''))]
_GA = re.match(r'clamp\(([\d.]+)px,([\d.]+)vw,([\d.]+)px\)', (prop(_IN, 'gap') or '').replace(' ', ''))
# The inner's horizontal padding IS the hero margins (var(--hero-margin-left/right)); its
# clamp(32px,5vw,68px) is the VERTICAL padding. Subtracting both would double-count 128px and
# hand every proportion check a 368px card instead of the real 419px one.
_HM = {}
for _v in ('left', 'right'):
    _m = re.search(r'--hero-margin-' + _v + r':\s*clamp\(([\d.]+)px,\s*([\d.]+)vw,\s*([\d.]+)px\)', CSS)
    _HM[_v] = tuple(map(float, _m.groups())) if _m else (0.0, 0.0, 0.0)
chk('layout: inner grid parsed from the stylesheet', len(_FR) == 3 and _GA and all(_HM.values()),
    '%s gap=%s margins=%s' % (_FR, bool(_GA), {k: v for k, v in _HM.items()}))

def card_at(vw):
    """Bio-card width: fr share of the viewport minus the hero margins and the two gaps."""
    track = vw - eval_clamp(*_HM['left'], vw) - eval_clamp(*_HM['right'], vw) - 2 * eval_clamp(*_GA.groups() and tuple(map(float, _GA.groups())), vw)
    return track * _FR[1] / sum(_FR) if len(_FR) == 3 and _GA else 0.0

CARD_1280, CARD_1920 = card_at(1280), card_at(1920)
chk('layout: bio card derives to ~439 / ~668 at the two reference viewports',
    abs(CARD_1280 - 439.3) < 3 and abs(CARD_1920 - 668.3) < 3,
    '%.1f / %.1f' % (CARD_1280, CARD_1920))

bc_pad = (prop(rule('.about__bio-card'), 'padding') or '').replace(' ', '')
pad_parts = re.findall(r'clamp\([^)]*\)', bc_pad)
chk('card: padding is four clamps (the insets subtract exactly these)', len(pad_parts) == 4, pad_parts)
PAD_T, PAD_R, PAD_B, PAD_L = (re.match(r'clamp\(([\d.]+)px,([\d.]+)vw,([\d.]+)px\)', x).groups()
                              for x in pad_parts) if len(pad_parts) == 4 else (None,) * 4

fl = rule('.about__flame')
em = rule('.about__emblem')
fw = cqw_width = None
fwc = re.search(r'clamp\(([\d.]+)px,([\d.]+)cqw,([\d.]+)px\)', (prop(fl, 'width') or '').replace(' ', ''))
chk('proportion: flame width carries a cqw declaration (silence must not read as passing)',
    fwc is not None, prop(fl, 'width'))
chk('proportion: badge is top-aligned, so margin-top means offset-from-the-card-top',
    prop(bd, 'align-self') == 'start', prop(bd, 'align-self'))
chk('proportion: emblem and badge share grid-column 1 / grid-row 1 (the design overlap)',
    prop(bd, 'grid-column') == prop(em, 'grid-column') == '1'
    and prop(bd, 'grid-row') == prop(em, 'grid-row') == '1',
    '%s/%s' % (prop(em, 'grid-column'), prop(em, 'grid-row')))
if fwc:
    fwc_pct = float(fwc.group(2))
fimg = re.search(r'class="about__flame"[^>]*width="(\d+)"\s+height="(\d+)"', HTML)
ratio = float(fimg.group(2)) / float(fimg.group(1)) if fimg else 186 / 128
bm = (prop(bd, 'margin') or '').replace(' ', '')
chk('undo: seat is dc31297 clamp(24px,3vw,44px) again', bm == 'clamp(24px,3vw,44px)000', bm)
chk('undo: F4 seat (clamp(96px,12vw,172px)) not left behind', '172px' not in (bd or ''), bm)
chk('css: seat keeps a viewport fallback line', (prop(bd, 'margin') or '').strip().startswith('clamp(24px, 3vw, 44px)'), prop(bd, 'margin'))
bt_calc = cqw_calc(prop(bd, 'margin-top'))
bl_calc = cqw_calc(prop(bd, 'margin-left'))
et_calc = cqw_calc(prop(em, 'margin-top'))
el_calc = cqw_calc(prop(em, 'margin-left'))
for nm, got in (('badge margin-top', bt_calc), ('badge margin-left', bl_calc),
                ('emblem margin-top', et_calc), ('emblem margin-left', el_calc)):
    chk('proportion: %s is calc(<design%%>cqw - clamp(...))' % nm, got is not None, prop(bd, 'margin-top'))
if all(x for x in (bt_calc, bl_calc, et_calc, el_calc)) and PAD_T is not None:
    chk('proportion: insets subtract the card padding (bare cqw would double every inset)',
        tuple(bt_calc[1:]) == tuple(map(float, PAD_T)) and tuple(bl_calc[1:]) == tuple(map(float, PAD_L))
        and tuple(et_calc[1:]) == tuple(map(float, PAD_T)) and tuple(el_calc[1:]) == tuple(map(float, PAD_L)),
        'badge %s/%s emblem %s/%s vs pad T%s L%s' % (bt_calc[1:], bl_calc[1:], et_calc[1:], el_calc[1:], PAD_T, PAD_L))
    for nm, got, want in (('badge top', bt_calc, PROP['badge.top']), ('badge left', bl_calc, PROP['badge.left']),
                          ('flame top', et_calc, PROP['flame.top']), ('flame left', el_calc, PROP['flame.left'])):
        chk('proportion: %s == design %.2f%% of the card' % (nm, want), abs(got[0] - want) < 0.06,
            '%.2f vs %.2f' % (got[0], want))
    # where the elements actually land, from the card's border box, at two viewports
    for vw, card in ((1280, CARD_1280), (1920, CARD_1920)):
        pt, pl = eval_clamp(*map(float, PAD_T), vw), eval_clamp(*map(float, PAD_L), vw)
        badge_y = pt + bt_calc[0] / 100 * card - eval_clamp(*bt_calc[1:], vw)
        badge_x = pl + bl_calc[0] / 100 * card - eval_clamp(*bl_calc[1:], vw)
        flame_y = pt + et_calc[0] / 100 * card - eval_clamp(*et_calc[1:], vw)
        flame_x = pl + el_calc[0] / 100 * card - eval_clamp(*el_calc[1:], vw)
        chk('proportion: badge edge-offsets hold at %dvw (%.0fpx card)' % (vw, card),
            abs(badge_y - PROP['badge.top'] / 100 * card) < 0.6 and
            abs(badge_x - PROP['badge.left'] / 100 * card) < 0.6,
            'y %.1f want %.1f | x %.1f want %.1f' % (badge_y, PROP['badge.top'] / 100 * card,
                                                      badge_x, PROP['badge.left'] / 100 * card))
        chk('proportion: flame edge-offsets hold at %dvw' % vw,
            abs(flame_y - PROP['flame.top'] / 100 * card) < 0.6 and
            abs(flame_x - PROP['flame.left'] / 100 * card) < 0.6,
            'y %.1f want %.1f | x %.1f want %.1f' % (flame_y, PROP['flame.top'] / 100 * card,
                                                     flame_x, PROP['flame.left'] / 100 * card))
        if fwc:
            fw_px = max(float(fwc.group(1)), min(float(fwc.group(3)), fwc_pct / 100 * card))
            chk('proportion: flame width == design 33.11%% of the card at %dvw' % vw,
                abs(fw_px - PROP['flame.width'] / 100 * card) < 1.5,
                '%.1f vs %.1f (cap %s)' % (fw_px, PROP['flame.width'] / 100 * card, fwc.group(3)))
            # the ribbon must still sit on the flame, or the multiply has nothing to darken
            bw_px = max(98, min(169, RATIO / 100 * card))
            bh_px = bw_px / (BW / BH)
            rot = 1.35 + 0  # rotate(-8.51deg) grows the bbox by ~1.4px x / ~7.7px y, half each side
            rib_top, rib_bot = badge_y - 7.7, badge_y + bh_px + 7.7
            rib_l, rib_r = badge_x - 1.4, badge_x + bw_px + 1.4
            fl_top, fl_bot = flame_y - 7.6, flame_y + fw_px * ratio + 7.6
            fl_l, fl_r = flame_x - 11.3, flame_x + fw_px + 11.3
            chk('proportion: ribbon stays inside the flame box at %dvw (multiply needs it)' % vw,
                fl_top < rib_top and rib_bot < fl_bot and fl_l < rib_l and rib_r < fl_r,
                'ribbon y %.0f..%.0f x %.0f..%.0f in flame y %.0f..%.0f x %.0f..%.0f'
                % (rib_top, rib_bot, rib_l, rib_r, fl_top, fl_bot, fl_l, fl_r))
            union_top = 34.5 / 411 * card      # the notch's real top edge, from the union path
            chk('proportion: ribbon clears the union top edge at %dvw' % vw, rib_top > union_top,
                'ribbon top %.1f vs edge %.1f' % (rib_top, union_top))
chk('css: ribbon stays above the logo (design stacking order)', prop(bd, 'z-index') == '3')
chk('css: tilt unchanged', (prop(bd, 'transform') or '').startswith('rotate(-8.51deg)'), prop(bd, 'transform'))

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
chk('html: styles.css cache ref is v63 (Ask-32 proportion pass)', refs.get('styles.css') == '63', str(refs))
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
# dc31297 no longer pins these files byte-for-byte: Ask-31/32 legitimately edit them. The pin
# became a frozen ALLOW-LIST of the exact lines that may differ: nothing in it proves the change
# is correct (sections 10-12 do that), but any FUTURE edit outside this delta fails here, so a
# drive-by tweak cannot hide inside a commit that is already expected to be large. Regenerated
# from `git diff -U0 dc31297` at the time of writing; add lines to it deliberately, never silently.
ALLOW_DELTA = {
    'css/styles.css': ['-/* 10-column ascending cream staircase (Figma nodes 2073:335..2074:349) */', '+/* 10-column cream staircase (Figma nodes 2073:335..2074:349).', '+   The design is NOT a monotone ramp: strip tops (group units) are', '+   16, 5, -6, 10, 15, 13, 22, 13, 5, -11 -> a peak at strip 3, a valley at strip 7,', "+   then a taller climb to strip 10. Measured off the canvas screenshot the field's", '+   top edge steps 184, 169, 155, 176, 182, 167, 154 (span 30px = 32.5 units =', '+   40.7 CSS px @1280). --step-y below is (t_i + 11) x 1.25, so the bottoms stay', '+   flush at top+height (inside the cream, never a floating tab) and only the', '+   silhouette moves: the container box is untouched, nothing else shifts. */', '-    ellipse at 50% 50%,', '+    ellipse closest-side at 50% 50%,', '-    rgba(245, 240, 224, 0) 78%', '+    rgba(245, 240, 224, 0) 100%', '-    ellipse at 50% 50%,', '+    ellipse closest-side at 50% 50%,', '-  margin-top: clamp(-46px, -4vw, -28px);', '-  margin-left: clamp(-6px, -0.4vw, 0px);', '+  /* Ask-32 proportions. Figma 2119:200 "logo" sits at (124.02, 72.47) inside the card', "+     (2119:231: 411x359.5 @ 92,63.5), i.e. 7.79% of the card's width from its left edge and", "+     2.18% of that width below its top edge. The card's own padding (clamp(44px,4.4vw,66px)", '+     left, clamp(52px,5.2vw,72px) top) is measured from the SAME border box, so the margins', '+     have to subtract it -- shipping `margin-left: 7.79cqw` on top of the padding would put', '+     the flame at 89px instead of 32.7px. Negative results are correct: the flame is meant to', "+     rise 26px above the union's visible top edge (y 34.5 units), which is what the comp shows.", '+     Viewport units were the old model (11vw / -4vw) and drift: at 1920 the card is 667px wide', "+     and the design's 33.11% is 220.8px, not the 152px the clamp caps at. */", '+  margin-top: calc(2.18cqw - clamp(52px, 5.2vw, 72px));', '+  margin-left: calc(7.79cqw - clamp(44px, 4.4vw, 66px));', "+  /* 136.073 / 411 = 33.11% of the card, read out of the committed asset's own box. */", '+  width: clamp(100px, 33.11cqw, 220px);', "+  /* Ask-32: the plate's bbox is at (147.09, 136.93) inside the 411x359.5 card, so its left", "+     edge is 13.40% of the card's width from the card's left edge and its top 17.87% of that", "+     width below the card's top edge. Subtracting the card's padding (which is measured from", '+     the same border box) gives the margins. The card is 439px wide at 1280vw (its real grid', '+     width: --hero-margin-left/right are clamp(22px,4.07vw,76px) and clamp(22px,3.84vw,72px)),', '+     so the plate belongs 58.8px in and 78.4px down, which after the padding (56.3 / 66.6) is', '+     margin-left 2.5px and margin-top 11.8px -- the ribbon was sitting ~32px lower than the comp.', '+     The old margin-left of 0 looked harmless only because the 56.3px padding was already doing', '+     most of the inset; on a 668px card at 1920vw a 0 inset is 6.6% instead of 13.40%. */', '+  margin-top: calc(17.87cqw - clamp(52px, 5.2vw, 72px));', '+  margin-left: calc(13.4cqw - clamp(44px, 4.4vw, 66px));', '-  fill: #f9d7d7;', "+  /* Ask-31 (user's call, 2026-12-20): the node stores #f9d7d7 + MULTIPLY -- kept in", '+     assets/about/about-badge.svg untouched, that file is still the design truth for the', '+     SHAPE -- but the comp RENDERS #e45430, and no #f9d7d7 multiply can reach it across the', '+     backdrops this ribbon crosses (#f9c197 over the card, #f9ccb7 over the field; dE76 52 and', '+     56). #e4553d under the same multiply reproduces the comp instead: #e44c2b over the card,', '+     #e45134 over the field, dE76 3.6 / 2.9 from #e45430. See ABOUT-TEXTURE-PLAN.md section 3.', '+     KNOWN COST, measured: where the ribbon crosses the flame (#9a3333 -> #8a110c) the ink', '+     text drops to 1.74:1, and 1.16:1 on the #1a1717 strokes. It was 2.15:1 with the old', '+     plate, so this is worse but not new; cream text would be 8.75:1 there instead. */', '+  fill: #e4553d;', ''],
    'index.html': ['-  <link rel="stylesheet" href="./css/styles.css?v=60" />', '+  <link rel="stylesheet" href="./css/styles.css?v=63" />', '-    <!-- 10-column stepped cream horizon matching Figma nodes 2073:335..2074:349 -->', '+    <!-- 10-column stepped cream horizon, Figma nodes 2073:335..2074:349: double', '+         hump (peak s3, valley s7, tallest s10), amplitude 41px = design 32.5u x1.25 -->', '-      <span style="--step-y: 63px"></span>', '-      <span style="--step-y: 52px"></span>', '+      <span style="--step-y: 34px"></span>', '+      <span style="--step-y: 20px"></span>', '+      <span style="--step-y: 6px"></span>', '+      <span style="--step-y: 26px"></span>', '+      <span style="--step-y: 33px"></span>', '+      <span style="--step-y: 30px"></span>', '-      <span style="--step-y: 57px"></span>', '-      <span style="--step-y: 62px"></span>', '-      <span style="--step-y: 50px"></span>', '-      <span style="--step-y: 40px"></span>', '+      <span style="--step-y: 30px"></span>', '-      <span style="--step-y: 10px"></span>', '-              <feColorMatrix in="clouds" type="matrix" values="0 0 0 0 0.86  0 0 0 0 0.62  0 0 0 0 0.24  0 0 0 0.26 0" result="tintedClouds" />', '+              <feColorMatrix in="clouds" type="matrix" values="0 0 0 0 1  0 0 0 0 0.867  0 0 0 0 0.508  0 0 0 0.13 0.13" result="tintedClouds" />', '-            src="./assets/about/portrait-cutout.png"', '+            src="./assets/about/portrait-cutout.png?v=2"', '-            width="784"', '-            height="910"', '+            width="832"', '+            height="966"', '-            src="./assets/about/portrait-cutout.png"', '+            src="./assets/about/portrait-cutout.png?v=2"', '-            width="784"', '-            height="910"', '+            width="832"', '+            height="966"', ''],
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
                'index.html': ['--step-y', '0.867', 'styles.css?v=63', 'double']}[_f]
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

# ── 12b. Portrait asset (Ask-33 replacement) ──────────────────────────────
# The shipped cutout was 685x1024 on a 0.6689 canvas: the same canvas aspect as the
# source photo, but the subject inside it measured 574x1013 (aspect 0.567) against the
# replacement's 698x956 (0.730) at an identical subject WIDTH and identical horizontal
# framing (both 0.099..0.936 of the canvas). Same width, 29% more height => the old file
# was resampled non-uniformly (1.287x vertical stretch), so the person rendered ~22% too
# tall. The replacement is cropped to the box aspect the markup already declared
# (784/910 = 0.8615), which the design's aura node 2075:372 (362x422 = 0.858) corroborates.
# These checks decode the PNG with the stdlib only (no PIL in the runtime python) so a
# future re-export cannot quietly restore the stretch, the dead headroom band, or a
# flattened (opaque) matte.
def png_rgba(path):
    raw = path.read_bytes()
    if raw[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    import zlib
    i, idat, hdr = 8, b'', None
    while i + 8 <= len(raw):
        ln = int.from_bytes(raw[i:i+4], 'big'); typ = raw[i+4:i+8]
        body = raw[i+8:i+8+ln]; i += 12 + ln
        if typ == b'IHDR': hdr = body
        elif typ == b'IDAT': idat += body
        elif typ == b'IEND': break
    if hdr is None: return None
    w, h = int.from_bytes(hdr[0:4], 'big'), int.from_bytes(hdr[4:8], 'big')
    depth, ctype, _, _, inter = hdr[8], hdr[9], hdr[10], hdr[11], hdr[12]
    if (depth, ctype, inter) != (8, 6, 0):
        return (w, h, None, 'colour type %s, depth %s, interlace %s' % (ctype, depth, inter))
    stride = w * 4
    data = zlib.decompress(idat)
    prev = bytearray(stride); rows = []
    def paeth(a, b, c):
        pp = a + b - c; pa, pb, pc = abs(pp - a), abs(pp - b), abs(pp - c)
        return a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
    o = 0
    for _ in range(h):
        f = data[o]; o += 1
        cur = bytearray(data[o:o+stride]); o += stride
        if f == 1:
            for x in range(4, stride): cur[x] = (cur[x] + cur[x-4]) & 255
        elif f == 2:
            for x in range(stride): cur[x] = (cur[x] + prev[x]) & 255
        elif f == 3:
            for x in range(stride): cur[x] = (cur[x] + ((cur[x-4] if x >= 4 else 0) + prev[x]) // 2) & 255
        elif f == 4:
            for x in range(stride):
                a = cur[x-4] if x >= 4 else 0; b = prev[x]; c = prev[x-4] if x >= 4 else 0
                cur[x] = (cur[x] + paeth(a, b, c)) & 255
        rows.append(bytes(cur)); prev = cur
    return (w, h, rows, None)

PURL = re.search(r'src="\./assets/about/portrait-cutout\.png([^"]*)"', HTML)
chk('portrait: referenced from ./assets/about/portrait-cutout.png with a cache-bust query',
    PURL is not None and PURL.group(1).startswith('?v='), PURL.group(1) if PURL else 'no reference')
pt = ROOT / 'assets/about/portrait-cutout.png'
chk('portrait: file exists on disk', pt.is_file(), str(pt))
info = png_rgba(pt) if pt.is_file() else None
chk('portrait: decodes as an 8-bit RGBA PNG (a matte, not a flattened photo)',
    info is not None and info[2] is not None, info[3] if info and info[2] is None else 'unreadable')
if info and info[2] is not None:
    pw, ph, rows, _ = info
    alpha = [[rows[y][x*4+3] for x in range(pw)] for y in range(ph)]
    solid = [sum(1 for v in r if v >= 200) for r in alpha]
    tot = pw * ph
    frac_t = sum(1 for r in alpha for v in r if v == 0) / tot
    frac_s = sum(solid) / tot
    chk('portrait: file aspect matches the declared design box 784/910 (no re-stretch)',
        abs((pw / ph) - 784 / 910) / (784 / 910) < 0.01, '%d/%d = %.4f vs 0.8615' % (pw, ph, pw / ph))
    attrs = re.findall(r'class="about__portrait-(?:main|shadow)"[^>]*width="(\d+)"\s+height="(\d+)"',
                       HTML, re.S)
    chk('portrait: HTML width/height attributes equal the file intrinsic size',
        len(attrs) == 2 and all((int(a), int(b)) == (pw, ph) for a, b in attrs),
        '%s vs %dx%d' % (attrs, pw, ph))
    chk('portrait: still a cutout (>=20% fully transparent, <=90% solid)',
        0.20 < frac_t and frac_s <= 0.90, 'transparent %.1f%% solid %.1f%%' % (100*frac_t, 100*frac_s))
    crown = next((y for y, v in enumerate(solid) if v >= 2), None)
    chk('portrait: crown sits within the top 3% of the canvas (no dead headroom band)',
        crown is not None and crown / ph < 0.03, 'crown at %.1f%% of height' % (100 * (crown or 0) / ph))
    ys = [y for y, v in enumerate(solid) if v >= 2]
    xs = [x for y in range(ph) for x, v in enumerate(alpha[y]) if v >= 200]
    bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)
    chk('portrait: subject bottom still reaches the canvas edge (the creed overlap)',
        (ph - 1 - by1) / ph < 0.01, 'bottom pad %.2f%%' % (100*(ph-1-by1)/ph))
    chk('portrait: horizontal framing preserved at 0.099..0.936 of the canvas',
        abs(bx0 / pw - 0.099) < 0.02 and abs(bx1 / pw - 0.936) < 0.02,
        '%.3f..%.3f' % (bx0 / pw, bx1 / pw))
    chk('portrait: subject bbox aspect is undistorted (0.68..0.80, was 0.567 stretched)',
        0.68 <= (bx1-bx0+1) / (by1-by0+1) <= 0.80,
        '%.4f' % ((bx1-bx0+1) / (by1-by0+1)))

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
