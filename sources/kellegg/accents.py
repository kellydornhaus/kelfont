"""Glyphs put together from drawn ones: accents, small figures, tabular figures."""

import unicodedata

import numpy as np

from letters import ASC, CAP, OV, XH
from weights import MASTERS

ABOVE = {
    0x300: "grave", 0x301: "acute", 0x302: "circumflex", 0x303: "tilde",
    0x304: "macron", 0x306: "breve", 0x307: "dotaccent", 0x308: "dieresis",
    0x30A: "ring", 0x30B: "hungarumlaut", 0x30C: "caron",
}  # fmt: skip
SPACING = dict(
    grave=0x60, acute=0xB4, dieresis=0xA8, macron=0xAF, cedilla=0xB8, circumflex=0x2C6,
    caron=0x2C7, breve=0x2D8, dotaccent=0x2D9, ring=0x2DA, ogonek=0x2DB, tilde=0x2DC,
    hungarumlaut=0x2DD,
)  # fmt: skip
GAP, CAP_GAP = 44, 34  # air under a mark
LEAN = dict(acute=14, grave=-14, hungarumlaut=10)
# where a mark stands over the ink of a letter, left to right; the middle if absent
OVER = dict(
    a=0.52, b=0.18, d=0.80, h=0.16, k=0.16, f=0.56, t=0.44, r=0.56, E=0.54, L=0.20,
    J=0.72, dotlessj=0.70, G=0.54, C=0.54, c=0.54, e=0.52, F=0.5, T=0.5, longs=0.5,
)  # fmt: skip
UNDER = dict(r=0.18, R=0.5, L=0.5, K=0.5, k=0.5, l=0.5, G=0.54, t=0.6, T=0.5)
TALL = "bdfhkl"
SLIT = {"d": 30, "l": 30, "t": -48, "L": -130}  # caron as a comma beside the letter
FIGURES = "zero one two three four five six seven eight nine".split()
TUCK = {400: 8, 700: -36, 900: -72}  # room after such a letter
CLEAR = {400: 30, 700: 20, 900: 10}  # least room beside a wide mark
SMALL = {400: 590, 700: 860, 900: 985}  # heavier drawings, to be made small


def box(cs):
    p = np.array([q for c in cs for s in c for q in (s[0], s[-1])])
    return p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max()


def move(cs, dx, dy, k=1.0):
    d = np.array([dx, dy], float)
    return [[[np.round(q * k + d) for q in s] for s in c] for c in cs]


def spot(name, cs, table):
    x0, _, x1, _ = box(cs)
    return x0 + (x1 - x0) * table.get(name, 0.5)


def tall(name):
    return name[0].isupper() or name in TALL


def roof(name):
    return (ASC if name in TALL else CAP + OV) if tall(name) else XH + OV


def small(glyphs, name, k):
    """A glyph at a fraction of its size, drawn from a heavier weight."""
    per, _, _ = glyphs[name]
    ks = sorted(per)
    out, wide = {}, {}
    for w in per:
        at = SMALL[w]
        lo, hi = (ks[0], ks[1]) if at < ks[1] else (ks[1], ks[2])
        t = (at - lo) / (hi - lo)
        cs = [
            [[p + (q - p) * t for p, q in zip(a, b)] for a, b in zip(c, d)]
            for c, d in zip(per[lo], per[hi])
        ]
        x0, _, x1, _ = box(cs)
        out[w] = move(cs, -x0 * k, 0, k)
        wide[w] = (x1 - x0) * k
    return out, wide


def row(parts, l, r):
    """Shapes side by side: (masters, {weight: width}, gap before, height)."""
    out, adv = {w: [] for w in MASTERS}, {}
    for w in MASTERS:
        x = l - 0.3 * MASTERS[w]["dx"]
        side = x - l
        for per, wide, gap, y in parts:
            x += gap
            out[w] += move(per[w], x, y)
            x += wide[w]
        adv[w] = round(x + r + side)
    return out, adv


def plain(glyphs, name):
    per = glyphs[name][0]
    at = {w: box(per[w]) for w in per}
    moved = {w: move(per[w], -at[w][0], 0) for w in per}
    return moved, {w: at[w][2] - at[w][0] for w in per}


