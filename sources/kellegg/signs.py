"""Signs, marks and the letters beyond A to Z, drawn with the pen of letters.py."""

import math

from geom import V, add, clip, contours, egg, path, poly, rect, stroke, sub
from letters import (
    ASC,
    BX,
    CAP,
    DESC,
    LOW,
    MID,
    OV,
    SL,
    TOP,
    WIDE,
    XH,
    G,
    S,
    a_parts,
    bowl,
    by,
    cross_eggs,
    diag,
    dot,
    e_parts,
    glyph,
    lobe,
    lstem,
    ring,
    shift,
    shoulder,
    stem,
    tick,
    wedge,
)

AXIS = 360  # figures, + - x / and arrows share this middle
BAR, POST = 120, 130  # level and upright strokes of signs


def turned(p, a, cx, cy):
    """A shape turned by a degrees about a point."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    o = V(cx, cy)
    return path(
        *(
            [
                [o + V(c * (q - o)[0] - s * (q - o)[1], s * (q - o)[0] + c * (q - o)[1]) for q in e]
                for e in k
            ]
            for k in contours(p)
        )
    )  # fmt: skip


def sign(name, l, r, f):
    G[name] = (f, l, r)


def level(y, w, h=BAR, x=0):
    return rect(x, y - h / 2, x + w, y + h / 2)


# ---------------------------------------------------------------- mathematics
def plus(y=AXIS, h=480):
    return add(level(y, 480, 124), rect(174, y - h / 2, 306, y + h / 2))


sign("plus", 40, 40, plus)
sign("minus", 40, 40, lambda: level(AXIS, 480, 124))
sign("hyphen.case", 38, 38, lambda: level(AXIS, 290, 122))
sign("equal", 40, 40, lambda: add(level(AXIS + 112, 480, 114), level(AXIS - 112, 480, 114)))  # fmt: skip
sign("plusminus", 40, 40, lambda: add(plus(438, 404), level(110, 480, 114)))
sign("divide", 40, 40, lambda: add(level(AXIS, 480, 116), dot(164, 490, 152, 164), dot(164, 74, 152, 164)))  # fmt: skip
sign("multiply", 34, 34, lambda: turned(shift(plus(), 0, 0, 0.98, 1), 45, 235, AXIS))
sign("logicalnot", 40, 40, lambda: add(level(AXIS + 40, 480), rect(352, 190, 480, 440)))


def chevron(x, y, w, h, t):
    """An angle opening to the right, its arms cut upright."""
    return poly(
        (w, y + h), (x, y + 58), (x, y - 58), (w, y - h), (w, y - h + t),
        (x + 168, y), (w, y + h - t),
    )  # fmt: skip


sign("less", 36, 44, lambda: chevron(0, AXIS, 460, 262, 156))
sign("greater", 44, 36, lambda: shift(chevron(0, AXIS, 460, 262, 156), 460, 0, -1))


@glyph("asciitilde", 36, 36)
def _():
    return stroke(
        [(26, 296, 66, 112), (152, 410, 0, 124), (332, 312, 0, 124), (458, 424, 66, 112)]
    )  # fmt: skip


@glyph("asciicircum", 30, 30)
def _():
    t = by(122, 144, 144)
    return poly(
        (0, 392),
        (t, 392),
        (230, 710 - t),
        (460 - t, 392),
        (460, 392),
        (300, CAP + 10),
        (160, CAP + 10),
    )


@glyph("numbersign", 26, 26)
def _():
    posts = [diag(x, 0, x + 56, CAP, 118, 112) for x in (112, 348)]
    return add(*posts, level(484, 604, 106, 36), level(238, 604, 106, 0))


# ---------------------------------------------------------------- punctuation
sign("quotedbl", 34, 34, lambda: add(G["quotesingle"][0](), shift(G["quotesingle"][0](), by(206, 214, 226))))  # fmt: skip
sign("quotesinglbase", 34, 34, lambda: tick(0, -8))
sign("quotedblbase", 34, 34, lambda: add(tick(0, -8), tick(by(196, 204, 228), -8)))
sign("minute", 24, 20, lambda: poly((62, CAP + 10), (206, CAP + 10), (92, 450), (0, 450)))  # fmt: skip
sign("second", 24, 20, lambda: add(G["minute"][0](), shift(G["minute"][0](), by(196, 206, 222))))  # fmt: skip
sign("ellipsis", 34, 34, lambda: add(dot(), dot(248), dot(496)))
sign("periodcentered", 40, 40, lambda: dot(0, 262))
sign("bullet", 50, 50, lambda: egg(0, 200, 290, 520, 0.42))
sign("endash", 30, 30, lambda: rect(0, 214, 480, 336))
sign("emdash", 30, 30, lambda: rect(0, 214, 880, 336))
sign("underscore", 0, 0, lambda: rect(0, -150, 500, -46))
sign("bar", 70, 70, lambda: rect(0, -140, POST + by(16, 0, 0), CAP + 80))
sign("brokenbar", 70, 70, lambda: add(rect(0, -140, POST + by(16, 0, 0), 200), rect(0, 380, POST + by(16, 0, 0), CAP + 80)))  # fmt: skip
sign("backslash", 22, 18, lambda: shift(diag(0, -90, 236, CAP + 60, 166), 402, 0, -1))
sign("exclamdown", 46, 46, lambda: shift(G["exclam"][0](), 180, XH, -1, -1))
sign("questiondown", 24, 20, lambda: shift(G["question"][0](), 510, XH, -1, -1))


def angle(x=0):
    return poly((x, 285), (x, 245), (x + 146, 84), (x + 288, 84), (x + 146, 265), (x + 288, 446), (x + 146, 446))  # fmt: skip


def angles():
    return add(angle(), angle(by(232, 246, 290)))


sign("guilsinglleft", 32, 34, angle)
sign("guilsinglright", 34, 32, lambda: shift(angle(), 288, 0, -1))
sign("guillemotleft", 32, 34, angles)
sign("guillemotright", 34, 32, lambda: shift(angles(), 288 + by(232, 246, 290), 0, -1))


def paren():
    return stroke([(236, CAP + 66, 222, 116), (80, 292, 270, 160), (236, -138, 318, 122)])  # fmt: skip


def bracket():
    y0, y1 = -124, CAP + 74
    return add(rect(0, y0, 138, y1), rect(0, y1 - 112, 262, y1), rect(0, y0, 262, y0 + 118))  # fmt: skip


def brace():
    up = stroke([(300, CAP + 18, 180, 112), (166, CAP - 96, 270, 136), (166, 440, 270, 136), (30, 302, 180, 110)])  # fmt: skip
    dn = stroke([(30, 298, 0, 110), (166, 160, 270, 138), (166, 32, 270, 140), (300, -68, 0, 116)])  # fmt: skip
    return add(up, dn)


for _n, _f, _w in (("paren", paren, 290), ("bracket", bracket, 262), ("brace", brace, 300)):  # fmt: skip
    sign(_n + "left", 40, 22, _f)
    sign(_n + "right", 22, 40, lambda f=_f, w=_w: shift(f(), w, 0, -1))


@glyph("at", 34, 34)
def _():
    o = sub(egg(0, -150, 830, CAP + 24, 0.42), egg(106, -40, 830 - 106, CAP - 74, 0.42))
    gap = clip(wedge(520, 210, -74, 20), rect(400, -400, 1200, 236))
    a = sub(egg(204, 118, 560, 510, 0.40, 12), egg(322, 214, 474, 414, 0.40, 12))
    tail = stroke([(530, 486, 270, 116), (530, 280, 270, 116), (648, 156, 0, 100), (777, 238, 90, 106)])  # fmt: skip
    return add(sub(o, gap), a, tail)


@glyph("asterisk", 20, 20)
def _():
    petal = poly((160, 520), (240, 520), (262, CAP + 14), (138, CAP + 14))
    return add(*(turned(petal, 72 * i, 200, 528) for i in range(5)))


@glyph("section", 30, 30)
def _():
    """An egg between two hooks."""
    hook = stroke(
        [
            (430, 606, 122, 120),
            (268, CAP + OV - 58, 180, 116),
            (102, 540, 270, 132),
            (190, 420, -44, 116),
        ]
    )
    o = egg(34, 88, 494, 466, 0.46)
    i = egg(164, 192, 364, 368, 0.46)
    return sub(add(o, hook, shift(hook, 528, 554, -1, -1)), i)


@glyph("paragraph", 24, 50)
def _():
    return add(
        egg(0, 268, 480, CAP + 2, 0.5),
        rect(236, -90, 356, CAP),
        rect(446, -90, 566, CAP),
        rect(230, CAP - 116, 566, CAP),
    )


def dagger(*bars):
    return add(
        poly((142, -90), (258, -90), (270, CAP + 14), (130, CAP + 14)),
        *(level(y, 400, 114) for y in bars),
    )


sign("dagger", 26, 26, lambda: dagger(500))
sign("daggerdbl", 26, 26, lambda: dagger(510, 130))


def arrow():
    t = by(152, 180, 180)
    head = poly(
        (318, AXIS + 282),
        (318 + t, AXIS + 282),
        (712, AXIS + 24),
        (712, AXIS - 24),
        (318 + t, AXIS - 282),
        (318, AXIS - 282),
        (712 - t * 1.08, AXIS),
    )
    return add(head, level(AXIS, 600, 124))


for _n, _a in (("right", 0), ("up", 90), ("left", 180), ("down", 270)):
    sign("arrow" + _n, 40, 40, lambda a=_a: turned(arrow(), a, 356, AXIS))
for _n in ("up", "down"):
    G["arrow" + _n] = (lambda f=G["arrow" + _n][0]: shift(f(), -74), 40, 40)


# ---------------------------------------------------------------- money
def ticks(x, y0, y1, w=122, lean=0):
    return add(rect(x, y1 - 60, x + w, y1 + 84), rect(x - lean, y0 - 84, x - lean + w, y0 + 60))  # fmt: skip


sign(
    "dollar",
    30,
    30,
    lambda: add(G["S"][0](), ticks(by(208, 222, 222), 0, CAP, by(150, 122, 122), 8)),
)
sign(
    "cent",
    30,
    24,
    lambda: shift(
        add(G["c"][0](), ticks(by(177, 190, 190), 0, XH, by(142, 116, 116))), 0, 95
    ),
)


@glyph("sterling", 24, 24)
def _():
    o = stroke(
        [
            (482, 580, 124, 142), (326, CAP + OV - 63, 180, 126), (176, 530, 270, 168),
            (188, 300, 270, 160), (110, 96, 236, 140),
        ]
    )  # fmt: skip
    return add(o, rect(0, 0, 526, LOW - 8), rect(20, 300, 420, 410))


@glyph("yen", 4, 4)
def _():
    return add(
        G["Y"][0](),
        rect(96, by(236, 240, 250), 544, by(336, 326, 326)),
        rect(96, by(68, 78, 76), 544, by(168, 164, 150)),
    )


@glyph("Euro", 10, 20)
def _():
    o, _ = ring(640, CAP, 160, TOP, LOW - 8, x0=70)
    i = egg(70 + 164, LOW - 8 - OV, 640 - 124, CAP + OV - TOP)
    body = sub(o, i, wedge(370, 320, -47, 50))
    return add(
        body,
        rect(0, 396, by(440, 440, 396), by(506, 480, 480)),
        rect(0, by(212, 236, 236), 410, 320),
    )


@glyph("currency", 30, 30)
def _():
    o = sub(egg(70, 140, 470, 580, 0.42), egg(188, 254, 352, 472, 0.42))
    arms = [turned(rect(440, 306, 560, 414), a, 270, AXIS) for a in (45, 135, 225, 315)]
    return add(o, *arms)


def disc():
    return sub(
        egg(0, -14, 760, CAP + 14, 0.44),
        egg(
            84 + by(16, 0, 0),
            74 + by(14, 0, 0),
            676 - by(16, 0, 0),
            CAP - 70 - by(14, 0, 0),
            0.44,
        ),
    )


sign("circled", 34, 34, disc)
sign("ordbar", 0, 0, lambda: rect(0, 0, 280, 92))
sign("fraction", -40, -40, lambda: diag(0, 0, 330, CAP, 116))
sign("degree", 30, 30, lambda: sub(egg(0, CAP - 290, 296, CAP + 14, 0.42), egg(88, CAP - 196, 208, CAP - 68, 0.42)))  # fmt: skip


# ---------------------------------------------------------------- letters
sign("dotlessi", 52, 52, lambda: lstem(0, 0, XH))


@glyph("dotlessj", -40, 52)
def _():
    return hooked(110)


def hooked(x, y=XH):
    """The stem of j."""
    c = x + SL / 2
    return stroke(
        [(c, y, 270, SL), (c, 40, 270, SL), (c - 150, DESC - OV + 61, 180, 122), (c - 226, DESC + 60, 168, 118)]
    )  # fmt: skip


@glyph("AE", 8, 34)
def _():
    x = by(490, 506, 566)
    w = x + 490
    out = add(
        poly((0, 0), (x + 40, 0), (x + 40, CAP), (330, CAP)),
        stem(x, 0, CAP),
        rect(x, CAP - TOP, w - 6, CAP),
        rect(x, 300, w - 44, 300 + MID),
        rect(x, 0, w, LOW),
    )
    k = 330 / CAP
    a, b, t = 104, 208, min((x - 200 - 30) / k, CAP - TOP - 4)
    return sub(
        out,
        poly((190, 0), (x - 8, 0), (x - 6, a), (190 + a * k + 6, a)),
        poly((200 + b * k, b), (x - 2, b), (x - 1, t), (200 + t * k, t)),
    )


@glyph("OE", 34, 34)
def _():
    x = by(456, 470, 500)
    w = x + 500
    out = add(
        egg(0, 0, 660, CAP, WIDE),
        stem(x, 0, CAP, S, 4),
        rect(330, CAP - TOP, w - 6, CAP),
        rect(x, 300, w - 44, 300 + MID),
        rect(330, 0, w, LOW),
    )
    right = rect(x + S - 2, 300 + MID, 700, CAP - TOP), rect(x + S - 2, LOW, 700, 300)
    hole = egg(S, LOW, x + 4, CAP - TOP - 2, WIDE)
    return sub(out, hole, *right)


@glyph("ae", 22, 24)
def _():
    d = 322
    a, hole = a_parts(320)
    e, inner, gap, bar = e_parts()
    cut = add(shift(inner, d), shift(gap, d))
    return add(sub(a, hole, cut), shift(add(sub(e, inner, gap), bar), d))


@glyph("oe", 28, 24)
def _():
    d = 366
    o, i = ring(514, XH, 146, 116, 130)
    e, inner, gap, bar = e_parts()
    left = sub(o, i, shift(inner, d), shift(gap, d))
    return add(left, sub(shift(add(sub(e, inner, gap), bar), d), i))


@glyph("Eth", 20, 34)
def _():
    return add(shift(G["D"][0](), 60), level(364, 384, 116))


@glyph("eth", 28, 30)
def _():
    o = egg(0, -OV, 520, 470, 0.42)
    i = egg(148, 118, 520 - 146, 470 - 112, 0.42)
    arm = stroke(
        [(130, ASC - 14, -14, 112), (340, 610, -50, 130), (437, 236, 270, 148)]
    )
    half = by(42, 38, 30)
    bar = turned(rect(140, 640 - half, 540, 640 + half), 24, 340, 640)
    return sub(add(o, arm, bar), i)


@glyph("Thorn", 62, 24)
def _():
    out = add(stem(0, 0, CAP), lobe(0, 570, 116, 604, 0.45, 250))
    return sub(out, lobe(S, 570 - 164, 116 + 122, 604 - TOP, 0.44, S + 70, r=46))


@glyph("thorn", 52, 28)
def _():
    o, i = bowl(-1)
    return sub(add(shift(o, BX), lstem(0, DESC, ASC)), shift(i, BX))


def sharp(top, w, s, y):
    """Sharp s: a stem, a hook over the top, and two bowls that meet as in 3."""
    c, m = s / 2, w * 0.56
    up = stroke(
        [
            (c, 0, 90, s + 6),
            (c, y + 100, 90, s),
            (w * 0.5, top + OV - 60, 0, 120),
            (w - 100, y + 110, 270, s * 0.92),
            (w * 0.64, y, 180, 110),
            (m, y, 180, 110),
        ]
    )
    dn = stroke(
        [
            (m, y - 4, 0, 110),
            (w * 0.64, y - 4, 0, 112),
            (w - s * 0.52, 208, 270, s * 1.04),
            (w * 0.62, -OV + 65, 180, 130),
            (w * 0.44, 72, 158, 126),
        ]
    )
    return add(up, dn)


sign("germandbls", 52, 28, lambda: sharp(ASC, 560, SL, 452))
sign("uni1E9E", 62, 30, lambda: sharp(CAP, 640, S, 430))


@glyph("Eng", 60, 56)
def _():
    k = CAP / XH
    arch = shift(shoulder(0, 528, XH + OV, 148, by(94, 106, 106)), 0, 0, 1.12, k)
    s = 148 * 1.12
    c = 528 * 1.12 - s / 2
    tail = stroke(
        [
            (c, 262 * k, 270, s),
            (c, 20, 270, s),
            (c - 150, -150, 180, 126),
            (c - 236, -128, 166, 120),
        ]
    )
    return add(stem(0, 0, CAP, s), clip(arch, rect(0, 260 * k, 900, 900)), tail)


@glyph("eng", 52, 46)
def _():
    n = clip(shoulder(0, 488), rect(0, 260, 900, 900))
    return add(lstem(0, 0, XH, open="tr"), n, hooked(488 - SL, 262))


sign("kgreenlandic", 52, 4, lambda: G["k"][0](XH))


@glyph("longs", 14, 0)
def _():
    c = 70 + SL / 2
    hook = stroke([(c, 0, 90, SL + 6), (c, 520, 90, SL), (c + 172, ASC + OV - 60, 0, 120), (c + 236, ASC - 58, -12, 116)])  # fmt: skip
    return add(hook, rect(0, XH - 112, 180, XH - 4))


@glyph("mu", 52, 52)
def _():
    return add(G["u"][0](), lstem(0, DESC, 300))


# ---------------------------------------------------------------- strokes and tails
def struck(x, y, w, a, h=96):
    return turned(rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), a, x, y)


sign(
    "dcroat",
    28,
    20,
    lambda: add(G["d"][0](), rect(236, by(602, 606, 626), 610, by(692, 684, 682))),
)


def H_low():
    """H with its bar lowered, to leave room for a second one."""
    y = by(296, 270, 250)
    return add(
        stem(0, 0, CAP), stem(440, 0, CAP), rect(80, y, 520, y + by(128, 118, 100))
    )


sign(
    "Hbar",
    34,
    34,
    lambda: add(shift(H_low(), 34), rect(0, by(504, 520, 552), 680, by(602, 610, 622))),
)
sign(
    "hbar",
    14,
    46,
    lambda: add(
        shift(G["h"][0](), 38), rect(0, by(602, 606, 626), 330, by(692, 684, 682))
    ),
)
sign("Lslash", 14, 16, lambda: add(shift(G["L"][0](), 62), struck(150, 380, by(350, 380, 420), 30, 108)))  # fmt: skip
sign("lslash", 4, 4, lambda: add(shift(G["l"][0](), 74), struck(149, 392, by(320, 350, 390), 30, 104)))  # fmt: skip
sign("Tbar", 14, 14, lambda: add(G["T"][0](), rect(98, 292, 472, 396)))
sign(
    "tbar",
    12,
    18,
    lambda: add(G["t"][0](), rect(0, by(238, 238, 238), 320, by(330, 322, 312))),
)


def slashed(x1, h, sw, top, w, d):
    o, i = ring(x1, h, sw, top, LOW if h == CAP else 130)
    bar = diag(24, -d, x1 - 24 - w, h + d, w)
    return add(sub(o, i), bar)


sign("Oslash", 34, 34, lambda: slashed(670, CAP, S, TOP + 6, by(150, 108, 108), 60))
sign("oslash", 28, 28, lambda: slashed(514, XH, 146, 116, by(138, 98, 72), 60))


def cedilla(x, y=0):
    """A tail under the letter; x is the middle of the letter's foot."""
    t = by(26, 0, 0)
    return stroke(
        [
            (x - 10, y + 40, 276, 94 + t),
            (x + 44, y - 116, 270, 104 + t),
            (x - 36, y - 188, 180, 92 + t),
            (x - 104, y - 172, 168, 88 + t),
        ]
    )


