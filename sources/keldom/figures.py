"""Figures and the ampersand."""

from dataclasses import replace

from geom import (
    Path,
    Spine,
    area,
    brush,
    contours,
    cut,
    hermite,
    line_spine,
    mid,
    poly,
    recentre,
    union,
    wrap,
)
from letters import (
    CAP,
    TEXT_CAP,
    O,
    arm,
    back,
    beak,
    edge,
    gem,
    hollow,
    inlay,
    spear,
    stroke,
    trace,
)

FIG_W = dict(O=566)
FIG = replace(CAP, stem=152, round=158, setting=(38, 112), jewel=(16.5, 68), width=FIG_W)
TEXT_FIG = replace(TEXT_CAP, stem=148, round=152, leaf=(15, 100), width=FIG_W)


def zero(P):
    return O(P)


def one(P):
    h, st, s = P.H, P.stem, 74
    c = 132 + st / 2
    x = c - st / 2
    flag = Path(x + 40, h).line(x + 6, h)
    flag.curve(x - 40, h * 0.945, x - 84, h * 0.9, x - 128, h * 0.875)
    flag.line(x - 122, h * 0.875 - P.tip).curve(
        x - 78, h * 0.845, x - 34, h * 0.835, x + 40, h * 0.82
    )
    body = union(stroke(P, c, c, st, bl=s, br=s), flag)
    body = hollow(body, P, x + 6, x + st, h, depth=P.cup * 0.5)
    sp = line_spine(c, h * 0.068, c, h * 0.92, (c, h / 2))
    return body, [inlay(P, sp, sp.lo, sp.hi)]


def two(P):
    W, h, v, t, b = 560, P.H, P.over, P.thin, P.round
    cx, xr, yu, top = W * 0.47, W - 14, h * 0.71, h + v
    ix = cx - b * 0.1
    o = edge([(cx, top, "h"), (xr, yu, "v")])
    i = edge([(ix, top - t, "h"), (xr - b, yu, "v")], 0.59)
    o.append([(xr, yu), (xr, h * 0.44), (W * 0.52, h * 0.35), (W * 0.3, t * 0.8)])
    i.append([(xr - b, yu), (xr - b, h * 0.5), (W * 0.25, h * 0.33), (0, t * 0.55)])
    p = trace(Path(cx, top), o).line(W * 0.3, 0).line(0, 0).line(0, t * 0.55)
    back(p, i)
    beak(P, p, -1, 1, cx, ix, top, 22, h * 0.67, rev=True)
    foot = arm(P, W * 0.1, W - 10, False, P.beak * 1.1, lean=14)
    body = hollow(union(p, foot), P, 0, W - 10, 0, False)
    sp = recentre(Spine([mid(a, c) for a, c in zip(o, i)]), xr - b * 0.52, h * 0.64)
    return body, [inlay(P, sp, -h * 0.4, h * 0.46)]


def three(P):
    W, h, v, t, b = 540, P.H, P.over, P.thin, P.round
    yw, cx, top = h * 0.548, W * 0.46, h + v
    x1, y1 = W * 0.925, (yw + top) / 2 + 4
    y2 = (yw - v) / 2 + 4
    ix = cx - b * 0.1
    xw = W * 0.5
    b1 = b * 0.93
    o1 = edge([(cx, top, "h"), (x1, y1, "v"), (xw, yw - t / 2, "h")])
    i1 = edge([(ix, top - t, "h"), (x1 - b1, y1, "v"), (xw - 24, yw + t / 2, "h")], 0.58)
    p = trace(Path(cx, top), o1).line(W * 0.33, yw - t / 2).line(W * 0.33, yw + t / 2)
    back(p.line(xw - 24, yw + t / 2), i1)
    beak(P, p, -1, 1, cx, ix, top, 26, h * 0.7, rev=True)
    o2 = edge([(xw, yw + t / 2, "h"), (W, y2, "v"), (cx, -v, "h")])
    i2 = edge([(xw - 24, yw - t / 2, "h"), (W - b, y2, "v"), (ix, t - v, "h")], 0.58)
    q = trace(Path(xw, yw + t / 2), o2)
    beak(P, q, -1, -1, cx, ix, -v, 0, h * 0.3)
    back(q, i2).line(W * 0.36, yw - t / 2).line(W * 0.36, yw + t / 2)
    marks = []
    if P.ornate:
        m1 = Spine([mid(a, c) for a, c in zip(o1, i1)], (x1 - b1 * 0.49, y1))
        m2 = Spine([mid(a, c) for a, c in zip(o2, i2)], (W - b * 0.49, y2))
        marks = [
            wrap(gem(P.chan * 0.85, h * 0.115), m1),
            inlay(P, m2, -h * 0.215, h * 0.215, stone=False),
        ]
    elif P.inlay == "leaf":
        m2 = Spine([mid(a, c) for a, c in zip(o2, i2)], (W - b * 0.49, y2))
        marks = [wrap(gem(P.leaf[0], P.leaf[1] * 0.8), m2)]
    return union(p, q), marks


