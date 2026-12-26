"""Kelfi: every letter, drawn from shared parameters.

T is the weight. The masters are Light -1, Regular 0, Bold 1 and Black 2;
everything between is interpolated. Each function returns
(contours, left bearing, right bearing).
"""

from math import atan2, degrees

from fontTools.misc.bezierTools import calcCubicBounds

from pen import N, bar, ellipse, mapped, poly, rect, reverse, ring, shift, stroke, turn, unit

T = 0.0


def w(a, b, light=None, black=None):
    """A measure in Regular and Bold; Light and Black follow unless given."""
    if T < 0:
        light = a - (b - a) * 0.65 if light is None else light
        return a + (light - a) * -T
    if T > 1:
        black = b + (b - a) * 0.5 if black is None else black
        return b + (black - b) * (T - 1)
    return a + (b - a) * T


def wide(a, b):
    """A letter's width: Black grows more, to keep its counters open."""
    return w(a, b, None, b + (b - a) * 0.5 + 26)


class M:
    """Measures for the current weight."""

    def __init__(self):
        self.H, self.X, self.A, self.D = 700, 536, 760, -238
        self.O = 11
        self.V, self.B = w(103, 156, 77, 194), w(89, 126, 70, 143)  # capital stem and bar
        self.s, self.b = w(98, 147, 74, 183), w(84, 115, 67, 126)  # lowercase stem and bar
        self.R = w(0.6, 0.52)  # terminal roundness, part of the stem
        self.ss, self.sr, self.sd = w(83, 69, 91, 60), w(55, 46, 60, 42), w(18, 12, 21, 13)  # bearings
        self.cs = self.ss + w(11, 11, 11, 19)  # beside a capital's straight stem


GLYPHS = {}


def glyph(name, char=None):
    def deco(f):
        GLYPHS[name] = (f, char)
        return f

    return deco


def extent(contours):
    """Left and right edge of the ink."""
    lo, hi = [], []
    for c in contours:
        p = c[0]
        for s in c[1:]:
            if s[0] == "L":
                box = min(p[0], s[1][0]), 0, max(p[0], s[1][0]), 0
            else:
                box = calcCubicBounds(p, *s[1:])
            lo.append(box[0])
            hi.append(box[2])
            p = s[-1]
    return min(lo), max(hi)


def seat(name, m=None):
    """Contours at their final place, and the advance. A drawing that gives
    None as left bearing is already in place; its right value is the advance."""
    c, left, right = GLYPHS[name][0](m or M())
    if left is None:
        return c, right
    if not c:
        return c, left + right
    x0, x1 = extent(c)
    return shift(c, left - x0), left + x1 - x0 + right


def draw(name, t):
    global T
    T = t
    return seat(name)


def mini(name, scale, step=0.6):
    """A smaller copy, drawn heavier so its strokes keep up with the text."""
    global T
    t = T
    T = t + step
    c, adv = seat(name)
    T = t
    return mapped(c, lambda p: p * scale), adv * scale


def soft(m, t):
    """End of a stroke, leaving it: the corner on the left hand is round."""
    return (m.R * t, 0)


def outer(m, t):
    """The same for ends where the outside of the curve is on the right."""
    return (0, m.R * t)


# ---- lowercase -----------------------------------------------------------


def stem(m, x, y0, y1, top=True, foot=True):
    r = m.R * m.s
    return rect(x, y0, x + m.s, y1, br=r if foot else 0, tl=r if top else 0)


def arch(m, x0, x1, foot=True, y0=0):
    """Arch growing out of the stem at x0 and coming down to x1."""
    s, b, X = m.s, m.b, m.X
    thin = w(42, 28, 32, 26)
    cx = x0 + (x1 - x0) * 0.56
    return stroke(
        [
            N(x0 + s, X * 0.60, 90, thin, "r"),
            N(cx, X + m.O, 0, b, "l"),
            N(x1, X * 0.60, -90, s, "l"),
            N(x1, y0, -90, s, "l"),
        ],
        r1=(m.R * s if foot else 0, 0),
    )


@glyph("n", "n")
def _(m):
    W = wide(474, 522)
    return [stem(m, 0, 0, m.X), arch(m, 0, W)], m.ss, m.ss - 6


@glyph("h", "h")
def _(m):
    W = wide(474, 522)
    return [stem(m, 0, 0, m.A), arch(m, 0, W)], m.ss, m.ss - 6


@glyph("m", "m")
def _(m):
    a = wide(412, 466) - 6
    return (
        [stem(m, 0, 0, m.X), arch(m, 0, a), arch(m, a - m.s, 2 * a - m.s)],
        m.ss,
        m.ss - 6,
    )


@glyph("u", "u")
def _(m):
    W = wide(474, 522)
    return turn([stem(m, 0, 0, m.X), arch(m, 0, W)], W, m.X), m.ss - 6, m.ss


@glyph("r", "r")
def _(m):
    s, X = m.s, m.X
    W, b = wide(306, 356), w(87, 122)
    R = w(188, 216)
    c = stroke(
        [
            N(0, 0, 90, s, "l"),
            N(0, X - R, 90, s, "l"),
            N(R, X, 0, b, "l"),
            N(W, X, 0, b, "l"),
        ],
        soft(m, s),
        soft(m, b),
    )
    return [c], m.ss, w(18, 10)


def bowl(m, W):
    """Bowl of b and p, stem on the left."""
    s, b, X = m.s, m.b, m.X
    thin = w(42, 28, 32, 26)
    cx = W * 0.545
    return stroke(
        [
            N(s, X * 0.60, 90, thin, "r"),
            N(cx, X + m.O, 0, b, "l"),
            N(W, X * 0.5, -90, s * 1.03, "l"),
            N(cx, -m.O, 180, b, "l"),
            N(s, X * 0.40, 90, thin, "r"),
        ]
    )