def ogonek(x, y=0):
    """A tail that opens to the right from the foot at x."""
    t = by(26, 0, 0)
    return stroke([(x, y + 40, 236, 92 + t), (x - 66, y - 92, 270, 106 + t), (x + 12, y - 178, 0, 92 + t), (x + 66, y - 172, 8, 88 + t)])  # fmt: skip


for _n, _x in (("C", 330), ("S", 270), ("T", 285), ("c", 250), ("s", 214), ("t", 262)):
    _, _l, _r = G[_n]
    sign(_n + "cedilla", _l, _r, lambda n=_n, x=_x: add(G[n][0](), cedilla(x)))
for _n, _x in (("A", 606), ("E", 420), ("I", 112), ("U", 350), ("a", 424), ("e", 316), ("i", 82), ("u", 430)):  # fmt: skip
    _, _l, _r = G[_n]
    sign(_n + "ogonek", _l, _r, lambda n=_n, x=_x: add(G[n][0](), ogonek(x)))


# ---------------------------------------------------------------- marks, on y = 0
def marks(low):
    """Every mark in two cuts: over lowercase, and flatter over capitals."""
    h = 158 if low else 132
    k = h / 158
    bar = 100 if low else 96

    def hat(d):
        w, t = 330, by(134, 124, 100) * k
        p = poly((0, 0), (118, 0), (w / 2, h - t * 0.56), (w - 118, 0), (w, 0), (w / 2 + 62, h), (w / 2 - 62, h))  # fmt: skip
        return p if d > 0 else shift(p, 0, h, 1, -1)

    def slant(x=0, w=120):
        return poly((x, 0), (x + w * 0.86, 0), (x + 92 + w * 1.12, h), (x + 92, h))

    def bow():
        o = egg(0, 0, 320, h * 2.1, 0.5)
        t = by(98, 94, 78)
        i = egg(t, by(bar, 88, 66) * k, 320 - t, h * 2.1, 0.5)
        return clip(sub(o, i), rect(-9, -9, 400, h))

    return dict(
        grave=lambda: shift(slant(), 226, 0, -1),
        acute=slant,
        circumflex=lambda: hat(1),
        caron=lambda: hat(-1),
        tilde=lambda: stroke(
            [
                (22, 34 * k, 62, 88),
                (112, 102 * k, 0, 98 * k),
                (238, 54 * k, 0, 98 * k),
                (328, 124 * k, 62, 88),
            ]
        ),  # fmt: skip
        macron=lambda: rect(0, 20, 320, 20 + bar),
        breve=bow,
        dotaccent=lambda: egg(0, 0, 160, h + 6, 0.42),
        dieresis=lambda: add(
            egg(0, 0, 142, h, 0.42),
            egg(by(196, 200, 216), 0, by(338, 342, 358), h, 0.42),
        ),
        ring=lambda: sub(
            egg(0, -8, 236, 210 * k**0.5, 0.44),
            egg(
                by(76, 72, 56),
                by(56, 52, 44),
                236 - by(76, 72, 56),
                210 * k**0.5 - by(62, 58, 50),
                0.44,
            ),
        ),  # fmt: skip
        hungarumlaut=lambda: add(slant(0, 104), slant(by(176, 182, 204), 104)),
    )


