"""Accents, accented letters and the other letters of European Latin."""

import unicodedata

from fontTools.agl import UV2AGL

from glyphs import (
    CR,
    GLYPHS,
    M,
    arch,
    bowl,
    corner,
    cstem,
    ex,
    extent,
    glyph,
    kay,
    lobe,
    outer,
    seat,
    soft,
    stem,
    vee,
    w,
    wide,
)
from pen import N, bar, ellipse, mapped, poly, rect, ring, shift, stroke, turn

# ---- marks: bottom on 0, middle on 0; cap is the flatter kind for capitals ----


def flip_x(cs):
    return mapped(cs, lambda p: p * (-1, 1), True)


def flip_y(cs, h):
    return mapped(cs, lambda p: p * (1, -1) + (0, h), True)


def tall(cap):
    return w(134, 148, 132, 156) if cap else w(156, 170, 152, 180)


def acute(m, cap=False):
    h, t = tall(cap), w(106, 158, 82, 186)
    a, run = t * 0.74, w(76, 84)
    x = (a + run) / 2 + (t - a) / 2
    return [poly((-x, 0), (a - x, 0), (run + t - x, h), (run - x, h, m.R * t * 0.7))]


def grave(m, cap=False):
    h, t = tall(cap), w(106, 158, 82, 186)
    a, run = t * 0.74, w(76, 84)
    x = (a + run) / 2 + (t - a) / 2
    return [poly((x - a, 0), (x, 0), (x - run, h), (x - run - t, h, m.R * t * 0.7))]


def caron(m, cap=False):
    W, h, hw = w(312, 372, 286, 416), tall(cap), w(94, 122, 75, 130)
    return shift([vee(W, h, hw, w(84, 96, 68, 98), m.R * hw * 0.7)], -W / 2)


def circumflex(m, cap=False):
    return flip_x(flip_y(caron(m, cap), tall(cap)))


def tilde(m, cap=False, W=None, h=None, b=None):
    W, h = W or w(330, 384, 306, 420), h or w(132, 160, 118, 176)
    b = b or w(68, 90, 54, 98)
    v = b * 1.1
    c = stroke(
        [
            N(0, h * 0.12, 82, v, "l"),
            N(W * 0.29, h, 0, b, "l"),
            N(W * 0.5, h * 0.5, -24, b * 1.04, "c", k=0.6),
            N(W * 0.71, 0, 0, b, "r", k=0.6),
            N(W, h * 0.88, 82, v, "r"),
        ],
        (m.R * v * 0.8, 0),
        (m.R * v * 0.8, 0),
        cut0=0,
        cut1=0,
    )
    return shift([c], -W / 2)


def dotaccent(m, cap=False):
    d = w(116, 166, 88, 184)
    return [ellipse(-d / 2, 0, d / 2, d, 0.76)]


def dieresis(m, cap=False):
    d, g = w(108, 148, 84, 164), w(66, 58)
    return [ellipse(x, 0, x + d, d, 0.76) for x in (-g / 2 - d, g / 2)]


def macron(m, cap=False):
    W, b = w(300, 350, 280, 390), w(76, 104, 60, 116)
    return [rect(-W / 2, 0, W / 2, b, bl=m.R * b, tr=m.R * b)]


def breve(m, cap=False):
    W, h, v, b = w(306, 366, 282, 406), tall(cap) * 0.94, w(74, 98, 59, 104), w(66, 80, 53, 82)
    c = stroke(
        [
            N(0, h, -90, v, "r"),
            N(0, h * 0.86, -90, v, "r"),
            N(W / 2, 0, 0, b, "r"),
            N(W, h * 0.86, 90, v, "r"),
            N(W, h, 90, v, "r"),
        ],
        (m.R * v, 0),
        (m.R * v, 0),
    )
    return shift([c], -W / 2)


