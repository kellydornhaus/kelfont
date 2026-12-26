"""The drawings. Every glyph starts at x = 0; y = 0 is the baseline."""

import math

from geom import V, add, clip, egg, path, poly, rect, stroke, sub

CAP, XH, ASC, DESC, OV = 720, 530, 770, -232, 12
S, SL = 172, 150  # stems, capitals and lowercase
TOP, MID, LOW = 126, 116, 146  # horizontals settle toward the bottom
TOPL, MIDL, LOWL = 112, 98, 130
FLARE = 7  # stems grow toward the foot
WIDE = 0.40  # widest point of an upright egg
LEAN = 20  # lean of the lowercase bowls

NOW = 0  # which master is being drawn: -1 Regular, 0 Bold, 1 Black


def by(regular, bold, black):
    """A measure that is not the same in every master."""
    return (bold, black, regular)[NOW]


G = {}  # name: (shape, left bearing, right bearing)


def glyph(name, l, r):
    def keep(f):
        G[name] = (f, l, r)
        return f

    return keep


def stem(x, y0, y1, w=S, flare=FLARE):
    return poly((x - flare, y0), (x + w + flare, y0), (x + w, y1), (x, y1))


def wedge(cx, cy, a0, a1, r=1200):
    n = max(2, int(abs(a1 - a0) / 30) + 2)
    pts = [(cx, cy)]
    for i in range(n):
        a = math.radians(a0 + (a1 - a0) * i / (n - 1))
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return poly(*pts)


def cross(w, h, foot, head, waist, lean):
    """X: each bar thins a little toward the crossing."""
    m, c = (w + 0) / 2, h * 0.515

    def bar(x0, x1):
        return poly(
            (x0, 0),
            (x0 + foot, 0),
            (m + waist / 2, c),
            (x1 + head, h),
            (x1, h),
            (m - waist / 2, c),
        )

    return add(bar(0, w - head - lean), bar(w - foot, lean))


def diag(x0, y0, x1, y1, w0, w1=None):
    """A slanted bar with level ends; w is measured level."""
    w1 = w1 or w0
    return poly((x0, y0), (x0 + w0, y0), (x1 + w1, y1), (x1, y1))


def ring(x1, y1, sw, top, low, y0=0, wide=WIDE, tilt=0, x0=0, inner=None, **k):
    out = egg(x0, y0 - OV, x1, y1 + OV, wide, tilt, **k)
    hole = egg(
        x0 + sw,
        y0 - OV + low,
        x1 - sw,
        y1 + OV - top,
        wide,
        inner if inner is not None else tilt,
        **k,
    )
    return out, hole


def lobe(x0, x1, y0, y1, wide, flat, tip=0.62, seat=0.70, r=0):
    """Half an egg against a stem: level at x0, fullest low on the right."""
    ym = y0 + (y1 - y0) * wide
    a, b = x1 - flat, ym - y0
    c = y1 - ym
    k = r * 0.42
    left = [[V(x0, y1), V(x0, y0)]]
    if r:
        left = [
            [V(x0 + r, y1), V(x0 + k, y1), V(x0, y1 - k), V(x0, y1 - r)],
            [V(x0, y1 - r), V(x0, y0 + r)],
            [V(x0, y0 + r), V(x0, y0 + k), V(x0 + k, y0), V(x0 + r, y0)],
        ]
    return path(
        [
            [V(x0 + r, y0), V(flat, y0)],
            [V(flat, y0), V(flat + a * seat, y0), V(x1, ym - b * 0.56), V(x1, ym)],
            [V(x1, ym), V(x1, ym + c * 0.56), V(flat + a * tip, y1), V(flat, y1)],
            [V(flat, y1), V(x0 + r, y1)],
            *left,
        ]
    )


# ---------------------------------------------------------------- capitals
@glyph("A", 8, 8)
def _():
    return a_cap()


def a_cap():
    w, a = (680, by(80, 100, 106))
    m = w / 2
    out = poly((0, 0), (w, 0), (m + a, CAP), (m - a, CAP))
    foot = poly((184, 0), (w - 184, 0), (w - 228, 134), (228, 134))
    (m - a) / CAP
    foot = poly((184, 0), (w - 184, 0), (w - 214, 104), (214, 104))
    b, t, half = (104 + 104, by(488, 560, 590), by(98, 92, 97))
    return sub(out, foot, poly((m - half, b), (m + half, b), (m, t)))


