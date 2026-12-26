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
    100: {"full": 92, "flat": 82, "share": 0.12, "round": 0.62, "air": 15},
    400: {"full": 210, "share": 1.0, "round": 1.0, "air": 0},
    900: {"full": 256, "share": 1.0, "round": 1.0, "air": -4},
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


def gentle(s):
    return len(s) == 2 or bend(s) < 0.45


def look(ray, s, ts):
    """Stroke, gap and the share of the change each place takes."""
    got = []
    for t in ts:
        p, d = at(s, t), tangent(s, t)
        inward = left(d)
        stroke = ray(p + inward, inward)
        far = lined(p + inward * (stroke + 1), unit(ray.edge))
        gap = ray(p - inward, -inward)
        got.append((stroke, gap, far * (stroke < THICK) - lined(p, d)))
    return np.array(got).T


def first(contours, m, strokes, more):
    """Insets for both ends of every edge, from the heavy drawing."""
    ray = Rays(contours)
    light = m["full"] < STEM
    put = {}
    for ci, c in enumerate(contours):
        little = small(c)
        joins = corners(c, more[ci])
        tips = terminals(c, joins, ray)
        for i, _, _ in joins:
            s = c[i]
            if light and (ci, i) in strokes:
                put[ci, i] = list(strokes[ci, i])
                continue
            if i in tips:
                put[ci, i] = [0.0, 0.0]
                continue
            both = []
            spans = (
                [np.linspace(0.06, 0.94, 13)]
                if gentle(s)
                else [(0.04, 0.12, 0.22, 0.32), (0.96, 0.88, 0.78, 0.68)]
            )
            for ts in spans:
                stroke, gap, held = look(ray, s, ts)
                w = inset(np.percentile(stroke, 22), np.percentile(gap, 40), m)
                both.append(w if little else w * (1 + np.mean(held)))
            put[ci, i] = [both[0], both[-1]]
    return put


def small(c):
    return np.ptp(flat(c)[:, 1]) < 260 and area(c) > 0


def smooth(contours, put, strokes, more):
    """Smooth joins share one inset; a straight edge decides for its curve."""
    for ci, c in enumerate(contours):
        for i, run, j in corners(c, more[ci]):
            if run or abs(turn(c[i], c[j])) > 0.2:
                continue
            k, h = (ci, i), (ci, j)
            a, b = put[k][1], put[h][0]
            if k in strokes or h in strokes:
                both = a if k in strokes else b
            elif gentle(c[i]) != gentle(c[j]):
                both = a if gentle(c[i]) else b
            else:
                both = (a + b) / 2
            put[k][1] = put[h][0] = both


def goal(before, d, m):
    """The stroke wanted where the heavy letter has `before`."""
    level = np.clip((abs(d[0]) - 0.35) / 0.5, 0, 1)
    full = m["full"] - level * (m["full"] - m["flat"])
    return full + np.clip(before - STEM, -90, 50) * m["share"]


def even(contours, new, put, strokes, m, more):
    """One step towards even strokes, measured in the light letter itself."""
    old, now = Rays(contours), Rays(new)
    out = {}
    for (ci, i), ends in put.items():
        out[ci, i] = list(ends)
        c = contours[ci]
        if (ci, i) in strokes or small(c):
            continue
        if ends == [0.0, 0.0] and i in terminals(c, corners(c, more[ci]), old):
            continue
        for e, ts in enumerate(
            (np.linspace(0.08, 0.45, 7), np.linspace(0.92, 0.55, 7))
        ):
            stroke, _, held = look(now, new[ci][i], ts)
            ok = stroke < 175
            if ok.sum() < 3:
                continue
            was, _, _ = look(old, c[i], ts)
            want = goal(np.percentile(was, 30), tangent(c[i], ts[3]), m)
            step = (np.median(stroke[ok]) - want) / 2 * (1 + np.mean(held))
            out[ci, i][e] = float(np.clip(ends[e] + 0.6 * step, -25, 125))
    return out


def reweigh(contours, m, strokes=None):
    """The same contours in another weight.

    strokes: {(contour, edge): (inset, inset)} at both ends of an edge in the
    lightest weight, where measuring is not enough.
    """
    if m["full"] == STEM or not contours:
        return [[s.copy() for s in c] for c in contours]
    light = m["full"] < STEM
    strokes = (strokes or {}) if light else {}
    rounds = 9 if light and "plain" not in strokes else 0
    fixed = {k[1:]: v for k, v in strokes.items() if k[0] == "at"}
    more = [set() for _ in contours]
    for _ in range(6):
        put = first(contours, m, strokes, more)
        smooth(contours, put, strokes, more)
        new = build(contours, put, m, more, fixed)
        for _ in range(rounds):
            put = even(contours, new, put, strokes, m, more)
            smooth(contours, put, strokes, more)
            new = build(contours, put, m, more, fixed)
        bad = flips(contours, new)
        fresh = [(ci, i) for ci, i, *_ in bad if i not in more[ci]]
        if not fresh:
            break
        for ci, i in fresh:
            more[ci].add(i)
    return new