BW = (506, 556)


@glyph("b", "b")
def _(m):
    W = wide(*BW)
    return [stem(m, 0, 0, m.A, foot=False), bowl(m, W)], m.ss, m.sr


@glyph("p", "p")
def _(m):
    W = wide(*BW)
    return [stem(m, 0, m.D, m.X), bowl(m, W)], m.ss, m.sr


@glyph("q", "q")
def _(m):
    W = wide(*BW)
    c = [stem(m, 0, 0, m.X - m.D, foot=False), bowl(m, W)]
    return turn(c, W, m.X), m.sr, m.ss


@glyph("d", "d")
def _(m):
    W = wide(*BW)
    c = [stem(m, 0, m.X - m.A, m.X), bowl(m, W)]
    return turn(c, W, m.X), m.sr, m.ss


def tail(m, W, y, reach=0.08):
    """Right stem running down into a hook to the left."""
    s, b = m.s, m.b * 0.95
    return stroke(
        [
            N(W, y, -90, s, "l"),
            N(W, 0, -90, s, "l"),
            N(W * 0.47, m.D, 180, b, "l"),
            N(-W * 0.3, m.D + 200, 90, s * 0.5, "l"),
        ],
        r1=soft(m, b),
        trim1=(W * reach, 0, 90),
    )


@glyph("g", "g")
def _(m):
    W = wide(*BW)
    c = turn([bowl(m, W)], W, m.X)
    top = poly((W - m.s, m.X * 0.4), (W, m.X * 0.4), (W, m.X), (W - m.s, m.X))
    return c + [top, tail(m, W, m.X * 0.45)], m.sr, m.ss


@glyph("y", "y")
def _(m):
    W = wide(474, 522)
    s, X = m.s, m.X
    c = turn([arch(m, 0, W)], W, X)
    right = rect(W - s, X * 0.3, W, X, tl=m.R * s)
    return c + [right, tail(m, W, X * 0.35)], m.ss - 6, m.ss


@glyph("o", "o")
def _(m):
    W = wide(530, 576)
    return ring(0, -m.O, W, m.X + m.O, m.s * 1.03, m.b), m.sr, m.sr


def cee(m, W, H, tv, th, ext=1.72):
    """c, C, G: a whole round, cut by a vertical line at W. ext says how far
    the round would have gone on, as a multiple of its left half."""
    cx = W * 0.545
    v = cx + cx * ext * 0.76
    return [
        N(v, H * 0.5, 90, tv * 0.5, "r"),
        N(cx, H + m.O, 180, th, "r"),
        N(0, H * 0.5, -90, tv, "r"),
        N(cx, -m.O, 0, th, "r"),
        N(v, H * 0.5, 90, tv * 0.5, "r"),
    ]


@glyph("c", "c")
def _(m):
    W = wide(430, 474)
    e = soft(m, m.b)
    cut = (W, 0, 90)
    return [stroke(cee(m, W, m.X, m.s * 1.03, m.b), e, outer(m, m.b), trim0=cut, trim1=cut)], m.sr, w(26, 14)


@glyph("e", "e")
def _(m):
    W, X, b = wide(508, 556), m.X, m.b
    y = X * 0.5 - b * 0.66
    s = m.s * 1.03
    body = stroke(
        [
            N(W, y, 90, s, "r"),
            N(W, X * 0.53, 90, s, "r"),
            N(W * 0.5, X + m.O, 180, b, "r"),
            N(0, X * 0.5, -90, s, "r"),
            N(W * 0.52, -m.O, 0, b, "r"),
            N(W * 1.16, X * 0.46, 90, s * 0.5, "r"),
        ],
        r1=outer(m, b),
        trim1=(W * w(0.93, 0.93, 0.93, 0.89), 0, 90),
    )
    return [body, rect(s * 0.5, y, W - s * 0.5, y + b * w(0.94, 0.94, 0.94, 0.85))], m.sr, w(34, 22)


@glyph("a", "a")
def _(m):
    W, X, s, b = wide(462, 512), m.X, m.s, m.b
    top = stroke(
        [
            N(-W * 0.2, X * 0.5, 90, s * 0.5, "l"),
            N(W * 0.5, X + m.O, 0, b, "l"),
            N(W, X * 0.67, -90, s, "l"),
            N(W, 0, -90, s, "l"),
        ],
        r0=outer(m, b),
        r1=(m.R * s, 0),
        trim0=(W * 0.09, 0, 90),
    )
    low = stroke(
        [
            N(W - s * 0.6, X * 0.605, 173, b * w(0.92, 0.92, 0.92, 0.83), "r"),
            N(0, X * 0.275, -90, s * 0.98, "r"),
            N(W * 0.41, -m.O, 0, b, "r"),
            N(W - s, X * 0.34, 90, w(42, 28, 32, 26), "l"),
        ]
    )
    return [top, low], w(38, 28), m.ss - 6


def ess(m, W, H, tv, th, mid, lean, lead=0):
    """S: two bowls on one spine, the lower one a little larger. With lead the
    top runs on as a level bar as far as that."""
    O = m.O
    q = W * 0.035
    e = soft(m, th)
    return stroke(
        [
            N(lead, H, 180, th, "r") if lead else N(W * 1.16, H * 0.64, 90, tv * 0.5, "r"),
            N(W * 0.51, H if lead else H + O, 180, th, "r"),
            N(q, H * 0.73, -90, tv, "r"),
            N(W * 0.5, H * 0.512, lean, mid, "c", k=0.62, ki=0.56, j=0.76),
            N(W, H * 0.27, -90, tv, "l", k=0.76, j=0.6),
            N(W * 0.485, -O, 180, th, "l"),
            N(-W * 0.18, H * 0.36, 90, tv * 0.5, "l"),
        ],
        e,
        e,
        trim0=None if lead else (W * 0.94, 0, 90),
        trim1=(0, 0, 90),
    )