@glyph("B", 62, 30)
def _():
    out = add(
        stem(0, 0, CAP),
        lobe(40, 516, 330, CAP, 0.46, 250),
        lobe(40, 580, 0, 420, 0.46, 270),
    )
    up = lobe(S, 516 - 158, 330 + 84, CAP - TOP, 0.44, S + 70, r=46)
    dn = lobe(S, 580 - 170, LOW, 420 - 112, 0.46, S + 80, r=46)
    return sub(out, up, dn)


@glyph("C", 34, 22)
def _():
    o, _ = ring(630, CAP, S, TOP + 6, LOW)
    i = egg(S, LOW - OV, 630 - 136, CAP + OV - TOP - 6)
    return sub(o, i, wedge(330, 320, -47, 50))


@glyph("D", 62, 34)
def _():
    out = add(stem(0, 0, CAP), lobe(40, 630, 0, CAP, 0.43, 230))
    return sub(out, lobe(S, 630 - S, LOW - 6, CAP - TOP, 0.43, S + 62, r=46))


@glyph("E", 40, 34)
def _():
    return e_round()


def e_round():
    o = egg(0, 0, 700, CAP, WIDE, tip=0.70, seat=0.76)
    box = rect(-10, 0, 520, CAP)
    out = clip(add(o, rect(380, 0, 700, CAP)), box)
    up = lobe_left(
        S - 12,
        700,
        304 + MID,
        CAP - TOP,
        by(0.24, 0.42, 0.42),
        by(2.3, 1, 1),
        by(0.8, 1, 1),
    )
    dn = lobe_left(
        S - 12, 700, LOW, 304, by(0.66, 0.5, 0.5), by(0.8, 1, 1), by(1.9, 1, 1)
    )
    return sub(out, up, dn, rect(478, 280, 600, 450))


def side(shape, right=False):
    """The height of a shape's widest point on one side."""
    from geom import contours

    pts = [p for c in contours(shape) for s in c for p in (s[0], s[-1])]
    return (max if right else min)(pts, key=lambda p: p[0])[1]


def lobe_left(x0, x1, y0, y1, wide, up=1.0, down=1.0):
    """A counter open to the right; up and down stretch its two left corners."""
    ym = y0 + (y1 - y0) * wide
    a = min(120, (y1 - y0) * 0.6)
    f, g = x0 + a * up, x0 + a * down
    return path(
        [
            [V(x1, y0), V(x1, y1)],
            [V(x1, y1), V(f, y1)],
            [
                V(f, y1),
                V(f - a * up * 0.6, y1),
                V(x0, ym + (y1 - ym) * 0.56),
                V(x0, ym),
            ],
            [
                V(x0, ym),
                V(x0, ym - (ym - y0) * 0.6),
                V(g - a * down * 0.66, y0),
                V(g, y0),
            ],
            [V(g, y0), V(x1, y0)],
        ]
    )


@glyph("F", 56, 14)
def _():
    return f_cap()


def f_cap():
    out = add(
        stem(0, 0, CAP), rect(0, CAP - TOP, 500, CAP), rect(0, 292, 440, 292 + MID)
    )
    rx, ry = (205, 250)
    x0 = -FLARE * ry / CAP
    a, b = (V(x0, CAP - ry), V(rx, CAP))
    turn = [a, V(x0, CAP - ry * 0.42), V(rx * 0.4, CAP), b]
    far = [V(rx, CAP + 40), V(-40, CAP + 40), V(-40, CAP - ry)]
    out = sub(out, path([turn, [b, far[0]], far[:2], far[1:], [far[2], a]]))
    y, r = (CAP - TOP, 84)
    x = S + FLARE * (TOP + r * 1.2) / CAP
    inner = [V(x + r, y), V(x + r * 0.42, y), V(x, y - r * 0.5), V(x, y - r * 1.2)]
    back = [V(x - 20, y - r * 1.2), V(x - 20, y + 20), V(x + r, y + 20)]
    ink = [inner, [inner[3], back[0]], back[:2], back[1:], [back[2], inner[0]]]
    return add(out, path([s[::-1] for s in ink[::-1]]))


