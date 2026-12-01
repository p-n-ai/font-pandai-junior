#!/usr/bin/env python3
"""Build the Pandai Junior release from the files in source/.

    python tools/build_pandai_junior.py          # full build
    python tools/build_pandai_junior.py --fast   # no hinting, web fonts or TTC

The starting files are read from source/, or from the folder named in the
PANDAI_JUNIOR_SOURCE environment variable.

Needs Python packages fonttools[woff,unicode], skia-pathops==0.8.0.post2
(0.9.x crashes on macOS 26), numpy and pillow, and the ttfautohint binary.

What it does, per font:
  * rebrands the metadata to Pandai Education (keeping the copyright notice
    the SIL Open Font License requires),
  * renames the "Thin" source to Light (weight 300) and derives Light Italic,
  * rebuilds accented e glyphs on Pandai's own e, and every other accented
    or barred letter on Pandai's own Basic Latin letter,
  * adds missing maths, science, Greek and worksheet characters,
  * adds Jawi, with stroke ends rounded like the Latin letters,
  * converts the solid leftovers in the Dashed and Outline practice faces,
  * makes every contour run the same way round, so accents and letters get
    the same weight on screen,
  * autohints, then writes fonts/ (TTFs and the all-styles TTC), web/ (WOFF2,
    full and school subset, with CSS) and the character data for
    documentation/review/. Only fonts/ and web/ are deleted and recreated;
    source/ is never touched.
"""
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from array import array
from pathlib import Path

import numpy as np
import pathops
from PIL import Image, ImageDraw
from fontTools import subset
from fontTools.merge import Merger
from fontTools.merge import Options as MergeOptions
from fontTools.misc.bezierTools import calcQuadraticArcLength
from fontTools.misc.roundTools import otRound
from fontTools.misc.timeTools import timestampNow
from fontTools.misc.transform import Transform
from fontTools.pens.basePen import BasePen, decomposeQuadraticSegment
from fontTools.pens.statisticsPen import StatisticsPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTCollection, TTFont
from fontTools.ttLib.scaleUpem import scale_upem
from fontTools.ttLib.tables import ttProgram
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(os.environ.get("PANDAI_JUNIOR_SOURCE") or ROOT / "source")  # starting files, never modified
BASE = SRC / "base"             # the nine Latin/Greek/Cyrillic base fonts
FONTS = ROOT / "fonts"          # release TTFs (fonts/ttf/) and the TTC
WEB = ROOT / "web"              # release web fonts (school subset; full/ has everything)
REVIEW = ROOT / "documentation" / "review"

VERSION = "1.001"
YEAR = 2026
FAMILY = "Pandai Junior"
PS_FAMILY = "PandaiJunior"
VENDOR = "PNDI"
MAKER = "Pandai Education"
URL = "https://pandai.org"
DESCRIPTION = ("Pandai Junior is a clear, easy-to-read typeface for Malaysian "
               "school children, for Rumi and Jawi, made by Pandai Education.")
# Required by the SIL Open Font License: the original copyright notices and
# Reserved Font Name declarations must stay with every copy of a Modified Version
# (OFL-FAQ 3.1, 5.10). Latin/Greek/Cyrillic come from SIL's font, Jawi from IBM's.
# By Pandai's choice the copyright field is kept short.
COPYRIGHT = (f"Copyright (c) {YEAR} {MAKER} ({URL}). "
             "Copyright (c) 2004-2025 SIL Global (https://www.sil.org/). "
             "Copyright (c) 2017 IBM Corp.")
LICENSE_DESC = ("This Font Software is licensed under the SIL Open Font License, "
                "Version 1.1. This license is available with a FAQ at: "
                "https://openfontlicense.org")
LICENSE_URL = "https://openfontlicense.org"

ITALIC_ANGLE = 14.0
TAN = math.tan(math.radians(ITALIC_ANGLE))
PIVOT = 250          # y around which upright shapes are slanted
ITALIC_SCALE = 0.98  # italic caps/x-height are ~2% smaller than upright

# (output style, source style, weight class, italic, upright counterpart)
STYLES = [
    ("Light", "Thin", 300, False, None),
    ("Regular", "Regular", 400, False, None),
    ("Medium", "Medium", 500, False, None),
    ("SemiBold", "SemiBold", 600, False, None),
    ("Bold", "Bold", 700, False, None),
    ("Italic", "Italic", 400, True, "Regular"),
    ("MediumItalic", "MediumItalic", 500, True, "Medium"),
    ("SemiBoldItalic", "SemiBoldItalic", 600, True, "SemiBold"),
    ("BoldItalic", "BoldItalic", 700, True, "Bold"),
]
ALL_STYLES = ["Light", "LightItalic", "Regular", "Italic", "Medium", "MediumItalic",
              "SemiBold", "SemiBoldItalic", "Bold", "BoldItalic"]
WEIGHT = {"Light": 300, "Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700}

CW = True  # TrueType outer contours run clockwise (y up)
K = 0.5522847498  # cubic circle constant
ROUND, BUTT = pathops.LineCap.ROUND_CAP, pathops.LineCap.BUTT_CAP
RJOIN, MJOIN = pathops.LineJoin.ROUND_JOIN, pathops.LineJoin.MITER_JOIN

log_lines = []


def log(msg):
    print(msg)
    log_lines.append(msg)


# --------------------------------------------------------------------------
# Path helpers (skia-pathops)
# --------------------------------------------------------------------------

def glyph_path(font, name):
    gs = font.getGlyphSet()
    p = pathops.Path()
    gs[name].draw(pathops.PathPen(p, glyphSet=gs))
    return p


def copy(p):
    return p.transform(1, 0, 0, 1, 0, 0)


def tf(p, a, b, c, d, e, f):
    return p.transform(a, b, c, d, e, f)


def move(p, dx, dy):
    return p.transform(1, 0, 0, 1, dx, dy)


def clean(p):
    q = copy(p)
    q.simplify(fix_winding=True, keep_starting_points=False, clockwise=CW)
    return q


def op(a, b, kind):
    return pathops.op(a, b, kind, fix_winding=True, keep_starting_points=False, clockwise=CW)


def union(*ps):
    out = ps[0]
    for q in ps[1:]:
        out = op(out, q, pathops.PathOp.UNION)
    return clean(out)


def intersect(a, b):
    return op(a, b, pathops.PathOp.INTERSECTION)


def difference(a, b):
    return op(a, b, pathops.PathOp.DIFFERENCE)


def rect(x0, y0, x1, y1):
    p = pathops.Path()
    p.moveTo(x0, y0)
    p.lineTo(x0, y1)
    p.lineTo(x1, y1)
    p.lineTo(x1, y0)
    p.close()
    return p


def polygon(pts):
    p = pathops.Path()
    p.moveTo(*pts[0])
    for pt in pts[1:]:
        p.lineTo(*pt)
    p.close()
    return clean(p)


def centerline(cmds):
    """cmds: ('M',x,y) ('L',x,y) ('C',x1,y1,x2,y2,x,y) ('Z',)"""
    p = pathops.Path()
    for c in cmds:
        if c[0] == "M":
            p.moveTo(c[1], c[2])
        elif c[0] == "L":
            p.lineTo(c[1], c[2])
        elif c[0] == "C":
            p.cubicTo(*c[1:])
        elif c[0] == "Z":
            p.close()
    return p


def stroked(cmds_or_path, width, cap=ROUND, join=RJOIN, miter=4.0):
    p = cmds_or_path if isinstance(cmds_or_path, pathops.Path) else centerline(cmds_or_path)
    p = copy(p)
    p.stroke(width, cap, join, miter)
    p.convertConicsToQuads()
    return clean(p)


def ellipse(cx, cy, rx, ry):
    return centerline([
        ("M", cx + rx, cy),
        ("C", cx + rx, cy + K * ry, cx + K * rx, cy + ry, cx, cy + ry),
        ("C", cx - K * rx, cy + ry, cx - rx, cy + K * ry, cx - rx, cy),
        ("C", cx - rx, cy - K * ry, cx - K * rx, cy - ry, cx, cy - ry),
        ("C", cx + K * rx, cy - ry, cx + rx, cy - K * ry, cx + rx, cy),
        ("Z",),
    ])


def contours(p):
    return [clean(c) for c in p.contours]


def bbox_area(b):
    return (b[2] - b[0]) * (b[3] - b[1])


def to_glyph(p):
    pen = TTGlyphPen(None)
    p.draw(Cu2QuPen(pen, max_err=1.0, reverse_direction=False))
    return pen.glyph()


def alias(font, base):
    pen = TTGlyphPen(font.getGlyphSet())
    pen.addComponent(base, (1, 0, 0, 1, 0, 0))
    return pen.glyph()


def italicize(p):
    """Upright shape -> italic: scale to italic proportions, then slant."""
    s = ITALIC_SCALE
    return p.transform(s, 0, s * TAN, s, -PIVOT * TAN, 0)


# --------------------------------------------------------------------------
# Font helpers
# --------------------------------------------------------------------------

def cmap(font):
    return font.getBestCmap()


def bounds(font, name):
    return glyph_path(font, name).bounds


def adv(font, name):
    return font["hmtx"][name][0]


def metrics(font):
    cm = cmap(font)
    lb = bounds(font, cm[ord("l")])
    minus = bounds(font, cm[0x2212])
    return {
        "xh": bounds(font, cm[ord("x")])[3],
        "cap": bounds(font, cm[ord("H")])[3],
        "asc": lb[3],
        "desc": bounds(font, cm[ord("p")])[1],
        "stem": lb[2] - lb[0],
        "mw": minus[3] - minus[1],
        "axis": (minus[1] + minus[3]) / 2,
        "plus": bounds(font, cm[ord("+")]),
        "o": bounds(font, cm[ord("o")]),
        "O": bounds(font, cm[ord("O")]),
    }


def add_glyph(font, name, glyph, advance, codepoints):
    glyf = font["glyf"]
    if name in glyf.glyphs:
        raise RuntimeError(f"glyph {name} already exists")
    glyf[name] = glyph
    order = font.getGlyphOrder()
    if name not in order:
        order.append(name)
    font.setGlyphOrder(order)
    glyph.recalcBounds(glyf)
    lsb = glyph.xMin if glyph.numberOfContours != 0 and hasattr(glyph, "xMin") else 0
    font["hmtx"][name] = (int(otRound(advance)), int(lsb))
    for t in font["cmap"].tables:
        if t.isUnicode():
            for cp in codepoints:
                if cp <= 0xFFFF or t.format in (12, 13):
                    t.cmap[cp] = name
    if "GDEF" in font and font["GDEF"].table.GlyphClassDef:
        font["GDEF"].table.GlyphClassDef.classDefs[name] = 1


def uni_name(cp):
    return f"uni{cp:04X}"


def fix_winding(font):
    """Make the contours of every glyph run the TrueType way (outer contours
    clockwise). Many of the base and traced letters run the other way while
    their accents do not. Screen renderers that thicken thin strokes (macOS,
    Chrome) work out one direction per glyph, so in a mixed glyph such as
    N + tilde the accent was thinned instead of thickened. Shapes do not
    change: only the order of the points does. Returns how many glyphs were
    turned round."""
    glyf = font["glyf"]
    turned = 0
    for name in font.getGlyphOrder():
        g = glyf[name]
        if g.isComposite() or g.numberOfContours <= 0:
            continue
        coords, ends, flags = g.getCoordinates(glyf)
        pts = list(coords)
        area, s = 0, 0
        for e in ends:
            c = pts[s:e + 1]
            area += sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1]))
            s = e + 1
        if area <= 0:   # clockwise already
            continue
        new_pts, new_flags, s = [], [], 0
        for e in ends:
            new_pts += pts[s:s + 1] + pts[e:s:-1]
            new_flags += list(flags[s:s + 1]) + list(flags[e:s:-1])
            s = e + 1
        g.coordinates = GlyphCoordinates(new_pts)
        g.flags = array("B", new_flags)
        g.program = ttProgram.Program()   # any old hints refer to the old point order
        g.program.fromBytecode(b"")
        turned += 1
    return turned


# --------------------------------------------------------------------------
# 1. Accented e rebuilt on Pandai's new e
# --------------------------------------------------------------------------

def split_contours(g, glyf):
    coords, ends, flags = g.getCoordinates(glyf)
    out, s = [], 0
    for e in ends:
        out.append((list(coords[s:e + 1]), [f & 1 for f in flags[s:e + 1]]))
        s = e + 1
    return out


def make_simple(cons):
    g = Glyph()
    coords, flags, ends = [], [], []
    for cs, fs in cons:
        coords += [(otRound(x), otRound(y)) for x, y in cs]
        flags += fs
        ends.append(len(coords) - 1)
    g.numberOfContours = len(ends)
    g.coordinates = GlyphCoordinates(coords)
    g.flags = array("B", flags)
    g.endPtsOfContours = ends
    g.program = ttProgram.Program()
    g.program.fromBytecode(b"")
    return g


