"""Look for faults in the outlines of a new weight: python sound.py PRESENT NEW [WEIGHT]

Reports contours that cross themselves or another, smooth points that became corners,
and pieces that turned round.
"""

import sys

import numpy as np
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from shapely.geometry import Polygon

from files import area, flat, read
from weights import end, start


def turns(c):
    out = []
    for i, s in enumerate(c):
        a, b = end(c[i - 1]), start(s)
        out.append(float(np.degrees(np.arctan2(a[0] * b[1] - a[1] * b[0], a @ b))))
    return out


def faults(old, new):
    size = old["head"].unitsPerEm / 1000
    a, b = old.getGlyphSet(), new.getGlyphSet()
    out = []
    for n in old.getGlyphOrder():
        one, two = read(a, n), read(b, n)
        shapes = []
        for c, d in zip(one, two):
            was, now = Polygon(flat(c, 12)), Polygon(flat(d, 12))
            if not now.is_valid:
                lost = abs(now.buffer(0).area - abs(area(d))) / size**2
                if lost > 4:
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
                cross = p.boundary.crosses(r.boundary) and not q.boundary.crosses(s.boundary)
                if cross:
                    out.append((n, f"two contours meet: {ink} {hole}"))
    return out


if __name__ == "__main__":
    new = TTFont(sys.argv[2])
    if len(sys.argv) > 3:
        new = instantiateVariableFont(new, {"wght": float(sys.argv[3])})
    found = faults(TTFont(sys.argv[1]), new)
    print(len(found), "faults")
    for row in found:
        print(*row)
