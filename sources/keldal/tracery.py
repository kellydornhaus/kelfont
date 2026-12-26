"""Keldal 1.000. Run with -i to proof arbitrary strings from the saved OTF."""

import math
import string
from pathlib import Path

import freetype as ft
import pathops as po
import uharfbuzz as hb
from fontTools import agl
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.bezierTools import solveQuadratic, splitCubicAtT
from fontTools.pens.t2CharStringPen import T2CharStringPen
from PIL import Image, ImageDraw

NAME = "Keldal"
ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
OTF = DIST / "Keldal-Display.otf"
LETTERS = "ADEGHIKMNORS"
CAP, SMALL = 760, 552
STEM, THIN, FLARE, SERIF = 158, 60, 72, 102
INLINE, GAP, ORNAMENT = 46, 47, 116


def path(*nodes):
    p = po.Path()
    p.moveTo(*nodes[0])
    for n in nodes[1:]:
        if len(n) == 2:
            p.lineTo(*n)
        else:
            p.cubicTo(*n)
    p.close()
    if p.clockwise:
        p.reverse()
    return p


def union(*parts):
    p = po.Path()
    for part in parts:
        if part.clockwise:
            part.reverse()
        p.addPath(part)
    return po.simplify(p)


def cut(p, *holes):
    return po.op(p, union(*holes), po.PathOp.DIFFERENCE) if holes else p


def box(a, b, c, d):
    return path((a, b), (c, b), (c, d), (a, d))


def reflect(p, h):
    return p.transform(1, 0, 0, -1, 0, h)


def leaf(x, y, width, height, lean=0):
    a, b = width / 2, height / 2
    motif = path(
        (0, b),
        (a * 0.67, b * 0.6, a, b * 0.27, a, 0),
        (a, -b * 0.27, a * 0.67, -b * 0.6, 0, -b),
        (-a * 0.67, -b * 0.6, -a, -b * 0.27, -a, 0),
        (-a, b * 0.27, -a * 0.67, b * 0.6, 0, b),
    )
    c, s = math.cos(lean), math.sin(lean)
    return motif.transform(c, s, -s, c, x, y)


def window(x0, y0, x1, y1, scale=1, diagonal=False):
    # The two arched lights cradle a seed. Rotate as a unit into the stem.
    length = math.hypot(x1 - x0, y1 - y0)
    s = (x1 - x0) / length
    c = (y1 - y0) / length
    w = INLINE * 0.5 * scale
    a = ORNAMENT * 0.5 * scale
    m = length / 2
    seed = leaf(0, m, 48 * scale, 2 * a)
    z = m - GAP * scale - a
    f = m - (89 if diagonal else (80 if abs(s) > 0.15 else 77)) * scale
    edge = 8 if diagonal else 14
    arch = path(
        (0, 0),
        (w * 0.94, f * 0.26, w, f * 0.62, w, f),
        (w * 0.71, f - edge * scale, w * 0.35, z + 6 * scale, 0, z),
        (-w * 0.35, z + 6 * scale, -w * 0.71, f - edge * scale, -w, f),
        (-w, f * 0.62, -w * 0.94, f * 0.26, 0, 0),
    )
    return union(arch, seed, reflect(arch, length)).transform(c, -s, s, c, x0, y0)


def cup(p, h):
    holes = []
    for contour in p.contours:
        first = prev = None
        for op, pts in contour.segments:
            if op == "moveTo":
                first = pts[0]
            if op in ("lineTo", "closePath"):
                end = pts[0] if pts else first
                l, r = sorted([end[0], prev[0]])
                y = end[1]
                if y == prev[1] and y in (0, h) and 120 < r - l < 365:
                    depth = min((r - l) * 0.044, 12)
                    m = (l + r) / 2
                    q = path(
                        (l, 0),
                        (l + (r - l) * 0.19, depth, m - 34, depth, m, depth),
                        (m + 34, depth, r - (r - l) * 0.19, depth, r, 0),
                        (r, -2),
                        (l, -2),
                    )
                    holes.append(reflect(q, h) if y else q)
            if pts:
                prev = pts[-1]
    return cut(p, *holes)


def boss(x, y, t):
    a = t * 0.68
    b = t * 0.88
    return path((x - a, y), (x, y + b), (x + a, y), (x, y - b))


TEXT = False