def four(P):
    W, h, st, t = 606, P.H, P.stem, P.thin
    c = W * 0.655
    y = h * 0.235
    tw = P.hair * 1.12
    xl = c - st / 2
    band = poly((xl, h), (xl + tw * 1.3, h), (tw * 1.3, y), (0, y))
    base = poly((0, y - t / 2), (c, y - t / 2), (c, y + t / 2), (tw * 0.24, y + t / 2), (0, y))
    body = union(
        stroke(P, c, c, st, bl=64, br=64),
        band,
        base,
        poly(
            (c, y - t / 2),
            (c + st / 2 + 10, y - t / 2),
            (W, y - t * 0.7),
            (W, y + t * 0.7),
            (c + st / 2 + 10, y + t / 2),
            (c, y + t / 2),
        ),
    )
    body = hollow(body, P, xl, c + st / 2, h, depth=P.cup * 0.6)
    sp = line_spine(c, h * 0.068, c, h * 0.9, (c, h / 2))
    return body, [inlay(P, sp, sp.lo, sp.hi)]


def five(P):
    W, h, v, t, b = 546, P.H, P.over, P.thin, P.round
    xu, w = W * 0.125, P.hair * 1.1
    cx, ix = W * 0.47, W * 0.47 - b * 0.1
    yt = h * 0.63
    y2 = (yt - v) / 2
    o = edge([(cx + 8, yt, "h"), (W, y2, "v"), (cx, -v, "h")])
    i = edge([(cx - 14, yt - t, "h"), (W - b, y2, "v"), (ix, t - v, "h")], 0.59)
    p = trace(Path(cx + 8, yt), o)
    beak(P, p, -1, -1, cx, ix, -v, 0, h * 0.3)
    back(p, i)
    p.curve(cx - 76, yt - t, xu + w * 0.95, h * 0.5, xu + w * 0.34, h * 0.44)
    p.line(xu, h * 0.44).line(xu, h * 0.6).line(xu + w, h * 0.528)
    p.curve(xu + w + 38, h * 0.582, cx - 48, yt, cx + 8, yt)
    post = poly(
        (xu, h * 0.44), (xu + w * 0.34, h * 0.44), (xu + w, h * 0.515), (xu + w, h), (xu, h)
    )
    flag = arm(P, xu, W - 48, True, P.beak * 0.96)
    body = hollow(union(p, post, flag), P, xu, W - 48, h)
    sp = Spine([mid(a, c) for a, c in zip(o, i)], (W - b * 0.49, y2))
    if not P.ornate:
        return body, [inlay(P, sp, 0, 0)]
    return body, [inlay(P, sp, -h * 0.36, h * 0.36)]


