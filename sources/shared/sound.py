"""Look for faults in the outlines of a new weight.

    python sound.py PRESENT NEW            two fonts with the same points
    python sound.py VARIABLE WEIGHT...     a variable font, against its first weight

Reports contours that cross themselves or another, smooth points that became corners,
and pieces that turned round.
"""

import sys

import numpy as np
from fontTools.ttLib import TTFont
from shapely.geometry import LinearRing, Polygon

from files import area, flat, read
from weights import end, start


def turns(c):
    out = []
    for i, s in enumerate(c):
        a, b = end(c[i - 1]), start(s)
        out.append(float(np.degrees(np.arctan2(a[0] * b[1] - a[1] * b[0], a @ b))))
    return out


def thin(a, b, names, size, least=3):
    """Walls between two contours that nearly vanish in the new weight."""
    out = []
    for n in names:
        one, two = ([LinearRing(flat(c)) for c in read(g, n)] for g in (a, b))
        for i in range(len(one)):
            for j in range(i):
                was, now = one[i].distance(one[j]) / size, two[i].distance(two[j]) / size
                if now < least < was / 2:
                    out.append((n, f"wall of {now:.1f}, was {was:.1f}"))
    return out


def faults(a, b, names, size, least=4):
    out = []
    for n in names:
        one, two = read(a, n), read(b, n)
        shapes = []
        for c, d in zip(one, two):
            was, now = Polygon(flat(c, 12)), Polygon(flat(d, 12))
            if not now.is_valid:
                lost = abs(now.buffer(0).area - abs(area(d))) / size**2
                if lost > least:
                    out.append((n, f"crosses itself, {lost:.0f}"))
            elif area(c) * area(d) < 0:
                out.append((n, "turned round"))
            shapes.append((area(d) > 0, now.buffer(0), was.buffer(0)))
            if len(c) == len(d):
                for i, (p, q) in enumerate(zip(turns(c), turns(d))):
                    if abs(p) < 4 and abs(q) > 9:
                        x, y = d[i][0] / size
                        out.append((n, f"corner of {q:.0f} at {x:.0f},{y:.0f}"))
        for i, (ink, p, q) in enumerate(shapes):
            for hole, r, s in shapes[i + 1 :]:
                over = [
                    a.intersection(b).area
                    if ink == hole
                    else min(a.area, b.area) - a.intersection(b).area
                    for a, b in ((p, r), (q, s))
                ]
                touch = q.boundary.crosses(s.boundary) or not p.boundary.crosses(r.boundary)
                if not touch and over[0] - over[1] > least * size**2:
                    out.append((n, f"two contours meet: {ink} {hole}"))
    return out


if __name__ == "__main__":
    font = TTFont(sys.argv[1])
    names, size = font.getGlyphOrder(), font["head"].unitsPerEm / 1000
    if "fvar" in font:
        tests = [(w, font.getGlyphSet(location={"wght": float(w)})) for w in sys.argv[2:]]
    else:
        tests = [(p, TTFont(p).getGlyphSet()) for p in sys.argv[2:]]
    for title, glyphs in tests:
        found = faults(font.getGlyphSet(), glyphs, names, size)
        found += thin(font.getGlyphSet(), glyphs, names, size)
        print(title, len(found), "faults")
        for row in found:
            print("  ", *row)
