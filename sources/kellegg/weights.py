"""Every weight from one drawing.

The Bold drawing is taken apart into corners and smooth runs. Each master moves
its edges in or out along the pen's normal, meets the corners again, sets the
heights back to the lines and rounds the corners with its own radius. No step
adds or drops a piece, so all masters carry the same points.
"""

import math

import numpy as np

from geom import (
    V,
    area,
    contours,
    cut,
    ev,
    extremes,
    fit_piece,
    length,
    orient,
    t_at,
    tan0,
    tan1,
    tidy,
    unit,
)
from letters import ASC, CAP, DESC, OV, XH

# dx, dy: how far each upright and level edge moves; round: corner radii against
# Bold; air: share of dx given back to the side bearings; wide: width scale
MASTERS = {
    400: dict(dx=-32, dy=-20, round=0.80, air=-0.30, wide=0.985),
    700: dict(dx=0, dy=0, round=1.0, air=0.0, wide=1.0),
    900: dict(dx=20, dy=11, round=1.08, air=-0.30, wide=1.01),
}
NAMES = {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 900: "Black"}
LOW = {400: 0.84, 900: 0.95}  # lowercase and signs change less than capitals
CORNER = math.radians(9)


# signs with slim uprights lose less in Regular
SLIM = set(
    "plus minus hyphen.case equal plusminus divide multiply logicalnot less greater asciitilde "
    "asciicircum numbersign at asterisk dagger daggerdbl paragraph section "
    "arrowright arrowleft arrowup arrowdown currency circled degree fraction ordbar "
    ""
    "guilsinglleft guilsinglright guillemotleft guillemotright".split()
)

# signs with small gaps gain less in Black
TIGHT = set(
    "section paragraph guillemotleft guillemotright ring.cap ringcomb tbar "
    "breve.cap brevecomb caron.cap caroncomb circumflex.cap circumflexcomb".split()
)


def pen(w, kind="cap", name=""):
    """How far the edges move in one weight."""
    m = dict(MASTERS[w])
    if (name in SLIM or kind == "mark") and w == 400:
        m["dx"], m["dy"] = -17, -15
    elif name in TIGHT and w == 900:
        m["dx"], m["dy"] = 9, 5
    if name == "section" and w == 900:
        m["dx"], m["dy"] = 7, 4
    if kind == "low":
        m["dx"] *= LOW.get(w, 1)
    return m


def turn(a, b):
    u, v = tan1(a), tan0(b)
    return math.atan2(u[0] * v[1] - u[1] * v[0], float(u @ v))


def corners(c):
    return [i for i in range(len(c)) if abs(turn(c[i - 1], c[i])) > CORNER]


def reach(th, r):
    return r * min(math.tan(abs(th) / 2), 1.25)


def sample(s, n=40):
    return np.array([ev(s, t) for t in np.linspace(0, 1, n + 1)])


def merge(a, b):
    p = np.vstack([sample(a), sample(b)[1:]])
    return fit_piece(p, tan0(a), tan1(b))


def absorb(c, convex, concave):
    """Which short pieces beside a corner to join to their smooth neighbors, so
    that no rounding ever swallows a whole piece."""
    c, plan = list(c), []
    while True:
        ks = set(corners(c))
        n = len(c)
        for k in ks:
            th = turn(c[k - 1], c[k])
            need = 1.25 * reach(th, convex if th > 0 else concave) + 6
            last = (k - 1) % n
            if (k + 1) % n not in ks and length(c[k]) < need:
                step = (k, (k + 1) % n)
            elif last not in ks and length(c[last]) < need:
                step = ((k - 2) % n, last)
            else:
                continue
            plan.append(step)
            c = join(c, *step)
            break
        else:
            return plan


def join(c, a, b):
    c = list(c)
    c[a] = merge(c[a], c[b])
    del c[b]
    return c


def align(cs, like):
    """Put the contours and their first points in the order of another set."""
    out, left = [], list(cs)
    assert len(cs) == len(like), (len(cs), len(like))
    for c in like:
        a, kinds, best = np.array([s[0] for s in c]), [len(s) for s in c], None
        for i, d in enumerate(left):
            for k in range(len(d)):
                e = d[k:] + d[:k]
                if [len(s) for s in e] == kinds:
                    far = np.abs(np.array([s[0] for s in e]) - a).sum()
                    if best is None or far < best[0]:
                        best = (far, e, i)
        assert best, ([len(s) for s in c], [[len(s) for s in d] for d in left])
        out.append(best[1])
        left.pop(best[2])
    return out


