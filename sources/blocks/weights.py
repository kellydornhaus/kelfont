"""Every weight from the one heavy drawing.

Each edge of a letter is moved along its own normal by a share of the stroke
it belongs to, the corners are met again, and the heights are set back to the
lines. No step adds or drops a point, so every weight carries the same points
and facets keep their size while the strokes change.

A contour is a list of segments. A segment is an array of 2 points (a line) or
4 points (a curve). Outer contours run one way and counters the other.
"""

import numpy as np

# full: the stroke a stem of 210 becomes; share: how much of a stroke's own
# difference from 210 survives; air: side bearing added to each side
MASTERS = {
    100: {"full": 92, "share": 0.33, "round": 0.62, "air": 9},
    400: {"full": 210, "share": 1.0, "round": 1.0, "air": 0},
    900: {"full": 243, "share": 1.0, "round": 1.0, "air": -3},
}
NAMES = {
    100: "Thin",
    200: "ExtraLight",
    300: "Light",
    400: "Regular",
    900: "Black",
}
STEM = 210
LONG = 335  # a ray longer than this runs along a stroke, not across it
THICK = 262  # wider places are treated as strokes this wide
ZONES = ((-215, -120), (-40, 50), (470, 610), (640, 770))


def unit(v):
    n = np.hypot(*v)
    return v / n if n else v


def left(v):
    return np.array([-v[1], v[0]])


def start(s):
    for p in s[1:]:
        if np.hypot(*(p - s[0])) > 0.5:
            return unit(p - s[0])
    return np.array([1.0, 0.0])


def end(s):
    for p in s[-2::-1]:
        if np.hypot(*(s[-1] - p)) > 0.5:
            return unit(s[-1] - p)
    return np.array([1.0, 0.0])


def at(s, t):
    if len(s) == 2:
        return s[0] + (s[1] - s[0]) * t
    u = 1 - t
    return s[0] * u**3 + 3 * s[1] * u * u * t + 3 * s[2] * u * t * t + s[3] * t**3


def tangent(s, t):
    if len(s) == 2:
        return start(s)
    if t < 0.02:
        return start(s)
    if t > 0.98:
        return end(s)
    u = 1 - t
    d = (s[1] - s[0]) * u * u + 2 * (s[2] - s[1]) * u * t + (s[3] - s[2]) * t * t
    return unit(d)


def flat(contour, n=14):
    pts = []
    for s in contour:
        steps = [0.0] if len(s) == 2 else np.arange(n) / n
        pts += [at(s, t) for t in steps]
    return np.array(pts)


def area(contour):
    p = flat(contour)
    q = np.roll(p, -1, 0)
    return float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() / 2)


def turn(a, b):
    u, v = end(a), start(b)
    return np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v)


def bend(s):
    u, v = start(s), end(s)
    return abs(np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v))


def size(s):
    return np.hypot(*(s[-1] - s[0]))


def fillet(s):
    """A short piece that only softens a corner between two edges."""
    if len(s) == 2:
        return size(s) < 14
    return size(s) < 14 or (size(s) < 78 and bend(s) > 0.2)


def corners(c, more=()):
    """Runs of short pieces, as (edge before, pieces, edge after)."""
    n = len(c)
    soft = [fillet(s) or i in more for i, s in enumerate(c)]
    if sum(not s for s in soft) < 3:
        soft = [size(s) < 14 for s in c]
    hard = [i for i in range(n) if not soft[i]]
    out = []
    for k, i in enumerate(hard):
        j = hard[(k + 1) % len(hard)]
        run = [(i + 1 + r) % n for r in range((j - i - 1) % n)]
        out.append((i, run, j))
    return out


def lined(p, d):
    """1 where an edge is the top or foot of a letter and stays on its line."""
    up = d[0] < 0  # ink lies below a top edge
    for i, (lo, hi) in enumerate(ZONES):
        if lo <= p[1] <= hi and up == (i > 1):
            return float(np.clip((abs(d[0]) - 0.6) / 0.3, 0, 1))
    return 0.0