@glyph("G", 34, 44)
def _():
    o, _ = ring(660, CAP, S, TOP + 6, LOW)
    i = egg(S, LOW - OV, 660 - 146, CAP + OV - TOP - 6)
    bar = clip(rect(352, 274, 800, 274 + 104), o)
    gap = clip(wedge(330, 378, 0, 43), rect(330, 378, 900, 900))
    # a fuller corner where the bar meets the bowl
    a = V(by(446, 396, 396), 274)
    b, d = by(V(475, 200), V(416, 150), V(416, 150)), V(570, 274)
    h = by((V(470, 274), V(496, 226)), *[(V(462, 274), V(490, 188))] * 2)
    ease = path([[a, *h, b], [b, V(570, b[1])], [V(570, b[1]), d], [d, a]])
    return add(sub(o, i, gap), bar, clip(ease, o))


@glyph("H", 62, 62)
def _():
    return add(stem(0, 0, CAP), stem(440, 0, CAP), rect(80, 296, 520, 296 + 128))


@glyph("I", 62, 62)
def _():
    return stem(0, 0, CAP)


@glyph("J", 30, 58)
def _():
    return stroke(
        [
            (26, 128, -58, 138),
            (196, 61, 0, LOW),
            (370, 260, 90, S + 4),
            (370, CAP, 90, S),
        ]
    )


@glyph("K", 62, 6)
def _():
    return k_shape(CAP, S, 610)


def k_shape(h, s, w, top=CAP):
    st = stem(0, 0, top, s, FLARE if h == CAP else 4)
    a = s * 1.13
    right = rect(s * 0.6, 0, 2000, h)
    x = -w * 0.17
    arm = diag(x, 0, w - a - 22, h, a)
    up = h * 0.555
    inside = x + (w - a - 22 - x) * up / h + a * 0.01
    leg = diag(w - a, 0, inside, up, a * 1.04, a * 0.98)
    return add(st, clip(arm, right), clip(leg, right))


@glyph("L", 62, 16)
def _():
    return add(stem(0, 0, CAP), rect(0, 0, 446, LOW))


@glyph("M", 62, 62)
def _():
    w = 790
    v = poly(
        (0, CAP),
        (182, CAP),
        (w / 2, 334),
        (w - 182, CAP),
        (w, CAP),
        (w / 2 + 70, 110),
        (w / 2 - 70, 110),
    )
    return add(stem(0, 0, CAP, 160), stem(w - 160, 0, CAP, 160), v)


@glyph("N", 62, 62)
def _():
    w = 622
    return add(
        stem(0, 0, CAP, 162),
        stem(w - 162, 0, CAP, 162),
        diag(w - 194, 0, 0, CAP, 194, 188),
    )


@glyph("O", 34, 34)
def _():
    o, i = ring(670, CAP, S, TOP + 6, LOW)
    return sub(o, i)


def cross_eggs(w, d):
    """Two O that share a wall."""
    o, i = ring(w, CAP, S, TOP + 6, LOW)
    return sub(add(o, shift(o, d)), i, shift(i, d))


@glyph("P", 62, 24)
def _():
    out = add(stem(0, 0, CAP), lobe(0, 570, 222, CAP, 0.45, 250))
    return sub(out, lobe(S, 570 - 164, 222 + 122, CAP - TOP, 0.44, S + 70, r=46))


@glyph("Q", 34, 24)
def _():
    o, i = ring(670, CAP, S, TOP + 6, LOW)
    tail = stroke([(430, 150, -52, 176), (526, 16, -52, 164), (654, -104, -36, 150)])
    return add(sub(o, i), sub(tail, i))


@glyph("R", 62, 8)
def _():
    return r_shape()


def r_shape():
    out = add(stem(0, 0, CAP), lobe(0, 560, 262, CAP, 0.46, 250))
    hole = lobe(S, 560 - 162, 262 + 108, CAP - TOP, 0.45, S + 70, r=46)
    leg = diag(396, 0, 224, 330, 206, 196)
    return sub(add(out, leg), hole)


@glyph("S", 30, 30)
def _():
    return s_shape(560, CAP, 160, 122, 150, 144)


