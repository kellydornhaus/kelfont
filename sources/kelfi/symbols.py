"""Punctuation, signs, arrows, small figures and fractions."""

from glyphs import (
    FIGURES,
    MID,
    cee,
    comma,
    dot,
    cross_bars,
    ess,
    extent,
    glyph,
    mini,
    outer,
    pd,
    seat,
    soft,
    vee,
    w,
    wide,
)
from latin import flip_x, flip_y, tilde
from pen import N, bar, mapped, poly, rect, ring, shift, stroke, turn, unit


def sides(a, b):
    return w(a, b), w(a, b)


# ---- points and dashes -----------------------------------------------------


@glyph("ellipsis", "…")
def _(m):
    d, g = pd(m), w(132, 98)
    return [dot(m, d / 2 + i * (d + g), -4, d) for i in range(3)], *sides(58, 46)


@glyph("periodcentered", "·∙")
def _(m):
    d = pd(m)
    return [dot(m, d / 2, 290 - d / 2, d)], *sides(52, 40)


@glyph("bullet", "•")
def _(m):
    d = w(236, 292)
    return [dot(m, d / 2, MID - 24 - d / 2, d)], *sides(60, 48)


@glyph("quotesinglbase", "‚")
def _(m):
    return [comma(m)], w(44, 32), w(52, 40)


@glyph("quotedblbase", "„")
def _(m):
    return [comma(m)] + shift([comma(m)], w(196, 256)), w(44, 32), w(52, 40)


def prime(m, x):
    a, b, lean = w(96, 146), w(62, 92), w(64, 60)
    y = m.H - w(250, 270)
    return poly((x, y), (x + b, y), (x + lean + a, m.H), (x + lean, m.H, m.R * a * 0.8))


@glyph("minute", "′")
def _(m):
    return [prime(m, 0)], w(34, 26), w(34, 26)


@glyph("second", "″")
def _(m):
    return [prime(m, 0), prime(m, w(172, 226))], w(34, 26), w(34, 26)


def dash(name, char, a, b, side):
    @glyph(name, char)
    def _(m):
        W, h = w(a, b), m.B
        y = w(292, 288)
        return [rect(0, y - h / 2, W, y + h / 2, tr=m.R * h, bl=m.R * h)], *side()


dash("endash", "–", 500, 540, lambda: sides(44, 34))
dash("emdash", "—", 860, 900, lambda: sides(44, 34))


@glyph("underscore", "_")
def _(m):
    b = m.B * 0.9
    return [rect(0, -130 - b / 2, 560, -130 + b / 2)], 0, 0


@glyph("exclamdown", "¡")
def _(m):
    c, _ = seat("exclam", m)
    return turn(c, 0, m.X), *sides(74, 60)


@glyph("questiondown", "¿")
def _(m):
    c, _ = seat("question", m)
    return turn(c, 0, m.X), *sides(28, 18)


def chevron(m, W, H, hw, f):
    """A V lying down and pointing right, W wide and H tall."""
    v = vee(H, W, hw, f, m.R * hw * 0.7)
    return mapped([v], lambda p: p[::-1] * (-1, 1) + (W, 0))


def angle(m):
    W, H = w(196, 240, 180, 262), w(376, 424, 364, 444)
    c = chevron(m, W, H, w(108, 140, 88, 152), w(80, 98, 64, 102))
    return shift(c, 0, 284 - H / 2)


def left(cs):
    return flip_x(cs)


@glyph("guilsinglright", "›")
def _(m):
    return angle(m), *sides(44, 34)


@glyph("guilsinglleft", "‹")
def _(m):
    return left(angle(m)), *sides(44, 34)


@glyph("guillemotright", "»")
def _(m):
    return angle(m) + shift(angle(m), w(240, 296, 216, 326)), *sides(44, 34)


@glyph("guillemotleft", "«")
def _(m):
    return left(angle(m) + shift(angle(m), w(240, 296, 216, 326))), *sides(44, 34)


