"""Cuts, cracks, grooves and drops that keep every weight on the same points."""

import math
from itertools import pairwise

import numpy as np

import weights as W
from kit import Glyph
from signs import corner


def bend(s, t):
    """A piece split in two at t."""
    if len(s) == 2:
        m = s[0] + (s[1] - s[0]) * t
        return np.array([s[0], m]), np.array([m, s[1]])
    a, b, c, d = s
    ab, bc, cd = a + (b - a) * t, b + (c - b) * t, c + (d - c) * t
    abc, bcd = ab + (bc - ab) * t, bc + (cd - bc) * t
    m = abc + (bcd - abc) * t
    return np.array([a, ab, abc, m]), np.array([m, bcd, cd, d])


def point(s, t):
    return bend(s, t)[0][-1]


def meeting(s, spot, normal):
    """Where a piece passes a line: [(t, going in)]."""
    d = (s - spot) @ normal
    if len(s) == 2:
        roots = [d[0] / (d[0] - d[1])] if d[0] * d[1] < 0 else []
        slope = lambda t: d[1] - d[0]
    else:
        a, b, c, e = d
        poly = [e - 3 * c + 3 * b - a, 3 * (c - 2 * b + a), 3 * (b - a), a]
        roots = [
            r.real for r in np.roots(poly) if abs(r.imag) < 1e-9 and 0 < r.real < 1
        ]
        slope = lambda t: 3 * poly[0] * t * t + 2 * poly[1] * t + poly[2]
    return sorted((t, slope(t) > 0) for t in roots)


def chipped(loop, cuts, chips):
    """A stone with its freshly cut corners knocked off, some more than others."""
    loop = list(loop)
    lines = {}
    for k, e in enumerate(cuts):
        before, after = (e - 1) % len(loop), (e + 1) % len(loop)
        a, b = loop[e]
        u, far = W.unit(b - a), np.hypot(*(b - a))
        one, two = chips[k % len(chips)]
        size = lambda s: max(np.hypot(*(s[-1] - s[0])), 1)
        s = loop[before]
        loop[before] = bend(s, 1 - min(one[1] / size(s), 0.3))[0]
        s = loop[after]
        loop[after] = bend(s, min(two[1] / size(s), 0.3))[1]
        lines[e] = a + u * min(one[0], far * 0.3), b - u * min(two[0], far * 0.3)
    out = []
    for e, s in enumerate(loop):
        if e not in lines:
            out.append(s)
            continue
        p, q = lines[e]
        a, b = loop[(e - 1) % len(loop)][-1], loop[(e + 1) % len(loop)][0]
        out += [np.array(z) for z in ((a, p), (p, q), (q, b))]
    return out


def keep(contours, spot, normal, chips=None):
    """The part on the side of a line that its normal points to, and its plan."""
    spot, normal = np.array(spot, float), np.array(normal, float)
    along = np.array([normal[1], -normal[0]])
    out, hits, whole = [], [], []
    for ci, c in enumerate(contours):
        mine = [
            (i, t, into)
            for i, s in enumerate(c)
            for t, into in meeting(s, spot, normal)
        ]
        if not mine:
            if (c[0][0] - spot) @ normal > 0:
                whole.append(ci)
                out.append(c)
            continue
        for k, (i, t, into) in enumerate(mine):
            hits.append((point(c[i], t) @ along, ci, i, t, into, k, len(mine)))
    hits.sort(key=lambda h: h[0])
    plan = (tuple(whole), tuple((h[1], h[2], h[4]) for h in hits))
    if len(hits) % 2:
        return None, plan
    mate = {}
    for a, b in zip(hits[::2], hits[1::2]):
        if a[4] == b[4]:
            return None, plan
        mate[a[1], a[5]], mate[b[1], b[5]] = b, a
    by = {(h[1], h[5]): h for h in hits}
    left = [h for h in hits if h[4]]
    seen = set()
    for first in left:
        if (first[1], first[5]) in seen:
            continue
        now, new, cuts = first, [], []
        while (now[1], now[5]) not in seen:
            seen.add((now[1], now[5]))
            _, ci, i, t, _, k, n = now
            end = by[ci, (k + 1) % n]
            c = contours[ci]
            j, u = end[2], end[3]
            if j == i and u > t:
                piece = bend(bend(c[i], t)[1], (u - t) / (1 - t))[0]
                new.append(piece)
            else:
                new.append(bend(c[i], t)[1])
                q = (i + 1) % len(c)
                while q != j:
                    new.append(c[q])
                    q = (q + 1) % len(c)
                new.append(bend(c[j], u)[0])
            now = mate[end[1], end[5]]
            cuts.append(len(new))
            new.append(np.array([new[-1][-1], point(contours[now[1]][now[2]], now[3])]))
        out.append(chipped(new, cuts, chips) if chips else new)
    return out, plan