@glyph("s", "s")
def _(m):
    W = wide(420, 470)
    c = ess(m, W, m.X, m.s * 0.98, m.b * 0.98, w(84, 126), -14)
    return [c], w(34, 22), w(36, 24)


@glyph("t", "t")
def _(m):
    s, b, X = m.s, m.b, m.X
    W, x = wide(344, 392), w(92, 88)
    c = stroke(
        [
            N(x + s, X + 142, -90, s, "l"),
            N(x + s, w(188, 210), -90, s, "l"),
            N(W * 0.78, 0, 0, b, "r"),
            N(W, 0, 0, b, "r"),
        ],
        (m.R * s, 0),
        soft(m, b),
    )
    c = stroke(
        [
            N(x, X + 142, -90, s, "r"),
            N(x, w(188, 210), -90, s, "r"),
            N(W * 0.78, 0, 0, b, "r"),
            N(W, 0, 0, b, "r"),
        ],
        (m.R * s, 0),
        soft(m, b),
    )
    return [c, rect(0, X - b, W, X, tr=m.R * b, bl=m.R * b)], w(28, 22), w(24, 18)


@glyph("f", "f")
def _(m):
    s, b, X = m.s, m.b, m.X
    W, x = wide(344, 392), w(92, 88)
    c = stroke(
        [
            N(x, 0, 90, s, "l"),
            N(x, m.A - w(188, 210), 90, s, "l"),
            N(W * 0.78, m.A, 0, b, "l"),
            N(W + 8, m.A, 0, b, "l"),
        ],
        (m.R * s, 0),
        soft(m, b),
    )
    return [c, rect(0, X - b, W - 10, X, tr=m.R * b, bl=m.R * b)], w(28, 22), w(10, 8)


@glyph("l", "l")
def _(m):
    s, b = m.s, m.b
    W = wide(242, 292)
    c = stroke(
        [
            N(0, m.A, -90, s, "r"),
            N(0, w(188, 210), -90, s, "r"),
            N(w(178, 206), 0, 0, b, "r"),
            N(W, 0, 0, b, "r"),
        ],
        (m.R * s, 0),
        soft(m, b),
    )
    return [c], m.ss, w(26, 18)


def dot(m, cx, y, d, up=False):
    y0 = y if up else y
    return ellipse(cx - d / 2, y0, cx + d / 2, y0 + d, 0.76)


@glyph("dotlessi", "ı")
def _(m):
    return [stem(m, 0, 0, m.X)], m.ss, m.ss


def tittle(m):
    d = w(116, 166, 88, 184)
    return dot(m, m.s / 2, w(644, 624, 644, 606), d)


@glyph("i", "i")
def _(m):
    e = (w(116, 166, 88, 184) - m.s) / 2
    return [stem(m, 0, 0, m.X), tittle(m)], m.ss - e, m.ss - e


@glyph("dotlessj", "ȷ")
def _(m):
    s, b = m.s, m.b
    c = stroke(
        [
            N(s, m.X, -90, s, "l"),
            N(s, m.D + 190, -90, s, "l"),
            N(s - w(190, 236), m.D, 180, b, "l"),
            N(s - w(236, 282), m.D, 180, b, "l"),
        ],
        (m.R * s, 0),
        soft(m, b),
    )
    return [c], w(-64, -62), m.ss


@glyph("j", "j")
def _(m):
    e = (w(116, 166, 88, 184) - m.s) / 2
    return GLYPHS["dotlessj"][0](m)[0] + [tittle(m)], w(-64, -62), m.ss - e


def vee(W, H, hw, f, r=0):
    """V with a flat foot of width f; hw is the arm's horizontal width."""
    cx = W / 2
    iy = H * (1 - (cx - hw) / (cx - f / 2))
    return poly((cx - f / 2, 0), (cx + f / 2, 0), (W, H), (W - hw, H, r), (cx, iy), (hw, H, r), (0, H))


@glyph("v", "v")
def _(m):
    hw = w(103, 161, 78, 197)
    return [vee(w(500, 552), m.X, hw, w(100, 160), m.R * m.s * 0.9)], m.sd, m.sd


def doublevee(W, H, hw, f, r):
    """Two V shapes sharing the middle top, as one outline."""
    d, cx = W - hw, W / 2
    a, b = cx - f / 2, cx + f / 2
    iy = H * (1 - (cx - hw) / a)
    xm = (W + d) / 2
    ym = H * (xm - b) / (W - b)
    return poly(
        (a, 0),
        (b, 0),
        (xm, ym),
        (d + a, 0),
        (d + b, 0),
        (d + W, H),
        (d + d, H, r),
        (d + cx, iy),
        (W, H),
        (d, H, r),
        (cx, iy),
        (hw, H, r),
        (0, H),
    )


@glyph("w", "w")
def _(m):
    hw, W = w(97, 143, 73, 172), wide(420, 460)
    return [doublevee(W, m.X, hw, w(96, 142), m.R * m.s * 0.9)], m.sd + 2, m.sd + 2


def ex(m, W, H, hw, off):
    a = poly((0, 0), (hw, 0, m.R * hw * 0.85), (W - off, H), (W - off - hw, H, m.R * hw * 0.85))
    b = poly((W - hw, 0, m.R * hw * 0.85), (W, 0), (hw + off, H, m.R * hw * 0.85), (off, H))
    return [a, b]


@glyph("x", "x")
def _(m):
    return ex(m, w(486, 548), m.X, w(110, 172, 83, 210), w(12, 10)), m.sd + 2, m.sd + 2