def cross_at(p, q, near):
    """Where two polylines meet, as (index, index, point), nearest to a point."""
    a, b = p[:-1, None], np.diff(p, axis=0)[:, None]
    c, d = q[None, :-1], np.diff(q, axis=0)[None]
    den = b[..., 0] * d[..., 1] - b[..., 1] * d[..., 0]
    e = c - a
    with np.errstate(divide="ignore", invalid="ignore"):
        s = (e[..., 0] * d[..., 1] - e[..., 1] * d[..., 0]) / den
        t = (e[..., 0] * b[..., 1] - e[..., 1] * b[..., 0]) / den
    hit = np.argwhere((s >= 0) & (s <= 1) & (t >= 0) & (t <= 1))
    if not len(hit):
        return None
    pts = [p[i] + (p[i + 1] - p[i]) * s[i, j] for i, j in hit]
    k = min(range(len(hit)), key=lambda k: math.hypot(*(pts[k] - near)))
    return (*hit[k], pts[k])


def carry(s, a, b, ta, tb):
    """The same curve between new ends: its handles stretch with its box."""
    old, new = s[3] - s[0], b - a
    chord = math.hypot(*new) / math.hypot(*old)
    k = V(chord, chord)
    for i in (0, 1):
        if abs(old[i]) > 0.25 * abs(old[1 - i]):
            k[i] = min(max(new[i] / old[i], 0.3), 3)
    return [
        a,
        a + ta * math.hypot(*((s[1] - s[0]) * k)),
        b - tb * math.hypot(*((s[3] - s[2]) * k)),
        b,
    ]


def spread(c, ks, dx, dy):
    """Move every edge outward (inward when negative) and meet the corners again."""
    n, far = len(c), 150
    lines, ends = [], []
    for i, s in enumerate(c):
        ts = np.linspace(0, 1, 41)
        p = np.array([ev(s, t) for t in ts])
        g = np.array(
            [unit(ev(s, min(t + 0.01, 1)) - ev(s, max(t - 0.01, 0))) for t in ts]
        )
        g[0], g[-1] = tan0(s), tan1(s)
        if i not in ks:
            g[0] = unit(tan1(c[i - 1]) + tan0(s))
        if (i + 1) % n not in ks:
            g[-1] = unit(tan1(s) + tan0(c[(i + 1) % n]))
        lines.append(p + np.c_[g[:, 1] * dx, -g[:, 0] * dy])
        ends.append([g[0], g[-1]])
    for i in ks:
        a, b = lines[i - 1], lines[i]
        al = np.vstack([a, a[-1] + ends[i - 1][1] * far])
        bl = np.vstack([b[0] - ends[i][0] * far, b])
        hit = cross_at(al, bl, (a[-1] + b[0]) / 2)
        if hit is None:
            m = (a[-1] + b[0]) / 2
            lines[i - 1], lines[i] = np.vstack([a[:-1], m]), np.vstack([m, b[1:]])
            continue
        j, k, x = hit
        lines[i - 1] = np.vstack([al[: j + 1], x])
        lines[i] = np.vstack([x, bl[k + 1 :]])
    out = []
    for i, (s, p) in enumerate(zip(c, lines)):
        if len(s) == 2:
            out.append([p[0], p[-1]])
        else:
            ta, tb = ends[i]
            if i in ks:
                ta = unit(p[1] - p[0]) if math.hypot(*(p[1] - p[0])) > 0.5 else ta
            if (i + 1) % n in ks:
                tb = unit(p[-1] - p[-2]) if math.hypot(*(p[-1] - p[-2])) > 0.5 else tb
            out.append(carry(s, p[0], p[-1], ta, tb))
    return out


def rounded(c, ks, convex, concave, turns):
    """Round the corners; the number of pieces depends only on the drawing."""
    if not ks:
        return c
    n = len(c)
    runs = [[c[i % n] for i in range(a, b)] for a, b in zip(ks, ks[1:] + [ks[0] + n])]
    size = [sum(map(length, r)) for r in runs]
    cutoff = [[0, 0] for _ in runs]
    for i, th in enumerate(turns):
        d = reach(th, convex if th > 0 else concave)
        d = min(d, 0.48 * size[i], 0.48 * size[i - 1])
        if len(runs[i]) > 1:
            d = min(d, 0.94 * length(runs[i][0]))
        if len(runs[i - 1]) > 1:
            d = min(d, 0.94 * length(runs[i - 1][-1]))
        cutoff[i][0] = cutoff[i - 1][1] = d
    out = []
    for r, (a, b) in zip(runs, cutoff):
        if a > 0:
            r[0] = cut(r[0], t_at(r[0], a), 1)
        if b > 0:
            r[-1] = cut(r[-1], 0, t_at(r[-1], length(r[-1]) - b))
    for i, r in enumerate(runs):
        out += r
        q0 = runs[(i + 1) % len(runs)][0]
        p, q, u, v = r[-1][-1], q0[0], tan1(r[-1]), tan0(q0)
        th = abs(math.atan2(u[0] * v[1] - u[1] * v[0], float(u @ v)))
        h = math.hypot(*(q - p)) * (2 / 3) / (1 + math.cos(th / 2))
        out.append([p, p + u * h, q - v * h, q])
    return out


