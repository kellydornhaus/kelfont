"""Letters that stay off until they are asked for: great jewels, crowns, swords and plain ones."""

from dataclasses import replace

import numpy as np
import pathops

from charset import CROWN, JEWEL, RAISED, SETS, SUPERIOR, SWORD
from geom import Path, as_skia, clip, cut, line_spine, poly, union, wrap
from letters import LETTERS, gem, spear, stroke
from ligatures import grow
from symbols import dot, figure, move


def flat(marks):
    for m in marks:
        if isinstance(m, list):
            yield from flat(m)
        else:
            yield m


# ---- a great jewel in the counter -------------------------------------------


def stone(x, y, w, h, line):
    """A cut stone: a long eight-sided table inside eight facets. Returns (ink, cuts)."""
    rim = [(0, 1), (0.62, 0.56), (1, 0), (0.62, -0.56), (0, -1), (-0.62, -0.56), (-1, 0), (-0.62, 0.56)]  # fmt: skip
    out = [(x + a * w, y + b * h) for a, b in rim]
    k, q = 0.52, 0.56
    table = [(x + a * w * k, y + b * h * q) for a, b in rim]
    ink = poly(*out[::-1])
    grooves = [seam(a, b, line) for a, b in zip(table, table[1:] + table[:1])]
    # the seams start on the table and stop short of the rim, which stays whole
    for i in range(0, 8, 2):
        a, b = np.array(table[i]), np.array(out[i])
        grooves.append(seam(a, a + (b - a) * 0.66, line))
    return ink, [clip(union(*grooves), ink)]


def seam(a, b, w):
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / np.hypot(*(b - a))
    n = np.array([-d[1], d[0]]) * w / 2
    a, b = a - d * w * 0.3, b + d * w * 0.3
    return poly(tuple(a + n), tuple(b + n), tuple(b - n), tuple(a - n))


def jewel(ch):
    def fn(P):
        body, marks = LETTERS[ch](P)
        W, h = P.width[ch], P.H
        if ch == "D":
            x0, x1 = P.serif + P.stem, W - P.round
            x = (x0 + x1) / 2 + 4
        elif ch in "CG":
            x0, x1 = P.round, W * (0.94 if ch == "C" else 0.88)
            x = P.round + (W * 0.36 if ch == "C" else W * 0.29)
        else:
            x0, x1 = P.round, W - P.round
            x = W / 2
        w = (x1 - x0) * (0.25 if ch != "D" else 0.27)
        t = h * 0.235
        if ch == "G" and h < 600:
            w, t, x = w * 0.9, t * 0.93, x - W * 0.012  # clear of the bar
        line = 15 if P.ornate else 19 if h > 600 else 17
        ink, cuts = stone(x, h / 2, w, t, line)
        r = h * 0.024
        ink = union(ink, dot(x, h / 2 + t + r * 2.4, r), dot(x, h / 2 - t - r * 2.4, r))
        return union(body, ink), [*flat(marks), *cuts]

    return fn


# ---- a crown over a capital -------------------------------------------------


def coronet(x, y, k, text):
    """Small crown resting on y. Three tall points and a band with one stone."""
    p = Path(-122, 0).curve(-60, 7, -30, 9, 0, 9).curve(30, 9, 60, 7, 122, 0)
    p.curve(128, 50, 142, 98, 164, 140).curve(122, 122, 92, 98, 70, 66)
    p.curve(52, 110, 26, 146, 0, 178).curve(-26, 146, -52, 110, -70, 66)
    p.curve(-92, 98, -122, 122, -164, 140).curve(-142, 98, -128, 50, -122, 0)
    r = 21 if text else 19
    ink = union(p, dot(-164, 143, r), dot(0, 184, r + 3), dot(164, 143, r))
    cuts = []
    if not text:
        sp = line_spine(-60, 52, 60, 52)
        cuts = [wrap(gem(13, 34), sp), dot(-74, 38, 8), dot(74, 38, 8)]
    return move(ink, x, y, k), [move(as_skia(c), x, y, k) for c in cuts]


def crown(ch):
    def fn(P):
        body, marks = LETTERS[ch](P)
        W, h = P.width[ch], P.H
        x = {
            "A": W * 0.555 - P.stem * 0.27, "J": W - P.serif - P.stem / 2, "L": P.serif + P.stem / 2,
            "D": W * 0.46, "B": W * 0.46, "P": W * 0.48, "R": W * 0.44, "E": W * 0.48, "F": W * 0.49,
        }.get(ch, W / 2)  # fmt: skip
        ink, cuts = coronet(x, h + 34, 0.86 if ch in "IJL" else 1, not P.ornate)
        return union(body, ink), [*flat(marks), *cuts]

    return fn


# ---- a sword for a leg ------------------------------------------------------