def half(g, line, chips=None):
    """keep() in every weight, or None when the weights do not agree."""
    done = {w: keep(g[w][0], *line[w], chips and chips[w]) for w in g}
    plans = {plan for _, plan in done.values()}
    if len(plans) != 1 or any(cs is None for cs, _ in done.values()):
        return None
    return Glyph({w: (cs, g[w][1]) for w, (cs, _) in done.items()})


def levels(g):
    """Heights to stay clear of when cutting across."""
    return [np.unique(np.round([s[0][1] for c in g[w][0] for s in c])) for w in g]


def ink(g, y):
    return sum(q - p for p, q in pairs(g.edges(400, y)))


def parted(g, at, gap, a, chips=(None, None)):
    """What is below and above one cut; at = its height in every weight."""
    up = np.array([-math.sin(a), math.cos(a)])
    x = g.middle(400)[0]
    low = half(g, {w: ((x, at[w] - gap[w] / 2), -up) for w in gap}, chips[0])
    top = low and half(g, {w: ((x, at[w] + gap[w] / 2), up) for w in gap}, chips[1])
    return (low, top) if low and top and thick(low) and thick(top) else None


def stacked(g, cuts, gap, slip, tilt, chips):
    """A letter as stones laid on each other, each a little to one side."""
    pieces, rest = [], g
    for k, at in enumerate(cuts):
        low, rest = parted(rest, at, gap, math.radians(tilt * (-1) ** k), chips[k])
        pieces.append(low)
    pieces.append(rest)
    moved = [
        p.shift({w: v * (-1) ** k for w, v in slip.items()})
        for k, p in enumerate(pieces)
    ]
    return moved[0].plus(*moved[1:])


def nicked(contours, lines, way, chips):
    """A cut through the two outer strokes only: the loops, and what they join.

    lines are the lower and the upper edge of the cut, as spots on them.
    """
    way = np.array(way, float)
    along = np.array([way[1], -way[0]])
    marks, mate = [], {}
    for k, spot in enumerate(lines):
        hits = sorted(
            (point(s, t) @ along, ci, i, t)
            for ci, c in enumerate(contours)
            for i, s in enumerate(c)
            for t, _ in meeting(s, np.array(spot, float), way)
        )
        if len(hits) < 4 or len(hits) % 2:
            return None, len(hits)
        for a, b in (hits[:2], hits[-2:]):
            a, b = (*a[1:], k), (*b[1:], k)
            mate[a], mate[b] = b, a
            marks += [a, b]
    marks.sort()
    ends = {}
    for ci in {m[0] for m in marks}:
        mine = [m for m in marks if m[0] == ci]
        ends |= zip(mine, mine[1:] + mine[:1])
    # from one edge of the cut to the other: the side of what is cut away
    sides = {m for m, end in ends.items() if m[3] != end[3]}
    if any(m[1] != ends[m][1] or m[2] >= ends[m][2] for m in sides):
        return None, tuple(marks)
    out = [c for i, c in enumerate(contours) if all(m[0] != i for m in marks)]
    seen = set(sides)
    for first in marks:
        now, new, cuts = first, [], []
        while now not in seen:
            seen.add(now)
            ci, i, t, _ = now
            _, j, u, _ = end = ends[now]
            c = contours[ci]
            if j == i and u > t:
                new.append(bend(bend(c[i], t)[1], (u - t) / (1 - t))[0])
            else:
                new.append(bend(c[i], t)[1])
                q = (i + 1) % len(c)
                while q != j:
                    new.append(c[q])
                    q = (q + 1) % len(c)
                new.append(bend(c[j], u)[0])
            now = mate[end]
            cuts.append(len(new))
            new.append(np.array([new[-1][-1], point(contours[now[0]][now[1]], now[2])]))
        if new:
            out.append(chipped(new, cuts, chips))
    plan = tuple((m[0], m[1], m[3]) for m in marks)
    return out, plan


