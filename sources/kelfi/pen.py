"""Drawing tools: strokes with two edges, superellipse rings and polygons.

Every shape returns closed contours of cubic segments. A contour is
[start, seg, seg...]; a segment is ("L", p) or ("C", h1, h2, p).
The number of points never depends on the weight, so masters interpolate.
"""

from math import acos, atan2, cos, hypot, pi, radians, sin, tan

import numpy as np

K = 0.69  # curve tension: 0.552 is an ellipse, higher is a superellipse


def V(x, y):
    return np.array([x, y], float)


def unit(a):
    return V(cos(radians(a)), sin(radians(a)))


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def meet(p, d, q, e):
    """Point where line p+d meets line q+e."""
    return p + d * (cross(q - p, e) / cross(d, e))


class N:
    """A stroke node: position, travel angle, thickness, and which edge sits
    on the position (l, r or c). k is the tension of the curve arriving, j of its
    first handle when that differs."""

    def __init__(self, x, y, a, w, side="c", k=None, ki=None, j=None):
        self.d = unit(a)
        n = V(-self.d[1], self.d[0])
        p = V(x, y)
        off = {"l": 0, "c": 0.5, "r": 1}[side]
        self.L = p + n * w * off
        self.R = self.L - n * w
        self.w, self.k, self.ki, self.j = w, k, ki, j


def edge(p, d, q, e, k, j=None):
    if abs(cross(d, e)) < 1e-6:
        return ("L", q)
    i = meet(p, d, q, e)
    return ("C", p + (i - p) * (j or k), q + (i - q) * k, q)


def split(p0, seg, t):
    if seg[0] == "L":
        m = p0 + (seg[1] - p0) * t
        return ("L", m), ("L", seg[1])
    a, b, c = seg[1:]
    ab, bc, cd = p0 + (a - p0) * t, a + (b - a) * t, b + (c - b) * t
    x, y = ab + (bc - ab) * t, bc + (cd - bc) * t
    m = x + (y - x) * t
    return ("C", ab, x, m), ("C", y, cd, c)


def at(p0, seg, t):
    return split(p0, seg, t)[0][-1]


def back_off(p0, seg, r):
    """Parameter on seg at distance r before its end."""
    lo, hi = 0.0, 1.0
    end = seg[-1]
    for _ in range(40):
        m = (lo + hi) / 2
        if hypot(*(at(p0, seg, m) - end)) > r:
            lo = m
        else:
            hi = m
    return lo


def reverse(c):
    pts = [c[0]]
    out = []
    for s in c[1:]:
        out.append((pts[-1], s))
        pts.append(s[-1])
    r = [pts[-1]]
    for p, s in reversed(out):
        r.append(("L", p) if s[0] == "L" else ("C", s[2], s[1], p))
    return r


def tail_of(p0, seg):
    """Control point the end of seg comes from."""
    return p0 if seg[0] == "L" else seg[2]


def head_of(c):
    """Control point the start of a contour heads for."""
    return c[1][1]


def round_corners(contour, radii):
    """radii maps the index of an on-curve point to a corner radius.
    The contour returns to its start; index 0 is that shared point.
    Open corners share one curvature; sharp ones keep a little of
    their point, so a leaning leg does not end in a knob."""
    n = len(contour) - 1
    starts = [contour[0]] + [s[-1] for s in contour[1:]]
    segs = [(starts[i], contour[i + 1]) for i in range(n)]
    corner = {}
    for i, r in radii.items():
        prev, nxt = (i - 1) % n, i % n
        p0, s = segs[prev]
        q0, u = segs[nxt]
        ur = reverse([q0, u])
        near, far = at(p0, s, 0.98) - q0, at(ur[0], ur[1], 0.98) - q0
        cosine = near.dot(far) / hypot(*near) / hypot(*far)
        phi = pi - acos(max(-1, min(1, cosine)))
        t = tan(phi / 2)
        reach = r * min(1.25, t)
        k = 1.1 * 4 / 3 * tan(phi / 4) / t
        if t > 1:
            k += 0.12 * min(1, t - 1)
        s1, _ = split(p0, s, back_off(p0, s, reach))
        segs[prev] = (p0, s1)
        keep, _ = split(ur[0], ur[1], back_off(ur[0], ur[1], reach))
        f = reverse([ur[0], keep])
        segs[nxt] = (f[0], f[1])
        a, b = s1[-1], f[0]
        u, v = a - tail_of(p0, s1), head_of(f) - b
        flat = abs(cross(u, v)) < 0.05 * hypot(*u) * hypot(*v) + 1e-9
        tip = q0 if flat else meet(a, u, b, v)
        corner[i % n] = (b, ("C", a + (tip - a) * k, b + (tip - b) * k, b))
    out = []
    for i in range(n):
        if i == 0:
            out.append(corner[0][0] if 0 in corner else segs[0][0])
        elif i in corner:
            out.append(corner[i][1])
        out.append(segs[i][1])
    if 0 in corner:
        out.append(corner[0][1])
    return out