class Rays:
    """How far it is from a point to the next edge."""

    def __init__(self, contours):
        a, b = [], []
        for c in contours:
            p = flat(c)
            a.append(p)
            b.append(np.roll(p, -1, 0))
        self.a, self.b = np.concatenate(a), np.concatenate(b)

    def __call__(self, p, d):
        e = self.b - self.a
        r = self.a - p
        den = d[0] * e[:, 1] - d[1] * e[:, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (r[:, 0] * e[:, 1] - r[:, 1] * e[:, 0]) / den
            u = (r[:, 0] * d[1] - r[:, 1] * d[0]) / den
        t[~((np.abs(den) > 1e-9) & (u >= 0) & (u <= 1) & (t > 1.5))] = 1e4
        k = int(t.argmin())
        self.edge = e[k]
        return float(t[k])


def new_stroke(t, m):
    return m["full"] + (t - STEM) * m["share"]


def inset(stroke, gap, m):
    """How far one side of a stroke moves in (out when negative)."""
    if m["full"] == STEM:
        return 0.0
    if m["full"] > STEM:
        if stroke > LONG:
            return 0.0
        grow = (m["full"] - STEM) / 2 * min(1, stroke / 150)
        return -min(grow, gap * 0.11)
    stroke = min(stroke, THICK)
    goal = max(new_stroke(stroke, m), 0.4 * stroke, 54)
    return max(0.0, stroke - goal) / 2


def meet(p, u, q, v):
    den = u[0] * v[1] - u[1] * v[0]
    if abs(den) < 0.12:
        return None
    r = q - p
    return p + u * ((r[0] * v[1] - r[1] * v[0]) / den)


def terminals(c, joins, ray):
    """Edges that end a stroke: short, square to two long parallel sides."""
    before = {j: i for i, _, j in joins}
    after = {i: j for i, _, j in joins}
    out = set()
    for i in after:
        s = c[i]
        a, b = c[before[i]], c[after[i]]
        square = all(0.85 < t < 2.3 for t in (turn(a, s), turn(s, b)))
        wide = np.hypot(*(b[0] - a[-1]))
        d = tangent(s, 0.5)
        across = ray(at(s, 0.5) + left(d), left(d))
        if square and min(size(a), size(b)) > 0.45 * wide and across > 1.12 * wide:
            out.add(i)
    return out


def reweigh(contours, m, strokes=None):
    """The same contours in another weight.

    strokes: {(contour, edge): (inset, inset)} at both ends of an edge in the
    lightest weight, where measuring is not enough.
    """
    if m["full"] == STEM or not contours:
        return [[s.copy() for s in c] for c in contours]
    more = [set() for _ in contours]
    for _ in range(5):
        new = move(contours, m, strokes, more)
        bad = flips(contours, new)
        if not bad:
            break
        for ci, i, *_ in bad:
            more[ci].add(i)
    return new


def move(contours, m, strokes, more):
    if m["full"] == STEM or not contours:
        return [[s.copy() for s in c] for c in contours]
    ray = Rays(contours)
    strokes = strokes or {}

    def typical(s, ts, small):
        """The inset for the stroke most of this edge belongs to."""
        got, held = [], []
        for t in ts:
            p, d = at(s, t), tangent(s, t)
            inward = left(d)
            stroke = ray(p + inward, inward)
            far = lined(p + inward * (stroke + 1), unit(ray.edge))
            got.append((stroke, ray(p - inward, -inward)))
            held.append(far * (stroke < THICK) - lined(p, d))
        stroke, gap = np.array(got).T
        w = inset(np.percentile(stroke, 22), np.percentile(gap, 40), m)
        if small:
            return w
        return w * (1 + np.mean(held))

    out = []
    for ci, c in enumerate(contours):
        n = len(c)
        small = np.ptp(flat(c)[:, 1]) < 260 and area(c) > 0
        joins = corners(c, more[ci])
        tips = terminals(c, joins, ray)
        put = {}  # each edge's inset at both ends
        for i, _, _ in joins:
            s = c[i]
            if m["full"] < STEM and (ci, i) in strokes:
                put[i] = list(strokes[ci, i])
            elif i in tips:
                put[i] = [0.0, 0.0]
            elif len(s) == 2 or bend(s) < 0.45:
                put[i] = [typical(s, np.linspace(0.06, 0.94, 13), small)] * 2
            else:
                put[i] = [
                    typical(s, (0.04, 0.12, 0.22, 0.32), small),
                    typical(s, (0.96, 0.88, 0.78, 0.68), small),
                ]
        # smooth joins share one inset; a straight edge decides for its curve
        for i, run, j in joins:
            if run or abs(turn(c[i], c[j])) > 0.2:
                continue
            if m["full"] < STEM and ((ci, i) in strokes or (ci, j) in strokes):
                k, e = (i, 1) if (ci, i) in strokes else (j, 0)
                put[i][1] = put[j][0] = put[k][e]
                continue
            a, b = put[i][1], put[j][0]
            fi, fj = (len(c[k]) == 2 or bend(c[k]) < 0.45 for k in (i, j))
            both = a if fi and not fj else b if fj and not fi else (a + b) / 2
            put[i][1] = put[j][0] = both
        done = [None] * n
        ends, maps = {}, []
        for i, run, j in joins:
            u, v = end(c[i]), start(c[j])
            a0, b0 = c[i][-1], c[j][0]
            p, q = a0 + left(u) * put[i][1], b0 + left(v) * put[j][0]
            x = meet(p, u, q, v)
            if not run:
                if x is None or max(np.hypot(*(x - p)), np.hypot(*(x - q))) > 300:
                    x = (p + q) / 2
                ends[i, 1] = ends[j, 0] = x
                continue
            old = meet(a0, u, b0, v)
            near = old is not None and x is not None
            if near and max(np.hypot(*(old - a0)), np.hypot(*(old - b0))) < 90:
                r = m["round"] if size([a0, b0]) >= 14 else 1
                p = x - u * ((old - a0) @ u) * r
                q = x + v * ((b0 - old) @ v) * r
                if np.hypot(*(x - p)) > 300 or np.hypot(*(x - q)) > 300:
                    p, q = a0 + left(u) * put[i][1], b0 + left(v) * put[j][0]
            else:
                old = x = None
            ends[i, 1], ends[j, 0] = p, q
            maps.append((run, a0, old, b0, p, x, q))
        for i, _, _ in joins:
            done[i] = refit(c[i], ends[i, 0], ends[i, 1])
        for run, a0, old, b0, p, x, q in maps:
            for k in run:
                done[k] = np.array([carry(z, a0, old, b0, p, x, q) for z in c[k]])
        out.append(done)
    return out


def carry(z, a, v, b, p, x, q):
    """Move a corner point with the triangle its two edges make."""
    if v is not None:
        base = np.array([a - v, b - v]).T
        if abs(np.linalg.det(base)) > 1:
            k = np.linalg.solve(base, z - v)
            return x + np.array([p - x, q - x]).T @ k
    d = b - a
    t = float((z - a) @ d / max(1e-6, d @ d))
    return p + (q - p) * t + (z - a - d * t)


def refit(s, a, b):
    if len(s) == 2:
        return np.array([a, b])
    k = np.hypot(*(b - a)) / max(1e-6, np.hypot(*(s[-1] - s[0])))
    h0, h1 = (s[1] - s[0]) * k, (s[2] - s[3]) * k
    return np.array([a, a + h0, b + h1, b])


def flips(before, after):
    """Edges that turned round or swung away: they became part of a corner."""
    bad = []
    for ci, (c, d) in enumerate(zip(before, after)):
        for i, (s, t) in enumerate(zip(c, d)):
            old, new = s[-1] - s[0], t[-1] - t[0]
            if size(s) <= 14:
                continue
            ahead = old @ new / size(s) ** 2
            swung = size(s) < 90 and old @ new < 0.9 * size(s) * size(t)
            if ahead <= (0.2 if size(s) < 60 else 0) or swung:
                bad.append((ci, i, s[0].round().tolist(), s[-1].round().tolist()))
    return bad


def box(contours):
    p = np.concatenate([flat(c) for c in contours])
    return p.min(0), p.max(0)


def fit(before, after, wide, m):
    """Close up the room the strokes gave back and set the side bearings."""
    if not before or m["full"] == STEM:
        return after, wide
    (a0, _), (a1, _) = box(before)
    (b0, _), (b1, _) = box(after)
    lsb = a0 + m["air"]
    for c in after:
        for s in c:
            s[:, 0] += lsb - b0
    return after, lsb + (b1 - b0) + (wide - a1) + m["air"]
