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
chk('html: styles.css cache ref is v67 (Ask-39 mobile overlap)', refs.get('styles.css') == '67', str(refs))
chk('html: cache ref moved forward from the v59 base', int(refs.get('styles.css', 0)) > 59, str(refs))
# Ask-34 is the first JS change of this session, by the user's decision (D1 = GSAP ScrollTrigger
# rather than CSS scroll timelines). The v24 pin was not deleted, it was MOVED FORWARD and renamed:
# the assertion still forbids an un-bumped main.js, it just no longer forbids a bumped one.
chk('html: main.js cache ref is v25 (Ask-34 added the reveal; keep bumping on every JS edit)',
    refs.get('main.js') == '25', str(refs))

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
# (the old PLAN_BLOB pin of ad506d78 is retired -- see the note in section 4)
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
    'css/styles.css': ['+  /* Ask-34 (D2): the section fills the screen the way .hero already does', '+     (min-height: 100svh). min-height, NOT height: the content here measures ~700-720px at', '+     1280vw, so on a short window a fixed height would clip the copy, and it would also need', "+     overflow:hidden -- which would cut the steps' -64px overlap into the hero and the", "+     portrait's negative margins. The vh line is the fallback; svh (no mobile URL bar) wins", '+     where supported. Below 861px the stacked content is always taller than the viewport, so', '+     this rule is inert on mobile by construction. */', '+  min-height: 100vh;', '+  min-height: 100svh;', "+  /* Ask-38: the stacked layout's row gap, declared once and read twice -- by .about__inner's", "+     `gap` below AND by the persona's downward drop. They must be the same number or the", '+     "snug against the edge" claim drifts the moment someone nudges the gap. */', '+  --inner-gap: 28px;', '+  /* Ask-39: how far the cutout stands INTO the bio card past its top edge, on top of the gap', '+     Ask-38 already closed. Budgeted, not guessed: in image-25.png (573 CSS px, 1x) her canvas', "+     hem was at y=462 and the ABOUT ME plate's top at y=509 -- 47px of clearance. Ask-38 spends", '+     28 of it, so 12 more still leaves the plate 7px clear. The gate asserts the sum stays under', '+     47, which is what keeps "move her into the card" from ever covering the logo. */', '+  --profile-overlap: 12px;', "+  /* Ask-37: the black creed band's own height, computed from the SAME clamp()s .creed uses", '+     (2 x padding + line-height x font-size + the 1px top border). It is not a magic number:', "+     the profile's bottom-edge anchor below is measured against it, and tests/verify_about.py", '+     recomputes it from the .creed rule so the two cannot drift apart. */', '+  --creed-h: calc(clamp(16px, 2.1vw, 30px) * 2 + clamp(18px, 4.3vw, 56px) * 1.08 + 1px);', '+}', '+', '+/* Ask-34: distribute the slack a full-viewport section now has. Flex column puts the creed', "+   band flush on the section's bottom edge (it is the last child, and the design calls it the", '+   closing bar), and align-content:center floats the single grid row in the remaining space.', '+   align-items:end (columns bottom-aligned inside the row) is untouched -- different axis. */', '+@media (min-width: 861px) {', '+  .about {', '+    display: flex;', '+    flex-direction: column;', '+  }', '+', '+  .about__inner {', '+    flex: 1 1 auto;', '+    align-content: center;', '+  }', '-/* 10-column ascending cream staircase (Figma nodes 2073:335..2074:349) */', '+/* 10-column cream staircase (Figma nodes 2073:335..2074:349).', '+   The design is NOT a monotone ramp: strip tops (group units) are', '+   16, 5, -6, 10, 15, 13, 22, 13, 5, -11 -> a peak at strip 3, a valley at strip 7,', "+   then a taller climb to strip 10. Measured off the canvas screenshot the field's", '+   top edge steps 184, 169, 155, 176, 182, 167, 154 (span 30px = 32.5 units =', '+   40.7 CSS px @1280). --step-y below is (t_i + 11) x 1.25, so the bottoms stay', '+   flush at top+height (inside the cream, never a floating tab) and only the', '+   silhouette moves: the container box is untouched, nothing else shifts. */', '+/* Ask-34: height 80px -> 200px. Every span stretches from (container top + its --step-y', '+   margin) to the CONTAINER BOTTOM, so all ten bottoms sit flush at one line: with 80px that', '+   line is +16px inside the section, which caps any upward rise at 16px before a sliver of', '+   hero tears through the ridge. 200px buries the bottoms 136px deep -- inert, because the', '+   container is absolute inside overflow:visible, the tops stay -64 + --step-y, and the extra', '+   column is var(--about-bg) painted over var(--about-bg) in both themes. */', '-  height: 80px;', '+  height: 200px;', '-    ellipse at 50% 50%,', '+    ellipse closest-side at 50% 50%,', '-    rgba(245, 240, 224, 0) 78%', '+    rgba(245, 240, 224, 0) 100%', '-    ellipse at 50% 50%,', '+    ellipse closest-side at 50% 50%,', '+/* ── Ask-37: the profile stands ON the bottom edge ───────────────────────────────────────', '+   Three instructions, one block, and only >=1081px: occupy 80% of the vertical space, bottom', '+   snug against the bottom edge, and on top of every other layer, with the HOBBY/MUSIKA text', '+   travelling with it. Deliberately NOT applied at 861-1080: there the grid has two rows, so a', "+   row-bottom anchor is not the section's bottom edge, and Ask-34's centring stays as shipped.", '+   <=860 keeps its stacked, centred 74vw portrait untouched.', "+   0.8613 = 832/966, the cutout's own intrinsic aspect (pinned by the gate against the PNG), so", '+   the box stays width-driven like the rest of the file: height resolves from the image, and', "+   'height: auto' on .about__portrait-main keeps the no-distortion property the gate protects. */", '+@media (min-width: 1081px) {', '+  /* Ask-34 centred the single grid ROW in the slack; the portrait now needs that slack taken by', "+     the row itself so its bottom line IS the section's bottom edge. Nothing else moves:", '+     .about__bio-card and .skill-deck are both align-self: center, and an item centred inside a', '+     stretched row lands on exactly the same centre line as one inside a centred row. */', '+  .about__inner {', '+    align-content: stretch;', '+  }', '+', '+  .about__persona {', '+    width: calc(80vh * 0.8613);', '+    width: calc(80svh * 0.8613);', '+    min-height: 0;', '+    /* "shift it to the right by 20%" -- NOT a transform: initAboutReveal() animates this', "+       element's transform for the entry reveal and GSAP overwrites the whole property, so a", '+       transform here would be erased on the first scroll. `left` on a position:relative grid', '+       item offsets the cluster permanently, takes the aura + HOBBY + MUSIKA with it, and costs', "+       no reflow. Resolves against the persona's grid column (67px @1280, 102px @1920), which", '+       is a modest nudge; 20% of the SECTION would be 256px and put her over the skill deck. */', '+    left: 20%;', "+    /* snug: the persona box's bottom border edge lands on the SECTION's bottom edge, i.e. the", "+       creed band's bottom, so the cutout stands in front of the black banner. */", '+    margin-bottom: calc(-1 * var(--creed-h));', '+    z-index: 6;  /* above .skill-deck (4) and .about__bio-card (3) */', '+  }', '+', '+  /* The figure used to carry the overlap and its own vw width; the cluster box now owns both. */', '+  .about__portrait {', '+    width: 100%;', '+    margin: 0;', '+  }', '+', '+  /* The ghost sat 2% below the figure. With the bottom flush that sliver would paint past the', '+     section (it is the last one, overflow: visible) onto --bg-base. */', '+  .about__portrait-shadow {', '+    bottom: 0;', '+  }', '+}', '+', '-  margin-top: clamp(-46px, -4vw, -28px);', '-  margin-left: clamp(-6px, -0.4vw, 0px);', '+  /* Ask-32 proportions. Figma 2119:200 "logo" sits at (124.02, 72.47) inside the card', "+     (2119:231: 411x359.5 @ 92,63.5), i.e. 7.79% of the card's width from its left edge and", "+     2.18% of that width below its top edge. The card's own padding (clamp(44px,4.4vw,66px)", '+     left, clamp(52px,5.2vw,72px) top) is measured from the SAME border box, so the margins', '+     have to subtract it -- shipping `margin-left: 7.79cqw` on top of the padding would put', '+     the flame at 89px instead of 32.7px. Negative results are correct: the flame is meant to', "+     rise 26px above the union's visible top edge (y 34.5 units), which is what the comp shows.", '+     Viewport units were the old model (11vw / -4vw) and drift: at 1920 the card is 667px wide', "+     and the design's 33.11% is 220.8px, not the 152px the clamp caps at. */", '+  margin-top: calc(2.18cqw - clamp(52px, 5.2vw, 72px));', '+  margin-left: calc(7.79cqw - clamp(44px, 4.4vw, 66px));', "+  /* 136.073 / 411 = 33.11% of the card, read out of the committed asset's own box. */", '+  width: clamp(100px, 33.11cqw, 220px);', "+  /* Ask-32: the plate's bbox is at (147.09, 136.93) inside the 411x359.5 card, so its left", "+     edge is 13.40% of the card's width from the card's left edge and its top 17.87% of that", "+     width below the card's top edge. Subtracting the card's padding (which is measured from", '+     the same border box) gives the margins. The card is 439px wide at 1280vw (its real grid', '+     width: --hero-margin-left/right are clamp(22px,4.07vw,76px) and clamp(22px,3.84vw,72px)),', '+     so the plate belongs 58.8px in and 78.4px down, which after the padding (56.3 / 66.6) is', '+     margin-left 2.5px and margin-top 11.8px -- the ribbon was sitting ~32px lower than the comp.', '+     The old margin-left of 0 looked harmless only because the 56.3px padding was already doing', '+     most of the inset; on a 668px card at 1920vw a 0 inset is 6.6% instead of 13.40%. */', '+  margin-top: calc(17.87cqw - clamp(52px, 5.2vw, 72px));', '+  margin-left: calc(13.4cqw - clamp(44px, 4.4vw, 66px));', '-  fill: #f9d7d7;', "+  /* Ask-31 (user's call, 2026-12-20): the node stores #f9d7d7 + MULTIPLY -- kept in", '+     assets/about/about-badge.svg untouched, that file is still the design truth for the', '+     SHAPE -- but the comp RENDERS #e45430, and no #f9d7d7 multiply can reach it across the', '+     backdrops this ribbon crosses (#f9c197 over the card, #f9ccb7 over the field; dE76 52 and', '+     56). #e4553d under the same multiply reproduces the comp instead: #e44c2b over the card,', '+     #e45134 over the field, dE76 3.6 / 2.9 from #e45430. See ABOUT-TEXTURE-PLAN.md section 3.', '+     KNOWN COST, measured: where the ribbon crosses the flame (#9a3333 -> #8a110c) the ink', '+     text drops to 1.74:1, and 1.16:1 on the #1a1717 strokes. It was 2.15:1 with the old', '+     plate, so this is worse but not new; cream text would be 8.75:1 there instead. */', '+  fill: #e4553d;', '-  font-size: clamp(11px, 0.88vw, 13.5px);', '+  /* Ask-37 (user): the copy was clamp(11px, 0.88vw, 13.5px) -- 11.3px at 1280vw and capped at', '+     13.5px at ANY width, i.e. under the 16px body baseline on every screen, at weight 300 with', '+     -0.03em tracking. Raised to a 15-17px ramp (16px at 1280, 17px from 1360 up). line-height', "+     1.7 -> 1.6 and tracking halved so the block gains ~15% height instead of ~45%: the card's", '+     height comes from this copy, and the section is min-height: 100svh. */', '+  font-size: clamp(15px, 1.25vw, 17px);', '-  line-height: 1.7;', '-  letter-spacing: -0.03em;', '+  line-height: 1.6;', '+  letter-spacing: -0.01em;', "+    /* Ask-38: declared once, read twice -- the figure's own width and half of it as the anchor", "+       for the wordmark's `left` below. Sizing the cutout and parking the text against it cannot", '+       drift apart, and neither is the measured 153px from the screenshot hard-coded. */', '+    --fig-w: min(74vw, 300px);', '-    height: 44px;', '+    /* Ask-34: was 44px -- bottoms were flush at +8px inside the section, an 8px travel budget.', '+       120px buries them at +84px; the silhouette tops (-36 + step*0.45) are unchanged. */', '+    height: 120px;', '-    gap: 28px;', '+    gap: var(--inner-gap);', "+  /* Ask-38 (user's annotated mobile screenshot, image-25.png at 573 CSS px). Measured off that", "+     file: the cutout's canvas bottom is at y=462 and the bio card's top edge at y=494 -- the", '+     28px grid gap. The red horizontal line sits ON that edge (y~499) with an arrow pointing to', "+     it, and the red vertical line is at x=153, i.e. the cutout's canvas left edge (137) + 16,", '+     with an arrow leading from the MUSIKA ink (x=23..80). So: the profile stands ON the edge', '+     instead of floating above it, and the wordmark moves in against the figure. */', "+    /* NOT a transform: initAboutReveal() animates this element's transform on entry and GSAP", '+       overwrites the whole property (same trap as the desktop shift, ABOUT-LAYERING-PLAN.md', '+       2.3). `top` on a position:relative grid item shifts the cluster visually and leaves the', "+       row height -- and so the card's position -- untouched, and it carries the aura, HOBBY and", '+       MUSIKA with the cutout so they cannot drift apart from each other. */', '+    top: calc(var(--inner-gap) + var(--profile-overlap));', '-    width: min(74vw, 300px);', '+    width: var(--fig-w);', '+  }', '+', '+  .about__hobby {', "+    /* `50% - half the figure` is the figure's own centred left edge (it is `margin: 0 auto`),", '+       so this stays glued to the cutout at any width instead of hard-coding the measured 153.', '+       The +16px is the annotated inset; --fig-w is the same token the figure is sized with, so', '+       the two cannot drift. */', '+    left: calc(50% - var(--fig-w) / 2 + 16px);', ''],
    'index.html': ['-  <link rel="stylesheet" href="./css/styles.css?v=60" />', '+  <link rel="stylesheet" href="./css/styles.css?v=67" />', '-    <!-- 10-column stepped cream horizon matching Figma nodes 2073:335..2074:349 -->', '+    <!-- 10-column stepped cream horizon, Figma nodes 2073:335..2074:349: double', '+         hump (peak s3, valley s7, tallest s10), amplitude 41px = design 32.5u x1.25 -->', '-      <span style="--step-y: 63px"></span>', '-      <span style="--step-y: 52px"></span>', '+      <span style="--step-y: 34px"></span>', '+      <span style="--step-y: 20px"></span>', '+      <span style="--step-y: 6px"></span>', '+      <span style="--step-y: 26px"></span>', '+      <span style="--step-y: 33px"></span>', '+      <span style="--step-y: 30px"></span>', '-      <span style="--step-y: 57px"></span>', '-      <span style="--step-y: 62px"></span>', '-      <span style="--step-y: 50px"></span>', '-      <span style="--step-y: 40px"></span>', '+      <span style="--step-y: 30px"></span>', '-      <span style="--step-y: 10px"></span>', '-              <feColorMatrix in="clouds" type="matrix" values="0 0 0 0 0.86  0 0 0 0 0.62  0 0 0 0 0.24  0 0 0 0.26 0" result="tintedClouds" />', '+              <feColorMatrix in="clouds" type="matrix" values="0 0 0 0 1  0 0 0 0 0.867  0 0 0 0 0.508  0 0 0 0.13 0.13" result="tintedClouds" />', '-            src="./assets/about/portrait-cutout.png"', '+            src="./assets/about/portrait-cutout.png?v=2"', '-            width="784"', '-            height="910"', '+            width="832"', '+            height="966"', '-            src="./assets/about/portrait-cutout.png"', '+            src="./assets/about/portrait-cutout.png?v=2"', '-            width="784"', '-            height="910"', '+            width="832"', '+            height="966"', '-  <script src="./js/main.js?v=24" defer></script>', '+  <!-- Ask-34: ScrollTrigger is NOT bundled in the core file above (js/vendor/gsap.min.js is', '+       3.12.5 core only). Same 3.12.5 release, so plugin and core cannot skew; loads before', '+       main.js and is order-dependent, which is why defer is on all three. -->', '+  <script src="./js/vendor/ScrollTrigger.min.js" defer></script>', '+  <script src="./js/main.js?v=25" defer></script>', ''],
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
                'index.html': ['--step-y', '0.867', 'styles.css?v=67', 'ScrollTrigger.min.js',
                               'main.js?v=25']}[_f]
        _gone = [c for c in _cat if not any(c in l for l in _plus)]
        chk('%s: every contracted edit landed' % _f, not _gone,
            'absent: %s' % _gone if _gone else '%d added line(s)' % len(_plus))
    # inside the git guard: outside one, git hash-object still answers but there is nothing to
    # compare to, and an unguarded equality check then fails for every copy -- a false alarm that
    # trains people to ignore the gate.
    # PLAN_BLOB (a git hash-object of ABOUT-PROPORTIONS-PLAN.md at the Ask-30 undo) was dropped
    # on purpose: it fired the instant the doc recorded a corrected finding (the F7 reversal),
    # i.e. it punished the doc for doing its job, and it shipped a red gate in 46f424e. Content-
    # scoped guards below protect what the undo actually meant. The doc is append-only.
    _pl = (ROOT / 'ABOUT-PROPORTIONS-PLAN.md').read_text(errors='ignore')
    chk('undo: the Ask-30 scope decisions are still recorded in the plan doc',
        'Not doing:' in _pl and 'F4' in _pl and 'main.js?v=24' in _pl,
        'missing one of: Not doing / F4 / main.js?v=24')
    chk('undo: the rejected items stay named as rejected (D2/D3/D4 not silently re-adopted)',
        _pl.count('REJECTED') + _pl.count('rejected') >= 2)
    chk('F7: the portrait finding is recorded as corrected, not left as "no defect"',
        'WRONG — reopened and fixed' in _pl)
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
# substring would be fooled by a later `height: 100%` in the same rule; prop() returns the last
# declaration, which is the one CSS actually applies.
chk('regression: portrait aspect still intrinsic (height is the LAST word, not merely present)',
    prop(rule('.about__portrait-main'), 'height') == 'auto',
    prop(rule('.about__portrait-main'), 'height'))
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
chk('steps: no strip overruns the row (200px since Ask-34; was 80px)',
    tops and max(tops) + 39 <= 200, tops)