for _low, _end in ((True, "comb"), (False, ".cap")):
    for _n, _f in marks(_low).items():
        sign(_n + _end, 0, 0, _f)
sign(
    "commaaccentcomb",
    0,
    0,
    lambda: shift(
        tick(0, 0, by(40, 78, 78), by(80, 62, 56)), 0, by(-164, -204, -228), 0.88, 0.88
    ),
)
sign("turnedcommacomb", 0, 0, lambda: shift(tick(0, 0), 176, by(184, 200, 214), -1, -1))
sign("caronslit", 0, 0, lambda: poly((0, 560), (96, 560), (196, ASC), (52, ASC)))
sign(
    "cedillacomb",
    0,
    0,
    lambda: shift(clip(cedilla(120), rect(-90, -400, 400, 0)), 0, 0, 1, by(0.9, 1, 1)),
)
sign("ogonekcomb", 0, 0, lambda: clip(ogonek(120), rect(-50, -400, 400, 0)))


# ---------------------------------------------------------------- special titles
def pair(a, b, d):
    return add(G[a][0](), shift(G[b][0](), d))


@glyph("O.yolk", 34, 34)
def _():
    o, i = ring(670, CAP, by(150, 128, 128), 104, 112)
    return add(sub(o, i), egg(226, 176, 444, 452, 0.44))


