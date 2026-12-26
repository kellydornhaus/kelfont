"""Curves for Kellegg: eggs, strokes, booleans, corner rounding, cracks.

A shape is a pathops.Path. Contours are lists of segments; a segment is a list
of two points (line) or four points (cubic).
"""

import math

import numpy as np
import pathops


def V(*p):
    return np.array(p, float)


# ---------- segments ----------
def ev(s, t):
    if len(s) == 2:
        return s[0] + (s[1] - s[0]) * t
    a, b, c, d = s
    u = 1 - t
    return a * u**3 + 3 * b * u * u * t + 3 * c * u * t * t + d * t**3


def cut(s, t0, t1):
    if len(s) == 2:
        return [ev(s, t0), ev(s, t1)]

    def split(q, t):
        a, b, c, d = q
        e, f, g = a + (b - a) * t, b + (c - b) * t, c + (d - c) * t
        h, i = e + (f - e) * t, f + (g - f) * t
        j = h + (i - h) * t
        return [a, e, h, j], [j, i, g, d]

    right = split(s, t0)[1] if t0 > 0 else s
    return split(right, (t1 - t0) / (1 - t0))[0] if t1 < 1 else right


def unit(v):
    n = math.hypot(*v)
    return v / n if n > 1e-9 else V(0, 0)


def tan0(s):
    for p in s[1:]:
        if math.hypot(*(p - s[0])) > 0.5:
            return unit(p - s[0])
    return unit(s[-1] - s[0])


def tan1(s):
    for p in s[-2::-1]:
        if math.hypot(*(s[-1] - p)) > 0.5:
            return unit(s[-1] - p)
    return unit(s[-1] - s[0])


def length(s):
    if len(s) == 2:
        return math.hypot(*(s[1] - s[0]))
    p = np.array([ev(s, t) for t in np.linspace(0, 1, 25)])
    return float(np.hypot(*np.diff(p, axis=0).T).sum())


def t_at(s, d):
    """Parameter at arc length d from the start."""
    if len(s) == 2:
        return d / length(s)
    ts = np.linspace(0, 1, 101)
    p = np.array([ev(s, t) for t in ts])
    c = np.r_[0, np.hypot(*np.diff(p, axis=0).T).cumsum()]
    return float(np.interp(d, c, ts))


def extremes(s):
    out = []
    if len(s) == 4:
        for k in (0, 1):
            a, b, c, d = (p[k] for p in s)
            r = np.roots([-a + 3 * b - 3 * c + d, 2 * (a - 2 * b + c), b - a])
            out += [x.real for x in r if abs(x.imag) < 1e-9 and 0 < x.real < 1]
    return sorted(out)


# ---------- fitting ----------
def fit_piece(p, ta, tb):
    """One cubic through sampled points with the end tangents fixed."""
    a, d = p[0], p[-1]
    u = np.r_[0, np.hypot(*np.diff(p, axis=0).T).cumsum()]
    if u[-1] < 1e-6:
        return None
    u = u / u[-1]
    for _ in range(12):
        b0, b1, b2, b3 = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u**3
        rest = p - np.outer(b0 + b1, a) - np.outer(b2 + b3, d)
        m = np.c_[np.r_[b1 * ta[0], b1 * ta[1]], np.r_[-b2 * tb[0], -b2 * tb[1]]]
        (ha, hb), *_ = np.linalg.lstsq(m, np.r_[rest[:, 0], rest[:, 1]], rcond=None)
        chord = math.hypot(*(d - a))
        ha, hb = max(ha, chord * 0.05), max(hb, chord * 0.05)
        s = [a, a + ta * ha, d - tb * hb, d]
        q = np.array([ev(s, t) for t in u])
        d1 = np.array(
            [
                3 * (1 - t) ** 2 * (s[1] - s[0])
                + 6 * t * (1 - t) * (s[2] - s[1])
                + 3 * t * t * (s[3] - s[2])
                for t in u
            ]
        )
        u = np.clip(
            u - ((q - p) * d1).sum(1) / np.maximum((d1 * d1).sum(1), 1e-6), 0, 1
        )
        u[0], u[-1] = 0, 1
        u = np.maximum.accumulate(u)
    return s