def kay(m, W, H, s, hw, top, join, at):
    """Arm and leg: the arm meets the stem at height join, the leg grows
    from the arm's centre line at the fraction at of the width."""
    r = m.R * s
    x = s * 0.5
    gl = (H - join) / (W - top - hw - s)
    yl = join - (s - x) * gl
    arm = poly((x, yl - hw * gl * 0.6), (s, join - hw * gl), (W - top, H), (W - top - hw, H, r), (x, yl))
    xt = s + (W - s) * at
    yt = H - (W - top - hw * 0.5 - xt) * gl
    lw = hw * 1.04
    leg = poly((W - lw, 0, r), (W, 0), (xt + hw * 0.5, yt), (xt - hw * 0.5, yt))
    return [arm, leg]


@glyph("k", "k")
def _(m):
    W = wide(452, 516)
    c = kay(m, W, m.X, m.s, w(114, 166, 86, 198), 10, m.X * w(0.465, 0.6, 0.41, 0.68), 0.3)
    return [stem(m, 0, 0, m.A)] + c, m.ss, m.sd - 2


def zed(m, W, H, b, hw):
    r = m.R * b
    return [
        rect(0, 0, W, b, tr=r),
        rect(0, H - b, W, H, bl=r),
        poly((0, b * 0.5), (0, b * 0.5 - 0.5), (hw, b * 0.5), (W, H - b * 0.5), (W - hw, H - b * 0.5)),
    ]


def zed1(m, W, H, b, t):
    """Z as one outline: bars and diagonal share their corners."""
    r = m.R * b
    return [
        poly(
            (0, 0),
            (W, 0),
            (W, b, r),
            (t, b),
            (W, H - b * 0.94),
            (W, H),
            (0, H),
            (0, H - b, r),
            (W - t, H - b),
            (0, b * 0.94),
        )
    ]


@glyph("z", "z")
def _(m):
    return zed1(m, w(428, 482), m.X, m.b, w(122, 186, 92, 226)), w(36, 28), w(36, 28)


# ---- capitals ------------------------------------------------------------


def cstem(m, x, y0=0, y1=None, top=True, foot=True):
    r = m.R * m.V
    y1 = m.H if y1 is None else y1
    return rect(x, y0, x + m.V, y1, br=r if foot else 0, tl=r if top else 0)


@glyph("A", "A")
def _(m):
    W, H = wide(640, 700), m.H
    hw = w(109, 171, 82, 209)
    c = mapped([vee(W, H, hw, w(118, 166))], lambda p: (p * (1, -1)) + (0, H), True)
    r = m.R * m.V * 0.9
    cx, f = W / 2, w(118, 166)
    iy = H * (cx - hw) / (cx - f / 2)
    c = [poly((0, 0), (hw, 0, r), (cx, iy), (W - hw, 0, r), (W, 0), (cx + f / 2, H), (cx - f / 2, H, r))]
    y = w(156, 122)
    g = (cx - f / 2) / H
    x0 = y * g + hw * 0.5
    x1 = (y + m.B * 0.95) * g + hw * 0.5
    c.append(poly((x0, y), (W - x0, y), (W - x1, y + m.B * 0.95), (x1, y + m.B * 0.95)))
    return c, m.sd, m.sd


def lobe(m, x0, x1, y0, y1, th, tv, thb=None, cx=0.5, back=0):
    """Closed right-hand bowl of B, D, P and R, starting inside the stem."""
    thb = thb or th
    ym = (y0 + y1) / 2
    xs = m.V * 0.72
    c = x0 + (x1 - x0) * cx
    return stroke(
        [
            N(xs, y1, 0, th, "l"),
            N(c, y1, 0, th, "l"),
            N(x1, ym, -90, tv, "l"),
            N(c, y0, 180, thb, "l"),
            N(xs, y0, 180, thb, "l"),
        ]
    )


@glyph("B", "B")
def _(m):
    W, H, B = wide(536, 594), m.H, m.B
    y = H * 0.525
    b = B * 0.95
    c = [
        cstem(m, 0, foot=False),
        lobe(m, m.V, W * 0.945, y - b / 2, H, B * 0.98, m.V * 0.97, b, cx=0.4),
        lobe(m, m.V, W, 0, y + b / 2, b, m.V * 1.02, B, cx=0.42),
    ]
    return c, m.cs, w(46, 35)


@glyph("D", "D")
def _(m):
    W = wide(620, 672)
    c = [cstem(m, 0, foot=False), lobe(m, m.V, W, 0, m.H, m.B, m.V * 1.03, cx=0.36)]
    return c, m.cs, m.sr


@glyph("P", "P")
def _(m):
    W, H = wide(526, 582), m.H
    c = [cstem(m, 0), lobe(m, m.V, W, H * w(0.385, 0.36), H, m.B, m.V, cx=0.42)]
    return c, m.cs, w(30, 20)


@glyph("R", "R")
def _(m):
    W, H, V = wide(560, 622), m.H, m.V
    y = H * w(0.40, 0.375)
    r = m.R * V
    hw = w(112, 175, 85, 214)
    x = V + (W - V) * w(0.43, 0.385)
    leg = poly((W - hw, 0, r), (W, 0), (x + hw * 0.8, y + m.B * 0.5), (x - hw * 0.2, y + m.B * 0.5))
    c = [cstem(m, 0), lobe(m, V, W * 0.965, y, H, m.B, V, cx=0.42), leg]
    return c, m.cs, m.sd + 12


@glyph("O", "O")
def _(m):
    W = wide(716, 766)
    return ring(0, -m.O, W, m.H + m.O, m.V * 1.03, m.B, k=0.67), m.sr, m.sr


@glyph("Q", "Q")
def _(m):
    W = wide(716, 766)
    t = w(92, 138)
    # the tail leaves from inside the bowl's own stroke
    x, y = W * w(0.665, 0.66), w(50, 66)
    leg = bar(x, y, W * w(0.88, 0.9), w(-118, -112), t, 0, 0, r1=(w(0.2, 0.3) * m.V, m.R * m.V))
    return ring(0, -m.O, W, m.H + m.O, m.V * 1.03, m.B, k=0.67) + [leg], m.sr, m.sr