class Letter:
    def __init__(self, small):
        self.small = small
        self.h = SMALL if small else CAP
        self.w = 109 if small else STEM
        self.t = (64 if small else 82) if TEXT else (50 if small else THIN)
        self.f = 54 if small else FLARE
        self.d = 76 if small else SERIF
        self.o = 10 if small else 14
        self.x = self.f + self.w / 2
        self.lights = []

    def choose(self, large, small):
        return small if self.small else large

    def foot(self, x, w, top, half=False):
        l, r = x - w / 2, x + w / 2
        f, d = self.f, self.d
        p = path(
            (l - f, 0),
            (r + f, 0),
            (r + f, 10),
            (r + f * 0.25, d * 0.42, r, d * 0.64, r, d),
            (l, d),
            (l, d * 0.64, l - f * 0.25, d * 0.42, l - f, 10),
        )
        if half:
            p = cut(p, box(x, -1, r + f + 1, d + 1))
        return reflect(p, self.h) if top else p

    def stem(self, x, w=None, feet="bt", half=""):
        h = self.h
        w = w or self.w
        if not self.small and w == self.w:
            self.lights.append(window(x, 80, x, h - 80))
        return union(
            box(x - w / 2, 0, x + w / 2, h),
            *[self.foot(x, w, k == "t", half=k in half) for k in feet],
        )

    def I(self):
        return self.stem(self.x)

    def H(self):
        x = self.x
        y = self.h * 0.51
        r = x + self.choose(366, 282)
        a, b = x + self.w / 2, r - self.w / 2
        m = (a + b) / 2
        q = (b - a) / 2
        d = self.t * 0.43
        bridge = path(
            (a, y - 1.63 * d),
            (a + q * 0.26, y - d, m - q * 0.4, y - d, m, y - d * 0.76),
            (m + q * 0.4, y - d, b - q * 0.26, y - d, b, y - 1.63 * d),
            (b, y + 1.63 * d),
            (b - q * 0.26, y + d, m + q * 0.4, y + d, m, y + d * 0.76),
            (m - q * 0.4, y + d, a + q * 0.26, y + d, a, y + 1.63 * d),
        )
        return union(self.stem(x), self.stem(r), bridge, boss(m, y, self.t * 0.85))

    def E(self, mode="E"):
        x, h, t = self.x, self.h, self.t
        r = self.choose(459, 357) if mode == "L" else self.choose(518, 397)
        d = self.choose(146 if mode == "F" else 208, 151)
        arm = path(
            (x, 0),
            (r, 0),
            (r + 12, d),
            (r, d),
            (r - 40, d * 0.47, r - 88, t, r - 164, t),
            (x, t),
        )
        u = r - self.choose(76, 52)
        middle = path(
            (x, -t * 0.45),
            (u - 88, -t * 0.45),
            (u - 50, -t * 0.45, u - 26, -t, u - 10, -self.d),
            (u, -self.d),
            (u, self.d),
            (u - 10, self.d),
            (u - 26, t, u - 50, t * 0.45, u - 88, t * 0.45),
            (x, t * 0.45),
        )
        upper = reflect(arm, h).transform(0.95)
        center = union(
            boss((x + self.w / 2 + u - 40) / 2, h * 0.51, t * 0.83),
            middle.transform(1, 0, 0, 1, 0, h * 0.51),
        )
        if mode == "F":
            return union(self.stem(x), upper, center)
        if mode == "L":
            return union(self.stem(x), arm)
        return union(self.stem(x), arm, upper, center)

    def F(self):
        return self.E("F")

    def L(self):
        return self.E("L")

    def oval(self):
        r, h, t, o, w = self.choose(604, 467), self.h, self.t, self.o, self.w

        def oval_edge(l, b):
            m = r / 2
            v = h / 2
            a = m - l
            q = v - b
            side = r - l
            rise = q * (0.088 if l else 0.037)
            return path(
                (m, b),
                (m + a * 0.57, b + rise, side, v - q * 0.56, side, v),
                (side, v + q * 0.56, m + a * 0.57, h - b - rise, m, h - b),
                (m - a * 0.57, h - b - rise, l, v + q * 0.56, l, v),
                (l, v - q * 0.56, m - a * 0.57, b + rise, m, b),
            )

        return cut(oval_edge(0, -o), oval_edge(w - 5, t - o - 4)), r

    def rib(self, r, left=False):
        # Bow the lancet about the bowl's vertical tangent.
        x = r - 78
        light = path(
            (x - 73, 128),
            (x - 21, 178, x + 9, 242, x + 21, 299),
            (x + 12, 290, x + 6, 281, x - 4, 274),
            (x - 13, 280, x - 20, 291, x - 28, 299),
            (x - 39, 218, x - 55, 171, x - 73, 128),
        )
        seed = leaf(x, 380, 48, 116)
        q = union(light, reflect(light, self.h), seed)
        return q.transform(-1, 0, 0, 1, r, 0) if left else q

    def O(self):
        p, r = self.oval()
        if self.small:
            self.lights.append(leaf(54, self.h / 2, 29, 73))
        if not self.small:
            self.lights.extend([self.rib(r), self.rib(r, True)])
        return p

    def D(self):
        h, x, w, t = self.h, self.x, self.w, self.t
        r = self.choose(624, 482)
        n = x + w / 2
        m = n + self.choose(43, 25)

        def arc(a, b, c):
            if b:
                return path(
                    (a, b + 15),
                    (a + 38, b, a + 56, b, a + 72, b),
                    (c - 39, b, c, h * 0.25, c, h / 2),
                    (c, h * 0.75, c - 39, h - b, a + 72, h - b),
                    (a + 56, h - b, a + 38, h - b, a, h - b - 15),
                )
            return path(
                (a, b),
                (m, b),
                (m + (c - m) * 0.64, b, c, h * 0.17, c, h / 2),
                (c, h * 0.83, m + (c - m) * 0.64, h - b, m, h - b),
                (a, h - b),
            )

        if not self.small:
            u = r - 79
            self.lights.append(
                path(
                    (u - 63, 157),
                    (u - 11, 190, u + 21, 286, u + 21, h / 2),
                    (u + 21, 474, u - 11, 570, u - 63, h - 157),
                    (u - 39, 530, u - 21, 474, u - 21, h / 2),
                    (u - 21, 286, u - 39, 230, u - 63, 157),
                )
            )
        return cut(union(self.stem(x, half="bt"), arc(x, 0, r)), arc(n, t, r - w))

    def G(self):
        r, h, w, t, o = self.choose(604, 467), self.h, self.w, self.t, self.o
        m, v = r * 0.51, h / 2
        a = r - w - 5
        b = r - 5
        z = 0.47 * h
        if self.small:
            self.lights.append(leaf(54, v, 32, 86))
        else:
            self.lights.append(self.rib(r, True))
            self.lights.append(leaf(a + 79, 201, 54, 211))
        return path(
            (m, -o),
            (m + r * 0.19, -o, a + 15, 0, b, 0),
            (b, z - self.d),
            (b, z - 53, b + 16, z - 34, b + self.f * 0.65, z - 10),
            (b + self.f * 0.65, z),
            (a - self.f - 9, z),
            (a - self.f - 9, z - t * 1.27),
            (a - self.f + 4, z - t * 1.27),
            (a - 44, z - t, a - 25, z - t, a, z - t),
            (a, h * 0.135),
            (a - 22, t - o + 16, m + 46, t - o, m, t - o),
            (w + 32, t - o, w - 4, h * 0.26, w - 4, v),
            (w - 4, h * 0.75, w + 32, h - t + o, m, h - t + o),
            (r * 0.73, h - t + o, r - 95, h * 0.81, r - 52, h * 0.66),
            (r - 39, h * 0.66),
            (r - 44, h + 2),
            (r - 56, h + 2),
            (r - 110, h - 61, r - 120, h + o, m, h + o),
            (m * 0.43, h + o, 0, h * 0.79, 0, v),
            (0, h * 0.21, m * 0.43, -o, m, -o),
        )

    def A(self):
        h, w, t = self.h, self.w, self.t
        p = self.choose(293, 226)
        l = self.choose(99, 76)
        r = self.choose(490, 374)
        b = h * 0.262
        if not self.small:
            self.lights.append(window(r - 30, 91, p - 3, h - 146, 0.98, True))
        # Both edges of each leg follow the rake of its foot.
        rise = h + 9
        a = (p - 23 - l + t / 2) / rise
        d = (p + 24 - r - w / 2) / rise
        peak = (r - w / 2 - l - t / 2) / (a - d)
        outer = path(
            (p - 23, rise),
            (p + 24, rise),
            (r + w / 2 + d * self.d, self.d),
            *self.bracket(r, w, d, 0.64),
            (l + t / 2 + a * peak, peak),
            (l + t / 2 + a * self.d, self.d),
            *self.bracket(l, t, a, 0.44),
        )
        return union(
            outer,
            box(l + a * b, b, r + d * b, b + t),
            boss((l + r + (a + d) * b + (t - w) / 2) / 2, b + t / 2, t * 0.88),
        )

    def bracket(self, x, w, slope, wing=1):
        f, d = self.f * wing, self.d
        l, r = x - w / 2, x + w / 2
        return [
            (
                r + 0.64 * d * slope,
                0.64 * d,
                r + f * 0.25 + 0.42 * d * slope,
                0.42 * d,
                r + f + 10 * slope,
                10,
            ),
            (r + f, 0),
            (l - f, 0),
            (l - f + 10 * slope, 10),
            (
                l - f * 0.25 + 0.42 * d * slope,
                0.42 * d,
                l + 0.64 * d * slope,
                0.64 * d,
                l + d * slope,
                d,
            ),
        ]

    def shoulder(self, l):
        y = self.h - self.d
        a = l - self.t / 2
        return path(
            (a, y),
            (
                a,
                y + 0.36 * self.d,
                a - self.f * 0.25,
                self.h - 34,
                a - self.f,
                self.h - 10,
            ),
            (a - self.f, self.h),
            (l + self.t / 2, self.h),
            (l + self.t / 2, y),
        )

    def N(self):
        h, x, t = self.h, self.x, self.t
        l = x - 26
        r = x + self.choose(380, 290)
        u = self.choose(52, 37)
        slope = 0.54
        join = l + self.choose(112, 81)
        end = r - u
        if not self.small:
            self.lights.append(window(l + 69, h - 77, r - 23, 86, 0.96, True))
        return union(
            self.stem(l, t, "b"),
            self.stem(r, t, "t"),
            self.shoulder(l),
            path(
                (l - t / 2, h),
                (join, h),
                (r, h - (r - join) / slope),
                (r, 0),
                (r + t / 2, 0),
                (r + t / 2, -9),
                (end, -9),
                (l, (end - l) / slope - 9),
            ),
        )

    def M(self):
        h, x, w, t = self.h, self.x, self.w, self.t
        l = x - 36
        r = l + self.choose(537, 411)
        m = l + (r - l) * 0.53
        if not self.small:
            self.lights.append(leaf(l + 162, 401, 49, 441, 0.34))
        return union(
            self.stem(l, t, "b"),
            self.stem(r),
            self.shoulder(l),
            path(
                (l - t / 2, h),
                (l + self.choose(109, 82), h),
                (m + 23, h * 0.25),
                (r - w / 2, h),
                (r - 14, h),
                (m + 15, 0),
                (m - 22, 0),
                (l, h * 0.755),
            ),
        )

    def K(self):
        h, x, w, t = self.h, self.x, self.w, self.t
        r = self.choose(530, 392)
        k = x + w / 2
        b = h * 0.41
        left = r - t * 0.67
        right = r + t * 0.62
        # The slope continues through the bracket of the high arm.
        angle = (left - k + 35) / (h - b + 26)
        d = self.d
        f = self.f
        tip = reflect(
            path(
                (right - (h - b + 182) * angle, h - b + 182),
                (right - d * angle, d),
                (
                    right - 0.64 * d * angle,
                    0.64 * d,
                    right + f * 0.17,
                    30,
                    right + f,
                    12,
                ),
                (right + f, 0),
                (left - f * 0.88, 0),
                (left - f * 0.88, 12),
                (
                    left - f * 0.72,
                    32,
                    left - d * angle + 0.29 * d * angle,
                    d * 0.71,
                    left - d * angle,
                    d,
                ),
                (k - 35, h - b + 26),
            ),
            h,
        )
        j = k + self.choose(100, 74)
        if not self.small:
            self.lights.append(leaf(435, 207, 44, 316, 0.625))
        outside = r + w / 2 - 27
        inside = r - self.choose(108, 78)
        toe = r + w / 2 + self.choose(52, 38)
        start = k + self.choose(22, 15)
        outer_y = 102 * h / CAP
        inner_y = 94 * h / CAP
        outer_slope = (outside - j) / (b + 146 * h / CAP - outer_y)
        inner_slope = (inside - start) / (b + 35 * h / CAP - inner_y)
        return union(
            self.stem(x),
            tip,
            path(
                (start, b + 35 * h / CAP),
                (j, b + 146 * h / CAP),
                (outside, outer_y),
                (
                    outside + outer_slope * outer_y * 0.5,
                    outer_y * 0.5,
                    toe - 26 * h / CAP,
                    21 * h / CAP,
                    toe,
                    12,
                ),
                (toe, 0),
                (r + 18, 0),
                (
                    r - 43,
                    0,
                    inside + inner_slope * inner_y * 0.69,
                    inner_y * 0.31,
                    inside,
                    inner_y,
                ),
            ),
        )

    def R(self, mode="R"):
        h, x, w, t = self.h, self.x, self.w, self.t
        a = x + w / 2
        m = a + self.choose(55, 34)
        r = self.choose(580, 434)
        y = h * 0.437
        z = (h + y) * 0.5

        def bowl(l, b, s):
            if l == a:
                return path(
                    (a, b),
                    (s - 41, b, s, b + 48, s, z),
                    (s, h - t - 48, s - 41, h - t, a, h - t),
                )
            return path(
                (l, b),
                (m, b),
                (m + (s - m) * 0.63, b, s, z * 0.76, s, z),
                (
                    s,
                    z + (h - z) * 0.71,
                    m + (s - m) * 0.61,
                    h - (b - y),
                    m,
                    h - (b - y),
                ),
                (l, h - (b - y)),
            )

        leg = path(
            (a - 38, y + 30),
            (m + self.choose(93, 69), y + 23),
            (r - 74, y + 8, r - 58, 50, r + self.choose(64, 50), 14),
            (r + self.choose(64, 50), 0),
            (r - 12, 0),
            (
                r - self.choose(215, 160),
                0,
                r - self.choose(156, 124),
                y - 5,
                a - 38,
                y - 5,
            ),
        )
        if not self.small:
            self.lights.append(
                path(
                    (r - 112, z + 130),
                    (r - 64, z + 114, r - 51, z + 52, r - 51, z),
                    (r - 51, z - 52, r - 64, z - 114, r - 112, z - 130),
                    (r - 98, z - 100, r - 97, z - 49, r - 97, z),
                    (r - 97, z + 49, r - 98, z + 100, r - 112, z + 130),
                )
            )
            if mode == "P":
                return union(
                    self.stem(x, half="t"),
                    cut(bowl(x, y, r), bowl(a, y + t, r - w + 6)),
                )
            self.lights.append(
                path(
                    (356, 304),
                    (448, 267, 456, 145, 530, 60),
                    (428, 104, 421, 225, 356, 304),
                )
            )
        if mode == "P":
            return union(
                self.stem(x, half="t"), cut(bowl(x, y, r), bowl(a, y + t, r - w + 6))
            )
        return union(
            self.stem(x, half="t"), cut(bowl(x, y, r), bowl(a, y + t, r - w + 6)), leg
        )

    def S(self):
        def large():
            return path(
                (268, -14),
                (450, -14, 555, 91, 555, 223),
                (555, 465, 146, 481, 146, 625),
                (146, 688, 194, 718, 265, 718),
                (373, 718, 432, 632, 468, 532),
                (482, 532),
                (476, 764),
                (464, 764),
                (420, 698, 399, 774, 263, 774),
                (114, 774, 23, 689, 23, 567),
                (23, 339, 420, 320, 420, 156),
                (420, 88, 358, 44, 275, 44),
                (147, 44, 65, 150, 25, 266),
                (11, 266),
                (17, 0),
                (29, 0),
                (68, 59, 122, -14, 268, -14),
            )

        if self.small:
            self.lights.append(leaf(216, 279, 36, 84, 1.066))
            left, right = (127, 309) if TEXT else (114, 322)
            return path(
                (201, -10),
                (331, -10, 419, 62, 419, 165),
                (419, 346 if TEXT else 326, left, 348, left, 443),
                (left, 490, 155, 516, 206, 516),
                (277, 516, 326, 459, 353, 384),
                (366, 384),
                (361, 555),
                (348, 555),
                (321, 516, 301, 562, 201, 562),
                (94, 562, 20, 501, 20, 409),
                (20, 242 if TEXT else 262, right, 231, right, 114),
                (right, 66, 268, 38, 207, 38),
                (110, 38, 58, 119, 22, 194),
                (10, 194),
                (15, 0),
                (27, 0),
                (59, 43, 95, -10, 201, -10),
            )
        high = path(
            (94, 572),
            (132, 509, 189, 477, 228, 451),
            (219, 451, 205, 451, 191, 446),
            (195, 430, 201, 417, 205, 408),
            (151, 443, 103, 486, 94, 572),
        )
        self.lights.append(high)
        self.lights.append(high.transform(-1, 0, 0, -1, 571, 770))
        self.lights.append(leaf(285.5, 385, 47, 110, 1.056))
        return large()

    def P(self):
        return self.R("P")

    def B(self):
        h, x, w, t = self.h, self.x, self.w, self.t
        a = x + w / 2

        def bowl(lo, hi, end):
            m = (lo + hi) / 2

            def body(l, r, d):
                depth = (hi - lo - 2 * d) * 0.31
                return path(
                    (l, lo + d),
                    (a + 22, lo + d),
                    (r - 64, lo + d, r, m - depth, r, m),
                    (r, m + depth, r - 64, hi - d, a + 22, hi - d),
                    (l, hi - d),
                )

            if not self.small:
                self.lights.append(leaf(end - 72, m, 43, (hi - lo) * 0.55))
            return cut(body(x, end, 0), body(a, end - w + 11, t * 0.86))

        return union(
            self.stem(x, half="bt"),
            bowl(0, h * 0.55, self.choose(596, 452)),
            bowl(h * 0.48, h, self.choose(564, 427)),
        )

    def C(self):
        h, w, t, o = self.h, self.w, self.t, self.o
        r = self.choose(572, 439)
        m = r * 0.53
        v = h / 2
        if self.small:
            self.lights.append(leaf(54, v, 29, 76))
        else:
            self.lights.append(self.rib(r, True))
        return path(
            (m, -o),
            (r * 0.77, -o, r - 58, 48, r - 20, 0),
            (r - 8, 0),
            (r, h * 0.35),
            (r - 13, h * 0.35),
            (r - 66, h * 0.15, r - 111, t - o, m, t - o),
            (w + 32, t - o, w - 4, h * 0.26, w - 4, v),
            (w - 4, h * 0.75, w + 32, h - t + o, m, h - t + o),
            (r - 114, h - t + o, r - 62, h * 0.84, r - 24, h * 0.672),
            (r - 10, h * 0.672),
            (r - 19, h),
            (r - 31, h),
            (r - 75, h - 54, r - 135, h + o, m, h + o),
            (m * 0.43, h + o, 0, h * 0.79, 0, v),
            (0, h * 0.21, m * 0.43, -o, m, -o),
        )

    def J(self):
        h, w, t, o = self.h, self.w, self.t, self.o
        r = self.choose(423, 331)
        m = r * 0.44
        x = r - w / 2
        self.lights.append(
            leaf(x, h * 0.55, 29, 76) if self.small else window(x, 138, x, h - 77)
        )
        return union(
            self.foot(x, w, True),
            path(
                (r - w, h),
                (r, h),
                (r, h * 0.35),
                (r, h * 0.115, m + 149, -o, m, -o),
                (66, -o, 9, h * 0.09, 0, h * 0.21),
                (self.choose(77, 59), h * 0.30),
                (m - 84, h * 0.121, m - 46, t - o, m, t - o),
                (r - w - 10, t - o, r - w, h * 0.17, r - w, h * 0.34),
            ),
        )

    def Q(self):
        p = self.O()
        m = self.choose(302, 233.5)
        tail = path(
            (m - 90, h := self.h * 0.145),
            (m + 45, h + 37, m + 114, -55, 2 * m + 62, -54),
            (2 * m + 62, -67),
            (m + 226, -118, m + 159, -110, m + 104, -75),
            (m + 60, -47, m + 35, -14, m, -14),
            (m - 28, -11, m - 65, 7, m - 90, 25),
        )
        return union(p, tail)

    def T(self):
        h, w, t = self.h, self.w, self.t
        r = self.choose(570, 432)
        d = self.choose(142, 157)
        x = r / 2
        return union(
            self.stem(x, feet="b"),
            path(
                (16, h),
                (r - 16, h),
                (r, h - d),
                (r - 14, h - d),
                (r - 66, h - t - 35, r - 104, h - t, x + w / 2, h - t),
                (x - w / 2, h - t),
                (104, h - t, 66, h - t - 35, 14, h - d),
                (0, h - d),
            ),
        )

    def U(self):
        h, w, t, o, x = self.h, self.w, self.t, self.o, self.x
        a = x - w / 2
        b = x + w / 2
        r = self.choose(565, 432)
        m = (r + a) / 2
        self.lights.append(
            leaf(x, h * 0.55, 29, 76) if self.small else window(x, 141, x, h - 78)
        )
        return union(
            self.foot(x, w, True),
            self.foot(r, t, True),
            path(
                (a, h),
                (b, h),
                (b, h * 0.35),
                (b, h * 0.15, b + 45, t - o, m + 47, t - o),
                (r - 64, t - o, r - t / 2, h * 0.17, r - t / 2, h * 0.35),
                (r - t / 2, h),
                (r + t / 2, h),
                (r + t / 2, h * 0.35),
                (r + t / 2, h * 0.1, r - 70, -o, m, -o),
                (a + 87, -o, a, h * 0.105, a, h * 0.35),
            ),
        )

    def V(self):
        h, w, t = self.h, self.w, self.t
        l = self.choose(149, 112)
        r = self.choose(532, 405)
        m = (l + r) / 2 + 21
        a = (m - 22 - l + w / 2) / (h + 9)
        b = (m + 22 - r - t / 2) / (h + 9)
        y = (r - t / 2 - l - w / 2) / (a - b)
        self.lights.append(
            leaf(l + a * h * 0.5, h * 0.5, 29, 76, math.atan(a))
            if self.small
            else window(l + a * 75, h - 75, l + a * 596, h - 596)
        )
        return reflect(
            path(
                (m - 22, h + 9),
                (m + 22, h + 9),
                (r + t / 2 + b * self.d, self.d),
                *self.bracket(r, t, b, 0.54),
                (l + w / 2 + a * y, y),
                (l + w / 2 + a * self.d, self.d),
                *self.bracket(l, w, a, 0.4),
            ),
            h,
        )

    def W(self):
        h, t = self.h, self.t
        w = self.w * 0.875
        l = self.choose(140, 103)
        step = self.choose(298, 229)

        def arm(x, center):
            r = x + step
            a = (step * 0.54 - 19 + w / 2) / (h + 8)
            b = (step * 0.54 + 19 - step - t / 2) / (h + 8)
            y = (step - (t + w) / 2) / (a - b)
            if not self.small:
                self.lights.append(
                    leaf(x + a * 325, h - 325, 43, 456, math.atan(a))
                    if center
                    else window(x + a * 82, h - 82, x + a * 553, h - 553, 0.94)
                )
            elif not center:
                self.lights.append(leaf(x + a * h * 0.5, h * 0.5, 29, 76, math.atan(a)))
            return reflect(
                path(
                    (x + step * 0.54 - 19, h + 8),
                    (x + step * 0.54 + 19, h + 8),
                    (r + t / 2 + b * self.d, self.d),
                    *self.bracket(r, t, b, 0.52 if center else 0.85),
                    (x + w / 2 + a * y, y),
                    (x + w / 2 + a * self.d, self.d),
                    *self.bracket(x, w, a, 0.86 if center else 0.52),
                ),
                h,
            )

        return union(
            arm(l, False),
            arm(l + step, True),
            box(l + step - w / 2, h - 33, l + step + w / 2, h),
        )

    def X(self):
        h, t, w = self.h, self.t, self.w
        l = self.choose(143, 105)
        r = self.choose(525, 393)
        a = (r - l) / h
        self.f *= 0.56

        def diag(x, y, width):
            slope = (y - x) / h
            p = union(
                box(-width / 2, 0, width / 2, h),
                self.foot(0, width, True),
                self.foot(0, width, False),
            )
            return p.transform(1, 0, slope, 1, x, 0)

        self.lights.append(
            leaf((l + r) / 2, h / 2, 29, 76, math.atan(a))
            if self.small
            else window(l + a * 73, h - 73, r - a * 73, 73)
        )
        return union(diag(r, l, w * 1.05), diag(l - 13, r + 9, t * 1.18))

    def Y(self):
        h, w, t = self.h, self.w, self.t
        l = self.choose(185, 136)
        r = self.choose(506, 378)
        m = (l + r) / 2 + 16
        z = 0.37 * h
        if not self.small:
            self.lights.extend(
                [leaf(m, 217, 57, 305), leaf(l + 71, 570, 49, 287, 0.35)]
            )
        else:
            self.lights.append(leaf(m, 137, 29, 76))

        # Each fork flows directly into the stem.
        a = (m - l) / (h - z)
        b = (m - r) / (h - z)
        y = z + (w / 2 + t * 0.6) / (a - b)
        join = z - (w / 2 - t * 0.6) / b
        self.f *= 1.21
        foot = self.foot(m, w, False)
        self.f /= 1.21
        return union(
            foot,
            reflect(
                path(
                    (m - w / 2, h),
                    (m + w / 2, h),
                    (m + w / 2, h - join),
                    (r + t * 0.6 + b * self.d, self.d),
                    *self.bracket(r, t * 1.2, b, 0.4),
                    (l + w / 2 + a * (h - y), h - y),
                    (l + w / 2 + a * self.d, self.d),
                    *self.bracket(l, w, a, 0.4),
                    (m - w / 2, h - z),
                ),
                h,
            ),
        )

    def Z(self):
        h, _w, t = self.h, self.w, self.t
        r = self.choose(580, 435)
        a = self.choose(181, 132)
        b = r - a
        self.lights.append(
            leaf(r / 2, h / 2, 29, 76, -0.54)
            if self.small
            else window(140, 80, r - 140, h - 80)
        )
        d = self.d * 1.9
        return path(
            (0, 0),
            (r - 12, 0),
            (r, d),
            (r - 14, d),
            (r - 54, t + 15, r - 96, t, r - 171, t),
            (a, t),
            (r, h - 16),
            (r, h),
            (15, h),
            (0, h - d),
            (14, h - d),
            (54, h - t - 15, 96, h - t, 171, h - t),
            (b, h - t),
            (0, 16),
        )


