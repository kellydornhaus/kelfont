"""Letters that stay off until they are asked for: rose windows, pointed arches, long tails, plain ones."""

import math
import string
import sys
import unicodedata
from pathlib import Path

import tracery as t

sys.path.append(str(Path(__file__).resolve().parent.parent / "shared"))
from weights import Change, from_skia, reweigh, to_skia

ROSE, ARCH, TAIL, PLAIN = "rose", "arch", "tail", "plain"
TAGS = {ROSE: "ss01", ARCH: "ss02", TAIL: "ss03", PLAIN: "ss04"}
TITLES = {ROSE: "Rose windows", ARCH: "Pointed arches", TAIL: "Long tails", PLAIN: "Plain letters"}
BLOCKS = {ROSE: 0xE100, ARCH: 0xE200, TAIL: 0xE300, PLAIN: 0xE400}
PAIRS = 0xE500
DRAW = t.draw
SETS = {ROSE: "OQDC", ARCH: "AHMNUW", TAIL: "KQR"}
SETS = {k: v + v.lower() for k, v in SETS.items()}
SETS[PLAIN] = string.ascii_letters + string.digits + "&ÆæŒœØøßẞÐðĐđĦħŁłŦŧÞþŊŋıſĸ"


def rose(x, y, r, small):
    """A round window of six pointed lights between two finials. Returns (ink, lights)."""
    ink = t.union(
        t.ellipse(x, y, r, r),
        t.leaf(x, y + r * 1.32, r * 0.46, r * 1.05),
        t.leaf(x, y - r * 1.32, r * 0.46, r * 1.05),
    )
    lights = []
    for i in range(6):
        a = i * math.pi / 3
        d = r * 0.53
        lights.append(t.leaf(x + math.sin(a) * d, y + math.cos(a) * d, r * 0.36, r * 0.62, -a))
    return ink, lights


def rosed(c):
    d = t.Letter(c.islower())
    shape = getattr(d, c.upper())()
    pick = d.choose
    x, r = {
        "O": (pick(302, 233.5), pick(98, 80)),
        "Q": (pick(302, 233.5), pick(98, 80)),
        "D": (pick(345, 268), pick(88, 71)),
        "C": (pick(318, 246), pick(98, 80)),
        "G": (pick(300, 232), pick(92, 74)),
    }[c.upper()]
    if d.small and not d.lights:
        d.lights.append(t.leaf(d.x, 276, 29, 76))
    return d, shape, rose(x, d.h / 2 + (12 if c.upper() == "G" else 0), r, d.small)


def lancet(x0, x1, foot, spring, top):
    """An opening with straight sides below a pointed arch."""
    m, r = (x0 + x1) / 2, (x1 - x0) / 2
    d = top - spring
    return t.path(
        (x0, foot),
        (x1, foot),
        (x1, spring),
        (x1, spring + d * 0.5, m + r * 0.46, top - d * 0.2, m, top),
        (m - r * 0.46, top - d * 0.2, x0, spring + d * 0.5, x0, spring),
    )


def arcade(d, spans, wide, feet):
    """Uprights joined by pointed arches: the letters N and M. wide: width of each upright."""
    h, th = d.h, d.t
    xs = [d.x]
    for s in spans:
        xs.append(xs[-1] + s)
    ink, holes = [], []
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        l, r = a + wide[i] / 2, b - wide[i + 1] / 2
        rise = h * 0.52
        ink.append(
            t.cut(
                lancet(l - th * 0.95, b + wide[i + 1] / 2, 0, rise * 1.02, h + 9),
                t.box(-99, -9, l - wide[i] * 0.4, h * 2),
            )
        )
        holes.append(lancet(l, r, -9, rise, h - th * 1.55))
    body = t.cut(t.union(*ink), *holes)
    parts = [d.stem(xs[0], wide[0], "bt", half="t")]
    for x, w in zip(xs[1:], wide[1:]):
        parts += [t.box(x - w / 2, 0, x + w / 2, h * 0.52), d.foot(x, w, False)]
    d.lights = []
    big = [x for x, w in zip(xs, wide) if w == d.w]
    for i, x in enumerate(big):
        if d.small:
            d.lights.append(t.leaf(x, h * 0.5 if i == 0 else h * 0.36, 29, 76))
        else:
            d.lights.append(t.window(x, 80, x, h - 80 if i == 0 else h * 0.66))
    return t.union(body, *parts)