@glyph("C", "C")
def _(m):
    W = wide(596, 650)
    e = soft(m, m.B)
    cut = (W, 0, 90)
    return [stroke(cee(m, W, m.H, m.V * 1.03, m.B), e, outer(m, m.B), trim0=cut, trim1=cut)], m.sr, w(35, 22)


@glyph("G", "G")
def _(m):
    W, H, V, B = wide(646, 702), m.H, m.V, m.B
    y = H * w(0.505, 0.52)
    n = cee(m, W * 0.94, H, V * 1.03, B)[:4]
    n += [N(W, H * 0.36, 90, V, "r"), N(W, y, 90, V, "r")]
    c = stroke(n, soft(m, B), trim0=(W * 0.94, 0, 90))
    return [c, rect(W * 0.56, y - B, W - V * 0.5, y, bl=m.R * B)], m.sr, m.ss - 10


def corner(m, W, R, top, bottom, end=None):
    """E, F and L share one large superellipse corner."""
    H, V, B = m.H, m.V, m.B
    n = []
    if top:
        n += [N(W, H, 180, B, "r"), N(R, H, 180, B, "r"), N(0, H - R, -90, V, "r")]
    else:
        n += [N(0, H, -90, V, "r")]
    if bottom:
        n += [N(0, R, -90, V, "r"), N(R, 0, 0, B, "r"), N(end or W, 0, 0, B, "r")]
    else:
        n += [N(0, 0, -90, V, "r")]
    r = (m.R * (B if top else V), 0)
    return stroke(n, r, (m.R * (B if bottom else V), 0))


CR = (212, 250)


@glyph("E", "E")
def _(m):
    W, H, B = wide(500, 546), m.H, m.B
    y = H * 0.52
    c = corner(m, W * 0.985, w(*CR), 1, 1, W)
    b = B * 0.96
    return [c, rect(m.V * 0.5, y - b / 2, W * 0.9, y + b / 2, tr=m.R * B)], m.ss - 5, w(34, 24)


@glyph("F", "F")
def _(m):
    W, H, B = wide(484, 530), m.H, m.B
    y = H * 0.505
    c = corner(m, W, w(*CR), 1, 0)
    b = B * 0.96
    return [c, rect(m.V * 0.5, y - b / 2, W * 0.9, y + b / 2, tr=m.R * B)], m.ss - 6, w(20, 12)


@glyph("L", "L")
def _(m):
    return [corner(m, w(464, 510), w(*CR), 0, 1)], m.ss + 6, w(32, 24)


@glyph("H", "H")
def _(m):
    W, V, B = wide(606, 662), m.V, m.B
    y = m.H * 0.52
    b = B * 0.98
    c = [cstem(m, 0), cstem(m, W - V), rect(V * 0.5, y - b / 2, W - V * 0.5, y + b / 2)]
    return c, m.cs, m.cs


@glyph("I", "I")
def _(m):
    return [cstem(m, 0)], m.ss + 16, m.ss + 16


@glyph("J", "J")
def _(m):
    W, V, B = wide(470, 526), m.V, m.B
    c = stroke(
        [
            N(W, m.H, -90, V, "l"),
            N(W, m.H * 0.34, -90, V, "l"),
            N(W * 0.46, -m.O, 180, B, "l"),
            N(-W * 0.2, m.H * 0.36, 90, V * 0.5, "l"),
        ],
        (m.R * V, 0),
        soft(m, B),
        trim1=(0, 0, 90),
    )
    return [c], w(34, 24), m.ss + 6


@glyph("K", "K")
def _(m):
    W = wide(586, 650)
    c = kay(m, W, m.H, m.V, w(124, 178, 94, 211), 14, m.H * w(0.39, 0.5, 0.36, 0.57), 0.3)
    return [cstem(m, 0)] + c, m.cs, m.sd + 9


@glyph("M", "M")
def _(m):
    W, H, V = wide(740, 836), m.H, m.V
    hw, f = V, w(98, 150)
    base = w(150, 120)
    v = vee(W, H - base, hw, f)
    v = shift([v], 0, base)[0]
    r = m.R * V
    c = [
        rect(0, 0, V, H, br=r),
        rect(W - V, 0, W, H, br=r),
        v,
    ]
    return c, m.cs, m.cs


@glyph("N", "N")
def _(m):
    W, H, V = wide(622, 684), m.H, m.V
    r = m.R * V
    hw = w(119, 184, 90, 224)
    d = poly((W - hw, 0), (W, 0), (hw, H), (0, H))
    return [rect(0, 0, V, H, br=r), rect(W - V, 0, W, H, tl=r), d], m.cs, m.cs


@glyph("S", "S")
def _(m):
    W = wide(550, 610)
    c = ess(m, W, m.H, m.V * 0.98, m.B, w(94, 142), -17)
    return [c], w(46, 30), w(48, 32)


@glyph("T", "T")
def _(m):
    W, V, B, H = wide(568, 618), m.V, m.B, m.H
    c = [
        rect(0, H - B, W, H, bl=m.R * B, tr=m.R * B),
        rect((W - V) / 2, 0, (W + V) / 2, H - B * 0.5, br=m.R * V),
    ]
    return c, w(29, 20), w(29, 20)


@glyph("U", "U")
def _(m):
    W, V, B, H = wide(606, 660), m.V, m.B, m.H
    c = stroke(
        [
            N(0, H, -90, V, "r"),
            N(0, H * 0.4, -90, V, "r"),
            N(W / 2, -m.O, 0, B, "r"),
            N(W, H * 0.4, 90, V, "r"),
            N(W, H, 90, V, "r"),
        ],
        (m.R * V, 0),
        (m.R * V, 0),
    )
    # both tops round the same way
    return [c], m.ss + 4, m.ss + 4