def fix_accented_e(font, style):
    glyf, hmtx = font["glyf"], font["hmtx"]
    cm = cmap(font)
    e_adv = hmtx["e"][0]
    e_cons = split_contours(glyf["e"], glyf)
    eb = bounds(font, "e")
    e_w = eb[2] - eb[0]
    xh = font["OS/2"].sxHeight
    targets = {n for cp, n in cm.items()
               if len(unicodedata.normalize("NFD", chr(cp))) > 1
               and unicodedata.normalize("NFD", chr(cp))[0] == "e"}
    order = font.getGlyphOrder()
    for n in list(targets):
        targets |= {m for m in order if m.startswith(n + ".") and ".sc" not in m}
    fixed, skipped = [], []
    for n in sorted(targets):
        g = glyf[n]
        if g.isComposite() or g.numberOfContours <= 0:
            skipped.append(n)
            continue
        cons = split_contours(g, glyf)
        cand = []
        for i, (cs, _) in enumerate(cons):
            xs = [p[0] for p in cs]
            ys = [p[1] for p in cs]
            if min(ys) >= -60 and max(ys) <= xh + 60 and (max(xs) - min(xs)) > 0.25 * e_w:
                cand.append(i)
        if len(cand) != 2:
            skipped.append(n)
            continue
        g_adv = hmtx[n][0]
        dx = (e_adv - g_adv) / 2
        marks = [([(x + dx, y) for x, y in cs], fs) for i, (cs, fs) in enumerate(cons) if i not in cand]
        ng = make_simple(e_cons + marks)
        glyf[n] = ng
        ng.recalcBounds(glyf)
        hmtx[n] = (e_adv, ng.xMin)
        fixed.append(n)
    log(f"  [{style}] accented e rebuilt on new e: {len(fixed)}; left as is: {', '.join(skipped) or 'none'}")


# --------------------------------------------------------------------------
# 1b. Accented letters rebuilt on Pandai's own letters
# --------------------------------------------------------------------------
# Pandai drew its own a, b, d, e, g, p, t and y (and, in the italics, l and
# u), but the accented letters in the base fonts still carried the old
# shapes: a in à, y in ý, g in ğ and so on looked like a different typeface.
# Every accented letter is rebuilt here as the Basic Latin letter plus the
# accents it already had, moved to sit on the new letter as they sat on the
# old one.

# Accents that sit clear above a letter, in the order they are trusted to
# show what the old letter looked like (the caron last: on d, l and t it is
# an apostrophe that changes the letter's width).
REF_MARKS = "́̀̇̈̂̄̃̆̊̋̌"
OGONEK, CEDILLA, HORN = chr(0x0328), chr(0x0327), chr(0x031B)   # accents joined on to the letter
SAME_SHAPE = 0.001   # shapes that differ by less than this share of their area are the same


def _cons_path(cons):
    p = pathops.Path()
    if cons:
        make_simple(cons).draw(pathops.PathPen(p), None)
    return p


def _area(p):
    return abs(_signed_area(clean(p)))


def _apart(a, b):
    """How different two shapes are: the area in one but not both, as a
    share of the first."""
    return (_area(difference(a, b)) + _area(difference(b, a))) / max(_area(a), 1)


def _split_marks(cons, xh):
    """Contours of an accented letter as (letter, accents). An accent is a
    contour wholly above the middle of the x-height (which also takes the
    dots of i and j) or wholly below the baseline, unless it lies inside
    part of the letter, like the eye of e."""
    def box(coords):
        xs, ys = [x for x, _ in coords], [y for _, y in coords]
        return min(xs), min(ys), max(xs), max(ys)

    def within(pt, poly):   # is a point inside a contour (taken as its polygon of points)?
        x, y = pt[0] + 0.01, pt[1] + 0.013
        hit = False
        for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
            if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
                hit = not hit
        return hit

    boxes = [box(c[0]) for c in cons]
    away = [b[1] >= xh / 2 or b[3] <= -30 for b in boxes]
    body, marks = [], []
    for c, a in zip(cons, away):
        inside = any(not a2 and within(c[0][0], list(c2[0])) for c2, a2 in zip(cons, away))
        (marks if a and not inside else body).append(c)
    return body, marks


def _zone(p, y0, y1):
    """Left and right edge of the part of a shape between two heights."""
    b = intersect(p, rect(-9000, y0, 9000, y1)).bounds
    return b[0], b[2]


def _top_zone(p, xh):
    """Where an accent above is centred: the top third of a short letter,
    or just the tip of the stem of a tall one (so the bar of t is left out)."""
    top = p.bounds[3]
    return _zone(p, top - (0.3 if top <= xh + 80 else 0.12) * top, top + 1)


def _slide_to(shape, body):
    """The sideways shift that best lays `shape` over `body`."""
    sb, bb = shape.bounds, body.bounds

    def miss(dx):
        return _area(difference(move(shape, dx, 0), body))

    starts = {round(bb[0] - sb[0]), round(bb[2] - sb[2]), 0}
    best = min(starts, key=miss)
    for step in (8, 2, 1):
        best = min((best + k * step for k in range(-4, 5)), key=miss)
    return best


def old_letter_shapes(font):
    """The Basic Latin letters as they are drawn inside the accented letters
    of a base font: {letter: (shape, advance)}. Read before anything is
    rebuilt."""
    cm, glyf, xh = cmap(font), font["glyf"], font["OS/2"].sxHeight
    found = {}
    for cp, n in cm.items():
        nfd = unicodedata.normalize("NFD", chr(cp))
        if len(nfd) != 2 or nfd[1] not in REF_MARKS or not (nfd[0].isascii() and nfd[0].isalpha()):
            continue
        g = glyf[n]
        if g.isComposite() or g.numberOfContours <= 0:
            continue
        rank = REF_MARKS.index(nfd[1])
        if nfd[0] in found and found[nfd[0]][0] <= rank:
            continue
        cons = split_contours(g, glyf)
        body, _ = _split_marks(cons, xh)
        if body and len(body) < len(cons):
            found[nfd[0]] = (rank, _cons_path(body), font["hmtx"][n][0])
    return {b: (shape, a) for b, (_, shape, a) in found.items()}


def match_accented_letters(font, style, old):
    glyf, hmtx = font["glyf"], font["hmtx"]
    cm, xh = cmap(font), font["OS/2"].sxHeight
    order = font.getGlyphOrder()
    dotless = {"i": cm.get(0x0131), "j": cm.get(0x0237)}

    def base_glyph(b):
        return dotless.get(b) or cm[ord(b)]

    # Which letters did Pandai redraw?
    redrawn = {}
    for b, (shape, _) in sorted(old.items()):
        bn = base_glyph(b)
        if not glyf[bn].isComposite() and _apart(glyph_path(font, bn), move(shape, _slide_to(shape, glyph_path(font, bn)), 0)) > SAME_SHAPE:
            redrawn[b] = bn
    targets = {}
    for cp, n in sorted(cm.items()):
        nfd = unicodedata.normalize("NFD", chr(cp))
        if len(nfd) > 1 and nfd[0] in redrawn:
            targets.setdefault(n, nfd)
            for m in order:   # the ogonek's alternate shape
                if m == n + ".RetroHook":
                    targets.setdefault(m, nfd)
    done, joined, left = {}, [], []
    for n, nfd in targets.items():
        b, g = nfd[0], glyf[n]
        if g.isComposite() or g.numberOfContours <= 0:
            continue
        bn = redrawn[b]
        new_shape = glyph_path(font, bn)
        old_shape, old_adv = old[b]
        body_cons, marks = _split_marks(split_contours(g, glyf), xh)
        body = _cons_path(body_cons)
        if not len(list(body.contours)):
            left.append(n)
            continue
        if _apart(new_shape, move(body, -_slide_to(new_shape, body), 0)) <= SAME_SHAPE:
            continue   # already on the new letter (the accented e's)
        at = _slide_to(old_shape, body)
        old_at, new_at = move(old_shape, at, 0), move(new_shape, at, 0)
        ob, nb = old_at.bounds, new_at.bounds
        ot, nt = _top_zone(old_at, xh), _top_zone(new_at, xh)
        of, nf = _zone(old_at, ob[1] - 1, ob[1] + 0.25 * xh), _zone(new_at, nb[1] - 1, nb[1] + 0.25 * xh)
        above = ((nt[0] + nt[1]) / 2 - (ot[0] + ot[1]) / 2, nb[3] - ob[3])
        beside = (nt[1] - ot[1], nb[3] - ob[3])   # an apostrophe-caron keeps its gap from the stem
        below = ((nf[0] + nf[1]) / 2 - (of[0] + of[1]) / 2, nb[1] - ob[1])
        moved = []
        for coords, flags in marks:
            xs, ys = [x for x, _ in coords], [y for _, y in coords]
            if max(ys) <= -30:
                dx, dy = below
                near = union(new_at, stroked(new_at, 100, join=RJOIN))   # keep 50 units clear of a new tail
                for _ in range(40):
                    spot = _cons_path([([(x + dx, y + dy) for x, y in coords], flags)])
                    if not len(list(intersect(spot, near).contours)):
                        break
                    dy -= 10
            elif (min(xs) + max(xs)) / 2 > ot[1]:
                dx, dy = beside
            else:
                dx, dy = above
            moved.append(([(x + dx, y + dy) for x, y in coords], flags))
        adv = hmtx[bn][0] + max(0, hmtx[n][0] - old_adv)
        base_cons = [([(x + at, y) for x, y in cs], fs) for cs, fs in split_contours(glyf[bn], glyf)]
        if _apart(old_at, body) <= 0.01:
            ng = make_simple(base_cons + moved)   # the letter and its accents, point for point
        else:
            # An accent joined on to the letter (ogonek, cedilla, horn): cut
            # it off the old letter and hang it on the new one the same way.
            kinds = [m for m in nfd[1:] if m in (OGONEK, CEDILLA, HORN)]
            old_grown = union(old_at, stroked(old_at, 16, join=RJOIN))
            piece = pathops.Path()
            for c in contours(difference(body, old_grown)):
                if abs(_signed_area(c)) > 0.02 * _area(old_at):   # not the slivers
                    c.draw(pathops.PathPen(piece))
            if len(kinds) != 1 or not len(list(piece.contours)):
                left.append(n)
                continue
            horn = kinds[0] == HORN
            if horn:        # hangs from the top right corner
                dx, dy = nt[1] - ot[1], nb[3] - ob[3]
            elif kinds[0] == OGONEK:   # hangs from the right foot
                dx, dy = nf[1] - of[1], nb[1] - ob[1]
            else:           # cedilla: hangs under the middle of the very bottom
                oc, nc = _zone(old_at, ob[1] - 1, ob[1] + 0.1 * xh), _zone(new_at, nb[1] - 1, nb[1] + 0.1 * xh)
                dx, dy = (nc[0] + nc[1]) / 2 - (oc[0] + oc[1]) / 2, nb[1] - ob[1]
            whole, plain = None, len(list(clean(new_at).contours))
            for nudge in range(0, 124, 4):   # move it in until it joins the letter, then a little more
                placed = move(piece, dx - (nudge if horn else 0), dy + (0 if horn else nudge))
                if len(list(union(new_at, placed).contours)) <= plain:
                    placed = move(placed, -12 if horn else 0, 0 if horn else 12)
                    whole = union(new_at, placed)
                    break
            if whole is None:
                left.append(n)
                continue
            for cs, fs in moved:
                whole = union(whole, _cons_path([(cs, fs)]))
            ng = to_glyph(whole)
            joined.append(n)
        glyf[n] = ng
        ng.recalcBounds(glyf)
        hmtx[n] = (adv, ng.xMin)
        done.setdefault(b, []).append(n)
    log(f"  [{style}] accented letters rebuilt on Pandai's own letters: "
        + (", ".join(f"{b} {len(v)}" for b, v in sorted(done.items())) or "none")
        + f"; joined accents refitted: {len(joined)}; left as is: {', '.join(left) or 'none'}")


# Letters that are a Basic Latin letter with a bar through it.
BARRED = {0x0180: "b", 0x0111: "d", 0x01E5: "g", 0x0167: "t", 0x0289: "u", 0x024F: "y"}


def match_barred_letters(font, style, old):
    """đ ŧ ǥ ɏ ƀ ʉ: the Basic Latin letter with the old letter's bar, drawn
    again at the same height and length, centred where it crosses the new
    letter."""
    glyf, hmtx = font["glyf"], font["hmtx"]
    cm, xh = cmap(font), font["OS/2"].sxHeight
    done, left = [], []
    for cp, b in sorted(BARRED.items()):
        n = cm.get(cp)
        if n is None or b not in old or glyf[n].isComposite() or glyf[cm[ord(b)]].isComposite():
            continue
        bn = cm[ord(b)]
        new_shape, (old_shape, old_adv) = glyph_path(font, bn), old[b]
        if _apart(new_shape, move(old_shape, _slide_to(old_shape, new_shape), 0)) <= SAME_SHAPE:
            continue
        body = glyph_path(font, n)
        at = _slide_to(old_shape, body)
        old_at, new_at = move(old_shape, at, 0), move(new_shape, at, 0)
        if _area(difference(old_at, body)) > 0.03 * _area(old_at):
            left.append(n)   # not simply the old letter plus a bar
            continue
        grown = union(old_at, stroked(old_at, 16, join=RJOIN))
        ends = [c.bounds for c in contours(difference(body, grown)) if abs(_signed_area(c)) > 0.003 * _area(old_at)]
        if not ends:
            left.append(n)
            continue
        x0, y0, x1, y1 = (min(e[0] for e in ends), min(e[1] for e in ends),
                          max(e[2] for e in ends), max(e[3] for e in ends))
        if y1 - y0 > 0.3 * xh or x1 - x0 < 2 * (y1 - y0):
            left.append(n)
            continue
        oz, nz = _zone(old_at, y0, y1), _zone(new_at, y0, y1)
        dx = (nz[0] + nz[1]) / 2 - (oz[0] + oz[1]) / 2
        h, cy = (y1 - y0) / 2, (y0 + y1) / 2
        bar = stroked([("M", x0 + h + dx, cy), ("L", x1 - h + dx, cy)], 2 * h)
        ng = to_glyph(union(new_at, bar))
        glyf[n] = ng
        ng.recalcBounds(glyf)
        hmtx[n] = (hmtx[bn][0] + max(0, hmtx[n][0] - old_adv), ng.xMin)
        done.append(n)
    log(f"  [{style}] barred letters rebuilt on Pandai's own letters: {', '.join(done) or 'none'}"
        f"; left as is: {', '.join(left) or 'none'}")