def cross_line(p0, seg, line):
    """Parameter where seg first crosses the line (x, y, angle)."""
    q, d = V(line[0], line[1]), unit(line[2])
    side = [cross(d, at(p0, seg, i / 64) - q) for i in range(65)]
    for i in range(64):
        if side[i] * side[i + 1] <= 0:
            lo, hi = i / 64, (i + 1) / 64
            for _ in range(40):
                m = (lo + hi) / 2
                if cross(d, at(p0, seg, m) - q) * side[i] > 0:
                    lo = m
                else:
                    hi = m
            return lo
    raise ValueError(f"cut line misses the stroke: {line}")


def cut_end(node, cut):
    """Move the two edge ends along the travel direction onto the cut."""
    if cut is None:
        return
    c = (node.L + node.R) / 2
    d = unit(cut)
    node.L = meet(node.L, node.d, c, d)
    node.R = meet(node.R, node.d, c, d)


def stroke(nodes, r0=(0, 0), r1=(0, 0), cut0=None, cut1=None, trim0=None, trim1=None):
    """trim0 and trim1 are lines (x, y, angle): the curve is drawn whole and
    cut there, so an open letter keeps the shape of the closed one. r0 and r1 are the corner radii (left, right as seen leaving the
    stroke) at the start and the end; cuts are angles of the end cuts."""
    cut_end(nodes[0], cut0)
    cut_end(nodes[-1], cut1)
    left, right = [nodes[0].L], [nodes[0].R]
    for a, b in zip(nodes, nodes[1:]):
        turn = cross(a.d, b.d)
        k = b.k or K
        ki = b.ki or k
        kl, kr = (ki, k) if turn > 0 else (k, ki)
        left.append(edge(a.L, a.d, b.L, b.d, kl, b.j))
        right.append(edge(a.R, a.d, b.R, b.d, kr, b.j))
    for e in (left, right):
        if trim1:
            e[-1] = split(e[-2][-1] if len(e) > 2 else e[0], e[-1], cross_line(e[-2][-1], e[-1], trim1))[0]
        if trim0:
            r = reverse(e[:2])
            r = reverse([r[0], split(r[0], r[1], cross_line(r[0], r[1], trim0))[0]])
            e[0], e[1] = r
    # right edge forward, across the end, left edge back, across the start
    c = right + [("L", left[-1][-1])] + reverse(left)[1:] + [("L", right[0])]
    n = len(nodes) - 1
    radii = {}
    for idx, r in ((n, r1[1]), (n + 1, r1[0]), (2 * n + 1, r0[1]), (0, r0[0])):
        if r:
            radii[idx] = r
    return round_corners(c, radii) if radii else c


def ellipse(x0, y0, x1, y1, k=K):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ps = [(V(x1, cy), 90), (V(cx, y1), 180), (V(x0, cy), 270), (V(cx, y0), 0)]
    ps.append(ps[0])
    c = [ps[0][0]]
    for (p, a), (q, b) in zip(ps, ps[1:]):
        c.append(edge(p, unit(a), q, unit(b), k))
    return c


def ring(x0, y0, x1, y1, tv, th, k=K, ki=None, thb=None):
    """thb is the bottom thickness when it differs from the top."""
    inner = ellipse(x0 + tv, y0 + (thb or th), x1 - tv, y1 - th, ki or k)
    return [ellipse(x0, y0, x1, y1, k), reverse(inner)]


def poly(*pts):
    """Counterclockwise polygon; a point may carry a radius as (x, y, r)."""
    ps = [V(p[0], p[1]) for p in pts]
    c = [ps[0]] + [("L", p) for p in ps[1:]] + [("L", ps[0])]
    radii = {i: p[2] for i, p in enumerate(pts) if len(p) > 2 and p[2]}
    return round_corners(c, radii) if radii else c


def rect(x0, y0, x1, y1, bl=0, br=0, tr=0, tl=0):
    return poly((x0, y0, bl), (x1, y0, br), (x1, y1, tr), (x0, y1, tl))


def bar(x0, y0, x1, y1, w, c0=0, c1=0, r0=(0, 0), r1=(0, 0)):
    """Straight stroke from one point to another, ends cut at angles."""
    a = atan2(y1 - y0, x1 - x0) * 57.29577951308232
    return stroke([N(x0, y0, a, w), N(x1, y1, a, w)], r0, r1, c0, c1)


def mapped(contours, f, flip=False):
    out = []
    for c in contours:
        d = [f(c[0])]
        for s in c[1:]:
            d.append((s[0],) + tuple(f(p) for p in s[1:]))
        out.append(reverse(d) if flip else d)
    return out


def shift(cs, dx, dy=0):
    return mapped(cs, lambda p: p + V(dx, dy))


def turn(cs, w, h):
    """Half turn inside the box 0..w, 0..h."""
    return mapped(cs, lambda p: V(w, h) - p)