def build(contours, put, m, more, fixed):
    """Move the edges and meet the corners again.

    fixed: {(contour, edge): ((x, y, angle), (x, y, angle))} sets by hand where
    an edge ends and the next one starts.
    """
    out = []
    for ci, c in enumerate(contours):
        n = len(c)
        joins = corners(c, more[ci])
        done = [None] * n
        meets, ends, maps = {}, {}, []
        for i, run, j in joins:
            pi, pj = put[ci, i], put[ci, j]
            u, v = end(c[i]), start(c[j])
            a0, b0 = c[i][-1], c[j][0]
            old = meet(a0, u, b0, v) if run else a0
            p, q = a0 + left(u) * pi[1], b0 + left(v) * pj[0]
            x = meet(p, lean(u, c[i], pi), q, lean(v, c[j], pj))
            if x is not None and max(np.hypot(*(x - p)), np.hypot(*(x - q))) > 300:
                x = None
            if x is None and not run:
                x = (p + q) / 2
            far = old is not None and run
            if far and max(np.hypot(*(old - a0)), np.hypot(*(old - b0))) > 90:
                old = None
            hand = fixed.get((ci, i))
            if hand:
                p, q = (np.array(z[:2]) for z in hand)
                if np.hypot(*(p - q)) < 0.1:
                    x = p
                    old = (a0 + b0) / 2 if old is None else old
                else:
                    x = old = None
            meets[i] = [p, q, old, x]
        before = {j: i for i, _, j in joins}

        def heading(i, u, meets=meets, before=before, c=c, ci=ci):
            """The way an edge runs between its two new corners."""
            x0, x1 = (meets[before[i]][3], meets[i][3])
            if x0 is None:
                x0 = meets[before[i]][1]
            if x1 is None:
                x1 = meets[i][0]
            h0, h1 = meets[before[i]][2], meets[i][2]
            if (ci, i) not in fixed and (ci, before[i]) not in fixed:
                return lean(u, c[i], put[ci, i])
            if len(c[i]) == 2:
                return unit(x1 - x0)
            h0 = c[before[i]][-1] if h0 is None else h0
            h1 = c[i][-1] if h1 is None else h1
            z = complex(*u) * complex(*(x1 - x0)) / complex(*(h1 - h0))
            return unit(np.array([z.real, z.imag]))

        for i, run, j in joins:
            p, q, old, x = meets[i]
            if not run:
                ends[i, 1] = ends[j, 0] = x
                continue
            a0, b0 = c[i][-1], c[j][0]
            if old is not None and x is not None:
                r = m["round"] if size([a0, b0]) >= 14 else 1
                p = x - heading(i, end(c[i])) * np.hypot(*(old - a0)) * r
                q = x + heading(j, start(c[j])) * np.hypot(*(b0 - old)) * r
            else:
                old = x = None
            ends[i, 1], ends[j, 0] = p, q
            maps.append((run, a0, old, b0, p, x, q))
        for i, _, _ in joins:
            done[i] = refit(c[i], ends[i, 0], ends[i, 1])
        for run, a0, old, b0, p, x, q in maps:
            for k in run:
                done[k] = np.array([carry(z, a0, old, b0, p, x, q) for z in c[k]])
        for i, run, j in joins:
            if not run and abs(turn(c[i], c[j])) < 0.2 and (ci, i) not in fixed:
                align(done[i], done[j])
        for i, _, _ in joins:
            a, b = fixed.get((ci, before[i])), fixed.get((ci, i))
            if len(done[i]) == 4 and (a or b):
                aim(done[i], a and a[1][2], b and b[0][2])
        out.append(done)
    return out


def aim(s, a, b):
    """Give a curve set angles at its ends and round it between them."""
    if a is None and b is None:
        return
    u, v = (
        z if k is None else np.array([np.cos(np.radians(k)), np.sin(np.radians(k))])
        for k, z in ((a, start(s)), (b, end(s)))
    )
    chord = s[3] - s[0]
    wide = np.hypot(*chord)
    turned = min(abs(np.arctan2(u[0] * v[1] - u[1] * v[0], u @ v)), 2.6)
    h = (
        4 / 3 * np.tan(turned / 4) / (2 * np.sin(turned / 2))
        if turned > 0.05
        else 1 / 3
    )
    # an uneven curve reaches further along its longer side
    det = u[0] * v[1] - u[1] * v[0]
    h0 = h1 = h * wide
    if abs(det) > 0.5:
        reach = (chord[0] * v[1] - chord[1] * v[0]) / det
        back = (u[0] * chord[1] - u[1] * chord[0]) / det
        if reach > 0 and back > 0:
            k = 4 / 3 * np.tan(turned / 4) / np.tan(turned / 2)
            h0, h1 = reach * min(k, 0.62), back * min(k, 0.62)
    s[1], s[2] = s[0] + u * h0, s[3] - v * h1


def align(s, t):
    """Keep a smooth join smooth."""
    if len(s) == len(t) == 2:
        return
    d = end(s) if len(s) == 2 else start(t) if len(t) == 2 else unit(end(s) + start(t))
    if len(s) == 4:
        s[2] = s[3] - d * np.hypot(*(s[3] - s[2]))
    if len(t) == 4:
        t[1] = t[0] + d * np.hypot(*(t[1] - t[0]))


def lean(u, s, ends):
    """A tangent after the two ends of its edge moved by different amounts."""
    return unit(u + left(u) * (ends[1] - ends[0]) / size(s))


def carry(z, a, v, b, p, x, q):
    """Move a corner point with the triangle its two edges make."""
    if v is not None:
        base = np.array([a - v, b - v]).T
        if abs(np.linalg.det(base)) > 1:
            k = np.linalg.solve(base, z - v)
            return x + np.array([p - x, q - x]).T @ k
    if size([a, b]) < 0.1:
        return p + z - a
    k = complex(*(z - a)) / complex(*(b - a)) * complex(*(q - p))
    return p + (k.real, k.imag)


def refit(s, a, b):
    if len(s) == 2:
        return np.array([a, b])
    old, new = s[-1] - s[0], b - a
    k = complex(*new) / complex(*old)
    h0, h1 = (complex(*(s[1] - s[0])) * k, complex(*(s[2] - s[3])) * k)
    return np.array([a, a + (h0.real, h0.imag), b + (h1.real, h1.imag), b])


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