def draw(c):
    design = Letter(c.islower())
    shape = getattr(design, c.upper())()
    if design.small and not design.lights:
        x, angle = {
            "a": (303, 0.317),
            "n": (244, 0.495),
            "m": (484, 0),
            "t": (216, 0),
        }.get(c, (design.x, 0))
        design.lights.append(
            leaf(x, 276, 34 if angle else 29, 82 if angle else 76, angle)
        )
    if c.upper() not in "DBRP":
        shape = cup(shape, design.h)
    if not TEXT:
        shape = cut(shape, *design.lights)
    return po.simplify(shape)


def extrema(curve):
    ts = set()
    for a, b, c, d in zip(*curve):
        ts.update(
            round(t, 7)
            for t in solveQuadratic(d - 3 * c + 3 * b - a, 2 * (c - 2 * b + a), b - a)
            if 0.0001 < t < 0.9999
        )
    return splitCubicAtT(*curve, *sorted(ts)) if ts else [curve]


def encode(p, advance):
    pen = T2CharStringPen(advance, None, roundTolerance=0)

    def snap(pt):
        return tuple(round(x * 64) / 64 for x in pt)

    last = (0, 0)
    for op, pts in p.segments:
        if op == "curveTo":
            for curve in extrema((last, *pts)):
                pen.curveTo(*map(snap, curve[1:]))
        else:
            getattr(pen, op)(*map(snap, pts))
        if pts:
            last = pts[-1]
    return pen.getCharString()


