"""Build Kelblok and Kelblop: python build.py"""

import sys
from io import BytesIO
from pathlib import Path

from fontTools.cu2qu import curves_to_quadratic
from fontTools.designspaceLib import (
    AxisDescriptor,
    DesignSpaceDocument,
    InstanceDescriptor,
    SourceDescriptor,
)
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib import build as merge

import family
import kerning
import source
from accents import BELOW, MARKS
from kit import WEIGHTS

HERE = Path(__file__).parent
ROOT = HERE.parent.parent
VERSION = "2.000"
STYLES = {
    "Thin": (100, 100),
    "ExtraLight": (200, 180),
    "Light": (300, 278),
    "Regular": (400, 400),
    "Black": (900, 900),
}  # name: (weight class, place between the drawings)
LABELS = {"ExtraLight": "Extra Light"}
ERROR = 0.4  # units a quadratic curve may stray
OLD = {"Kelblok": "0.980", "Kelblop": "0.980"}


def blend(values, at):
    """A value or shape at a place between the drawings."""
    lo = max(w for w in WEIGHTS if w <= at)
    hi = min(w for w in WEIGHTS if w >= at)
    t = 0 if lo == hi else (at - lo) / (hi - lo)
    return lo, hi, t


def shape(glyph, at):
    lo, hi, t = blend(None, at)
    (a, x), (b, y) = glyph[lo], glyph[hi]
    return (
        [[p * (1 - t) + q * t for p, q in zip(c, d)] for c, d in zip(a, b)],
        x * (1 - t) + y * t,
    )


def number(row, at):
    lo, hi, t = blend(None, at)
    return round(row[lo] * (1 - t) + row[hi] * t)


def charstring(contours, wide):
    pen = T2CharStringPen(wide, None)
    for c in contours:
        pen.moveTo(tuple(c[0][0]))
        for i, s in enumerate(c):
            if len(s) == 4:
                pen.curveTo(*(tuple(p) for p in s[1:]))
            elif i < len(c) - 1:
                pen.lineTo(tuple(s[1]))
        pen.closePath()
    return pen.getCharString()


def quadratics(glyph):
    """{weight: contours of splines} with the same points in every master."""
    out = {w: [] for w in WEIGHTS}
    for group in zip(*(glyph[w][0] for w in WEIGHTS)):
        group = [[s[::-1] for s in reversed(c)] for c in group]
        parts = [[c[0][0]] for c in group]
        for segs in zip(*group):
            if len(segs[0]) == 2:
                new = [[s[1]] for s in segs]
            else:
                new = curves_to_quadratic(
                    [[tuple(p) for p in s] for s in segs], [ERROR] * len(segs), True
                )
                new = [s[1:] for s in new]
            for part, s in zip(parts, new):
                part.append(s)
        for w, part in zip(WEIGHTS, parts):
            out[w].append(part)
    return out


def truetype(curves, at):
    lo, hi, t = blend(None, at)
    mid = lambda a, b: tuple(round(float(p * (1 - t) + q * t)) for p, q in zip(a, b))
    pen = TTGlyphPen(None)
    for a, b in zip(curves[lo], curves[hi]):
        points = [([mid(p, q) for p, q in zip(s, u)]) for s, u in zip(a[1:], b[1:])]
        points[-1][-1] = mid(a[0], b[0])
        pen.moveTo(mid(a[0], b[0]))
        for i, s in enumerate(points):
            if len(s) > 1:
                pen.qCurveTo(*s)
            elif i < len(points) - 1:
                pen.lineTo(s[0])
        pen.closePath()
    return pen.glyph(dropImpliedOnCurves=False)


def classname(k):
    return f"{k:03d}"


