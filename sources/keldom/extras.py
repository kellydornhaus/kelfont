"""Letters beyond A to Z, and the ornaments."""

from dataclasses import replace

from geom import Path, Spine, as_skia, brush, clip, cut, line_spine, mid, poly, union, wrap
from letters import (
    LETTERS,
    arm,
    arm_mid,
    back,
    bar,
    beak,
    bowl,
    edge,
    gem,
    hollow,
    inlay,
    spear,
    stroke,
    trace,
    upright,
)
from symbols import dot, move, rod


def D_bar(P):
    body, marks = LETTERS["D"](P)
    x = P.serif + P.stem
    y = P.H * 0.5
    return union(body, rod(-P.serif * 0.7, y, x + P.stem * 0.72, y, P.thin)), marks


def H_bar(P):
    body, marks = LETTERS["H"](P)
    y = P.H * 0.755
    return union(body, rod(-4, y, P.width["H"] + 4, y, P.thin * 0.95)), marks


def T_bar(P):
    body, marks = LETTERS["T"](P)
    c, y, r = P.width["T"] / 2, P.H * 0.4, P.stem * 1.08
    return union(body, rod(c - r, y, c + r, y, P.thin)), marks


def L_slash(P):
    body, marks = LETTERS["L"](P)
    x = P.serif + P.stem
    return union(
        body, rod(-P.serif * 0.5, P.H * 0.36, x + P.stem * 0.75, P.H * 0.62, P.thin)
    ), marks


def O_slash(P):
    body, marks = LETTERS["O"](P)
    W, h = P.width["O"], P.H
    e = h * 0.075
    return union(body, rod(W * 0.13, -e, W * 0.87, h + e, P.thin * 0.95)), marks


def AE(P):
    s, h = P.serif, P.H
    e, marks = LETTERS["E"](P)
    X = h * 0.545
    t = P.hair * 1.1
    x0 = s + t / 2
    # E with its left serifs trimmed away, then the thin leaning stroke of the A
    e = clip(
        move(as_skia(e), X - s), poly((X, -50), (X + 2000, -50), (X + 2000, h + 50), (X, h + 50))
    )
    y = h * 0.27
    k = (X + t / 2 - x0) / h
    foot = stroke(P, X + P.stem / 2, X + P.stem / 2, P.stem, y1=h * 0.5, bl=s * 0.8)
    body = union(
        e, stroke(P, x0, X + t / 2, t, bl=s, br=s * 0.6), foot, bar(P, x0 + k * y, X + 9, y, False)
    )
    body = hollow(body, P, X - s * 0.8, X + P.stem + 30, h)
    body = hollow(body, P, X - s * 0.8, X + P.width["E"] - s, 0, up=False)
    return body, [move(m, X - s) for m in flat(marks)]


def flat(m):
    out = []
    for q in m:
        out += flat(q) if isinstance(q, list) else [q]
    return out


def OE(P):
    s, h, t = P.serif, P.H, P.thin
    Q = replace(P, over=2)
    o, om = LETTERS["O"](Q)
    W = P.width["O"]
    c = W * 0.5
    X = W * 0.62
    left = clip(o, poly((-50, -50), (c, -50), (c, h + 50), (-50, h + 50)))
    e, em = LETTERS["E"](P)
    far = poly((X, -50), (X + 2000, -50), (X + 2000, h + 50), (X, h + 50))
    e = clip(move(as_skia(e), X - s), far)
    join = [
        poly((c - 1, h - t + 2), (X + 9, h - t), (X + 9, h + 2), (c - 1, h + 2)),
        poly((c - 1, -2), (X + 9, -2), (X + 9, t), (c - 1, t - 2)),
    ]
    body = hollow(union(left, e, *join), P, c - 60, X + P.width["E"] - s - 26, h)
    body = hollow(body, P, c - 60, X + P.width["E"] - s, -2, up=False)
    return body, [om[1] if len(om) > 1 else om, [move(m, X - s) for m in flat(em)]]