# Sidebearings in LETTERS order, shared across the two sizes.
SPACING = [
    (14, 14),
    (25, 35),
    (23, 30),
    (33, 18),
    (22, 22),
    (27, 27),
    (23, 17),
    (18, 22),
    (21, 19),
    (34, 34),
    (23, 18),
    (33, 32),
]


def ellipse(x, y, a, b):
    k = 0.55228475
    return path(
        (x + a, y),
        (x + a, y + k * b, x + k * a, y + b, x, y + b),
        (x - k * a, y + b, x - a, y + k * b, x - a, y),
        (x - a, y - k * b, x - k * a, y - b, x, y - b),
        (x + k * a, y - b, x + a, y - k * b, x + a, y),
    )


def number_outline(c):
    if c == "0":
        p = cut(ellipse(290, 380, 264, 394), ellipse(290, 380, 116, 335))
        return cut(p, leaf(102, 380, 47, 405), leaf(478, 380, 47, 405))
    if c == "1":
        return cut(
            cup(
                path(
                    (56, 602),
                    (296, 766),
                    (347, 766),
                    (347, 112),
                    (347, 58, 382, 34, 473, 13),
                    (473, 0),
                    (67, 0),
                    (67, 13),
                    (160, 34, 190, 58, 190, 112),
                    (190, 620),
                    (73, 563),
                ),
                760,
            ),
            window(268, 76, 268, 680),
        )
    if c == "2":
        p = path(
            (30, 0),
            (30, 56),
            (128, 206, 383, 371, 383, 566),
            (383, 672, 340, 711, 259, 711),
            (160, 711, 108, 632, 64, 500),
            (48, 500),
            (49, 701),
            (94, 721, 156, 774, 275, 774),
            (441, 774, 537, 696, 537, 564),
            (537, 374, 302, 269, 123, 123),
            (368, 123),
            (457, 123, 494, 146, 540, 241),
            (554, 241),
            (531, 0),
        )
        return cut(
            p,
            path(
                (410, 680),
                (505, 595, 487, 471, 348, 369),
                (430, 467, 449, 576, 410, 680),
            ),
            leaf(318, 62, 34, 296, math.pi / 2),
        )
    if c == "3":
        p = path(
            (56, 547),
            (57, 711),
            (133, 734, 192, 774, 289, 774),
            (435, 774, 518, 702, 518, 591),
            (518, 491, 455, 432, 355, 402),
            (486, 389, 551, 316, 551, 213),
            (551, 70, 429, -14, 265, -14),
            (175, -14, 90, 22, 38, 57),
            (34, 243),
            (49, 243),
            (98, 121, 162, 45, 254, 45),
            (346, 45, 392, 107, 392, 222),
            (392, 333, 336, 371, 193, 371),
            (193, 429),
            (314, 429, 368, 476, 368, 593),
            (368, 670, 333, 715, 264, 715),
            (177, 715, 111, 653, 72, 547),
        )
        return cut(p, leaf(440, 588, 41, 178, 0.015), leaf(468, 214, 44, 208, -0.015))
    if c == "5":
        p = path(
            (45, 232),
            (61, 232),
            (107, 110, 182, 45, 262, 45),
            (354, 45, 401, 117, 401, 247),
            (401, 363, 340, 421, 237, 421),
            (165, 421, 112, 392, 63, 367),
            (91, 760),
            (527, 760),
            (494, 636),
            (142, 636),
            (130, 468),
            (194, 492, 236, 500, 304, 500),
            (464, 500, 557, 407, 557, 258),
            (557, 88, 438, -14, 259, -14),
            (166, -14, 104, 18, 49, 45),
        )
        return cut(
            p, leaf(299, 697, 39, 288, math.pi / 2), leaf(475, 253, 49, 271, 0.014)
        )
    if c == "7":
        p = path(
            (34, 557),
            (47, 760),
            (564, 760),
            (564, 716),
            (405, 418, 341, 230, 322, 0),
            (149, 0),
            (191, 215, 298, 425, 457, 635),
            (217, 635),
            (125, 635, 97, 617, 49, 557),
        )
        return cut(
            p,
            leaf(294, 698, 38, 283, math.pi / 2),
            path(
                (231, 58), (260, 222, 337, 389, 406, 479), (345, 332, 284, 179, 231, 58)
            ),
        )
    if c == "8":
        outer = path(
            (288, -14),
            (459, -14, 558, 76, 558, 207),
            (558, 296, 490, 363, 402, 408),
            (485, 448, 524, 508, 524, 586),
            (524, 695, 439, 774, 292, 774),
            (145, 774, 51, 697, 51, 588),
            (51, 498, 105, 443, 181, 398),
            (91, 353, 25, 297, 25, 202),
            (25, 70, 124, -14, 288, -14),
        )
        upper = path(
            (346, 445),
            (255, 482, 185, 530, 185, 610),
            (185, 678, 222, 719, 289, 719),
            (357, 719, 399, 680, 399, 600),
            (399, 537, 379, 485, 346, 445),
        )
        lower = path(
            (234, 363),
            (349, 301, 417, 256, 417, 179),
            (417, 100, 369, 42, 292, 42),
            (215, 42, 165, 94, 165, 182),
            (165, 257, 192, 318, 234, 363),
        )
        return cut(
            outer,
            upper,
            lower,
            leaf(287, 401, 48, 216, 1.00),
            leaf(94, 195, 38, 168),
            leaf(463, 595, 36, 142),
        )
    if c == "9":
        return number_outline("6").transform(-1, 0, 0, -1, 583, 760)

    if c == "4":
        shape = path(
            (9, 186),
            (9, 246),
            (364, 760),
            (469, 760),
            (469, 248),
            (562, 248),
            (562, 186),
            (469, 186),
            (469, 94),
            (469, 50, 492, 31, 535, 12),
            (535, 0),
            (251, 0),
            (251, 12),
            (301, 33, 322, 53, 322, 94),
            (322, 186),
        )
        return cut(
            cup(shape, CAP),
            path((88, 248), (322, 248), (322, 599)),
            window(395, 75, 395, 675),
        )
    if c == "6":
        shape = path(
            (289, -14),
            (444, -14, 559, 94, 559, 243),
            (559, 388, 476, 483, 341, 483),
            (271, 483, 221, 458, 176, 420),
            (190, 586, 280, 691, 485, 733),
            (480, 774),
            (187, 754, 24, 601, 24, 329),
            (24, 105, 117, -14, 289, -14),
        )
        return cut(
            shape,
            ellipse(296, 237, 115, 194),
            leaf(102, 301, 42, 255, 0.025),
            leaf(480, 231, 40, 208),
        )
    raise KeyError(c)


BEARINGS = dict(zip(LETTERS, SPACING))
BEARINGS.update(
    {
        "B": (22, 33),
        "C": (33, 27),
        "F": (23, 23),
        "J": (18, 22),
        "L": (22, 17),
        "P": (22, 26),
        "Q": (34, 6),
        "T": (12, 12),
        "U": (19, 21),
        "V": (9, 9),
        "W": (11, 11),
        "X": (11, 11),
        "Y": (12, 12),
        "Z": (21, 21),
    }
)
for key, (l, r) in BEARINGS.items():
    BEARINGS[key] = max(24, l - 5), max(24, r - 5)
BEARINGS["O"] = (30, 30)
DIGITS = string.digits

PUNCT = ".,:;!?…·•'\"‘’“”‚„‹›«»′″-–—_()[]{}/\\|&@#%*+−×÷=<>±~^°¡¿"


def move(p, x, y=0):
    return p.transform(1, 0, 0, 1, x, y)


def ring(x, y, a, b, dx, dy=None):
    return cut(ellipse(x, y, a, b), ellipse(x, y, a - dx, b - (dy or dx)))


def rod(x, y, u, v, width):
    a = math.atan2(v - y, u - x)
    s, c = math.sin(a) * width / 2, math.cos(a) * width / 2
    return path((x - s, y + c), (u - s, v + c), (u + s, v - c), (x + s, y - c))