sign("O_O", 34, 34, lambda: cross_eggs(670, 512))
sign("T_T", 14, 14, lambda: pair("T", "T", 540))
sign("L_L", 62, 16, lambda: pair("L", "L", 400))


# ---------------------------------------------------------------- joins of f and t
def eff(x, long=False):
    """f with its hook held short, so that a letter can stand close to it."""
    c = x + 70 + SL / 2
    r = 130 if not long else 160
    return stroke([(c, 0, 90, SL + 6), (c, 540, 90, SL), (c + r, ASC + OV - 60, 0, 120), (c + r + 46, ASC - 54, -8, 118)])  # fmt: skip


def joined(second, x=0):
    """f, or ff, and a letter on one bar."""
    n = 330
    parts = [eff(x)]
    if len(second) == 2:
        parts.append(eff(x + n))
        x += n
    end = second[-1]
    s = x + 70 + by(306, 312, 330)
    if end == "f":
        parts = [eff(0), eff(n, True)]
        return add(*parts, rect(0, XH - 112, n + 336, XH - 4))
    if end == "i":
        parts += [lstem(s, 0, XH), egg(s - 10, XH + 62, s + SL + 10, XH + 256)]
    else:
        parts.append(lstem(s, 0, ASC))
    return add(*parts, rect(0, XH - 112, s + 40, XH - 4))


sign("f_f", 14, 6, lambda: joined("f"))
sign("f_i", 14, 52, lambda: joined("i"))
sign("f_l", 14, 52, lambda: joined("l"))
sign("f_f_i", 14, 52, lambda: joined("fi"))
sign("f_f_l", 14, 52, lambda: joined("fl"))
sign("t_t", 12, 18, lambda: add(G["t"][0](), shift(G["t"][0](), by(300, 302, 318))))
