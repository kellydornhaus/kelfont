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
    flares: bool = False  # the ends of arms flare, as in signs
    stones: float = 1  # how much stones and windows follow the width of their stroke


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
        self.contours = contours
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
        self.size = np.hypot(*self.d.T)

    def hit(self, o, d, facing=False):
        """Distance to the first edge from o along d and where on it: (contour, segment, t).

        facing: pass over edges that do not look back along d.
        """
        e = self.a - o
        den = d[0] * self.d[:, 1] - d[1] * self.d[:, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            r = (e[:, 0] * self.d[:, 1] - e[:, 1] * self.d[:, 0]) / den
            u = (e[:, 0] * d[1] - e[:, 1] * d[0]) / den
        ok = (np.abs(den) > 1e-12) & (r > 0) & (u >= -1e-9) & (u <= 1 + 1e-9)
        if facing:
            ok &= den < -0.5 * self.size
        if not ok.any():
            return None
        i = int(np.where(ok, r, np.inf).argmin())
        c, s, t0, t1 = self.key[i]
        return float(r[i]), (c, s, t0 + (t1 - t0) * float(np.clip(u[i], 0, 1)))


def gain(edges, at, n, change, scale, t=None, straight=False, whole=False):
    """How far an edge with outer normal n moves out; at: some points on it, t: its stroke."""
    e = scale  # step off the edge, past the error of its straight pieces
    u = 1000 * scale
    inner = [edges.hit(p - n * e, -n) for p in at]
    outer = [edges.hit(p + n * e, n, True) for p in at]
    t = t or float(np.median([h[0] + e if h else 60 * scale for h in inner]))
    x, level = abs(n[0]), n[1] ** 2
    if straight and x > 0.4:
        # a slanted stroke gains as much as an upright one, and a thin one, as in N, more
        # than its share, or these letters fall behind in the heavy weights
        x = float(np.interp(x, [0.4, 0.7], [0.4, 1]))
        level = min(level, 1 - x)
        if change.up > 0:
            t = max(t, t + 0.45 * (0.115 * u - t))
    g = min(t, 0.185 * u) * change.up / 2 * x + min(t, 0.095 * u) * change.level / 2 * level
    m = at[len(at) // 2] - n * min(18 * scale, 0.4 * t)
    across = [edges.hit(m, d) for d in (right(n), -right(n))]
    if not whole and all(across) and across[0][0] + across[1][0] < 0.6 * t:
        g = 0  # the end of a stroke, not its side
    if g > 0:
        rooms = sorted(h[0] + e for h in outer if h) or [u]
        # the opening of a V or an N is judged by its middle, not by its narrow corner
        w = rooms[len(rooms) // 2] if straight and 0.4 < abs(n[0]) else rooms[0]
        g = min(g, w * float(np.interp(w, [0.03 * u, 0.14 * u], [0.04, 0.28])))
    return g


def held(p, n, heights, scale):
    """True on a foot or a head, which stay on their lines."""
    if abs(n[1]) < 0.9 or not heights:
        return False
    if n[1] < 0:
        return -26 * scale <= p[1] <= 24 * scale
    return any(h - 24 * scale <= p[1] <= h + 26 * scale for h in heights)


def near(p, n, heights, scale):
    """How freely a curve moves near a foot or a head: 0 on the line, 1 well away from it."""
    if not heights:
        return 1.0
    lines = [-p[1]] if n[1] < 0 else [p[1] - h for h in heights]
    d = min((abs(v) for v in lines), default=1e9)
    far = float(np.interp(d, [24 * scale, 110 * scale], [0, 1]))
    return 1 - (1 - far) * float(np.interp(abs(n[1]), [0.5, 0.9], [0, 1]))


def level_share(n, free):
    """How much of its way up or down a round shape keeps near a foot or a head."""
    return free if abs(n[1]) < 0.9 else free * free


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
            edges,
            points(s, (0.3, 0.5, 0.7)),
            np.array([side, 0.0]),
            change,
            scale,
            135 * scale,
            whole=True,
        )
        if path:  # beside a curved waist it keeps its overhang, up to a point
            waist = way[(path[0] + 1) % n if ahead else path[0]][0] * side
            g = float(np.clip(waist, min(g, 1.5 * g), max(g, 1.5 * g)))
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
    return i, j


def moves(contours, change, every_height, scale, blade=(), quiet=(-1e9, 0), ring=None, by_hand=()):
    """The way each corner point goes: one array of (point, 2) for each contour."""
    edges, out, every = Edges(contours), [], []
    beside = blade and Edges(blade)
    sides = {}  # what each end of a curve would gain far from a foot or a head
    round_edges = Edges(ring) if ring else edges  # a barred ring is judged without its bar
    for c in contours:
        ends, top = [], max(p[1] for s in c for p in s)
        heights = [h for h in every_height if h > top - 40 * scale] or every_height
        for s in c:
            straight = len(s) == 2
            size = np.hypot(*(s[-1] - s[0]))
            if straight:
                n = right(start(s))
                at = points(s, (0.12, 0.3, 0.5, 0.7, 0.88))
                g = gain(edges, at, n, change, scale, straight=size > 90 * scale)
                g = 0 if held(points(s, [0.5])[0], n, heights, scale) else g
                # but not the upright stem beside it
                if (
                    blade
                    and abs(n[0]) < 0.99
                    and (h := beside.hit(points(s, [0.5])[0], n))
                    and h[0] < 60 * scale
                ):
                    g = 0  # the cut that a sword lies in
                ends.append((n, g, n, g, size))
                continue
            row, full = [], []
            for t, d in ((0.04, start(s)), (0.96, end(s))):
                p, n = points(s, [t])[0], right(along(s, t))
                g = gain(round_edges, [p], n, change, scale)
                m = right(d)
                q = s[0] if t < 0.5 else s[-1]
                full.append(g)
                row += [m, 0 if held(q, m, heights, scale) else g * near(q, m, heights, scale)]
            ends.append((*row, size))
            sides[len(every), len(ends) - 1] = full
        every.append(ends)
    level_up(contours, every, scale)
    heights = every_height
    for which, (c, ends) in enumerate(zip(contours, every)):
        follow(c, ends, scale)
        way = []
        for i in range(len(c)):
            (*_, n1, g1, _), (n2, g2, *_) = ends[i - 1], ends[i]
            flat1, flat2 = len(c[i - 1]) == 2, len(c[i]) == 2
            turn = abs(float(np.arctan2(n1[0] * n2[1] - n1[1] * n2[0], n1 @ n2)))
            if turn < SMOOTH:
                g = g1 if flat1 and not flat2 else g2 if flat2 and not flat1 else (g1 + g2) / 2
                g = 0 if 0 in (g1, g2) and abs(n1[1]) > 0.9 else g
                n = unit(n1 + n2)
                a, b = sides.get((which, (i - 1) % len(c))), sides.get((which, i))
                if a and b and (free := near(c[i][0], np.array([0, n[1]]), heights, scale)) < 1:
                    # a round shape that stands on its line only gets wider there
                    g = (a[1] + b[0]) / 2
                    way.append(n * g * (1, level_share(n, free)))
                    continue
                way.append(n * g)
                continue
            # a crevice between a stem and a curve fills up only a little
            crevice = n1 @ n2 < -0.6 and flat1 != flat2
            most = (1.5 if crevice else 3.2) * max(abs(g1), abs(g2), 0.01)
            if (g1 == 0) != (g2 == 0):
                # one side stays: slide along it, no further than a blunt corner would
                n, m, g = (n1, n2, g2) if g1 == 0 else (n2, n1, g1)
                d = right(n)
                w = g / (d @ m) if abs(d @ m) > 0.02 else 0
                level = abs(n[1]) > 0.9  # a foot or a head keeps its line exactly
                way.append((np.array([d[0], 0]) if level else d) * np.clip(w, -most, most))
                continue
            # both sides keep their distance; at a sharp corner the more upright side stays
            # true and the other gives way
            (n, g), (m, k) = sorted(((n1, g1), (n2, g2)), key=lambda r: -abs(r[0][0]))
            d = right(n)
            slide = (k - g * (n @ m)) / (d @ m) if abs(d @ m) > 0.02 else 0
            v = n * g + d * np.clip(slide, -most, most)
            if peak(c, i, heights, scale):
                v[1] = 0
            way.append(v)
        for i in range(len(c)):
            boss(c, way, i, ends, scale)
        slabs(c, way, scale)
        lips(c, way, ends, scale)
        true_lines(c, way, ends, scale)
        for s, v in zip(c, way):
            # no corner leaves the line it stands on
            if abs(s[0][1]) < 7 * scale:
                v[1] = 0
            elif abs(s[0][1]) < 12 * scale:
                v[1] = max(v[1], 0)
            elif any(abs(s[0][1] - h) < 12 * scale for h in heights):
                v[1] = min(v[1], 0)
        fixed = set()
        for i, s in enumerate(c):
            blunt(c, way, i, ends, heights, scale)
            if flag := tip(s, heights, scale):
                side, free = flag
                fixed |= {*serif(c, way, i, side, free, edges, change, scale)}
        way = np.array(way)
        bows(c, way, scale)
        way[[s[0][1] < quiet[0] for s in c]] *= quiet[1]
        way = together(c, way, scale, fixed)
        if change.flares:
            was = np.array(way, float)
            for i, s in enumerate(c):
                j = (i + 1) % len(c)
                for a, b, at in ((i, j, i), (j, i, j)):
                    # a smooth point is no end
                    u, v = c[at - 1][-1] - c[at - 1][-2], c[at][1] - c[at][0]
                    if u @ v > 0.8 * np.hypot(*u) * np.hypot(*v):
                        continue
                    # the flared end of an arm grows with the arm
                    if len(s) == 4 and np.hypot(*was[a]) < 8 * scale < 0.8 * np.hypot(*was[b]):
                        way[a] = 0.9 * was[b]
            new = np.hypot(*(way - was).T) > 0
            for i in range(len(c)):
                j, k = i - 1, (i + 1) % len(c)
                if new[j] and new[k] and not new[i]:
                    way[i] = (way[j] + way[k]) / 2  # the middle of the end goes along
        for x, y, *own in by_hand:
            for i, s in enumerate(c):
                if np.hypot(*(s[0] - (x, y))) < 1.5 * scale:
                    way[i] = [w if v is None else v for v, w in zip(own, way[i])]
        out.append(shut(c, way))
    return edges, out


def level_up(contours, every, scale):
    """Straight edges on one line, such as a stem above and below an arm, move alike."""
    rows = {}
    for c, ends in zip(contours, every):
        for k, (s, e) in enumerate(zip(c, ends)):
            n = e[0]
            if len(s) == 2 and e[1] and max(abs(n)) > 0.9995 and e[-1] > 12 * scale:
                a = int(abs(n[0]) < 0.5)
                rows.setdefault((a, n[a] > 0, round(s[0][a] / scale)), []).append((e[-1], ends, k))
    for row in rows.values():
        size, best, k = max(row, key=lambda r: r[0])
        g = best[k][1]
        for size, ends, k in row:
            n = ends[k][0]
            ends[k] = (n, g, n, g, size)


def follow(c, ends, scale):
    """A short straight piece at the end of a long one, nearly on its line, goes with it."""
    n = len(c)
    for i, s in enumerate(c):
        if len(s) == 4 or not ends[i][-1] < 40 * scale:
            continue
        for k in (i - 1, (i + 1) % n):
            if len(c[k]) == 2 and ends[k][-1] > 90 * scale and ends[k][0] @ ends[i][0] > 0.95:
                g = ends[k][1]
                ends[i] = (ends[i][0], g, ends[i][0], g, ends[i][-1])


def peak(c, i, heights, scale):
    """True for a point of an arch or a V, which keeps its height."""
    p, a, b = c[i][0], -end(c[i - 1]), start(c[i])
    if a[1] * b[1] <= 0.02:
        return False
    if a[1] < 0:
        return any(h - 4 * scale < p[1] < h + 60 * scale for h in heights)
    return -60 * scale < p[1] < 4 * scale


def boss(c, way, i, ends, scale):
    """The small point on a crossbar rides on the bar and keeps its size."""
    n = len(c)
    j, k = (i + 1) % n, (i + 2) % n
    for s in (c[i], c[j]):
        d = np.abs(s[-1] - s[0])
        if len(s) != 2 or not 8 * scale < np.hypot(*d) < 45 * scale or min(d) < 0.3 * max(d):
            return
    a, b = c[i][-1] - c[i][0], c[j][-1] - c[j][0]
    if a[0] * b[0] < 0 or a[1] * b[1] > 0 or abs(c[i][0][1] - c[j][-1][1]) > 3 * scale:
        return
    n1, g1, n2, g2 = ends[i - 1][2], ends[i - 1][3], ends[k][0], ends[k][1]
    if min(abs(n1[1]), abs(n2[1])) < 0.6:
        return
    up = np.sign(n1[1]) * (g1 + g2) / 2
    for q in (i, j, k):
        way[q] = np.array([0.0, up])


def slabs(c, way, scale):
    """The top of a serif, level but slightly hollow, goes up or down in one piece."""
    n = len(c)
    level = [min(abs(start(s)[0]), abs(end(s)[0])) > 0.94 for s in c]
    if all(level):
        return
    first = level.index(False)
    run = []
    for k in range(first + 1, first + n + 1):
        if level[k % n]:
            run.append(k % n)
            continue
        if len(run) > 1:
            a, b = c[run[0]], c[run[-1]]
            corner = abs(end(c[run[0] - 1])[0]) < 0.5 and abs(start(c[k % n])[0]) < 0.5
            if corner and np.hypot(*(b[-1] - a[0])) < 260 * scale:
                ends = [*run, k % n]
                up = np.mean([way[q][1] for q in ends])
                for q in ends:
                    way[q][1] = up
        run = []


def true_lines(c, way, ends, scale):
    """A long level edge stays level, also where a sharp corner held one end back."""
    n = len(c)
    for i, s in enumerate(c):
        up = right(start(s))
        if len(s) == 2 and abs(up[1]) > 0.9995 and ends[i][-1] > 14 * scale and ends[i][1]:
            for q in (i, (i + 1) % n):
                way[q][1] = up[1] * ends[i][1]


def lips(c, way, ends, scale):
    """The serif at the end of a middle arm keeps standing out above and below the arm."""
    n = len(c)
    for i, s in enumerate(c):
        up = right(start(s))
        if len(s) != 2 or abs(up[1]) < 0.95 or ends[i][-1] > 30 * scale:
            continue
        for step in (-1, 1):
            arm = (i + step) % n
            while len(c[arm]) == 4 and (arm - i) * step % n < 4:
                arm = (arm + step) % n
            if len(c[(i + step) % n]) == 2 or len(c[arm]) == 4 or ends[arm][-1] < 40 * scale:
                continue
            if right(start(c[arm])) @ up < 0.95:
                continue
            lift = way[(arm + 1) % n if step < 0 else arm][1]
            for q in (i, (i + 1) % n):
                way[q][1] = 1.1 * lift


def bows(c, way, scale):
    """A short bow between two corners, such as the start of a tail, keeps its height."""
    n = len(c)
    corner = [abs(float(end(c[i - 1]) @ start(c[i]))) < np.cos(0.4) for i in range(n)]
    for i in range(n):
        h, j = (i - 1) % n, (i + 1) % n
        if corner[i] or not (corner[h] and corner[j]) or len(c[h]) == 2 or len(c[i]) == 2:
            continue
        a, m, b = c[h][0], c[i][0], c[j][0]
        if np.hypot(*(b - a)) > 230 * scale:
            continue

        def height(a, m, b):
            return float((m - a) @ right(unit(b - a)))

        if abs(height(a, m, b)) > 0.25 * np.hypot(*(b - a)):
            continue  # a bowl, not a bow
        d = right(unit(b + way[j] - a - way[h]))
        new = height(a + way[h], m + way[i], b + way[j])
        way[i] = way[i] + d * (height(a, m, b) - new)


def blunt(c, way, i, ends, heights, scale):
    """The short flat top of a beak keeps its width and goes with the face of the beak."""
    s, j, h = c[i], (i + 1) % len(c), (i - 1) % len(c)
    n = right(start(s))
    if len(s) != 2 or ends[i][-1] > 45 * scale or not held(s[0], n, heights, scale):
        return
    before, after = len(c[h]) == 2, len(c[j]) == 2
    if before != after:
        way[i][0] = way[j][0] = (way[i] if before else way[j])[0]


def together(c, way, scale, fixed=()):
    """The ends of a tiny piece move as one, so that it cannot turn into a nick."""
    n = len(c)
    size = [np.hypot(*(s[-1] - s[0])) for s in c]
    way_of = [unit(s[-1] - s[0]) for s in c]
    tiny = [
        size[k] < 6 * scale
        or size[k] < 15 * scale
        and any(
            len(c[j]) == 2 and size[j] > 60 * scale and way_of[j] @ way_of[k] > 0.97
            for j in (k - 1, (k + 1) % n)
        )
        for k in range(n)
    ]
    if not any(tiny) or all(tiny):
        return way
    first = tiny.index(False)
    run = []
    for k in range(first + 1, first + n + 1):
        run.append(k % n)
        if not tiny[k % n]:
            if len(run) > 1:
                own = [q for q in run if q in fixed]
                new = way[own or run].mean(0)
                if not own:
                    # a long upright or level edge on either side keeps its line
                    for q, j in ((run[0], run[0] - 1), (run[-1], run[-1])):
                        for axis in (0, 1):
                            if (
                                len(c[j]) == 2
                                and size[j] > 20 * scale
                                and abs(way_of[j][axis]) < 0.02
                            ):
                                new[axis] = way[q][axis]
                way[run] = new
            run = []
    return way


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


def angle(a, b):
    return float(np.arctan2(a[0] * b[1] - a[1] * b[0], a @ b))


def eased(old, new, scale):
    """At a smooth point the curve turns with the pieces beside it, so that it stays round."""
    n = len(old)
    for i in range(n):
        a, b, p, q = old[i - 1], old[i], new[i - 1], new[i]
        d = start(b)
        if len(a) == len(b) == 2 or abs(angle(end(a), d)) > SMOOTH:
            continue
        if len(a) == 4 and len(b) == 4 and max(abs(d)) > 0.97:
            continue  # the far end of a bowl stays upright or level
        if len(a) != len(b) and max(abs(d)) > 0.999:
            continue  # so does a curve out of an upright or level edge
        if min(np.hypot(*(s[-1] - s[0])) for s in (a, b, p, q)) < 25 * scale:
            continue
        turns = [angle(s[-1] - s[0], t[-1] - t[0]) for s, t in ((a, p), (b, q))]
        w = np.array([1 / np.hypot(*(s[-1] - s[0])) for s in (a, b)])
        t = turns[0] if len(a) == 2 else turns[1] if len(b) == 2 else float(w @ turns / w.sum())
        t = float(np.clip(t, -0.35, 0.35))
        turn = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]])
        if len(p) == 4:
            p[2] = p[3] + (p[2] - p[3]) @ turn
        if len(q) == 4:
            q[1] = q[0] + (q[1] - q[0]) @ turn
    return new