def star(x, y, r):
    return path(
        (x, y + r),
        (x + r * 0.18, y + r * 0.22, x + r * 0.22, y + r * 0.18, x + r, y),
        (x + r * 0.22, y - r * 0.18, x + r * 0.18, y - r * 0.22, x, y - r),
        (x - r * 0.18, y - r * 0.22, x - r * 0.22, y - r * 0.18, x - r, y),
        (x - r * 0.22, y + r * 0.18, x - r * 0.18, y + r * 0.22, x, y + r),
    )


def ampersand():
    # Two bowls exchange sides at the waist and lead into a long swash.
    p = path(
        (277, -14),
        (453, -14, 555, 109, 611, 308),
        (625, 365, 645, 386, 707, 398),
        (707, 413),
        (459, 413),
        (459, 398),
        (540, 379, 553, 362, 538, 304),
        (500, 147, 414, 55, 302, 55),
        (216, 55, 167, 123, 167, 220),
        (167, 399, 523, 403, 523, 616),
        (523, 709, 445, 774, 319, 774),
        (185, 774, 96, 698, 96, 590),
        (96, 451, 258, 325, 414, 145),
        (526, 16, 597, -14, 695, -14),
        (738, -14, 768, 1, 791, 19),
        (787, 32),
        (663, 32, 598, 148, 492, 260),
        (333, 428, 224, 512, 224, 617),
        (224, 682, 258, 720, 319, 720),
        (375, 720, 409, 684, 409, 619),
        (409, 452, 19, 429, 19, 199),
        (19, 70, 120, -14, 277, -14),
    )
    p = po.simplify(p)
    return cut(
        p,
        leaf(164, 590, 37, 160),
        leaf(93, 193, 42, 194, 0.04),
        path((209, 484), (326, 390, 439, 219, 582, 81), (423, 175, 327, 323, 209, 484)),
    )


def punctuation(c):
    dot = leaf(0, 60, 113, 146)
    comma = path(
        (-50, 50),
        (-50, 97, -28, 129, 14, 129),
        (50, 129, 78, 100, 78, 48),
        (78, -30, 34, -87, -44, -123),
        (-59, -98),
        (-2, -55, 8, -27, 9, 5),
        (-32, 9, -50, 22, -50, 50),
    )
    if c == "&":
        return ampersand()
    if c == ".":
        return dot
    if c == ",":
        return comma
    if c == "…":
        return union(dot, move(dot, 216), move(dot, 432))
    if c in ":;":
        return union(dot if c == ":" else comma, move(dot, 0, 330))
    if c in "·•":
        return move(dot, 0, 242) if c == "·" else leaf(0, 303, 179, 234)
    if c in "¡¿":
        return punctuation("!" if c == "¡" else "?").transform(-1, 0, 0, -1, 0, 610)
    if c == "!":
        p = path(
            (-76, 749),
            (0, 774),
            (76, 749),
            (61, 580, 53, 393, 24, 202),
            (-24, 202),
            (-53, 393, -61, 580, -76, 749),
        )
        return union(leaf(0, 60, 130, 148), cut(p, leaf(0, 556, 43, 298)))
    if c == "?":
        p = path(
            (15, 516),
            (23, 716),
            (88, 742, 154, 774, 250, 774),
            (400, 774, 488, 703, 488, 588),
            (488, 421, 254, 399, 250, 204),
            (196, 204),
            (175, 382, 331, 464, 331, 600),
            (331, 669, 301, 719, 226, 719),
            (135, 719, 81, 654, 30, 516),
        )
        return union(cut(p, leaf(405, 588, 44, 183)), leaf(223, 60, 133, 148))
    if c in "‘’“”‚„":
        q = move(comma, 0, 637)
        if c in "‘“":
            q = q.transform(-1, 0, 0, -1, 0, 1280)
        if c in "‚„":
            q = comma
        return union(q, move(q, 180)) if c in "“”„" else q
    if c in "'\"′″":
        p = path((-12, 507), (-55, 760), (58, 760), (13, 507))
        if c in "′″":
            p = p.transform(1, 0, 0.33, 1)
        return union(p, move(p, 161)) if c in '"″' else p
    if c in "‹›«»":
        p = path((220, 489), (115, 282), (220, 75), (184, 75), (0, 282), (184, 489))
        if c in "›»":
            p = p.transform(-1, 0, 0, 1)
        return union(p, move(p, 200)) if c in "«»" else p
    if c == "-":
        return box(0, 265, 277, 351)
    if c in "–—_−":
        w = {"–": 480, "—": 862, "_": 596, "−": 504}[c]
        y = -81 if c == "_" else 308
        return path((0, y - 36), (w - 10, y - 36), (w, y + 36), (10, y + 36))
    if c in ")]}":
        return punctuation("([{"[")]}".index(c)]).transform(-1, 0, 0, 1)
    if c == "(":
        return path(
            (284, 826),
            (86, 702, 6, 530, 6, 327),
            (6, 124, 86, -48, 284, -172),
            (309, -144),
            (162, 8, 128, 176, 128, 327),
            (128, 478, 162, 646, 309, 798),
        )
    if c == "[":
        return path(
            (0, -137),
            (267, -137),
            (267, -87),
            (101, -87),
            (101, 752),
            (267, 752),
            (267, 802),
            (0, 802),
        )
    if c == "{":
        p = path(
            (0, 327),
            (134, 333, 92, 507, 107, 621),
            (121, 761, 170, 798, 319, 808),
            (319, 766),
            (144, 718, 324, 441, 118, 327),
        )
        return union(p, reflect(p, 654))
    if c in "/\\":
        return rod(0, -48, 295 if c == "/" else -295, 800, 64)
    if c == "|":
        return box(0, -146, 64, 802)
    if c == "*":
        return union(
            *(
                rod(
                    0,
                    587,
                    173 * math.sin(i * math.pi / 3),
                    587 + 173 * math.cos(i * math.pi / 3),
                    56,
                )
                for i in range(6)
            )
        )
    if c == "#":
        return union(
            rod(40, 0, 164, 760, 61),
            rod(271, 0, 395, 760, 61),
            box(-40, 209, 457, 282),
            box(-10, 480, 501, 553),
        )
    if c == "%":
        return union(
            ring(157, 588, 144, 183, 79, 44),
            ring(535, 174, 144, 183, 79, 44),
            rod(80, -14, 612, 774, 52),
        )
    if c in "+±":
        return union(
            box(0, 276, 486, 344),
            box(208, 65, 278, 555),
            *([box(0, -46, 486, 19)] if c == "±" else []),
        )
    if c == "=":
        return union(box(0, 173, 475, 242), box(0, 378, 475, 447))
    if c == "×":
        return union(rod(40, 105, 450, 515, 69), rod(40, 515, 450, 105, 69))
    if c == "÷":
        return union(
            box(0, 276, 486, 344), leaf(243, 113, 103, 128), leaf(243, 506, 103, 128)
        )
    if c in "<>":
        return path(
            (464, 565), (0, 339), (0, 282), (464, 56), (464, 131), (99, 311), (464, 490)
        ).transform(1 if c == "<" else -1, 0, 0, 1)
    if c == "^":
        return path(
            (0, 427),
            (188, 760),
            (250, 760),
            (433, 427),
            (348, 427),
            (212, 665),
            (72, 427),
        )
    if c == "°":
        return ring(144, 629, 144, 144, 64, 46)
    if c == "~":
        return wave(1, 310)
    if c == "@":
        p = path(
            (622, 545),
            (553, 226),
            (530, 111, 733, 175, 733, 405),
            (733, 604, 599, 718, 409, 718),
            (199, 718, 62, 547, 62, 323),
            (62, 48, 312, -111, 626, 37),
            (649, -9),
            (345, -188, 0, -34, 0, 322),
            (0, 575, 156, 774, 416, 774),
            (644, 774, 795, 625, 795, 403),
            (795, 123, 498, 37, 460, 186),
            (434, 169),
            (409, 158),
            (488, 545),
        )
        return union(
            p, ring(348, 341, 161, 217, 90, 48).transform(1, 0, 0.17, 1, -52, 0)
        )
    raise KeyError(c)


def wave(scale, y):
    return path(
        (0, 0),
        (124, 259, 317, -52, 464, 119),
        (477, 93),
        (332, -164, 165, 134, 13, -25),
    ).transform(scale, 0, 0, scale, 0, y)


import unicodedata as ud

LATIN = "".join(map(chr, range(192, 384))) + "ȘșȚțẞ"
MARKS = "".join(sorted({m for c in LATIN for m in ud.normalize("NFD", c)[1:]}))
BOTTOM = "̧̨̦"


def mark(c):
    acute = path((-94, 0), (-27, 0), (105, 109), (4, 123))
    hat = path((-157, 0), (-43, 126), (43, 126), (157, 0), (88, 0), (0, 65), (-88, 0))
    if c == "́":
        return acute
    if c == "̀":
        return acute.transform(-1, 0, 0, 1)
    if c == "̂":
        return hat
    if c == "̌":
        return reflect(hat, 126)
    if c == "̈":
        return union(leaf(-81, 56, 85, 111), leaf(81, 56, 85, 111))
    if c == "̇":
        return leaf(0, 56, 90, 111)
    if c == "̋":
        a = acute.transform(0.72, 0, 0, 1)
        return union(move(a, -76), move(a, 76))
    if c == "̃":
        return move(wave(0.646, 31), -154)
    if c == "̊":
        return ring(0, 76, 87, 80, 47, 39)
    if c == "̄":
        return box(-132, 32, 132, 87)
    if c == "̆":
        return path(
            (-151, 118),
            (-111, 118),
            (-65, 38, 65, 38, 111, 118),
            (151, 118),
            (131, -45, -131, -45, -151, 118),
        )
    if c == "̧":
        return path(
            (-33, 24),
            (22, 24),
            (-7, -44),
            (103, -45, 101, -180, -26, -180),
            (-62, -180, -84, -173, -110, -157),
            (-98, -126),
            (-20, -154, 32, -87, -69, -76),
        )
    if c == "̨":
        return path(
            (-2, 23),
            (47, 14),
            (-62, -105, 18, -147, 91, -110),
            (102, -142),
            (-29, -245, -165, -107, -2, 23),
        )
    if c == "̦":
        return move(punctuation(",").transform(0.72, 0, 0, 0.72), 0, -143)
    raise KeyError(c)


