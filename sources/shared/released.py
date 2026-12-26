"""The first release of Keldom and Keldal, kept as short sums: python released.py FONT...

Later releases add letters and features, but every glyph of the first one keeps its name,
place, width and outline, and every pair of characters its spacing. Only a letter with a
loose accent behind it is new: it now keeps the spacing it has without the accent. The sums stand in
released.json; a font given here is added to it.
"""

import hashlib
import json
import sys
from pathlib import Path
from unicodedata import combining

from fontTools.ttLib import TTFont

from unchanged import drawing, shaper

SUMS = Path(__file__).with_name("released.json")


def digest(value):
    return hashlib.sha256(repr(value).encode()).hexdigest()[:16]


def plain(pen):
    """A drawing with every number as text of one form, 14 and 14.0 alike."""
    return [(op, [f"{v:.3f}".replace("-0.000", "0.000") for p in a for v in p]) for op, a in pen]


def sums(path, order=None, chars=None):
    """order, chars: the glyphs and characters to look at, all of them if left out."""
    font = TTFont(path)
    order = order or font.getGlyphOrder()
    cmap, glyphs = font.getBestCmap(), font.getGlyphSet()
    chars = chars or sorted(cmap)
    shape, text = shaper(str(path)), [chr(c) for c in chars if not combining(chr(c))]
    return {
        "order": font.getGlyphOrder()[: len(order)],
        "characters": chars,
        "names": digest([cmap.get(c) for c in chars]),
        "drawings": digest([(round(glyphs[n].width), plain(drawing(glyphs, n))) for n in order]),
        "spacing": digest([shape(" ".join(c + d for d in text)) for c in text]),
    }


if __name__ == "__main__":
    known = json.loads(SUMS.read_text()) if SUMS.exists() else {}
    known |= {Path(p).name: sums(p) for p in sys.argv[1:]}
    SUMS.write_text(json.dumps(known, ensure_ascii=False) + "\n")
