"""Bezier geometry: contours of straight and cubic segments, booleans, stroke-space mapping."""

import math

import numpy as np
import pathops


GRID = 2  # points sit on half units; the fonts are built at 2000 units to the em


class Path:
    """A closed contour. segs holds ("L", p) and ("C", c1, c2, p)."""

    def __init__(self, x, y):
        self.start = (x, y)
        self.segs = []

    def line(self, x, y):
        self.segs.append(("L", (x, y)))
        return self

    def curve(self, x1, y1, x2, y2, x, y):
        self.segs.append(("C", (x1, y1), (x2, y2), (x, y)))
        return self

    def map(self, fn):
        out = Path(*fn(*self.start))
        out.segs = [(s[0], *[fn(*p) for p in s[1:]]) for s in self.segs]
        return out

    def draw(self, pen):
        pen.moveTo(self.start)
        for s in self.segs:
            (pen.lineTo if s[0] == "L" else pen.curveTo)(*s[1:])
        pen.closePath()


def poly(*pts):
    p = Path(*pts[0])
    for q in pts[1:]:
        p.line(*q)
    return p


def to_skia(paths):
    out = pathops.Path()
    for p in paths:
        p.draw(out.getPen())
    return out


def union(*shapes):
    """Union of shapes; each shape is a Path, a list of Paths or a skia path."""
    acc = pathops.Path()
    for s in shapes:
        s = as_skia(s)
        acc = pathops.op(acc, s, pathops.PathOp.UNION, fix_winding=True)
    return acc


def as_skia(s):
    if isinstance(s, pathops.Path):
        return s
    return to_skia(s if isinstance(s, list) else [s])


def cut(a, b):
    return pathops.op(as_skia(a), as_skia(b), pathops.PathOp.DIFFERENCE, fix_winding=True)


def clip(a, b):
    return pathops.op(as_skia(a), as_skia(b), pathops.PathOp.INTERSECTION, fix_winding=True)


# ---- curves -----------------------------------------------------------------


def bez(c, t):
    c = np.asarray(c, float)
    t = np.asarray(t, float)[..., None]
    m = 1 - t
    return m**3 * c[0] + 3 * m * m * t * c[1] + 3 * m * t * t * c[2] + t**3 * c[3]


class Spine:
    """Chain of cubics, addressed by arc length measured from `origin` (a point on it)."""

    def __init__(self, cubics, origin=None):
        pts = [bez(c, np.linspace(0, 1, 801))[(0 if i == 0 else 1) :] for i, c in enumerate(cubics)]
        self.p = np.concatenate(pts)
        d = np.hypot(*np.diff(self.p, axis=0).T)
        self.s = np.concatenate([[0], np.cumsum(d)])
        tan = np.gradient(self.p, self.s, axis=0)
        self.t = tan / np.hypot(*tan.T)[:, None]
        if origin is None:
            o = self.s[-1] / 2
        else:
            o = self.s[np.argmin(np.hypot(*(self.p - np.array(origin)).T))]
        self.s = self.s - o
        self.lo, self.hi = self.s[0], self.s[-1]

    def eased(self, keep):
        """The same spine with its bend relaxed towards the tangent at the origin."""
        out = Spine.__new__(Spine)
        o = np.array([np.interp(0, self.s, self.p[:, k]) for k in (0, 1)])
        t = unit(np.array([np.interp(0, self.s, self.t[:, k]) for k in (0, 1)]))
        out.p = keep * self.p + (1 - keep) * (o + self.s[:, None] * t)
        tan = np.gradient(out.p, self.s, axis=0)
        out.s, out.t = self.s, tan / np.hypot(*tan.T)[:, None]
        out.lo, out.hi = self.lo, self.hi
        return out

    def at(self, s, w):
        """Point w to the right of the spine at arc length s."""
        x = np.interp(s, self.s, self.p[:, 0])
        y = np.interp(s, self.s, self.p[:, 1])
        tx = np.interp(s, self.s, self.t[:, 0])
        ty = np.interp(s, self.s, self.t[:, 1])
        return np.stack([x + ty * w, y - tx * w], -1)


def line_spine(x0, y0, x1, y1, origin=None):
    a, b = np.array([x0, y0], float), np.array([x1, y1], float)
    return Spine([[a, a + (b - a) / 3, a + 2 * (b - a) / 3, b]], origin)