@glyph("V", "V")
def _(m):
    return [vee(w(630, 690), m.H, w(109, 169, 82, 206), w(108, 170), m.R * m.V * 0.9)], m.sd, m.sd


@glyph("W", "W")
def _(m):
    hw, W = w(105, 153, 79, 183), wide(514, 558)
    return [doublevee(W, m.H, hw, w(104, 152), m.R * m.V * 0.9)], m.sd + 2, m.sd + 2


@glyph("X", "X")
def _(m):
    return ex(m, w(610, 676), m.H, w(122, 187, 92, 227), w(16, 14)), m.sd + 6, m.sd + 6


@glyph("Y", "Y")
def _(m):
    W, H, V = wide(600, 660), m.H, m.V
    y = H * 0.4
    hw = w(116, 177, 88, 215)
    r = m.R * V * 0.9
    a, b = (W - V) / 2, (W + V) / 2
    iy = y + (H - y) * (W / 2 - hw) / (a - 0) * 0 + hw * 0.55
    # inner edges run parallel to the outer ones
    g = (H - y) / a
    iy = H - (W / 2 - hw) * g
    c = poly((a, 0), (b, 0, m.R * V), (b, y), (W, H), (W - hw, H, r), (W / 2, iy), (hw, H, r), (0, H), (a, y))
    return [c], m.sd + 4, m.sd + 4


@glyph("Z", "Z")
def _(m):
    return zed1(m, w(546, 604), m.H, m.B, w(132, 200, 100, 242)), w(36, 28), w(36, 28)


# ---- figures: one shared width --------------------------------------------

FW = (596, 640)


def fig(m, c, left=None, right=None):
    """A figure with its own width; the .tf ones below share one."""
    more = w(0, 0, 0, 6)
    return c, (left or m.sr + 6) + more, (right or m.sr + 6) + more


@glyph("zero", "0")
def _(m):
    W = wide(474, 536)
    return fig(m, ring(0, -m.O, W, m.H + m.O, m.V, m.B, k=0.76, ki=0.74))


@glyph("one", "1")
def _(m):
    W, V, B, H = wide(420, 480), m.V, m.B, m.H
    x = w(176, 174)
    t = w(100, 146)
    y = H - w(142, 146)
    g = (H - y) / (x + V * 0.36)
    c = [
        poly(
            (x, B * 0.5),
            (x + V, B * 0.5),
            (x + V, H),
            (x + V * 0.36, H),
            (0, y),
            (0, y - t),
            (x, y - t + x * g),
        ),
        rect(0, 0, W, B, tr=m.R * B, bl=m.R * B),
    ]
    return fig(m, c, w(42, 32), w(38, 28))


@glyph("two", "2")
def _(m):
    W, V, B, H = wide(484, 540), m.V, m.B, m.H
    t = w(97, 140, 73, 167)
    c = stroke(
        [
            N(-W * 0.18, H * 0.6, 90, V * 0.5, "l"),
            N(W * 0.48, H + m.O, 0, B, "l"),
            N(W * 0.965, H * 0.72, -90, V, "l"),
            N(t * 0.7472, B * 0.5, 222, t, "c", k=0.5, ki=0.5, j=0.86),
        ],
        outer(m, B),
        trim0=(W * 0.02, 0, 90),
        cut1=0,
    )
    base = poly((0, 0), (W, 0), (W, B, m.R * B), (t, B), (0, B * 0.5))
    return fig(m, [c, base], w(42, 32), w(38, 28))


@glyph("three", "3")
def _(m):
    W, V, B, H = wide(492, 548), m.V, m.B, m.H
    y, b = H * 0.525, B * 0.95
    e = soft(m, B)
    up = stroke(
        [
            N(-W * 0.18, H * 0.64, 90, V * 0.5, "l"),
            N(W * 0.46, H + m.O, 0, B, "l"),
            N(W * 0.95, H * 0.745, -90, V * 0.97, "l"),
            N(W * 0.52, y - b / 2, 180, b, "l"),
            N(W * 0.30, y - b / 2, 180, b, "l"),
        ],
        outer(m, B),
        soft(m, b),
        trim0=(W * 0.03, 0, 90),
    )
    lo = stroke(
        [
            N(W * 0.30, y + b / 2, 0, b, "l"),
            N(W * 0.52, y + b / 2, 0, b, "l"),
            N(W, H * 0.27, -90, V, "l"),
            N(W * 0.46, -m.O, 180, B, "l"),
            N(-W * 0.2, H * 0.36, 90, V * 0.5, "l"),
        ],
        soft(m, b),
        e,
        trim1=(0, 0, 90),
    )
    return fig(m, [up, lo], w(40, 30), w(48, 38))


@glyph("four", "4")
def _(m):
    W, V, B, H = wide(532, 590), m.V, m.B, m.H
    x = W * w(0.80, 0.81) - V
    y = w(150, 138)
    hw = w(111, 172, 84, 210)
    c = [
        rect(x, 0, x + V, H, br=m.R * V),
        rect(0, y, W, y + B, tr=m.R * B),
        poly(
            (0, y + B * 0.5),
            (hw * 0.96, y + B * 0.5),
            (hw * 0.96, y + B),
            (x + 4, H - w(96, 178)),
            (x + 4, H),
            (x - w(18, 14), H),
            (0, y + B),
        ),
    ]
    return fig(m, c, w(26, 18), w(24, 16))