def armed(g, at, gap, slip, a, chips):
    """Stones on the outer arms alone; the middle stays whole."""
    way = np.array([-math.sin(a), math.cos(a)])
    x = g.middle(400)[0]
    out, plans = Glyph(), set()
    for w in g:
        lines = [(x, at[w] + k * gap[w] / 2) for k in (-1, 1)]
        loops, plan = nicked(g[w][0], lines, way, chips[w])
        plans.add(plan)
        if loops is None:
            return None
        low = lambda c, w=w: min(s[0][1] for s in c) > at[w] - gap[w]
        loops = [[s + (slip[w], 0) for s in c] if low(c) else c for c in loops]
        out[w] = loops, g[w][1]
    return out if len(plans) == 1 else None


def thick(g):
    """No slivers: every loop has some height in every weight."""
    for w in g:
        for c in g[w][0]:
            lo, hi = W.box([c])
            if min(hi[1] - lo[1], hi[0] - lo[0]) < 34:
                return False
    return True


# --- edges and depth ---------------------------------------------------------


def depth(contours, p, n):
    """How far the ink goes from an edge point along a direction."""
    n = np.array(n, float)
    best = 1e9
    for c in contours:
        q = W.flat(c) - p
        a = q @ n
        b = q[:, 0] * n[1] - q[:, 1] * n[0]
        a2, b2 = np.roll(a, -1), np.roll(b, -1)
        hit = b * b2 < 0
        far = a[hit] + (a2[hit] - a[hit]) * b[hit] / (b[hit] - b2[hit])
        far = far[far > 2]
        if len(far):
            best = min(best, far.min())
    return best


def edge(g, ci, i, t):
    """{weight: (point, way, inward, depth)} on a straight or curved piece."""
    out = {}
    for w in g:
        s = g[w][0][ci][i]
        a, b = bend(s, t)
        p = a[-1]
        u = W.unit((b[1] - b[0]) if np.hypot(*(b[1] - b[0])) > 0.01 else b[-1] - b[0])
        n = np.array([-u[1], u[0]])
        out[w] = p, u, n, depth(g[w][0], p + n * 0.5, n)
    return out


CRACKS = [  # how far in, how far along, how wide: from the edge to the tip
    [(0.0, 0.0, 1.0), (0.36, 0.42, 0.7), (0.52, 0.2, 0.55), (0.95, 0.74, 0)],
    [(0.0, 0.0, 1.0), (0.28, -0.1, 0.72), (0.58, 0.28, 0.5), (1.0, 0.14, 0)],
    [(0.0, 0.0, 1.0), (0.42, 0.16, 0.66), (0.5, 0.42, 0.52), (1.0, 0.62, 0)],
    [(0.0, 0.0, 1.0), (0.24, 0.3, 0.8), (0.62, 0.22, 0.45), (0.9, 0.56, 0)],
]


THIN_CRACK = [(0.0, 0.0, 1.0), (0.4, 0.14, 0.72), (0.6, 0.5, 0.52), (1.0, 0.66, 0)]