def ringmark(m, cap=False):
    d, h, t = w(206, 262, 188, 288), w(188, 202, 176, 206), w(58, 74, 46, 74)
    return ring(-d / 2, 0, d / 2, h, t, t * 0.92)


def hungarumlaut(m, cap=False):
    d = w(74, 100, 64, 116)
    return shift(acute(m, cap), -d) + shift(acute(m, cap), d)


def cedilla(m, cap=False):
    t, b = w(74, 96, 60, 104), w(54, 64, 46, 66)
    W, low = w(116, 138, 106, 150), -238
    top = w(-62, -52, -68, -46)
    c = stroke(
        [
            N(-t / 2, top, 0, b, "l"),
            N(t * 0.1, top, 0, b, "l"),
            N(W, (top + low) / 2, -90, t, "c"),
            N(t * 0.1, low, 180, b, "l"),
            N(-W * 0.72, low, 180, b, "l"),
        ],
        r1=soft(m, b),
    )
    return shift([c, rect(-t / 2, top - b, t / 2, 30)], -t * 0.2)


def commaaccent(m, cap=False):
    a, b, h = w(104, 152, 80, 172), w(60, 88, 46, 100), w(158, 166, 154, 168)
    top = w(-72, -66, -76, -62)
    return [poly((-a * 0.62, top - h), (b - a * 0.62, top - h), (a / 2, top), (-a / 2, top, m.R * a * 0.8))]


def commaturned(m, cap=False):
    c = commaaccent(m)
    h = w(158, 166, 154, 168)
    return shift(turn(c, 0, 0), 0, -w(72, 66, 76, 62)) if h else c


def ogonek(m, cap=False):
    t, b = w(74, 96, 58, 106), w(56, 66, 46, 68)
    x, low = -w(104, 124, 94, 134), -238
    c = stroke(
        [
            N(-t * 0.05, 40, 226, t * 1.15, "c"),
            N(x, -118, -90, t, "r", k=0.6),
            N(x + w(110, 130), low, 0, b, "r"),
            N(x + w(158, 184), low, 0, b, "r"),
        ],
        r1=soft(m, b),
    )
    return [c]


def caronalt(m, cap=False):
    """The caron beside d, l, L and t: a slim apostrophe, left edge on 0."""
    a, b, h = w(96, 142, 74, 160), w(56, 82, 44, 92), w(232, 244)
    return [poly((0, -h), (b, -h), (a * 1.1, 0), (a * 0.1, 0, m.R * a * 0.8))]


MARKS = {
    0x300: ("grave", grave),
    0x301: ("acute", acute),
    0x302: ("circumflex", circumflex),
    0x303: ("tilde", tilde),
    0x304: ("macron", macron),
    0x306: ("breve", breve),
    0x307: ("dotaccent", dotaccent),
    0x308: ("dieresis", dieresis),
    0x30A: ("ring", ringmark),
    0x30B: ("hungarumlaut", hungarumlaut),
    0x30C: ("caron", caron),
    0x326: ("commaaccent", commaaccent),
    0x327: ("cedilla", cedilla),
    0x328: ("ogonek", ogonek),
}
BELOW = (0x326, 0x327, 0x328)
SPACING = dict(
    zip(
        "`´ˆ˜¯˘˙¨˚˝ˇ¸˛",
        [0x300, 0x301, 0x302, 0x303, 0x304, 0x306, 0x307, 0x308, 0x30A, 0x30B, 0x30C, 0x327, 0x328],
    )
)


def gap(cap):
    return w(64, 66, 64, 70) if cap else w(66, 54, 68, 48)


def top_of(m, name):
    if name in ("dotlessi", "dotlessj") or name in "acegmnopqrsuvwxyz":
        return m.X
    return {"t": m.X + 142}.get(name, m.A if name in "bdfhkl" else m.H)


STEMS = {"l": 0.5, "h": 0.5, "k": 0.5, "L": 0.5, "b": 0.5}