ANGLES = [np.array([np.cos(a), np.sin(a)]) for a in np.linspace(0, np.pi, 60, endpoint=False)]


def set_in_line(stones, edges, way, scale, share=1):
    """Stones and windows above each other in one upright stem keep one axis."""
    places = [placed(c, edges, way, scale) for c in stones]
    out = []
    for c, p in zip(stones, places):
        if not p:
            out.append(c)
            continue
        mid, d, k, shift, a = p
        if abs(d[0]) > 0.99:
            line = [
                q for q in places if q and abs(q[1][0]) > 0.99 and abs(q[0][0] - mid[0]) < 5 * scale
            ]
            d, a = np.array([1.0, 0]), np.array([0, 1.0])
            k = float(np.median([q[2] for q in line]))
            shift = float(np.median([q[3] * np.sign(q[1][0]) for q in line]))
        # across the stroke only: what lies on its middle line stays there
        side = right(a)
        slim = 0.7 if abs(a[0]) > 0.3 else 1
        turn = np.eye(2) + (k - 1) * share * slim * np.outer(side, side)
        out.append([(s - mid) @ turn + mid + shift * d for s in c])
    return out


def placed(c, edges, way, scale):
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
        return None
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
        return None
    t, (da, qa), (db, qb) = best

    def at(q):
        i, s, u = q
        w = way[i]
        return float((w[s] * (1 - u) + w[(s + 1) % len(w)] * u) @ d)

    a, b = at(qa), at(qb)
    k, shift = 1 + (a - b) / t, (a * db + b * da) / t
    run = [along(edges.contours[i][s], u) for i, s, u in (qa, qb)]
    run = unit(run[0] + run[1] * np.sign(run[0] @ run[1]))
    if abs(run @ right(d)) < 0.7:
        run = right(d)
    return mid, d, k, shift, run


