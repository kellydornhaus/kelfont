"""Punctuation, currency, mathematics, arrows and the ornaments, drawn with the letters' pen."""

from dataclasses import replace

import numpy as np

from figures import FIGURES, TEXT_FIG
from geom import Path, Spine, as_skia, brush, cut, line_spine, mid, poly, recentre, union, wrap
from letters import (
    SMALL,
    CAP,
    LETTERS,
    TEXT_CAP,
    TEXT_SMALL,
    back,
    beak,
    bowl,
    edge,
    gem,
    hollow,
    inlay,
    spear,
    stroke,
    trace,
)


def move(shape, dx=0, dy=0, k=1, ky=None, rot=0):
    """Scale, turn (degrees) and shift a shape."""
    ky = k if ky is None else ky
    c, s = np.cos(np.radians(rot)), np.sin(np.radians(rot))
    if isinstance(shape, list):
        return [move(q, dx, dy, k, ky, rot) for q in shape]
    if isinstance(shape, Path):
        return shape.map(lambda x, y: (x * k * c - y * ky * s + dx, x * k * s + y * ky * c + dy))
    return shape.transform(k * c, k * s, -ky * s, ky * c, dx, dy)


def dot(x, y, r):
    k = r * 0.5523
    p = Path(x, y - r).curve(x + k, y - r, x + r, y - k, x + r, y)
    p.curve(x + r, y + k, x + k, y + r, x, y + r).curve(x - k, y + r, x - r, y + k, x - r, y)
    return p.curve(x - r, y - k, x - k, y - r, x, y - r)


def rod(x0, y0, x1, y1, w, flare=1.5, cup=5, e0=True, e1=True):
    """Bar that opens towards hollow ends, like a small stem."""
    sp = line_spine(x0, y0, x1, y1, (x0, y0))
    L, h = sp.hi, w / 2
    f = h * flare
    a = min(L * 0.36, w * 1.7)
    p = Path(-f if e0 else -h, 0)
    if e0:
        p.curve(-f * 0.4, cup * 0.9, -f * 0.3, cup, 0, cup)
        p.curve(f * 0.3, cup, f * 0.4, cup * 0.9, f, 0)
        p.curve(h * 1.1, a * 0.3, h, a * 0.6, h, a)
    else:
        p.line(h, 0)
    if e1:
        p.line(h, L - a).curve(h, L - a * 0.6, h * 1.1, L - a * 0.3, f, L)
        p.curve(f * 0.4, L - cup * 0.9, f * 0.3, L - cup, 0, L - cup)
        p.curve(-f * 0.3, L - cup, -f * 0.4, L - cup * 0.9, -f, L)
        p.curve(-h * 1.1, L - a * 0.3, -h, L - a * 0.6, -h, L - a)
    else:
        p.line(h, L).line(-h, L)
    if e0:
        p.line(-h, a).curve(-h, a * 0.6, -h * 1.1, a * 0.3, -f, 0)
    else:
        p.line(-h, 0)
    return wrap(p, sp)


def dart(x0, y0, x1, y1, w):
    """Solid spear: round head at (x0, y0), point at (x1, y1)."""
    sp = line_spine(x0, y0, x1, y1, (x0, y0))
    return wrap(spear(w, 0, sp.hi), sp)


def comma_(x, y, r):
    tail = Path(x + r * 0.98, y + r * 0.1)
    tail.curve(x + r * 1.06, y - r * 1.0, x + r * 0.3, y - r * 2.0, x - r * 0.72, y - r * 2.62)
    tail.line(x - r * 0.86, y - r * 2.36)
    tail.curve(x - r * 0.2, y - r * 1.75, x + r * 0.05, y - r * 1.2, x - r * 0.05, y - r * 0.5)
    return union(dot(x, y, r), tail)


def chevron(x, y, d, e, w, bow=0.1):
    """Angle with its point at (x, y), opening towards +d; e is half its height."""
    p = Path(x, y).curve(
        x + d * 0.36, y + e * 0.24, x + d * 0.72, y + e * (0.72 - bow), x + d, y + e
    )
    p.line(x + d + w * 1.12, y + e)
    p.curve(x + d * 0.72 + w, y + e * (0.66 - bow), x + d * 0.4 + w, y + e * 0.2, x + w, y)
    p.curve(
        x + d * 0.4 + w,
        y - e * 0.2,
        x + d * 0.72 + w,
        y - e * (0.66 - bow),
        x + d + w * 1.12,
        y - e,
    )
    p.line(x + d, y - e)
    return p.curve(x + d * 0.72, y - e * (0.72 - bow), x + d * 0.36, y - e * 0.24, x, y)