def lines_of(kind, e):
    """Heights after the edges moved, and the lines they go back to."""
    if kind == "cap":
        at = [(-OV, -OV - e), (CAP + OV, CAP + OV + e)]
    elif kind == "low":
        at = [(DESC, DESC - e), (-OV, -OV - e), (XH + OV, XH + OV + e)]
        at += [(ASC, ASC + e)]
    elif kind == "mark":
        at = [(0, -e), (158, 158 + e)]
    elif kind == "foot":
        at = [(-8, -8 - e), (92, 92 - e)]
    elif kind == "head":
        at = [(CAP - 90, CAP - 90 + e), (CAP + 10, CAP + 10 + e)]
    else:
        at = [(0, 0), (100, 100)]
    return at


def relevel(c, kind, e):
    at = lines_of(kind, e)
    new, old = np.array(at, float).T

    def y(v):
        if v <= old[0]:
            return new[0] + (v - old[0]) * (new[1] - new[0]) / (old[1] - old[0])
        if v >= old[-1]:
            return new[-1] + (v - old[-1]) * (new[-1] - new[-2]) / (old[-1] - old[-2])
        return float(np.interp(v, old, new))

    return [[V(q[0], y(q[1])) for q in s] for s in c]


def pieces(shape):
    return orient(
        [c for c in map(tidy, contours(shape)) if len(c) > 1 and abs(area(c)) > 400]
    )


def masters(draw, kind, soft, name=""):
    """{weight: contours} with the same pieces in every weight."""
    base = pieces(draw(0))
    drawn = {700: base}
    for w, now in ((400, -1), (900, 1)):
        drawn[w] = align(pieces(draw(now)), base)
    out = {w: [] for w in MASTERS}
    for i, c in enumerate(base):
        plan = absorb(c, *soft)
        for w in MASTERS:
            for step in plan:
                drawn[w][i] = join(drawn[w][i], *step)
        c = drawn[700][i]
        ks = corners(c)
        for w in MASTERS:
            c, m = drawn[w][i], pen(w, kind, name)
            turns = [turn(c[k - 1], c[k]) for k in ks]
            d = spread(c, set(ks), m["dx"], m["dy"]) if w != 700 else c
            d = relevel(d, kind, m["dy"])
            d = [[V((q[0] + m["dx"]) * m["wide"], q[1]) for q in s] for s in d]
            out[w].append(rounded(d, ks, *(v * m["round"] for v in soft), turns))
    return out


def finish(per):
    """Points at the extremes, whole units; splits follow the Bold drawing."""
    out = {w: [] for w in per}
    for i, c in enumerate(per[700]):
        new = {w: [] for w in per}
        for j, s in enumerate(c):
            keep, prev = [], 0
            for t in extremes(s):
                if length(cut(s, prev, t)) > 5 and length(cut(s, t, 1)) > 5:
                    d = 3 * (1 - t) ** 2 * (s[1] - s[0]) + 6 * t * (1 - t) * (
                        s[2] - s[1]
                    )
                    d = d + 3 * t * t * (s[3] - s[2])
                    keep.append((t, 0 if abs(d[0]) < abs(d[1]) else 1))
                    prev = t
            if all(length(per[w][i][j]) < 0.8 for w in per):
                continue
            for w in per:
                q = per[w][i][j]
                at = [0]
                for t, k in keep:
                    own = [x for x in along(q, k) if abs(x - t) < 0.35]
                    at.append(min(own, key=lambda x: abs(x - t)) if own else t)
                at.append(1)
                for n, (a, b) in enumerate(zip(at, at[1:])):
                    p = [v.copy() for v in cut(q, a, b)]
                    if len(p) == 4 and n > 0:
                        p[1][keep[n - 1][1]] = p[0][keep[n - 1][1]]
                    if len(p) == 4 and n < len(keep):
                        p[2][keep[n][1]] = p[3][keep[n][1]]
                    new[w].append([np.round(v) for v in p])
        for w in per:
            for a, b in zip(new[w][-1:] + new[w], new[w]):
                b[0] = a[-1]
            out[w].append(new[w])
    return out


def along(s, k):
    """Parameters where a cubic stops moving in one axis."""
    a, b, c, d = (p[k] for p in s)
    r = np.roots([-a + 3 * b - 3 * c + d, 2 * (a - 2 * b + c), b - a])
    return [float(x.real) for x in r if abs(x.imag) < 1e-9 and 0 < x.real < 1]


def blend(per, w):
    """Any weight between the masters."""
    if w in per:
        return per[w]
    ks = sorted(per)
    lo = max(k for k in ks if k < w)
    hi = min(k for k in ks if k > w)
    t = (w - lo) / (hi - lo)
    return [
        [[np.round(p + (q - p) * t) for p, q in zip(a, b)] for a, b in zip(c, d)]
        for c, d in zip(per[lo], per[hi])
    ]


def same(per):
    shape = {w: [[len(s) for s in c] for c in cs] for w, cs in per.items()}
    return all(v == shape[700] for v in shape.values())
