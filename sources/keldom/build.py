"""Build Keldom Display and Keldom Text as OTF, TTF and WOFF2."""

import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.timeTools import timestampFromString
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program

import outlines
from build_shape import bounds, moved
from charset import BASE_OF, cmap
from features import feature_code
from geom import GRID
from ligatures import LIGATURES, MORE
from spacing import SPACES, TABULAR, Spacer, kerning, sides

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
VERSION = "2.000"
NAMES = {
    "copyright": "Copyright 2026 The Keldom Project Authors (https://github.com/kellydornhaus/kelfont)",
    "manufacturer": "Kelly Dornhaus Games LLC",
    "designer": "Kelly Dornhaus",
    "licenseDescription": "This Font Software is licensed under the SIL Open Font License, "
    "Version 1.1. This license is available with a FAQ at: https://openfontlicense.org",
    "licenseInfoURL": "https://openfontlicense.org",
}
ASC, DESC = 950, -270


class Face:
    """Placed outlines, widths, kerning and anchors of one style."""

    def __init__(self, style, data):
        raw, carets, _ = data
        self.style = style
        self.sp = Spacer(style, raw)
        lig = {n: v.parts for n, v in (LIGATURES | MORE).items()}
        self.side = sides(self.sp, raw, lig)
        self.kern = kerning(self.sp, self.side, lig)
        self.raw = raw
        self.glyphs, self.adv, self.dx = {}, {n: w for n, w in SPACES.items()}, {}
        for n, cs in raw.items():
            if n.startswith("caronalt"):
                continue
            if n.endswith("comb") or n.endswith("comb.cap"):
                self.glyphs[n], self.adv[n], self.dx[n] = cs, 0, 0
                continue
            base = BASE_OF.get(n, n)
            x0, _, x1, _ = bounds(raw[base])
            if n.endswith(".tnum"):
                w = TABULAR
                dx = (w - (x1 - x0)) / 2 - x0
            else:
                left, right = self.side[base]
                dx = left - x0
                w = left + right + x1 - x0
                if n in ("Lcaron", "lcaron"):
                    w = max(w, bounds(cs)[2] + dx + 26)
            self.dx[n] = round(dx)
            self.glyphs[n] = moved(cs, round(dx))
            self.adv[n] = round(w)
        self.anchors = {
            n: {k: (x + self.dx[n], y) for k, (x, y) in outlines.anchors(n, raw[n]).items()}
            for n in map(chr, [*range(65, 91), *range(97, 123)])
        }
        self.carets = {n: [round(c + self.dx[n]) for c in v] for n, v in carets.items()}
        self.order = [".notdef", *SPACES, *(n for n in self.glyphs if n != ".notdef")]

    def pairs(self, group):
        """Kerning of every plain pair that has accented relatives, zero included."""
        for a in group:
            for b in group:
                if a in self.side and b in self.side and (len(group[a]) > 1 or len(group[b]) > 1):
                    yield (a, b), self.kern.get((a, b), 0)


def draw(cs, pen):
    def g(p):
        return (round(p[0] * GRID), round(p[1] * GRID))

    for start, segs in cs:
        pen.moveTo(g(start))
        for s in segs[:-1] if segs[-1][0] == "L" else segs:
            (pen.lineTo if s[0] == "L" else pen.curveTo)(*map(g, s[1:]))
        pen.closePath()


def assemble(face, ttf):
    G = GRID
    fb = FontBuilder(1000 * GRID, isTTF=ttf)
    fb.setupGlyphOrder(face.order)
    fb.setupCharacterMap(cmap(MORE))
    made, metrics = {}, {}
    for n in face.order:
        cs = face.glyphs.get(n, [])
        if ttf:
            tp = TTGlyphPen(None)
            draw(cs, Cu2QuPen(tp, 0.5, reverse_direction=True))
            made[n] = tp.glyph()
        else:
            tp = T2CharStringPen(face.adv[n] * G, None)
            draw(cs, tp)
            made[n] = tp.getCharString()
        metrics[n] = (face.adv[n] * G, bounds(cs)[0] * G if cs else 0)
    full, ps = f"Keldom {face.style}", f"Keldom-{face.style}"
    if ttf:
        fb.setupGlyf(made)
    else:
        info = {
            "FullName": full,
            "FamilyName": "Keldom",
            "Notice": NAMES["copyright"],
            "Weight": "Regular",
        }
        fb.setupCFF(ps, info, made, {})
    fb.setupHorizontalMetrics({n: (w, round(b)) for n, (w, b) in metrics.items()})
    fb.setupHorizontalHeader(ascent=ASC * G, descent=DESC * G, lineGap=0)
    fb.setupNameTable(
        NAMES
        | {
            "familyName": full,
            "styleName": "Regular",
            "uniqueFontIdentifier": f"{VERSION};KELD;{ps}",
            "fullName": full,
            "version": f"Version {VERSION}",
            "psName": ps,
            "typographicFamily": "Keldom",
            "typographicSubfamily": face.style,
        }
    )
    fb.setupOS2(
        sTypoAscender=ASC * G, sTypoDescender=DESC * G, sTypoLineGap=0, usWinAscent=1010 * G, usWinDescent=300 * G,
        sCapHeight=700 * G, sxHeight=510 * G, achVendID="KELD", fsType=0, fsSelection=0x40 | 0x80, version=4,
        usWeightClass=400, usWidthClass=5, ulCodePageRange1=0x2000009F & ~0x4 & ~0x8,
        yStrikeoutPosition=300 * G, yStrikeoutSize=66 * G,
    )  # fmt: skip
    fb.setupPost(underlinePosition=-130 * G, underlineThickness=66 * G)
    f = fb.font
    addOpenTypeFeaturesFromString(f, feature_code(face))
    f["OS/2"].recalcUnicodeRanges(f)
    f["OS/2"].recalcAvgCharWidth(f)
    f["head"].fontRevision = float(VERSION)
    f["head"].created = f["head"].modified = timestampFromString("Fri Dec 25 12:00:00 2026")
    if ttf:
        f["head"].flags |= 8
        g = f["gasp"] = newTable("gasp")
        g.version, g.gaspRange = 1, {0xFFFF: 15}
        p = f["prep"] = newTable("prep")
        p.program = Program()
        p.program.fromAssembly(["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"])
    f.recalcTimestamp = False
    return f


def make(arg):
    style, data, ttf, out = arg
    face = Face(style, data)
    f = assemble(face, ttf)
    path = os.path.join(out, f"Keldom-{style}.{'ttf' if ttf else 'otf'}")
    f.save(path)
    if ttf:
        w = TTFont(path, recalcTimestamp=False)
        w.flavor = "woff2"
        w.save(path[:-3] + "woff2")
    return path


def main():
    t = time.time()
    os.makedirs(DIST, exist_ok=True)
    data = outlines.load()
    print(f"outlines {time.time() - t:.1f} s")
    jobs = [(s, d, ttf, DIST) for s, d in data.items() for ttf in (False, True)]
    with ProcessPoolExecutor(2) as pool:
        for p in pool.map(make, jobs):
            print(p)
    print(f"built in {time.time() - t:.1f} s")


if __name__ == "__main__":
    main()
    sys.exit(0)