def fit(q, ta, tb):
    """Least-squares cubic through samples q with end tangents ta (out) and tb (in)."""
    u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    u /= u[-1]
    best = None
    for _ in range(12):
        m = 1 - u
        b0, b1, b2, b3 = m**3, 3 * m * m * u, 3 * m * u * u, u**3
        r = q - np.outer(b0 + b1, q[0]) - np.outer(b2 + b3, q[-1])
        a = np.concatenate(
            [np.stack([b1 * ta[0], -b2 * tb[0]], 1), np.stack([b1 * ta[1], -b2 * tb[1]], 1)]
        )
        h, *_ = np.linalg.lstsq(a, np.concatenate([r[:, 0], r[:, 1]]), rcond=None)
        chord = np.hypot(*(q[-1] - q[0]))
        h = np.clip(h, chord * 0.05, chord * 1.5)
        c = np.array([q[0], q[0] + ta * h[0], q[-1] - tb * h[1], q[-1]])
        dense = bez(c, np.linspace(0, 1, 400))
        dist = np.hypot(q[:, None, 0] - dense[None, :, 0], q[:, None, 1] - dense[None, :, 1])
        err = dist.min(1).max()
        if best is None or err < best[0]:
            best = (err, c)
        u = np.maximum.accumulate(dist.argmin(1) / 399)
        u[0], u[-1] = 0, 1
    return best


def unit(v):
    return v / max(np.hypot(*v), 1e-9)


def wrap(path, spine):
    """Carry a contour drawn in stroke space (w, s) onto a curved spine, refitting real cubics."""

    def f(ws):
        return spine.at(ws[..., 1], ws[..., 0])

    tol = getattr(path, "tol", 0.3)
    out = Path(*f(np.array(path.start, float)))
    cur = np.array(path.start, float)

    def emit(c, depth=0):
        q = f(bez(c, np.linspace(0, 1, 60)))
        e = 1e-3
        ta = unit(f(bez(c, np.array(e))) - q[0])
        tb = unit(q[-1] - f(bez(c, np.array(1 - e))))
        err, k = fit(q, ta, tb)
        if err > tol and depth < 3:
            a, b, cc, d = c
            ab, bc, cd = (a + b) / 2, (b + cc) / 2, (cc + d) / 2
            abc, bcd = (ab + bc) / 2, (bc + cd) / 2
            m = (abc + bcd) / 2
            emit(np.array([a, ab, abc, m]), depth + 1)
            emit(np.array([m, bcd, cd, d]), depth + 1)
        else:
            out.curve(*k[1], *k[2], *k[3])

    for s in path.segs:
        end = np.array(s[-1], float)
        if s[0] == "L" and abs(end[1] - cur[1]) < 1e-9:
            out.line(*f(end))
            cur = end
            continue
        if s[0] == "L":
            c = np.array([cur, cur + (end - cur) / 3, cur + 2 * (end - cur) / 3, end])
        else:
            c = np.array([cur, *map(np.array, s[1:])], float)
        emit(c)
        cur = end
    return out


def hermite(nodes, k=0.5523):
    """Cubics through nodes (x, y, heading in degrees, width[, reach in, reach out])."""
    out = []
    for a, b in zip(nodes, nodes[1:]):
        d = np.array([b[0] - a[0], b[1] - a[1]], float)
        u, v = (np.array([np.cos(np.radians(n[2])), np.sin(np.radians(n[2]))]) for n in (a, b))
        ra = a[5] if len(a) > 5 else 1
        rb = b[4] if len(b) > 4 else 1
        least = 0.2 * np.hypot(*d)
        p, q = np.array(a[:2], float), np.array(b[:2], float)
        c1 = p + u * max(k * abs(d @ u), least) * ra
        c2 = q - v * max(k * abs(d @ v), least) * rb
        out.append(np.array([p, c1, c2, q]))
    return out


def brush(nodes, k=0.5523):
    """Stroke of changing width along a smooth line. Returns (outline, spine measured from 0)."""
    cub = hermite(nodes, k)
    sp = Spine(cub, nodes[0][:2])
    sp.s = sp.s - sp.s[0]
    sp.lo, sp.hi = sp.s[0], sp.s[-1]
    at = [0.0]
    for c in cub:
        at.append(
            at[-1] + float(np.hypot(*np.diff(bez(c, np.linspace(0, 1, 801)), axis=0).T).sum())
        )
    at[-1] = float(sp.hi)
    w = [n[3] / 2 for n in nodes]
    p = Path(-w[0], 0).line(w[0], 0)
    for i in range(len(cub)):
        d = (at[i + 1] - at[i]) / 3
        p.curve(w[i], at[i] + d, w[i + 1], at[i + 1] - d, w[i + 1], at[i + 1])
    p.line(-w[-1], at[-1])
    for i in range(len(cub) - 1, -1, -1):
        d = (at[i + 1] - at[i]) / 3
        p.curve(-w[i + 1], at[i + 1] - d, -w[i], at[i] + d, -w[i], at[i])
    return wrap(p, sp), sp