def anchors(m, name):
    """Where marks sit on a letter: over, under and the ogonek."""
    c, adv = seat(name, m)
    x0, x1 = extent(c)
    mid = (x0 + x1) / 2
    up = mid
    if name in STEMS:
        up = x0 + (m.V if name == "L" else m.s) / 2
    if name in ("dotlessj", "J"):
        up = x1 - (m.V if name == "J" else m.s) / 2
    if name == "d":
        up = x1 - m.s / 2
    if name in "EF":
        up = mid + m.V * 0.1
    down = {"t": x0 + (x1 - x0) * 0.62, "P": x0 + m.V / 2, "p": x0 + m.s / 2, "q": x1 - m.s / 2}.get(
        name, mid
    )
    if name in ("r", "f"):
        down = x0 + (m.s / 2 if name == "r" else w(92, 88) + m.s / 2)
    side = x1 - w(52, 78, 42, 92)
    if name in ("e", "o", "O", "U", "C", "c"):
        side = x0 + (x1 - x0) * w(0.66, 0.68)
    if name in ("dotlessi", "i", "I"):
        side = mid + (m.V if name == "I" else m.s) / 2 - w(30, 44, 24, 48)
    if name == "E":
        side = x1 - w(90, 110)
    return {"over": (up, top_of(m, name)), "under": (down, 0), "ogonek": (side, 0)}


def compose(base, code):
    def f(m):
        c, adv = seat(base, m)
        x0, x1 = extent(c)
        a = anchors(m, base)
        cap = a["over"][1] > m.X
        if code == "alt":
            extra = shift(
                caronalt(m),
                x1 + w(34, 36) if base != "L" else x0 + m.V + w(60, 52),
                m.A if base != "L" else m.H,
            )
            if base == "t":
                short = mapped(caronalt(m), lambda p: p * (1, 0.8))
                extra = shift(short, x0 + w(92, 88) + m.s + w(62, 66), m.A + 74)
            right = extent(extra)[1]
            return c + extra, None, max(adv, right + w(14, 8))
        if code == "turned":
            return c + shift(commaturned(m), a["over"][0], m.X + w(66, 52)), None, adv
        x, y = a["ogonek" if code == 0x328 else "under" if code in BELOW else "over"]
        mark = MARKS[code][1](m, cap)
        thin = base in ("dotlessi", "dotlessj", "I")
        if thin and code == 0x308:
            mark = [shift([d], s * w(12, 10, 12, 4))[0] for d, s in zip(mark, (1, -1))]
        elif thin and code in (0x302, 0x303, 0x304, 0x306, 0x30C):
            mark = mapped(mark, lambda p: p * (0.8, 1))
        extra = shift(mark, x, 0 if code in BELOW else y + gap(cap))
        if code == 0x328 and base in ("i", "I"):
            # square off the foot so that the hook leaves it in one curve
            wide_ = m.V if base == "I" else m.s
            x9 = a["over"][0] + wide_ / 2
            extra.append(rect(x9 - wide_, 0, x9, wide_ * 0.7))
        # a wide mark on a narrow letter keeps clear of the neighbours
        if base in ("dotlessi", "dotlessj", "I", "l", "J"):
            lo, hi = extent(extra)
            pad = w(30, 26)
            left = max(0, pad - lo)
            right = max(0, hi + pad - adv) if code != 0x328 else 0
            return shift(c + extra, left), None, adv + left + right
        return c + extra, None, adv

    return f


def agl(code):
    return UV2AGL.get(code, f"uni{code:04X}")


BASE = {}  # composite glyph: its letter, for kerning
CODES = (
    list(range(0xC0, 0x180)) + [0x218, 0x219, 0x21A, 0x21B] + list(range(0x1E80, 0x1E86)) + [0x1EF2, 0x1EF3]
)
COMMA = "ĢĶĻŅŖķļņŗŢţ"


