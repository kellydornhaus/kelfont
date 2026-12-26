"""The special letters and features in the finished files."""

import unittest
from functools import cache
from itertools import pairwise

import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont

from build import ROOT, STYLES
from test_blocks import lines

FAMILIES = ("Kelblok", "Kelblop")
SETS = {
    "Kelblok": {"ss02": "crack", "ss03": "carve", "ss04": "stack"},
    "Kelblop": {"ss02": "shine", "ss03": "drip"},
}
WORDS = "BUTTER balloon Egg OO LL EE gg 2026 Quick & Jump!"


@cache
def files(family, style):
    path = ROOT / "ofl" / family.lower() / f"{family}-{style}.ttf"
    font = TTFont(path)
    return font, hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))


def shape(family, text, style="Regular", **features):
    font, face = files(family, style)
    line = hb.Buffer()
    line.add_str(text)
    line.guess_segment_properties()
    hb.shape(face, line, {k: bool(v) for k, v in features.items()})
    order = font.getGlyphOrder()
    return [order[i.codepoint] for i in line.glyph_infos], [
        p.x_advance for p in line.glyph_positions
    ]


class Special(unittest.TestCase):
    def test_plain_text_is_plain(self):
        for f in FAMILIES:
            names, _ = shape(f, WORDS)
            self.assertFalse([n for n in names if "." in n or "_" in n])

    def test_sets_change_every_letter(self):
        text = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
        for f in FAMILIES:
            for tag, end in SETS[f].items():
                names, _ = shape(f, text, **{tag: 1})
                self.assertEqual(
                    {n.split(".")[-1][: len(end)] for n in names}, {end}, (f, tag)
                )

    def test_doubles_differ(self):
        for f in FAMILIES:
            for text in ("OO", "LL", "EE", "gg", "ooo", "llll"):
                names, _ = shape(f, text, ss01=1)
                self.assertTrue(all(a != b for a, b in pairwise(names)), (f, names))
            names, _ = shape(f, "eve", ss01=1)
            self.assertNotEqual(names[0], names[2])

    def test_bounce(self):
        names, _ = shape("Kelblop", "Balloon", ss04=1)
        self.assertEqual([n.split(".")[1] for n in names], ["up", "down"] * 3 + ["up"])

    def test_drips_differ(self):
        font, _ = files("Kelblop", "Black")
        for text in ("pp", "nn", "ll", "ii", "nin"):
            names, _ = shape("Kelblop", text, ss03=1)
            self.assertEqual(len(set(names)), len(names))
            self.assertNotEqual(font["glyf"][names[0]], font["glyf"][names[-1]])

    def test_special_letters_stand_apart(self):
        for style in ("Thin", "Regular", "Black"):
            font, _ = files("Kelblop", style)
            for tag in ("ss02", "ss03", "ss04"):
                for text in ("Xe", "Td", "HTd", "Ef", "HEf", "hj", "f1", "Lj", "HXv"):
                    names, wide = shape("Kelblop", text, style, **{tag: 1})
                    a, b = (
                        np.concatenate(
                            [
                                np.linspace(c, np.roll(c, -1, 0), 9)
                                for c in lines(font, n)
                            ],
                            axis=1,
                        ).reshape(-1, 2)
                        for n in names[-2:]
                    )
                    gap = np.hypot(*(a[:, None] - b - (wide[-2], 0)).T).min()
                    self.assertGreater(gap, 9, (style, tag, text))

    def test_stones_stay_few(self):
        for style in ("Thin", "Regular", "Black"):
            font, _ = files("Kelblok", style)
            for text, most in (("E5698e0&", 2), ("Ww", 3)):
                for n in shape("Kelblok", text, style, ss04=1)[0]:
                    turns = [
                        np.sum(c[:, 0] * np.roll(c[:, 1], -1))
                        - np.sum(c[:, 1] * np.roll(c[:, 0], -1))
                        for c in map(np.array, lines(font, n))
                    ]
                    stones = sum(t < 0 for t in turns)
                    self.assertEqual(stones, most, (style, n))

    def test_faces(self):
        names, _ = shape("Kelblop", "Oo0", ss05=1)
        self.assertEqual({n.split(".")[1] for n in names}, {"face"})

    def test_joined(self):
        for f in FAMILIES:
            for a in "OoTtfL":
                self.assertEqual(shape(f, a + a, dlig=1)[0], [f"{a}_{a}"])

    def test_numbers(self):
        for f in FAMILIES:
            for style in STYLES:
                _, wide = shape(f, "0123456789", style, tnum=1)
                self.assertEqual(len(set(wide)), 1, (f, style, wide))
            self.assertEqual(shape(f, "0", zero=1)[0], ["zero.slash"])
            self.assertEqual(shape(f, "0", zero=1, tnum=1)[0], ["zero.slash.even"])
            self.assertEqual(shape(f, "3", sups=1)[0], ["three.top"])
            self.assertEqual(shape(f, "I", ss06=1)[0], ["I.serif"])
            names, _ = shape(f, "12/345", frac=1)
            self.assertEqual(
                names,
                ["one.top", "two.top", "fraction", "three.low", "four.low", "five.low"],
            )
            names, _ = shape(f, "20/7 18", frac=1)
            self.assertEqual(names[-2:], ["one", "eight"])
            self.assertEqual(names[3], "seven.low")

    def test_raised_signs(self):
        for f in FAMILIES:
            self.assertEqual(shape(f, "-", case=1)[0], ["hyphenminus.case"])

    def test_every_special_letter_has_a_code(self):
        for f in FAMILIES:
            font, _ = files(f, "Regular")
            own = [c for c in font.getBestCmap() if 0xE100 <= c < 0xF000]
            self.assertEqual(own, list(range(0xE100, 0xE100 + len(own))))
            self.assertGreater(len(own), 250)


if __name__ == "__main__":
    unittest.main()