def accented(glyphs, base, mark, over=True):
    """A letter with a mark above or below it."""
    per, wide, _ = glyphs[base]
    cap = tall(base)
    top = glyphs[mark + (".cap" if cap else "comb")][0] if over else glyphs[mark][0]
    narrow = over and base in ("dotlessi", "dotlessj", "I", "l")
    if narrow and mark != "ring":
        slim = np.array([0.86, 1])
        top = {w: [[[q * slim for q in s] for s in c] for c in top[w]] for w in top}
    out, adv = {}, dict(wide)
    for w in per:
        x0, _, x1, _ = box(top[w])
        x = spot(base, per[w], OVER if over else UNDER) - (x0 + x1) / 2
        x += LEAN.get(mark, 0) * (0.8 if cap else 1)
        y = roof(base) + (CAP_GAP if cap else GAP) if over else 0
        out[w] = per[w] + move(top[w], x, y)
        if narrow:  # room for a mark wider than its letter
            pad = max(
                0,
                round(CLEAR[w] - box(out[w])[0]),
                round(box(out[w])[2] + CLEAR[w] - wide[w]),
            )
            if base == "dotlessj":
                pad = max(0, round(box(out[w])[2] + CLEAR[w] - wide[w]))
            out[w] = move(out[w], pad if base != "dotlessj" else 0, 0)
            adv[w] = wide[w] + (2 if base != "dotlessj" else 1) * pad
    return out, adv


def beside(glyphs, base, mark, gap):
    """A letter with a comma close to its right shoulder."""
    per, wide, _ = glyphs[base]
    top = glyphs[mark][0]
    out, adv = {}, {}
    for w in per:
        right = box(per[w])[2] + gap
        out[w] = per[w] + move(top[w], right - box(top[w])[0], 0)
        adv[w] = max(wide[w], round(box(out[w])[2] + TUCK[w]))
    return out, adv


