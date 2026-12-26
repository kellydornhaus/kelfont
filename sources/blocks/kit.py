"""Pieces for drawing: every shape is made in all master weights at once.

A Glyph holds {weight: (contours, advance width)}. All steps keep the number and
order of points, so the masters always fit together.
"""

import math

import numpy as np

import weights as W

WEIGHTS = (100, 400, 900)
UP = {100: 92, 400: 208, 900: 238}  # upright strokes
LEVEL = {100: 80, 400: 150, 900: 172}  # level strokes
BAR = {100: 62, 400: 88, 900: 98}  # crossbars that share room with a letter


class Glyph(dict):
    """{weight: (contours, width)}"""

    def map(self, f, wide=None):
        """f(points, weight) for every point, wide(width, weight) for widths."""
        return Glyph(
            {
                w: (
                    [[f(s, w) for s in c] for c in cs],
                    wide(a, w) if wide else a,
                )
                for w, (cs, a) in self.items()
            }
        )

    def shift(self, dx=0, dy=0, grow=False):
        def move(p, w):
            return p + (pick(dx, w), pick(dy, w))

        return self.map(move, (lambda a, w: a + pick(dx, w)) if grow else None)

    def scale(self, x, y=None, wide=True):
        y = x if y is None else y
        turn = x * y < 0
        out = self.map(lambda p, w: p * (x, y), lambda a, w: a * abs(x) if wide else a)
        return out.turned() if turn else out

    def turned(self):
        return Glyph({w: ([back(c) for c in cs], a) for w, (cs, a) in self.items()})

    def rotate(self, degrees, x=0, y=0):
        a = math.radians(degrees)
        m = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
        return self.map(
            lambda p, w: (p - (pick(x, w), pick(y, w))) @ m + (pick(x, w), pick(y, w))
        )

    def wide(self, f):
        return Glyph({w: (cs, pick(f, w)) for w, (cs, _) in self.items()})

    def plus(self, *others):
        return Glyph(
            {
                w: (cs + [c for o in others for c in o[w][0]], a)
                for w, (cs, a) in self.items()
            }
        )

    def only(self, *which):
        return Glyph({w: ([cs[i] for i in which], a) for w, (cs, a) in self.items()})

    def heavier(self, t):
        """The same letter with its weights moved along, for small copies."""
        at = {100: t, 400: None, 900: None}

        def mix(a, b, k):
            return (
                [
                    [p * (1 - k) + q * k for p, q in zip(c, d)]
                    for c, d in zip(a[0], b[0])
                ],
                a[1] * (1 - k) + b[1] * k,
            )

        return Glyph(
            {
                100: mix(self[100], self[400], at[100]),
                400: mix(self[400], self[900], t),
                900: self[900],
            }
        )

    def box(self, w):
        lo, hi = W.box(self[w][0])
        return lo[0], lo[1], hi[0], hi[1]

    def middle(self, w):
        x0, y0, x1, y1 = self.box(w)
        return (x0 + x1) / 2, (y0 + y1) / 2

    def edge(self, w, y, side):
        """The leftmost (-1) or rightmost (1) ink at a height."""
        xs = crossings(self[w][0], y)
        return min(xs) if side < 0 else max(xs)

    def edges(self, w, y):
        return sorted(crossings(self[w][0], y))


def crossings(contours, y):
    xs = []
    for c in contours:
        p = W.flat(c)
        q = np.roll(p, -1, 0)
        hit = (p[:, 1] - y) * (q[:, 1] - y) < 0
        t = (y - p[hit, 1]) / (q[hit, 1] - p[hit, 1])
        xs += list(p[hit, 0] + t * (q[hit, 0] - p[hit, 0]))
    return xs


def pick(v, w):
    if callable(v):
        return v(w)
    return v[w] if isinstance(v, dict) else v


def back(c):
    return [s[::-1].copy() for s in reversed(c)]


def make(f):
    """A glyph from f(weight) -> (contours, width)."""
    return Glyph({w: f(w) for w in WEIGHTS})


# --- outlines ---------------------------------------------------------------