def six(P):
    W, h, v, t, b = 566, P.H, P.over, P.thin, P.round
    cx, top, ym = W * 0.6, h + v, h * 0.44
    ix = cx + b * 0.12
    o = edge([(cx, top, "h"), (0, ym, "v"), (W * 0.5, -v, "h")])
    i = edge([(ix, top - t, "h"), (b, ym, "v"), (W * 0.52, t - v, "h")], 0.58)
    p = back(trace(Path(cx, top), o).line(W * 0.52, -v).line(W * 0.52, t - v), i)
    beak(P, p, 1, 1, cx, ix, top, W * 0.94, h * 0.71, rev=True)
    yt = h * 0.605
    y2 = (yt - v) / 2
    q = edge([(W * 0.52, yt, "h"), (W, y2, "v"), (W * 0.5, -v, "h"), (W * 0.1, y2, "v")])
    q += edge([(W * 0.1, y2, "v"), (W * 0.52, yt, "h")])
    b2 = b * 0.95
    n = edge(
        [
            (W * 0.5, yt - t, "h"),
            (W - b2, y2, "v"),
            (W * 0.51, t - v, "h"),
            (b * 0.99, h * 0.4, "v"),
        ],
        0.58,
    )
    n += edge([(b * 0.99, h * 0.4, "v"), (W * 0.5, yt - t, "h")], 0.58)
    ring = cut(trace(Path(W * 0.52, yt), q), trace(Path(W * 0.5, yt - t), n))
    sp = Spine([mid(a, c) for a, c in zip(o, i)], (b / 2, h * 0.47))
    return union(p, ring), [inlay(P, sp, -h * 0.44, h * 0.44)]


def seven(P):
    W, h, t = 546, P.H, P.thin
    wd = P.stem * 1.06
    head = arm(P, 60, W - 14, True, P.beak * 1.02).map(lambda x, y: (W - x, y))
    xr, xb, yf = W, W * 0.25, h * 0.2
    o = [(xr, h - t * 0.7), (W * 0.84, h * 0.64), (xb + wd, h * 0.48), (xb + wd, yf)]
    i = [(xr - wd * 1.16, h - t * 0.9), (W * 0.55, h * 0.64), (xb, h * 0.46), (xb, yf)]
    p = Path(xr, h - t * 0.7).curve(*o[1:][0], *o[2], *o[3]).line(xb, yf)
    p.curve(*i[2], *i[1], *i[0]).line(xr - wd * 1.16, h - 8).line(xr, h - 8)
    foot = stroke(P, xb + wd / 2, xb + wd / 2, wd, y1=yf + 1, bl=44, br=44)
    corner = poly((W * 0.5, h - t), (xr, h - t), (xr, h), (W * 0.5, h))
    body = hollow(union(head, p, foot, corner), P, 14, xr, h)
    c = xb + wd / 2
    tail = [(c, yf), (c, yf - 40), (c, 50), (c, 10)]
    sp = Spine([mid(o, i), tail], (W * 0.5, h * 0.5))
    return body, [inlay(P, sp, -h * 0.4, h * 0.44)]


def egg(x, y, rx, ry, k=0.5523):
    """Oval drawn through its four extremes."""
    q = edge(
        [(x, y - ry, "h"), (x + rx, y, "v"), (x, y + ry, "h"), (x - rx, y, "v"), (x, y - ry, "h")],
        k,
    )
    return trace(Path(x, y - ry), q)


def eight(P):
    """Two ovals; the counters lean, so that a heavy diagonal runs from head to foot."""
    W, h, v, t = 566, P.H, P.over, P.thin
    c = W / 2
    y1, r1 = h * 0.755, h * 0.245 + v
    y2, r2 = h * 0.272, h * 0.272 + v
    top = egg(c, y1, c * 0.86, r1)
    low = egg(c, y2, c, r2)
    # counters: smooth closed curves, thick side towards the diagonal
    a, b = P.round * 0.86, t * 1.35
    u0, u1 = c - c * 0.86 + a, c + c * 0.86 - b
    ut, ub = h + v - t, h * 0.592
    up = [
        (c + 34, ut, "h"),
        (u0, h * 0.8, "v"),
        (c + 70, ub, "h"),
        (u1, h * 0.74, "v"),
        (c + 34, ut, "h"),
    ]
    l0, l1 = b, W - P.round * 0.92
    lt, lb = h * 0.455, t - v
    dn = [
        (c - 34, lb, "h"),
        (l1, h * 0.215, "v"),
        (c - 82, lt, "h"),
        (l0, h * 0.282, "v"),
        (c - 34, lb, "h"),
    ]
    body = union(top, low)
    for q in (up, dn):
        body = cut(body, trace(Path(*q[0][:2]), edge(q, 0.56)))
    z = P.round / 2
    line = hermite(
        [(c - c * 0.86 + z, h * 0.84, -88), (c, h * 0.522, -33), (W - z * 0.96, h * 0.225, -90)]
    )
    sp = Spine(line, (c, h * 0.522))
    return body, [inlay(P, sp, -h * 0.42, h * 0.43)]