def compose_all():
    for code in CODES:
        ch = chr(code)
        parts = unicodedata.normalize("NFD", ch)
        if len(parts) != 2 or unicodedata.decomposition(ch).startswith("<"):
            continue
        letter, mark = parts[0], ord(parts[1])
        base = {"i": "dotlessi", "j": "dotlessj"}.get(letter, letter)
        if ch == "į":
            base = "i"
        if mark == 0x30C and letter in "dlLt":
            mark = "alt"
        elif ch in COMMA:
            mark = 0x326
        elif ch == "ģ":
            mark = "turned"
        name = agl(code)
        BASE[name] = letter
        glyph(name, ch)(compose(base, mark))


def spacing_mark(code):
    def f(m):
        c = MARKS[code][1](m)
        return shift(c, 0, 0 if code in BELOW else m.X + gap(False)), w(40, 30), w(40, 30)

    return f


def combining_mark(code):
    def f(m):
        return shift(MARKS[code][1](m), 0, 0 if code in BELOW else m.X + gap(False)), None, 0

    return f


# ---- letters of their own --------------------------------------------------


@glyph("AE", "Æ")
def _(m):
    W, H, V, B = wide(900, 1000), m.H, m.V, m.B
    x = W * w(0.455, 0.465)
    hw = w(112, 174, 85, 212)
    y, b = H * 0.52, B * 0.96
    top = x + V * 0.2
    lean = (top - 0) / H
    ya = w(156, 122)
    c = [
        rect(x, 0, x + V, H),
        rect(top, H - B, W * 0.985, H, tr=m.R * B),
        rect(x + V * 0.5, 0, W, B, tr=m.R * B),
        rect(x + V * 0.5, y - b / 2, W * 0.94, y + b / 2, tr=m.R * B),
        poly((0, 0), (hw, 0, m.R * V * 0.9), (top + hw, H), (top, H)),
        rect(ya * lean + hw * 0.5, ya, x + V * 0.5, ya + B * 0.95),
    ]
    return c, m.sd, w(34, 24)


@glyph("OE", "Œ")
def _(m):
    W, H, V, B = wide(946, 1040), m.H, m.V, m.B
    x = W * w(0.47, 0.475)
    y, b = H * 0.52, B * 0.96
    R = x + V * 0.5
    c = [
        stroke(
            [
                N(R, H, 180, B, "r"),
                N(x * 0.8, H, 180, B, "r"),
                N(0, H / 2, -90, V * 1.03, "r"),
                N(x * 0.8, 0, 0, B, "r"),
                N(R, 0, 0, B, "r"),
            ]
        ),
        rect(x, 0, x + V, H),
        rect(R, H - B, W * 0.985, H, tr=m.R * B),
        rect(R, 0, W, B, tr=m.R * B),
        rect(R, y - b / 2, W * 0.94, y + b / 2, tr=m.R * B),
    ]
    return c, m.sr, w(34, 24)


def pair(m, left, right, overlap):
    a, _ = seat(left, m)
    b, _ = seat(right, m)
    x0, x1 = extent(a)
    y0, _ = extent(b)
    return shift(a, -x0), shift(b, x1 - x0 - y0 - overlap)


@glyph("oe", "œ")
def _(m):
    a, b = pair(m, "o", "e", m.s * 1.03)
    return a + b, m.sr, w(34, 22)


@glyph("ae", "æ")
def _(m):
    W, X, s, b = wide(470, 520), m.X, m.s, m.b
    _, e = pair(m, "o", "e", 0)
    e = shift(e, W - s - extent(e)[0])
    top = stroke(
        [
            N(-W * 0.2, X * 0.5, 90, s * 0.5, "l"),
            N(W * 0.5, X + m.O, 0, b, "l"),
            N(W, X * 0.62, -90, s + 10, "l"),
            N(W, X * 0.45, -90, s + 10, "l"),
        ],
        r0=outer(m, b),
        trim0=(W * 0.09, 0, 90),
    )
    low = stroke(
        [
            N(W - s * 0.6, X * 0.605, 173, b * w(0.92, 0.92, 0.92, 0.83), "r"),
            N(0, X * 0.275, -90, s * 0.98, "r"),
            N(W * 0.43, -m.O, 0, b, "r"),
            N(W, X * 0.40, 90, s + 10, "r"),
        ]
    )
    return [top, low] + e, w(38, 28), w(34, 22)