def rules(fam, at):
    """The feature code of one weight; the rules are the same in all."""
    out = [fam.extra.get("before", ""), "feature kern {"]
    lefts, rights = fam.groups
    out += [f"  @L{classname(i)} = [{' '.join(g)}];" for i, g in enumerate(lefts)]
    out += [f"  @R{classname(j)} = [{' '.join(g)}];" for j, g in enumerate(rights)]
    for (i, j), row in sorted(fam.values.items()):
        out.append(f"  pos @L{classname(i)} @R{classname(j)} {number(row, at)};")
    if fam.apart:  # added to what the pairs above give
        out.append("  lookup apart {")
        for (a, b), row in sorted(fam.apart.items()):
            out.append(f"    pos {a} {b} {number(row, at)};")
        out.append("  } apart;")
    out.append("} kern;")
    g = fam.glyphs
    for low, tag in ((False, "TOP"), (True, "BOTTOM")):
        for code, name, _ in MARKS:
            if (code in BELOW) == low:
                box = [shape_box(g[name], at)]
                x = (box[0][0] + box[0][2]) / 2
                y = (
                    box[0][3] - (26 if code == 0x328 else 0)
                    if low
                    else box[0][1] - fam.gap
                )
                out.append(f"markClass {name} <anchor {round(x)} {round(y)}> @{tag};")
    out.append("feature mark {")
    for low, tag in ((False, "TOP"), (True, "BOTTOM")):
        for name, spot in fam.anchors[low].items():
            x, y = (number({w: p[k] for w, p in spot.items()}, at) for k in (0, 1))
            out.append(f"  pos base {name} <anchor {x} {y}> mark @{tag};")
    out.append("} mark;")
    marks = " ".join(n for _, n, _ in MARKS)
    out.append(f"table GDEF {{ GlyphClassDef , , [{marks}], ; }} GDEF;")
    return "\n".join(out)


def shape_box(glyph, at):
    import weights

    lo, hi = weights.box(shape(glyph, at)[0])
    return lo[0], lo[1], hi[0], hi[1]


def anchors(fam):
    out = ({}, {})
    names = [
        n
        for n in fam.glyphs
        if len(n) == 1
        or n in ("dotlessi", "uni0237", "AE", "ae", "Oslash", "oslash", "OE", "oe")
    ]
    for n in names:
        g = fam.glyphs[n]
        for k in (0, 1):
            out[k][n] = {}
            for w in WEIGHTS:
                x0, y0, x1, y1 = g.box(w)
                dx = fam.spots.get(n)
                out[k][n][w] = ((dx[w] if dx else (x0 + x1) / 2), y0 if k else y1)
    return out


def names(fam, style):
    label = LABELS.get(style, style)
    plain = style == "Regular"
    out = {
        "copyright": "Copyright 2026 Kelly Dornhaus",
        "familyName": fam if plain else f"{fam} {label}",
        "styleName": "Regular",
        "uniqueFontIdentifier": f"{VERSION};KELL;{fam}-{style}",
        "fullName": f"{fam} {label}",
        "version": f"Version {VERSION}",
        "psName": f"{fam}-{style}",
        "manufacturer": "Kelly Dornhaus",
        "designer": "Kelly Dornhaus",
        "licenseDescription": "This Font Software is licensed under the SIL Open Font "
        "License, Version 1.1. This license is available with a FAQ at: "
        "https://openfontlicense.org",
        "licenseInfoURL": "https://openfontlicense.org",
    }
    if not plain:
        out |= {"typographicFamily": fam, "typographicSubfamily": label}
    return out


def assemble(fam, style, at, weight, curves=None):
    glyphs = {n: shape(g, at) for n, g in fam.glyphs.items()}
    fb = FontBuilder(1000, isTTF=curves is not None)
    order = [".notdef", *(n for n in glyphs if n != ".notdef")]
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap({c: n for n, cs in fam.codes.items() for c in cs})
    wide = {n: round(a) for n, (_, a) in glyphs.items()}
    if curves is None:
        strings = {n: charstring(cs, wide[n]) for n, (cs, _) in glyphs.items()}
        info = {
            "FullName": f"{fam.name} {style}",
            "FamilyName": fam.name,
            "Weight": style,
        }
        fb.setupCFF(f"{fam.name}-{style}", info, strings, {})
        left = {
            n: round(min((p[0] for c in cs for s in c for p in s), default=0))
            for n, (cs, _) in glyphs.items()
        }
    else:
        shapes = {n: truetype(curves[n], at) for n in glyphs}
        fb.setupGlyf(shapes)
        left = {
            n: getattr(g, "xMin", 0) if g.numberOfContours else 0
            for n, g in shapes.items()
        }
    fb.setupHorizontalMetrics({n: (wide[n], left[n]) for n in glyphs})
    old = TTFont(BytesIO((HERE / "first" / f"{fam.name}-Regular.ttf").read_bytes()))
    o, h = old["OS/2"], old["hhea"]
    fb.setupHorizontalHeader(ascent=h.ascent, descent=h.descent, lineGap=h.lineGap)
    fb.setupNameTable(names(fam.name, style), mac=False)
    fb.setupOS2(
        sTypoAscender=o.sTypoAscender,
        sTypoDescender=o.sTypoDescender,
        sTypoLineGap=o.sTypoLineGap,
        usWinAscent=o.usWinAscent,
        usWinDescent=o.usWinDescent,
        sxHeight=getattr(o, "sxHeight", 540),
        sCapHeight=getattr(o, "sCapHeight", 700),
        usWeightClass=weight,
        fsType=0,
        achVendID="KELL",
        fsSelection=0x40 | (o.fsSelection & 0x80),
        version=4,
    )
    fb.setupPost(
        underlinePosition=old["post"].underlinePosition,
        underlineThickness=old["post"].underlineThickness,
    )
    fb.font["head"].fontRevision = float(VERSION)
    addOpenTypeFeaturesFromString(fb.font, rules(fam, at))
    if curves is not None:
        fb.font["gasp"] = newTable("gasp")
        fb.font["gasp"].version = 1
        fb.font["gasp"].gaspRange = {0xFFFF: 15}
    fb.font["OS/2"].recalcUnicodeRanges(fb.font)
    fb.font["OS/2"].recalcCodePageRanges(fb.font)
    fb.font["OS/2"].recalcAvgCharWidth(fb.font)
    return fb.font