def oval(x, y, rx, ry, hx, hy):
    """Ring with side thickness hx and top thickness hy."""

    def ring(a, b):
        q = edge(
            [(x, y - b, "h"), (x + a, y, "v"), (x, y + b, "h"), (x - a, y, "v"), (x, y - b, "h")]
        )
        return trace(Path(x, y - b), q)

    return cut(ring(rx, ry), ring(rx - hx, ry - hy))


SMALL_PLAIN = replace(TEXT_SMALL, thin=60, hair=70)
FIG_PLAIN = replace(TEXT_FIG, inlay="none", thin=84, stem=158, round=160, hair=98)


def letter(ch, k, dx=0, dy=0):
    """Plain small capital, scaled, for marks such as the copyright sign."""
    return move(as_skia(union(LETTERS[ch](SMALL_PLAIN)[0])), dx, dy, k)


def figure(name, k, dx=0, dy=0):
    return move(as_skia(union(FIGURES[name](FIG_PLAIN)[0])), dx, dy, k)


def turned(shape, w, h):
    return move(union(shape), w, h, rot=180)


# ---- the set ----------------------------------------------------------------


def symbols(P):
    """Every symbol for one style: name -> (shape, inlay marks)."""
    text = P.thin > 65
    h, t = P.H, P.thin
    r = 60 if text else 56  # stop
    b = t * (1.2 if text else 1.36)  # bar weight
    mx = h * 0.5  # middle of the capitals
    S = {}

    def put(name, *shapes, marks=()):
        S[name] = (union(*shapes), list(marks))

    ry = r - 6
    put("period", dot(r, ry, r))
    put("comma", comma_(r, ry, r))
    put("colon", dot(r, ry, r), dot(r, h * 0.51, r))
    put("semicolon", comma_(r, ry, r), dot(r, h * 0.51, r))
    put("ellipsis", *[dot(r + i * r * 3.5, ry, r) for i in range(3)])
    put("periodcentered", dot(r, h * 0.39, r))
    put("bullet", dot(92, h * 0.39, 92))
    # ! and ?
    ex = Path(26, h * 0.27).line(122, h * 0.27)
    ex.curve(128, h * 0.52, 148, h * 0.76, 158, h).curve(118, h - 8, 98, h - 9, 74, h - 9)
    ex.curve(50, h - 9, 30, h - 8, -10, h).curve(0, h * 0.76, 20, h * 0.52, 26, h * 0.27)
    cutout = []
    if P.ornate:
        sp = line_spine(74, h * 0.33, 74, h * 0.92, (74, h * 0.72))
        cutout = [
            wrap(spear(15, 60, -230), sp),
            wrap(gem(24, 11), line_spine(74, 0, 74, 2 * (h * 0.72 + 88))),
        ]
    put("exclam", ex, dot(74, ry, r + 4), marks=cutout)
    W, bb = 470, P.round * 0.92
    cx, ix, top, yu = W * 0.44, W * 0.44 - bb * 0.1, h + P.over, h * 0.735
    c = W * 0.47
    o = edge([(cx, top, "h"), (W, yu, "v")])
    i = edge([(ix, top - t, "h"), (W - bb, yu, "v")], 0.59)
    o.append([(W, yu), (W, h * 0.5), (c + b * 0.62, h * 0.47), (c + b * 0.62, h * 0.27)])
    i.append([(W - bb, yu), (W - bb, h * 0.545), (c - b * 0.62, h * 0.5), (c - b * 0.62, h * 0.27)])
    q = back(trace(Path(cx, top), o).line(c - b * 0.62, h * 0.27), i)
    beak(P, q, -1, 1, cx, ix, top, 14, h * 0.68, rev=True)
    msp = Spine([mid(m, n) for m, n in zip(o, i)], (W - bb * 0.5, yu))
    cutout = [wrap(gem(P.chan * 0.9, h * 0.14), msp)] if P.ornate else []
    put("question", q, dot(c, ry, r + 4), marks=cutout)
    for a, z in (("exclam", "exclamdown"), ("question", "questiondown")):
        body, marks = S[a]
        S[z] = (turned(body, W, h), [turned(m, W, h) for m in marks])
    # quotes
    q9 = move(comma_(r, 0, r), 0, h - r)
    q6 = turned(q9, 2 * r, 2 * h - r * 2.6)
    low = comma_(r, ry, r)
    dq = r * 2.75
    put("quoteright", q9)
    q6 = move(q6, 0, h + 8 - as_skia(union(q6)).bounds[3])  # tops level with the closing marks
    put("quoteleft", q6)
    put("quotesinglbase", low)
    put("quotedblright", q9, move(q9, dq))
    put("quotedblleft", q6, move(q6, dq))
    put("quotedblbase", low, move(low, dq))
    q1 = dart(46, h, 46, h * 0.665, 42)
    put("quotesingle", q1)
    put("quotedbl", q1, move(q1, 128))
    pr = dart(130, h, 20, h * 0.66, 38)
    put("minute", pr)
    put("second", pr, move(pr, 120))
    g = chevron(0, h * 0.36, 118, 165, b * 1.05)
    put("guilsinglleft", g)
    put("guillemotleft", g, move(g, 160))
    put("guilsinglright", turned(g, 300, h * 0.72))
    put("guillemotright", turned([g, move(g, 160)], 460, h * 0.72))
    # dashes
    dy = h * 0.36
    put("hyphen", rod(0, dy, 250, dy, b))
    put("endash", rod(0, dy, 470, dy, b))
    put("emdash", rod(0, dy, 860, dy, b))
    put("underscore", rod(0, -130, 520, -130, b))
    # enclosures
    hi, lo = h + 70, -120
    cy = (hi + lo) / 2
    par = Path(206, hi).curve(84, hi - 130, 4, cy + 190, 4, cy)
    par.curve(4, cy - 190, 84, lo + 130, 206, lo).line(226, lo + 26)
    par.curve(148, lo + 160, 112, cy - 160, 112, cy).curve(
        112, cy + 160, 148, hi - 160, 226, hi - 26
    )
    put("parenleft", par)
    put("parenright", turned(par, 220, 2 * cy))
    st = 92
    br = union(
        poly((0, lo), (st, lo), (st, hi), (0, hi)),
        rod(st - 20, hi - t / 2, 215, hi - t / 2, t, e0=False),
        rod(st - 20, lo + t / 2, 215, lo + t / 2, t, e0=False),
    )
    put("bracketleft", br)
    put("bracketright", turned(br, 220, 2 * cy))
    up, _ = brush(
        [(245, hi - t / 2, 180, t * 0.8), (112, hi - 190, -90, 96), (12, cy, 180, t * 0.62)], 0.6
    )
    dn = up.map(lambda x, y: (x, 2 * cy - y))
    up = union(up, dn, dart(70, cy, -14, cy, 25))
    put("braceleft", up)
    put("braceright", turned(up, 250, 2 * cy))
    put("slash", rod(0, lo + 20, 330, hi - 10, b))
    put("backslash", rod(330, lo + 20, 0, hi - 10, b))
    put("bar", rod(40, lo, 40, hi, b))
    put("brokenbar", rod(40, lo, 40, cy - 60, b), rod(40, cy + 60, 40, hi, b))
    # @ # % *
    ring, _ = brush(
        [
            (690, -18, -152, t * 0.8),
            (440, -112, 180, t),
            (50, 300, 90, 100),
            (440, h + 5, 0, t),
            (814, 325, -90, 92),
            (700, 120, 180, t * 0.95),
            (585, 150, 165, t * 0.8),
        ]
    )
    put("at", ring, letter("A", 0.7, 215, 118))
    k = 64
    put(
        "numbersign",
        rod(150, 0, 240, h, b),
        rod(370, 0, 460, h, b),
        rod(20, h * 0.32, 570, h * 0.32, b),
        rod(45, h * 0.68, 595, h * 0.68, b),
    )
    ova = oval(150, h - 165, 150, 177, 78, t * 0.82)
    ovb = oval(640, 165, 150, 177, 78, t * 0.82)
    put("percent", ova, ovb, rod(190, -10, 600, h + 10, b * 0.92))
    petals = []
    for j in range(6):
        a = np.radians(90 + 60 * j)
        dx, dy_ = np.cos(a), np.sin(a)
        petals.append(
            dart(180 + 172 * dx, h - 172 + 172 * dy_, 180 - 14 * dx, h - 172 - 14 * dy_, 40)
        )
    put("asterisk", *petals, dot(180, h - 172, 24))
    # mathematics
    x0, x1, xm = 0, 480, 240
    put("plus", rod(x0, mx, x1, mx, b), rod(xm, mx - 240, xm, mx + 240, b))
    put("minus", rod(x0, mx, x1, mx, b))
    d = 172
    put("multiply", rod(xm - d, mx - d, xm + d, mx + d, b), rod(xm - d, mx + d, xm + d, mx - d, b))
    put("divide", rod(x0, mx, x1, mx, b), dot(xm, mx + 175, r), dot(xm, mx - 175, r))
    put("equal", rod(x0, mx + 95, x1, mx + 95, b), rod(x0, mx - 95, x1, mx - 95, b))
    less = chevron(0, mx, 390, 225, b * 1.9, 0.02)
    put("less", less)
    put("greater", turned(less, 530, 2 * mx))
    put(
        "plusminus",
        rod(x0, mx + 60, x1, mx + 60, b),
        rod(xm, mx - 140, xm, mx + 260, b),
        rod(x0, mx - 235, x1, mx - 235, b),
    )
    wave, _ = brush(
        [
            (0, mx - 58, 68, 34),
            (135, mx + 50, 0, b * 1.15),
            (240, mx, -38, b * 1.3),
            (345, mx - 50, 0, b * 1.15),
            (480, mx + 58, 68, 34),
        ]
    )
    put("asciitilde", wave)
    put("asciicircum", move(chevron(0, 0, 240, 170, b * 1.45, 0.02), 240, h, rot=-90))
    put("degree", oval(125, h - 125, 125, 125, 52, 52))
    put(
        "logicalnot",
        rod(x0, mx + 40, x1, mx + 40, b, e1=False),
        rod(x1 - b / 2, mx + 40 + b / 2, x1 - b / 2, mx - 190, b, e0=False),
    )
    # arrows
    shaft = 660
    head = move(chevron(0, 0, 190, 200, b * 1.3), shaft, mx, rot=180)
    right = union(rod(0, mx, shaft - 40, mx, b, e1=False), head)
    put("arrowright", right)
    put("arrowleft", turned(right, shaft, 2 * mx))
    upa = move(right, 210 + mx, 30, rot=90)
    put("arrowup", upa)
    put("arrowdown", turned(upa, 420, 2 * (30 + shaft / 2)))
    # currency
    fig = replace(
        P, stem=152, round=158, setting=(38, 112), jewel=(16.5, 68), width=dict(S=560, C=600, Y=640)
    )
    body, marks = LETTERS["S"](fig)
    put(
        "dollar",
        body,
        rod(280, h - 20, 280, h + 92, b, e0=False),
        rod(280, 20, 280, -92, b, e0=False),
        marks=marks,
    )
    leafed = TEXT_SMALL if text else SMALL
    body, marks = LETTERS["C"](leafed)
    body = move(as_skia(union(body)), 0, 95)
    put(
        "cent",
        body,
        rod(290, 590, 290, 700, b, e0=False),
        rod(290, 110, 290, 0, b, e0=False),
        marks=move(marks, 0, 95),
    )
    body, marks = LETTERS["Y"](fig)
    put(
        "yen",
        body,
        rod(95, h * 0.39, 545, h * 0.39, t * 0.9),
        rod(95, h * 0.21, 545, h * 0.21, t * 0.9),
        marks=marks if not P.ornate else marks[:1],
    )
    body, marks = LETTERS["C"](fig)
    body = move(body, 40)
    d, w = (0.1, t * 0.78) if text else (0.075, t * 0.9)
    put(
        "Euro",
        body,
        rod(-20, h * (0.5 + d), 440, h * (0.5 + d), w),
        rod(-20, h * (0.5 - d), 410, h * (0.5 - d), w),
        marks=[] if text else move(marks, 40),
    )
    x = 170
    lb, lsp = brush(
        [
            (535, h * 0.7, 98, t),
            (385, h + 12 - t / 2, 180, t),
            (x + 76, h * 0.64, -90, 152),
            (x + 82, h * 0.3, -92, 140),
            (40, 40, -160, t * 0.8),
        ]
    )
    xl, xr = 535 - t / 2 - 9, 535 + t / 2 + 3
    knob = (
        Path(xl, h * 0.66).line(xr, h * 0.66).curve(xr, h * 0.72, xr - 8, h * 0.79, 524, h * 0.868)
    )
    knob.curve(xl + 6, h * 0.8, xl + 8, h * 0.73, xl, h * 0.66)
    foot = Path(20, 0).line(560, 0).line(575, h * 0.24).line(557, h * 0.245)
    foot.curve(535, h * 0.13, 470, t * 1.1, 400, t * 1.1).line(20, t * 1.1)
    marks = [inlay(P, recentre(lsp, x + 78, h * 0.5), -h * 0.36, h * 0.36)]
    put("sterling", lb, knob, foot, rod(30, h * 0.44, 440, h * 0.44, t), marks=marks)
    put(
        "currency",
        oval(230, mx, 150, 150, b, b),
        *[
            rod(230 + sx * 95, mx + sy * 95, 230 + sx * 215, mx + sy * 215, b * 0.95, e0=False)
            for sx in (1, -1)
            for sy in (1, -1)
        ],
    )
    # signs
    disc = oval(360, mx, 360, 360, 68 if not text else 70, t * 0.95)
    put("copyright", disc, letter("C", 0.72, 178, mx - 184))
    put("registered", disc, letter("R", 0.68, 190, mx - 172))
    put("trademark", letter("T", 0.62, 0, h - 316), letter("M", 0.62, 335, h - 316))
    sec, _ = brush(
        [
            (430, h * 0.88, 100, t * 0.9),
            (268, h + 40 - t / 2, 180, t),
            (92, h * 0.83, -90, 96),
            (240, h * 0.6, -28, 118),
            (424, h * 0.35, -90, 100),
            (345, h * 0.25, -155, t * 0.8),
        ]
    )
    put("section", sec, turned(sec, 516, h * 0.95))
    p2 = Path(300, h).line(560, h).line(560, h - t).line(300, h - t)
    ring = (
        trace(Path(300, h), edge([(300, h, "h"), (0, h * 0.72, "v"), (300, h * 0.43, "h")]))
        .line(330, h * 0.43)
        .line(330, h)
    )
    put(
        "paragraph",
        ring,
        p2,
        rod(325, h - 10, 325, -90, b, e0=False),
        rod(485, h - 10, 485, -90, b, e0=False),
    )
    n, marks = LETTERS["N"](P)
    put("numero", n, letter("O", 0.62, 810, 385), rod(815, 300, 1160, 300, t * 0.9), marks=marks)
    put("dagger", rod(190, -80, 190, h, b * 1.1), rod(30, h * 0.7, 350, h * 0.7, b))
    put(
        "daggerdbl",
        rod(190, -80, 190, h, b * 1.1),
        rod(30, h * 0.72, 350, h * 0.72, b),
        rod(30, h * 0.2, 350, h * 0.2, b),
    )
    put("ordfeminine", letter("A", 0.64, 0, h - 326))
    put("ordmasculine", letter("O", 0.64, 0, h - 326))
    u, marks = LETTERS["U"](TEXT_SMALL if text else replace(TEXT_SMALL, thin=52, hair=62))
    put("mu", u, stroke(TEXT_SMALL, 106, 106, 128, y0=-170, y1=220, bl=30, br=30))
    # small figures
    for nm, f in (("onesuperior", "one"), ("twosuperior", "two"), ("threesuperior", "three")):
        S[nm] = (figure(f, 0.6, 0, h - 420), [])
    bar_ = rod(330, -10, 600, h + 10, t * 0.92)
    for nm, a, z, zx in (
        ("onequarter", "one", "four", 545),
        ("onehalf", "one", "two", 555),
        ("threequarters", "three", "four", 600),
    ):
        dx = 60 if a == "three" else 20
        S[nm] = (union(figure(a, 0.56, 0, h - 392), move(bar_, dx - 20), figure(z, 0.56, zx)), [])
    assert k and bowl and hollow and CAP and TEXT_CAP
    return S
