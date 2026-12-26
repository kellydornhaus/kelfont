"""Compare a font with the one before it: python unchanged.py BEFORE AFTER

Everything the old font could do by default must come out the same: glyph names and their
places, characters, outlines, widths and the spacing of every pair of characters.
"""

import sys

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont


def drawing(glyphs, name):
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    return pen.value


def far(a, b):
    """Largest distance between two drawings of the same points."""
    if [(op, len(p)) for op, p in a] != [(op, len(p)) for op, p in b]:
        return float("inf")
    pairs = [(u, v) for (_, p), (_, q) in zip(a, b) for u, v in zip(p, q)]
    return max((max(abs(u[0] - v[0]), abs(u[1] - v[1])) for u, v in pairs), default=0)


def shaper(path):
    font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def shape(text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        return [
            (i.codepoint, p.x_advance, p.x_offset, p.y_offset)
            for i, p in zip(buf.glyph_infos, buf.glyph_positions)
        ]

    return shape


def compare(before, after):
    old, new = TTFont(before), TTFont(after)
    faults = []
    order = old.getGlyphOrder()
    if new.getGlyphOrder()[: len(order)] != order:
        faults.append("glyph order")
    a, b = old.getBestCmap(), new.getBestCmap()
    faults += [f"character {c:04X}" for c in a if b.get(c) != a[c]]
    if (old["hhea"].ascent, old["hhea"].descent) != (new["hhea"].ascent, new["hhea"].descent):
        faults.append("line height")
    ga, gb = old.getGlyphSet(), new.getGlyphSet()
    for n in order:
        if ga[n].width != gb[n].width:
            faults.append(f"width of {n}")
        if (d := far(drawing(ga, n), drawing(gb, n))) > 0:
            faults.append(f"outline of {n} by {d}")
    x, y = shaper(before), shaper(after)
    chars = [chr(c) for c in a]
    for c in chars:
        # one line for each first character: every second one, with a space between pairs
        text = " ".join(c + d for d in chars)
        if x(text) != y(text):
            faults += [f"pair {c}{d}" for d in chars if x(c + d) != y(c + d)]
    return faults


if __name__ == "__main__":
    found = compare(*sys.argv[1:3])
    print(len(found), "changes", found[:40])
    sys.exit(bool(found))
