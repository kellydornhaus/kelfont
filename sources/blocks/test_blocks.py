"""python -m unittest test_blocks (build the fonts first)"""

import os
import unittest
from functools import cache
from pathlib import Path

import numpy as np
import pathops
from fontTools.pens.basePen import decomposeQuadraticSegment
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFilter

import kerning
from build import ROOT, STYLES

HERE = Path(__file__).parent
FAMILIES = ("Kelblok", "Kelblop")
# Shapes that were not the family's own were drawn again; so were the letters
# that carried those marks, and i with a mark, which kept its dot.
AGAIN = {
    f: set((HERE / "first" / f"{f}-redrawn.txt").read_text().split()) for f in FAMILIES
}


@cache
def font(family, name):
    return TTFont(ROOT / "ofl" / family.lower() / f"{family}{name}")


@cache
def first(family):
    return TTFont(HERE / "first" / f"{family}-Regular.ttf")


def path(f, name):
    out = pathops.Path()
    f.getGlyphSet()[name].draw(out.getPen(glyphSet=f.getGlyphSet()))
    return out


def lines(f, name):
    """The contours of a glyph as short straight lines."""
    pen = DecomposingRecordingPen(f.getGlyphSet())
    f.getGlyphSet()[name].draw(pen)
    out = []
    for kind, pts in pen.value:
        if kind == "moveTo":
            out.append(list(pts))
        elif kind == "lineTo":
            out[-1] += pts
        elif kind == "curveTo":
            out[-1] += bezier([out[-1][-1], *pts])
        elif kind == "qCurveTo":
            if pts[-1] is None:  # a round loop without a point on the line
                a, b = np.array(pts[-2]), np.array(pts[0])
                pts = [*pts[:-1], tuple((a + b) / 2)]
                out.append([pts[-1]])
            for a, b in decomposeQuadraticSegment(pts):
                out[-1] += bezier([out[-1][-1], a, b])
    return [np.array(c, float) for c in out]


def bezier(points):
    p = np.array(points, float)[:, None] * np.ones((1, 16, 1))
    t = np.linspace(0, 1, 17)[1:, None]
    while len(p) > 1:
        p = p[:-1] * (1 - t) + p[1:] * t
    return [tuple(q) for q in p[0]]


def signed(c):
    x, y = c.T
    return (x * np.roll(y, -1) - y * np.roll(x, -1)).sum() / 2


def picture(f, name):
    """One glyph at a pixel per unit."""
    out = np.zeros((1400, 1600), int)
    whole = lines(f, name)
    way = sum(signed(c) for c in whole)
    for c in whole:
        im = Image.new("1", (1600, 1400))
        ImageDraw.Draw(im).polygon([(x + 200, 1000 - y) for x, y in c], 1)
        out += np.asarray(im) * int(np.sign(signed(c) * way))
    return out > 0


def difference(a, b):
    """The share of a glyph that differs, beyond a pixel at its edges."""
    d = Image.fromarray((a ^ b).astype("uint8") * 255).filter(ImageFilter.MinFilter(3))
    return (np.asarray(d) > 0).sum()