def sword(P, start, point, w, grip, reach):
    """A sword from its pommel to its point: (ink, cuts)."""
    sp = line_spine(*start, *point, start)
    h, L, u = w / 2, sp.hi, P.H / 700
    text = not P.ornate
    ball = (33 if text else 31) * u
    neck = (25 if text else 23) * u
    g = ball * 0.5 + grip
    t = (17 if text else 15) * u  # half the guard at its middle
    tip = L - w * 1.35
    edge_ = Path(-h, g).line(h, g).line(h * 0.8, tip)
    edge_.curve(h * 0.74, tip + (L - tip) * 0.4, h * 0.34, L - w * 0.26, 0, L)
    edge_.curve(-h * 0.34, L - w * 0.26, -h * 0.74, tip + (L - tip) * 0.4, -h * 0.8, tip)
    bar = Path(-reach, g - t * 1.9).curve(-reach * 0.7, g - t * 0.8, -reach * 0.4, g - t, 0, g - t)
    bar.curve(reach * 0.4, g - t, reach * 0.7, g - t * 0.8, reach, g - t * 1.9)
    bar.line(reach, g + t * 1.2)
    bar.curve(reach * 0.7, g + t, reach * 0.4, g + t * 1.3, 0, g + t * 1.8)
    bar.curve(-reach * 0.4, g + t * 1.3, -reach * 0.7, g + t, -reach, g + t * 1.2)
    handle = poly((-neck, 0), (neck, 0), (neck, g), (-neck, g))
    ink = union(*[wrap(q, sp) for q in (edge_, bar, handle)], dot(*start, ball))
    k = P.chan * 0.95 if P.ornate else P.leaf[0] * (0.85 if u > 0.9 else 1)
    return ink, [wrap(spear(k, g + t * 1.8 + 36 * u, L - w * 0.95), sp)]


def apart(P):
    """White kept between a sword and the letter that holds it."""
    return P.H * (0.027 if P.ornate else 0.033)


def sword_r(P):
    s, W, h = P.serif, P.width["R"], P.H
    x = s + P.stem
    body, marks = LETTERS["P"](replace(P, width=P.width | {"P": W * 0.86}))
    ink, cuts = sword(
        P, (x + h * 0.15, h * 0.325), (W + h * 0.11, -h * 0.34), P.stem * 0.92, h * 0.125, h * 0.13
    )
    return union(cut(union(body), grow(ink, apart(P))), ink), [*flat(marks), *cuts]


def sword_k(P):
    s, W, h = P.serif, P.width["K"], P.H
    a = s + P.stem / 2
    x = a + P.stem / 2
    top = W - s * 1.35 - P.hair * 0.7
    slope = (top - x) / (h * 0.64)
    arm = stroke(P, x - h * 0.16 * slope, top, P.hair * 1.22, y0=h * 0.2, tr=s * 1.15)
    arm = clip(arm, poly((a, 0), (W + 99, 0), (W + 99, h), (a, h)))
    body = union(stroke(P, a, a, P.stem, bl=s, br=s * 0.7, tl=s, tr=s * 0.7), arm)
    y = h * 0.455
    start = (x + (y - h * 0.36) * slope + P.hair * 0.72 + h * 0.077, y - h * 0.052)
    ink, cuts = sword(P, start, (W + h * 0.13, -h * 0.33), P.stem * 0.92, h * 0.125, h * 0.13)
    marks = [m for m in flat(LETTERS["K"](P)[1]) if as_skia(m).bounds[2] < x + 1]
    return union(cut(body, grow(ink, apart(P))), ink), [*marks, *cuts]


def sword_q(P):
    """The sword passes over the ring; its hilt hangs in the counter."""
    body, marks = LETTERS["O"](replace(P, width=P.width | {"O": P.width["Q"]}))
    W, h = P.width["Q"], P.H
    ink, cuts = sword(
        P, (W * 0.37, h * 0.67), (W * 0.99, -h * 0.33), P.stem * 0.82, h * 0.2, h * 0.13
    )
    gap = grow(ink, apart(P))
    held = [cut(as_skia(m), gap) for m in flat(marks)]
    return union(cut(union(body), gap), ink), [*[m for m in held if len(list(m.contours))], *cuts]


def special(P, capital):
    """name of the set -> letter -> drawing, for one size of letter."""
    out = {JEWEL: {c: jewel(c) for c in "OQDCG"}, SWORD: {"K": sword_k, "Q": sword_q, "R": sword_r}}
    if capital:
        out[CROWN] = {c: crown(c) for c in SETS[CROWN]}
    return {k: {c: f(P) for c, f in v.items()} for k, v in out.items()}


# ---- figures ----------------------------------------------------------------


def slashed(P):
    """Zero with a stroke across its counter."""
    body, marks = LETTERS["O"](P)
    W, h = P.width["O"], P.H
    ring = max(as_skia(union(body)).contours, key=lambda c: abs(c.area))
    # the bar ends in the middle of the ring, so that the outside stays a plain oval
    x0, y0, x1, y1 = ring.bounds
    k = 0.92
    full = pathops.Path()
    full.addPath(ring)
    full = full.transform(k, 0, 0, k, (x0 + x1) / 2 * (1 - k), (y0 + y1) / 2 * (1 - k))
    along = np.array([W * 0.6, h * 0.66])
    side = np.array([-along[1], along[0]]) / np.hypot(*along) * P.thin * 0.475
    mid = np.array([W / 2, h / 2])
    bar = pathops.Path()
    corners = [mid - along - side, mid + along - side, mid + along + side, mid - along + side]
    bar.moveTo(*corners[0])
    for q in corners[1:]:
        bar.lineTo(*q)
    bar.close()
    return union(body, clip(bar, full)), marks


def small_figures(h):
    """Raised figures and the same figures on the baseline."""
    out = {}
    for name, sup in SUPERIOR.items():
        if name not in ("one", "two", "three"):
            out[sup] = (figure(name, 0.6, 0, h - 420), [])
        out[name + ".sups"] = (figure(name, 0.6, 0, h - 420), [])
        out[name + ".dnom"] = (figure(name, 0.6), [])
    return out


def raised(symbols_, P):
    """Punctuation that stands level with the capitals."""
    out, h = {}, P.H
    for names, dy in RAISED:
        for n in names.split():
            body, marks = symbols_[n]
            dy_ = dy * h
            out[n + ".case"] = (
                move(as_skia(union(body)), 0, dy_),
                [move(as_skia(m), 0, dy_) for m in flat(marks)],
            )
    return out