def arched(c):
    """A, H, M, N, U and W built on pointed arches."""
    d = t.Letter(c.islower())
    big, h, w, th, x = c.upper(), d.h, d.w, d.t, d.x
    pick = d.choose
    if big in "NU":
        shape = arcade(d, [pick(352, 262)], [w, w], 2)
    elif big in "MW":
        shape = arcade(d, [pick(290, 217)] * 2, [w, th * 1.25, w], 3)
    elif big == "H":
        r = x + pick(372, 284)
        a, b = x + w / 2, r - w / 2
        y = h * 0.4
        arch = t.cut(
            lancet(a - 3, b + 3, y - h * 0.045, y + max(th * 1.15, h * 0.1), y + h * 0.33),
            lancet(a, b, y - h * 0.045 - 9, y - h * 0.045, y + h * 0.33 - th * 1.55),
        )
        shape = t.union(d.stem(x), d.stem(r), arch)
        if d.small:
            d.lights = [t.leaf(v, h / 2, 29, 76) for v in (x, r)]
    else:
        l, r = d.f + th * 0.55, d.f + pick(440, 330)
        lo, hi = l - th * 0.55, r + w / 2
        rise = h * 0.46
        shape = t.cut(
            lancet(lo, hi, 0, rise, h + 9), lancet(l + th * 0.55, r - w / 2, -9, rise, h - th * 1.9)
        )
        y = h * 0.27
        shape = t.union(
            shape, d.foot(l, th * 1.1, False), d.foot(r, w, False),
            t.box(l, y, r, y + th), t.boss((l + th * 0.55 + r - w / 2) / 2, y + th / 2, th * 0.88),
        )  # fmt: skip
        d.lights = [t.leaf(r, h * 0.4, 29, 76) if d.small else t.window(r, 78, r, h * 0.62)]
    if big in "UW":
        width = shape.bounds[2] + shape.bounds[0]
        turn = lambda p: p.transform(-1, 0, 0, -1, width, h)
        return d, turn(shape), [turn(p) for p in d.lights]
    return d, shape, d.lights


def scaled(k, *nodes):
    return t.path(*(tuple(v * k for v in n) for n in nodes))


def tailed(c):
    """K, Q and R with a tail that runs on below the next letter and ends in a point."""
    d = t.Letter(c.islower())
    big = c.upper()
    k = 1 if c.isupper() else t.SMALL / t.CAP
    g = t.TEXT or d.small
    lift = 1.0 if not t.TEXT else 1.06
    if big == "Q":
        shape, r = d.oval()
        low = shape.bounds[1] / k + 0.5
        lights = [d.rib(r), d.rib(r, True)] if not d.small else [t.leaf(54, d.h / 2, 29, 73)]
        tail = scaled(
            k,
            (196, 96),
            (300, 168, 392, 80, 470, -20),
            (556, -128, 730, -152, 930, -84),
            (936, -98),
            (800, -196 * lift, 560, -238 * lift, 420, -128),
            (366, -74, 356, low, 300, low),
            (196, 28),
        )
        lights.append(
            scaled(
                k, (456, -66), (530, -160, 640, -166, 742, -152), (640, -196, 520, -186, 456, -66)
            )
        )
        return d, t.union(shape, tail), lights
    if big == "R":
        d.R("P")
        body = d.R("P")
        d.lights = d.lights[:2]
        tail = scaled(
            k,
            (192, 362),
            (324, 355),
            (470, 330, 470, 118, 560, 6),
            (640, -92, 790, -120, 960, -62),
            (967, -76),
            (830, -190 * lift, 610, -214 * lift, 470, -92),
            (350, 14, 350, 327, 192, 327),
        )
        lights = d.lights + [
            scaled(k, (376, 296), (452, 200, 440, 40, 640, -116), (450, -70, 432, 160, 376, 296))
        ]
        return d, t.union(body, tail), lights
    x, h, w, th = d.x, d.h, d.w, d.t
    whole = d.K()
    lights = d.lights[1:]
    # keep the stem and the high arm, trade the leg for a tail
    e = x + w / 2
    r, b = d.choose(530, 392), h * 0.41
    lean = (r - th * 0.67 - e + 35) / (h - b + 26)  # the arm's own slope
    under = lambda y: r + th * 0.62 - (h - y) * lean
    body = t.cut(
        whole,
        t.path(
            (e + d.f + 4, -5),
            (900, -5),
            (900, h * 0.6),
            (under(h * 0.6), h * 0.6),
            (under(h * 0.36), h * 0.36),
            (e, h * 0.3),
            (e, d.d),
            (e + d.f + 4, d.d),
        ),
    )
    tail = scaled(
        k,
        (252, 346),
        (330, 457),
        (430, 310, 480, 110, 560, 6),
        (640, -92, 790, -120, 960, -62),
        (967, -76),
        (830, -190 * lift, 610, -214 * lift, 470, -92),
        (380, -10, 350, 200, 252, 346),
    )
    lights = lights + [
        scaled(k, (346, 366), (440, 210, 478, 30, 640, -112), (462, -70, 420, 180, 346, 366))
    ]
    assert g is not None
    return d, t.union(body, tail), lights