def compose(glyphs):
    """Add every made-up glyph; returns {name: the letter it kerns like}."""
    like = {}

    def put(name, made, code=None, base=None):
        glyphs[name] = (*made, code)
        if base:
            like[name] = base

    for code in [*range(0xC0, 0x180), *range(0x218, 0x21C)]:
        parts = unicodedata.decomposition(chr(code)).split()
        if len(parts) != 2 or parts[0].startswith("<"):
            continue
        letter, mark = chr(int(parts[0], 16)), int(parts[1], 16)
        name, base = (
            f"uni{code:04X}",
            {"i": "dotlessi", "j": "dotlessj"}.get(letter, letter),
        )
        if mark in ABOVE:
            if mark == 0x30C and letter in SLIT:
                put(
                    name,
                    beside(glyphs, letter, "caronslit", SLIT[letter]),
                    code,
                    letter,
                )
            else:
                put(name, accented(glyphs, base, ABOVE[mark]), code, letter)
        elif mark == 0x326 or (mark == 0x327 and letter not in "CScsTt"):
            if letter == "g":
                per, wide = accented(glyphs, "g", "turnedcomma")
                put(name, (per, wide), code, "g")
            else:
                put(
                    name,
                    accented(glyphs, letter, "commaaccentcomb", False),
                    code,
                    letter,
                )
        else:
            tail = "cedilla" if mark == 0x327 else "ogonek"
            per, wide, _ = glyphs.pop(letter + tail)
            put(name, (per, wide), code, letter)

    for name, code in SPACING.items():
        put(name + "spacing", row([(*plain(glyphs, name + "comb"), 0, 0 if name in ("cedilla", "ogonek") else XH + OV + GAP)], 40, 40), code)  # fmt: skip

    size, lift = 0.58, CAP * 0.42 + 10
    raised = {n: small(glyphs, n, size) for n in FIGURES[:5] + ["C", "R", "T", "M"]}
    for n, name, code in (("one", "onesuperior", 0xB9), ("two", "twosuperior", 0xB2), ("three", "threesuperior", 0xB3)):  # fmt: skip
        put(name, row([(*raised[n], 0, lift)], 24, 24), code)
    bar = plain(glyphs, "fraction")
    for a, b, name, code in (("one", "four", "onequarter", 0xBC), ("one", "two", "onehalf", 0xBD), ("three", "four", "threequarters", 0xBE)):  # fmt: skip
        put(name, row([(*raised[a], 0, lift - 10), (*bar, -92, 0), (*raised[b], -92, 0)], 24, 24), code)  # fmt: skip
    put("percent", row([(*raised["zero"], 0, lift - 10), (*bar, -70, 0), (*raised["zero"], -70, 0)], 26, 26), 0x25)  # fmt: skip
    tm = [small(glyphs, n, 0.5) for n in "TM"]
    put("trademark", row([(*tm[0], 0, 360), (*tm[1], 34, 360)], 20, 30), 0x2122)

    disc, wide, _ = glyphs.pop("circled")
    for n, name, code, k, dx in (("C", "copyright", 0xA9, 0.52, -6), ("R", "registered", 0xAE, 0.48, 14)):  # fmt: skip
        mid, m = small(glyphs, n, k)
        out = {}
        for w in disc:
            x0, y0, x1, y1 = box(disc[w])
            x = (x0 + x1 - m[w]) / 2 + dx
            out[w] = disc[w] + move(mid[w], x, (y0 + y1 - CAP * k) / 2)
        put(name, (out, wide), code)

    under = plain(glyphs, "ordbar")
    del glyphs["ordbar"]
    for n, name, code in (("a", "ordfeminine", 0xAA), ("o", "ordmasculine", 0xBA)):
        s, m = small(glyphs, n, 0.62)
        per = {w: s[w] + move(under[0][w], (m[w] - 280) / 2, -150) for w in s}
        put(name, row([(per, m, 0, 392)], 24, 24), code)
    s, m = small(glyphs, "o", 0.66)
    per = {w: s[w] + move(under[0][w], (m[w] - 280) / 2, -150) for w in s}
    put("numero", row([(*plain(glyphs, "N"), 0, 0), (per, m, 66, 320)], 60, 28), 0x2116)

    adv = glyphs["zero"][1]
    for n in FIGURES:
        per = glyphs[n][0]
        out = {}
        for w in per:
            x0, _, x1, _ = box(per[w])
            out[w] = move(per[w], round((adv[w] - x0 - x1) / 2), 0)
        put(n + ".tnum", (out, adv))

    put("uni0149", row([(*plain(glyphs, "quoteright"), 0, 0), (*plain(glyphs, "n"), 26, 0)], 20, 46), 0x149, "n")  # fmt: skip
    put("IJ", row([(*plain(glyphs, "I"), 0, 0), (*plain(glyphs, "J"), 84, 0)], 62, 58), 0x132)  # fmt: skip
    put("ij", row([(*plain(glyphs, "i"), 0, 0), (*plain(glyphs, "j"), 0, 0)], 52, 52), 0x133)  # fmt: skip
    for n, dx, code in (("L", -150, 0x13F), ("l", 44, 0x140)):
        put(f"uni{code:04X}", beside(glyphs, n, "periodcentered", dx), code)
    return like


def anchors(glyphs, w):
    """Where loose marks hold on: {glyph: (above, below)}, and the marks' own."""
    base, above, below = {}, {}, {}
    for n, (per, _, code) in glyphs.items():
        cs = per[w]
        if n.endswith("comb"):
            x = round((box(cs)[0] + box(cs)[2]) / 2)
            if n in ("commaaccentcomb", "cedillacomb", "ogonekcomb"):
                below[n] = (x, 0)
            else:
                above[n] = (x - LEAN.get(n[:-4], 0), -GAP)
        elif len(n) == 1 or n in ("AE", "OE", "ae", "oe", "Oslash", "oslash", "dotlessi", "dotlessj"):  # fmt: skip
            y = roof(n) if len(n) == 1 or tall(n) else XH + OV
            if n == "i":
                y = box(cs)[3]
            base[n] = (
                (round(spot(n, cs, OVER)), y),
                (round(spot(n, cs, UNDER)), 0),
            )
    return base, above, below
