"""TrueType, web and variable fonts from the same drawings: python files.py"""

import shutil
from pathlib import Path

import numpy as np
from fontTools.cu2qu import curves_to_quadratic
from fontTools.designspaceLib import (
    AxisDescriptor,
    DesignSpaceDocument,
    InstanceDescriptor,
    SourceDescriptor,
)
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.varLib import build as merge

from build import NAMES, VERSION, assemble, family
from geom import length, rev
from weights import MASTERS

FONTS = Path("fonts")
ERROR = 0.6  # units a quadratic curve may stray


def quadratics(per):
    """{weight: contours}, each a start and its lines and quadratic splines."""
    ws = sorted(per)
    out = {w: [] for w in ws}
    for group in zip(*(per[w] for w in ws)):
        group = [rev(c) for c in group]
        # end on the longest piece, so that closing drops the same point everywhere
        k = max(range(len(group[0])), key=lambda i: min(length(c[i]) for c in group))
        group = [c[k + 1 :] + c[: k + 1] for c in group]
        parts = [[c[0][0]] for c in group]
        for segs in zip(*group):
            if len(segs[0]) == 2:
                new = [[s[1]] for s in segs]
            else:
                new = curves_to_quadratic([[tuple(p) for p in s] for s in segs], [ERROR] * len(segs), True)  # fmt: skip
                new = [[np.array(p) for p in s[1:]] for s in new]
            for part, s in zip(parts, new):
                part.append(s)
        for w, part in zip(ws, parts):
            out[w].append(part)
    return out


def glyph(per, w):
    pen = TTGlyphPen(None)
    ks = sorted(per)
    lo = max(k for k in ks if k <= w)
    hi = min(k for k in ks if k >= w)
    t = 0 if hi == lo else (w - lo) / (hi - lo)
    mid = lambda a, b: tuple(int(round(v)) for v in a + (b - a) * t)
    for a, b in zip(per[lo], per[hi]):
        pen.moveTo(mid(a[0], b[0]))
        for i, (p, q) in enumerate(zip(a[1:], b[1:]), 1):
            pts = [mid(u, v) for u, v in zip(p, q)]
            if len(pts) > 1:
                pen.qCurveTo(*pts)
            elif i < len(a) - 1:
                pen.lineTo(pts[0])
        pen.closePath()
    return pen.glyph(dropImpliedOnCurves=False)


def smooth(font):
    """No hinting; every size is drawn with gray edges."""
    font["gasp"] = newTable("gasp")
    font["gasp"].version = 1
    font["gasp"].gaspRange = {0xFFFF: 15}
    return font


def web(path):
    f = TTFont(path)
    f.flavor = "woff2"
    f.save(FONTS / "woff2" / (path.stem + ".woff2"))


def main():
    for kind in ("otf", "ttf", "woff2", "variable"):
        shutil.rmtree(FONTS / kind, ignore_errors=True)
        (FONTS / kind).mkdir(parents=True)
    font = family()
    curves = {n: quadratics(per) for n, (per, _, _) in font[0].items()}
    box = [(60, 0), (440, 0), (440, 700), (60, 700)]
    hole = [(120, 60), (120, 640), (380, 640), (380, 60)]
    blank = {w: [[np.array(c[0]), *([np.array(p)] for p in [*c[1:], c[0]])] for c in (box[::-1], hole[::-1])] for w in MASTERS}  # fmt: skip
    curves = {".notdef": blank} | curves

    def truetype(w):
        return smooth(assemble(font, w, {n: glyph(c, w) for n, c in curves.items()}))

    for w, name in NAMES.items():
        assemble(font, w).save(FONTS / "otf" / f"Kellegg-{name}.otf")
        path = FONTS / "ttf" / f"Kellegg-{name}.ttf"
        truetype(w).save(path)
        web(path)

    doc = DesignSpaceDocument()
    doc.addAxis(AxisDescriptor(name="Weight", tag="wght", minimum=400, default=400, maximum=900))  # fmt: skip
    for w in MASTERS:
        doc.addSource(SourceDescriptor(name=NAMES[w], font=truetype(w), location={"Weight": w}, familyName="Kellegg", styleName=NAMES[w]))  # fmt: skip
    for w, name in NAMES.items():
        doc.addInstance(InstanceDescriptor(name=name, familyName="Kellegg", styleName=name, postScriptFontName=f"Kellegg-{name}", location={"Weight": w}))  # fmt: skip
    var, *_ = merge(doc)
    values = [dict(value=w, name=n, flags=2 if w == 400 else 0) for w, n in NAMES.items()]  # fmt: skip
    values[0]["linkedValue"] = 700
    buildStatTable(var, [dict(tag="wght", name="Weight", values=values)], macNames=False)  # fmt: skip
    var["name"].setName(f"{VERSION};KELL;Kellegg-VF", 3, 3, 1, 0x409)
    var["name"].setName("Kellegg", 25, 3, 1, 0x409)
    path = FONTS / "variable" / "Kellegg[wght].ttf"
    var.save(path)
    f = TTFont(path)
    f.flavor = "woff2"
    f.save(path.with_suffix(".woff2"))
    for p in sorted(FONTS.rglob("*.*")):
        print(p, p.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