def s_shape(w, h, side, top, mid, low, cutoff=0, hi=0.735, lo=0.29, inset=26):
    """Two bowls of one egg: a small one above, a fuller one below."""
    return stroke(
        [
            (w - 60, h * 0.815, 130, side * 0.86),
            (w * 0.50, h + OV - top / 2, 180, top),
            (inset + side / 2, h * hi, 270, side),
            (w * 0.50, h * 0.52, -19, mid),
            (w - side / 2, h * lo, 270, side + 6),
            (w * 0.48, -OV + low / 2, 180, low),
            (44, h * 0.18, 132, side * 0.88),
        ]
    )


@glyph("T", 14, 14)
def _():
    out = add(stem(199, 0, CAP), rect(0, CAP - TOP - 4, 570, CAP))
    return out


@glyph("U", 58, 58)
def _():
    w = 610

    def cup(x0, x1, y0, ym):
        m = (x0 + x1) / 2
        a = m - x0
        return path(
            [
                [
                    V(m, y0),
                    V(m + a * 0.62, y0),
                    V(x1, ym - (ym - y0) * 0.56),
                    V(x1, ym),
                ],
                [V(x1, ym), V(x1 - 4, 900)],
                [V(x1 - 4, 900), V(x0 + 4, 900)],
                [V(x0 + 4, 900), V(x0, ym)],
                [
                    V(x0, ym),
                    V(x0, ym - (ym - y0) * 0.56),
                    V(m - a * 0.62, y0),
                    V(m, y0),
                ],
            ]
        )

    return clip(
        sub(cup(0, w, -OV, 290), cup(S, w - S, LOW - OV, 300)), rect(-50, -50, 900, CAP)
    )


def vee(w, h, arm, foot, crotch):
    m = w / 2
    return poly(
        (0, h),
        (arm, h),
        (m, crotch),
        (w - arm, h),
        (w, h),
        (m + foot, 0),
        (m - foot, 0),
    )


@glyph("V", 6, 6)
def _():
    return vee(670, CAP, 192, 104, 238)


@glyph("W", 8, 8)
def _():
    w = 940
    m = w / 2
    return poly(
        (0, CAP),
        (180, CAP),
        (266, 268),
        (m - 72, 650),
        (m + 72, 650),
        (w - 266, 268),
        (w - 180, CAP),
        (w, CAP),
        (w - 168, 0),
        (w - 352, 0),
        (m, 392),
        (352, 0),
        (168, 0),
    )


@glyph("X", 8, 8)
def _():
    thin = by(16, 0, 0)
    return cross(650, CAP, 212 - thin, 204 - thin, 190 - thin, 14)


@glyph("Y", 4, 4)
def _():
    w = 640
    return add(
        stem(w / 2 - S / 2, 0, 340),
        poly(
            (0, CAP),
            (202, CAP),
            (w / 2, 456),
            (w - 202, CAP),
            (w, CAP),
            (w / 2 + S / 2, 262),
            (w / 2 - S / 2, 262),
        ),
    )


def zed(w, h, t, b, d):
    return poly(
        (0, 0),
        (w, 0),
        (w, b),
        (d + 4, b),
        (w - 10, h),
        (10, h),
        (10, h - t),
        (w - d - 6, h - t),
    )


@glyph("Z", 28, 24)
def _():
    return zed(580, CAP, TOP + 2, LOW, 236)


# ---------------------------------------------------------------- lowercase
LX = 388  # stem of a, d, g, q
BX = LX + SL - 452  # the same bowl on b and p


def bowl(side, h=XH, w=452):
    """An egg leaning into its stem; the counter reaches the stem's edge."""
    t = LEAN * side
    a, b = (146, LX + 4) if side > 0 else (w - LX - 4, w - 146)
    return egg(0, -OV, w, h + OV, WIDE, t), egg(
        a, -OV + LOWL, b, h + OV - TOPL - 4, WIDE, t
    )


def lstem(x, y0, y1, w=SL, open=""):
    """Lowercase stem; open leans its corner away from the bowl beside it."""
    out = stem(x, y0, y1, w, 4)
    if open:
        lean, rise = by(16, 34, 40), by(70, 84, 72)
        y, up = (y1, -1) if open[0] == "t" else (y0, 1)
        c, way = (x + w, 1) if open[1] == "r" else (x, -1)
        out = sub(
            out,
            poly(
                (c - way * lean, y - up * 4),
                (c + way * 9, y - up * 4),
                (c + way * 9, y + up * rise),
                (c - way * 2, y + up * rise),
            ),
        )
    return out


