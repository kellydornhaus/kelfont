"""Heavier and lighter drawings made from one finished outline.

Every edge moves out or in along its normal by a share of the stroke it bounds, so thick
strokes change more than thin ones. Letters keep their heights, narrow gaps stay open, and
stones and windows keep their place inside the stroke. No point is added or dropped, so
all weights carry the same points and can be mixed.

A contour is a list of segments; a segment is an array of 2 (straight) or 4 points.
"""

from dataclasses import dataclass

import numpy as np

STEPS = 28  # straight pieces that stand for one curve
SMOOTH = 0.21  # radians: a gentler turn is a smooth point


@dataclass
class Change:
    """How one weight differs from the drawing."""

    up: float  # share of its own width that an upright stroke gains
    level: float  # and a level one
    wide: float  # the whole letter is widened by this first
    air: float  # share of the gain that is added to the sides


def points(s, t):
    t = np.asarray(t, float)[:, None]
    if len(s) == 2:
        return s[0] + (s[1] - s[0]) * t
    m = 1 - t
    return m**3 * s[0] + 3 * m * m * t * s[1] + 3 * m * t * t * s[2] + t**3 * s[3]


def unit(v):
    return v / max(float(np.hypot(*v)), 1e-9)


def start(s):
    return unit(next((p - s[0] for p in s[1:] if np.hypot(*(p - s[0])) > 0.3), s[-1] - s[0]))


def end(s):
    return unit(next((s[-1] - p for p in s[-2::-1] if np.hypot(*(s[-1] - p)) > 0.3), s[-1] - s[0]))


def along(s, t):
    a, b = points(s, [max(t - 0.02, 0), min(t + 0.02, 1)])
    return unit(b - a)


def right(d):
    """The outer side: ink lies on the left of every contour."""
    return np.array([d[1], -d[0]])


def from_skia(path):
    """Contours of a path; ink lies on the left."""
    out = []
    for c in path.contours:
        segs, first, last = [], None, None
        for op, pts in c.segments:
            pts = [np.array(p, float) for p in pts]
            if op == "moveTo":
                first = last = pts[0]
                continue
            if op in ("closePath", "endPath"):
                pts = [first]
            if np.hypot(*(pts[-1] - last)) > 1e-6:
                segs.append(np.array([last, *pts]))
            last = pts[-1]
        out.append(segs)
    return out


def to_skia(contours):
    import pathops

    p = pathops.Path()
    for c in contours:
        p.moveTo(*c[0][0])
        for s in c:
            if len(s) == 2:
                p.lineTo(*s[1])
            else:
                p.cubicTo(*s[1:].ravel())
        p.close()
    return p


