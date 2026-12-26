"""Build every font file, checking the masters on the way."""

import os
import sys

import pathops
from fontTools import varLib
from fontTools.cu2qu import curves_to_quadratic
from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import flagOverlapSimple

from charset import GLYPHS, draw
from kern import feature

OUT = "build"
FAMILY, VERSION = "Kelfi", "1.000"
UP, DOWN = 1000, 260  # line height, the same in every weight
MASTERS = (-1, 0, 1, 2)
WEIGHTS = {  # name: (css weight, place between the masters)
    "Light": (300, -1),
    "Regular": (400, 0),
    "Medium": (500, 0.36),
    "SemiBold": (600, 0.7),
    "Bold": (700, 1.2),
    "Black": (900, 2),
}


def outline(contours):
    """Union of the drawn shapes, points on whole units."""
    p = pathops.Path()
    pen = p.getPen()
    for c in contours:
        pen.moveTo(tuple(c[0]))
        for s in c[1:]:
            if s[0] == "L":
                pen.lineTo(tuple(s[1]))
            else:
                pen.curveTo(*[tuple(q) for q in s[1:]])
        pen.closePath()
    p.simplify(fix_winding=True, keep_starting_points=False, clockwise=False)
    return clean(p)


def close(a, b, d=1.6):
    return abs(a[0] - b[0]) <= d and abs(a[1] - b[1]) <= d


def clean(path):
    """Drop crumbs left by the union and merge straight runs."""
    out = []
    for c in path.contours:
        segs, start = [], None
        for verb, pts in c.segments:
            if verb == "moveTo":
                start = pts[0]
            elif verb == "lineTo":
                segs.append([pts[0]])
            elif verb == "curveTo":
                segs.append(list(pts))
            elif verb == "qCurveTo":
                raise ValueError("quadratic segment")
        if not segs:
            continue
        if not close(segs[-1][-1], start, 0.01):
            segs.append([start])
        changed = True
        while changed and len(segs) > 2:
            changed = False
            for i in range(len(segs)):
                a = segs[i - 1][-1]
                s = segs[i]
                if close(a, s[-1]) and all(close(a, q, 4) for q in s):
                    segs[i - 1][-1] = s[-1]
                    segs.pop(i)
                    changed = True
                    break
                n = segs[(i + 1) % len(segs)]
                if len(s) == 1 and len(n) == 1:
                    ux, uy = s[0][0] - a[0], s[0][1] - a[1]
                    vx, vy = n[0][0] - s[0][0], n[0][1] - s[0][1]
                    lu, lv = (ux * ux + uy * uy) ** 0.5, (vx * vx + vy * vy) ** 0.5
                    dot = ux * vx + uy * vy
                    if dot > 0 and abs(ux * vy - uy * vx) / max(lu, lv) < 0.8:
                        segs.pop(i)
                        changed = True
                        break
        r = [[(round(x), round(y)) for x, y in s] for s in segs]
        out.append(r)
    return out


def shape(c):
    return "".join(s[0] for s in c[1:])


def check_masters():
    bad = []
    for g in GLYPHS:
        plans = {tuple(shape(c) for c in draw(g, t)[0]) for t in MASTERS}
        if len(plans) > 1:
            bad.append(g)
    if bad:
        sys.exit(f"masters differ: {bad}")


def names(style):
    """Name table: four-style groups for old apps, the family for new ones."""
    basic = style in ("Regular", "Bold")
    n = {
        "copyright": "Copyright 2026 Kelly Dornhaus",
        "familyName": FAMILY if basic else f"{FAMILY} {style}",
        "styleName": style if basic else "Regular",
        "uniqueFontIdentifier": f"{VERSION};{FAMILY}-{style}",
        "fullName": FAMILY if style == "Regular" else f"{FAMILY} {style}",
        "version": f"Version {VERSION}",
        "psName": f"{FAMILY}-{style}",
        "manufacturer": "Kelly Dornhaus",
        "designer": "Kelly Dornhaus",
        "licenseDescription": "This Font Software is licensed under the SIL Open Font License, Version 1.1.",
        "licenseInfoURL": "https://openfontlicense.org",
    }
    if not basic:
        n["typographicFamily"], n["typographicSubfamily"] = FAMILY, style
    return n