@glyph("a", 22, 50)
def _():
    return a_shape()


def a_shape():
    x = 330
    out, i = a_parts(x)
    out = add(out, lstem(x, 0, 300, open="bl"))
    return sub(out, i)


def a_parts(x):
    """Two storeys: a lying egg under a hood."""
    o = egg(0, 0, 430, 338, 0.42, 58, asp=0.8)
    i = egg(140, 102, 334, 242, 0.42, 58, asp=0.8)
    hood = stroke(
        [
            (44, 400, 52, 118),
            (235, XH + OV - 58, 0, 116),
            (x + SL / 2, 330, 270, SL),
            (x + SL / 2, 200, 270, SL),
        ]
    )
    return add(o, hood), i


@glyph("b", 52, 28)
def _():
    o, i = bowl(-1)
    d = BX
    return sub(add(shift(o, d), lstem(0, 0, ASC, open="br")), shift(i, d))


def shift(p, dx, dy=0, sx=1, sy=1):
    from geom import contours

    k, d = V(sx, sy), V(dx, dy)
    cs = [[[q * k + d for q in s] for s in c] for c in contours(p)]
    return path(*cs)


@glyph("c", 28, 20)
def _():
    o, _ = ring(486, XH, 146, TOPL + 6, LOWL)
    i = egg(146, -OV + LOWL, 486 - 112, XH + OV - TOPL - 6)
    return sub(o, i, wedge(262, 236, -49, 50))


@glyph("d", 28, 52)
def _():
    o, i = bowl(1)
    return sub(add(o, lstem(LX, 0, ASC, open="bl")), i)


@glyph("e", 28, 24)
def _():
    return e_shape()


def e_parts(w=510):
    o = egg(0, -OV, w, XH + OV, 0.43)
    i = egg(146, LOWL - 4 - OV, w - 132, XH + OV - TOPL, 0.42)
    bar = clip(rect(100, 212, 600, 212 + MIDL - 6), o)
    gap = clip(wedge(250, 230, -50, 0), rect(250, -100, 900, 212))
    return o, i, gap, bar


def e_shape():
    w = 510
    o, i, gap, bar = e_parts(w)
    return add(sub(o, i, gap), bar)


@glyph("f", 14, 6)
def _():
    x = 70
    c = x + SL / 2
    hook = stroke(
        [
            (c, 0, 90, SL + 6),
            (c, 520, 90, SL),
            (c + 172, ASC + OV - 60, 0, 120),
            (c + 236, ASC - 58, -12, 116),
        ]
    )
    return add(hook, rect(0, XH - 112, 336, XH - 4))


@glyph("g", 38, 26)
def _():
    return g_shape()


def g_shape():
    o = egg(16, 150, 440, XH + OV, WIDE)
    i = egg(148, by(218, 232, 232), 308, XH - 92, WIDE)
    lo = egg(2, DESC - 10, 468, 154, 0.44, -90, asp=0.8)
    li = egg(134, DESC + 100, 346, by(74, 62, 62), 0.44, -90, asp=0.8)
    ear = stroke([(320, 430, 40, by(104, 104, 94)), (506, 490, 4, by(122, 122, 106))])
    neck = rect(126, 70, 346, 200)
    return add(sub(add(o, ear), i), sub(add(lo, neck), li, i))


def arch(x0, x1, y1, ym, tip=0.56):
    m = (x0 + x1) / 2
    a = m - x0
    k = (y1 - ym) * 0.56
    return path(
        [
            [V(x0, -300), V(x1, -300)],
            [V(x1, -300), V(x1, ym)],
            [V(x1, ym), V(x1, ym + k), V(m + a * tip, y1), V(m, y1)],
            [V(m, y1), V(m - a * tip, y1), V(x0, ym + k), V(x0, ym)],
            [V(x0, ym), V(x0, -300)],
        ]
    )