# ---- brackets and slashes ----------------------------------------------------


def bracket(m):
    W, V, b = w(214, 262), w(92, 140, 71, 168), w(78, 108, 62, 122)
    top, low = m.A + 6, -176
    return [
        stroke(
            [
                N(W, top, 180, b, "r"),
                N(90, top, 180, b, "r"),
                N(0, top - 90, -90, V, "r"),
                N(0, low + 90, -90, V, "r"),
                N(90, low, 0, b, "r"),
                N(W, low, 0, b, "r"),
            ],
            soft(m, b),
            soft(m, b),
        )
    ]


@glyph("bracketleft", "[")
def _(m):
    return bracket(m), w(72, 58), w(30, 20)


@glyph("bracketright", "]")
def _(m):
    return turn(bracket(m), 0, 590), w(30, 20), w(72, 58)


def brace(m):
    V, b = w(90, 134, 70, 160), w(74, 98, 58, 110)
    top, low, x, W = m.A + 6, -176, w(84, 96), w(268, 326)
    mid = (top + low) / 2
    half = stroke(
        [
            N(W, top, 180, b, "r"),
            N(W - 60, top, 180, b, "r"),
            N(x, top - w(130, 140), -90, V, "r"),
            N(x, mid + w(120, 130), -90, V, "r"),
            N(0, mid, 180, b, "c"),
        ],
        soft(m, b),
    )
    return [half] + flip_y([half], top + low)


@glyph("braceleft", "{")
def _(m):
    return brace(m), w(34, 24), w(30, 20)


@glyph("braceright", "}")
def _(m):
    return turn(brace(m), 0, 590), w(30, 20), w(34, 24)


@glyph("backslash", "\\")
def _(m):
    W, hw = wide(372, 436), w(94, 152, 70, 184)
    r = m.R * hw * 0.85
    return [poly((W - hw, -90, r), (W, -90), (hw, m.A + 20, r), (0, m.A + 20))], w(22, 14), w(22, 14)


@glyph("brokenbar", "¦")
def _(m):
    t = w(74, 122, 62, 158)
    return [rect(0, m.D, t, 190), rect(0, 332, t, m.A + 40)], *sides(96, 84)


# ---- arithmetic ----------------------------------------------------------------


def mb(m):
    return m.B * 1.08


def slab(m, W, y, b):
    return rect(0, y - b / 2, W, y + b / 2, tr=m.R * b, bl=m.R * b)


def MW():
    return wide(464, 520)


@glyph("minus", "−")
def _(m):
    return [slab(m, MW(), MID, mb(m))], *sides(46, 36)


@glyph("multiply", "×")
def _(m):
    """The plus, turned: it must not read as a letter x."""
    W = MW() * 0.98
    c = shift(cross_bars(m, W, 0), -W / 2)
    return mapped(c, lambda p: p[0] * unit(45) + p[1] * unit(135) + (0, MID)), *sides(48, 38)


@glyph("divide", "÷")
def _(m):
    W, d, r = MW(), w(118, 164, 88, 180), w(196, 216, 188, 226)
    c = [slab(m, W, MID, mb(m))]
    return c + [dot(m, W / 2, MID + s * r - d / 2, d) for s in (1, -1)], *sides(46, 36)


@glyph("equal", "=")
def _(m):
    g = w(98, 122, 90, 134)
    return [slab(m, MW(), MID + s * g, mb(m) * 0.96) for s in (1, -1)], *sides(46, 36)


@glyph("plusminus", "±")
def _(m):
    W = MW()
    b = m.B
    v, h, y = w(94, 140, 74, 166), W * 0.43, MID + w(66, 74)
    return [
        slab(m, W, y, b),
        rect(W / 2 - v / 2, y - h, W / 2 + v / 2, y + h, tl=m.R * v, br=m.R * v),
        slab(m, W, b / 2, b),
    ], *sides(46, 36)