def slashed(m, name, reach):
    c, adv = seat(name, m)
    x0, x1 = extent(c)
    top = m.H if name == "O" else m.X
    d = reach
    c += [bar(x0 + w(20, 14), -d, x1 - w(20, 14), top + d, w(74, 96, 58, 104), 0, 0)]
    pad = w(6, 24)
    return shift(c, pad), None, adv + 2 * pad


@glyph("Oslash", "Ø")
def _(m):
    return slashed(m, "O", w(44, 50))


@glyph("oslash", "ø")
def _(m):
    return slashed(m, "o", w(48, 54))


@glyph("Eth", "ÐĐ")
def _(m):
    c, adv = seat("D", m)
    x0, x1 = extent(c)
    y, b = m.H * 0.52, m.B * 0.94
    d = w(84, 80)
    c += [rect(x0 - d, y - b / 2, x0 + (x1 - x0) * 0.52, y + b / 2, bl=m.R * b, tr=m.R * b)]
    return shift(c, d * 0.7), None, adv + d * 0.7


def crossed(m, name, y, left, right, b):
    c, adv = seat(name, m)
    x0, x1 = extent(c)
    c += [rect(x0 - left, y - b / 2, x0 + right, y + b / 2, bl=m.R * b, tr=m.R * b)]
    return shift(c, left * 0.5), None, adv + left * 0.5


@glyph("dcroat", "đ")
def _(m):
    c, adv = seat("d", m)
    x1 = extent(c)[1]
    y, b = m.X + w(100, 104), w(66, 76, 54, 74)
    c += [rect(x1 - m.s - w(186, 196), y - b / 2, x1 + w(62, 66), y + b / 2, bl=m.R * b, tr=m.R * b)]
    return c, None, adv + w(22, 38)


@glyph("hbar", "ħ")
def _(m):
    return crossed(m, "h", m.X + w(100, 104), w(66, 70), m.s + w(186, 196), w(66, 76, 54, 74))


@glyph("Hbar", "Ħ")
def _(m):
    c, adv = seat("H", m)
    x0, x1 = extent(c)
    y, b = m.H * w(0.765, 0.785), m.B * w(0.86, 0.76, 0.86, 0.64)
    return c + [rect(x0 - w(56, 44), y - b / 2, x1 + w(56, 44), y + b / 2, bl=m.R * b, tr=m.R * b)], None, adv


@glyph("tbar", "ŧ")
def _(m):
    c, adv = seat("t", m)
    x0, x1 = extent(c)
    b = w(70, 80, 56, 76)
    y = w(270, 262)
    return c + [rect(x0 + 6, y - b / 2, x0 + w(320, 360), y + b / 2, bl=m.R * b, tr=m.R * b)], None, adv


@glyph("Tbar", "Ŧ")
def _(m):
    c, adv = seat("T", m)
    x0, x1 = extent(c)
    q, b = (x1 - x0) * 0.17, m.B * 0.9
    y = m.H * 0.42
    return c + [rect(x0 + q, y - b / 2, x1 - q, y + b / 2, bl=m.R * b, tr=m.R * b)], None, adv


def barred_l(m, name, x, y, reach):
    c, adv = seat(name, m)
    x0 = extent(c)[0]
    t = w(76, 100, 60, 110)
    x = x0 + x
    rise = reach * 0.62
    c += [bar(x - reach, y - rise, x + reach, y + rise, t, 90, 90)]
    out = max(0, reach - (x - 0) + 14)
    return shift(c, out), None, adv + out