def Thorn(P):
    s, h, W = P.serif, P.H, P.width["P"] * 1.06
    a = s + P.stem / 2
    y0, y1 = h * 0.2, h * 0.8
    ring, m = bowl(P, a, a + (W - a) * 0.42, W, y0, y1, P.round)
    body = union(stroke(P, a, a, P.stem, bl=s, br=s, tl=s, tr=s), ring)
    marks = [upright(P, a, a)]
    if P.ornate:
        sp = Spine(m, (W - P.round * 0.5, h / 2))
        marks.append(wrap(gem(P.chan * 0.85, h * 0.16), sp))
    return body, marks


def Eng(P):
    body, marks = LETTERS["N"](P)
    W, h, t = P.width["N"], P.H, P.hair
    r = W - P.serif - t / 2
    tail, _ = brush(
        [
            (r, h * 0.12, -90, t),
            (r, -h * 0.05, -90, t * 1.04),
            (r - h * 0.24, -h * 0.25, 176, t * 0.42),
        ]
    )
    return union(body, tail), marks


def Sharp_s(P):
    s, h, t, v, b = P.serif, P.H, P.thin, P.over, P.round * 0.95
    W = P.width["B"] * 1.08
    a = s + P.stem / 2
    x0, x1 = s, s + P.stem
    y, top = h * 0.6, h + v
    cx, ix = W * 0.52, W * 0.55
    xr = W * 0.93
    o = edge([(x0, y, "v"), (cx, top, "h")], 0.58)
    i = edge([(x1, y, "v"), (ix, top - t, "h")], 0.58)
    p = trace(Path(x0, y), o).line(xr, top).line(xr, top - t)
    p.line(W * 0.62, h * 0.625 - t).line(W * 0.62 - P.hair * 1.5, h * 0.625 - t).line(
        xr - P.hair * 1.75, top - t
    )
    back(p.line(ix, top - t), i)
    yt = h * 0.625
    y2 = (yt - v) / 2
    c2 = W * 0.6
    o2 = edge([(c2, yt, "h"), (W, y2, "v"), (c2 - 10, -v, "h")])
    i2 = edge([(c2 - 20, yt - t, "h"), (W - b, y2, "v"), (c2 - 20, t - v, "h")], 0.58)
    q = trace(Path(c2, yt), o2)
    beak(P, q, -1, -1, c2 - 10, c2 - 20, -v, x1 + h * 0.055, h * 0.24, u=h * 0.8)
    xl = W * 0.62 - P.hair * 1.5
    lean = (xr - P.hair * 1.75 - xl) / (top - t - yt + t)
    back(q, i2).line(xl + 2, yt - t).line(xl + 2 + lean * t, yt)
    body = union(stroke(P, a, a, P.stem, y1=y + 1, bl=s, br=s * 0.4), p, q)
    head = [(a, 0), (a, 60), (a, y - 60), (a, y)]
    sp = Spine([head, mid(o[0], i[0])], (a, h * 0.5))
    marks = [inlay(P, sp, -h * 0.432, h * 0.4)]
    if P.ornate:
        m = Spine([mid(j, k) for j, k in zip(o2, i2)], (W - b * 0.49, y2))
        marks.append(wrap(gem(P.chan * 0.85, h * 0.15), m))
    return body, marks


def IJ(P):
    i, im = LETTERS["I"](P)
    j, jm = LETTERS["J"](P)
    dx = P.width["I"] + P.serif * 0.7
    return union(i, move(as_skia(j), dx)), [im, move(flat(jm), dx)]


def L_dot(P):
    body, marks = LETTERS["L"](P)
    x = P.serif + P.stem + P.H * 0.2
    return union(body, dot(x, P.H * 0.47, P.stem * 0.34)), marks


EXTRA = {
    "Eth": D_bar,
    "Dcroat": D_bar,
    "Hbar": H_bar,
    "Tbar": T_bar,
    "Lslash": L_slash,
    "Oslash": O_slash,
    "AE": AE,
    "OE": OE,
    "Thorn": Thorn,
    "Eng": Eng,
    "Germandbls": Sharp_s,
    "IJ": IJ,
    "Ldot": L_dot,
}


# ---- ornaments --------------------------------------------------------------