@glyph("greater", ">")
def _(m):
    H = w(474, 524, 460, 552)
    c = chevron(m, MW() * 0.94, H, w(108, 150, 86, 166), w(88, 114, 70, 122))
    return shift(c, 0, MID - H / 2), *sides(50, 40)


@glyph("less", "<")
def _(m):
    c, _ = seat("greater", m)
    return left(c), *sides(50, 40)


@glyph("asciitilde", "~")
def _(m):
    h = w(168, 206, 150, 226)
    return shift(tilde(m, W=MW(), h=h, b=m.B), 0, MID - h / 2), *sides(46, 36)


@glyph("asciicircum", "^")
def _(m):
    W, h, hw = w(440, 500, 416, 540), w(290, 310), w(104, 138, 84, 152)
    c = flip_y([vee(W, h, hw, w(88, 108, 70, 114), m.R * hw * 0.7)], h)
    return shift(c, 0, m.H - h), *sides(40, 30)


@glyph("logicalnot", "¬")
def _(m):
    W, b, v = MW(), mb(m), w(94, 144, 74, 172)
    return [
        rect(0, MID - b / 2, W, MID + b / 2, bl=m.R * b),
        rect(W - v, MID - 190, W, MID, br=m.R * v),
    ], *sides(46, 36)


@glyph("degree", "°")
def _(m):
    d, t = w(268, 312, 252, 334), w(72, 102, 56, 112)
    return ring(0, m.H + m.O - d, d, m.H + m.O, t, t * 0.92), *sides(40, 30)


@glyph("asterisk", "*")
def _(m):
    t, r = w(76, 98, 61, 106), w(188, 218, 180, 234)
    y = m.H - r
    c = [
        bar(
            -r * a,
            y - r * b,
            r * a,
            y + r * b,
            t,
            90 if a else 0,
            90 if a else 0,
            r1=(m.R * t * 0.8, 0),
            r0=(m.R * t * 0.8, 0),
        )
        for a, b in ((0, 1), (0.88, 0.5), (0.88, -0.5))
    ]
    return c, *sides(30, 20)


@glyph("numbersign", "#")
def _(m):
    W, H, v, b = wide(600, 660), m.H, w(90, 132, 70, 152), w(76, 104, 60, 114)
    lean = w(84, 78)
    c = []
    for x in (W * 0.16, W * 0.55):
        c.append(poly((x, 0), (x + v, 0, m.R * v * 0.8), (x + v + lean, H), (x + lean, H, m.R * v * 0.8)))
    for y in (H * 0.315, H * 0.685):
        c.append(slab(m, W, y, b))
    return c, *sides(28, 20)


@glyph("fraction", "⁄")
def _(m):
    W, hw = w(420, 470), w(84, 126, 65, 150)
    return (
        [poly((0, 0), (hw, 0, m.R * hw * 0.85), (W, m.H), (W - hw, m.H, m.R * hw * 0.85))],
        -w(66, 60),
        -w(66, 60),
    )


@glyph("perthousand", "‰")
def _(m):
    c, adv = seat("percent", m)
    a, h = w(312, 356), w(342, 366)
    step = a + w(34, 28)
    x1 = extent(c)[1]
    more = ring(x1 - a + step, -m.O, x1 + step, h - m.O, w(80, 124), w(68, 98))
    return c + more, None, adv + step


# ---- signs -----------------------------------------------------------------------


@glyph("at", "@")
def _(m):
    W, t, b = wide(900, 980), w(74, 108, 58, 130), w(64, 88, 50, 102)
    top, low = m.H + m.O, -150
    mid = (top + low) / 2
    x0, x1 = W * 0.27, W * 0.675
    y0, y1 = mid - w(186, 196), mid + w(186, 196)
    outer_round = stroke(
        [
            N(x1, y1, -90, t, "r"),
            N(x1, mid - w(70, 60), -90, t, "r"),
            N(x1 + (W - x1) * 0.52, y0, 0, b, "r"),
            N(W, mid + 20, 90, t, "r"),
            N(W * 0.52, top, 180, b, "r"),
            N(0, mid, -90, t * 1.04, "r"),
            N(W * 0.52, low, 0, b, "r"),
            N(W * 0.80, low, 0, b, "r"),
        ],
        r1=soft(m, b),
    )
    return [outer_round] + ring(x0, y0, x1 + t, y1, t, b), *sides(44, 32)


