import unittest
from pathlib import Path

from fontTools.ttLib import TTFont


class Release(unittest.TestCase):
    def test_display_and_text(self):
        for family, program in [("Keldal", "tracery.py"), ("Keldom", "build.py")]:
            folder = Path("ofl") / family.lower()
            self.assertTrue((Path("sources") / family.lower() / program).is_file())
            self.assertIn("Open Font License", (folder / "OFL.txt").read_text())
            metadata = (folder / "METADATA.pb").read_text()
            for style in ["Display", "Text"]:
                face = family + "-" + style
                self.assertIn(face + ".ttf", metadata)
                for ext, signature in [
                    ("otf", b"OTTO"),
                    ("ttf", b"\0\1\0\0"),
                    ("woff2", b"wOF2"),
                ]:
                    self.assertEqual(
                        (folder / (face + "." + ext)).read_bytes()[:4], signature
                    )

    def test_weights_and_variable(self):
        weights = ["Regular", "Medium", "SemiBold", "Bold", "Black"]
        for family, styles in [("Kellegg", weights), ("Kelfi", ["Light", *weights])]:
            folder = Path("ofl") / family.lower()
            self.assertTrue((Path("sources") / family.lower() / "build.py").is_file())
            self.assertIn(
                "Copyright 2026 Kelly Dornhaus", (folder / "OFL.txt").read_text()
            )
            metadata = (folder / "METADATA.pb").read_text()
            names = {f"{family}[wght].{ext}" for ext in ("ttf", "woff2")}
            for style in styles:
                self.assertIn(f"{family}-{style}.ttf", metadata)
                names |= {f"{family}-{style}.{ext}" for ext in ("otf", "ttf", "woff2")}
            files = {
                p.name
                for ext in ("otf", "ttf", "woff2")
                for p in folder.glob("*." + ext)
            }
            self.assertEqual(files, names)

    def test_block_families(self):
        styles = ["Thin", "ExtraLight", "Light", "Regular", "Black"]
        self.assertTrue(Path("sources/blocks/build.py").is_file())
        for family in ["Kelblok", "Kelblop"]:
            folder = Path("ofl") / family.lower()
            metadata = (folder / "METADATA.pb").read_text()
            self.assertIn('designer: "Rida Bargoute, Kelly Dornhaus"', metadata)
            names = {f"{family}[wght].{ext}" for ext in ("ttf", "woff2")}
            for style in styles:
                self.assertIn(f"{family}-{style}.ttf", metadata)
                names |= {f"{family}-{style}.{ext}" for ext in ("otf", "ttf", "woff2")}
            files = {
                p.name
                for ext in ("otf", "ttf", "woff2")
                for p in folder.glob("*." + ext)
            }
            self.assertEqual(files, names)

            self.assertIn('license: "CC0"', metadata)
            self.assertFalse((folder / "OFL.txt").exists())
            self.assertIn("CC0 1.0 Universal", (folder / "LICENSE.txt").read_text())
            for path in [
                *(folder / name for name in names),
                Path("docs") / f"{family}-Regular.ttf",
                Path("sources/blocks/first") / f"{family}-Regular.ttf",
            ]:
                with self.subTest(path=path), TTFont(path) as font:
                    for key, value in {
                        8: "Kelly Dornhaus Games LLC",
                        9: "Rida Bargoute, Kelly Dornhaus",
                        13: "CC0 1.0 Universal public domain dedication",
                        14: "https://creativecommons.org/publicdomain/zero/1.0/",
                    }.items():
                        self.assertEqual(
                            {
                                n.toUnicode()
                                for n in font["name"].names
                                if n.nameID == key
                            },
                            {value},
                        )
                    self.assertIn("CC0", font["name"].getDebugName(0))