def anchor(c, p, accent):
    l, b, r, t = p.bounds
    center = (l + r) / 2
    if c.upper() == "L":
        center = l + (105 if c.islower() else 151)
    if c.upper() == "J":
        center = r - (105 if c.islower() else 151)
    if c.upper() == "R":
        center -= 43
    if accent == "̨":
        if c.upper() in "AE":
            center = r - (80 if c.islower() else 106)
        else:
            center += (r - l) * 0.135
    if accent == "̧" and c.upper() in "GKLNR":
        return round(center), round(b) - 62
    if accent in BOTTOM:
        return round(center), round(min(b, 0))
    return round(center), round(max(t, SMALL if c.islower() else CAP) + 51)


def accents_feature(chars, alike):
    ms = {"TOP": "".join(m for m in MARKS if m not in BOTTOM), "LOW": "̧̦", "HOOK": "̨"}
    result = ""
    for label, marks in ms.items():
        for m in marks:
            result += f"markClass {gname(m)} <anchor 0 0> @MC{label};\n"
    result += "feature mark {\n"
    for c in chars:
        if c not in string.ascii_letters + "ÆæŒœØø":
            continue
        p, l, _r = glyph(c)
        same = [n for n, ends in alike.items() if ends and n.rsplit(".", 1)[0] == c]
        result += f"pos base [{' '.join([gname(c), *same])}] "
        for label, marks in ms.items():
            x, y = anchor(c, p, marks[0])
            result += f"<anchor {round(x + l - p.bounds[0])} {y}> mark @MC{label} "
        result += ";\n"
    return result + "} mark;\n"


def special(c):
    small = c.islower()
    height = SMALL if small else CAP
    cap = c.upper()

    def base(letter):
        return draw(letter.lower() if small else letter)

    if c in "ıſĸ":
        return draw({"ı": "i", "ſ": "s", "ĸ": "k"}[c])
    if cap in ("Ð", "Đ", "Ħ", "Ł", "Ŧ"):
        p = base({"Ð": "D", "Đ": "D", "Ħ": "H", "Ł": "L", "Ŧ": "T"}[cap])
        a = p.bounds[0]
        x = (p.bounds[2] + a) / 2 if cap == "Ŧ" else (109 if small else 151)
        y = height * (0.74 if cap == "Ħ" else 0.43)
        d = height * 0.23
        slope = height * 0.098 if cap == "Ł" else 0
        return union(p, rod(x - d, y - slope, x + d, y + slope, 46 if small else 54))
    if cap == "Ø":
        p = base("O")
        w = p.bounds[2]
        # Diagonal crossing is confined to the counter.
        return union(p, rod(w * 0.21, -36, w * 0.79, height + 36, 43 if small else 53))
    if cap == "Þ":
        stem = base("I")
        d = Letter(small)
        a = d.x + d.w / 2
        m = height / 2
        radius = height * 0.298
        end = 445 if small else 610

        def bowl(x, r, y):
            return path(
                (x, m - y),
                (a + height * 0.105, m - y),
                (r - y * 0.32, m - y, r, m - y * 0.58, r, m),
                (r, m + y * 0.58, r - y * 0.32, m + y, a + height * 0.105, m + y),
                (x, m + y),
            )

        p = cut(
            union(stem, bowl(a - 28, end, radius)), bowl(a, end - d.w + 6, radius - d.t)
        )
        if small or TEXT:
            return p
        return cut(
            p,
            path(
                (482, 239),
                (544, 255, 559, 322, 559, 380),
                (559, 438, 544, 505, 482, 521),
                (504, 481, 514, 435, 514, 380),
                (514, 325, 504, 279, 482, 239),
            ),
        )
    if cap == "Ŀ":
        return union(base("L"), leaf(height * 0.49, height * 0.53, 89, 112))
    if cap == "Ĳ":
        return union(base("I"), move(base("J"), base("I").bounds[2] + 27))
    if c == "ŉ":
        return union(base("N"), move(punctuation("’"), -118))
    if cap == "Ŋ":
        p = base("N")
        x = p.bounds[2] - (54 if small else 72)
        return union(
            p,
            path(
                (x, 66),
                (x, -161, x - 86, -204, x - 210, -167),
                (x - 214, -91),
                (x - 122, -141, x - 52, -120, x - 52, 40),
            ),
        )
    if cap == "Œ":
        p = base("O")
        x = p.bounds[2] - (100 if small else 137)
        return union(
            cut(p, box(x, -20, x + 180, height + 20)),
            move(base("E"), x - (85 if small else 112)),
        )
    if cap == "Æ":
        p = base("A")
        # A single upright carries both the sloping left and the three arms.
        x = height * 0.56
        q = move(base("E"), x - (109 if small else 151))
        l = 100 if not small else 76
        a = (x - l) / height
        t = 50 if small else 60
        return union(
            q,
            path((l - t / 2, 0), (x - 43, height), (x + 26, height), (l + t / 2, 0)),
            box(l + a * height * 0.32, height * 0.32, x - 32, height * 0.32 + t),
            Letter(small).foot(l, t, False).transform(1, 0, a, 1),
        )
    if c in "ßẞ":
        d = Letter(small)
        h = d.h
        left = d.x + d.w / 2
        x = d.x
        p = path(
            (d.f, 0),
            (d.f, h * 0.68),
            (d.f, h * 0.93, x + 54, h + 9, h * 0.41, h + 9),
            (h * 0.60, h + 9, h * 0.713, h * 0.91, h * 0.713, h * 0.79),
            (h * 0.713, h * 0.70, h * 0.576, h * 0.618, h * 0.512, h * 0.555),
            (h * 0.93, h * 0.39, h * 0.96, -12, h * 0.478, -12),
            (h * 0.374, -12),
            (h * 0.374, h * 0.138),
            (h * 0.61, -3, h * 0.84, h * 0.297, h * 0.396, h * 0.505),
            (h * 0.544, h * 0.805),
            (h * 0.515, h * 0.968, left, h * 0.96, left, h * 0.72),
            (left, 0),
        )
        if TEXT:
            return union(p, d.foot(x, d.w, False, half=True))
        return cut(
            union(p, d.foot(x, d.w, False, half=True)),
            leaf(x, h / 2, 29, 76) if small else window(x, 81, x, h - 151),
        )
    raise KeyError(c)


EXTRA = "".join(map(chr, range(160, 192))) + "`$€™№†‡←↑→↓ −‐‑‒‛‟‧"
ORNAMENTS = "".join(map(chr, range(0xE000, 0xE006)))
SPACES = {" ": 240, " ": 240, " ": 143}


def plain(p, limit=20000):
    out = po.Path()
    for q in p.contours:
        if not q.clockwise or abs(q.area) > limit:
            out.addPath(q)
    return out


def number(c):
    p = number_outline(c)
    return plain(p, 24500) if TEXT else p


def emblem(i):
    if i == 0:
        band = path((87, 163), (611, 163), (584, 104), (114, 104))
        brow = path(
            (86, 197),
            (0, 533),
            (178, 301, 242, 347, 349, 696),
            (456, 347, 520, 301, 698, 533),
            (612, 197),
        )
        return union(
            band,
            cut(
                brow,
                leaf(349, 387, 80, 279),
                leaf(168, 285, 48, 144, 0.54),
                leaf(530, 285, 48, 144, -0.54),
            ),
        )
    if i == 2:
        return union(box(0, 315, 503, 347), boss(251, 331, 58))
    if i in (1, 3):
        p = union(
            box(207, 315, 609, 347),
            cut(
                leaf(176, 331, 146, 350, math.pi / 2),
                leaf(167, 331, 57, 206, math.pi / 2),
            ),
            leaf(285, 407, 46, 162, -1.14),
            leaf(285, 255, 46, 162, 1.14),
        )
        return p if i == 1 else p.transform(-1, 0, 0, 1)
    if i == 4:
        return cut(leaf(0, 342, 245, 452), leaf(0, 342, 99, 278))
    return union(
        star(0, 354, 246),
        star(0, 354, 143).transform(0.71, 0.71, -0.71, 0.71, 251, 103),
    )


