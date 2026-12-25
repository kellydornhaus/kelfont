import unittest
from pathlib import Path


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