def crack(g, ci, i, t, wide, reach, way=1, kind=0):
    """Break an edge open: a jagged line that narrows into the stone."""
    out = Glyph()
    for w, (p, u, n, d) in edge(g, ci, i, t).items():
        s = g[w][0][ci][i]
        long = np.hypot(*(s[1] - s[0]))
        d = min(d, 330)
        size = min(d, 190) * min(1, 1.25 * reach[w])
        path = CRACKS[kind]
        if w == 100:  # a thin stroke breaks nearly straight
            size, path = d, THIN_CRACK
        mid = [p + n * d * reach[w] * a + u * way * size * b for a, b, _ in path]
        if reach[w] > 0.2:
            for m, least in zip(mid[1:], (0.5, 0.6, 0.9)):
                if room(g[w][0], m) < min(
                    wide[w] * least, (0.12 if w == 100 else 0.17) * d
                ):
                    return None
        half_ = [wide[w] / 2 * k for _, _, k in path]
        one = [m - u * h for m, h in zip(mid, half_)]
        two = [m + u * h for m, h in zip(mid, half_)][:-1]
        line = [s[0], *one, *two[::-1], s[1]]
        if long * min(t, 1 - t) < wide[w] * 0.7:
            return None
        new = [np.array([a, b]) for a, b in pairwise(line)]
        cs = list(g[w][0])
        cs[ci] = [*cs[ci][:i], *new, *cs[ci][i + 1 :]]
        out[w] = cs, g[w][1]
    return out