def shoulder(x, w, top=XH + OV, s=SL, roof=118):
    """The arch of n: the narrow end of the egg, springing from a stem."""
    o = arch(x + 92, x + w, top, 300)
    i = arch(x + s + 3, x + w - s, top - roof, 262, 0.52)
    legs = clip(sub(o, i), rect(x + s - 40, 0, 2000, 900))
    foot = poly((x + w - s - 4, 0), (x + w + 4, 0), (x + w, 260), (x + w - s, 260))
    return add(legs, foot)


NW = 488


@glyph("h", 52, 46)
def _():
    return add(lstem(0, 0, ASC), shoulder(0, NW))


@glyph("i", 52, 52)
def _():
    return add(lstem(0, 0, XH), egg(-10, XH + 62, SL + 10, XH + 62 + 194))


@glyph("j", -40, 52)
def _():
    x = 110
    c = x + SL / 2
    tail = stroke(
        [
            (c, XH, 270, SL),
            (c, 40, 270, SL),
            (c - 150, DESC - OV + 61, 180, 122),
            (c - 226, DESC + 60, 168, 118),
        ]
    )
    return add(tail, egg(x - 10, XH + 62, x + SL + 10, XH + 256))


@glyph("k", 52, 4)
def _(top=ASC):
    return k_shape(XH, SL, 500, top)


@glyph("l", 52, 52)
def _():
    return lstem(0, 0, ASC)


@glyph("m", 52, 46)
def _():
    w, s = 452, 144
    crotch = rect(384, 300, 450, by(434, 450, 460))
    arches = add(shoulder(0, w, s=s), shoulder(w - s, w, s=s), crotch)
    return add(lstem(0, 0, XH, s, "tr"), arches)


@glyph("n", 52, 46)
def _():
    return add(lstem(0, 0, XH, open="tr"), shoulder(0, NW))


@glyph("o", 28, 28)
def _():
    o, i = ring(514, XH, 146, TOPL + 4, LOWL)
    return sub(o, i)


@glyph("p", 52, 28)
def _():
    o, i = bowl(-1)
    return sub(add(shift(o, BX), lstem(0, DESC, XH, open="tr")), shift(i, BX))


@glyph("q", 28, 52)
def _():
    o, i = bowl(1)
    return sub(add(o, lstem(LX, DESC, XH, open="tl")), i)


@glyph("r", 52, 2)
def _():
    arm = stroke(
        [(104, 220, 90, 96), (282, XH + OV - 61, 0, 122), (346, XH - 58, -14, 128)]
    )
    return add(lstem(0, 0, XH, open="tr"), arm)


@glyph("s", 24, 24)
def _():
    return s_shape(446, XH, 136, 106, 126, 122, inset=20)


@glyph("t", 12, 18)
def _():
    x = 74
    c = x + SL / 2
    foot = stroke(
        [
            (c, 680, 270, SL),
            (c, 220, 270, SL),
            (c + 150, -OV + 62, 0, 124),
            (c + 222, 62, 14, 118),
        ]
    )
    return add(foot, rect(0, XH - 112, 340, XH - 4))


@glyph("u", 46, 52)
def _():
    w = NW
    up = shift(shoulder(0, w, XH + OV, SL), w, XH, -1, -1)
    return add(up, lstem(w - SL, 0, XH, open="bl"))


@glyph("v", 4, 4)
def _():
    return vee(520, XH, 168, 90, 206)


@glyph("w", 6, 6)
def _():
    w = 770
    m = w / 2
    return poly(
        (0, XH),
        (160, XH),
        (228, 214),
        (m - 62, 480),
        (m + 62, 480),
        (w - 228, 214),
        (w - 160, XH),
        (w, XH),
        (w - 146, 0),
        (w - 302, 0),
        (m, 280),
        (302, 0),
        (146, 0),
    )


@glyph("x", 6, 6)
def _():
    thin = by(10, 0, 0)
    return cross(526, XH, 184 - thin, 178 - thin, 162 - thin, 12)


@glyph("y", 46, 52)
def _():
    w = NW
    c = w - SL / 2
    up = shift(shoulder(0, w, XH + OV, SL), w, XH, -1, -1)
    tail = stroke(
        [
            (c, XH, 270, SL),
            (c, 40, 270, SL),
            (c - 162, DESC - OV + 61, 180, 122),
            (c - 292, DESC + 70, 164, 118),
        ]
    )
    return add(up, tail)


@glyph("z", 24, 22)
def _():
    return zed(462, XH, 114, 128, by(216, 200, 198))


