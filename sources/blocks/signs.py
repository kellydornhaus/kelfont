"""Letters and signs drawn from the family's own letters.

These replace shapes that did not belong to the family. Each is made in every
master weight, so they follow the weights like the letters do.
"""

import math

import weights as W
from kit import BAR, LEVEL, UP, Glyph, make, pick, polygon, smooth, tube

SOFT = {100: 10, 400: 22, 900: 24}
SIDE = {100: 50, 400: 34, 900: 30}  # room beside a stem


class Signs:
    def __init__(self, glyphs, round_):
        self.g = glyphs
        self.round = round_

    # --- pieces ---

    def soft(self, w):
        return 0 if self.round else SOFT[w]

    def bar(self, w, x0, x1, y, thick=None, tilt=5):
        """A level bar, a little out of true like the other letters."""
        h = (thick or BAR[w]) / 2
        return polygon(
            [
                (x0, y - h - tilt),
                (x1, y - h + tilt),
                (x1 + 3, y + h + tilt),
                (x0 - 2, y + h - tilt),
            ],
            self.soft(w),
        )

    def post(self, w, x, y0, y1, thick=None, lean=0):
        h = (thick or UP[w]) / 2
        return polygon(
            [(x - h, y0), (x + h, y0 + 3), (x + h + lean, y1), (x - h + lean, y1 - 4)],
            self.soft(w),
        )

    def line(self, w, points, thick, tilt=(0, 0)):
        return tube(points, thick, self.soft(w), self.round, tilt)

    def ring(self, w, x, y, rx, ry, thick):
        """A closed loop: an oval, or eight straight cuts."""
        out = []
        for hole, a, b in ((False, rx, ry), (True, rx - thick, ry - thick)):
            if self.round:
                pts = [(x + a, y, 90), (x, y + b, 180), (x - a, y, -90), (x, y - b, 0)]
                out.append(oval(pts, hole))
            else:
                k = 0.44
                pts = [
                    (x + a, y - b * k), (x + a * 0.98, y + b * k * 1.05), (x + a * k, y + b),
                    (x - a * k * 1.05, y + b * 0.99), (x - a, y + b * k), (x - a * 0.98, y - b * k),
                    (x - a * k, y - b), (x + a * k * 1.05, y - b * 0.99),
                ]  # fmt: skip
                out.append(polygon(pts, 0 if hole else self.soft(w), hole))
        return out

    def with_(self, name, f, wide=None):
        """A letter with more pieces: f(letter, weight) -> contours."""
        g = self.g[name]
        return Glyph(
            {w: (g[w][0] + f(g, w), pick(wide, w) if wide else g[w][1]) for w in g}
        )

    def set(self, f, side=1.0):
        """Contours alone, with even room on both sides."""
        out = make(lambda w: (f(w), 0))
        return self.spaced(out, side)

    def spaced(self, g, side=1.0):
        out = Glyph()
        for w in g:
            x0, _, x1, _ = g.box(w)
            room = SIDE[w] * side
            out[w] = (
                [[s + (room - x0, 0) for s in c] for c in g[w][0]],
                x1 - x0 + 2 * room,
            )
        return out

    # --- joined letters ---

    def pair(self, a, b, over):
        """Two letters that share a stroke. over: how much of it is shared."""
        a, b = self.g[a], self.g[b]
        out = Glyph()
        for w in a:
            dx = a.box(w)[2] - UP[w] * pick(over, w) - b.box(w)[0]
            out[w] = (
                a[w][0] + [[s + (dx, 0) for s in c] for c in b[w][0]],
                dx + b[w][1],
            )
        return out

    def ash(self):
        """AE: the left leg and bar of A against an E."""
        e, a = self.g["E"], self.g["A"]

        def f(w):
            x0, y0, _, y1 = e.box(w)
            t = UP[w]
            dx = {100: 340, 400: 452, 900: 492}[w] - x0
            stem = x0 + dx
            lean = t * {100: 1, 400: 0.84, 900: 0.8}[w]
            leg = [(34 + lean * 0.5, a.box(w)[1]), (stem + t * 0.42, y1 - 6)]
            low = y0 + (y1 - y0) * 0.22
            left = 34 + t * 0.9 + 60
            cs = [[s + (dx, 0) for s in c] for c in e[w][0]]
            cs.append(slab(leg, lean * 1.02, y1 - LEVEL[w] * 0.98, self.soft(w)))
            cs.append(
                self.bar(
                    w,
                    left,
                    stem + t * 0.5,
                    low,
                    LEVEL[w] * {100: 0.82, 400: 0.68, 900: 0.62}[w],
                )
            )
            return cs, dx + e[w][1]

        return make(f)

    # --- the set ---

    def draw(self):
        g, bar, post, line = self.g, self.bar, self.post, self.line
        out = {}
        out["AE"] = self.ash()
        out["OE"] = self.pair("O", "E", {100: 1.12, 400: 0.92, 900: 0.92})
        out["ae"] = self.pair(
            "a", "e", {100: 1.15 if self.round else 0.55, 400: 0.95, 900: 0.95}
        )
        out["oe"] = self.pair(
            "o", "e", 0.95 if self.round else {100: 0.55, 400: 0.9, 900: 0.9}
        )

        def cross(name, y, x0, x1, thick=BAR):
            def f(l, w):
                a, b = pick(x0, w), pick(x1, w)
                return [bar(w, l.edges(w, y)[0] + a, l.edges(w, y)[0] + b, y, thick[w])]

            return f

        strike = {100: 74, 400: 104, 900: 112}
        d = self.with_(
            "D",
            cross(
                "D",
                350,
                {100: -78, 400: -62, 900: -56},
                {100: 200, 400: 268, 900: 292},
                strike,
            ),
        )
        out["Eth"] = d.shift({100: 40, 400: 34, 900: 30}, 0, True)
        out["Dcroat"] = out["Eth"]
        for name, new, y, lo, hi in (
            ("d", "dcroat", 594, 160, 74),
            ("h", "hbar", 612, 26, 170),
        ):
            l = g[name]
            out[new] = Glyph(
                {
                    w: (
                        l[w][0]
                        + [
                            bar(
                                w,
                                l.edges(w, y)[-2] - lo * k,
                                l.edges(w, y)[-1] + hi * k,
                                y,
                                BAR[w],
                            )
                        ],
                        l[w][1] + (0 if name == "h" else 58),
                    )
                    for w in l
                    for k in ((0.95 if w == 100 else 0.85),)
                }
            )
        h = g["H"]
        out["Hbar"] = (
            Glyph(
                {
                    w: (
                        h[w][0]
                        + [bar(w, h.box(w)[0] - 44, h.box(w)[2] + 44, 536, BAR[w])],
                        h[w][1],
                    )
                    for w in h
                }
            )
            .shift(24, 0, True)
            .wide(lambda w: h[w][1] + 48)
        )

        def slash(name, y0, y1, reach):
            l = g[name]

            def f(l, w):
                x = sum(l.edges(w, (y0 + y1) / 2)[:2]) / 2
                r = UP[w] / 2 + reach
                return [
                    line(
                        w,
                        [(x - r, y0), (x + r, y1)],
                        BAR[w] * 1.12,
                    )
                ]

            room = {100: 34, 400: 62, 900: 66}
            return (
                self.with_(name, f)
                .shift(room, 0, True)
                .wide(lambda w: l[w][1] + room[w] * (1.5 if w == 100 else 2))
            )

        out["Lslash"] = slash("L", 268, 424, 72)
        out["lslash"] = slash("l", 262, 430, 76)

        def through(name, reach):

            def f(l, w):
                x0, y0, x1, y1 = l.box(w)
                t = {100: 62, 400: 78, 900: 80}[w]
                p, q = (
                    (x0 + (x1 - x0) * 0.1, y0 - reach),
                    (x1 - (x1 - x0) * 0.1, y1 + reach),
                )
                at = lambda k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
                k = {100: 0.17, 400: 0.2, 900: 0.21}[w]
                return [line(w, [p, at(k)], t), line(w, [at(1 - k), q], t)]

            return self.with_(name, f)

        out["Oslash"] = through("O", 34)
        out["oslash"] = through("o", 40)

        i, j = g["i"], g["j"]
        tall = lambda l: max(range(len(l[400][0])), key=lambda k: extent(l[400][0][k]))
        out["dotlessi"] = i.only(tall(i))
        out["uni0237"] = j.only(tall(j))

        out["Thorn"] = self.thorn()
        p = g["p"]
        out["thorn"] = Glyph({w: (p[w][0] + [self.ascender(p, w)], p[w][1]) for w in p})
        out["eth"] = self.eth()
        out["germandbls"] = self.sharp(False)
        out["uni1E9E"] = self.sharp(True)

        def cent(l, w):
            x = (l.box(w)[0] + l.box(w)[2]) / 2 + 16
            t = BAR[w] * 1.05
            _, y0, _, y1 = l.box(w)
            return [
                post(w, x, y1 - LEVEL[w] * 0.6, y1 + 92, t),
                post(w, x, y0 - 92, y0 + LEVEL[w] * 0.6, t),
            ]

        out["cent"] = self.with_("c", cent)
        out["sterling"] = self.set(self.pound)

        def yen(l, w):
            x = sum(l.edges(w, 60)[:2]) / 2
            r = {100: 170, 400: 200, 900: 215}[w]
            t = {100: 62, 400: 76, 900: 80}[w]
            return [bar(w, x - r, x + r, 236, t), bar(w, x - r, x + r, 92, t)]

        out["yen"] = self.with_("Y", yen)
        out["section"] = self.set(self.section)
        out["paragraph"] = self.set(self.pilcrow)
        for name, inside, size, dx in (
            ("copyright", "C", 0.5, -4),
            ("registered", "R", 0.48, 12),
        ):
            out[name] = self.circled(inside, size, dx)
        small = lambda n, k, y: self.spaced(g[n].heavier(0.42).scale(k).shift(0, y))
        t, m = small("T", 0.46, 380), small("M", 0.46, 380)
        out["trademark"] = Glyph(
            {
                w: (
                    t[w][0]
                    + [[s + (t[w][1] - SIDE[w] * 1.1, 0) for s in c] for c in m[w][0]],
                    t[w][1] + m[w][1] - SIDE[w] * 1.1,
                )
                for w in t
            }
        )
        out["ordfeminine"] = small("a", 0.58, 392)
        out["ordmasculine"] = small("o", 0.58, 392)

        for one, two, like in (
            ("guilsinglleft", "guillemotleft", "less"),
            ("guilsinglright", "guillemotright", "greater"),
        ):
            s = self.spaced(self.guil(like))
            out[one] = s
            step = {w: s[w][1] - SIDE[w] * 0.9 for w in s}
            out[two] = Glyph(
                {w: (s[w][0] + s.shift(step)[w][0], s[w][1] + step[w]) for w in s}
            )

        plus = g["plus"]
        mid = {w: (plus.box(w)[1] + plus.box(w)[3]) / 2 for w in plus}
        thick = {w: thickness(plus, w) for w in plus}
        out["minus"] = make(
            lambda w: (
                [bar(w, plus.box(w)[0], plus.box(w)[2], mid[w], thick[w], 2)],
                plus[w][1],
            )
        )
        if not self.round:
            x = {w: plus.middle(w)[0] for w in plus}
            out["multiply"] = self.spaced(plus.rotate(45, x, mid), 0.8)
            dot = g["period"].scale(0.7)
            out["divide"] = Glyph(
                {
                    w: (
                        out["minus"][w][0]
                        + [
                            [
                                s
                                + (
                                    x[w] - dot.middle(w)[0],
                                    mid[w] + way * r - dot.middle(w)[1],
                                )
                                for s in c
                            ]
                            for way in (1, -1)
                            for c in dot[w][0]
                            for r in ({100: 118, 400: 146, 900: 160}[w],)
                        ],
                        plus[w][1],
                    )
                    for w in plus
                }
            )
        return out

    def guil(self, like):
        x = -1 if like == "less" else 1

        def f(w):
            t = {100: 82, 400: 132, 900: 160}[w]
            r = {100: 72, 400: 90, 900: 96}[w]
            pts = [(-x * r, 430), (x * r, 264), (-x * r, 90)]
            return [tube(pts, t, self.soft(w), False)], 0

        return make(f)

    def thorn(self):
        def f(w):
            t, v = UP[w], LEVEL[w]
            x = {100: 58, 400: 36, 900: 32}[w]
            r = {100: 510, 400: 560, 900: 590}[w]
            y0, y1 = 118, 588
            stem = post_(x, t, self.soft(w))
            if self.round:
                out = smooth([(x + t * 0.4, y0, -90, 0), (r * 0.55, y0, 0), (r, (y0 + y1) / 2 - 8, 90),
                              (r * 0.5, y1, 180), (x + t * 0.4, y1 - 12, 184, -90)])  # fmt: skip
                h = [(x + t - 2, y0 + v + 2, 90, 90), (x + t - 4, y1 - v - 14, 90, 8), (r * 0.52, y1 - v, 0),
                     (r - t * 0.98, (y0 + y1) / 2 - 4, -90), (r * 0.54, y0 + v, 180)]  # fmt: skip
                hole = corner(h, True)
            else:
                out = polygon([(x + t * 0.4, y0 - 6), (r - 40, y0 + 18), (r, y0 + 130), (r - 12, y1 - 90),
                               (r - 120, y1 + 4), (x + t * 0.4, y1 - 8)], self.soft(w))  # fmt: skip
                hole = polygon([(x + t, y0 + v), (r - t + 4, y0 + v + 16), (r - t, y1 - v - 40),
                                (x + t - 2, y1 - v)], 0, True)  # fmt: skip
            return [stem, out, hole], r + {100: 48, 400: 26, 900: 22}[w]

        return make(f)

    def ascender(self, p, w):
        a, b = p.edges(w, 430)[:2] if len(p.edges(w, 430)) > 3 else p.edges(w, 300)[:2]
        x = (p.edges(w, 60)[0] + a) / 2
        t = min(UP[w], b - a + 10)
        return polygon(
            [(x, 300), (x + t, 300), (x + t + 8, 690), (x + 6, 700)], self.soft(w)
        )

    def eth(self):
        """A round o whose right side runs on up to the left, with a bar."""
        o = self.g["o"]

        def f(w):
            x0, _, x1, _ = o.box(w)
            t = UP[w] * 0.94
            mid = (x0 + x1) / 2
            pts = [(mid + 40, 596), (mid - 104, 764)]
            if self.round:
                pts = [(x1 - t * 0.52, 250), (x1 - t * 0.62 - 12, 430), *pts]
            else:  # it grows out of the upper right side
                pts = [(x1 - t * 0.98, 392), *pts]
            across = self.line(
                w, [(mid - 166, 600), (mid + 134, 728)], {100: 58, 400: 70, 900: 72}[w]
            )
            thick = [t, t * 0.94] if self.round else [t * 0.9]
            thick += [
                t * pick({100: 0.84, 400: 0.68, 900: 0.62}, w),
                t * pick({100: 0.74, 400: 0.52, 900: 0.48}, w),
            ]
            return [*o[w][0], self.line(w, pts, thick), across], o[w][1]

        return make(f)

    def sharp(self, cap):
        """The sharp s: a stem, an arch and two bowls."""

        def f(w):
            t, v = {100: 92, 400: 180, 900: 194}[w], {100: 82, 400: 138, 900: 150}[w]
            x = {100: 60, 400: 38, 900: 34}[w]
            top = 700
            r = {100: 500, 400: 588, 900: 616}[w] + (46 if cap else 0)
            a = r - {100: 60, 400: 44, 900: 40}[w]  # the arch stands in from the foot
            waist = 400
            gap = 42 if w == 100 else 0  # keep stem and foot apart
            if self.round:
                out = corner(
                    [
                        (x, 0, -90, 0), (x + t, 4, 0, 90), (x + t - 4, 430, 90),
                        ((x + a) / 2 + t * 0.06, top - v, 0), (a - t * 0.96, 530, -90),
                        (a - t * 1.28, waist + v * 0.24, -150, -88), (a - t * 1.28, waist - v * 0.62, -88, -8),
                        (r - t, 214, -90), (r - t * 1.35, v - 6, 186), (x + t * 1.3 + gap, v + 6, 172, -98),
                        (x + t * 1.24 + gap, 2, -98, -8), (r - t * 1.05, -10, 4), (r, 206, 90),
                        (a - 10, waist - 8, 140, 40), (a, 540, 90), ((x + a) / 2 + 10, top + 8, 180),
                        (x + 4, 450, -92),
                    ],
                )  # fmt: skip
            else:
                k = 0.0
                out = polygon(
                    [
                        (x + 4, 6), (x + t, 2), (x + t - 4, 520), (x + t + 30, top - v), (a - t - 24, top - v - 6),
                        (a - t, 560), (a - t * 1.3, waist + v * 0.2), (a - t * 1.22, waist - v * 0.62 - 20),
                        (r - t, 262), (r - t - 14, v + 6), (x + t * 1.3 + gap, v - 6), (x + t * 1.24 + gap, 4),
                        (r - 110, -8), (r - 10, 58), (r + 4, 282), (a - 26, waist - 2 + k), (a + 2, 500),
                        (a - 8, 612), (a - 116, top + 4), (x + 96, top), (x + 8, 604),
                    ],
                    self.soft(w),
                )  # fmt: skip
            return [out], r + {100: 46, 400: 26, 900: 22}[w]

        return make(f)

    def pound(self, w):
        t = UP[w] * 0.92
        v = LEVEL[w]
        x = 190
        r = {100: 440, 400: 470, 900: 480}[w]
        if self.round:
            pts = [
                (r, 590),
                (r - 130, 700 - v / 2),
                (x + 26, 600),
                (x, 440),
                (x + 6, 260),
                (x - 60, 40),
            ]
        else:
            pts = [
                (r, 580),
                (r - 90, 690 - v / 2),
                (x + 80, 700 - v / 2),
                (x, 580),
                (x + 6, 200),
                (x - 50, 60),
            ]
        return [
            self.line(w, pts, [v * 0.95, v, t * 0.98, t, t, t * 0.9]),
            self.bar(w, x - 160, x + 210, 338, BAR[w] * 1.05),
            self.bar(w, x - 150, r + 16, v / 2 - 4, v),
        ]

    def section(self, w):
        """A ring with a hook above and the same hook turned below."""
        t = {100: 76, 400: 112, 900: 122}[w]
        r = {100: 186, 400: 216, 900: 226}[w]
        h, y = {100: 150, 400: 166, 900: 172}[w], 264
        x = t / 2 - r
        if self.round:
            hook = [
                (r - 40, 640),
                (10, 716 - t / 2),
                (x + 14, 590),
                (-r * 0.45, 470),
                (20, y + h - t / 2),
            ]
        else:
            hook = [
                (r - 14, 650),
                (-70, 706 - t / 2),
                (x, 626),
                (x + 6, 500),
                (20, y + h - t / 2),
            ]
        above = self.line(w, hook, t)
        below = [(0, 2 * y) - s for s in above]
        return self.ring(w, 0, y, r, h, t) + [above, below]

    def pilcrow(self, w):
        t = {100: 78, 400: 118, 900: 128}[w]
        gap = {100: 84, 400: 62, 900: 52}[w]
        x1 = {100: 420, 400: 500, 900: 520}[w]
        a = x1 - 2 * t - gap
        if self.round:
            bowl = corner(
                [
                    (a + t * 0.6, 292, 180),
                    (30, 494, 90),
                    (a, 700, 0, 0),
                    (a + t * 0.6, 700, 0, -90),
                ]
            )
        else:
            bowl = polygon(
                [
                    (a + t * 0.6, 288),
                    (130, 300),
                    (34, 404),
                    (40, 596),
                    (140, 700),
                    (a + t * 0.6, 700),
                ],
                self.soft(w),
            )
        return [
            bowl,
            self.bar(w, a - 20, x1 + 26, 700 - BAR[w] / 2, BAR[w], 0),
            self.post(w, a + t / 2, -90, 690, t),
            self.post(w, x1 - t / 2, -90, 690, t),
        ]

    def circled(self, inside, size, dx):
        l = self.g[inside].heavier(0.3).scale(size)

        def f(w):
            t = {100: 56, 400: 70, 900: 76}[w]
            x, y = l.middle(w)
            return self.ring(w, 0, 350, 372, 366, t) + [
                [s + (dx - x, 350 - y) for s in c] for c in l[w][0]
            ]

        return self.set(f, 0.8)