def room(contours, p):
    """How far a point inside the ink is from any edge; 0 outside."""
    turns, near = 0, 1e9
    for c in contours:
        q = W.flat(c) - p
        n = np.roll(q, -1, 0)
        k = q[:, 0] * n[:, 1] - q[:, 1] * n[:, 0]
        turns += np.arctan2(k, (q * n).sum(1)).sum()
        d = n - q
        t = np.clip(-(q * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
        near = min(near, np.hypot(*(q + d * t[:, None]).T).min())
    return near if turns > 3 else 0


def straight(g, least):
    """Straight pieces that are long in every weight."""
    for ci, c in enumerate(g[400][0]):
        for i, s in enumerate(c):
            if len(s) == 2 and all(
                np.hypot(*(g[w][0][ci][i][1] - g[w][0][ci][i][0])) > least for w in g
            ):
                yield ci, i


# --- drops and light ----------------------------------------------------------


def pill(points, thick, hole=False):
    """A stroke with round ends along a few points."""
    from kit import angle, offset

    left, right = offset(points, thick)
    d0 = W.unit(np.array(points[0], float) - points[1])
    d1 = W.unit(np.array(points[-1], float) - points[-2])
    ways = []
    for i in range(len(points)):
        a = np.array(points[max(i - 1, 0)], float)
        b = np.array(points[min(i + 1, len(points) - 1)], float)
        ways.append(angle(W.unit(b - a)))
    go = [(*p, t) for p, t in zip(right, ways)]
    come = [(*p, t + 180) for p, t in zip(left[::-1], ways[::-1])]
    h = thick / 2
    tip1 = np.array(points[-1], float) + d1 * h
    tip0 = np.array(points[0], float) + d0 * h
    return corner([*go, (*tip1, ways[-1] + 90), *come, (*tip0, ways[0] - 90)], hole)


def drop(contours, x, a, long, span):
    """A drip under (x, the floor there): a flowing neck and a round end."""
    y = floor(contours, x)
    l, r = (floor(contours, k) for k in span)
    l, r = (y if v is None or abs(v - y) > 2.2 * a else v for v in (l, r))

    def slope(k, at, way):  # it leaves the letter along the letter's own edge
        v = floor(contours, k + 4 * way)
        if v is None or abs(v - at) > 16:
            return 70 if a < 40 else 8  # thin feet run into the drip at once
        return float(np.clip(np.degrees(np.arctan2(at - v, 4)), 8, 58))

    out, back_ = -slope(span[0], l, 1), slope(span[1], r, -1)
    b = a * 1.3
    neck = y - long * 0.45
    low = [(x - b, y - long, -90), (x, y - long - b, 0), (x + b, y - long, 90)]
    top = [(span[1], r + a, 90, 180), (span[0], l + a, 180, -90)]
    go = [(span[0], l + 1, 90, out), (x - a, neck, -90)]
    come = [(x + a, neck, 90), (span[1], r + 1, back_, 90)]
    return corner([*go, *low, *come, *top])


def floor(contours, x):
    """The lowest ink above a spot on the baseline."""
    v = floors(contours, np.array([x]))[0]
    return v if v < 1e4 else None


def floors(contours, xs):
    """floor() for many spots; 1e4 where there is no ink."""
    low = np.full(len(xs), 1e4)
    for c in contours:
        p = W.flat(c)
        q = np.roll(p, -1, 0)
        over = (p[None, :, 0] <= xs[:, None]) != (q[None, :, 0] <= xs[:, None])
        run = np.where(p[:, 0] == q[:, 0], 1, q[:, 0] - p[:, 0])
        y = p[:, 1] + (xs[:, None] - p[:, 0]) * (q[:, 1] - p[:, 1]) / run
        low = np.minimum(low, np.where(over, y, 1e4).min(1))
    return low


def tongues(g, want, a, long, heights=(46, 60, 34, 76, 20)):
    """Drips under a letter; want(number of feet) = [(foot, share, length)]."""
    feet = {}
    for up in heights:
        for w in g:
            runs = pairs(g.edges(w, g.box(w)[1] + up))
            feet[w] = [r for r in runs if r[1] - r[0] > a[w] * 2.1]
        if len({len(f) for f in feet.values()}) == 1 and feet[400]:
            break
    n = min(len(f) for f in feet.values())
    if not n:
        return None
    for w, f in feet.items():
        feet[w] = sorted(sorted(f, key=lambda r: r[0] - r[1])[:n])
    out = {w: (list(cs), wide) for w, (cs, wide) in g.items()}
    slim = min((q - p) / a[w] for w in g for p, q in feet[w])
    for foot, share, size in want(n, slim):
        for w in g:
            lo, hi = feet[w][foot]
            flat = level(g[w][0], lo, hi)
            if flat[1] - flat[0] > a[w] * 2.8:
                lo, hi = flat
            t = min(
                a[w] * (0.7 + 0.42 * size), (hi - lo) * (0.41 if w == 100 else 0.27)
            )
            edge_ = min(1.8 * t, (hi - lo) / 2)
            x = lo + edge_ + (hi - lo - 2 * edge_) * share
            h = min(1.95 * t, edge_ - 1)
            out[w][0].append(drop(g[w][0], x, t, long[w] * size, (x - h, x + h)))
    return Glyph(out)


def level(contours, lo, hi):
    """The part of a foot that runs level or nearly so, without its corners."""
    xs = np.arange(lo - 30, hi + 30, 3)
    ys = floors(contours, xs)
    low = ys[(xs > lo) & (xs < hi)].min()
    near = xs[(ys < low + 0.36 * (hi - lo)) & (np.abs(np.gradient(ys)) < 2.4)]
    near = near[(near > lo - 30) & (near < hi + 30)]
    return (near[0] + 2, near[-1] - 2) if len(near) > 2 else (lo, hi)


def pairs(xs):
    return list(zip(xs[::2], xs[1::2]))


# How long the line is, whether a top edge will do, how high up it must be.
TRIES = [
    (1, False, 0.6),
    (0.7, False, 0.6),
    (0.45, False, 0.6),
    (1, True, 0.6),
    (0.6, True, 0.6),
]
TRIES += [(1, False, 0.3), (0.6, False, 0.3), (0.4, True, 0.3), (0.3, True, 0.2)]
TRIES += [(0.45, False, 0.1), (0.3, False, 0.1), (0.2, False, 0.1)]


def shine(g, inset_, thick, long, dot, tries=None, lean=0.35):
    """A bright line and a dot along the upper left edge, inside the letter."""
    _, y0, _, y1 = g.box(400)
    for share, top, high in tries or TRIES:
        best = None
        for ci, c in enumerate(g[400][0]):
            if W.area(c) < 0:
                continue
            for i, s in enumerate(c):
                if np.hypot(*(s[-1] - s[0])) < 40:
                    continue
                for t in np.arange(0.05, 1, 0.06):
                    p, _, n, _ = edge(g, ci, i, t)[400]
                    if p[1] < y0 + high * (y1 - y0):
                        continue
                    if n[1] > lean or n[0] < (-0.25 if top else 0.35):
                        continue
                    if (
                        p[0] > min(g.edges(400, p[1] - 0.7), default=1e9) + 30
                        and not top
                    ):
                        continue
                    score = p[1] - 1.2 * p[0]
                    if best is not None and score <= best[0]:
                        continue
                    path = {
                        w: follow(
                            g, w, ci, i, t, inset_[w], thick[w], long[w] * share, dot[w]
                        )
                        for w in g
                    }
                    if all(path.values()):
                        best = score, path
        if best:
            return Glyph({w: (g[w][0] + best[1][w], g[w][1]) for w in g})
    return None


def follow(g, w, ci, i, t, deep, thick, long, dot):
    """The bright line in one weight, or nothing when the ink is too narrow."""
    c = g[w][0][ci]
    at = point(c[i], t)
    walk, dist = [at], [0.0]
    ahead = [point(c[i], k) for k in np.arange(t + 0.02, 1, 0.02)] + [c[i][-1]]
    for z in [*c[i + 1 :], *c[:i]]:
        ahead += [point(z, k) for k in np.linspace(0.05, 1, 20)]
    for q in ahead:
        step = np.hypot(*(q - walk[-1]))
        if step < 0.5:
            continue
        walk.append(q)
        dist.append(dist[-1] + step)
        if dist[-1] > long + dot * 4 + 40:
            break
    walk, dist = np.array(walk), np.array(dist)
    spot = lambda d: np.array(
        [np.interp(d, dist, walk[:, 0]), np.interp(d, dist, walk[:, 1])]
    )

    def inner(d):
        u = W.unit(spot(d + 9) - spot(max(d - 9, 0)))
        n = np.array([-u[1], u[0]])
        return spot(d) + n * deep, depth(g[w][0], spot(d) + n * 0.5, n)

    marks = [inner(long * k) for k in (0.0, 0.33, 0.66, 1.0)]
    far = inner(long + thick / 2 + dot * 1.75)
    need = deep + thick * 1.1
    if any(d < need for _, d in [*marks, far]):
        return None
    if any(room(g[w][0], m) < deep * 0.8 for m, _ in [*marks, far]):
        return None  # too near to an end of the stroke
    line = [m for m, _ in marks]
    ways = [W.unit(b - a) for a, b in pairwise([*line, far[0]])]
    if ways[0] @ ways[2] < 0.35 or min(a @ b for a, b in pairwise(ways)) < 0.8:
        return None
    if abs(np.hypot(*(far[0] - line[3])) - thick / 2 - dot * 1.75) > dot * 0.5:
        return None
    x, y = far[0]
    r = dot / 2
    return [
        pill(line, thick, True),
        corner([(x + r, y, 90), (x, y + r, 180), (x - r, y, -90), (x, y - r, 0)], True),
    ]


def lean(g, a, b, c, d):
    """Lean the four sides of a letter a little: a different cut of the same."""
    out = Glyph()
    for w in g:
        x0, y0, x1, y1 = g.box(w)
        W_, H = max(x1 - x0, 1), y1 - y0

        def move(p, x0=x0, y0=y0, W_=W_, H=H):
            u, v = (p[:, 0] - x0) / W_, (p[:, 1] - y0) / H
            left, right = a + (b - a) * v, c + (d - c) * v
            dy = (u - 0.5) * (b + c - a - d) * 0.35 * (v - 0.4)
            return p + np.stack([left * (1 - u) + right * u, dy], 1)

        out[w] = [[move(s) for s in k] for k in g[w][0]], g[w][1]
    return out


def turned(g):
    """The letter upside down on the same line and in the same width."""
    out = Glyph()
    for w in g:
        x0, y0, x1, y1 = g.box(w)
        out[w] = (
            [[np.array([x0 + x1, y0 + y1]) - s for s in c] for c in g[w][0]],
            g[w][1],
        )
    return out
