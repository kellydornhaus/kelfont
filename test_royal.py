"""Keldom and Keldal: features, weights, codes and joined letters in the released files."""

import json
import sys
import unittest
from pathlib import Path

from fontTools.ttLib import TTFont

sys.path.insert(0, "sources/shared")
from released import SUMS, sums
from sound import faults, thin

WEIGHTS = {
    "Keldom": {
        "Light": 300,
        "": 400,
        "Medium": 500,
        "SemiBold": 600,
        "Bold": 700,
        "Black": 900,
    },
    "Keldal": {"Regular": 400, "Medium": 500, "": 600, "Bold": 700, "Black": 900},
}
FEATURES = (
    "c2sc case dlig dnom frac kern liga locl mark numr ordn ornm pnum sups tnum zero"
)
SETS = {
    "Keldom": {0xE100: "OQDCGoqdcg", 0xE200: "AMZ", 0xE300: "KQRkqr", 0xE400: "Az09&"},
    "Keldal": {
        0xE100: "OQDCoqdc",
        0xE200: "AHMNUWahmnuw",
        0xE300: "KQRkqr",
        0xE400: "Az09&",
    },
}


def path(family, style, weight="", ext="ttf"):
    return Path("ofl") / family.lower() / f"{family}-{style}{weight}.{ext}"


def features(font):
    return {
        r.FeatureTag
        for t in ("GSUB", "GPOS")
        for r in font[t].table.FeatureList.FeatureRecord
    }


class Royal(unittest.TestCase):
    def each(self):
        return [
            (family, style, name, w)
            for family, weights in WEIGHTS.items()
            for style in ("Display", "Text")
            for name, w in weights.items()
        ]

    def test_every_file(self):
        for family, style, name, w in self.each():
            for ext, start in (
                ("otf", b"OTTO"),
                ("ttf", b"\0\1\0\0"),
                ("woff2", b"wOF2"),
            ):
                self.assertEqual(path(family, style, name, ext).read_bytes()[:4], start)
            self.assertEqual(TTFont(path(family, style, name))["OS/2"].usWeightClass, w)

    def test_features_and_codes(self):
        for family, style, name, _ in self.each():
            font = TTFont(path(family, style, name))
            sets = {f"ss0{i}" for i in range(1, 5)}
            codes = SETS[family]
            if family == "Keldal" and style == "Text":
                sets.remove("ss04")  # these letters are plain already
                codes = {k: v for k, v in codes.items() if k != 0xE400}
            self.assertLessEqual({*FEATURES.split(), *sets}, features(font))
            cmap = font.getBestCmap()
            for block, chars in codes.items():
                self.assertLessEqual({block + ord(c) for c in chars}, set(cmap))
            self.assertIn(0xE500, cmap)

    def test_variable(self):
        for family, weights in WEIGHTS.items():
            for style in ("Display", "Text"):
                font = TTFont(
                    Path("ofl") / family.lower() / f"{family}-{style}[wght].ttf"
                )
                axis = font["fvar"].axes[0]
                have = sorted(weights.values())
                self.assertEqual(
                    (axis.minValue, axis.defaultValue, axis.maxValue),
                    (have[0], weights[""], have[-1]),
                )
                self.assertEqual(
                    [i.coordinates["wght"] for i in font["fvar"].instances], have
                )

    def test_version(self):
        """Installed copies of the first release can be told from these files."""
        files = [
            f
            for family in ("keldom", "keldal")
            for ext in ("otf", "ttf", "woff2")
            for f in (Path("ofl") / family).glob("*." + ext)
        ]
        self.assertEqual(len(files), 74)
        for file in files:
            font = TTFont(file)
            self.assertEqual(font["name"].getDebugName(5), "Version 2.000", file.name)
            self.assertTrue(font["name"].getDebugName(3).startswith("2.000;"))
            self.assertEqual(font["head"].fontRevision, 2)

    def test_first_release_is_kept(self):
        for name, known in json.loads(SUMS.read_text()).items():
            file = Path("ofl") / name.split("-")[0].lower() / name
            self.assertEqual(sums(file, known["order"], known["characters"]), known)

    def test_clean_between_the_weights(self):
        """No contour turns round, meets another or visibly crosses itself."""
        for family, weights in WEIGHTS.items():
            lightest, *_, heaviest = sorted(weights.values())
            between = [lightest, lightest + 50, 650, 800, heaviest]
            for style in ("Display", "Text"):
                font = TTFont(
                    Path("ofl") / family.lower() / f"{family}-{style}[wght].ttf"
                )
                size = font["head"].unitsPerEm / 1000
                for w in between:
                    found = faults(
                        font.getGlyphSet(),
                        font.getGlyphSet(location={"wght": w}),
                        font.getGlyphOrder(),
                        size,
                        25,  # smaller loops lie inside the stroke and cannot be seen
                    )
                    self.assertEqual([f for f in found if "corner" not in f[1]], [])
                    if w in (lightest, heaviest):
                        walls = thin(
                            font.getGlyphSet(),
                            font.getGlyphSet(location={"wght": w}),
                            font.getGlyphOrder(),
                            size,
                        )
                        self.assertEqual(walls, [])


if __name__ == "__main__":
    unittest.main()