# --------------------------------------------------------------------------
# 2. Missing characters
# --------------------------------------------------------------------------

# Greek and box characters that reuse an existing glyph design unchanged.
ALIASES = {
    0x0391: "A", 0x0392: "B", 0x0395: "E", 0x0396: "Z", 0x0397: "H", 0x0399: "I",
    0x039A: "K", 0x039C: "M", 0x039D: "N", 0x039F: "O", 0x03A1: "P", 0x03A4: "T",
    0x03A5: "Y", 0x03A7: "X",
    0x03A3: 0x01A9,  # Σ  <- Ʃ (same design)
    0x03BF: "o", 0x03B5: 0x025B, 0x03B7: 0x019E, 0x03B9: 0x0269, 0x03BA: 0x0138,
    0x03BD: "v",
}


def stroke_thickness_h(p, x):
    """Thickness of horizontal strokes crossing the vertical line at x."""
    b = p.bounds
    cut = intersect(p, rect(x - 4, b[1] - 10, x + 4, b[3] + 10))
    hs = [c.bounds[3] - c.bounds[1] for c in contours(cut)]
    return max(hs) if hs else 0


def build_upright_shapes(U):
    """Shapes drawn or derived in upright space (from upright font U).
    Returns {codepoint: (path, advance)}."""
    cm = cmap(U)
    m = metrics(U)
    lw = round(m["stem"] * 0.92)
    mw = m["mw"]
    out = {}

    # ∈ ∉ : subset sign plus a middle bar
    sub = glyph_path(U, cm[0x2282])
    sb = sub.bounds
    t_arm = stroke_thickness_h(sub, sb[2] - 60)
    cy = (sb[1] + sb[3]) / 2
    bar = stroked([("M", sb[0] + t_arm / 2, cy), ("L", sb[2] - t_arm / 2, cy)], t_arm)
    out[0x2208] = (union(sub, bar), adv(U, cm[0x2282]))
    out[0x2209] = (union(glyph_path(U, cm[0x2284]), bar), adv(U, cm[0x2284]))

    # ∪ ∩ : subset sign turned a quarter
    cx0, cy0 = (sb[0] + sb[2]) / 2, (sb[1] + sb[3]) / 2
    adv_u = round((sb[3] - sb[1]) + 2 * sb[0])
    for cp, ang in ((0x222A, 90), (0x2229, -90)):
        t = Transform().translate(adv_u / 2, cy0).rotate(math.radians(ang)).translate(-cx0, -cy0)
        out[cp] = (clean(sub.transform(*t)), adv_u)

    # ∝ : infinity with its right loop opened
    inf = glyph_path(U, cm[0x221E])
    ib = inf.bounds
    xcut = ((ib[0] + ib[2]) / 2 + ib[2]) / 2
    out[0x221D] = (intersect(inf, rect(ib[0] - 10, ib[1] - 10, xcut, ib[3] + 10)), round(xcut + 120))

    # ⇌ : right harpoon (barb up) over left harpoon (barb down)
    ar, al = glyph_path(U, cm[0x2192]), glyph_path(U, cm[0x2190])
    rb, lb = ar.bounds, al.bounds
    xs_r = rb[0] + 0.3 * (rb[2] - rb[0])
    xs_l = lb[2] - 0.3 * (lb[2] - lb[0])
    shaft_r = intersect(ar, rect(xs_r - 4, -2000, xs_r + 4, 4000)).bounds
    shaft_l = intersect(al, rect(xs_l - 4, -2000, xs_l + 4, 4000)).bounds
    up = intersect(ar, rect(-500, shaft_r[1], 5000, 5000))
    down = intersect(al, rect(-500, -5000, 5000, shaft_l[3]))
    eq = bounds(U, cm[ord("=")])
    gap = ((eq[3] - eq[1]) - mw) / 2
    out[0x21CC] = (union(move(up, 0, gap), move(down, 0, -gap)), adv(U, cm[0x2192]))

    # ∠ ⊥ : drawn with the weight's operator stroke
    # Sized like a capital so "∠ABC" and "AB ⊥ CD" read as one unit.
    base, top = mw / 2, m["cap"] * 0.9 - mw / 2
    width = m["cap"] * 0.85
    adv_g = round(width + 2 * 130)
    L, R = 130 + mw / 2, 130 + width - mw / 2
    ang_dx = (top - base) / math.tan(math.radians(55))
    out[0x2220] = (stroked([("M", R, base), ("L", L, base), ("L", L + ang_dx, top)], mw),
                   adv_g)
    cxp = adv_g / 2
    out[0x22A5] = (union(stroked([("M", L, base), ("L", R, base)], mw),
                         stroked([("M", cxp, base), ("L", cxp, top)], mw)),
                   adv_g)

    # Λ ∇ ∀ : V, ∆ and A flipped top to bottom
    for cp, src in ((0x039B, cm[ord("V")]), (0x2207, cm[0x2206]), (0x2200, cm[ord("A")])):
        p = glyph_path(U, src)
        b = p.bounds
        out[cp] = (clean(tf(p, 1, 0, 0, -1, 0, b[1] + b[3])), adv(U, src))

    # Φ : stem plus oval
    Ob = m["O"]
    adv_O = adv(U, cm[ord("O")])
    cx = adv_O / 2
    cap = m["cap"]
    rx = 0.9 * (Ob[2] - Ob[0]) / 2 - lw / 2
    ry = 0.33 * cap - lw / 2
    out[0x03A6] = (union(stroked([("M", cx, 0), ("L", cx, cap)], m["stem"], cap=BUTT),
                         stroked(ellipse(cx, cap / 2, rx, ry), lw)), adv_O)

    # υ : u-shaped bowl
    ob, adv_o = m["o"], adv(U, cm[ord("o")])
    xh = m["xh"]
    L, R = ob[0] + lw / 2, ob[2] - lw / 2
    cxo = (L + R) / 2
    r = (R - L) / 2
    yb = ob[1] + lw / 2
    ytop = xh - lw / 2
    out[0x03C5] = (stroked([
        ("M", L, ytop), ("L", L, yb + r),
        ("C", L, yb + r - K * r, cxo - K * r, yb, cxo, yb),
        ("C", cxo + K * r, yb, R, yb + r - K * r, R, yb + r),
        ("L", R, ytop)], lw), adv_o)

    # ψ : wider υ bowl with a stem from descender to ascender
    adv_p = round(adv_o * 1.18)
    L2, R2 = ob[0] + lw / 2, adv_p - (adv_o - ob[2]) - lw / 2
    c2 = (L2 + R2) / 2
    r2 = (R2 - L2) / 2
    bowl_top = xh - lw / 2
    bowl = stroked([
        ("M", L2, bowl_top), ("L", L2, max(yb + r2, bowl_top - 1)),
        ("C", L2, yb + r2 - K * r2, c2 - K * r2, yb, c2, yb),
        ("C", c2 + K * r2, yb, R2, yb + r2 - K * r2, R2, yb + r2),
        ("L", R2, bowl_top)], lw)
    stem = stroked([("M", c2, m["desc"] + lw / 2), ("L", c2, m["asc"] - lw / 2)], lw)
    out[0x03C8] = (union(bowl, stem), adv_p)

    # ζ ξ ς : drawn monoline with the letter stroke
    d = m["desc"]
    adv_z = round(0.82 * adv_o)
    L, R = 70 + lw / 2, adv_z - 60 - lw / 2
    W = R - L
    cxz = (L + R) / 2
    top = m["asc"] - 60 - lw / 2
    yb = lw / 2 + ob[1] + 20
    yd = 0.52 * d
    out[0x03B6] = (stroked([
        ("M", L + 0.12 * W, top), ("L", R, top),
        ("C", R - 0.30 * W, top - 0.18 * top, L, 0.62 * xh, L, 0.30 * xh),
        ("C", L, 0.08 * xh, L + 0.25 * W, yb, cxz + 0.05 * W, yb),
        ("C", R + 0.02 * W, yb, R + 0.02 * W, 0.30 * d, R - 0.25 * W, yd)], lw), adv_z)

    k = 0.55
    S = (cxz + 0.10 * W, top)
    UL = (L + 0.10 * W, top - 0.28 * (top - xh) - 0.12 * xh)
    WP = (cxz + 0.12 * W, xh + 0.05 * xh)
    LL = (L, 0.48 * xh)
    BT = (cxz + 0.08 * W, yb)
    xi = union(
        stroked([("M", L + 0.16 * W, top), ("L", R - 0.02 * W, top)], lw),
        stroked([
            ("M", *S),
            ("C", S[0] - k * abs(S[0] - UL[0]) * 1.4, S[1], UL[0], UL[1] + k * abs(S[1] - UL[1]), *UL),
            ("C", UL[0], UL[1] - k * abs(UL[1] - WP[1]), WP[0] - k * abs(WP[0] - UL[0]), WP[1], *WP),
            ("C", WP[0] - k * abs(WP[0] - LL[0]) * 1.3, WP[1], LL[0], LL[1] + k * abs(WP[1] - LL[1]), *LL),
            ("C", LL[0], LL[1] - k * abs(LL[1] - BT[1]), BT[0] - k * abs(BT[0] - LL[0]), BT[1], *BT),
            ("C", R + 0.02 * W, BT[1], R + 0.02 * W, 0.30 * d, R - 0.25 * W, yd)], lw))
    out[0x03BE] = (xi, adv_z)

    cb = bounds(U, cm[ord("c")])
    adv_c = adv(U, cm[ord("c")])
    L, R = cb[0] + lw / 2, cb[2] - lw / 2
    W = R - L
    cxc = (L + R) / 2
    t0 = (R - 0.02 * W, xh - 0.22 * xh)
    tp = (cxc + 0.05 * W, xh - lw / 2 - ob[1])
    lp = (L, 0.48 * xh)
    bt = (cxc + 0.12 * W, yb)
    out[0x03C2] = (stroked([
        ("M", *t0),
        ("C", R - 0.12 * W, tp[1], tp[0] + 0.25 * W, tp[1], *tp),
        ("C", tp[0] - k * (tp[0] - L), tp[1], L, lp[1] + k * (tp[1] - lp[1]), *lp),
        ("C", L, lp[1] - k * (lp[1] - bt[1]), bt[0] - k * (bt[0] - L), bt[1], *bt),
        ("C", R + 0.04 * W, bt[1], R + 0.04 * W, 0.28 * d, R - 0.30 * W, 0.50 * d)], lw), adv_c)
    return out


def build_same_font_shapes(F, italic):
    """Shapes built from F's own glyphs (already slanted in italics)."""
    cm = cmap(F)
    out = {}
    # ● : filled circle
    for cp, src in ((0x25CF, 0x25CB),):
        p = glyph_path(F, cm[src])
        outer = max(contours(p), key=lambda c: bbox_area(c.bounds))
        out[cp] = (outer, adv(F, cm[src]))
    # ✔ ✘ : heavier tick and cross
    e = 45
    for cp, src in ((0x2714, 0x2713), (0x2718, 0x2717)):
        p = glyph_path(F, cm[src])
        heavy = union(p, stroked(p, 2 * e, join=RJOIN))
        out[cp] = (move(heavy, e, 0), adv(F, cm[src]) + 2 * e)
    # τ : t cut at the top of its crossbar
    t = glyph_path(F, cm[ord("t")])
    out[0x03C4] = (intersect(t, rect(-3000, -3000, 5000, F["OS/2"].sxHeight)), adv(F, cm[ord("t")]))
    # ℃
    deg, C = cm[0x00B0], cm[ord("C")]
    shift = adv(F, deg) - 30
    out[0x2103] = (union(glyph_path(F, deg), move(glyph_path(F, C), shift, 0)), shift + adv(F, C))
    # ∶ : colon raised to the maths axis
    col = glyph_path(F, cm[ord(":")])
    cb = col.bounds
    mb = bounds(F, cm[0x2212])
    dy = (mb[1] + mb[3]) / 2 - (cb[1] + cb[3]) / 2
    out[0x2236] = (move(col, dy * TAN if italic else 0, dy), adv(F, cm[ord(":")]))
    # ∛ : radical with a small 3
    rad = glyph_path(F, cm[0x221A])
    rb = rad.bounds
    tick = intersect(rad, rect(rb[0] - 10, -100, rb[0] + 0.22 * (rb[2] - rb[0]), rb[3] + 10)).bounds
    three = tf(glyph_path(F, cm[0x00B3]), 0.9, 0, 0, 0.9, 0, 0)
    tb = three.bounds
    ty = tick[3] + 70 - tb[1]
    tx = tick[0] + 10 - tb[0]
    out[0x221B] = (union(rad, move(three, tx, ty)), adv(F, cm[0x221A]))
    return out


def build_dingbats(U):
    """□ ■ △ ★ ☆ — never slanted ☐ ✓ ✗.

    □ ■ △ are digit height and sit on the baseline so "□ + 3 = 5" and
    "△ABC" read well; their stroke follows the weight's maths operators."""
    cm = cmap(U)
    m = metrics(U)
    mw = m["mw"]
    side = round(m["cap"] * 0.92)
    sb = 120
    a_big = side + 2 * sb
    out = {}
    outer = rect(sb, 0, sb + side, side)
    out[0x25A1] = (difference(outer, rect(sb + mw, mw, sb + side - mw, side - mw)), a_big)
    out[0x25A0] = (clean(outer), a_big)
    s = side * 1.1
    h = s * math.sqrt(3) / 2
    cx = a_big / 2
    tri = [(cx - s / 2, 0), (cx, h), (cx + s / 2, 0)]
    r_in = s / (2 * math.sqrt(3))
    gx, gy = cx, r_in
    f = (r_in - mw) / r_in
    tri_in = [(gx + (x - gx) * f, gy + (y - gy) * f) for x, y in tri]
    out[0x25B3] = (difference(polygon(tri), polygon(tri_in)), round(s + 2 * sb))

    box = bounds(U, cm[0x2610])
    inner = min((c.bounds for c in contours(glyph_path(U, cm[0x2610]))), key=bbox_area)
    dw = inner[0] - box[0]
    a = adv(U, cm[0x2610])
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    R = 560
    rr = R * 0.382
    yc = cy - (R - R * math.cos(math.radians(36))) / 2
    pts = []
    for i in range(10):
        ang = math.radians(90 + 36 * i)
        rad = R if i % 2 == 0 else rr
        pts.append((cx + rad * math.cos(ang), yc + rad * math.sin(ang)))
    star = polygon(pts)
    out[0x2605] = (star, a)
    out[0x2606] = (intersect(star, stroked(star, 2 * dw, join=MJOIN, miter=6)), a)
    return out


