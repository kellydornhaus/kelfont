"""How much air stands between two glyphs, measured level by level."""

import numpy as np

from geom import ev

Y0, Y1, STEP = -300, 1000, 10
ROWS = (Y1 - Y0) // STEP
FAR = 1e4
ZONES = dict(cap=(0, 720), low=(0, 530))


def flat(cs):
    out = []
    for c in cs:
        for s in c:
            n = 2 if len(s) == 2 else 14
            out.append(np.array([ev(s, t) for t in np.linspace(0, 1, n)]))
    return out


class Side:
    """The left and right edge of a glyph at every level, from its two bearings."""

    def __init__(self, cs, width):
        lo, hi = np.full(ROWS, FAR), np.full(ROWS, -FAR)
        ys = Y0 + (np.arange(ROWS) + 0.5) * STEP
        for p in flat(cs):
            for a, b in zip(p, p[1:]):
                y0, y1 = sorted((a[1], b[1]))
                k = np.where((ys >= y0) & (ys <= y1))[0]
                if len(k) and y1 > y0:
                    x = a[0] + (b[0] - a[0]) * (ys[k] - a[1]) / (b[1] - a[1])
                    lo[k], hi[k] = np.minimum(lo[k], x), np.maximum(hi[k], x)
        self.left = lo
        self.right = width - hi
        self.width = width

    @classmethod
    def around(cls, sides):
        """The outermost edges of several glyphs."""
        out = cls.__new__(cls)
        out.left = np.min([s.left for s in sides], axis=0)
        out.right = np.min([s.right for s in sides], axis=0)
        return out

    @staticmethod
    def near(edge, r=4):
        """The edge as felt a little above and below."""
        pad = np.pad(edge, r, constant_values=FAR)
        return np.min([pad[i : i + len(edge)] for i in range(2 * r + 1)], axis=0)


def air(a, b, zone, deep):
    """Mean air between two glyphs; hollows count only to a depth."""
    k0, k1 = ((z - Y0) // STEP for z in ZONES[zone])
    p, q = a.right[k0:k1], b.left[k0:k1]
    p = np.minimum(p, p.min() + deep)
    q = np.minimum(q, q.min() + deep)
    return float(np.mean(np.minimum(p + q, 1.6 * deep)))


def closest(a, b):
    """The smallest gap between two outlines, slants included."""
    return float(min((Side.near(a.right) + b.left).min(), (a.right + Side.near(b.left)).min()))  # fmt: skip