@glyph("dollar", "$")
def _(m):
    W = wide(500, 556)
    c = ess(m, W, m.H, m.V * 0.94, m.B * 0.96, w(90, 136), -17)
    v, x = w(84, 118, 66, 130), W * 0.5
    up = rect(x - v / 2, m.H - m.B * 0.5, x + v / 2, m.H + 92, tl=m.R * v)
    dn = rect(x - v / 2, -92, x + v / 2, m.B * 0.5, br=m.R * v)
    return [c, up, dn], w(44, 32), w(44, 32)


@glyph("cent", "¢")
def _(m):
    c, adv = seat("c", m)
    x0, x1 = extent(c)
    v, x = w(80, 112, 62, 124), (x0 + x1) / 2 + w(14, 12)
    up = rect(x - v / 2, m.X - m.b * 0.5, x + v / 2, m.X + 98, tl=m.R * v)
    dn = rect(x - v / 2, -98, x + v / 2, m.b * 0.5, br=m.R * v)
    return shift(c + [up, dn], 0, 82), None, adv + 14


@glyph("sterling", "£")
def _(m):
    W, V, B, H = wide(536, 594), m.V, m.B, m.H
    x = W * 0.17
    c = stroke(
        [
            N(x, B * 0.5, 90, V, "l"),
            N(x, H * 0.62, 90, V, "l"),
            N(W * 0.60, H + m.O, 0, B, "l"),
            N(W * 1.20, H * 0.64, -90, V * 0.5, "l"),
        ],
        r1=soft(m, B),
        trim1=(W * 0.95, 0, 90),
    )
    y, b = H * 0.42, B * 0.92
    return [c, rect(0, 0, W, B, tr=m.R * B), slab(m, W * 0.78, y, b)], w(36, 26), w(32, 22)


@glyph("yen", "¥")
def _(m):
    c, adv = seat("Y", m)
    x0, x1 = extent(c)
    b, q = w(68, 88, 53, 92), (x1 - x0) * 0.16
    bars = [slab(m, x1 - x0 - 2 * q, y, b) for y in (w(268, 278), w(134, 124, 138, 116))]
    return c + shift(bars, x0 + q), None, adv


@glyph("Euro", "€")
def _(m):
    W, H, V, B = wide(560, 616), m.H, m.V, m.B
    cut = (W, 0, 90)
    c = stroke(cee(m, W, H, V * 1.02, B), soft(m, B), outer(m, B), trim0=cut, trim1=cut)
    b, d = w(68, 88, 53, 92), w(70, 82, 66, 86)
    bars = [slab(m, W * 0.72, H / 2 + s * d, b) for s in (1, -1)]
    return [c] + shift(bars, -w(64, 54)), w(22, 16), w(34, 22)


@glyph("currency", "¤")
def _(m):
    s, t = w(430, 480), w(84, 122, 66, 140)
    y, o = MID - s / 2, w(74, 76)
    c = ring(0, y, s, y + s, t, t * 0.9)
    k = s * 0.5
    for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        c.append(
            bar(
                k + a * (k - o * 0.9),
                y + k + b * (k - o * 0.9),
                k + a * (k + o * 0.8),
                y + k + b * (k + o * 0.8),
                t * 0.9,
            )
        )
    return c, *sides(40, 30)


def circled(m, name, scale):
    D, t = w(776, 812), w(62, 80, 48, 94)
    y = (m.H - D) / 2
    c = ring(0, y, D, y + D, t, t * 0.94)
    i, _ = mini(name, scale, 0.6)
    x0, x1 = extent(i)
    return c + shift(i, D / 2 - (x0 + x1) / 2, m.H / 2 - m.H * scale / 2), *sides(40, 30)