class Blocks(unittest.TestCase):
    def test_first_shapes_stay(self):
        for family in FAMILIES:
            old, new, web = (
                first(family),
                font(family, "-Regular.otf"),
                font(family, "-Regular.ttf"),
            )
            code = new.getBestCmap()
            for c, n in old.getBestCmap().items():
                if n in AGAIN[family] or c in (0xD8, 0xF8):
                    continue
                with self.subTest(family=family, code=hex(c)):
                    self.assertEqual(old["hmtx"][n][0], new["hmtx"][code[c]][0])
                    self.assertEqual(old["hmtx"][n][0], web["hmtx"][code[c]][0])
                    a = picture(old, n)
                    self.assertLess(difference(a, picture(new, code[c])), 3)
                    self.assertLess(difference(a, picture(web, code[c])), 3)

    def test_copied_shapes_are_gone(self):
        """The signs that were not our own: run with FIRST=folder of 1.0 files."""
        folder = os.environ.get("FIRST")
        if not folder:
            self.skipTest("needs the first published files")
        for family in FAMILIES:
            old = TTFont(Path(folder) / f"{family}-Regular.ttf")
            for end in ("-Regular.otf", "-Regular.ttf"):
                new = font(family, end)
                code = new.getBestCmap()
                for c, n in old.getBestCmap().items():
                    if n not in AGAIN[family] and c not in (0xD8, 0xF8):
                        continue
                    with self.subTest(family=family, file=end, code=hex(c)):
                        self.assertNotIn(".donor", code[c])
                        d = difference(picture(old, n), picture(new, code[c]))
                        self.assertGreater(d, 2000)

    def test_first_kerning_stays(self):
        for family in FAMILIES:
            old = kerning.existing(first(family))
            new = kerning.existing(font(family, "-Regular.ttf"))
            wrong = {
                (a, b): (v, new.get((a, b), 0))
                for (a, b), v in old.items()
                if new.get((a, b), 0) != v and ".donor" not in a + b
            }
            names = set(first(family).getGlyphOrder())
            more = {
                k: (0, v) for k, v in new.items() if set(k) <= names and k not in old
            }
            mended = kerning.MENDED.get(family, {})
            self.assertEqual({k: v[1] for k, v in (wrong | more).items()}, mended)

    def test_touching_letters_parted(self):
        kern = kerning.existing(font("Kelblop", "-Regular.ttf"))
        old = kerning.existing(first("Kelblop"))
        self.assertGreaterEqual(kern["X", "Y"] - old.get(("X", "Y"), 0), 20)

    def test_nothing_lost(self):
        for family in FAMILIES:
            for style in STYLES:
                cmap = font(family, f"-{style}.ttf").getBestCmap()
                self.assertLessEqual(set(first(family).getBestCmap()), set(cmap))
                self.assertFalse(
                    [
                        n
                        for n in font(family, f"-{style}.ttf").getGlyphOrder()
                        if "donor" in n
                    ]
                )

    def test_weights_grow(self):
        for family in FAMILIES:
            for c in "HIlnoe08":
                area = [
                    abs(path(f, f.getBestCmap()[ord(c)]).area)
                    for f in (font(family, f"-{s}.otf") for s in STYLES)
                ]
                self.assertEqual(area, sorted(area), c)

    def test_variable_matches(self):
        for family in FAMILIES:
            whole = TTFont(ROOT / "ofl" / family.lower() / f"{family}[wght].ttf")
            for style, (weight, _) in STYLES.items():
                got = instantiateVariableFont(whole, {"wght": weight}, inplace=False)
                want = font(family, f"-{style}.ttf")
                for c in "AEQRSaegsy&28":
                    n = want.getBestCmap()[ord(c)]
                    self.assertLessEqual(abs(got["hmtx"][n][0] - want["hmtx"][n][0]), 1)
                    self.assertLess(
                        difference(picture(want, n), picture(got, n)), 12, (style, c)
                    )

    def test_every_shape_varies(self):
        for family in FAMILIES:
            f = font(family, "[wght].ttf")
            still = [
                n
                for n in f.getGlyphOrder()
                if f["glyf"][n].numberOfContours and not f["gvar"].variations.get(n)
            ]
            self.assertEqual([n for n in still if n != ".notdef"], [], family)

    def test_between_weights(self):
        """No piece turns inside out anywhere between the drawings."""
        for family in FAMILIES:
            whole = TTFont(ROOT / "ofl" / family.lower() / f"{family}[wght].ttf")
            for weight in (150, 250, 350, 600, 800):
                f = instantiateVariableFont(whole, {"wght": weight}, inplace=False)
                for n in f.getGlyphOrder():
                    g = f["glyf"][n]
                    if g.numberOfContours < 1:
                        continue
                    for c in path(f, n).contours:
                        raw = abs(c.area)
                        c.simplify(fix_winding=True)
                        self.assertLess(
                            abs(raw - abs(c.area)), 260 + raw * 0.02, (weight, n)
                        )


if __name__ == "__main__":
    unittest.main()