# the shape, not just the numbers: strip 3 and strip 10 are the two highs, strip 7 the low
chk('steps: double hump, not a monotone ramp',
    tops != sorted(tops) and tops != sorted(tops, reverse=True)
    and tops.index(min(tops)) == 9 and tops[2] == 6 and tops.index(max(tops)) == 6, tops)
chk('steps: old shipped ramp is gone',
    not re.search(r'--step-y:\s*(63|52|57|62|40)px', HTML), 'ramp values 63/52/57/62/40')
st = rule('.about__steps')
# Ask-34 grew the row 80px -> 200px ON PURPOSE. The check keeps protecting the thing that
# actually matters -- the silhouette anchor (top: -64px) and the 10 equal columns -- and pins the
# new height so a future edit cannot drift it back to 80px and silently reintroduce the +16px
# ceiling that would tear hero through the ridge when the strips rise.
chk('steps: silhouette anchor kept, row grown to 200px for rise travel',
    prop(st, 'top') == '-64px' and prop(st, 'height') == '200px'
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

# ── 13. Ask-34: scroll reveal (GSAP ScrollTrigger) + full-viewport About ──────
import hashlib

ST_PATH = ROOT / 'js/vendor/ScrollTrigger.min.js'
GS_PATH = ROOT / 'js/vendor/gsap.min.js'
chk('ask34: vendored ScrollTrigger is present', ST_PATH.is_file(), str(ST_PATH))
# Pinned by hash because a vendored third-party file is exactly the thing that gets swapped
# silently (a different build, a tampered copy, an older plugin than main.js expects). The core
# is NOT pinned here because it predates this session and is already covered by the deck gates.
ST_SHA = 'ad33c2df9ada8a663c2147357828f980d0b7ca731ef33eb3c6e4f327c3b2cda5'
if ST_PATH.is_file():
    got = hashlib.sha256(ST_PATH.read_bytes()).hexdigest()
    chk('ask34: vendored ScrollTrigger matches the pinned 3.12.5 build from npm', got == ST_SHA,
        got[:16] + '...')
    stv = re.search(r'ScrollTrigger\s+([0-9]+\.[0-9]+\.[0-9]+)', ST_PATH.read_text(errors='ignore'))
    gsv = re.search(r'\bgsap\D{0,20}?([0-9]+\.[0-9]+\.[0-9]+)|GSAP\s+([0-9]+\.[0-9]+\.[0-9]+)',
                    GS_PATH.read_text(errors='ignore'))
    core = (gsv.group(1) or gsv.group(2)) if gsv else None
    chk('ask34: plugin and core are the SAME GSAP version (skew fails silently)',
        stv is not None and core is not None and stv.group(1) == core,
        '%s vs %s' % (stv.group(1) if stv else None, core))
tags = re.findall(r'<script[^>]*src="([^"]+)"[^>]*>', HTML)
order = [t for t in tags if 'gsap.min.js' in t or 'ScrollTrigger.min.js' in t or 'main.js' in t]
chk('ask34: script order is gsap -> ScrollTrigger -> main.js',
    len(order) == 3 and 'gsap.min.js' in order[0] and 'ScrollTrigger' in order[1] and 'main.js' in order[2],
    str(order))
chk('ask34: all three stay deferred (no parser-blocking script added)',
    all('defer' in m for m in re.findall(r'<script[^>]*src="[^"]*(?:gsap|ScrollTrigger|main)[^"]*"[^>]*>', HTML)))
chk('ask34: the plugin is served locally, not from a CDN in the markup',
    not re.search(r'src="https?://[^"]*(?:gsap|ScrollTrigger)', HTML))

ab = rule('.about')
chk('ask34: About fills the viewport via min-height (never height -> no clipping)',
    'min-height: 100vh' in ab and 'min-height: 100svh' in ab
    and re.search(r'(?<![a-z-])height:\s*100svh', ab) is None, prop(ab, 'min-height'))
chk('ask34: vh fallback line comes BEFORE svh (order is the fallback)',
    0 <= ab.find('min-height: 100vh') < ab.find('min-height: 100svh'))
chk('ask34: .about keeps overflow: visible (the -64px horizon and portrait margins need it)',
    prop(ab, 'overflow') == 'visible', prop(ab, 'overflow'))
big = ' '.join(media_blocks('(min-width:861px)'))
chk('ask34: >=861px turns .about into a flex column so the creed band lands on the bottom edge',
    'display: flex' in big and 'flex-direction: column' in big, big[:60])
chk('ask34: the slack goes to .about__inner (centred), not to a fixed spacer',
    re.search(r'\.about__inner\s*\{[^}]*flex:\s*1[^}]*align-content:\s*center', big) is not None)
m860 = ' '.join(media_blocks('(max-width:860px)'))
chk('ask34: <=860px buys the same rise travel (height 44px -> 120px, top still -36px)',
    re.search(r'\.about__steps\s*\{[^}]*top:\s*-36px[^}]*height:\s*120px', m860) is not None,
    'the -36px silhouette anchor or the 120px row changed')
chk('ask34: <=860px keeps the 0.45 --step-y scale (mobile silhouette unchanged)',
    re.search(r'\.about__steps\s+span\s*\{[^}]*calc\(var\(--step-y,\s*40px\)\s*\*\s*0\.45\)', m860) is not None)
chk('ask34: exactly one scroll mechanism -- no competing CSS animation-timeline added',
    'animation-timeline' not in CSST, CSST.count('animation-timeline'))

# the JS itself: bail order is the safety property, so assert it textually
fn = re.search(r'function initAboutReveal\(\)\s*\{(.*?)\n  \}', JST, re.S)
chk('ask34: initAboutReveal exists in main.js', fn is not None)
if fn:
    body = fn.group(1)
    chk('ask34: reduced-motion bail comes BEFORE any gsap write',
        0 <= body.find('prefersReducedMotion()') < body.find('registerPlugin'), 'no bail first')
    chk('ask34: bails when the plugin or core is missing (no half-applied reveal)',
        'window.gsap' in body and 'window.ScrollTrigger' in body and body.count('return') >= 4)
    chk('ask34: registers the plugin', 'registerPlugin' in body)
    chk('ask34: re-measures on refresh (invalidateOnRefresh), so resize cannot stale the travel',
        'invalidateOnRefresh: true' in body)
    chk('ask34: travel comes from getBoundingClientRect, not hard-coded -64/200',
        'getBoundingClientRect' in body and '-64' not in body and '200' not in body,
        'hard-coded constants found' if ('-64' in body or '200' in body) else '')
    chk('ask34: the 40px cap from D4 is in the code', 'Math.min(' in body and '28' in body)
    chk('ask34: animates transform/opacity only (no margin/height/top -> no reflow per scroll frame)',
        not re.search(r'\b(margin|marginTop|height|top|padding)\s*:', body), 'layout prop animated')
    chk('ask34: does not touch the frozen hero deck', '.deck-card' not in body and '.card-deck' not in body)
    chk('ask34: reuses --deck-dur (one clock), not a new magic duration',
        "--deck-dur" in body and 'getPropertyValue' in body)

    # THE gap the first probe round exposed: a scrub is what makes the ridge answer the wheel in
    # both directions. Every other check stayed green when `scrub: 0.6` was replaced by
    # `toggleActions: "play none none reverse"`, i.e. a one-shot -- which looks identical at rest
    # and while scrolling down, and only differs when you scroll back up. Asserted per-trigger
    # block (split on the two gsap calls), because `once: true` is CORRECT on the content reveal
    # and a whole-function substring test cannot tell those two decisions apart.
    hz = re.search(r"gsap\.to\(strips,\s*\{(.*?)\n    \}\);", body, re.S)
    chk('ask34: the ridge is a gsap.to(strips, ...) block the gate can see', hz is not None)
    if hz:
        hz = hz.group(1)
        chk('ask34: the ridge SCRUBS -- reverses on scroll-up (D4), not a one-shot',
            re.search(r'\bscrub:', hz) is not None and 'toggleActions' not in hz
            and 'once: true' not in hz, 'one-shot/toggle instead of scrub')
        chk('ask34: scrub is a NUMBER (0.6s catch-up) -- scrub:true is instant and feels welded',
            re.search(r'scrub:\s*0\.6\b', hz) is not None, re.findall(r'scrub:[^,\n]*', hz))
        chk('ask34: linear ease on the scrub (a non-linear ease on a scrub rubber-bands)',
            "ease: 'none'" in hz)
        chk('ask34: the scrub window is the planned one (top 85% -> top 25%)',
            "start: 'top 85%'" in hz and "end: 'top 25%'" in hz)
    # sliced rather than regex-terminated: the fromTo call is wrapped by an `if (blocks.length)`,
    # so its closing `});` is indented differently from the horizon call's.
    ct = body[body.find('gsap.fromTo('):] if 'gsap.fromTo(' in body else ''
    chk('ask34: the content reveal exists as a gsap.fromTo(...) block the gate can see',
        bool(ct), 'fromTo gone/renamed')
    chk('ask34: the content reveal stays a deliberate one-shot (scroll-up must not re-hide it)',
        'once: true' in ct, 'once:true missing/renamed')
    chk('ask34: the content reveal does NOT scrub (D4: only the ridge is wheel-locked)',
        'scrub' not in ct, 'scrub leaked into the content reveal')
chk('ask34: reveal is wired from bootstrap(), not a new DOMContentLoaded handler',
    'ensureScrollTriggerThen(initAboutReveal)' in JST
    and JST.count("addEventListener('DOMContentLoaded'") == 2, JST.count("addEventListener('DOMContentLoaded'"))
# localStorage already appears in main.js at the branch base (the theme restore), so a blanket ban
# would be false. Two guards instead of one vacuous one: the new function must not mention storage
# at all, and the WHOLE-FILE count must equal the base commit's -- read from git rather than from a
# remembered number, and skipped (with a note, not a pass) where there is no git to ask.
_rb = _git('show', 'c786c99:js/main.js')
chk('ask34: the reveal function itself writes nothing to storage',
    'localStorage' not in (fn.group(1) if fn else ''), 'localStorage inside initAboutReveal')
if _rb:
    chk('ask34: whole-file storage use unchanged vs the branch base',
        nocmt(_rb).count('localStorage') == JST.count('localStorage'),
        'base %d vs now %d' % (nocmt(_rb).count('localStorage'), JST.count('localStorage')))
else:
    notes.append('no git checkout: skipped the base-vs-now storage comparison')
chk('ask34: the executable DOM test ships with the repo',
    (ROOT / 'tests/verify_scroll_reveal.js').is_file())


# ── 14. Ask-37: profile on the bottom edge at 80% height, readable bio copy ─────
big1081 = ' '.join(media_blocks('(min-width:1081px)'))
chk('ask37: the >=1081px block exists (mobile/tablet untouched by construction)',
    bool(big1081))
def mrule(sel, src):
    m = re.search(re.escape(sel) + r'\s*\{([^}]*)\}', src)
    return m.group(1) if m else ''
pers = mrule('.about__persona', big1081)
fig = mrule('.about__portrait', big1081)
inner = mrule('.about__inner', big1081)
chk('ask37: the cluster is 80% of the vertical space, vh fallback before svh',
    re.search(r'width:\s*calc\(80vh\s*\*', pers) is not None
    and re.search(r'width:\s*calc\(80svh\s*\*', pers) is not None
    and pers.find('calc(80vh') < pers.find('calc(80svh'), prop(pers, 'width'))
# 0.8613 is not a taste number: it is the cutout's intrinsic 832/966, so a width-driven box
# cannot silently reintroduce the 1.287x vertical stretch Ask-35 removed.
asp = None
# png_rgba returns (w, h, rows, note) -- w/h are the IHDR's own numbers, so this needs no decode
_pi = png_rgba(ROOT / 'assets/about/portrait-cutout.png')
if _pi:
    asp = _pi[0] / _pi[1]
_c = re.search(r'calc\(80svh\s*\*\s*([0-9.]+)\)', pers)
chk('ask37: the aspect constant equals the asset\u2019s real 832/966 (no re-stretch possible)',
    _c is not None and asp is not None and abs(float(_c.group(1)) - asp) / asp < 0.001,
    '%s vs %.5f' % (_c.group(1) if _c else None, asp or -1))
chk('ask37: bottom is snug on the SECTION edge via -1 x --creed-h (not a magic px)',
    re.sub(r'\s', '', prop(pers, 'margin-bottom') or '') == 'calc(-1*var(--creed-h))',
    prop(pers, 'margin-bottom'))
chk('ask37: the shift is `left`, never `transform` (GSAP owns transform on this element)',
    prop(pers, 'left') == '20%' and 'transform' not in pers, prop(pers, 'left'))
chk('ask37: cluster is above the bio card (3) and the skill deck (4)',
    (prop(pers, 'z-index') or '0').isdigit() and int(prop(pers, 'z-index')) > 4
    and int(prop(rule('.about__bio-card') or '', 'z-index') or 99) < int(prop(pers, 'z-index'))
    and int(prop(rule('.skill-deck') or '', 'z-index') or 99) < int(prop(pers, 'z-index')),
    prop(pers, 'z-index'))
chk('ask37: the figure stops carrying the overlap itself (cluster box owns it)',
    re.sub(r'\s', '', prop(fig, 'margin') or '') == '0' and prop(fig, 'width') == '100%',
    '%s / %s' % (prop(fig, 'width'), prop(fig, 'margin')))
chk('ask37: no-stretch invariant kept after the resize: height still resolves to auto',
    prop(rule('.about__portrait-main'), 'height') == 'auto'
    and prop(rule('.about__portrait-shadow'), 'height') == 'auto',
    '%s / %s' % (prop(rule('.about__portrait-main'), 'height'),
                 prop(rule('.about__portrait-shadow'), 'height')))
chk('ask37: the row stretches at >=1081 so its bottom IS the section edge',
    prop(inner, 'align-content') == 'stretch', prop(inner, 'align-content'))
# Ask-34 must survive below 1081: the centring lives in the >=861 block and is NOT deleted.
chk('ask34 intact: >=861px still centres the row (Ask-37 overrides only >=1081)',
    re.search(r'\.about__inner\s*\{[^}]*align-content:\s*center',
              ' '.join(media_blocks('(min-width:861px)'))) is not None)
chk('ask34 intact: the two centred columns keep align-self: center',
    'align-self: center' in (rule('.about__bio-card') or '')
    and 'align-self: center' in (rule('.skill-deck') or ''))
# the creed-height variable must stay derived, not a frozen 114px
cd_ = rule('.creed') or ''
creed_decl = re.sub(r'\s', '', 'calc(clamp(16px,2.1vw,30px)*2+clamp(18px,4.3vw,56px)*1.08+1px)')
chk('ask37: --creed-h is recomputed from the SAME clamps .creed declares',
    re.sub(r'\s', '', prop(rule('.about'), '--creed-h') or '') == creed_decl
    and 'clamp(16px,2.1vw,30px)' in re.sub(r'\s', '', cd_)
    and '1.08' in re.sub(r'\s', '', cd_ or ''), prop(rule('.about'), '--creed-h'))
chk('ask37: .creed is the LAST child of .about (the bottom edge the anchor needs)',
    HTML.rindex('class="creed"') > HTML.rindex('class="skill-deck"')
    and HTML.rfind('</section>') > HTML.rindex('class="creed"'))
# --copy
bp = re.search(r'\.about__bio p\s*\{([^}]*)\}', CSST)
bpb = bp.group(1) if bp else ''
fc = re.search(r'clamp\(([0-9.]+)px,\s*([0-9.]+)vw,\s*([0-9.]+)px\)', prop(bpb, 'font-size') or '')
chk('ask37: bio font-size is a clamp the gate can read (silence must not pass)',
    fc is not None, prop(bpb, 'font-size'))
if fc:
    lo, ideal, hi = (float(x) for x in fc.groups())
    chk('ask37: bio copy is at standard readable size (floor >=15px, cap >=16px)',
        lo >= 15 and hi >= 16, '%s/%s/%s' % (lo, ideal, hi))
    chk('ask37: the old sub-16 clamp is gone (regression guard)',
        not (lo < 15 or hi < 16), '%s/%s/%s' % (lo, ideal, hi))
    # 0.88vw at the two reference widths must now clear 15px, i.e. the floor binds below
    # ~1200px and the cap above ~1360px -- no viewport renders the old 11px.
    chk('ask37: at 1280 the bio renders >=15px (was 11.3px), and >=16px at 1440',
        max(lo, min(1280 * ideal / 100, hi)) >= 15
        and max(lo, min(1440 * ideal / 100, hi)) >= 16,
        '%.1f / %.1f' % (max(lo, min(1280 * ideal / 100, hi)), max(lo, min(1440 * ideal / 100, hi))))
chk('ask37: line-height stayed a unitless ratio and got no looser than 1.5',
    re.match(r'^[0-9.]+$', (prop(bpb, 'line-height') or 'x')) is not None
    and 1.5 <= float(prop(bpb, 'line-height')) <= 1.7, prop(bpb, 'line-height'))
chk('ask37: the 861-1080 range keeps Ask-34 (no bottom-edge anchor there: two rows)',
    'margin-bottom' not in mrule('.about__persona', ' '.join(media_blocks('(max-width:1080px)')))
    and re.search(r'\.about__portrait\s*\{[^}]*margin-bottom:\s*0',
                  ' '.join(media_blocks('(max-width:1080px)'))) is not None)
# Ask-38 moved the mobile width behind --fig-w, so resolving the token is the honest form of this
# check: the invariant is "still centred, still 74vw/300px", not "still written inline".
_m860p = mrule('.about__portrait', ' '.join(media_blocks('(max-width:860px)')))
chk('ask37: <=860 keeps its stacked centred portrait at 74vw/300px (token-resolved)',
    re.sub(r'\s', '', prop(_m860p, 'margin') or '') == '0auto'
    and re.sub(r'\s', '', prop(_m860p, 'width') or '') in ('min(74vw,300px)', 'var(--fig-w)')
    and re.sub(r'\s', '', (re.findall(r'--fig-w\s*:\s*([^;]+);', CSST) or ['?'])[0]) == 'min(74vw,300px)',
    '%s / %s' % (prop(_m860p, 'width'), prop(_m860p, 'margin')))
chk('ask37: the ghost shadow no longer dips below the flush edge',
    prop(mrule('.about__portrait-shadow', big1081), 'bottom') == '0',
    prop(mrule('.about__portrait-shadow', big1081), 'bottom'))
chk('ask37: no new JS, no new file -- styles-only change (main.js stays v25)',
    refs.get('main.js') == '25' and 'localStorage' not in big1081, str(refs))


# ── 15. Ask-38: mobile -- the profile stands ON the card edge, wordmark tucked in ──
m860b = ' '.join(media_blocks('(max-width:860px)'))
pers860 = mrule('.about__persona', m860b) if m860b else ''
inner860 = mrule('.about__inner', m860b)
hob860 = mrule('.about__hobby', m860b)
fig860 = mrule('.about__portrait', m860b)
chk('ask38: the mobile persona rule exists and gained a `top` (NOT a transform)',
    'top:' in re.sub(r'\s', '', pers860 or '') and 'transform' not in re.sub(r'\s', '', pers860 or ''),
    'transform on this element would be erased by GSAP (see ABOUT-LAYERING-PLAN.md 2.3)')
# the anti-drift core: the drop and the gap must be the SAME token, not two 28px literals
_top = re.search(r'top:\s*([^;]+);', pers860 or '')
_gap = re.search(r'gap:\s*([^;]+);', inner860 or '')
# Ask-38 asserted top == var(--inner-gap). Ask-39 added an overlap on purpose, so the check was
# retargeted to the new composition rather than loosened: still two tokens, still no literals.
chk('ask38+39: the drop is the grid gap plus the overlap token (both named, no literals)',
    _top is not None and _gap is not None
    and re.sub(r'\s', '', _top.group(1)) == 'calc(var(--inner-gap)+var(--profile-overlap))'
    and re.sub(r'\s', '', _gap.group(1)) == 'var(--inner-gap)',
    'top=%s gap=%s' % (_top.group(1) if _top else None, _gap.group(1) if _gap else None))
_po = re.findall(r'--profile-overlap\s*:\s*([0-9.]+)px', CSST)
chk('ask39: --profile-overlap declared exactly once', len(_po) == 1, _po)
chk('ask39: the overlap is real but the ABOUT ME plate stays clear (budget 47px, measured)',
    _po and 0 < float(_po[0]) and 28 + float(_po[0]) <= 47,
    'gap 28 + overlap %s = %s vs 47px of hem-to-plate clearance in image-25.png'
    % (_po[0] if _po else '?', 28 + float(_po[0]) if _po else '?'))
_ig = re.findall(r'--inner-gap\s*:\s*([^;]+);', CSST)
chk('ask38: --inner-gap is declared exactly once, at 28px',
    len(_ig) == 1 and re.sub(r'\s', '', _ig[0]) == '28px', _ig)
# the wordmark anchors on the figure's own centred left edge, using the figure's own token
chk('ask38: the wordmark anchors on --fig-w, not on the measured 153px',
    hob860 and 'var(--fig-w)' in hob860 and '50%' in hob860
    and '153' not in (hob860 or '').replace(' ', ''), prop(hob860, 'left'))
_fw = re.findall(r'--fig-w\s*:\s*([^;]+);', CSST)
chk('ask38: --fig-w declared once and equals the shipped mobile width min(74vw,300px)',
    len(_fw) == 1 and re.sub(r'\s', '', _fw[0]) == 'min(74vw,300px)', _fw)
chk('ask38: the figure reads its width from the same token',
    re.sub(r'\s', '', prop(fig860, 'width') or '') == 'var(--fig-w)', prop(fig860, 'width'))
# Ask-38 must not resize or re-centre the mobile figure, and must not touch Ask-34/37
chk('ask38: the mobile figure is still centred and unchanged in size mechanism',
    re.sub(r'\s', '', prop(fig860, 'margin') or '') == '0auto', prop(fig860, 'margin'))
chk('ask38: min-height:280px and justify-content:center kept (only `top` was added)',
    prop(pers860, 'min-height') == '280px' and prop(pers860, 'justify-content') == 'center')
chk('ask38: 861-1080 untouched by this ask (no top, no hobby override there)',
    'top:' not in re.sub(r'\s', '', mrule('.about__persona', ' '.join(media_blocks('(max-width:1080px)'))) or '')
    and not mrule('.about__hobby', ' '.join(media_blocks('(max-width:1080px)'))))
chk('ask37 intact: the >=1081 block still carries the desktop shift and z-order',
    prop(mrule('.about__persona', big1081), 'left') == '20%'
    and prop(mrule('.about__persona', big1081), 'z-index') == '6')
# the +16px is the annotated inset from image-25.png (line at x=153 vs canvas edge at 137), so
# it is pinned like every other design number here: changing it must be a decision, not a slip.
chk('ask38: the annotated 16px inset is still the one measured off image-25.png',
    re.search(r'\+\s*16px\s*\)', hob860 or '') is not None, prop(hob860, 'left'))
chk('ask38: no section-wide grain crept in with the mobile work (F4 still refused)',
    CSST.count('var(--texture-image)') == 1 and re.search(r'\.about::(before|after)', CSST) is None)
chk('ask38: CSS-only change (main.js still v25, no new script tag)',
    refs.get('main.js') == '25' and len(re.findall(r'<script[^>]*src=', HTML)) == 3, str(refs))


# ── 16. Ask-39: mobile -- she stands INTO the card (and the crop that proved the cache) ──
chk('ask39: the mobile top is expressed through both tokens (no third literal can sneak in)',
    re.sub(r'\s', '', prop(pers860, 'top') or '') == 'calc(var(--inner-gap)+var(--profile-overlap))',
    prop(pers860, 'top'))
chk('ask39: still `top`, never a transform (GSAP owns transform on the persona)',
    'transform' not in re.sub(r'\s', '', pers860 or ''), pers860[:60] if pers860 else '')
# The exact value, not just a range: 12px is what the 47px clearance budget leaves after Ask-38's
# 28px, and a nudge upward has to be a decision that re-checks the plate stays clear.
chk('ask39: the overlap is pinned at 12px (28 + 12 = 40 of the 47px plate clearance)',
    _po and abs(float(_po[0]) - 12) < 0.01, 'overlap=%s' % (_po[0] if _po else None))
# (the first version scanned INSIDE the braces, so it could not see a selector and passed on the
# very probe meant to fail it -- selectors precede `{`, match the prelude instead)
chk('ask39: no dark-theme override was needed and none was added',
    re.search(r"\[data-theme='dark'\][^{]*\.about__persona", CSST) is None,
    re.findall(r"[^\n]*\[data-theme='dark'\][^{]*\.about__persona[^\n]*", CSST))
chk('ask39: the portrait is not re-scaled on mobile (width still exactly --fig-w)',
    re.sub(r'\s', '', prop(fig860, 'width') or '') == 'var(--fig-w)', prop(fig860, 'width'))
# (this replaced a check I first wrote with `or True` on the end, which could never fail)
_beside = media_blocks('(max-width:1080px)') + media_blocks('(min-width:1081px)')
chk('ask39: the overlap token is used in the <=860 block ONLY (861-1080 and >=1081 stay put)',
    bool(_beside) and all('--profile-overlap' not in b.replace(' ', '') for b in _beside)
    and '--profile-overlap' in m860b.replace(' ', ''),
    'blocks checked: %d' % len(_beside))
chk('ask39: CSS-only, refs moved forward (v67 / v25)',
    refs.get('styles.css') == '67' and refs.get('main.js') == '25', str(refs))


ok = sum(1 for _, c, _ in results if c)
for name, cond, detail in results:
    print('%s %-62s %s' % ('PASS' if cond else 'FAIL', name, ('| ' + detail) if detail else ''))
print('\n%d PASS / %d checks' % (ok, len(results)))
for n in notes:
    print('   ' + n)
sys.exit(0 if ok == len(results) else 1)