# ---- figures and signs ------------------------------------------------------


def slashed():
    # the bar ends in the middle of the ring, so that the outside stays a plain oval
    outer = max(t.number("0").contours, key=lambda c: abs(c.area))
    rim = t.po.Path()
    rim.addPath(outer)
    x0, y0, x1, y1 = rim.bounds
    k = 1 - 36 / (x1 - x0)
    rim = rim.transform(k, 0, 0, k, (x0 + x1) / 2 * (1 - k), (y0 + y1) / 2 * (1 - k))
    bar = t.rod(130, 60, 450, 700, 66 if t.TEXT else 54)
    return t.union(t.number("0"), t.po.op(bar, rim, t.po.PathOp.INTERSECTION))


def small_figure(c):
    """A figure drawn small, with strokes heavy enough to stand beside large ones."""
    p = t.plain(t.number_outline(c), 24500).transform(0.57, 0, 0, 0.57)
    cs = reweigh(
        from_skia(p), [False] * len(list(p.contours)), Change(0.24, 0.42, 1, 0), (433,), 0.57
    )
    return to_skia(cs)


# how far each sign rises to stand level with the capitals
RAISED = {"-–—": 72, "‹›«»": 98, "·•": 78, "()[]{}": 53, "¡¿": 136}


def flat_footed(c):
    """A letter whose feet and heads are straight, not hollow."""
    kept, t.cup = t.cup, lambda p, h: p
    p = t.settled(DRAW(c))
    t.cup = kept
    return p


def pair(seq):
    if seq != "la":
        return t.ligature(seq)
    kept, t.draw = t.draw, flat_footed
    p = t.ligature(seq)
    t.draw = kept
    return p


def more_pairs(seq):
    """Joined letters beside those of tracery.ligature."""
    a, b = seq
    form = flat_footed if seq in ("ll", "EA", "ea") else lambda c: t.settled(t.draw(c))
    first, second = form(a), form(b)
    d, small = t.Letter(a.islower()), a.islower()
    h, f, w, th, x = d.h, d.f, d.w, d.t, d.x
    u = first.bounds[2]
    k = 1 if not small else t.SMALL / t.CAP
    pair = seq.upper()
    if pair == "ME":
        # the last stem of the first letter carries the second
        edge = f + w - 22 * k
        shared = u - 2 * f - w
        return t.union(
            t.cut(first, t.box(u - f, -1, u + 1, h + 1)),
            t.move(t.cut(second, t.box(-2, -1, edge, h + 1)), shared),
            t.box(shared, 0, u - f - 12, 16 * k),
            t.box(shared, h - 16 * k, u - f - 12, h),
        )
    if pair in ("NE", "ND"):
        # a heavy stem takes the place of the thin one
        r = (x + d.choose(380, 290) if pair[0] == "N" else d.choose(565, 432)) - t.draw(a).bounds[0]
        delta = r - th / 2 - f
        first = t.cut(first, t.box(r - th / 2 - f - 9, h - d.d - 2, u + 1, h + 1))
        if pair[0] == "N":
            first = t.cut(first, t.box(-1, -30, u + 1, 0))
        second = t.cut(second, t.box(-2, -1, f, d.d + 2))
        return t.union(first, t.move(second, delta))
    if pair == "LL":
        delta = u - 72 * k
        first = t.cut(first, t.box(f + w + 2, 0, u + 1, 267 * k))
        second = t.cut(second, t.box(-2, th, f, h * 0.4))
        return t.union(first, t.move(second, delta), t.box(f + w - 5, 0, delta + x, th))
    if pair == "OO":
        body = d.oval()[0]
        shift = d.choose(451, 340)
        lights = (
            [] if t.TEXT else [t.leaf(54, h / 2, 29, 73), t.leaf(shift + 467 - 54, h / 2, 29, 73)]
        )
        return t.cut(t.union(body, t.move(body, shift)), *lights)
    if pair in ("ST", "CT"):
        q = t.cut(second, t.box(-1, h - 182, 161.5, h + 5))
        first = t.cut(first, t.box(u - 60, h, u + 20, h + 30))  # the bar runs on from the beak
        return t.union(
            first, t.move(q, u - 39), t.box(330 if pair[0] == "S" else 392, h - th, u + 126, h)
        )
    if pair == "EA":
        delta = u - d.choose(52, 40)
        foot = delta + d.choose(99, 76) - t.draw(b).bounds[0]
        first = t.cut(
            first, t.box(u - 172 * k, th, u + 20, 250 * k), t.box(u - 40 * k, -1, u + 20, 250 * k)
        )
        return t.union(first, t.move(second, delta), t.box(u - 176 * k, 0, foot, th))
    if pair == "LO":
        # a smaller O stands on the foot of the L
        q = t.plain(t.draw("o"), 15500).transform(0.8, 0, 0, 0.8)
        solid = [False] * len(list(q.contours))
        q = t.settled(to_skia(reweigh(from_skia(q), solid, Change(0.2, 0.2, 1, 0), (442,), 0.8)))
        x0, y = f + w + 34, th + 52
        end = x0 + q.bounds[2] + 4
        arm = t.path(
            (x, 0),
            (end, 0),
            (end + 12, th + 34),
            (end - 2, th + 34),
            (end - 12, th + 8, end - 30, th, end - 60, th),
            (x, th),
        )
        stem = t.cut(first, t.box(f + w, -1, u + 20, h * 0.45))
        return t.union(stem, arm, t.move(q, x0, y + 8))
    raise ValueError(seq)