# ---------------------------------------------------------------- figures
@glyph("zero", 32, 32)
def _():
    o, i = ring(590, CAP, 166, TOP + 4, LOW)
    return sub(o, i)


@glyph("one", 30, 54)
def _():
    x = 162
    return add(
        stem(x + by(8, 0, 0), 0, CAP, by(160, S, S)),
        poly(
            (0, by(512, 496, 496)),
            (0, 628),
            (x - 6, CAP),
            (x + 90, CAP),
            (x + 90, by(556, 526, 526)),
        ),  # fmt: skip
    )


@glyph("two", 26, 30)
def _():
    return two_shape()


def two_shape():
    w = 550
    low = by(130, LOW, LOW)
    base = poly((0, 0), (w, 0), (w, low), (170, low), (0, 70))
    top = stroke(
        [
            (60, 566, 52, 146),
            (268, CAP + OV - 65, 0, 130),
            (452, 510, 270, 168),
            (296, 262, 226, by(144, 168, 170)),
            (28, 0, 224, by(142, 176, 180)),
        ]
    )
    return add(base, clip(top, rect(0, 0, w, 800)))


@glyph("three", 24, 30)
def _():
    up = stroke(
        [
            (64, 588, 50, 136),
            (256, CAP + OV - 63, 0, 126),
            (426, 538, 270, 158),
            (300, 392, 180, 112),
            (200, 392, 180, 112),
        ]
    )
    dn = stroke(
        [
            (200, 388, 0, 112),
            (300, 388, 0, 114),
            (468, 212, 270, 172),
            (256, -OV + 73, 180, 146),
            (58, 128, 138, 138),
        ]
    )
    return add(up, dn)


@glyph("four", 18, 20)
def _():
    w = 610
    x = 344
    out = add(
        stem(x, 0, CAP, 168),
        rect(0, 138, w, 138 + 130),
        poly((0, 138), (0, 290), (290, CAP), (460, CAP), (460, 138)),
    )
    return sub(out, poly((168, 268), (x, 268), (x, 540)))


@glyph("five", 30, 30)
def _():
    return five_shape()


def five_shape():
    w = 550
    top = rect(74, CAP - TOP, 500, CAP)
    back = poly((74, CAP), (74 + 158, CAP), (74 + 150, 356), (46, 356))
    b = stroke(
        [
            (120, 408, 0, 104),
            (286, 416, 0, 120),
            (w - 86, 226, 270, 174),
            (262, -OV + 73, 180, 146),
            (56, 126, 140, 138),
        ]
    )
    return add(top, back, b)


@glyph("six", 32, 30)
def _():
    o = egg(0, -OV, 550, 484, 0.43, -16)
    i = egg(164, LOW - OV, 550 - 160, 484 - 112, 0.42, -16)
    arm = stroke(
        [(436, CAP - 40, 200, 128), (196, 530, 238, 150), (83, side(o), 270, 166)]
    )
    return sub(add(o, arm), i)


@glyph("seven", 16, 10)
def _():
    w = 540
    return poly(
        (92, 0),
        (292, 0),
        (w + 6, CAP),
        (0, CAP),
        (0, CAP - TOP - 4),
        (w - 222, CAP - TOP - 4),
    )


@glyph("eight", 28, 28)
def _():
    o = add(
        egg(34, 322, 516, CAP + OV, 0.44, tip=0.54),
        egg(0, -OV, 550, 440, 0.44, tip=0.6),
    )
    u = egg(34 + 148, 322 + 96, 516 - 148, CAP + OV - 114, 0.41)
    d = egg(160, LOW - OV, 550 - 160, 440 - 114, 0.41)
    return sub(o, u, d)


@glyph("nine", 30, 32)
def _():
    o = egg(0, 222, 550, CAP + OV, 0.44, 16)
    i = egg(160, 222 + 124, 550 - 164, CAP + OV - TOP + 4, 0.42, 16)
    arm = stroke(
        [(128, 48, 18, 136), (362, 200, 58, 156), (550 - 84, side(o, True), 90, 168)]
    )
    return sub(add(o, arm), i)


# ---------------------------------------------------------------- signs
DOT = 176


def dot(x=0, y=0, w=DOT, h=196):
    return egg(x, y - 8, x + w, y - 8 + h)