def reweigh(contours, inlay, change, heights, scale=1.0, quiet=(-1e9, 0), ring=None, by_hand=()):
    """New contours, piece for piece like the old.

    inlay: "" for the letter itself, "in" for a contour inside a stroke, "own" for an
    ornament in an opening, "top" for a crown and "blade" for a sword.
    quiet: (y, share) a hook or tail below y changes only by this share.
    ring: the same letter without its bar.
    by_hand: (x, y, dx, dy) for corners that are placed by eye.
    """
    solid = [c for c, i in zip(contours, inlay) if not i]
    if not solid:
        return contours
    blade = [c for c, i in zip(contours, inlay) if i == "blade"]
    edges, way = moves(solid, change, heights, scale, blade, quiet, ring, by_hand)
    grown = []
    for c, w in zip(solid, way):
        p = [s[0] + v for s, v in zip(c, w)]
        new = [carry(s, p[i], p[(i + 1) % len(c)]) for i, s in enumerate(c)]
        grown.append(eased(c, new, scale))
    grown = iter(grown)
    stones = [c for c, i in zip(contours, inlay) if i == "in"]
    stones = iter(set_in_line(stones, edges, way, scale, change.stones))
    out = [next(grown) if not i else next(stones) if i == "in" else None for i in inlay]
    k = np.array([change.wide, 1])
    out = [c and [s * k for s in c] for c in out]
    out = [
        c or (carried(old, contours, inlay, i, change) if i in ("top", "blade") else None)
        for c, old, i in zip(out, contours, inlay)
    ]
    own = [c for c, i in zip(contours, inlay) if i == "own"]
    if own:
        place = settle(own, edges, Edges([c for c, i in zip(out, inlay) if c and not i]), change)
        out = [c or place(old) for c, old in zip(out, contours)]
    return out