MORE = ["TE", "te", "th", "NE", "ne", "ND", "nd", "ME", "me", "EA", "ea", "LO", "Lo", "ll", "la", "oo", "st", "ct"]  # fmt: skip


def dotted():
    p = t.draw("i")
    return t.union(p, t.move(t.mark("\u0307"), *t.anchor("i", p, "\u0307")))


def drawings(text):
    """name -> (shape, left, right, code, the plain letters that lend their kerning to its two sides)."""
    t.TEXT = text
    out = {}
    make = {
        ROSE: lambda c: rosed(c),
        ARCH: lambda c: arched(c),
        TAIL: lambda c: tailed(c),
    }
    for kind, chars in SETS.items():
        for c in chars:
            name = f"{t.gname(c)}.{kind}"
            code = BLOCKS[kind] + ord(c) if c.isascii() else None
            if kind == PLAIN:
                if text:
                    continue  # these letters are plain already
                shape = solid(c)
                l, r = t.glyph(c)[1:]
                out[name] = shape, l, r, code, c + c
                continue
            if kind == ROSE:
                d, shape, (ink, panes) = make[kind](c)
                shape = t.union(shape, t.cut(ink, *panes))
                lights = d.lights
            else:
                d, shape, lights = make[kind](c)
            if c.upper() not in "DR":
                shape = t.cup(shape, d.h)
            if not text:
                shape = t.cut(shape, *lights)
            l, r = t.BEARINGS[c.upper()]
            like = c
            if kind == ARCH:
                l, r = t.BEARINGS["H"]
                like = "h" if c.islower() else "H"
            if kind == TAIL:
                # the tail hangs below the next letter
                base = t.draw(c).bounds
                r -= shape.bounds[2] - base[2] + (10 if c.upper() == "K" else 0)
            out[name] = shape, l, r, code, like + like
    for c in t.DIGITS:
        if not text:
            out[f"{t.gname(c)}.plain.tnum"] = solid(c), None, None, None, None
    out["zero.slash"] = slashed(), 38, 38, None, "00"
    out["zero.slash.tnum"] = slashed(), None, None, None, None
    for c in t.DIGITS:
        p = small_figure(c)
        out[f"{t.gname(c)}.sups"] = t.move(p, 0, t.CAP - 433), 18, 18, None, None
        out[f"{t.gname(c)}.dnom"] = p, 18, 18, None, None
    for c in "0456789":
        code = 0x2070 + int(c)
        out[t.gname(chr(code))] = t.move(small_figure(c), 0, t.CAP - 433), 30, 30, code, None
    out["fraction"] = t.rod(0, -12, 300, 772, 58 if text else 50), -78, -78, 0x2044, None
    for chars, dy in RAISED.items():
        for c in chars:
            shape, l, r = t.glyph(c)
            out[f"{t.gname(c)}.case"] = t.move(shape, 0, dy), l, r, None, None
    out["i.dot"] = dotted(), *t.BEARINGS["I"], None, "ii"
    for i, seq in enumerate(MORE):
        shape = pair(seq) if seq in ("TE", "te", "th", "la") else more_pairs(seq)
        l, r = t.BEARINGS[seq[0].upper()][0], t.BEARINGS[seq[1].upper()][1]
        if seq == "oo":
            l, r = l + 9, r + 8
        if seq in ("Lo", "LO"):
            r = 26
        out[t.lname(seq)] = shape, l, r, PAIRS + i, seq[1] + seq[0]
    return out