def add_missing(font, style, italic, upright_src):
    cm = cmap(font)
    added = []
    for cp, base in ALIASES.items():
        if cp in cm:
            continue
        bname = cm[ord(base)] if isinstance(base, str) else cm[base]
        add_glyph(font, uni_name(cp), alias(font, bname), adv(font, bname), [cp])
        added.append(cp)
    shapes = build_upright_shapes(upright_src)
    if italic:
        shapes = {cp: (italicize(p), a * ITALIC_SCALE) for cp, (p, a) in shapes.items()}
    shapes.update(build_same_font_shapes(font, italic))
    shapes.update(build_dingbats(upright_src))
    for cp, (p, a) in sorted(shapes.items()):
        if cp in cmap(font):
            continue
        add_glyph(font, uni_name(cp), to_glyph(p), a, [cp])
        added.append(cp)
    log(f"  [{style}] added {len(added)} characters")
    return added


# --------------------------------------------------------------------------
# 3. Light Italic, slanted from Light
# --------------------------------------------------------------------------

def unslanted_glyphs(reg, ita):
    """Glyphs keeps upright in its italics (boxes, ticks, ...)."""
    same = set()
    rg, ig = reg["glyf"], ita["glyf"]
    for n in reg.getGlyphOrder():
        if n not in ig.glyphs:
            continue
        a, b = rg[n], ig[n]
        if a.isComposite() or b.isComposite() or a.numberOfContours <= 0:
            continue
        if (a.numberOfContours == b.numberOfContours
                and list(a.getCoordinates(rg)[0]) == list(b.getCoordinates(ig)[0])):
            same.add(n)
    return same


def mat_mul(m1, m2):
    a1, b1, c1, d1 = m1
    a2, b2, c2, d2 = m2
    return (a1 * a2 + c1 * b2, b1 * a2 + d1 * b2, a1 * c2 + c1 * d2, b1 * c2 + d1 * d2)


def make_light_italic(light, unslanted):
    f = light
    glyf = f["glyf"]
    S = (1, 0, TAN, 1)
    S_inv = (1, 0, -TAN, 1)
    c = (-PIVOT * TAN, 0)
    order = f.getGlyphOrder()
    for n in order:
        g = glyf[n]
        if n in unslanted:
            continue
        if g.isComposite():
            for comp in g.components:
                base_sheared = comp.glyphName not in unslanted
                if hasattr(comp, "transform"):
                    (a, b), (cc, d) = comp.transform
                    M = (a, b, cc, d)
                else:
                    M = (1, 0, 0, 1)
                ox, oy = comp.x, comp.y
                So = (ox + oy * TAN, oy)
                if base_sheared:
                    M2 = mat_mul(mat_mul(S, M), S_inv)
                    Mc = (M2[0] * c[0] + M2[2] * c[1], M2[1] * c[0] + M2[3] * c[1])
                    off = (So[0] + c[0] - Mc[0], So[1] + c[1] - Mc[1])
                else:
                    M2 = mat_mul(S, M)
                    off = (So[0] + c[0], So[1] + c[1])
                comp.x, comp.y = otRound(off[0]), otRound(off[1])
                if any(abs(v - w) > 1e-6 for v, w in zip(M2, (1, 0, 0, 1))):
                    comp.transform = [[M2[0], M2[1]], [M2[2], M2[3]]]
                elif hasattr(comp, "transform"):
                    del comp.transform
        elif g.numberOfContours > 0:
            g.coordinates = GlyphCoordinates(
                [(otRound(x + (y - PIVOT) * TAN), y) for x, y in g.coordinates])
    for n in order:
        g = glyf[n]
        g.recalcBounds(glyf)
        a = f["hmtx"][n][0]
        f["hmtx"][n] = (a, g.xMin if g.numberOfContours != 0 and hasattr(g, "xMin") else 0)

    # Slant mark/cursive anchors the same way, and vertical placements.
    def fix_anchor(an):
        if an is not None:
            an.XCoordinate = otRound(an.XCoordinate + (an.YCoordinate - PIVOT) * TAN)

    def fix_value(v):
        """Returns True when an XPlacement had to be added."""
        if v is not None and getattr(v, "YPlacement", 0):
            had = hasattr(v, "XPlacement")
            v.XPlacement = otRound(getattr(v, "XPlacement", 0) + v.YPlacement * TAN)
            return not had
        return False

    gpos = f["GPOS"].table
    for lk in gpos.LookupList.Lookup:
        for st in lk.SubTable:
            t = st.ExtSubTable if lk.LookupType == 9 else st
            lt = t.LookupType if lk.LookupType == 9 else lk.LookupType
            if lt == 1:
                vals = t.Value if isinstance(t.Value, list) else [t.Value]
                if any([fix_value(v) for v in vals]):
                    t.ValueFormat |= 0x0001
            elif lt == 2:
                if t.Format == 1:
                    pairs = [pvr for ps in t.PairSet for pvr in ps.PairValueRecord]
                else:
                    pairs = [c2 for c1 in t.Class1Record for c2 in c1.Class2Record]
                for pv in pairs:
                    if fix_value(getattr(pv, "Value1", None)):
                        t.ValueFormat1 |= 0x0001
                    if fix_value(getattr(pv, "Value2", None)):
                        t.ValueFormat2 |= 0x0001
            elif lt == 3:
                for rec in t.EntryExitRecord:
                    fix_anchor(rec.EntryAnchor)
                    fix_anchor(rec.ExitAnchor)
            elif lt == 4:
                for rec in t.MarkArray.MarkRecord:
                    fix_anchor(rec.MarkAnchor)
                for rec in t.BaseArray.BaseRecord:
                    for an in rec.BaseAnchor:
                        fix_anchor(an)
            elif lt == 6:
                for rec in t.Mark1Array.MarkRecord:
                    fix_anchor(rec.MarkAnchor)
                for rec in t.Mark2Array.Mark2Record:
                    for an in rec.Mark2Anchor:
                        fix_anchor(an)
            elif lt == 5:
                for rec in t.MarkArray.MarkRecord:
                    fix_anchor(rec.MarkAnchor)
                for lig in t.LigatureArray.LigatureAttach:
                    for comp in lig.ComponentRecord:
                        for an in comp.LigatureAnchor:
                            fix_anchor(an)
    f["post"].italicAngle = -ITALIC_ANGLE
    f["hhea"].caretSlopeRise = 2048
    f["hhea"].caretSlopeRun = 511
    return f


# --------------------------------------------------------------------------
# 4. Metadata
# --------------------------------------------------------------------------

def style_parts(style):
    italic = style.endswith("Italic")
    weight = style[:-6] if italic else style
    if weight == "":
        weight = "Regular"
    return weight, italic


def set_metadata(font, style, family=FAMILY, ps_family=PS_FAMILY, description=DESCRIPTION):
    weight, italic = style_parts(style)
    ribbi = weight in ("Regular", "Bold")
    if ribbi:
        fam, sub = family, ("Bold " if weight == "Bold" else "") + ("Italic" if italic else "")
        sub = sub.strip() or "Regular"
        typo_fam, typo_sub = None, None
    else:
        fam, sub = f"{family} {weight}", "Italic" if italic else "Regular"
        typo_fam, typo_sub = family, f"{weight} Italic" if italic else weight
    full_sub = typo_sub if typo_sub else sub
    full = f"{family} {full_sub}"
    ps = f"{ps_family}-{style}"

    name = font["name"]
    name.names = [r for r in name.names if r.nameID >= 256]
    for nid, val in [(0, COPYRIGHT), (1, fam), (2, sub), (3, f"{VERSION};{VENDOR};{ps}"),
                     (4, full), (5, f"Version {VERSION}"), (6, ps), (8, MAKER), (9, MAKER),
                     (10, description), (11, URL), (12, URL), (13, LICENSE_DESC), (14, LICENSE_URL)]:
        name.setName(val, nid, 3, 1, 0x409)
    if typo_fam:
        name.setName(typo_fam, 16, 3, 1, 0x409)
        name.setName(typo_sub, 17, 3, 1, 0x409)

    os2 = font["OS/2"]
    os2.achVendID = VENDOR
    os2.usWeightClass = WEIGHT[weight]
    sel = 1 << 7  # USE_TYPO_METRICS
    if italic:
        sel |= 1
    if weight == "Bold":
        sel |= 1 << 5
    if not italic and weight != "Bold":
        sel |= 1 << 6
    os2.fsSelection = sel
    head = font["head"]
    head.macStyle = (1 if weight == "Bold" else 0) | (2 if italic else 0)
    head.fontRevision = float(VERSION)
    head.created = timestampNow()
    font["post"].italicAngle = -ITALIC_ANGLE if italic else 0.0
    for tag in ("Silt", "DSIG"):
        if tag in font:
            del font[tag]
    os2.recalcAvgCharWidth(font)
    os2.recalcUnicodeRanges(font)
    if hasattr(os2, "recalcCodePageRanges"):
        os2.recalcCodePageRanges(font)


# --------------------------------------------------------------------------
# 5. Jawi, from a typeface by IBM Corp.
# --------------------------------------------------------------------------

JAWI_DIR = SRC / "jawi"
ARABIC_UNICODES = "U+0600-06FF,U+0750-077F,U+08A0-08FF,U+FB50-FDFF,U+FE70-FEFF"
# Font alef (740 units of 1000) is made as tall as Pandai's l (1485 of 2048).
JAWI_UPEM = round(1000 * 1485 / 740)
# Pandai weight -> (Font weight with the closest stroke, extra units per side).
# Stems after scaling: Light 106, Medium 187, SemiBold 215, Bold 241;
# Pandai Light 105, Regular 185, Medium 216, SemiBold 249, Bold 280.
JAWI_FOR = {
    "Light": ("Light", 0),
    "Regular": ("Medium", 0),
    "Medium": ("SemiBold", 0),
    "SemiBold": ("Bold", 0),
    "Bold": ("Bold", 20),
}


def _quad_at(p0, c, p1, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * c[0] + t * t * p1[0], u * u * p0[1] + 2 * u * t * c[1] + t * t * p1[1])


def _quad_tan(p0, c, p1, t):
    v = ((1 - t) * (c[0] - p0[0]) + t * (p1[0] - c[0]), (1 - t) * (c[1] - p0[1]) + t * (p1[1] - c[1]))
    if math.hypot(*v) < 1e-6:
        v = (p1[0] - p0[0], p1[1] - p0[1])
    return v


def _quad_sub(p0, c, p1, t0, t1):
    mid = tuple((1 - t0) * (1 - t1) * a + ((1 - t0) * t1 + t0 * (1 - t1)) * b + t0 * t1 * d
                for a, b, d in zip(p0, c, p1))
    return _quad_at(p0, c, p1, t0), mid, _quad_at(p0, c, p1, t1)


def _unit(v):
    n = math.hypot(*v) or 1.0
    return v[0] / n, v[1] / n


class _Seg:
    """One line or quadratic curve of a contour."""

    def __init__(self, *pts):
        self.pts = pts
        self.length = math.dist(*pts) if len(pts) == 2 else calcQuadraticArcLength(*pts)

    def t_at(self, d):
        """Parameter at distance d from the start."""
        if self.length <= 0:
            return 0.0
        d = max(0.0, min(self.length, d))
        if len(self.pts) == 2:
            return d / self.length
        lo, hi = 0.0, 1.0
        for _ in range(24):
            mid = (lo + hi) / 2
            if calcQuadraticArcLength(*_quad_sub(*self.pts, 0, mid)) < d:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def point(self, t):
        if len(self.pts) == 2:
            (ax, ay), (bx, by) = self.pts
            return ax + (bx - ax) * t, ay + (by - ay) * t
        return _quad_at(*self.pts, t)

    def tangent(self, t):
        if len(self.pts) == 2:
            (ax, ay), (bx, by) = self.pts
            return _unit((bx - ax, by - ay))
        return _unit(_quad_tan(*self.pts, t))


def _contour_segs(contour):
    """A pathops contour as a closed list of _Seg (lines merged when they
    run on in a straight line, so a stroke end is one edge)."""
    segs, start, cur = [], None, None
    for kind, pts in contour.segments:
        if kind == "moveTo":
            start = cur = pts[0]
        elif kind == "lineTo":
            segs.append(_Seg(cur, pts[0]))
            cur = pts[0]
        elif kind == "qCurveTo":
            if cur is None or pts[-1] is None:   # a contour with no on-curve point
                return None
            for c, e in decomposeQuadraticSegment(pts):
                segs.append(_Seg(cur, c, e))
                cur = e
        elif kind == "curveTo":
            return None
    if start is None:
        return None
    if math.dist(cur, start) > 0.01:
        segs.append(_Seg(cur, start))
    segs = [s for s in segs if s.length > 0.01]
    out = []
    for s in segs:
        if out and len(s.pts) == 2 and len(out[-1].pts) == 2:
            u, v = out[-1].tangent(1), s.tangent(0)
            if abs(u[0] * v[1] - u[1] * v[0]) < 0.035 and u[0] * v[0] + u[1] * v[1] > 0:
                out[-1] = _Seg(out[-1].pts[0], s.pts[1])
                continue
        out.append(s)
    return out if len(out) >= 2 else None