def recentre(sp, x, y):
    """The spine measured from its point nearest (x, y)."""
    s = sp.s[np.argmin(np.hypot(*(sp.p - np.array([x, y])).T))]
    out = Spine.__new__(Spine)
    out.p, out.t, out.s = sp.p, sp.t, sp.s - s
    out.lo, out.hi = out.s[0], out.s[-1]
    return out


def mid(a, b):
    """Medial cubic of two matched edges."""
    return (np.asarray(a, float) + np.asarray(b, float)) / 2


# ---- finishing --------------------------------------------------------------


def contours(skia):
    """Rounded, cleaned contours from a skia path: list of [start, segs]."""
    from fontTools.pens.recordingPen import RecordingPen

    pen = RecordingPen()
    skia.draw(pen)
    res, cur = [], None

    def r(p):
        return (round(p[0] * GRID) / GRID, round(p[1] * GRID) / GRID)

    for op, a in pen.value:
        if op == "moveTo":
            cur = [r(a[0]), []]
        elif op == "lineTo":
            cur[1].append(("L", r(a[0])))
        elif op == "curveTo":
            cur[1].append(("C", r(a[0]), r(a[1]), r(a[2])))
        elif op == "qCurveTo":
            p0 = cur[1][-1][-1] if cur[1] else cur[0]
            q, p1 = a[0], a[-1]
            if len(a) != 2:
                raise ValueError("compound quadratic from boolean")
            c1, c2 = ([(p[k] + 2 * q[k]) / 3 for k in (0, 1)] for p in (p0, p1))
            cur[1].append(("C", r(c1), r(c2), r(p1)))
        elif op in ("closePath", "endPath"):
            res.append(cur)
    return [c for c in (tidy(*c) for c in res) if c]


def tidy(start, segs):
    """Drop stubs a unit or two long, then near-collinear straight points."""
    if segs and segs[-1][-1] != start:
        segs = segs + [("L", start)]
    while True:
        pts = [s[-1] for s in segs]
        i = next((i for i in range(len(segs)) if math.dist(pts[i - 1], pts[i]) < 2.5), None)
        if i is None:
            return merge(segs)
        if len(segs) < 4:
            return None
        segs[i - 1] = (*segs[i - 1][:-1], pts[i])
        del segs[i]


def merge(segs):
    """Drop zero-length and near-collinear straight points."""
    changed = True
    while changed and len(segs) > 2:
        changed = False
        n = len(segs)
        for i in range(n):
            p0 = segs[i - 1][-1]
            s = segs[i]
            if s[-1] == p0 or (
                s[0] == "L" and math.dist(s[-1], p0) < 2.5
            ):  # snap a stub: previous end moves onto this end
                prev = segs[i - 1]
                segs[i - 1] = (*prev[:-1], s[-1])
                del segs[i]
                changed = True
                break
            nx = segs[(i + 1) % n]
            if s[0] == "L" and nx[0] == "L":
                a, b, c = p0, s[-1], nx[-1]
                area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
                dot = (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1])
                if dot > 0 and area / max(math.dist(a, c), 1) < 0.8:
                    del segs[i]
                    changed = True
                    break
    if len(segs) < 3 and all(s[0] == "L" for s in segs):
        return None
    return [segs[-1][-1], segs]


def flatten(c, n=24):
    pts, cur = [], c[0]
    for s in c[1]:
        if s[0] == "L":
            pts.append(s[1])
        else:
            pts += [tuple(p) for p in bez([cur, *s[1:]], np.linspace(0, 1, n + 1)[1:])]
        cur = s[-1]
    return pts


def area(c):
    p = np.array(flatten(c))
    q = np.roll(p, -1, 0)
    return float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() / 2)


def reverse(c):
    start, segs = c
    pts = [start] + [s[-1] for s in segs]
    out = []
    for i in range(len(segs) - 1, -1, -1):
        s = segs[i]
        out.append(("L", pts[i]) if s[0] == "L" else ("C", s[2], s[1], pts[i]))
    return [pts[-1], out]