@glyph("five", "5")
def _(m):
    W, V, B, H = wide(488, 544), m.V, m.B, m.H
    x = W * 0.07
    s = V * 0.94
    y = H * w(0.41, 0.4, 0.42, 0.385)
    bowl = stroke(
        [
            N(x + s, y, 90, w(60, 100), "r"),
            N(W * 0.52, H * 0.65, 0, B, "l"),
            N(W, H * 0.315, -90, V, "l"),
            N(W * 0.47, -m.O, 180, B, "l"),
            N(-W * 0.2, H * 0.36, 90, V * 0.5, "l"),
        ],
        r1=soft(m, B),
        trim1=(0, 0, 90),
    )
    c = [bowl, rect(x, y, x + s, H), rect(x, H - B, W * 0.94, H, tr=m.R * B)]
    return fig(m, c, w(46, 34), w(48, 38))


def six(m, W):
    V, B, H = m.V, m.B, m.H
    y = H * 0.625
    c = ring(0, -m.O, W, y, V, B, thb=B)
    arm = stroke(
        [
            N(0, y * 0.49, 90, V, "l"),
            N(0, H * 0.37, 90, V, "l"),
            N(W * 0.56, H + m.O, 0, B, "l"),
            N(W * 1.24, H * 0.62, -90, V * 0.5, "l"),
        ],
        r1=soft(m, B),
        trim1=(W * 0.92, 0, 90),
    )
    return c + [arm]


@glyph("six", "6")
def _(m):
    W = wide(506, 562)
    return fig(m, six(m, W))


@glyph("nine", "9")
def _(m):
    W = wide(506, 562)
    return fig(m, turn(six(m, W), W, m.H))


@glyph("seven", "7")
def _(m):
    W, V, B, H = wide(476, 534), m.V, m.B, m.H
    hw = w(110, 172, 83, 210)
    x = W * 0.19
    c = [
        poly(
            (x, 0),
            (x + hw, 0, m.R * hw * 0.85),
            (W, H - B * 1.0),
            (W, H - B * 0.5),
            (W - hw * 1.2, H - B * 0.5),
            (W - hw * 1.08, H - B),
        ),
        rect(0, H - B, W, H, bl=m.R * B),
    ]
    return fig(m, c, w(32, 24), w(20, 12))


@glyph("eight", "8")
def _(m):
    W, V, B, H = wide(516, 574), m.V, m.B, m.H
    y, b = H * 0.53, B * 0.94
    q = W * 0.035
    c = ring(q, y - b / 2, W - q, H + m.O, V * 0.96, B * 0.96, thb=b)
    c += ring(0, -m.O, W, y + b / 2, V, b, thb=B)
    return fig(m, c)


# ---- marks ---------------------------------------------------------------


def pd(m):
    return w(122, 182, 88, 202)


@glyph("period", ".")
def _(m):
    d = pd(m)
    return [dot(m, d / 2, -4, d)], w(52, 40), w(52, 40)


@glyph("colon", ":")
def _(m):
    d = pd(m)
    return [dot(m, d / 2, -4, d), dot(m, d / 2, w(392, 350), d)], w(60, 48), w(60, 48)


def comma(m, y=0):
    """Dot running into a short curved tail."""
    d = pd(m)
    t = w(118, 142)
    return poly(
        (d * 0.02, y - t),
        (d * 0.46, y - t),
        (d, y + d * 0.42),
        (d, y + d - 4, d * 0.42),
        (d * 0.14, y + d - 4, d * 0.3),
    )


@glyph("comma", ",")
def _(m):
    return [comma(m)], w(44, 32), w(52, 40)


@glyph("semicolon", ";")
def _(m):
    d = pd(m)
    return [comma(m), dot(m, d / 2, w(392, 350), d)], w(56, 44), w(60, 48)


@glyph("exclam", "!")
def _(m):
    d = pd(m)
    a, b = w(112, 172), w(80, 122)
    y = w(214, 236, 205, 254)
    c = poly(((d - b) / 2, y), ((d + b) / 2, y), ((d + a) / 2, m.H), ((d - a) / 2, m.H, m.R * a))
    return [c, dot(m, d / 2, -4, d)], w(74, 60), w(74, 60)


@glyph("question", "?")
def _(m):
    W, V, B, H = wide(446, 506), m.V, m.B, m.H
    x = W * w(0.43, 0.41)
    t = w(98, 139, 74, 164)
    c = stroke(
        [
            N(-W * 0.2, H * 0.62, 90, V * 0.5, "l"),
            N(W * 0.47, H + m.O, 0, B, "l"),
            N(W, H * 0.755, -90, V, "l"),
            N(W * w(0.68, 0.66), H * w(0.515, 0.525, 0.51, 0.54), 223, t, "c", k=0.6, j=0.66),
            N(x, w(210, 230, 206, 266), w(270, 263, 270, 246), V, "c", k=0.6, j=0.66),
        ],
        outer(m, B),
        (V * w(0.42, 0.36, 0.42, 0.16), 0),
        cut1=0,
        trim0=(0, 0, 90),
    )
    return [c, dot(m, x, -4, w(122, 176, 88, 186))], w(28, 18), w(28, 18)


def tick(m, x):
    a, b = w(100, 154), w(66, 100)
    y = m.H - w(250, 270)
    return poly((x + (a - b) / 2, y), (x + (a + b) / 2, y), (x + a, m.H), (x, m.H, m.R * a * 0.8))


@glyph("quotesingle", "'")
def _(m):
    return [tick(m, 0)], w(58, 44), w(58, 44)


@glyph("quotedbl", '"')
def _(m):
    return [tick(m, 0), tick(m, w(160, 218))], w(58, 44), w(58, 44)


def quote_r(m):
    return shift([comma(m)], 0, m.H - pd(m) + 4)


def quote_l(m):
    d = pd(m)
    top = m.H
    c = turn([comma(m)], d, 0)
    return shift(c, 0, top - w(118, 142))


@glyph("quoteright", "’")
def _(m):
    return quote_r(m), w(40, 28), w(44, 32)


@glyph("quoteleft", "‘")
def _(m):
    return quote_l(m), w(44, 32), w(40, 28)