def through(blade, letter):
    """True for a sword that hangs in a ring and passes over it."""
    top = [max(q[1] for c in cs for s in c for q in s) for cs in (blade, letter)]
    return top[0] > 0.62 * top[1]


def carried(contour, contours, inlay, kind, change):
    """A crown goes along as it is; a sword gets broader and moves off by what the letter grows."""
    p = np.vstack([s for c, i in zip(contours, inlay) if i == kind for s in c])
    lo, hi = p.min(0), p.max(0)
    mid = (lo + hi) / 2
    if kind == "top":
        return [s + (mid[0] * (change.wide - 1), 0) for s in contour]
    axis = np.linalg.eigh(np.cov(p.T))[1].T[1]
    axis = axis * np.sign(-axis[1])  # towards the point
    d = right(axis)
    # through a ring it stays as it is; below an arm it gets broader and makes room
    mine, letter = ([c for c, i in zip(contours, inlay) if i == k] for k in (kind, ""))
    free = not through(mine, letter)
    turn = np.eye(2) + 0.32 * free * change.up * np.outer(d, d)
    room = 0.04 * free
    away = axis * room * change.up * np.hypot(*(hi - lo))
    return [((s - mid) @ turn + mid + away) * (change.wide, 1) for s in contour]


def settle(own, before, after, change):
    """Keep an ornament in the middle of its opening, and small enough for it."""
    p = np.vstack([s for c in own for s in c])
    lo, hi = p.min(0), p.max(0)
    mid = (lo + hi) / 2
    side = np.array([1.0, 0])

    def room(edges, x):
        out = []
        for d in (-side, side):
            hits = [
                edges.hit(np.array([x, mid[1] + f * (hi - lo)[1]]), d)
                for f in (-0.3, -0.15, -0.05, 0, 0.05, 0.15, 0.3)
            ]
            hits = [h[0] for h in hits if h]
            out.append(min(hits) if hits else None)
        return out

    x = mid[0] * change.wide
    (a, b), (c, d) = room(before, mid[0]), room(after, x)
    size = 1.0
    if a and b and c and d:
        x += ((d - c) - (b - a) * (c + d) / (a + b)) / 2
        size = float(np.clip((c + d) / (a + b), 0.8, 1.06))
    elif a and c:
        x += a - c
        size = float(np.clip(1 - 0.3 * change.up, 0.84, 1.06))
    return lambda contour: [(s - mid) * size + (x, mid[1]) for s in contour]


def mixed(a, b, t):
    """The drawing a share t of the way from a to b."""
    return [[p + (q - p) * t for p, q in zip(c, d)] for c, d in zip(a, b)]