def draw_box(pen):
    for box in (((60, 0), (540, 0), (540, 700), (60, 700)), ((130, 70), (130, 630), (470, 630), (470, 70))):
        pen.moveTo(box[0])
        for q in box[1:]:
            pen.lineTo(q)
        pen.closePath()


def setup(fb, style, metrics, t):
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=UP, descent=-DOWN)
    fb.setupNameTable(names(style), mac=False)
    fb.setupOS2(
        version=4,
        sTypoAscender=UP,
        sTypoDescender=-DOWN,
        sTypoLineGap=0,
        usWinAscent=UP,
        usWinDescent=DOWN,
        sxHeight=536,
        sCapHeight=700,
        usWeightClass=WEIGHTS[style][0],
        fsType=0,
        achVendID="KELD",
        fsSelection=0x80 | {"Bold": 0x20}.get(style, 0x40),  # 0x80: use the typo heights
    )
    fb.setupPost(underlinePosition=-130, underlineThickness=80)
    fb.font["head"].macStyle = 1 if style == "Bold" else 0
    fb.font["head"].fontRevision = float(VERSION)
    draw("H", t)  # leaves the weight set for the mark positions
    addOpenTypeFeaturesFromString(fb.font, feature(t))
    fb.font["OS/2"].recalcUnicodeRanges(fb.font)
    fb.font["OS/2"].recalcAvgCharWidth(fb.font)
    fb.font["OS/2"].ulCodePageRange1 = 0x2000019F
    fb.font["OS/2"].ulCodePageRange2 = 0


def start(ttf):
    fb = FontBuilder(1000, isTTF=ttf)
    fb.setupGlyphOrder([".notdef"] + list(GLYPHS))
    fb.setupCharacterMap({ord(ch): g for g, (_, chars) in GLYPHS.items() for ch in chars or ""})
    return fb


def pen_contours(pen, contours):
    """contours as lists of on and off points, each segment a list."""
    for c in contours:
        pen.moveTo(c[-1][-1])
        for s in c:
            pen.lineTo(s[0]) if len(s) == 1 else pen.curveTo(*s)
        pen.closePath()


def static(style, t):
    """OTF with cubic outlines and TTF with quadratic ones, shapes merged."""
    cs, tt, metrics = {}, {}, {".notdef": (600, 60)}
    pen = T2CharStringPen(600, None)
    draw_box(pen)
    cs[".notdef"] = pen.getCharString()
    pen = TTGlyphPen(None)
    draw_box(Cu2QuPen(pen, 0.6, reverse_direction=True))
    tt[".notdef"] = pen.glyph()
    for g in GLYPHS:
        contours, adv = draw(g, t)
        o, adv = outline(contours), round(adv)
        pen = T2CharStringPen(adv, None)
        pen_contours(pen, o)
        cs[g] = pen.getCharString()
        pen = TTGlyphPen(None)
        pen_contours(Cu2QuPen(pen, 0.6, reverse_direction=True), o)
        tt[g] = pen.glyph()
        left = min((q[0] for c in o for s in c for q in s), default=0)
        metrics[g] = adv, left
    paths = []
    for ttf in (False, True):
        fb = start(ttf)
        if ttf:
            fb.setupGlyf(tt)
            m = {g: (a, tt[g].xMin if tt[g].numberOfContours else 0) for g, (a, _) in metrics.items()}
        else:
            n = names(style)
            info = {
                "FullName": n["fullName"],
                "FamilyName": FAMILY,
                "Weight": style,
                "Notice": n["copyright"],
                "version": VERSION,
            }
            fb.setupCFF(n["psName"], info, cs, {})
            m = {}
            for g, (a, _) in metrics.items():
                box = cs[g].calcBounds(None)
                m[g] = a, round(box[0]) if box else 0
        setup(fb, style, m, t)
        if ttf:
            smooth(fb.font)
        path = f"{OUT}/{FAMILY}-{style}.{'ttf' if ttf else 'otf'}"
        fb.save(path)
        paths.append(path)
    web(paths[1])
    return paths[0]


def smooth(font):
    """No hinting: ask for plain grayscale at every size."""
    gasp = newTable("gasp")
    gasp.gaspRange = {0xFFFF: 0x000F}
    font["gasp"] = gasp