def ornaments(P):
    """crown, divider left, middle and right, leaf, star: name -> (shape, marks)."""
    out = {}
    W = 1000
    c = W / 2
    # crown: a jewelled band under five points, each carrying a stone
    p = Path(90, 150).curve(80, 300, 50, 430, 10, 540)
    p.curve(110, 500, 190, 420, 245, 330).curve(260, 450, 262, 560, 250, 660)
    p.curve(330, 590, 380, 480, 410, 380).curve(450, 500, 480, 640, c, 760)
    p.curve(520, 640, 550, 500, 590, 380).curve(620, 480, 670, 590, 750, 660)
    p.curve(738, 560, 740, 450, 755, 330).curve(810, 420, 890, 500, 990, 540)
    p.curve(950, 430, 920, 300, 910, 150)
    band = Path(70, 0).curve(220, 14, 380, 20, c, 20).curve(620, 20, 780, 14, 930, 0)
    band.line(922, 118).curve(780, 130, 640, 134, c, 134).curve(360, 134, 220, 130, 78, 118)
    balls = [
        dot(14, 538, 36),
        dot(252, 655, 38),
        dot(c, 752, 42),
        dot(748, 655, 38),
        dot(986, 538, 36),
    ]
    lying = [line_spine(x - 200, y, x + 200, y) for x, y in ((c, 77), (300, 74), (700, 74))]
    up = line_spine(c, 100, c, 760, (c, 385))
    marks = [
        cut(wrap(gem(36, 88), lying[0]), wrap(gem(16, 48), lying[0])),
        wrap(spear(13, -46, -150), lying[1]),
        wrap(spear(13, 46, 150), lying[2]),
        wrap(spear(13, 46, 95), lying[1]),
        wrap(spear(13, -46, -95), lying[2]),
        dot(300, 74, 13),
        dot(700, 74, 13),
        cut(wrap(gem(38, 116), up), wrap(gem(17, 70), up)),
        wrap(spear(12, 136, 235), up),
    ]
    for x0, x1, y1 in ((168, 118, 420), (832, 882, 420), (300, 302, 480), (700, 698, 480)):
        q = line_spine(x0, 205, x1, y1, (x0, 205))
        marks.append(wrap(spear(14, 0, q.hi), q))
    out["crown"] = (union(p, band, *balls), marks)
    # divider: a long scepter in three pieces that join without a seam
    y, r = 350, 17
    line = poly((400, y - r), (900, y - r), (900, y + r), (400, y + r))
    sp = line_spine(0, y, 400, y, (0, y))
    left = [
        wrap(spear(46, 268, 0), sp),
        wrap(gem(74, 17), line_spine(296, 0, 296, 2 * y)),
        wrap(gem(17, 62), line_spine(320, y, 480, y)),
        line,
    ]
    left[1] = wrap(gem(17, 70), line_spine(302, y - 90, 302, y + 90))
    out["dividerleft"] = (union(*left), [])
    right = move(union(*left), 900, 2 * y, rot=180)
    out["dividerright"] = (right, [])
    ms = line_spine(0, y, 900, y)
    middle = union(
        wrap(gem(120, 250), ms),
        *[wrap(gem(20, 92), line_spine(450 + d, y - 120, 450 + d, y + 120)) for d in (-285, 285)],
        *[wrap(gem(34, 64), line_spine(450 + d - 100, y, 450 + d + 100, y)) for d in (-365, 365)],
        poly((0, y - r), (230, y - r), (230, y + r), (0, y + r)),
        poly((670, y - r), (900, y - r), (900, y + r), (670, y + r)),
    )
    out["dividermiddle"] = (middle, [cut(wrap(gem(72, 158), ms), wrap(gem(36, 92), ms))])
    # leaf bullet
    lf = line_spine(130, 60, 130, 640)
    out["leaf"] = (
        as_skia(wrap(gem(130, 290), lf)),
        [cut(wrap(gem(74, 178), lf), wrap(gem(34, 104), lf))],
    )
    # star of eight points
    pts = []
    for j in range(4):
        long = j % 2 == 0
        q = move(gem(44 if long else 30, 330 if long else 205), 330, 350, rot=45 * j)
        pts.append(q)
    out["star"] = (union(*pts, dot(330, 350, 92)), [cut(dot(330, 350, 58), dot(330, 350, 30))])
    return out


assert arm and arm_mid