ROUND_MIN_TURN = math.radians(20)   # gentler bends are left alone


def round_corners(path, radius, keep=()):
    """Round every corner that sticks out of a shape, as a round-nib pen
    would: a stroke cut off flat ends in a half circle, and the outside of
    a sharp bend becomes a curve of up to `radius`. Corners that point into
    the shape stay sharp. `keep` lists (x, y0, y1) upright edges that must
    stay flat: the edges where one Arabic letter joins the next.
    Outer contours must be clockwise. Returns (path, edges kept)."""
    out = pathops.Path()
    kept = 0
    for contour in path.contours:
        segs = _contour_segs(contour)
        if segs is None:
            contour.draw(pathops.PathPen(out))
            continue
        n = len(segs)
        flat = [False] * n
        for i, s in enumerate(segs):
            if len(s.pts) == 2 and abs(s.pts[0][0] - s.pts[1][0]) <= 2:
                y0, y1 = sorted((s.pts[0][1], s.pts[1][1]))
                if any(abs(s.pts[0][0] - kx) <= 3 and abs(y0 - ky0) <= 4 and abs(y1 - ky1) <= 4
                       for kx, ky0, ky1 in keep):
                    flat[i] = True
                    kept += 1
        # w[i]: tan(half the turn) at the corner where segs[i] starts; 0 = leave sharp
        w = [0.0] * n
        for i in range(n):
            if flat[i] or flat[i - 1]:
                continue
            u, v = segs[i - 1].tangent(1), segs[i].tangent(0)
            cross, dotp = u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1]
            turn = math.atan2(abs(cross), dotp)
            if cross < 0 and turn >= ROUND_MIN_TURN:   # a right turn sticks out
                w[i] = math.tan(min(turn, math.radians(170)) / 2)
        # How much of each edge each corner may use: two corners share the
        # edge between them so that their curves meet in one smooth end.
        room_start, room_end = [0.0] * n, [0.0] * n
        for i, s in enumerate(segs):
            a, b = w[i], w[(i + 1) % n]
            reach = s.length if len(s.pts) == 2 else 0.6 * s.length
            if a and b:
                room_start[i], room_end[i] = s.length * a / (a + b), s.length * b / (a + b)
            elif a:
                room_start[i] = reach
            elif b:
                room_end[i] = reach
        cut_start, cut_end = [0.0] * n, [0.0] * n   # length trimmed off each end of each edge
        for i in range(n):
            if not w[i]:
                continue
            r = min(radius, room_end[i - 1] / w[i], room_start[i] / w[i])
            if r < 2:
                w[i] = 0.0
                continue
            cut_end[i - 1] = cut_start[i] = r * w[i]
        pen_started = False
        for i, s in enumerate(segs):
            prev = segs[i - 1]
            ta = prev.t_at(prev.length - cut_end[i - 1])
            A, ua = prev.point(ta), prev.tangent(ta)
            tb = s.t_at(cut_start[i])
            B, vb = s.point(tb), s.tangent(tb)
            if not pen_started:
                out.moveTo(*A)
                pen_started = True
            if w[i]:
                cross = ua[0] * vb[1] - ua[1] * vb[0]
                turn = math.atan2(abs(cross), ua[0] * vb[0] + ua[1] * vb[1])
                c1 = c2 = None
                if abs(cross) > 1e-6:
                    # where the two tangent lines meet
                    la = ((B[0] - A[0]) * vb[1] - (B[1] - A[1]) * vb[0]) / cross
                    lb = (ua[0] * (B[1] - A[1]) - ua[1] * (B[0] - A[0])) / cross
                    if la > 0 and lb > 0:
                        k = (4 / 3) * math.tan(turn / 4) / math.tan(turn / 2)
                        c1 = (A[0] + ua[0] * la * k, A[1] + ua[1] * la * k)
                        c2 = (B[0] - vb[0] * lb * k, B[1] - vb[1] * lb * k)
                if c1 is None:
                    out.lineTo(*B)
                else:
                    out.cubicTo(*c1, *c2, *B)
            te = s.t_at(s.length - cut_end[i])
            if te - tb > 1e-4:
                if len(s.pts) == 2:
                    out.lineTo(*s.point(te))
                else:
                    _, c, e = _quad_sub(*s.pts, tb, te)
                    out.quadTo(*c, *e)
        out.close()
    return out, kept


def _upright_edges(path):
    """(x, y0, y1) of the upright straight edges of a shape, left to right."""
    out = []
    for contour in path.contours:
        for s in _contour_segs(contour) or []:
            if len(s.pts) == 2 and abs(s.pts[0][0] - s.pts[1][0]) <= 2 and s.length > 20:
                out.append((s.pts[0][0], *sorted((s.pts[0][1], s.pts[1][1]))))
    return sorted(out)


def round_jawi(font):
    """Round the stroke ends and dots of the Jawi letters, which are cut off
    flat in IBM's design, so they match Pandai Junior's round-ended Latin
    letters. The edges where letters join are left flat so joins still meet;
    they are found from the tatweel (ـ), which is nothing but a join."""
    glyf, hmtx = font["glyf"], font["hmtx"]
    kashida = font.getBestCmap()[0x0640]
    edges = _upright_edges(clean(glyph_path(font, kashida)))
    (lx, ly0, ly1), (rx, ry0, ry1) = edges[0], edges[-1]
    k_adv = hmtx[kashida][0]
    radius = ly1 - ly0   # the height of the join is the thickness of a stroke
    done = joins = 0
    for n in font.getGlyphOrder():
        g = glyf[n]
        if g.isComposite() or g.numberOfContours <= 0 or n == ".notdef":
            continue
        a = hmtx[n][0]
        keep = [(lx, ly0, ly1), (rx - k_adv + a, ry0, ry1)] if a else []
        p, kept = round_corners(clean(glyph_path(font, n)), radius, keep)
        ng = to_glyph(p)
        glyf[n] = ng
        ng.recalcBounds(glyf)
        hmtx[n] = (a, ng.xMin)
        done += 1
        joins += kept
    return done, joins


def embolden(font, units, join=MJOIN):
    """Thicken every outline by `units` on each side; advances stay the same
    so Arabic joins still meet."""
    glyf = font["glyf"]
    gs = font.getGlyphSet()
    for n in font.getGlyphOrder():
        g = glyf[n]
        if g.isComposite() or g.numberOfContours <= 0:
            continue
        p = pathops.Path()
        gs[n].draw(pathops.PathPen(p, glyphSet=gs))
        heavy = union(p, stroked(p, 2 * units, join=join, miter=2.0))
        ng = to_glyph(heavy)
        glyf[n] = ng
        ng.recalcBounds(glyf)
        font["hmtx"][n] = (font["hmtx"][n][0], ng.xMin)


# Letters IBM's font draws only alone and at the end of a word, so at the
# start or in the middle of a word they showed their isolated shape, unjoined.
# There they are a tooth with three dots below, the same shape as peh (پ),
# so they borrow peh's forms: nya (ڽ), whose dots move below the line when
# another letter follows (Unicode joining group NYA), and ۑ.
JAWI_BORROWED_FORMS = {0x06BD: 0x067E, 0x06D1: 0x067E}


def add_missing_joins(font):
    """Give the letters in JAWI_BORROWED_FORMS the initial and medial forms
    of the letter they borrow from. Returns the number of forms added."""
    cmap = font.getBestCmap()
    gsub = font["GSUB"].table
    added = set()
    for record in gsub.FeatureList.FeatureRecord:
        if record.FeatureTag not in ("init", "medi"):
            continue
        for index in record.Feature.LookupListIndex:
            for st in gsub.LookupList.Lookup[index].SubTable:
                mapping = getattr(getattr(st, "ExtSubTable", st), "mapping", None)
                if mapping is None:
                    continue
                for letter, donor in JAWI_BORROWED_FORMS.items():
                    if cmap[donor] in mapping and cmap[letter] not in mapping:
                        mapping[cmap[letter]] = mapping[cmap[donor]]
                        added.add((record.FeatureTag, letter))
    wanted = {(tag, letter) for tag in ("init", "medi") for letter in JAWI_BORROWED_FORMS}
    if added != wanted:
        raise SystemExit(f"Jawi: could not add joining forms for {sorted(wanted - added)}")
    return len(added)


def prepare_jawi(jawi_style, extra, work):
    """Arabic-script scaled, given round stroke ends and
    (for Bold) thickened, ready to merge."""
    out = work / f"jawi-{jawi_style}-{extra}.ttf"
    if out.exists():
        return out
    f = TTFont(JAWI_DIR / f"IBM-{jawi_style}.ttf")
    opts = subset.Options()
    opts.layout_features = ["*"]
    opts.layout_scripts = ["arab"]
    opts.hinting = False
    opts.name_IDs = []
    opts.notdef_outline = True
    opts.glyph_names = True
    opts.drop_tables += ["meta", "DSIG"]
    s = subset.Subsetter(opts)
    s.populate(unicodes=subset.parse_unicodes(ARABIC_UNICODES))
    s.subset(f)
    forms = add_missing_joins(f)
    log(f"  [Jawi {jawi_style}] added {forms} missing initial and medial forms")
    step = work / f"jawi-{jawi_style}-subset.ttf"
    f.save(step)
    # Give every Jawi glyph its own name so nothing clashes with Pandai's.
    f = TTFont(step)
    f.setGlyphOrder([n if n == ".notdef" else f"{n}.jawi" for n in f.getGlyphOrder()])
    for tag in f.keys():
        if tag != "GlyphOrder":
            f[tag]
    f.save(step)
    f = TTFont(step)
    scale_upem(f, JAWI_UPEM)
    f["head"].unitsPerEm = 2048
    fix_winding(f)
    done, joins = round_jawi(f)
    log(f"  [Jawi {jawi_style}] rounded the stroke ends of {done} glyphs, kept {joins} joins flat")
    if extra:
        embolden(f, extra, join=RJOIN)   # round, so the new ends stay round
    f.save(out)
    return out


def add_jawi(font, style, work):
    weight, _ = style_parts(style)
    jawi = prepare_jawi(*JAWI_FOR[weight], work)
    base = work / f"base-{style}.ttf"
    font.save(base)
    merged = Merger(options=MergeOptions(drop_tables=["gasp"])).merge([str(base), str(jawi)])
    orig = TTFont(base)
    # Keep Pandai Junior's own line spacing, style flags and settings.
    merged["OS/2"] = orig["OS/2"]
    merged["gasp"] = orig["gasp"]
    for k in ("ascent", "descent", "lineGap", "caretSlopeRise", "caretSlopeRun", "caretOffset"):
        setattr(merged["hhea"], k, getattr(orig["hhea"], k))
    for k in ("flags", "macStyle", "fontRevision", "created", "lowestRecPPEM"):
        setattr(merged["head"], k, getattr(orig["head"], k))
    for k in ("italicAngle", "underlinePosition", "underlineThickness", "isFixedPitch"):
        setattr(merged["post"], k, getattr(orig["post"], k))
    merged["name"] = orig["name"]
    out = work / f"merged-{style}.ttf"
    merged.save(out)
    added = len(merged.getGlyphOrder()) - len(orig.getGlyphOrder())
    log(f"  [{style}] added Jawi: {added} glyphs"
        + (f" (+{JAWI_FOR[weight][1]} per side)" if JAWI_FOR[weight][1] else ""))
    return TTFont(out)


# --------------------------------------------------------------------------
# 6. Handwriting-practice faces: convert the solid leftovers
# --------------------------------------------------------------------------
# In the Dashed and Outline faces only A-Z, a-z, 0-9 were traced; accents,
# punctuation, symbols, accented lowercase and a few special letters were
# still the old solid Bold glyphs. These settings are measured from the
# traced letters so converted glyphs match them.

DASH_WIDTH, DASH_ON, DASH_OFF = 28, 72, 54   # Dashed: 28-unit dashes, 72 on / 54 off
OUTLINE_LINE, OUTLINE_GROW = 24, 10          # Outline: 24-unit line round a ~300-unit stroke
OUTLINE_MARK_GAP = 60                        # Outline: room between letter and accent
PRACTICE_SPACING = {"dashed": 127, "outline": 116}  # extra side space the traced letters have
DOT_SIZE = 62                                # Dashed: the traced i and j have 62-unit round dots,
BOLD_DOT = 350                               # where the Bold i, period and dieresis dots are 350
# The two kinds of dashed centre line: the Dashed face itself, and the guide
# line inside the Outline letters (13-unit dashes, 50 on / 34.5 off, and a
# 24-unit dot in the middle of the i and j dots), both measured from the
# traced letters. (width, on, off, dot)
DASH_STYLES = {"dashed": (DASH_WIDTH, DASH_ON, DASH_OFF, DOT_SIZE), "guide": (13, 50, 34.5, 24)}


def use_dashes(style):
    """Choose which kind of dashed line dash_polyline() and dot() draw."""
    global DASH_WIDTH, DASH_ON, DASH_OFF, DOT_SIZE
    DASH_WIDTH, DASH_ON, DASH_OFF, DOT_SIZE = DASH_STYLES[style]