def web(path):
    f = TTFont(path)
    f.flavor = "woff2"
    f.save(path.replace(".ttf", ".woff2"))


def variable():
    """One font for every weight. The masters keep their overlapping shapes."""
    drawn = {t: {g: draw(g, t) for g in GLYPHS} for t in MASTERS}
    glyf = {t: {} for t in MASTERS}
    for t in MASTERS:
        pen = TTGlyphPen(None)
        draw_box(Cu2QuPen(pen, 0.6, reverse_direction=True))
        glyf[t][".notdef"] = pen.glyph()
    for g in GLYPHS:
        pens = {t: TTGlyphPen(None) for t in MASTERS}
        for shapes in zip(*(drawn[t][g][0] for t in MASTERS)):
            pts = [[c[0]] for c in shapes]
            runs = [[] for _ in MASTERS]
            for segs in zip(*(c[1:] for c in shapes)):
                if segs[0][0] == "L":
                    for r, s in zip(runs, segs):
                        r.append([s[1]])
                else:
                    cubic = [(tuple(p[-1]), *map(tuple, s[1:])) for p, s in zip(pts, segs)]
                    for r, q in zip(runs, curves_to_quadratic(cubic, [0.6] * len(MASTERS))):
                        r.append(q[1:])
                for p, s in zip(pts, segs):
                    p.append(s[-1])
            for t, r in zip(MASTERS, runs):
                r = [[(float(x), float(y)) for x, y in s] for s in r]
                back = [r[-1][-1]] + [q for s in r for q in s]
                kinds = [True] + [i == len(s) - 1 for s in r for i in range(len(s))]
                back, kinds = back[::-1], kinds[::-1]
                pens[t].moveTo(back[0])
                off = []
                for q, on in zip(back[1:], kinds[1:]):
                    if on:
                        pens[t].qCurveTo(*off, q) if off else pens[t].lineTo(q)
                        off = []
                    else:
                        off.append(q)
                pens[t].closePath()
        for t in MASTERS:
            glyf[t][g] = pens[t].glyph(dropImpliedOnCurves=False)
    ds = DesignSpaceDocument()
    axis = AxisDescriptor()
    axis.name, axis.tag = "Weight", "wght"
    axis.minimum, axis.default, axis.maximum = 300, 400, 900
    axis.map = [(css, t * 100) for css, t in WEIGHTS.values()]
    ds.addAxis(axis)
    for t in MASTERS:
        fb = start(True)
        fb.setupGlyf(glyf[t])
        m = {
            g: (round(drawn[t][g][1]) if g != ".notdef" else 600, getattr(glyf[t][g], "xMin", 0))
            for g in glyf[t]
        }
        setup(fb, "Regular", m, t)
        src = SourceDescriptor()
        src.font, src.location = fb.font, {"Weight": t * 100}
        src.name = f"master{t}"
        ds.addSource(src)
    for style, (_, t) in WEIGHTS.items():
        i = InstanceDescriptor()
        i.familyName, i.styleName, i.location = FAMILY, style, {"Weight": t * 100}
        i.postScriptFontName = f"{FAMILY}-{style}"
        ds.addInstance(i)
    font, *_ = varLib.build(ds, optimize=False)
    for g in font["glyf"].glyphs.values():
        if g.numberOfContours > 0:
            g.flags[0] |= flagOverlapSimple
    for i, text in ((3, f"{VERSION};{FAMILY}-Variable"), (25, FAMILY)):
        font["name"].setName(text, i, 3, 1, 0x409)
    values = [
        dict(
            name=s,
            value=c,
            flags=2 if s == "Regular" else 0,
            **({"linkedValue": 700} if s == "Regular" else {}),
        )
        for s, (c, _) in WEIGHTS.items()
    ]
    buildStatTable(
        font, [dict(tag="wght", name="Weight", values=values)], elidedFallbackName=2, macNames=False
    )
    smooth(font)
    path = f"{OUT}/{FAMILY}[wght].ttf"
    font.save(path)
    web(path)
    return path


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    check_masters()
    for style, (_, t) in WEIGHTS.items():
        print(static(style, t))
    if "--fast" not in sys.argv:
        print(variable())