def tick(x=0, y=0, tail=78, tip=None):
    """Comma and quotes: an egg with a tail."""
    d = egg(x, y, x + DOT, y + 190)
    t = stroke(
        [(x + 121, y + 76, 270, 110), (x + 30, y - tail, 226, tip or by(88, 62, 56))]
    )
    return add(d, t)


G["space"] = (lambda: rect(0, 0, 0.1, 0.1), 0, 236)
G["period"] = (lambda: dot(), 34, 34)
G["comma"] = (lambda: tick(0, -8), 34, 34)
G["colon"] = (lambda: add(dot(), dot(0, 326)), 40, 40)
G["semicolon"] = (lambda: add(tick(0, -8), dot(0, 326)), 40, 40)
G["quoteright"] = (lambda: tick(0, CAP - 178), 22, 22)
G["quoteleft"] = (lambda: shift(tick(0, 0), DOT, 2 * 0 + CAP - 80, -1, -1), 22, 22)
G["quotedblright"] = (
    lambda: add(tick(0, CAP - 178), tick(by(196, 204, 228), CAP - 178)),
    22,
    22,
)
G["quotedblleft"] = (
    lambda: add(
        shift(tick(), DOT, CAP - 80, -1, -1),
        shift(tick(), DOT + by(196, 204, 228), CAP - 80, -1, -1),
    ),
    22,
    22,
)
G["quotesingle"] = (
    lambda: poly((0, CAP + 10), (150, CAP + 10), (122, 450), (28, 450)),
    34,
    34,
)
G["hyphen"] = (lambda: rect(0, 214, 290, 214 + 122), 38, 38)
G["slash"] = (lambda: diag(0, -90, 236, CAP + 60, 166), 18, 22)
G["exclam"] = (
    lambda: add(poly((20, 266), (160, 266), (186, CAP), (-6, CAP)), dot(2, 0)),
    46,
    46,
)


@glyph("question", 20, 24)
def _():
    t = stroke(
        [
            (58, 566, 52, 146),
            (252, CAP + OV - 65, 0, 130),
            (424, 532, 270, 164),
            (246, 180, 264, 150),
        ]
    )
    return add(clip(t, rect(0, 262, 600, 800)), dot(162, 0))


@glyph("ampersand", 32, 14)
def _():
    return amp_shape()


def amp_shape():
    """The & with its leg and arm in the open: three constructions."""
    up = egg(84, 340, 482, CAP + OV, 0.46)
    ui = egg(84 + 128, 340 + 100, 482 - 128, CAP + OV - 106, 0.44)
    low = stroke(
        [
            (330, 440, 214, 120),
            (86, 200, 270, 172),
            (262, -OV + 71, 0, 142),
            (by(486, 486, 500), 176, 56, by(138, 138, 124)),
            (by(572, 572, 600), by(372, 372, 400), 82, by(134, 134, 116)),
        ]
    )
    leg = diag(470, 0, 130, 460, 206, 160)
    return sub(add(up, low, leg), ui)


def draw(name, now=0):
    """The shape of a glyph for one master, before its edges move."""
    global NOW
    NOW = now
    shape = G[name][0]()
    NOW = 0
    return shape


# Special cracked letters: where the shell breaks, (x, y near the edge, flip, size).
CRACKS = dict(
    C=((60, 560, 1, 1), (60, 150, -1, 1)),
    D=((600, 520, -1, 1), (590, 160, 1, 1)),
    E=((60, 430, 1, 1.08), (60, 300, -1, 1), (60, 350, 1, 1)),
    G=((60, 540, 1, 1.2), (60, 170, -1, 1.2), (620, 160, 1, 1)),
    O=((60, 560, 1, 1), (640, 200, 1, 1), (610, 540, -1, 1)),
    Q=((60, 560, 1, 1), (60, 150, -1, 1)),
    zero=((50, 560, 1, 0.95), (560, 200, 1, 0.95)),
    two=((520, 560, -1, 0.95),),
    three=((520, 160, 1, 0.95),),
    five=((520, 160, 1, 0.95),),
    six=((20, 330, 1, 0.95),),
    eight=((20, 130, -1, 0.95), (520, 320, -1, 0.95)),
    nine=((530, 400, -1, 0.95),),
)