def solid_leftovers(face, bold):
    """Simple glyphs still the same shape as the old Bold glyph of the same name."""
    fg, bg = face["glyf"], bold["glyf"]
    out = []
    for n in face.getGlyphOrder():
        if n == ".notdef" or n not in bg.glyphs:
            continue
        g, b = fg[n], bg[n]
        if g.isComposite() or b.isComposite() or g.numberOfContours <= 0 or b.numberOfContours <= 0:
            continue
        if sorted(g.getCoordinates(fg)[0]) == sorted(b.getCoordinates(bg)[0]):
            out.append(n)
    return out


def dash_polyline(pts, closed=False):
    """One dashed line along pts, in the traced letters' pattern (28-unit
    dashes, 72 on / 54 off), stretched a little so it starts and ends on a
    dash (or, round a loop, so the dashes are even)."""
    if closed:
        pts = list(pts) + [pts[0]]
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    L = cum[-1]
    out = pathops.Path()
    if L < 1:
        return out
    period = DASH_ON + DASH_OFF
    if closed:
        n = max(2, round(L / period))
        k = L / (n * period)
        start = DASH_OFF * k / 2
    else:
        n = max(1, round((L + DASH_OFF) / period))
        k = L / (n * DASH_ON + (n - 1) * DASH_OFF)
        start = 0.0
    on, off = DASH_ON * k, DASH_OFF * k

    def at(d):
        i = max(1, min(len(cum) - 1, next((j for j in range(1, len(cum)) if cum[j] >= d), len(cum) - 1)))
        seg = cum[i] - cum[i - 1]
        t = 0 if seg == 0 else (d - cum[i - 1]) / seg
        (ax, ay), (bx, by) = pts[i - 1], pts[i]
        return i, (ax + (bx - ax) * t, ay + (by - ay) * t)

    for i in range(n):
        a, b = start + i * (on + off), min(start + i * (on + off) + on, L)
        ia, pa = at(a)
        ib, pb = at(b)
        sub = [pa] + [pts[j] for j in range(ia, ib)] + [pb]
        d = pathops.Path()
        d.moveTo(*sub[0])
        for q in sub[1:]:
            d.lineTo(*q)
        d.stroke(DASH_WIDTH, BUTT, MJOIN, 4.0)
        d.draw(pathops.PathPen(out))
    return out


def dashed_lines(lines, closed=False):
    p = pathops.Path()
    for pts in lines:
        dash_polyline(pts, closed).draw(pathops.PathPen(p))
    return clean(p)


def dot(cx, cy, size=None):
    size = size or DOT_SIZE
    return clean(ellipse(cx, cy, size / 2, size / 2))


def bar_axis(contour):
    """If a contour is a straight bar, return its centre line and thickness."""
    sp = StatisticsPen()
    contour.draw(sp)
    if abs(sp.area) < 1:
        return None
    vx, vy, cv = sp.varianceX, sp.varianceY, sp.covariance
    tr, det = vx + vy, vx * vy - cv * cv
    disc = math.sqrt(max(tr * tr / 4 - det, 0))
    L, W = math.sqrt(12 * (tr / 2 + disc)), math.sqrt(12 * max(tr / 2 - disc, 0))
    if W < 1 or L / W < 1.8 or W > 340 or abs(abs(sp.area) - L * W) > 0.12 * L * W:
        return None
    ang = 0.5 * math.atan2(2 * cv, vx - vy)
    h = L / 2 - W / 2
    dx, dy = math.cos(ang) * h, math.sin(ang) * h
    return [(sp.meanX - dx, sp.meanY - dy), (sp.meanX + dx, sp.meanY + dy)], W


# --- Centre lines of curved shapes ----------------------------------------
# A solid shape is drawn into a bitmap (3 font units per pixel), thinned to a
# one-pixel skeleton, cleaned of the little spurs thinning leaves at corners,
# and the remaining strokes are joined up and smoothed into centre lines.

SKEL_RES = 3