def prepare(name):
    fam = family.load(name)
    try:
        import special
    except ImportError:
        pass
    else:
        special.add(fam)
    kept = kerning.existing(TTFont(HERE / "first" / f"{name}-Regular.ttf"))
    kept |= kerning.MENDED.get(name, {})
    pairs = kerning.measure(fam, kept)
    fam.groups, fam.values = kerning.classes(fam, kept, pairs)
    fam.apart = kerning.apart(fam, fam.beside)
    fam.anchors = anchors(fam)
    return fam


def tidy(font, fam, plain):
    """Join overlapping pieces, but leave the shapes that have none."""
    removeOverlaps(
        font,
        [n for n in fam.glyphs if n not in plain and len(fam.glyphs[n][400][0]) > 1],
    )


def variable(fam, curves):
    doc = DesignSpaceDocument()
    doc.addAxis(
        AxisDescriptor(
            name="Weight",
            tag="wght",
            minimum=100,
            default=400,
            maximum=900,
            map=[(w, at) for w, at in STYLES.values()],
        )
    )
    for style, at in (("Regular", 400), ("Thin", 100), ("Black", 900)):
        doc.addSource(
            SourceDescriptor(
                name=style,
                font=assemble(fam, style, at, at, curves),
                familyName=fam.name,
                styleName=style,
                location={"Weight": at},
            )
        )
    for style, (_, at) in STYLES.items():
        doc.addInstance(
            InstanceDescriptor(
                name=style,
                familyName=fam.name,
                styleName=LABELS.get(style, style),
                postScriptFontName=f"{fam.name}-{style}",
                location={"Weight": at},
            )
        )
    font, *_ = merge(doc)
    values = [
        {"value": w, "name": LABELS.get(s, s), "flags": 2 if w == 400 else 0}
        for s, (w, _) in STYLES.items()
    ]
    buildStatTable(
        font, [{"tag": "wght", "name": "Weight", "values": values}], macNames=False
    )
    font["name"].setName(f"{VERSION};KELL;{fam.name}-VF", 3, 3, 1, 0x409)
    font["name"].setName(fam.name, 25, 3, 1, 0x409)
    glyf = font["glyf"]
    for n in font.getGlyphOrder():
        g = glyf[n]
        if g.numberOfContours > 1:
            g.flags[0] |= 0x40  # pieces may overlap
    return font


def web(path):
    font = TTFont(path)
    font.flavor = "woff2"
    font.save(path.with_suffix(".woff2"))


def main(names_, out=None):
    for name in names_:
        fam = prepare(name)
        folder = Path(out) if out else ROOT / "ofl" / name.lower()
        folder.mkdir(parents=True, exist_ok=True)
        curves = {n: quadratics(g) for n, g in fam.glyphs.items()}
        plain = set(source.load(name))
        for style, (weight, at) in STYLES.items():
            font = assemble(fam, style, at, weight)
            tidy(font, fam, plain - set(fam.like) - fam.fresh)
            font.save(folder / f"{name}-{style}.otf")
            font = assemble(fam, style, at, weight, curves)
            tidy(font, fam, plain - set(fam.like) - fam.fresh)
            font.save(folder / f"{name}-{style}.ttf")
            web(folder / f"{name}-{style}.ttf")
        font = variable(fam, curves)
        path = folder / f"{name}[wght].ttf"
        font.save(path)
        web(path)
        print(
            name,
            len(fam.glyphs),
            "glyphs,",
            len(fam.values),
            "kerning values",
            flush=True,
        )


if __name__ == "__main__":
    main(
        sys.argv[2:] or ["Kelblok", "Kelblop"],
        sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] != "-" else None,
    )