def symbol(c):
    if c in ORNAMENTS:
        return emblem(ORNAMENTS.index(c))
    if c in "‐‑­":
        return punctuation("-")
    if c in "‒":
        return punctuation("−")
    if c in "‛‟‧":
        return punctuation({"‛": "‘", "‟": "“", "‧": "·"}[c])
    if c in "←↑→↓":
        a = "→↑←↓".index(c) * math.pi / 2
        p = path(
            (-362, -38),
            (92, -38),
            (92, -137),
            (350, 0),
            (92, 137),
            (92, 38),
            (-362, 38),
        )
        return p.transform(math.cos(a), math.sin(a), -math.sin(a), math.cos(a), 0, 357)
    if c == "`":
        return move(mark("̀"), 0, 624)
    if c in "¨¯´¸":
        return mark(dict(zip("¨¯´¸", "̧̈̄́"))[c]).transform(
            1, 0, 0, 1, 0, 0 if c == "¸" else 624
        )
    if c in "ªº¹²³":
        p = (
            plain(draw("a" if c == "ª" else "o"), 4000)
            if c in "ªº"
            else number(str("¹²³".index(c) + 1))
        )
        k = 0.625 if c in "ªº" else 0.5
        return p.transform(k, 0, 0, k, 0, 760 - k * p.bounds[3])
    if c in "¼½¾":
        a, b = {"¼": "14", "½": "12", "¾": "34"}[c]
        return union(
            number(a).transform(0.47, 0, 0, 0.47, 0, 397),
            rod(126, -12, 605, 772, 46),
            number(b).transform(0.47, 0, 0, 0.47, 469, 0),
        )
    if c in "€¢":
        p = draw("C")
        if c == "¢":
            return union(p, rod(319, -80, 319, 835, 48)).transform(
                0.81, 0, 0, 0.81, 0, 39
            )
        p = union(plain(p), box(-52, 414, 406, 465), box(-52, 295, 386, 346))
        if TEXT:
            return p
        upper = path(
            (80, 489), (73, 544, 104, 606, 151, 640), (126, 589, 125, 535, 80, 489)
        )
        return cut(p, upper, reflect(upper, CAP), leaf(77, 380, 41, 43))
    if c == "$":
        d = Letter(False)
        p = union(d.S(), box(260, -91, 306, 845))
        return p if TEXT else cut(p, *d.lights)
    if c == "£":
        p = path(
            (20, 0),
            (20, 50),
            (208, 119, 51, 332, 51, 553),
            (51, 694, 158, 774, 310, 774),
            (418, 774, 485, 741, 533, 709),
            (526, 520),
            (510, 520),
            (464, 655, 395, 715, 327, 715),
            (242, 715, 201, 656, 201, 562),
            (201, 380, 315, 193, 132, 108),
            (397, 108),
            (468, 108, 503, 139, 544, 220),
            (557, 220),
            (535, 0),
        )
        p = union(p, box(-9, 305, 410, 367))
        return (
            p
            if TEXT
            else cut(
                p, leaf(128, 542, 45, 243, 0.048), leaf(344, 55, 32, 246, math.pi / 2)
            )
        )
    if c == "¥":
        d = Letter(False)
        p = union(d.Y(), box(153, 195, 562, 244), box(153, 307, 562, 356))
        return p if TEXT else cut(p, d.lights[1], leaf(361, 147, 38, 137))
    if c == "¤":
        return union(
            ring(288, 360, 234, 234, 74),
            *(
                rod(288 + i * 140, 360 + j * 140, 288 + i * 239, 360 + j * 239, 66)
                for i in (-1, 1)
                for j in (-1, 1)
            ),
        )
    if c == "¦":
        return union(box(0, -108, 66, 256), box(0, 400, 66, 799))
    if c == "¬":
        return union(box(0, 326, 510, 391), box(447, 110, 510, 337))
    if c == "µ":
        return union(draw("u"), box(54, -176, 141, 262))
    if c in "®©":
        p = draw("C" if c == "©" else "R")
        return union(
            ring(404, 380, 400, 400, 56),
            p.transform(0.57, 0, 0, 0.57, 404 - 0.285 * p.bounds[2], 167),
        )
    if c == "™":
        return union(
            draw("T").transform(0.43, 0, 0, 0.43, 0, 434),
            draw("M").transform(0.43, 0, 0, 0.43, 272, 434),
        )
    if c == "№":
        return union(
            draw("N"), ring(789, 610, 132, 156, 66, 41), box(663, 377, 915, 423)
        )
    if c in "†‡":
        p = path((-24, -123), (-52, 743), (0, 777), (52, 743), (24, -123))
        bar = path((-211, 444), (0, 474), (211, 444), (211, 562), (0, 532), (-211, 562))
        return union(p, bar, *([move(bar, 0, -349)] if c == "‡" else []))
    if c == "¶":
        return union(
            ellipse(209, 554, 188, 206),
            box(209, -108, 400, 760),
            box(452, -108, 515, 760),
            box(209, 690, 568, 760),
        )
    if c == "§":
        p = path(
            (405, 573),
            (389, 573),
            (338, 690, 244, 733, 171, 672),
            (87, 603, 436, 484, 436, 329),
            (436, 239, 376, 192, 299, 147),
            (254, 183),
            (440, 277, 343, 334, 160, 468),
            (18, 572, 24, 749, 230, 749),
            (308, 749, 379, 726, 405, 698),
        )
        return union(p, p.transform(-1, 0, 0, -1, 461, 650))
    raise KeyError(c)


def glyph(c):
    if c in SPACES:
        return po.Path(), 0, SPACES[c]
    if c in (EXTRA + ORNAMENTS) and c not in PUNCT:
        margin = 0 if c in ORNAMENTS[1:4] else 38
        return po.simplify(symbol(c)), margin, margin

    if c in MARKS:
        return mark(c), 0, 0
    if c in LATIN and c not in PUNCT:
        parts = ud.normalize("NFD", c)
        if len(parts) == 2:
            base, m = parts
            p, l, r = glyph(base)
            q = (
                move(mark("̦"), round((p.bounds[0] + p.bounds[2]) / 2), 0)
                if m == "̧" and base.upper() in "GKLNR"
                else move(mark(m), *anchor(base, p, m))
            )
            left, _b, right, _t = p.bounds
            shape = union(p, q)
            return shape, l + shape.bounds[0] - left, r + right - shape.bounds[2]
        return special(c), 24, 24

    if c in string.ascii_letters:
        return draw(c), *BEARINGS[c.upper()]
    if c in DIGITS:
        p = number(c)
        # Fitted lining figures. The alternate set uses the same outlines.
        side = [
            (38, 38),
            (32, 34),
            (35, 34),
            (38, 38),
            (32, 32),
            (40, 38),
            (37, 36),
            (31, 34),
            (38, 38),
            (36, 37),
        ]
        return p, *side[int(c)]
    if c in PUNCT:
        p = punctuation(c)
        return (plain(p, 16000) if TEXT and c in "&!?¡¿" else p), 48, 48
    raise KeyError(c)


def gname(c):
    return agl.UV2AGL.get(ord(c), f"uni{ord(c):04X}")


STANDARD = ["FF", "ff"]
OPTIONAL = [
    "TT",
    "tt",
    "TH",
    "HE",
    "LL",
    "LA",
    "OO",
    "ST",
    "CT",
    "Th",
    "St",
    "La",
]
CATCH = ["THE", "OF", "AND", "OF THE", "FROM"]
PRIVATE = "".join(chr(0xE010 + i) for i in range(len(CATCH)))


def lname(seq):
    return "join" + seq.replace(" ", "_")


def settled(p):
    return move(p, -p.bounds[0])


def catchword(s):
    def row(word, k):
        parts = []
        x = 0
        for c in word:
            p = settled(plain(draw(c), 15500)).transform(k, 0, 0, k)
            parts.append(move(p, x))
            x += p.bounds[2] + k * 44
        return union(*parts)

    if s == "OF THE":
        a, b = row("OF", 0.38), row("THE", 0.38)
        width = b.bounds[2]
        return union(
            b, move(a, (width - a.bounds[2]) / 2, 454), box(0, 356, width, 386)
        )
    p = row(s, 0.47)
    w = p.bounds[2]
    return union(
        move(p, 0, 208),
        box(0, 118, w, 144),
        box(0, 630, w, 656),
        boss(w / 2, 131, 49),
        boss(w / 2, 643, 49),
    )


def ligature(seq):
    a, b = seq
    first = settled(draw(a))
    second = settled(draw(b))
    u = first.bounds[2]
    s = a.islower()
    h = SMALL if s else CAP
    t = Letter(s).t
    pair = seq.upper()
    if pair in ("TT", "TH", "TE", "FF") and a.isupper() == b.isupper():
        # A shared head replaces the two inward serifs.
        j = (270.5 if s else 364) if a.upper() == "T" else u - (123 if s else 163)
        delta = u - (59 if s else 77)
        first = cut(first, box(j, h - 197, u + 5, h + 5))
        if a.upper() == "F":
            first = union(first, box(j - 6, h - t, j + 8, h))
            delta = u - (10 if s else 14)
        k = (161.5 if s else 206) if b.upper() == "T" else Letter(s).f
        second = cut(second, box(-2, h - 197, k, h + 5))
        if b.upper() in "HE":
            second = union(second, box(k, h - 16, round(2 * Letter(s).x), h))
        if pair in ("TH", "TE"):
            delta += 48
        end = delta + k
        return union(first, move(second, delta), box(j - 3, h - t, end + 7, h))
    if seq == "HE":
        # Keep the first stem's inlay, replacing only the outer serifs.
        return union(
            cut(first, box(u - 72, 0, u + 1, h)),
            move(cut(second, box(-2, 0, 208, h)), u - 302),
            box(u - 302, 0, u - 84, 16),
            box(u - 302, h - 16, u - 84, h),
        )
    if pair == "LA":
        # The outer foot becomes a taper at the base of the ascending stroke.
        delta = u - 64
        x = Letter(s).w + Letter(s).f - 10
        leg = delta + (48 if b.islower() else 65)
        k = h / CAP
        first = cut(first, box(x + 10, -1, u + 1, h * 0.36))
        bridge = path(
            (x, 0),
            (leg, 0),
            (leg + 6, 0.65 * t),
            (leg - 36 * k, 0.61 * t, x + 107 * k, t, x + 62 * k, t),
            (x, t),
        )
        return union(first, bridge, move(second, delta))
    if pair == "LL":
        # Continuous baseline.
        delta = u - 72
        first = cut(first, box(u - 163, 0, u + 1, 267))
        return union(first, move(second, delta), box(u - 164, 0, delta + 151, t))
    if seq == "OO":
        x = 604
        left = Letter(False)
        body = left.oval()[0]
        p = union(body, move(body, 451))
        if TEXT:
            return union(body, move(body, 435))
        return cut(
            p,
            left.rib(x, True),
            move(left.rib(x), 451),
            window(527, 192, 527, 568, 0.84),
        )
    if seq in ("ST", "CT"):
        # The extended left wing of T meets the first letter's terminal.
        delta = u - 57
        q = cut(second, box(-1, h - 240, 206, h + 5))
        return union(
            first, move(q, delta), box(455 if a == "S" else 542, h - t, delta + 209, h)
        )
    if seq in ("Th", "St"):
        if a == "T":
            first = cut(first, box(364, h - 190, u + 10, h + 10))
            delta = u - 78
            end = delta + Letter(True).x
            first = union(
                first,
                path(
                    (361, h),
                    (end, h),
                    (end, 534),
                    (end - 53, 534),
                    (end - 61, h - t - 37, end - 97, h - t, 361, h - t),
                ),
            )
            return union(first, move(second, delta))
        q = cut(second, box(-1, SMALL - 182, 161.5, SMALL + 5))
        return union(
            first, move(q, u - 39), box(458, SMALL - Letter(True).t, u + 125, SMALL)
        )
    raise ValueError(seq)


