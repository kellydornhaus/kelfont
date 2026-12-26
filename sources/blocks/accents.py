"""Accents from the family's own shapes, and every letter that carries one."""

import unicodedata

import numpy as np

import weights as W
from kit import Glyph, make, pick, smooth, tube

# (code, name of the joining mark, code of the mark that stands alone)
MARKS = [
    (0x300, "gravecomb", None),
    (0x301, "acutecomb", None),
    (0x302, "circumflexcomb", 0x2C6),
    (0x303, "uni0303", 0x2DC),
    (0x304, "macroncomb", None),
    (0x306, "brevecomb", 0x2D8),
    (0x307, "dotaccentcomb", 0x2D9),
    (0x308, "dieresiscomb", None),
    (0x30A, "ringcomb", 0x2DA),
    (0x30B, "hungarumlautcomb", 0x2DD),
    (0x30C, "caroncomb", 0x2C7),
    (0x326, "commaaccentcomb", None),
    (0x327, "cedillacomb", 0xB8),
    (0x328, "ogonekcomb", 0x2DB),
]
KEPT = {0x300, 0x301, 0x302, 0x308, 0x327}  # the family's own marks
BELOW = {0x326, 0x327, 0x328}
JOINING = [
    "macroncomb", "brevecomb", "dotaccentcomb", "ringcomb", "hungarumlautcomb", "caroncomb",
    "commaaccentcomb", "ogonekcomb",
]  # fmt: skip
TWICE = {
    "tildecomb": 0x303, "uni0304": 0x304, "uni0306": 0x306, "uni0307": 0x307, "uni030A": 0x30A,
    "uni030B": 0x30B, "uni030C": 0x30C, "uni0326": 0x326, "uni0328": 0x328,
}  # fmt: skip
SOFT = {100: 10, 400: 22, 900: 24}


def marks(g, round_):
    """{code: Glyph}, each standing on the baseline or hanging from it, centered."""
    soft = lambda w: 0 if round_ else SOFT[w]
    out = {c: g[n] for c, n, _ in MARKS if c in KEPT}

    def tilde(w):  # five straight cuts, like the other marks
        t = {100: 62, 400: 92, 900: 100}[w]
        r = {100: 150, 400: 176, 900: 186}[w]
        h = {100: 62, 400: 74, 900: 78}[w]
        p = [(-r, 0), (-r * 0.5, h), (r * 0.42, h * 0.12), (r, h * 1.1)]
        return [tube(p, t, soft(w), False)], 0

    out[0x303] = g["asciitilde"].heavier(0.2).scale(0.86, 1) if round_ else make(tilde)
    out[0x304] = g["macron"].scale(1.1, 1.0)
    out[0x307] = g["period"].heavier(0.2).scale(0.92)
    out[0x30A] = g["degree"].heavier(0.05).scale(0.82)
    out[0x30C] = g["circumflexcomb"].scale(1, -1)
    a = g["acutecomb"]
    out[0x30B] = a.scale(0.86, 1).plus(
        a.scale(0.86, 1).shift({100: 170, 400: 196, 900: 210})
    )
    out[0x326] = g["comma"].heavier(0.1).scale(0.74)

    def breve(w):
        t = {100: 74, 400: 104, 900: 114}[w]
        r = {100: 138, 400: 158, 900: 166}[w]
        h = {100: 128, 400: 146, 900: 152}[w]
        if round_:
            e = t * 0.76
            p = [(-r, h, -84), (0, 0, 0), (r, h - 3, 84, 176)]
            p += [(r - e, h + 3, 176, -98), (0, t * 0.88, 180), (e - r, h + 5, 98, 184)]
            p[0] = (-r, h, 184, -84)
            return [smooth(p)], 0
        p = [(-r, h), (-r * 0.5, t / 2 + 2), (r * 0.52, t / 2 - 2), (r, h - 4)]
        return [tube(p, t, soft(w), round_)], 0

    def ogonek(w):
        t = {100: 70, 400: 96, 900: 104}[w]
        if round_:
            p = [(2, 44), (-46, -52), (-40, -128), (66, -146)]
        else:
            p = [(26, 26), (-48, -60), (-30, -138), (74, -146)]
        return [tube(p, t, soft(w), round_)], 0

    out[0x306] = make(breve)
    out[0x328] = make(ogonek)
    done = {}
    for c, m in out.items():
        lift = {w: m.box(w)[3] if c in BELOW else m.box(w)[1] for w in m}
        done[c] = m.shift(lambda w, m=m: -m.middle(w)[0], lambda w, lift=lift: -lift[w])
    return done