def polygon(points, soft=0, hole=False):
    """A closed shape with straight edges; outward corners are softened."""
    p = [np.array(q, float) for q in points]
    n = len(p)
    if sum(cross(p[i - 1], p[i]) for i in range(n)) < 0:
        p = p[::-1]
    out, last = [], None
    ends = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = W.unit(b - a), W.unit(c - b)
        bend = math.atan2(cross(u, v), u @ v)
        r = 0
        if soft:  # every corner gets a piece, so all weights have the same points
            r = (
                2
                if bend <= 0.3
                else min(
                    soft * math.tan(min(bend, 1.9) / 2) + 2,
                    0.42 * np.hypot(*(b - a)),
                    0.42 * np.hypot(*(c - b)),
                )
            )
        ends.append((b - u * r, b, b + v * r, r))
    for i in range(n):
        s, corner, e, r = ends[i]
        last = ends[i - 1][2]
        out.append(np.array([last, s]))
        if r:
            out.append(np.array([s, s + (corner - s) * 0.6, e + (corner - e) * 0.6, e]))
    return back(out) if hole else out


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def smooth(points, hole=False):
    """A closed curve through (x, y, angle) or corners (x, y, in, out)."""
    out = []
    n = len(points)
    for i in range(n):
        a, b = points[i], points[(i + 1) % n]
        s = np.array([a[:2], a[:2], b[:2], b[:2]], float)
        s[1:3] = s[0] + (s[3] - s[0]) / 3, s[0] + (s[3] - s[0]) * 2 / 3
        W.aim(s, a[-1], b[2])
        out.append(s)
    if W.area(out) < 0:
        out = back(out)
    return back(out) if hole else out


def offset(line, wide):
    """Both sides of an open line of points, mitred. wide: one or per point."""
    p = [np.array(q, float) for q in line]
    n = len(p)
    if not isinstance(wide, (list, tuple)):
        wide = [wide] * n
    left, right = [], []
    for i in range(n):
        u = W.unit(p[i] - p[i - 1]) if i else W.unit(p[1] - p[0])
        v = W.unit(p[i + 1] - p[i]) if i < n - 1 else u
        m = W.unit(W.left(u) + W.left(v))
        k = wide[i] / 2 / max(0.45, m @ W.left(u))
        left.append(p[i] + m * k)
        right.append(p[i] - m * k)
    return left, right


def tube(line, wide, soft, round_, tilt=(0, 0)):
    """A stroke along a line: straight pieces, or one flowing curve."""
    left, right = offset(line, wide)
    d0 = W.unit(np.array(line[0], float) - line[1])
    d1 = W.unit(np.array(line[-1], float) - line[-2])
    right[0] = right[0] + d0 * tilt[0]
    left[-1] = left[-1] + d1 * tilt[1]
    if not round_:
        return polygon(right + left[::-1], soft)
    return (
        flow(right)
        + close(right[-1], left[-1])
        + flow(left[::-1])
        + close(left[0], right[0])
    )


def close(a, b):
    return [np.array([a, b], float)]


def flow(points):
    """An open curve through points."""
    p = [np.array(q, float) for q in points]
    n = len(p)
    ways = []
    for i in range(n):
        if i == 0:
            ways.append(None)
        elif i == n - 1:
            ways.append(None)
        else:
            a, b = np.hypot(*(p[i] - p[i - 1])), np.hypot(*(p[i + 1] - p[i]))
            ways.append(W.unit((p[i] - p[i - 1]) / a * b + (p[i + 1] - p[i]) / b * a))
    out = []
    for i in range(n - 1):
        d = p[i + 1] - p[i]
        u, v = ways[i], ways[i + 1]
        if u is None and v is None:
            u = v = W.unit(d)
        elif u is None:
            u = mirror(v, d)
        elif v is None:
            v = mirror(u, d)
        s = np.array([p[i], p[i], p[i + 1], p[i + 1]])
        W.aim(s, angle(u), angle(v))
        out.append(s)
    return out


def mirror(u, d):
    d = W.unit(d)
    return 2 * (u @ d) * d - u


def angle(u):
    return math.degrees(math.atan2(u[1], u[0]))