@glyph("lslash", "ł")
def _(m):
    return barred_l(m, "l", m.s / 2, m.A * 0.53, w(136, 158))


@glyph("Lslash", "Ł")
def _(m):
    return barred_l(m, "L", m.V * 0.75, m.H * 0.5, w(168, 190))


@glyph("Thorn", "Þ")
def _(m):
    W, H = wide(526, 582), m.H
    c = [cstem(m, 0), lobe(m, m.V, W, H * 0.17, H * w(0.80, 0.815), m.B, m.V, cx=0.42)]
    return c, m.ss + 11, w(38, 26)


@glyph("thorn", "þ")
def _(m):
    W = wide(506, 556)
    return [stem(m, 0, m.D, m.A), bowl(m, W)], m.ss, m.sr


@glyph("eth", "ð")
def _(m):
    W, X, s, b = wide(530, 576), m.X, m.s, m.b
    y = X * w(0.94, 0.95)
    c = ring(0, -m.O, W, y, s * 1.03, b)
    c.append(
        stroke(
            [
                N(W, X * 0.44, 90, s * 1.03, "r"),
                N(W, X * 0.62, 90, s * 1.03, "r"),
                N(W * 0.20, m.A, 164, b, "r", k=0.62),
            ],
            r1=(0, m.R * b),
            cut1=90,
        )
    )
    t = w(70, 88, 56, 92)
    c.append(bar(W * 0.26, m.A - w(166, 176), W * 0.94, m.A - w(26, 16), t, 90, 90))
    return c, m.sr, m.sr


def sharp(m, W, top, s, b, waist):
    """German sharp s: an open B on one stem."""
    y, h = waist, b * 0.95
    up = stroke(
        [
            N(0, 0, 90, s, "l"),
            N(0, top * 0.68, 90, s, "l"),
            N(W * 0.46, top + m.O * 0.6, 0, b, "l"),
            N(W * 0.92, (top + y) / 2 + h * 0.2, -90, s * 0.97, "l"),
            N(W * 0.56, y - h / 2, 180, h, "l"),
            N(W * 0.44, y - h / 2, 180, h, "l"),
        ],
        soft(m, s),
        soft(m, h),
    )
    lo = stroke(
        [
            N(W * 0.44, y + h / 2, 0, h, "l"),
            N(W * 0.56, y + h / 2, 0, h, "l"),
            N(W, y * 0.5, -90, s, "l"),
            N(W * 0.54, -m.O, 180, b, "l"),
            N(W * 0.40, -m.O, 180, b, "l"),
        ],
        soft(m, h),
        soft(m, b),
    )
    return [up, lo]


@glyph("germandbls", "ß")
def _(m):
    return sharp(m, wide(546, 604), m.A, m.s, m.b, m.A * 0.54), m.ss, w(40, 30)


@glyph("uni1E9E", "ẞ")
def _(m):
    return sharp(m, wide(628, 690), m.H, m.V, m.B, m.H * 0.53), m.ss + 6, w(44, 32)


def hook(m, x, y, s, b, low, reach):
    return stroke(
        [
            N(x, y, -90, s, "l"),
            N(x, low + w(190, 200), -90, s, "l"),
            N(x - w(190, 236), low, 180, b, "l"),
            N(x - reach, low, 180, b, "l"),
        ],
        r1=soft(m, b),
    )


@glyph("eng", "ŋ")
def _(m):
    W = wide(474, 522)
    c = [stem(m, 0, 0, m.X), arch(m, 0, W, foot=False, y0=60)]
    return c + [hook(m, W, 80, m.s, m.b, m.D, w(240, 290))], m.ss, m.ss - 6


@glyph("Eng", "Ŋ")
def _(m):
    c, adv = seat("N", m)
    x1 = extent(c)[1]
    return c + [hook(m, x1, 80, m.V, m.B * 0.92, -190, w(250, 300))], None, adv