def solid(c):
    """The plain form: the letter before its windows are cut."""
    if c in t.DIGITS:
        return t.plain(t.number_outline(c), 24500)
    if c == "&":
        return t.plain(t.ampersand(), 16000)
    kept, t.TEXT = t.TEXT, True
    shape = t.glyph(c)[0]
    t.TEXT = kept
    return shape


# ---- layout -----------------------------------------------------------------

LOW = [".", "…", ",", ";", "‚", "„", "(", ")", "[", "]", "{", "}", "/", "\\", "|", "_", "Q", "q"]


def layout(names, chars):
    """Feature code for everything drawn here."""
    fig = [t.gname(c) for c in t.DIGITS]
    up, down = ([f"{n}.{k}" for n in fig] for k in ("sups", "dnom"))
    every = lambda ns: "[" + " ".join(ns) + "]"
    have = set(chars)
    lower = [
        (c, c.lower()) for c in chars if c.isupper() and len(c.lower()) == 1 and c.lower() in have
    ]
    lower = [(t.gname(a), t.gname(b)) for a, b in lower] + [("Idotaccent", "i.dot")]
    turk = "".join(
        f"language {k} exclude_dflt; sub i by i.dot;\n" for k in ("TRK", "AZE", "CRT", "KAZ", "TAT")
    )
    rom = "".join(
        f"language {k} exclude_dflt; "
        + " ".join(f"sub {t.gname(a)} by {t.gname(b)};" for a, b in ("ŞȘ", "şș", "ŢȚ", "ţț"))
        + "\n"
        for k in ("ROM", "MOL")
    )
    out = [
        "languagesystem DFLT dflt;\nlanguagesystem latn dflt;",
        *(f"languagesystem latn {k};" for k in ("TRK", "AZE", "CRT", "KAZ", "TAT", "ROM", "MOL")),
        f"feature locl {{ script latn;\n{turk}{rom}}} locl;",
        f"@FIGURE = {every(fig)};\n@UP = {every(up)};\n@DOWN = {every(down)};",
        """feature frac {
  lookup line { sub @FIGURE [slash fraction]' @FIGURE by fraction; } line;
  lookup above { rsub @FIGURE' [fraction @UP] by @UP; } above;
  lookup below { sub [fraction @DOWN] @FIGURE' by @DOWN; } below;
} frac;""",
        *(
            f"feature {k} {{ sub @FIGURE by {v}; }} {k};"
            for k, v in (("sups", "@UP"), ("numr", "@UP"), ("dnom", "@DOWN"))
        ),
        f"feature ordn {{ sub [A a O o] by {every(t.gname(c) for c in 'ªªºº')}; }} ordn;",
        f"feature c2sc {{ sub {every(a for a, _ in lower)} by {every(b for _, b in lower)}; }} c2sc;",
    ]
    return "\n".join(out)


def late_layout(names):
    """Sets that follow the figures and the joined letters."""
    out = ["feature zero { sub zero by zero.slash; sub zero.tab by zero.slash.tnum; } zero;"]
    case = [n for n in names if n.endswith(".case")]
    out.append("feature case { " + " ".join(f"sub {n[:-5]} by {n};" for n in case) + " } case;")
    for kind, tag in TAGS.items():
        have = [n for n in names if n.endswith("." + kind)]
        if not have:
            continue
        rows, marks = [], []
        if kind == TAIL:
            low = " ".join(t.gname(c) for c in LOW)
            rows.append(f"ignore sub [{' '.join(n[: -len(kind) - 1] for n in have)}]' [{low}];")
        mark = "'" if kind == TAIL else ""
        rows += [f"sub {n[: -len(kind) - 1]}{mark} by {n};" for n in have]
        if kind == PLAIN:
            rows += [f"sub {t.gname(c)}.tab by {t.gname(c)}.plain.tnum;" for c in t.DIGITS]
        for c in t.LATIN:
            d = unicodedata.normalize("NFD", c)
            if len(d) == 2 and f"{d[0]}.{kind}" in have:
                m = "̦" if d[1] == "̧" and d[0].upper() in "GKLNR" else d[1]
                marks.append(f"sub {t.gname(c)} by {d[0]}.{kind} {t.gname(m)};")
        out.append(
            f'feature {tag} {{ featureNames {{ name "{TITLES[kind]}"; }};\n'
            + f"lookup {kind}s {{ {' '.join(rows)} }} {kind}s;\n"
            + f"lookup {kind}marks {{ {' '.join(marks)} }} {kind}marks;\n}} {tag};"
        )
    return "\n".join(out)