class Edges:
    """Flattened contours that answer how far it is to the next edge."""

    def __init__(self, contours):
        a, b, key = [], [], []
        for i, c in enumerate(contours):
            for j, s in enumerate(c):
                n = 1 if len(s) == 2 else STEPS
                p = points(s, np.linspace(0, 1, n + 1))
                a.append(p[:-1])
                b.append(p[1:])
                key += [(i, j, k / n, (k + 1) / n) for k in range(n)]
        self.a, self.b, self.key = np.vstack(a), np.vstack(b), key
        self.d = self.b - self.a

    def hit(self, o, d):
        """Distance to the first edge from o along d and where on it: (contour, segment, t)."""
        e = self.a - o
        den = d[0] * self.d[:, 1] - d[1] * self.d[:, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            r = (e[:, 0] * self.d[:, 1] - e[:, 1] * self.d[:, 0]) / den
            u = (e[:, 0] * d[1] - e[:, 1] * d[0]) / den
        ok = (np.abs(den) > 1e-12) & (r > 0) & (u >= -1e-9) & (u <= 1 + 1e-9)
        if not ok.any():
            return None
        i = int(np.where(ok, r, np.inf).argmin())
        c, s, t0, t1 = self.key[i]
        return float(r[i]), (c, s, t0 + (t1 - t0) * float(np.clip(u[i], 0, 1)))


def gain(edges, at, n, change, scale, t=None):
    """How far an edge with outer normal n moves out; at: some points on it, t: its stroke."""
    e = scale  # step off the edge, past the error of its straight pieces
    u = 1000 * scale
    inner = [edges.hit(p - n * e, -n) for p in at]
    outer = [edges.hit(p + n * e, n) for p in at]
    t = t or float(np.median([h[0] + e if h else 60 * scale for h in inner]))
    g = (
        min(t, 0.185 * u) * change.up / 2 * n[0] ** 2
        + min(t, 0.095 * u) * change.level / 2 * n[1] ** 2
    )
    if g > 0:
        w = min((h[0] + e for h in outer if h), default=u)
        g = min(g, w * float(np.interp(w, [0.03 * u, 0.12 * u], [0.1, 0.24])))
    return g


def held(p, n, heights, scale):
    """True on a foot or a head, which stay on their lines."""
    if abs(n[1]) < 0.9:
        return False
    if n[1] < 0:
        return -26 * scale <= p[1] <= 15 * scale
    return any(h - 15 * scale <= p[1] <= h + 26 * scale for h in heights)


def tip(s, heights, scale):
    """For the blunt end of a serif: which way it points, and which way its free corner lies."""
    d = s[-1] - s[0]
    if len(s) != 2 or not 5 * scale < np.hypot(*d) < 38 * scale or abs(d[0]) > 0.8 * abs(d[1]):
        return None
    side = float(np.sign(right(start(s))[0]))
    lo, hi = sorted((s[0][1], s[1][1]))
    if abs(lo) < 2 * scale:
        return side, 1.0
    if any(abs(hi - h) < 2 * scale for h in heights):
        return side, -1.0
    return None


def serif(c, way, i, side, free, edges, change, scale):
    """Move a serif in one piece with the edge of the stroke it belongs to."""
    s, n = c[i], len(c)
    j = (i + 1) % n
    ahead = (s[1][1] - s[0][1]) * free > 0  # the free corner is the later one
    path, k = [], j if ahead else (i - 1) % n
    while len(c[k]) == 4 and len(path) < 4:
        path.append(k)
        k = (k + 1 if ahead else k - 1) % n
    side_way = None
    if len(c[k]) == 2 and path:
        m = right(start(c[k]))
        v = way[k if ahead else (k + 1) % n]
        if abs(m[0]) > 0.5 and m[0] * side > 0:
            side_way = float(v @ m) / m[0]
    if side_way is None:
        g = gain(
            edges, points(s, (0.3, 0.5, 0.7)), np.array([side, 0.0]), change, scale, 135 * scale
        )
        side_way, path = side * g, []
    lift = free * change.level * abs(s[1][1] - s[0][1])
    for q in path:
        way[(q + 1) % n if ahead else q] = np.array([side_way, 0.0])
    ends = side_way
    if side_way * side > 0:
        # two serifs that point at each other never meet
        near = [
            edges.hit(p + (side * scale, 0), np.array([side, 0.0]))
            for p in points(s, (0.1, 0.5, 0.9))
        ]
        gap = min((h[0] for h in near if h), default=1e9)
        ends = side * min(side_way * side, 0.24 * gap)
    way[j if ahead else i] = np.array([ends, lift])
    way[i if ahead else j] = np.array([ends, 0.0])


def moves(contours, change, heights, scale):
    """The way each corner point goes: one array of (point, 2) for each contour."""
    edges, out = Edges(contours), []
    for c in contours:
        ends = []
        for s in c:
            straight = len(s) == 2
            size = np.hypot(*(s[-1] - s[0]))
            if straight:
                n = right(start(s))
                g = gain(edges, points(s, (0.12, 0.3, 0.5, 0.7, 0.88)), n, change, scale)
                g = 0 if held(points(s, [0.5])[0], n, heights, scale) else g
                ends.append((n, g, n, g, size))
                continue
            row = []
            for t, d in ((0.04, start(s)), (0.96, end(s))):
                p, n = points(s, [t])[0], right(along(s, t))
                g = gain(edges, [p], n, change, scale)
                m = right(d)
                q = s[0] if t < 0.5 else s[-1]
                row += [m, 0 if held(q, m, heights, scale) else g]
            ends.append((*row, size))
        way = []
        for i in range(len(c)):
            (*_, n1, g1, _), (n2, g2, *_) = ends[i - 1], ends[i]
            flat1, flat2 = len(c[i - 1]) == 2, len(c[i]) == 2
            turn = abs(float(np.arctan2(n1[0] * n2[1] - n1[1] * n2[0], n1 @ n2)))
            if turn < SMOOTH:
                g = g1 if flat1 and not flat2 else g2 if flat2 and not flat1 else (g1 + g2) / 2
                g = 0 if 0 in (g1, g2) and abs(n1[1]) > 0.9 else g
                way.append(unit(n1 + n2) * g)
                continue
            most = 2.2 * max(abs(g1), abs(g2), 0.01)
            if (g1 == 0) != (g2 == 0):
                # one side stays: slide along it, no further than a blunt corner would
                n, m, g = (n1, n2, g2) if g1 == 0 else (n2, n1, g1)
                d = right(n)
                w = g / (d @ m) if abs(d @ m) > 0.02 else 0
                level = abs(n[1]) > 0.9  # a foot or a head keeps its line exactly
                way.append((np.array([d[0], 0]) if level else d) * np.clip(w, -most, most))
                continue
            v = np.linalg.lstsq(np.array([n1, n2]), np.array([g1, g2]), rcond=0.12)[0]
            way.append(v * min(1, most / max(np.hypot(*v), 1e-9)))
        for i, s in enumerate(c):
            if flag := tip(s, heights, scale):
                side, free = flag
                serif(c, way, i, side, free, edges, change, scale)
        out.append(shut(c, np.array(way)))
    return edges, out


def shut(c, way):
    """A short piece that would turn round shrinks to a point instead."""
    n = len(c)
    for _ in range(4):
        turned = False
        for i, s in enumerate(c):
            j, old = (i + 1) % n, s[-1] - s[0]
            if (old + way[j] - way[i]) @ old < -1e-6 * (old @ old):
                m = (s[0] + way[i] + s[-1] + way[j]) / 2
                way[i], way[j], turned = m - s[0], m - s[-1], True
        if not turned:
            break
    return way


def carry(s, a, b):
    """The same segment between new ends; handles stretch with the box and keep their way."""
    if len(s) == 2:
        return np.array([a, b])
    old, new = s[3] - s[0], b - a
    chord = np.hypot(*new) / max(np.hypot(*old), 1e-9)
    k = np.array([chord, chord])
    for i in (0, 1):
        if abs(old[i]) > 0.25 * abs(old[1 - i]):
            k[i] = np.clip(new[i] / old[i], 0.35, 2.5)
    h, j = s[1] - s[0], s[3] - s[2]
    return np.array([a, a + unit(h) * np.hypot(*(h * k)), b - unit(j) * np.hypot(*(j * k)), b])


ANGLES = [np.array([np.cos(a), np.sin(a)]) for a in np.linspace(0, np.pi, 60, endpoint=False)]


def set_in(c, edges, way, scale):
    """A stone or window keeps its shape and its place across the stroke, and widens with it."""
    p = np.vstack([points(s, np.linspace(0, 1, 17)) for s in c])
    q = np.roll(p, -1, 0)
    size, half = np.hypot(*(q - p).T), (p + q) / 2
    mid = np.average(half, axis=0, weights=size)
    axes = np.linalg.eigh(np.cov(half.T, aweights=size))[1].T
    chords = []
    for d in ANGLES:
        a, b = edges.hit(mid, d), edges.hit(mid, -d)
        if a and b:
            chords.append((a[0] + b[0], d))
    if not chords:
        return c
    rough = min(chords, key=lambda r: r[0])[1]
    # of the drawing's own two axes, take the one that runs across the stroke
    d = max(axes, key=lambda v: abs(v @ rough))
    best = None
    for k in (0, 25, -25, 50, -50, 80, -80, 120, -120):  # beside a bar, look past it
        o = mid + right(d) * k * scale
        a, b = edges.hit(o, d), edges.hit(o, -d)
        if a and b and (best is None or a[0] + b[0] < 0.93 * best[0]):
            best = (a[0] + b[0], a, b)
    if best is None:
        return c
    t, (da, qa), (db, qb) = best

    def at(q):
        i, s, u = q
        w = way[i]
        return float((w[s] * (1 - u) + w[(s + 1) % len(w)] * u) @ d)

    a, b = at(qa), at(qb)
    k, shift = 1 + (a - b) / t, (a * db + b * da) / t
    turn = np.eye(2) + (k - 1) * np.outer(d, d)
    return [(s - mid) @ turn + mid + shift * d for s in c]


def reweigh(contours, inlay, change, heights, scale=1.0):
    """New contours, piece for piece like the old.

    inlay: "" for the letter itself, "in" for a contour inside a stroke, "own" for an
    ornament that stands by itself and is only carried along.
    """
    solid = [c for c, i in zip(contours, inlay) if not i]
    if not solid:
        return contours
    edges, way = moves(solid, change, heights, scale)
    grown = []
    for c, w in zip(solid, way):
        p = [s[0] + v for s, v in zip(c, w)]
        grown.append([carry(s, p[i], p[(i + 1) % len(c)]) for i, s in enumerate(c)])
    grown = iter(grown)
    out = []
    for c, inner in zip(contours, inlay):
        out.append(
            next(grown) if not inner else set_in(c, edges, way, scale) if inner == "in" else None
        )
    k = np.array([change.wide, 1])
    own = [c for c, i in zip(contours, inlay) if i == "own"]
    away = 0
    if own:
        x = np.vstack([s for c in own for s in c])[:, 0]
        away = (x.min() + x.max()) / 2 * (change.wide - 1)
    return [
        [s + (away, 0) for s in old] if c is None else [s * k for s in c]
        for c, old in zip(out, contours)
    ]


def mixed(a, b, t):
    """The drawing a share t of the way from a to b."""
    return [[p + (q - p) * t for p, q in zip(c, d)] for c, d in zip(a, b)]