def post_(x, t, soft):
    return polygon([(x, 0), (x + t - 2, 4), (x + t + 2, 696), (x + 4, 702)], soft)


def slab(line, thick, top, soft):
    """A leaning stroke cut level at both ends."""
    (x0, y0), (x1, y1) = line
    h = thick / 2 / math.cos(math.atan2(x1 - x0, y1 - y0))
    return polygon([(x0 - h, y0), (x0 + h, y0 + 3), (x1 + h, y1), (x1 - h, y1)], soft)


def extent(c):
    p = W.flat([c][0])
    return p[:, 1].max() - p[:, 1].min()


def thickness(g, w):
    """The level stroke of a plus, measured near its left end."""
    x0, y0, _, y1 = g.box(w)
    ys = [
        y
        for y in range(int(y0), int(y1))
        if g.edges(w, y + 0.5) and g.edges(w, y + 0.5)[0] < x0 + 30
    ]
    return ys[-1] - ys[0] + 8


def oval(points, hole=False):
    return corner(points, hole)


def corner(points, hole=False):
    """Curves and corners: (x, y, angle) or (x, y, angle in, angle out)."""
    import numpy as np

    out = []
    n = len(points)
    for i in range(n):
        a, b = points[i], points[(i + 1) % n]
        p, q = np.array(a[:2], float), np.array(b[:2], float)
        u, v = a[-1], b[2]
        s = np.array([p, p + (q - p) / 3, p + (q - p) * 2 / 3, q])
        W.aim(s, u, v)
        out.append(s)
    if (W.area(out) < 0) != hole:
        from kit import back

        out = back(out)
    return out