def substitutions(metrics, more=()):
    fea = (
        "@Word = ["
        + " ".join(gname(c) for c in string.ascii_letters + LATIN if c.isalpha())
        + "];\n"
    )
    for feature, seqs in (("dlig", CATCH + [s for s in OPTIONAL if s != "HE"] + [*more]), ("liga", STANDARD)):
        fea += "feature " + feature + " {\n"
        for s in sorted(seqs, key=len, reverse=True):
            if s in CATCH:
                low = s.lower()
                for form in dict.fromkeys((s, low, s[0] + low[1:])):
                    context = " ".join(gname(c) + "'" for c in form)
                    fea += f"ignore sub @Word {context}, {context} @Word; sub {context} by {lname(s)};\n"
            else:
                fea += "sub " + " ".join(map(gname, s)) + " by " + lname(s) + ";\n"
        fea += "} " + feature + ";\n"
    for tag in ("tnum", "pnum"):
        fea += f"feature {tag} {{\n"
        for c in DIGITS:
            n = gname(c)
            a, b = (n, n + ".tab") if tag == "tnum" else (n + ".tab", n)
            fea += f"sub {a} by {b};\n"
        fea += f"}} {tag};\n"
    fea += "table GDEF {\n"
    for s in CATCH + OPTIONAL + STANDARD + [*more]:
        values = " ".join(
            str(round(metrics[lname(s)][0] * i / len(s))) for i in range(1, len(s))
        )
        fea += f"LigatureCaretByPos {lname(s)} {values};\n"
    return fea + "} GDEF;\n"


def build(style="Display"):
    global TEXT
    TEXT = style == "Text"
    DIST.mkdir(exist_ok=True)
    ps = NAME + "-" + style
    fb = FontBuilder(1000, isTTF=False)
    chars = "".join(
        dict.fromkeys(
            " "
            + string.ascii_letters
            + DIGITS
            + PUNCT
            + LATIN
            + MARKS
            + EXTRA
            + ORNAMENTS
        )
    )
    seqs = STANDARD + OPTIONAL + CATCH
    names = [".notdef", *map(gname, chars), *map(lname, seqs)]
    names.extend(gname(c) + ".tab" for c in DIGITS)
    import special

    # these follow the first glyphs, which keep their places
    added = special.drawings(TEXT)
    fb.setupGlyphOrder([*names, *added])
    fb.setupCharacterMap(
        {
            **{ord(c): gname(c) for c in chars},
            **{ord(c): lname(s) for c, s in zip(PRIVATE, CATCH)},
            **{v[3]: n for n, v in added.items() if v[3]},
        }
    )
    metrics = {}
    outlines = {}
    for c, name in zip(list("\0" + chars) + seqs + list(DIGITS), names):
        if name == ".notdef":
            p = cut(box(40, 0, 460, CAP), box(85, 45, 415, CAP - 45))
            l = r = 40
        elif name == "space":
            p = po.Path()
            l, r = 0, 240
        elif c in CATCH:
            p, l, r = catchword(c), 45, 45
        elif c in seqs:
            p, l, r = ligature(c), BEARINGS[c[0].upper()][0], BEARINGS[c[-1].upper()][1]
            if c == "OO":
                l += 12
                r += 11
        else:
            p, l, r = glyph(c)
        p = po.simplify(p)
        x, _, end, _ = p.bounds
        adv = round(end - x + l + r)
        if name.endswith(".tab"):
            adv = 618
            l = (adv - end + x) / 2
        if c in MARKS:
            l = x
            adv = 0
        l = round(l)
        metrics[name] = adv, l
        outlines[name] = encode(p.transform(1, 0, 0, 1, l - x, 0), adv)
    for name, (p, l, r, *_) in added.items():
        x, _, end, _ = p.bounds
        wide = l is None  # figures of one width
        adv = 618 if wide else round(end - x + l + r)
        l = round((adv - end + x) / 2 if wide else l)
        metrics[name] = adv, l
        outlines[name] = encode(po.simplify(p).transform(1, 0, 0, 1, l - x, 0), adv)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=1010, descent=-240)
    fb.setupNameTable(
        {
            0: "Copyright 2026 The Keldal Project Authors (https://github.com/kellydornhaus/kelfont)",
            1: NAME,
            2: style,
            3: "1.000;KELD;" + ps,
            4: NAME + " " + style,
            5: "Version 1.000",
            6: ps,
            8: "Kelly Dornhaus Games LLC",
            9: "Kelly Dornhaus",
            13: "This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org",
            14: "https://openfontlicense.org",
            16: NAME,
            17: style,
        }
    )
    fb.setupOS2(
        sTypoAscender=1010,
        sTypoDescender=-240,
        usWinAscent=1040,
        usWinDescent=250,
        sCapHeight=CAP,
        sxHeight=SMALL,
        usWeightClass=600,
        achVendID="KELD",
        fsType=0,
    )
    fb.setupPost()
    fb.setupCFF(
        ps,
        {
            "FullName": NAME + " " + style,
            "FamilyName": NAME,
            "Weight": "SemiBold",
            "version": "1.000",
        },
        outlines,
        {},
    )
    orn = (
        "feature ornm { "
        + " ".join(
            f"sub {gname(a)} by {gname(b)};" for a, b in zip("123456", ORNAMENTS)
        )
        + " } ornm;\n"
    )
    import spacing

    alike = {n: v[4] for n, v in added.items()}
    kern = spacing.feature(fb.font, TEXT, alike)
    code = [
        special.layout(added, chars),
        orn,
        substitutions(metrics, special.MORE),
        special.late_layout(added),
        accents_feature(chars, alike),
        kern,
    ]
    addOpenTypeFeaturesFromString(fb.font, "\n".join(code))
    fb.font.recalcTimestamp = False
    fb.font["head"].created = fb.font["head"].modified = 3881001600
    out = DIST / (ps + ".otf")
    fb.save(out)
    print(out, len(names), "glyphs")
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen

    gs = fb.font.getGlyphSet()
    glyf = {}
    for n in [*names, *added]:
        pen = TTGlyphPen(None)
        gs[n].draw(Cu2QuPen(pen, 0.34, reverse_direction=True))
        glyf[n] = pen.glyph()
    del fb.font["CFF "]
    fb.isTTF = True
    fb.font.sfntVersion = "\x00\x01\x00\x00"
    fb.setupMaxp()
    fb.setupGlyf(glyf)
    fb.setupPost()
    fb.save(out.with_suffix(".ttf"))
    fb.font.flavor = "woff2"
    fb.save(out.with_suffix(".woff2"))


BG, INK, DARK, GOLD = "#F4F1EA", "#1C262B", "#14242B", "#E3C274"


def line(
    image,
    text,
    baseline,
    size=None,
    fit=None,
    center=800,
    color=INK,
    font=OTF,
    features=None,
):
    f = hb.Font(hb.Face(font.read_bytes()))
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    hb.shape(f, b, features)
    pairs = list(zip(b.glyph_infos, b.glyph_positions))
    assert all(i.codepoint for i, p in pairs)
    width = sum(p.x_advance for i, p in pairs)
    size = size or 1000 * fit / width
    print(text, round(size, 2), "px at", baseline, "width", round(width * size / 1000))
    scale = 3
    face = ft.Face(str(font))
    face.set_char_size(round(size * scale * 64))
    x = (center - width * size / 2000) * scale
    for i, p in pairs:
        face.load_glyph(i.codepoint, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING)
        slot = face.glyph
        bmp = slot.bitmap
        if bmp.width:
            mask = Image.frombytes(
                "L",
                (bmp.width, bmp.rows),
                __import__("ctypes").string_at(
                    bmp._FT_Bitmap.buffer, bmp.pitch * bmp.rows
                ),
            )
            l = round(x + p.x_offset * size * scale / 1000) + slot.bitmap_left
            t = (
                round((baseline + p.y_offset * (-size / 1000)) * scale)
                - slot.bitmap_top
            )
            assert (
                min(l, t) >= 0
                and l + bmp.width <= image.width
                and t + bmp.rows <= image.height
            )
            image.paste(color, (l, t, l + bmp.width, t + bmp.rows), mask)
        x += p.x_advance * size * scale / 1000


def save(im, file):
    im.resize((im.width // 3, im.height // 3), Image.Resampling.LANCZOS).save(
        ROOT / file
    )


def proof(text, size=160, file="proof.png"):
    im = Image.new("RGB", (4800, round(size * 4)), BG)
    line(im, text, size, size)
    save(im, file)


def sizes():
    im = Image.new("RGB", (4800, 1800), BG)
    ImageDraw.Draw(im).rectangle((0, 900, 4800, 1800), fill=DARK)
    for i, color in enumerate((INK, GOLD)):
        for y, px in ((98, 64), (177, 40), (243, 24)):
            line(
                im, "KINGDOM  Dragon Heroes  Drake Sigma", i * 300 + y, px, color=color
            )
    save(im, "sizes.png")


def render():
    im = Image.new("RGB", (4800, 6000), BG)
    line(im, LETTERS, 224, fit=1460)
    line(im, LETTERS.lower(), 409, fit=1370)
    line(im, "KINGDOM", 792, fit=1460)
    line(im, "Dragon Heroes", 1054, 156)
    line(im, "Drake Sigma", 1267, 156)
    for y, size in [(1428, 64), (1516, 40), (1581, 24)]:
        line(im, "Dragon Heroes", y, size)
    ImageDraw.Draw(im).rectangle((0, 5085, 4800, 6000), fill=DARK)
    line(im, "Kingdom", 1900, 156, color=GOLD)
    save(im, "stage-a.png")
    im = Image.new("RGB", (4800, 4800), BG)
    for i, c in enumerate("KGRS"):
        line(im, c, 715 + 800 * (i // 2), 826, center=400 + 800 * (i % 2))
    save(im, "stage-a-detail.png")


def roundproof(focus, style):
    font = DIST / ("Keldal-" + style + ".otf")
    folder = ROOT / ".rounds"
    folder.mkdir(exist_ok=True)

    def page(name, height, rows, width=1080):
        im = Image.new("RGB", (width * 3, height * 3), BG)
        for text, y, size in rows:
            line(im, text, y, size=size, fit=width - 70, center=width // 2, font=font)
        save(im, folder / (name + ".png"))

    page(
        "alphabet",
        585,
        [
            (row, 113 + i * 111, None)
            for i, row in enumerate(
                ("ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "abcdefghijklm", "nopqrstuvwxyz")
            )
        ]
        + [(DIGITS, 547, 87)],
    )
    page(
        "words",
        400,
        [
            ("QUEEN OF THE VALE", 109, 94),
            ("Juniper   Wyvern   Exile", 209, 82),
            ("Attack 4 / Health 6", 296, 72),
            ("Kingdom   Dragon Heroes   Wild Fox", 360, 48),
        ],
    )
    page(
        "detail",
        488,
        [(focus, 371, min(410, 1550 / (len(focus) * 0.68)))],
        max(1120, min(1800, len(focus) * 330)),
    )


if __name__ == "__main__":
    build()
    build("Text")