def letters(glyphs, codes, marks, source, places):
    """Every accented letter: {name: Glyph}, and {base: {weight: x}} for marks.

    places holds the middle, bottom and top of the mark in each Regular letter.
    """
    names = {c: n for n, cs in codes.items() for c in cs}
    out, spots, like = {}, {}, {}
    gap = None
    for name, cs in codes.items():
        for code in cs[:1]:
            parts = unicodedata.normalize("NFD", chr(code))
            if len(parts) != 2 or ord(parts[1]) not in marks:
                continue
            base, mark = names[ord(parts[0])], ord(parts[1])
            if mark == 0x327 and parts[0] in "GgKkLlNnRr":
                mark = 0x326
            like[name] = base
            at, bottom, top = places[name]
            wide = source[base][1]
            b = glyphs[
                {"i": "dotlessi", "j": "uni0237"}.get(base, base)
                if mark not in BELOW
                else base
            ]
            low = mark in BELOW
            y = top if low else bottom
            if mark == 0x301 and base == "e":
                gap = bottom - W.box(source[base][0])[1][1]
            dx = {w: at + b.middle(w)[0] - b.middle(400)[0] for w in b}
            out[name] = [b, base, mark, dx, y, wide, low]
    for name, (b, base, mark, dx, y, wide, low) in out.items():
        g = glyphs[base]
        if base in "ij" and not low:
            y = b.box(400)[3] + gap
        kept = mark in KEPT and not (base in "ij" and not low)
        if not kept and not low:
            y = b.box(400)[3] + gap
        if mark == 0x326:
            y = min(b.box(400)[1], 0) - 40
        if mark == 0x328:
            y = 26 + (16 if base in "Uu" else 0)
            dx = {w: b.box(w)[2] - pick({100: 60, 400: 96, 900: 104}, w) for w in b}
        if name in ("uni010F", "uni013E", "uni0165"):
            out[name] = beside(glyphs, base)
            continue
        if name == "uni0123":  # g carries a turned comma above
            m = marks[mark].rotate(180)
            m = m.shift(0, {w: b.box(w)[3] + 34 - m.box(w)[1] for w in m})
        else:
            m = marks[mark].shift(
                0,
                {
                    100: y
                    + (18 if mark == 0x327 else 14 if base == "U" and not low else 0),
                    400: y,
                    900: y,
                },
            )
        if base in "iI" and mark in (0x302, 0x304, 0x308):  # no wider than its room
            mine = mark != 0x304 and base == "i"  # the other Regular ones stay
            for w in m:
                lo, _, hi, _ = m.box(w)
                k = 1 if w == 400 and not mine else min(1, (g[w][1] - 12) / (hi - lo))
                m[w] = [[s * (k, 1) for s in c] for c in m[w][0]], m[w][1]
        m = m.shift(dx)
        out[name] = Glyph({w: (b[w][0] + m[w][0], g[w][1]) for w in g})
        if mark in (0x301, 0x30C):
            spots.setdefault(base, dx)
    return out, like, spots, gap


def beside(glyphs, base):
    """d, l and t take their caron as a small raised wedge at the side."""
    g, q = glyphs[base], glyphs["quotesingle"].heavier(0.3).scale(0.86)
    out = Glyph()
    for w in g:
        room = {100: 34, 400: 26, 900: 24}[w]
        ys = [y for y in range(520, 700, 12) if g.edges(w, y + 0.5)]
        right = max(g.edges(w, y + 0.5)[-1] for y in ys)
        x0, _, x1, y1 = q.box(w)
        dx, dy = right + room - x0, 712 - y1
        out[w] = (
            g[w][0] + [[s + np.array([dx, dy]) for s in c] for c in q[w][0]],
            max(g[w][1], x1 + dx + room * 0.7),
        )
    return out