@glyph("kgreenlandic", "ĸ")
def _(m):
    W = wide(452, 516)
    c = kay(m, W, m.X, m.s, w(114, 166, 86, 198), 10, m.X * w(0.465, 0.6, 0.41, 0.68), 0.3)
    return [stem(m, 0, 0, m.X)] + c, m.ss, m.sd - 2


@glyph("longs", "ſ")
def _(m):
    c, adv = seat("f", m)
    x = extent(c)[0]
    s, b, X = m.s, m.b, m.X
    return [c[0], rect(x, X - b, x + w(92, 88) + s * 0.5, X, bl=m.R * b)], None, adv


def beside(a, b, extra=0):
    def f(m):
        c, adv = seat(a, m)
        d, adv2 = seat(b, m)
        return c + shift(d, adv + (extra(m) if extra else 0)), None, adv + adv2 + (extra(m) if extra else 0)

    return f


glyph("IJ", "Ĳ")(beside("I", "J"))
glyph("ij", "ĳ")(beside("i", "j"))
glyph("napostrophe", "ŉ")(beside("quoteright", "n", lambda m: w(-46, -36)))


def middot(base, x):
    def f(m):
        c, adv = seat(base, m)
        d = w(116, 160, 88, 176)
        x0 = extent(c)[0] + x(m)
        dot = ellipse(x0, m.X * 0.5, x0 + d, m.X * 0.5 + d, 0.76)
        return c + [dot], None, max(adv, x0 + d + w(48, 42))

    return f


glyph("ldot", "ŀ")(middot("l", lambda m: m.s + w(96, 106)))
glyph("Ldot", "Ŀ")(middot("L", lambda m: m.V + w(116, 116)))

compose_all()
for _ch, _code in SPACING.items():
    glyph(agl(ord(_ch)), _ch)(spacing_mark(_code))
for _code, (_name, _f) in MARKS.items():
    glyph(agl(_code), chr(_code))(combining_mark(_code))

LETTERS = [c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghklmnopqrstuvwxyz"] + ["dotlessi", "dotlessj"]
BASE.update(
    AE="E", OE="E", oe="e", ae="e", Oslash="O", oslash="o", Eth="D", dcroat="d", hbar="h", Hbar="H",
    tbar="t", Tbar="T", lslash="l", Lslash="L", Thorn="P", thorn="p", eng="n", Eng="N", kgreenlandic="k",
    longs="f", dotlessi="i", dotlessj="j",
)  # fmt: skip


def mark_feature():
    """Real positions for combining marks, in the current weight."""
    m = M()
    out = []
    for code in MARKS:
        kind = "ogonek" if code == 0x328 else "under" if code in BELOW else "over"
        y = 0 if code in BELOW else m.X
        out.append(f"markClass {agl(code)} <anchor 0 {y}> @{kind};")
    out.append("feature ccmp { lookup dotless {")
    marks = " ".join(agl(c) for c in MARKS if c not in BELOW)
    out.append(
        f"@above = [{marks}]; sub i' @above by dotlessi; sub j' @above by dotlessj; }} dotless; }} ccmp;"
    )
    out.append("feature mark {")
    for name in LETTERS + ["i", "j"]:
        a = anchors(m, name)
        places = " ".join(f"<anchor {round(x)} {round(y)}> mark @{k}" for k, (x, y) in a.items())
        out.append(f"  pos base {name} {places};")
    out.append("} mark;")
    out.append("feature mkmk {")
    for code, (_, f) in MARKS.items():
        if code in BELOW:
            continue
        ys = [p[1] for c in f(m) for s in c[1:] for p in s[1:]]
        top = round(m.X + gap(False) + max(ys))
        out.append(f"  pos mark {agl(code)} <anchor 0 {top - 24}> mark @over;")
    out.append("} mkmk;")
    return "\n".join(out)