@glyph("copyright", "©")
def _(m):
    return circled(m, "C", 0.56)


@glyph("registered", "®")
def _(m):
    return circled(m, "R", 0.54)


@glyph("trademark", "™")
def _(m):
    t, a = mini("T", 0.52, 0.6)
    n, b = mini("M", 0.52, 0.6)
    return shift(t + shift(n, a + 6), 0, m.H * 0.48), w(20, 14), w(40, 30)


@glyph("ordfeminine", "ª")
def _(m):
    a, _ = mini("a", 0.62, 0.6)
    b = w(58, 80, 46, 92)
    x0, x1 = extent(a)
    return shift(a, 0, m.H - m.X * 0.62) + shift(
        [slab(m, x1 - x0, m.H - m.X * 0.62 - w(104, 112), b)], x0
    ), *sides(34, 26)


@glyph("ordmasculine", "º")
def _(m):
    a, _ = mini("o", 0.62, 0.6)
    b = w(58, 80, 46, 92)
    x0, x1 = extent(a)
    return shift(a, 0, m.H - m.X * 0.62) + shift(
        [slab(m, x1 - x0, m.H - m.X * 0.62 - w(104, 112), b)], x0
    ), *sides(34, 26)


@glyph("uni2116", "№")
def _(m):
    n, a = seat("N", m)
    o, _ = seat("ordmasculine", m)
    c = shift(o, a - w(30, 26))
    return n + c, None, extent(c)[1] + w(40, 30)


@glyph("section", "§")
def _(m):
    W, V, B, O = wide(470, 526), m.V * 0.92, m.B * 0.84, m.O
    top, low = m.H + O, -140
    a, b = w(140, 122, 146, 112), w(430, 450, 424, 460)  # the ring in the middle
    mid = (top + low) / 2
    y0, y1 = mid - (b - a) / 2 - w(20, 24), mid + (b - a) / 2 + w(20, 24)
    q = W * 0.06
    hook_ = stroke(
        [
            N(W * 1.10, top - 150, 90, V * 0.5, "r"),
            N(W * 0.50, top, 180, B, "r"),
            N(q, (top + y1 - B) / 2, -90, V * 0.96, "r"),
            N(W * 0.5, y1 - B, 0, B, "r"),
        ],
        soft(m, B),
        trim0=(W * 0.91, 0, 90),
    )
    c = ring(0, y0, W, y1, V, B)
    return c + [hook_] + mapped([hook_], lambda p: (W, top + low) - p), *sides(44, 32)


@glyph("paragraph", "¶")
def _(m):
    W, H, V = wide(560, 620), m.H, m.V * 0.94
    g = w(74, 62, 78, 56)
    x = W - 2 * V - g
    y = H * 0.44
    c = stroke(
        [
            N(x + V * 0.6, H, 180, (H - y) / 2 + 1, "r"),
            N(x * 0.92, H, 180, (H - y) / 2 + 1, "r"),
            N(0, (H + y) / 2, -90, x * 0.8, "r"),
            N(x * 0.92, y, 0, (H - y) / 2 + 1, "r"),
            N(x + V * 0.6, y, 0, (H - y) / 2 + 1, "r"),
        ]
    )
    b = m.B * 0.9
    return (
        [
            c,
            rect(x, -90, x + V, H, br=m.R * V),
            rect(W - V, -90, W, H, br=m.R * V),
            rect(x, H - b, W - V * 0.5, H),
        ],
        w(40, 28),
        m.ss,
    )


@glyph("dagger", "†")
def _(m):
    W, V, b = w(400, 460), w(98, 146, 76, 172), m.B * 0.94
    y = m.H * 0.70
    return [slab(m, W, y, b), rect(W / 2 - V / 2, -90, W / 2 + V / 2, m.H, tl=m.R * V, br=m.R * V)], *sides(
        38, 28
    )