def nine(P):
    def turn(shape):
        if isinstance(shape, list):
            return [turn(s) for s in shape]
        if isinstance(shape, Path):
            return shape.map(lambda x, y: (566 - x, P.H - y))
        return shape.transform(-1, 0, 0, -1, 566, P.H)

    body, marks = six(P)
    return turn(union(body)), turn(marks)


def ampersand(P):
    h, v, t, b = P.H, P.over, P.thin, P.round * 1.04
    ax, ay, aw = 742, h * 0.53, P.hair * 1.05  # head of the right arm
    fx, slope, wd = 700, -1.0, P.stem * 1.2  # foot of the leg, and its lean
    jx, jy = fx - h * 0.36, h * 0.36
    low, sl = brush(
        [
            (ax, ay - 90, -92, aw),
            (296, t * 0.55 - v, 180, t * 1.1, 0.95, 0.98),
            (b * 0.5, h * 0.24, 90, b, 1, 1.12),
            (308, h * 0.54, 41, t * 1.4),
            (462, h * 0.775, 90, b * 0.6),
            (328, h + v - t / 2, 180, t),
            (190, h * 0.775, -90, b * 0.6),
            (jx, jy, -45, wd * 0.7071),
        ]
    )
    leg = stroke(P, fx, fx + 0.44 * h * slope, wd, y1=h * 0.44, br=P.serif)
    r, T, c = 78, P.tip, P.cup
    top = Path(ax - r, ay).curve(ax - r * 0.6, ay - c * 0.7, ax - r * 0.3, ay - c, ax, ay - c)
    top.curve(ax + r * 0.3, ay - c, ax + r * 0.6, ay - c * 0.7, ax + r, ay).line(ax + r, ay - T)
    top.curve(ax + r * 0.68, ay - T - 14, ax + aw / 2, ay - 60, ax + aw / 2, ay - 92)
    top.line(ax - aw / 2, ay - 92)
    top.curve(ax - aw / 2, ay - 60, ax - r * 0.68, ay - T - 14, ax - r, ay - T)
    marks = [inlay(P, recentre(sl, b * 0.5, h * 0.24), -h * 0.38, h * 0.38)]
    if P.ornate:
        q = line_spine(fx - h * 0.055, h * 0.055, fx - h * 0.43, h * 0.43)
        marks.append(inlay(P, q, q.lo, q.hi, stone=False))
    # the brush leaves the counters uneven: fill them and cut smooth ones
    d = 0 if P.thin < 80 else 1
    outer = max(contours(union(low, leg, top)), key=lambda q: abs(area(q)))
    full = Path(*outer[0])
    full.segs = list(outer[1])
    eye = [
        (314, 440, "o"),
        (239 + 4 * d, h * 0.785, "v"),
        (331, h + v - t, "h"),
        (412 + 2 * d, h * 0.785, "v"),
    ]
    e = Path(314, 441).curve(272, 470, eye[1][0], 500, eye[1][0], eye[1][1])
    e.curve(eye[1][0], h * 0.872, 286, eye[2][1], 331, eye[2][1])
    e.curve(379, eye[2][1], eye[3][0], h * 0.868, eye[3][0], eye[3][1])
    e.curve(eye[3][0], 502, 372, 474, 314, 441)
    lo_ = t * 1.1 - v
    f = Path(281 + 8 * d, 306 - 5 * d).curve(216, 268, 163, 222, 163, 168)
    f.curve(163, 98, 226, lo_, 306, lo_).curve(380, lo_, 454, lo_ + 10, 520 - 10 * d, lo_ + 34)
    f.line(404, 205 + d).curve(364, 245, 322, 277, 281 + 8 * d, 306 - 5 * d)
    body = hollow(cut(cut(full, e), f), P, fx - wd * 0.5, fx + wd * 0.5 + P.serif, 0, up=False)
    return body, marks


assert spear
FIGURES = dict(
    zero=zero,
    one=one,
    two=two,
    three=three,
    four=four,
    five=five,
    six=six,
    seven=seven,
    eight=eight,
    nine=nine,
    ampersand=ampersand,
)