def fit(p, closed=False, knots=()):
    """Cubics through dense samples, broken at horizontal and vertical extremes."""
    p = np.asarray(p, float)
    n = len(p)
    if closed:
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        t = np.gradient(p, axis=0)
        t[0], t[-1] = 2 * t[0] - t[1], 2 * t[-1] - t[-2]
    t = t / np.hypot(*t.T)[:, None]
    marks = {}
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        for k in (0, 1):
            if t[i][k] * t[j][k] < 0:
                m = i if abs(t[i][k]) < abs(t[j][k]) else j
                g = V(0, 0)
                g[1 - k] = math.copysign(1, t[m][1 - k])
                marks[m] = g
    if closed:
        ks = sorted(marks)
        spans = [(a, b if b > a else b + n) for a, b in zip(ks, ks[1:] + ks[:1])]
    else:
        marks = {k: v for k, v in marks.items() if 5 < k < n - 6}
        for k, d in knots:  # where a straight run meets a curve
            if all(abs(k - m) > 12 for m in marks) and 12 < k < n - 12:
                marks[k] = d
        marks[0], marks[n - 1] = t[0], t[-1]
        ks = sorted(marks)
        spans = list(zip(ks, ks[1:]))
    out = []
    for a, b in spans:
        q = p[[i % n for i in range(a, b + 1)]]
        out.append(fit_piece(q, marks[a % n], marks[b % n]))
    return out


# ---------- paths ----------
def path(*contours):
    out = pathops.Path()
    pen = out.getPen()
    for c in contours:
        pen.moveTo(tuple(c[0][0]))
        for s in c:
            if len(s) == 2:
                pen.lineTo(tuple(s[1]))
            else:
                pen.curveTo(*(tuple(q) for q in s[1:]))
        pen.closePath()
    return out


def contours(pa):
    out, cur, start = [], [], None
    for verb, pts in pa.segments:
        pts = [V(*q) for q in pts]
        if verb == "moveTo":
            cur, start, last = [], pts[0], pts[0]
        elif verb == "lineTo":
            if math.hypot(*(pts[0] - last)) > 0.4:
                cur.append([last, pts[0]])
                last = pts[0]
        elif verb == "curveTo":
            cur.append([last, *pts])
            last = pts[-1]
        elif verb == "qCurveTo":
            for i, c in enumerate(pts[:-1]):
                e = pts[-1] if i == len(pts) - 2 else (c + pts[i + 1]) / 2
                cur.append([last, last + (c - last) * 2 / 3, e + (c - e) * 2 / 3, e])
                last = e
        else:
            if math.hypot(*(start - last)) > 0.4:
                cur.append([last, start])
            elif cur:
                cur[-1][-1] = start
            if len(cur) > 1:
                out.append(cur)
    return out


def op(kind, a, b):
    return pathops.op(a, b, kind, fix_winding=True)


def add(*shapes):
    out = shapes[0]
    for s in shapes[1:]:
        out = op(pathops.PathOp.UNION, out, s)
    return out


def sub(a, *shapes):
    for s in shapes:
        a = op(pathops.PathOp.DIFFERENCE, a, s)
    return a


def clip(a, b):
    return op(pathops.PathOp.INTERSECTION, a, b)


def poly(*pts):
    p = [V(*q) for q in pts]
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(p, p[1:] + p[:1])) < 0:
        p.reverse()
    return path([[a, b] for a, b in zip(p, p[1:] + p[:1])])