@glyph("daggerdbl", "‡")
def _(m):
    W, V, b = w(400, 460), w(98, 146, 76, 172), m.B * 0.94
    c = [slab(m, W, m.H * f - 45 * (1 - f), b) for f in (0.72, 0.20)]
    return c + [rect(W / 2 - V / 2, -90, W / 2 + V / 2, m.H, tl=m.R * V, br=m.R * V)], *sides(38, 28)


@glyph("mu", "µμ")
def _(m):
    c, adv = seat("u", m)
    x0 = extent(c)[0]
    return c + [rect(x0, m.D, x0 + m.s, m.X * 0.5, br=m.R * m.s)], None, adv


# ---- arrows ------------------------------------------------------------------------


def arrow(m):
    """Pointing right, centred on the arithmetic signs."""
    W, H = w(740, 820, 720, 870), w(484, 574, 460, 624)
    d, f = w(292, 334, 278, 356), w(78, 96, 64, 104)
    head = shift(chevron(m, d, H, w(130, 166, 104, 182), f), W - d, MID - H / 2)
    b = mb(m) * 1.02
    return head + [rect(0, MID - b / 2, W - f * 0.35, MID + b / 2, bl=m.R * b)], W


@glyph("arrowright", "→")
def _(m):
    return arrow(m)[0], *sides(50, 40)


@glyph("arrowleft", "←")
def _(m):
    return left(arrow(m)[0]), *sides(50, 40)


def upward(m):
    c, W = arrow(m)
    return shift(mapped(c, lambda p: (p - (0, MID))[::-1] * (-1, 1)), 0, 350 - W / 2)


@glyph("arrowup", "↑")
def _(m):
    return upward(m), *sides(50, 40)


@glyph("arrowdown", "↓")
def _(m):
    return flip_y(upward(m), 700), *sides(50, 40)


# ---- small figures -------------------------------------------------------------------

SMALL = 0.62
UPPER = "⁰¹²³⁴⁵⁶⁷⁸⁹"
LOWER = "₀₁₂₃₄₅₆₇₈₉"


def small(name, high):
    def f(m):
        c, adv = mini(name, SMALL)
        y = m.H * (1 - SMALL) if high else 0
        pad = w(8, 6)
        return shift(c, pad, y), None, adv + 2 * pad

    return f


for _n, _u, _l in zip(FIGURES, UPPER, LOWER):
    glyph(_n + ".numr", _u)(small(_n, True))
    glyph(_n + ".dnom", _l)(small(_n, False))


def fraction(a, b):
    def f(m):
        n, x = seat(a + ".numr", m)
        s, y = seat("fraction", m)
        d, z = seat(b + ".dnom", m)
        x += w(-6, 4)
        y += w(-6, 4)
        return n + shift(s, x) + shift(d, x + y), None, x + y + z

    return f


for _name, _ch, _a, _b in (
    ("onequarter", "¼", "one", "four"),
    ("onehalf", "½", "one", "two"),
    ("threequarters", "¾", "three", "four"),
    ("onethird", "⅓", "one", "three"),
    ("twothirds", "⅔", "two", "three"),
):
    glyph(_name, _ch)(fraction(_a, _b))


@glyph("thinspace", "\u2009\u202f\u2006")
def _(m):
    return [], 130, 0


# ---- punctuation raised for capitals ---------------------------------------------------

CASED = {
    "hyphen": 62, "endash": 62, "emdash": 62, "periodcentered": 62, "bullet": 14, "guilsinglleft": 74,
    "guilsinglright": 74, "guillemotleft": 74, "guillemotright": 74, "exclamdown": 164, "questiondown": 164,
    "parenleft": 58, "parenright": 58, "bracketleft": 58, "bracketright": 58, "braceleft": 58, "braceright": 58,
}  # fmt: skip


def raised(name, dy):
    def f(m):
        c, adv = seat(name, m)
        return shift(c, 0, dy), None, adv

    return f


for _n, _dy in CASED.items():
    glyph(_n + ".case")(raised(_n, _dy))
