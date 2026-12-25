"""Turn drawn shapes into final contours: inlay cut, points at extremes, directions set."""

import math

import numpy as np
from shapely.geometry import Polygon

from geom import GRID, Path, area, bez, contours, cut, flatten, reverse, tidy, union


def flat(marks):
    for m in marks:
        if isinstance(m, list):
            yield from flat(m)
        else:
            yield m


def finish(body, marks, plain=False):
    """Cut the inlay and return clean, rounded, directed contours."""
    shape = union(body)
    if not plain:
        for m in flat(marks):
            shape = cut(shape, m)
    cs = [extremes(c) for c in contours(shape)]
    cs.sort(key=lambda c: -abs(area(c)))
    return orient(cs)


def split(c, t):
    p = [np.asarray(q, float) for q in c]
    a, b, d = (p[i] + (p[i + 1] - p[i]) * t for i in range(3))
    e, f = a + (b - a) * t, b + (d - b) * t
    m = e + (f - e) * t
    return (p[0], a, e, m), (m, f, d, p[3])


def extremes(contour):
    """Add points where a curve turns, unless the turn is a unit or so from its end."""
    cur, out = contour[0], []
    for s in contour[1]:
        if s[0] == "L":
            out.append(s)
            cur = s[1]
            continue
        c = np.array([cur, *s[1:]], float)
        ts = []
        for k in (0, 1):
            a, b, d = np.diff(c[:, k])
            for t in np.roots([a - 2 * b + d, 2 * (b - a), a]):
                if abs(t.imag) < 1e-9 and 0.02 < t.real < 0.98:
                    t = float(t.real)
                    x = bez(c, t)[k]
                    if min(abs(x - c[0][k]), abs(x - c[3][k])) > 1.2:
                        ts.append(t)
        rest, used = [tuple(q) for q in c], 0.0
        for t in sorted(ts):
            u = (t - used) / (1 - used)
            left, rest = split(rest, u)
            if math.dist(left[0], left[3]) > 8 and math.dist(rest[0], rest[3]) > 8:
                out.append(
                    (
                        "C",
                        *[
                            tuple((np.round(np.asarray(q) * GRID) / GRID).tolist())
                            for q in left[1:]
                        ],
                    )
                )
                used = t
            else:
                rest = split_undo(left, rest, u)
        out.append(
            ("C", *[tuple((np.round(np.asarray(q) * GRID) / GRID).tolist()) for q in rest[1:]])
        )
        cur = s[-1]
    return tidy(contour[0], out)


def split_undo(left, rest, u):
    """The curve that `split` at u turned into these two."""
    p0, a = left[0], left[1]
    p3, d = rest[3], rest[2]
    return (p0, p0 + (a - p0) / u, p3 + (d - p3) / (1 - u), p3)


def orient(cs):
    """Outer contours run counterclockwise, holes clockwise."""
    polys = [Polygon(flatten(c)).buffer(0) for c in cs]
    out = []
    for i, c in enumerate(cs):
        q = polys[i].representative_point()
        depth = sum(
            polys[j].contains(q) for j in range(len(cs)) if j != i and polys[j].area > polys[i].area
        )
        out.append(c if (area(c) > 0) == (depth % 2 == 0) else reverse(c))
    return out


def moved(cs, dx, dy=0):
    def m(p):
        return (round((p[0] + dx) * GRID) / GRID, round((p[1] + dy) * GRID) / GRID)

    return [[m(s), [(g[0], *[m(p) for p in g[1:]]) for g in segs]] for s, segs in cs]


def bounds(cs):
    pts = np.array([p for c in cs for p in flatten(c)])
    return (*pts.min(0), *pts.max(0))


def ring_paths(cs):
    out = []
    for start, segs in cs:
        p = Path(*start)
        p.segs = list(segs)
        out.append(p)
    return out