class _FlatPen(BasePen):
    """Contours as polygons, curves flattened."""

    def __init__(self, step=6):
        super().__init__(None)
        self.polys, self.step = [], step

    def _moveTo(self, p):
        self.polys.append([p])

    def _lineTo(self, p):
        self.polys[-1].append(p)

    def _curveToOne(self, p1, p2, p3):
        p0 = self.polys[-1][-1]
        n = max(2, int(math.dist(p0, p1) + math.dist(p1, p2) + math.dist(p2, p3)) // self.step)
        for i in range(1, n + 1):
            t = i / n
            u = 1 - t
            self.polys[-1].append(tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d
                                        for a, b, c, d in zip(p0, p1, p2, p3)))

    def _qCurveToOne(self, p1, p2):
        p0 = self.polys[-1][-1]
        n = max(2, int(math.dist(p0, p1) + math.dist(p1, p2)) // self.step)
        for i in range(1, n + 1):
            t = i / n
            u = 1 - t
            self.polys[-1].append(tuple(u * u * a + 2 * u * t * b + t * t * c for a, b, c in zip(p0, p1, p2)))

    def _closePath(self):
        pass

    def _endPath(self):
        pass


def _raster(path, m=4):
    x0, y0, x1, y1 = path.bounds
    W, H = int((x1 - x0) / SKEL_RES) + 2 * m + 2, int((y1 - y0) / SKEL_RES) + 2 * m + 2
    img = np.zeros((H, W), bool)
    pen = _FlatPen()
    path.draw(pen)
    for poly in pen.polys:
        if len(poly) < 3:
            continue
        im = Image.new("1", (W, H), 0)
        ImageDraw.Draw(im).polygon([((x - x0) / SKEL_RES + m, (y1 - y) / SKEL_RES + m) for x, y in poly], fill=1)
        img ^= np.array(im, dtype=bool)
    return img, (lambda r, c: (x0 + (c - m) * SKEL_RES, y1 - (r - m) * SKEL_RES))


def _thin(img):
    """Zhang-Suen thinning."""
    a = img.astype(np.uint8)
    while True:
        changed = False
        for step in (0, 1):
            P = np.pad(a, 1)
            p2, p3, p4, p5 = P[:-2, 1:-1], P[:-2, 2:], P[1:-1, 2:], P[2:, 2:]
            p6, p7, p8, p9 = P[2:, 1:-1], P[2:, :-2], P[1:-1, :-2], P[:-2, :-2]
            ring = [p2, p3, p4, p5, p6, p7, p8, p9, p2]
            B = p2 + p3 + p4 + p5 + p6 + p7 + p8 + p9
            A = sum(((ring[i] == 0) & (ring[i + 1] == 1)).astype(np.uint8) for i in range(8))
            if step == 0:
                c = (p2 * p4 * p6 == 0) & (p4 * p6 * p8 == 0)
            else:
                c = (p2 * p4 * p8 == 0) & (p2 * p6 * p8 == 0)
            kill = (a == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if kill.any():
                a[kill] = 0
                changed = True
        if not changed:
            return a.astype(bool)


def _depth(img):
    """How many pixels deep each pixel sits inside the shape."""
    d = np.zeros(img.shape, np.int32)
    cur = img.copy()
    while cur.any():
        d += cur
        P = np.pad(cur, 1)
        cur = cur & P[:-2, 1:-1] & P[2:, 1:-1] & P[1:-1, :-2] & P[1:-1, 2:]
    return d


def _strokes(sk, depth):
    """Skeleton pixels -> list of (points, closed) in pixel coordinates."""
    pix = {(int(r), int(c)) for r, c in zip(*np.nonzero(sk))}

    def nbrs(p):
        r, c = p
        out = [q for q in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if q in pix]
        for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            q = (r + dr, c + dc)
            if q in pix and (r + dr, c) not in pix and (r, c + dc) not in pix:
                out.append(q)
        return out

    adj = {p: nbrs(p) for p in pix}
    node = {p for p in pix if len(adj[p]) != 2}
    cid, clusters = {}, []
    for p in node:
        if p in cid:
            continue
        cid[p] = len(clusters)
        group, stack = [p], [p]
        while stack:
            for q in adj[stack.pop()]:
                if q in node and q not in cid:
                    cid[q] = cid[p]
                    group.append(q)
                    stack.append(q)
        clusters.append(group)
    centre = [(sum(r for r, _ in g) / len(g), sum(c for _, c in g) / len(g)) for g in clusters]
    cdepth = [max(depth[q] for q in g) for g in clusters]

    edges, seen, used = [], set(), set()
    for p in node:
        for q in adj[p]:
            if q in node or (p, q) in seen:
                continue
            path, prev, cur = [p, q], p, q
            while cur not in node:
                nxt = [r for r in adj[cur] if r != prev]
                if not nxt:
                    break
                prev, cur = cur, nxt[0]
                path.append(cur)
            seen.add((p, q))
            seen.add((cur, prev))
            used.update(path)
            if cur in node:
                edges.append([cid[p], cid[cur], path])
    loops = []
    for p in pix - node - used:
        if p in used:
            continue
        path, prev, cur = [p], None, p
        while True:
            nxt = [r for r in adj[cur] if r != prev and r not in node]
            if not nxt or nxt[0] == p:
                break
            prev, cur = cur, nxt[0]
            if cur in used:
                break
            path.append(cur)
        used.update(path)
        if len(path) > 2:
            loops.append(path)

    # Prune spurs: short branches from a junction out to a corner of the shape.
    while True:
        deg = [0] * len(clusters)
        for a, b, _ in edges:
            deg[a] += 1
            deg[b] += 1
        cut = None
        for k, (a, b, path) in enumerate(edges):
            for end, other, tip in ((a, b, path[0]), (b, a, path[-1])):
                if deg[end] == 1 and deg[other] >= 3 and len(path) <= 2 * cdepth[other] + 2 \
                        and depth[tip] <= max(2, 0.3 * cdepth[other]):
                    cut = k
                    break
            if cut is not None:
                break
        if cut is None:
            break
        edges.pop(cut)

    # Join edges into strokes: straight through junctions, always through bends.
    ends = {}
    for k, (a, b, _) in enumerate(edges):
        ends.setdefault(a, []).append((k, 0))
        ends.setdefault(b, []).append((k, 1))

    def heading(k, side):
        path = edges[k][2]
        if side == 1:
            path = path[::-1]
        far = path[min(len(path) - 1, max(4, cdepth[edges[k][side]]))]
        cr, cc = centre[edges[k][side]]
        v = (far[0] - cr, far[1] - cc)
        n = math.hypot(*v) or 1
        return v[0] / n, v[1] / n

    pair = {}
    for c, es in ends.items():
        if len(es) == 2:
            pair[es[0]], pair[es[1]] = es[1], es[0]
        elif len(es) >= 3:
            hs = {e: heading(*e) for e in es}
            cand = sorted(((hs[e][0] * hs[f][0] + hs[e][1] * hs[f][1], e, f)
                           for i, e in enumerate(es) for f in es[i + 1:]))
            for dot_, e, f in cand:
                if dot_ > -0.6:
                    break
                if e not in pair and f not in pair:
                    pair[e], pair[f] = f, e

    def body(k, forward):
        a, b, path = edges[k]
        pts = path[1:-1]
        pts = [centre[a]] + pts + [centre[b]]
        return pts if forward else pts[::-1]

    strokes, done = [], set()
    for k0 in range(len(edges)):
        if k0 in done:
            continue
        # walk back to a free end (or round a loop)
        k, side = k0, 0
        while (k, side) in pair:
            k2, s2 = pair[(k, side)]
            k, side = k2, 1 - s2
            if k == k0:
                break
        start = (k, side)
        pts, closed = [], False
        k, side = start
        while True:
            done.add(k)
            seg = body(k, side == 0)
            pts.extend(seg if not pts else seg[1:])
            nxt = pair.get((k, 1 - side))
            if nxt is None:
                break
            k, side = nxt
            if (k, side) == start or k in done:
                closed = k in done and (k, side) == start
                break
        if closed:
            pts = pts[:-1]
        strokes.append((pts, closed))
    strokes += [(p, True) for p in loops]
    return strokes


def _smooth(pts, closed, r=3):
    n = len(pts)
    if n < 3:
        return pts
    out = []
    for i in range(n):
        if not closed and (i == 0 or i == n - 1):
            out.append(pts[i])
            continue
        k = r if closed else min(r, i, n - 1 - i)
        idx = [(i + j) % n for j in range(-k, k + 1)]
        out.append((sum(pts[j][0] for j in idx) / len(idx), sum(pts[j][1] for j in idx) / len(idx)))
    return out


def _simplify(pts, eps=1.0):
    if len(pts) < 3:
        return pts
    (ax, ay), (bx, by) = pts[0], pts[-1]
    L = math.hypot(bx - ax, by - ay)
    best, idx = -1, 0
    for i in range(1, len(pts) - 1):
        px, py = pts[i]
        d = abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / L if L else math.hypot(px - ax, py - ay)
        if d > best:
            best, idx = d, i
    if best <= eps:
        return [pts[0], pts[-1]]
    return _simplify(pts[:idx + 1], eps)[:-1] + _simplify(pts[idx:], eps)


def centre_lines(path):
    """Dashed centre lines of a solid shape."""
    img, to_font = _raster(path)
    sk = _thin(img)
    out = pathops.Path()
    for pts, closed in _strokes(sk, _depth(img)):
        if len(pts) < 2:
            continue
        pts = [to_font(r, c) for r, c in _smooth(pts, closed)]
        if closed:
            pts = _simplify(pts + [pts[0]])[:-1]
        else:
            pts = _simplify(pts)
        dash_polyline(pts, closed and len(pts) > 2).draw(pathops.PathPen(out))
    return clean(out)


def paragraph_lines(path):
    """¶: two stems and a top bar, and the filled bowl as one dashed loop
    that leaves the left stem at the top and comes back to it."""
    x0, y0, x1, y1 = path.bounds
    stems = sorted(c.bounds for c in intersect(path, rect(x0 - 1, y0 + 40, x1 + 1, y0 + 80)).contours)
    sx0, sx1 = stems[0][0], stems[0][2]
    w, scx = sx1 - sx0, (sx0 + sx1) / 2
    bowl = intersect(path, rect(x0 - 1, y0 - 1, sx0, y1 + 1))
    inner = difference(bowl, stroked(bowl, w, join=RJOIN))
    pen = _FlatPen()
    inner.draw(pen)
    ring = max(pen.polys, key=len)
    if ring[0] == ring[-1]:
        ring = ring[:-1]
    right = max(x for x, _ in ring) - 1
    k = next(i for i in range(len(ring)) if ring[i][0] >= right and ring[i - 1][0] < right)
    ring = ring[k:] + ring[:k]
    ring = [q for q in ring if q[0] < right]
    if ring[0][1] < ring[-1][1]:
        ring = ring[::-1]
    loop = [(scx, ring[0][1])] + ring + [(scx, ring[-1][1])]
    rest = difference(path, rect(x0 - 1, y0 - 1, sx0, y1 + 1))
    return union(dashed_lines([_simplify(loop)]), centre_lines(rest))


def _signed_area(c):
    sp = StatisticsPen()
    c.draw(sp)
    return sp.area


def dashed_shape(path, cp, w_op):
    """Dashed version of a solid shape, drawn like the traced letters: one
    dashed line along the middle of each stroke, and a small round dot
    (like the dot on i) for each dot."""
    x0, y0, x1, y1 = path.bounds
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    h = w_op / 2
    if cp in (0x2190, 0x2192, 0x2191, 0x2193):          # ← → ↑ ↓
        horiz = cp in (0x2190, 0x2192)
        a = ((y1 - y0) if horiz else (x1 - x0)) / 2 - h
        if cp == 0x2192:
            tip, tail, arms = (x1 - h, cy), (x0 + h, cy), [(-a, a), (-a, -a)]
        elif cp == 0x2190:
            tip, tail, arms = (x0 + h, cy), (x1 - h, cy), [(a, a), (a, -a)]
        elif cp == 0x2191:
            tip, tail, arms = (cx, y1 - h), (cx, y0 + h), [(a, -a), (-a, -a)]
        else:
            tip, tail, arms = (cx, y0 + h), (cx, y1 - h), [(a, a), (-a, a)]
        return dashed_lines([[tail, tip]] + [[(tip[0] + ax, tip[1] + ay), tip] for ax, ay in arms])
    if cp == 0x00D7:                                     # ×
        i = h * 0.8
        return dashed_lines([[(x0 + i, y0 + i), (x1 - i, y1 - i)], [(x0 + i, y1 - i), (x1 - i, y0 + i)]])
    if cp == 0x00AC:                                     # ¬
        return dashed_lines([[(x0 + h, y1 - h), (x1 - h, y1 - h), (x1 - h, y0 + h)]])
    if cp == 0x00B6:                                     # ¶
        return paragraph_lines(path)
    cs = list(clean(path).contours)   # keep each contour's direction: holes run the other way
    areas = [_signed_area(c) for c in cs]
    outer = max(zip(areas, range(len(cs))), key=lambda t: abs(t[0]))[0] > 0
    holes = [c for c, a in zip(cs, areas) if (a > 0) != outer]

    def has_hole(c):
        bx0, by0, bx1, by1 = c.bounds
        return any(bx0 <= hb[0] and by0 <= hb[1] and hb[2] <= bx1 and hb[3] <= by1
                   for hb in (hc.bounds for hc in holes))

    parts, rest = [], pathops.Path()
    for c, a in zip(cs, areas):
        if (a > 0) != outer:
            continue
        bx0, by0, bx1, by1 = c.bounds
        bw, bh = bx1 - bx0, by1 - by0
        bcx, bcy = (bx0 + bx1) / 2, (by0 + by1) / 2
        if has_hole(c):
            c.draw(pathops.PathPen(rest))
            continue
        if max(bw, bh) < 1.5 * min(bw, bh) and abs(a) > 0.65 * bw * bh:   # a dot
            sp = StatisticsPen()
            c.draw(sp)
            parts.append(dot(sp.meanX, sp.meanY, DOT_SIZE * max(1, max(bw, bh) / BOLD_DOT)))
            continue
        if cp in (0x002B, 0x00B1) and abs(bw - bh) < 0.25 * bw:  # + (and ±'s plus)
            parts.append(dashed_lines([[(bx0 + h, bcy), (bx1 - h, bcy)], [(bcx, by0 + h), (bcx, by1 - h)]]))
            continue
        if cp in (0x003C, 0x2039, 0x00AB):               # < ‹ «
            parts.append(dashed_lines([[(bx1 - h, by1 - h), (bx0 + h, bcy), (bx1 - h, by0 + h)]]))
            continue
        if cp in (0x003E, 0x203A, 0x00BB):               # > › »
            parts.append(dashed_lines([[(bx0 + h, by1 - h), (bx1 - h, bcy), (bx0 + h, by0 + h)]]))
            continue
        if cp == 0x005E:                                 # ^
            parts.append(dashed_lines([[(bx0 + h, by0 + h), (bcx, by1 - h), (bx1 - h, by0 + h)]]))
            continue
        axis = bar_axis(c)
        if axis:
            parts.append(dashed_lines([axis[0]]))
        else:
            c.draw(pathops.PathPen(rest))
    for c in holes:
        c.draw(pathops.PathPen(rest))
    if len(list(rest.contours)):
        parts.append(centre_lines(rest))
    return union(*parts) if len(parts) > 1 else parts[0]


def outline_shape(path, cp=None, w_op=0):
    """Hollow version: a 24-unit line just inside a slightly grown shape,
    with the same dashed centre line inside as the Dashed face has, drawn
    thinner, like the guide line inside the traced outline letters."""
    grown = union(path, stroked(path, 2 * OUTLINE_GROW, join=RJOIN))
    hollow = intersect(grown, stroked(grown, 2 * OUTLINE_LINE, join=RJOIN))
    use_dashes("guide")
    try:
        guide = dashed_shape(path, cp, w_op)
    finally:
        use_dashes("dashed")
    return union(hollow, guide) if len(list(guide.contours)) else hollow


def set_simple(font, name, path, advance, shift=0):
    if shift:
        path = move(path, shift, 0)
    g = to_glyph(path)
    font["glyf"][name] = g
    g.recalcBounds(font["glyf"])
    font["hmtx"][name] = (int(otRound(advance)), g.xMin if g.numberOfContours else 0)


def set_composite(font, name, parts, advance):
    """parts: [(glyph name, (xx, xy, yx, yy, dx, dy))]"""
    pen = TTGlyphPen(font.getGlyphSet())
    for base, t in parts:
        pen.addComponent(base, tuple(t[:4]) + (otRound(t[4]), otRound(t[5])))
    g = pen.glyph()
    if name not in font["glyf"].glyphs:
        order = font.getGlyphOrder()
        order.append(name)
        font.setGlyphOrder(order)
    font["glyf"][name] = g
    g.recalcBounds(font["glyf"])
    font["hmtx"][name] = (int(otRound(advance)), g.xMin)


class Box:
    def __init__(self, font, name):
        b = glyph_path(font, name).bounds
        self.x0, self.y0, self.x1, self.y1 = b
        self.cx = (b[0] + b[2]) / 2


def cut_dot(font, src, new):
    """Dotless i / j: the traced letter cut below its dot."""
    p = glyph_path(font, src)
    iv = sorted((c.bounds[1], c.bounds[3]) for c in p.contours)
    merged = []
    for a, b in iv:
        if merged and a <= merged[-1][1] + 60:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    cut = (merged[-2][1] + merged[-1][0]) / 2
    stem = intersect(p, rect(-3000, -3000, 6000, cut))
    if new not in font["glyf"].glyphs:
        order = font.getGlyphOrder()
        order.append(new)
        font.setGlyphOrder(order)
    set_simple(font, new, stem, font["hmtx"][src][0])


def convert_practice(face, bold, kind):
    cm = cmap(face)
    rev = {}
    for cp, n in cm.items():
        rev.setdefault(n, cp)
    solid = solid_leftovers(face, bold)
    marks = {n for n in solid if n not in rev}  # unencoded accent glyphs
    w_op = Box(bold, cmap(bold)[0x2212]).y1 - Box(bold, cmap(bold)[0x2212]).y0
    spacing = PRACTICE_SPACING[kind]

    # Characters rebuilt from traced parts rather than converted as shapes.
    rebuilt = {}
    for cp in cm:
        ch = chr(cp)
        nfd = unicodedata.normalize("NFD", ch)
        if cm[cp] in solid and len(nfd) == 2 and "a" <= nfd[0] <= "z":
            rebuilt[cm[cp]] = cp
    # (In Outline, ¹ ² ³ are the traced digits made small; in Dashed that
    # would thin their dashes, so there they are converted like the rest.)
    for cp in (0x00B9, 0x00B2, 0x00B3, 0x0131, 0x0133, 0x0140, 0x013F, 0x013D):
        if cp in cm and not (kind == "dashed" and cp in (0x00B9, 0x00B2, 0x00B3)):
            rebuilt[cm[cp]] = cp

    # 1. Convert every other solid glyph (accents, punctuation, symbols,
    #    special letters) as a shape.
    converted = 0
    for n in solid:
        if n in rebuilt:
            continue
        p = glyph_path(face, n)
        cp = rev.get(n)
        new = dashed_shape(p, cp, w_op) if kind == "dashed" else outline_shape(p, cp, w_op)
        adv_ = face["hmtx"][n][0]
        is_letter = cp is not None and unicodedata.category(chr(cp)).startswith("L")
        set_simple(face, n, new, adv_ + (2 * spacing if is_letter else 0), spacing if is_letter else 0)
        converted += 1

    # 2. Dotless i and j from the traced letters.
    cut_dot(face, cm[ord("i")], "dotlessi")
    cut_dot(face, cm[ord("j")], "uni0237")
    for t in face["cmap"].tables:
        if t.isUnicode():
            t.cmap[0x0237] = "uni0237"
            t.cmap[0x0131] = "dotlessi"
    cm = cmap(face)

    # 3. Outline: lift accents clear of the outline capitals (and drop
    #    cedillas/ogoneks below them) now that accents are hollow too.
    glyf = face["glyf"]
    if kind == "outline":
        for cp, n in cm.items():
            g = glyf[n]
            if not g.isComposite() or len(g.components) != 2 or n in rebuilt:
                continue
            base_c, mark_c = g.components
            if mark_c.glyphName not in marks:
                continue
            bb, mb = Box(face, base_c.glyphName), Box(face, mark_c.glyphName)
            if mb.y0 + mark_c.y > bb.y1 - 300:  # accent above
                need = bb.y1 + OUTLINE_MARK_GAP - mb.y0
                if mark_c.y < need:
                    mark_c.y = otRound(need)
            elif base_c.glyphName != "hyphen":  # accent below
                need = bb.y0 + 40 - mb.y1
                if mark_c.y > need:
                    mark_c.y = otRound(need)
            g.recalcBounds(glyf)

    # 4. Accented lowercase: traced base + the same accent the capital uses.
    built = 0
    for n, cp in rebuilt.items():
        ch = chr(cp)
        nfd = unicodedata.normalize("NFD", ch)
        if len(nfd) != 2:
            continue
        base_ch, mark_u = nfd[0], nfd[1]
        if ch in "ďľťģ":
            continue
        cap = cm.get(ord(ch.upper()))
        if cap is None or not glyf[cap].isComposite():
            continue
        cb_c, mk_c = glyf[cap].components
        mark = mk_c.glyphName
        if mark not in marks:
            continue
        capB, mB = Box(face, cb_c.glyphName), Box(face, mark)
        above = mB.y0 + mk_c.y > capB.y1 - 300
        base = cm[ord(base_ch)]
        if above and base_ch == "i":
            base = "dotlessi"
        elif above and base_ch == "j":
            base = "uni0237"
        lowB = Box(face, base)
        if above:
            gap = (mB.y0 + mk_c.y) - capB.y1
            y = lowB.y1 + gap - mB.y0
            x = lowB.cx + ((mk_c.x + mB.cx) - capB.cx) - mB.cx
        else:
            y = mk_c.y
            if mark == "uni0328":   # ogonek hangs from the right foot
                x = lowB.x1 + ((mk_c.x + mB.cx) - capB.x1) - mB.cx
            else:
                x = lowB.cx + ((mk_c.x + mB.cx) - capB.cx) - mB.cx
        set_composite(face, n, [(base, (1, 0, 0, 1, 0, 0)), (mark, (1, 0, 0, 1, x, y))],
                      face["hmtx"][base][0])
        built += 1

    # 5. The rest of the rebuilt letters.
    def comp(n, parts, advance):
        set_composite(face, n, parts, advance)

    gB = Box(face, cm[ord("g")])
    if cm.get(0x0123):  # ģ: comma above, the capital's comma turned round
        g_c = glyf[cm[0x0122]].components[1]
        mB = Box(face, g_c.glyphName)
        acute_gap = (Box(face, "acutecomb").y0 + glyf[cm[0x00C9]].components[1].y) - Box(face, cm[ord("E")]).y1
        y = gB.y1 + acute_gap + mB.y1
        x = gB.cx + mB.cx
        comp(cm[0x0123], [(cm[ord("g")], (1, 0, 0, 1, 0, 0)), (g_c.glyphName, (-1, 0, 0, -1, x, y))],
             face["hmtx"][cm[ord("g")]][0])
    q = Box(face, "quoteright")
    for cp, base_ch, where in ((0x010F, "d", "right"), (0x013E, "l", "right"),
                               (0x0165, "t", "right"), (0x013D, "L", "L")):
        if cp not in cm:
            continue
        base = cm[ord(base_ch)]
        b = Box(face, base)
        if where == "right":
            x = b.x1 + (70 if kind == "dashed" else -20) - q.x0
        else:
            x = b.x0 + 0.42 * (b.x1 - b.x0) - q.x0
        y = b.y1 - q.y1
        adv_ = max(face["hmtx"][base][0], x + q.x1 + 80)
        comp(cm[cp], [(base, (1, 0, 0, 1, 0, 0)), ("quoteright", (1, 0, 0, 1, x, y))], adv_)
    pc = Box(face, "periodcentered")
    if 0x0140 in cm:  # ŀ
        l_adv = face["hmtx"][cm[ord("l")]][0]
        x = l_adv - 60 - pc.x0
        comp(cm[0x0140], [(cm[ord("l")], (1, 0, 0, 1, 0, 0)), ("periodcentered", (1, 0, 0, 1, x, 0))],
             x + pc.x1 + 60)
    if 0x013F in cm:  # Ŀ
        L = Box(face, cm[ord("L")])
        x = L.x0 + 0.55 * (L.x1 - L.x0) - pc.cx
        comp(cm[0x013F], [(cm[ord("L")], (1, 0, 0, 1, 0, 0)), ("periodcentered", (1, 0, 0, 1, x, 0))],
             face["hmtx"][cm[ord("L")]][0])
    if 0x0133 in cm:  # ĳ
        i_adv = face["hmtx"][cm[ord("i")]][0]
        comp(cm[0x0133], [(cm[ord("i")], (1, 0, 0, 1, 0, 0)), (cm[ord("j")], (1, 0, 0, 1, i_adv - 60, 0))],
             i_adv - 60 + face["hmtx"][cm[ord("j")]][0])
    for cp, digit in ((0x00B9, "1"), (0x00B2, "2"), (0x00B3, "3")):  # ¹ ² ³: small traced digits
        if cp not in cm or cm[cp] not in rebuilt:
            continue
        target = Box(bold, cmap(bold)[cp])
        d = Box(face, cm[ord(digit)])
        s = (target.y1 - target.y0) / (d.y1 - d.y0)
        x = target.cx - s * d.cx
        y = target.y0 - s * d.y0
        comp(cm[cp], [(cm[ord(digit)], (s, 0, 0, s, x, y))], bold["hmtx"][cmap(bold)[cp]][0])
    log(f"  [{kind}] converted {converted} solid glyphs, rebuilt {built} accented letters "
        f"and {len(rebuilt) - built} other letters/figures from traced parts")


# --------------------------------------------------------------------------
# 7. Web fonts and the character review page
# --------------------------------------------------------------------------

# School subset for the web: Rumi/English letters and accents, Jawi, Greek,
# punctuation, sub/superscripts, currency, units, fractions, arrows, maths,
# shapes and worksheet symbols.
SUBSET_UNICODES = ("U+0000-017F,U+02C6-02DD,U+0300-0308,U+030A-030C,U+0323,U+0327,"
                   "U+0370-03FF,U+0600-06FF,U+0750-077F,U+200C-200F,U+2000-206F,U+2070-209F,"
                   "U+20A0-20CF,U+2100-218F,U+2190-21FF,U+2200-22FF,U+2300-23FF,U+25A0-25FF,"
                   "U+2600-26FF,U+2700-27BF,U+FDF2,U+FDFA,U+FDFD")


# Handwriting-practice faces, made separately by Pandai. Only A-Z, a-z and
# 0-9 were traced in them; convert_practice() does the rest.
PRACTICE_SRC = SRC / "practice" / "PandaiJunior-AllStyles-dotted.ttc"
PRACTICE = [
    # (PostScript name in the source collection, family, PostScript family, description)
    ("PandaiJuniorDashed-Regular", "Pandai Junior Dashed", "PandaiJuniorDashed",
     "Pandai Junior Dashed: dashed letters for tracing and handwriting practice, "
     "made by Pandai Education."),
    ("PandaiJuniorOutline-Regular", "Pandai Junior Outline", "PandaiJuniorOutline",
     "Pandai Junior Outline: outline letters with stroke-order guides for "
     "handwriting practice, made by Pandai Education."),
]


# What a browser is told the school-subset files hold, so it only downloads
# them for these characters. U+200C-200F is inside U+2000-206F.
CSS_UNICODE_RANGE = ", ".join(r for r in SUBSET_UNICODES.split(",") if r != "U+200C-200F")


def write_css(path, folder, title, subset=False, practice=True):
    """subset: the files are the school subset, so the ten text styles get a
    unicode-range. The practice faces are never subset."""
    blocks = [f"/* Pandai Junior {VERSION}: {title}.\n"
              "   Licence: SIL Open Font License 1.1. See OFL.txt. */\n"]
    faces = [(FAMILY, f"{PS_FAMILY}-{st}", *style_parts(st)) for st in ALL_STYLES]
    if practice:
        faces += [(fam, f"{psf}-Regular", "Regular", False) for _, fam, psf, _ in PRACTICE]
    for fam, file_stem, weight, italic in faces:
        unicode_range = f"  unicode-range: {CSS_UNICODE_RANGE};\n" if subset and fam == FAMILY else ""
        blocks.append(
            "@font-face {\n"
            f"  font-family: \"{fam}\";\n"
            f"  src: url(\"{folder}{file_stem}.woff2\") format(\"woff2\");\n"
            f"  font-weight: {WEIGHT[weight]};\n"
            f"  font-style: {'italic' if italic else 'normal'};\n"
            "  font-display: swap;\n"
            f"{unicode_range}"
            "}\n")
    path.write_text("\n".join(blocks))


REVIEW_FACES = [(st, f"{PS_FAMILY}-{st}", "Pandai Junior") for st in ALL_STYLES]
REVIEW_FACES += [(psf.replace("PandaiJunior", ""), f"{psf}-Regular", "Handwriting practice") for _, _, psf, _ in PRACTICE]


def write_review_data(path, font_folder):
    """Character data for documentation/review/index.html: every face's
    characters, Unicode names and blocks, and which practice-face letters
    were traced by hand."""
    import json
    from fontTools import unicodedata as fud

    def ranges(cps):
        out = []
        for c in sorted(cps):
            if out and c == out[-1][1] + 1:
                out[-1][1] = c
            else:
                out.append([c, c])
        return [[a, b] if a != b else a for a, b in out]

    traced = {ord(c) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"}
    faces, every = [], set()
    for st, stem, group in REVIEW_FACES:
        t = TTFont(FONTS / "ttf" / f"{stem}.ttf")
        cps = {c for c in t.getBestCmap() if c >= 0x20 and not 0x7F <= c < 0xA0}
        every |= cps
        label = st[0] + st[1:].replace("Italic", " Italic")   # "SemiBoldItalic" -> "SemiBold Italic"
        faces.append(dict(id=label.lower().replace(" ", "-"), label=label,
                          file=f"{font_folder}{stem}.woff2", group=group,
                          upm=t["head"].unitsPerEm, xh=t["OS/2"].sxHeight, cap=t["OS/2"].sCapHeight,
                          asc=t["hhea"].ascent, desc=t["hhea"].descent, count=len(cps), chars=ranges(cps)))
    blocks, chars = [], []
    for cp in sorted(every):
        ch = chr(cp)
        b = fud.block(ch)
        if b not in blocks:
            blocks.append(b)
        name = unicodedata.name(ch, "") or ("Private use" if 0xE000 <= cp <= 0xF8FF else "")
        chars.append([cp, name, blocks.index(b), unicodedata.category(ch)])
    data = dict(version=VERSION, faces=faces, blocks=blocks, chars=chars, traced=ranges(traced))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("// Written by tools/build_pandai_junior.py. Do not edit.\n"
                    "window.PANDAI_JUNIOR_CHARS = "
                    + json.dumps(data, separators=(",", ":"), ensure_ascii=False) + ";\n")
    log(f"  wrote {path.relative_to(ROOT)} ({len(chars)} characters)")


def main():
    fast = "--fast" in sys.argv  # skip hinting and web fonts while iterating
    if not fast and not shutil.which("ttfautohint"):
        sys.exit("ttfautohint not found; install it (brew install ttfautohint)")
    for out_dir in (FONTS, WEB):  # only the folders this script owns
        if out_dir.exists():
            shutil.rmtree(out_dir)
    (FONTS / "ttf").mkdir(parents=True)
    (WEB / "full").mkdir(parents=True)
    work = Path(tempfile.mkdtemp(prefix="pandai-junior-"))

    sources = {s: TTFont(BASE / f"PandaiJunior-{s}.ttf") for _, s, *_ in STYLES}
    upright_src = {s: TTFont(BASE / f"PandaiJunior-{s}.ttf") for s in WEIGHT if s != "Light"}
    upright_src["Light"] = TTFont(BASE / "PandaiJunior-Thin.ttf")
    unslanted = unslanted_glyphs(upright_src["Regular"], TTFont(BASE / "PandaiJunior-Italic.ttf"))
    unslanted |= {uni_name(cp) for cp in (0x25A1, 0x25A0, 0x2714, 0x2718, 0x25B3, 0x2605, 0x2606)}

    built = {}
    for out_style, src_style, _, italic, upright in STYLES:
        log(f"Building {out_style} (from {src_style})")
        f = sources[src_style]
        old_letters = old_letter_shapes(f)
        fix_accented_e(f, out_style)
        match_accented_letters(f, out_style, old_letters)
        match_barred_letters(f, out_style, old_letters)
        add_missing(f, out_style, italic, upright_src[upright or out_style])
        built[out_style] = f

    log("Building LightItalic (slanted from Light)")
    light_tmp = work / "light.ttf"
    built["Light"].save(light_tmp)
    li = make_light_italic(TTFont(light_tmp), unslanted)
    built["LightItalic"] = li

    # Jawi goes in last so Light Italic's slant never touches it: Arabic
    # script has no italic, so every italic style carries upright Jawi.
    log("Adding Jawi")
    for st in ALL_STYLES:
        built[st] = add_jawi(built[st], st, work)

    for st in ALL_STYLES:
        f = built[st]
        log(f"  [{st}] turned {fix_winding(f)} glyphs round to run clockwise")
        set_metadata(f, st)
        unhinted = work / f"{PS_FAMILY}-{st}.ttf"
        f.save(unhinted)
        hinted = FONTS / "ttf" / f"{PS_FAMILY}-{st}.ttf"
        if fast:
            shutil.copy(unhinted, hinted)
            continue
        subprocess.run(["ttfautohint", "--no-info", "--windows-compatibility",
                        "--default-script=latn", "--fallback-script=latn",
                        str(unhinted), str(hinted)], check=True)
        log(f"  hinted {hinted.name}")
        full = TTFont(hinted)
        full.flavor = "woff2"
        full.save(WEB / "full" / f"{PS_FAMILY}-{st}.woff2")
        opts = subset.Options()
        opts.layout_features += ["sups", "subs"]  # standard features plus sup/sub
        opts.name_IDs = ["*"]
        opts.name_languages = ["*"]
        opts.name_legacy = True
        opts.notdef_outline = True
        opts.flavor = "woff2"
        sub = subset.Subsetter(opts)
        sub.populate(unicodes=subset.parse_unicodes(SUBSET_UNICODES))
        sf = TTFont(hinted)
        sub.subset(sf)
        sf.flavor = "woff2"
        sf.save(WEB / f"{PS_FAMILY}-{st}.woff2")

    # Practice faces (Dashed, Outline): traced letters untouched, the solid
    # leftovers converted, metadata unified. Left unhinted: they are used large on worksheets, and hinting thin
    # dashes would only distort them.
    practice_src = {f["name"].getDebugName(6): f for f in TTCollection(PRACTICE_SRC).fonts}
    for src_ps, fam, psf, desc in PRACTICE:
        f = practice_src[src_ps]
        convert_practice(f, practice_src["PandaiJunior-Bold"], "dashed" if "Dashed" in src_ps else "outline")
        log(f"  [{psf}] turned {fix_winding(f)} glyphs round to run clockwise")
        set_metadata(f, "Regular", family=fam, ps_family=psf, description=desc)
        out = FONTS / "ttf" / f"{psf}-Regular.ttf"
        f.save(out)
        if not fast:
            for folder in (WEB, WEB / "full"):
                w = TTFont(out)
                w.flavor = "woff2"
                w.save(folder / f"{psf}-Regular.woff2")
        log(f"  added {fam} ({len(f.getBestCmap())} characters, from {PRACTICE_SRC.name})")

    write_css(WEB / "pandai-junior.css", "", "school subset, 10 text styles and 2 practice fonts", subset=True)
    write_css(WEB / "pandai-junior-text.css", "", "school subset, 10 text styles", subset=True, practice=False)
    write_css(WEB / "full" / "pandai-junior.css", "", "every character, 10 text styles and 2 practice fonts")
    if not fast:
        # Every style in one installable file. Regular first: apps that only
        # read face 0 of a collection show Regular. Practice faces go last.
        order = ["Regular"] + [s for s in ALL_STYLES if s != "Regular"]
        files = [FONTS / "ttf" / f"{PS_FAMILY}-{st}.ttf" for st in order]
        files += [FONTS / "ttf" / f"{psf}-Regular.ttf" for _, _, psf, _ in PRACTICE]
        ttc = TTCollection()
        ttc.fonts = [TTFont(p) for p in files]
        ttc.save(FONTS / f"{PS_FAMILY}-AllStyles.ttc", shareTables=True)
        log(f"  wrote {PS_FAMILY}-AllStyles.ttc ({len(files)} styles)")
    write_review_data(REVIEW / "chars.js", "../../web/full/")
    shutil.rmtree(work)
    (ROOT / "tools" / "build-log.txt").write_text("\n".join(log_lines) + "\n")
    log("Done.")


if __name__ == "__main__":
    main()