def rect(x0, y0, x1, y1):
    return poly((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def egg(x0, y0, x1, y1, wide=0.41, tilt=0, tip=0.50, seat=0.60, asp=None):
    """The egg, fitted to a box.

    wide: height of the widest point; tilt: degrees, positive leans the narrow
    end right; tip and seat: how full the narrow and the heavy ends are;
    asp: width over height before tilting, for an egg that lies down.
    """
    side = 0.56
    top, right, bot, left = V(0, 1), V(0.5, wide), V(0, 0), V(-0.5, wide)
    up, dn = 1 - wide, wide
    segs = [
        [bot, V(0.5 * seat, 0), V(0.5, wide - dn * side), right],
        [right, V(0.5, wide + up * side), V(0.5 * tip, 1), top],
        [top, V(-0.5 * tip, 1), V(-0.5, wide + up * side), left],
        [left, V(-0.5, wide - dn * side), V(-0.5 * seat, 0), bot],
    ]
    w, h = x1 - x0, y1 - y0
    segs = [[q * V(w if asp is None else h * asp, h) for q in s] for s in segs]
    if tilt:
        a = math.radians(-tilt)
        m = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        p = [m @ ev(s, t) for s in segs for t in np.linspace(0, 1, 90)[:-1]]
        segs = fit(p, closed=True)
    pts = np.array([ev(s, t) for s in segs for t in np.linspace(0, 1, 60)])
    lo, hi = pts.min(0), pts.max(0)
    k = V(w, h) / (hi - lo)
    return path([[(q - lo) * k + V(x0, y0) for q in s] for s in segs])


def spline(knots):
    """Hobby's curve through (x, y, direction in degrees) knots."""
    out = []
    for a, b in zip(knots, knots[1:]):
        p, q = V(*a[:2]), V(*b[:2])
        d = q - p
        base = math.atan2(d[1], d[0])
        th, ph = math.radians(a[2]) - base, base - math.radians(b[2])
        th, ph = (math.remainder(x, 2 * math.pi) for x in (th, ph))

        def vel(x, y):
            sx, sy, cx, cy = math.sin(x), math.sin(y), math.cos(x), math.cos(y)
            n = 2 + math.sqrt(2) * (sx - sy / 16) * (sy - sx / 16) * (cx - cy)
            return n / (
                3 * (1 + 0.5 * (math.sqrt(5) - 1) * cx + 0.5 * (3 - math.sqrt(5)) * cy)
            )

        r = math.hypot(*d)
        ua = V(math.cos(math.radians(a[2])), math.sin(math.radians(a[2])))
        ub = V(math.cos(math.radians(b[2])), math.sin(math.radians(b[2])))
        out.append([p, p + ua * r * vel(th, ph), q - ub * r * vel(ph, th), q])
    return out


def stroke(knots):
    """Outline a spline of (x, y, direction, width) knots."""
    segs = spline(knots)
    pts, wid = [], []
    n = 70
    for i, s in enumerate(segs):
        last = i == len(segs) - 1
        for t in np.linspace(0, 1, n + 1)[: None if last else -1]:
            pts.append(ev(s, t))
            e = t * t * (3 - 2 * t)
            wid.append(knots[i][3] * (1 - e) + knots[i + 1][3] * e)
    p = np.array(pts)
    # even out the samples along the curve
    c = np.r_[0, np.hypot(*np.diff(p, axis=0).T).cumsum()]
    g = np.linspace(0, c[-1], max(120, int(c[-1] / 4)))
    p = np.c_[np.interp(g, c, p[:, 0]), np.interp(g, c, p[:, 1])]
    w = np.interp(g, c, wid)
    t = np.gradient(p, axis=0)
    k = np.ones(5) / 5
    for ax in (0, 1):
        t[2:-2, ax] = np.convolve(t[:, ax], k, "valid")
    t /= np.hypot(*t.T)[:, None]
    nrm = np.c_[-t[:, 1], t[:, 0]]
    left, right = p + nrm * w[:, None] / 2, p - nrm * w[:, None] / 2
    at = []
    for i, k in enumerate(knots[1:-1], 1):
        for q in (knots[i - 1], knots[i + 1]):
            u = unit(V(*q[:2]) - V(*k[:2]))
            d = V(math.cos(math.radians(k[2])), math.sin(math.radians(k[2])))
            if abs(u @ d) > 0.999:
                at.append((int(np.searchsorted(g, c[i * n])), d))
    a = fit(right, knots=at)
    b = fit(left[::-1], knots=[(len(g) - 1 - i, -d) for i, d in at])
    c = [*a, [a[-1][-1], b[0][0]], *b, [b[-1][-1], a[0][0]]]
    return pathops_simplify(path(c))


def pathops_simplify(p):
    q = pathops.Path(p)
    q.simplify(fix_winding=True)
    return q


# ---------- finishing ----------
def area(c):
    p = np.array([ev(s, t) for s in c for t in np.linspace(0, 1, 13)[:-1]])
    q = np.roll(p, -1, 0)
    return float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() / 2)


def rev(c):
    return [s[::-1] for s in c[::-1]]


def inside(pt, c):
    p = np.array([ev(s, t) for s in c for t in np.linspace(0, 1, 13)[:-1]])
    q = np.roll(p, -1, 0)
    hit = (p[:, 1] > pt[1]) != (q[:, 1] > pt[1])
    p, q = p[hit], q[hit]
    x = p[:, 0] + (pt[1] - p[:, 1]) * (q[:, 0] - p[:, 0]) / (q[:, 1] - p[:, 1])
    return int((x > pt[0]).sum()) % 2 == 1


def orient(cs):
    """Ink on the left: outsides counterclockwise, holes clockwise."""
    out = []
    for i, c in enumerate(cs):
        depth = sum(inside(c[0][0], d) for j, d in enumerate(cs) if j != i)
        want = 1 if depth % 2 == 0 else -1
        out.append(c if area(c) * want > 0 else rev(c))
    return out


def tidy(c):
    """Drop crumbs and join pieces that a boolean cut in two."""
    c = [s for s in c]
    i = 0
    while i < len(c) and len(c) > 2:
        if length(c[i]) < 2.0:
            a, b = c[i - 1], c[(i + 1) % len(c)]
            m = (c[i][0] + c[i][-1]) / 2
            a[-1], b[0] = m, m
            del c[i]
        else:
            i += 1
    i = 0
    while i < len(c) and len(c) > 2:
        a, b = c[i], c[(i + 1) % len(c)]
        if len(a) == 2 and len(b) == 2 and tan1(a) @ tan0(b) > 0.99995:
            c[i] = [a[0], b[1]]
            del c[(i + 1) % len(c)]
        else:
            i += 1
    return c


# ---------- the crack ----------
BOLT = [(-36, -34), (76, 24), (60, 82), (126, 176)]  # (depth, along the edge)


def crack(shape, x, y, flip=1, size=1, width=46, depth=1):
    """One crack: in from the edge nearest (x, y), two bends, closing to a point."""
    best = None
    for c in contours(shape):
        q = np.array([ev(s, t) for s in c for t in np.linspace(0, 1, 60)[:-1]])
        d = np.hypot(*(q - V(x, y)).T)
        if best is None or d.min() < best[0]:
            best = (d.min(), q, int(d.argmin()))
    _, q, k = best
    q = np.roll(q, -k, 0)
    away = np.hypot(*np.diff(np.vstack([q, q[:1]]), axis=0).T)
    run = np.r_[0, away.cumsum()]

    def place(depth, along):  # measured from the edge, so the crack follows it
        at = lambda d: V(
            *(np.interp(d % run[-1], run, np.r_[q[:, i], q[:1, i]]) for i in (0, 1))
        )
        u = unit(at(along + 24) - at(along - 24))
        return at(along) + V(-u[1], u[0]) * depth  # ink lies to the left

    p = [place(a * size * depth, b * size * flip) for a, b in BOLT]
    run = np.r_[0, np.cumsum([math.hypot(*(b - a)) for a, b in zip(p, p[1:])])]
    w = width * (1 - (run / run[-1]) ** 1.5)
    lf, rt = [], []
    for i in range(len(p) - 1):
        b = unit(p[i + 1] - p[i])
        a = unit(p[i] - p[i - 1]) if i else b
        m = unit(V(-a[1] - b[1], a[0] + b[0]))
        k = min(1 / max(m @ V(-a[1], a[0]), 0.35), 1.7)
        lf.append(p[i] + m * w[i] / 2 * k)
        rt.append(p[i] - m * w[i] / 2 * k)
    return sub(shape, poly(*rt, p[-1], *lf[::-1]))