@glyph("quotedblright", "”")
def _(m):
    return quote_r(m) + shift(quote_r(m), w(196, 256)), w(40, 28), w(44, 32)


@glyph("quotedblleft", "“")
def _(m):
    return quote_l(m) + shift(quote_l(m), w(196, 256)), w(44, 32), w(40, 28)


@glyph("hyphen", "-\u00ad\u2010\u2011")
def _(m):
    W, b = wide(300, 330), m.B
    y = w(292, 288)
    return [rect(0, y - b / 2, W, y + b / 2, tr=m.R * b, bl=m.R * b)], w(48, 38), w(48, 38)


MID = 364  # middle of the signs that stand beside figures


def cross_bars(m, W, y):
    """The plus, a touch heavier than the figures' bars."""
    b, v, h = m.B * 1.08, w(98, 150, 76, 180), W / 2
    r = m.R
    return [
        rect(0, y - b / 2, W, y + b / 2, tr=r * b, bl=r * b),
        rect(h - v / 2, y - h, h + v / 2, y + h, tl=r * v, br=r * v),
    ]


@glyph("plus", "+")
def _(m):
    return cross_bars(m, wide(464, 520), MID), w(46, 36), w(46, 36)


@glyph("bar", "|")
def _(m):
    return [rect(0, m.D, w(74, 122, 62, 158), m.A + 40)], w(96, 84), w(96, 84)


@glyph("slash", "/")
def _(m):
    W, hw = wide(372, 436), w(94, 152, 70, 184)
    r = m.R * hw * 0.85
    return [poly((0, -90), (hw, -90, r), (W, m.A + 20), (W - hw, m.A + 20, r))], w(22, 14), w(22, 14)


def paren(m):
    """An arc of a tall round, cut flat above and below."""
    W, V, e = wide(300, 350), w(90, 140, 70, 170), w(66, 96, 54, 112)
    top, low = m.A + 6, -176
    mid, h = (top + low) / 2, (top - low) / 2 + e + 40
    c = stroke(
        [
            N(W, mid + h, 180, e, "r"),
            N(0, mid, -90, V, "r", k=0.6),
            N(W, mid - h, 0, e, "r", k=0.6),
        ],
        trim0=(0, top, 0),
        trim1=(0, low, 0),
    )
    return [c], max(s[-1][0] for s in c[1:])


@glyph("parenleft", "(")
def _(m):
    return paren(m)[0], w(62, 50), w(34, 24)


@glyph("parenright", ")")
def _(m):
    c, W = paren(m)
    return turn(c, W, 584), w(34, 24), w(62, 50)


@glyph("percent", "%")
def _(m):
    a, h = w(312, 356), w(342, 366)
    W = wide(792, 916)
    tv, th = w(80, 124), w(68, 98)
    c = ring(0, m.H + m.O - h, a, m.H + m.O, tv, th)
    c += ring(W - a, -m.O, W, h - m.O, tv, th)
    hw = w(88, 132)
    x = W * w(0.245, 0.255)
    c.append(poly((x, 0), (x + hw, 0, m.R * hw * 0.85), (W - x, m.H), (W - x - hw, m.H, m.R * hw * 0.85)))
    return c, w(38, 28), w(38, 28)


@glyph("ampersand", "&")
def _(m):
    W, V, B, H = w(652, 736, 636, 868), m.V, m.B, m.H
    t = w(94, 132, 71, 154)
    foot = W - w(60, 88, 48, 118)
    x, y = W * 0.37, H * 0.47
    lean = degrees(atan2(y, x - foot))
    c = stroke(
        [
            N(foot, 0, lean, t, "c"),
            N(x, y, lean, t, "c"),
            N(W * w(0.125, 0.108), H * 0.80, 90, V * 0.92, "l", k=0.6, j=0.5),
            N(W * 0.39, H + m.O, 0, B * w(0.96, 0.9), "l"),
            N(W * w(0.655, 0.675), H * 0.79, -90, V * 0.92, "l"),
            N(W * 0.40, H * 0.525, 208, w(92, 128), "c", k=0.6, j=0.72),
            N(0, H * 0.215, -90, V, "r", k=0.74, j=0.62),
            N(W * 0.36, -m.O, 0, B, "r"),
            N(
                W * w(0.89, 0.89, 0.89, 0.87),
                H * w(0.45, 0.45, 0.45, 0.49),
                90,
                w(90, 134, 68, 140),
                "r",
                k=0.6,
            ),
        ],
        (w(0.2, 0.3) * V, m.R * V),
        (0.42 * V, 0),
        cut0=0,
        cut1=0,
    )
    return [c], w(44, 34), m.sd + 8


@glyph("space", " \u00a0")
def _(m):
    return [], w(262, 256, 266, 262), 0


# ---- alternates, reached by font features -----------------------------------


@glyph("zero.slash")
def _(m):
    c, left, right = GLYPHS["zero"][0](m)
    W, t = wide(474, 536), w(66, 90)
    a, b = m.V * 0.6, m.B * 1.55
    return c + [bar(a, b, W - a, m.H - b, t)], left, right


@glyph("I.serif")
def _(m):
    W, B, V = wide(330, 384), m.B, m.V
    r = m.R * B
    c = [
        rect(0, 0, W, B, tr=r, bl=r),
        rect(0, m.H - B, W, m.H, tr=r, bl=r),
        rect((W - V) / 2, B * 0.5, (W + V) / 2, m.H - B * 0.5),
    ]
    return c, w(40, 30), w(40, 30)


def tabular(name):
    @glyph(name + ".tf")
    def _(m):
        c, _ = seat(name, m)
        x0, x1 = extent(c)
        a = wide(*FW)
        return shift(c, (a - x0 - x1) / 2), None, a


FIGURES = "zero one two three four five six seven eight nine".split()
for _n in FIGURES + ["zero.slash"]:
    tabular(_n)
