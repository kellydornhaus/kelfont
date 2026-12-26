"""Sidebearings and kerning: measured white between letters, then corrections made by eye."""

from functools import cache

import numpy as np

from adjust import KERN_BY_EYE, SIDES_BY_EYE
from charset import BASE_OF, COMPOSITES, DIGITS, DRAWN, SYMBOLS, UPPER
from geom import flatten

STEP = 10
YS = np.arange(-260, 1001, STEP) + 0.5
FAR = 1e6
LOWER = UPPER.lower()
# distance between the serifs of two H's, by style and size
OPEN = {"Display": {"cap": 72, "small": 68}, "Text": {"cap": 83, "small": 82}}
LEAST = {"Display": 24, "Text": 28}  # serifs never come closer than this
AIR = 54  # white kept around punctuation
DEEP = 150  # white further in than this belongs to the letter, not to the gap


def profile(cs):
    """Left and right ink at each height, in the glyph's own coordinates."""
    lo, hi = np.full(len(YS), FAR), np.full(len(YS), -FAR)
    for c in cs:
        p = np.array(flatten(c, 16), float)
        q = np.roll(p, -1, 0)
        for (x0, y0), (x1, y1) in zip(p, q):
            if y0 == y1:
                continue
            a, b = min(y0, y1), max(y0, y1)
            i0, i1 = np.searchsorted(YS, a), np.searchsorted(YS, b)
            if i1 > i0:
                x = x0 + (YS[i0:i1] - y0) * (x1 - x0) / (y1 - y0)
                lo[i0:i1] = np.minimum(lo[i0:i1], x)
                hi[i0:i1] = np.maximum(hi[i0:i1], x)
    return lo, hi


def is_small(n):
    n = BASE_OF.get(n, n)
    return n in LOWER or n in {v[1] for v in DRAWN.values()}


class Spacer:
    """Works out the gap between the ink boxes of two neighbors."""

    def __init__(self, style, glyphs):
        self.style = style
        self.p = {}
        for n, cs in glyphs.items():
            lo, hi = profile(cs)
            ink = hi > -FAR
            x0, x1 = lo[ink].min(), hi[ink].max()
            ys = YS[ink]
            self.p[n] = (lo - x0, x1 - hi, ys.min(), ys.max(), x0, x1)
        self.gap = cache(self._gap)
        o = OPEN[style]
        self.white = {
            True: self.area("h", "h", o["small"]),
            False: self.area("H", "H", o["cap"]),
        }
        self.o = o

    def zone(self, a, b):
        A, B = self.p[a], self.p[b]
        lo, hi = max(A[2], B[2], -14), min(A[3], B[3])
        top = 510 if is_small(a) or is_small(b) else 700
        hi = min(hi, top)
        if min(A[3] - A[2], B[3] - B[2]) < 330:
            lo, hi = max(lo - 70, 0), min(hi + 70, top)
        return (YS >= lo) & (YS <= hi)

    def recess(self, a, b):
        z = self.zone(a, b)
        r = np.minimum(self.p[a][1][z], DEEP * 2) + np.minimum(self.p[b][0][z], DEEP * 2)
        return r

    def area(self, a, b, d):
        r = self.recess(a, b)
        return float(np.minimum(r + d, DEEP + self.o_mid()).mean()) if len(r) else None

    def o_mid(self):
        return OPEN[self.style]["cap"]

    def clear(self, a, b, least=None):
        """Smallest gap that keeps the ink of a and b apart in every direction."""
        m = LEAST[self.style] if least is None else least
        ra, lb = self.p[a][1], self.p[b][0]
        best = -FAR
        n = len(YS)
        for k in range(-int(m // STEP), int(m // STEP) + 1):
            s = np.sqrt(max(m * m - (k * STEP) ** 2, 0))
            u = ra[max(0, -k) : n - max(0, k)]
            v = lb[max(0, k) : n - max(0, -k)]
            best = max(best, float((s - u - v).max()))
        return best

    def _gap(self, a, b):
        want = (self.white[is_small(a)] + self.white[is_small(b)]) / 2
        r = self.recess(a, b)
        low = self.clear(a, b)
        if not len(r):
            return max(low, 30)
        lo, hi = -400.0, 400.0
        lim = DEEP + self.o_mid()
        for _ in range(30):
            mid = (lo + hi) / 2
            if np.minimum(r + mid, lim).mean() < want:
                lo = mid
            else:
                hi = mid
        return max(lo, low)


ROUND_LEFT = {"cap": ("H", "O"), "small": ("h", "o")}
FIXED = {  # symbols whose sides are set by hand: left, right
    "space": 0, "hyphen": 34, "endash": 34, "emdash": 30, "underscore": 0, "ellipsis": 40,
    "bullet": 60, "asterisk": 30, "parenleft": 44, "parenright": 44, "bracketleft": 50,
    "bracketright": 50, "braceleft": 40, "braceright": 40, "slash": 16, "backslash": 16,
    "bar": 80, "brokenbar": 80, "degree": 34, "ordfeminine": 20, "ordmasculine": 26,
    "minute": 30, "second": 30, "quotesingle": 40, "quotedbl": 40, "quoteleft": 34,
    "quoteright": 34, "quotedblleft": 34, "quotedblright": 34, "quotesinglbase": 34,
    "quotedblbase": 34, "period": 38, "comma": 34, "colon": 48, "semicolon": 44,
    "periodcentered": 50, "exclam": 46, "exclamdown": 46, "question": 34, "questiondown": 34,
    "guilsinglleft": 34, "guilsinglright": 34, "guillemotleft": 34, "guillemotright": 34,
}  # fmt: skip
SPACES = {"space": 250, "thinspace": 110, "enspace": 500, "emspace": 1000}
TABULAR = 620
KERNED_SYMBOLS = """space period comma colon semicolon exclam question quoteright quoteleft
quotedblright quotedblleft quotesinglbase quotedblbase quotesingle quotedbl hyphen endash emdash
parenleft parenright bracketleft bracketright guilsinglleft guilsinglright guillemotleft
guillemotright slash ampersand asterisk ellipsis""".split()


def sides(sp, glyphs, ligatures):
    """name -> (left, right) sidebearings."""
    out = {}
    e = SIDES_BY_EYE[sp.style]
    half = {"cap": sp.o["cap"] / 2, "small": sp.o["small"] / 2}
    ref = {"cap": ("H", "O"), "small": ("h", "o")}
    # the round letter against itself fixes its own sides
    r_side = {k: sp.gap(v[1], v[1]) / 2 for k, v in ref.items()}

    def solve(n, k):
        h, o = ref[k]
        left = (sp.gap(h, n) - half[k] + sp.gap(o, n) - r_side[k]) / 2
        right = (sp.gap(n, h) - half[k] + sp.gap(n, o) - r_side[k]) / 2
        return max(left, 2), max(right, 2)

    for n in glyphs:
        if n in COMPOSITES or n in FIXED or n.endswith(".cap") or n.endswith("comb"):
            continue
        if n in BASE_OF:
            continue
        if n.endswith((".sups", ".dnom")):
            out[n] = (18, 18)
            continue
        if n == "fraction":
            out[n] = (-72, -72)
            continue
        if n in LOWER or n in {v[1] for v in DRAWN.values()}:
            out[n] = solve(n, "small")
        elif n in UPPER or n in DRAWN or n in DIGITS or n == "ampersand":
            out[n] = solve(n, "cap")
        elif n in ligatures:
            c = ligatures[n]
            out[n] = None
            first, last = c[0], c[-1]
            out[n] = (first, last)
        elif n.startswith("divider"):
            out[n] = (40 if n.endswith("left") else 0, 40 if n.endswith("right") else 0)
        else:
            out[n] = (45, 45)
    for n, v in FIXED.items():
        out[n] = (v, v)
    for n, (a, b) in e.items():
        out[n] = (out[n][0] + a, out[n][1] + b)
    for n, v in out.items():
        if isinstance(v[0], str):
            out[n] = (out[v[0]][0], out[v[1]][1])
    return {n: (round(a), round(b)) for n, (a, b) in out.items()}


def leaders(ligatures):
    """Glyphs that carry kerning: the plain letters, figures, main symbols and ligatures."""
    drawn = [*DRAWN, *(v[1] for v in DRAWN.values())]
    return [*UPPER, *LOWER, *drawn, *DIGITS, *KERNED_SYMBOLS, *ligatures]


def kerning(sp, side, ligatures):
    """(first, second) -> units, for the plain glyphs."""
    out = {}
    names = leaders(ligatures)
    marks = set(SYMBOLS)
    for a in names:
        for b in names:
            if "space" in (a, b):
                if eye(sp.style, a, b):
                    out[a, b] = eye(sp.style, a, b)
                continue
            if a in marks and b in marks:
                k = 0
                need = sp.clear(a, b) - side[a][1] - side[b][0]
                if need > 0:
                    k = need
            else:
                k = sp.gap(a, b) - side[a][1] - side[b][0]
                if a in marks or b in marks:
                    k = punctuation(sp, side, a, b)
                k = max(k, -112 if is_small(b) and not is_small(a) else -190)
            k = k * (1 if k > 0 or limited(sp, side, a, b, k) else 0.88)
            k = 0 if abs(k) < 5 else k
            k += eye(sp.style, a, b)
            if round(k):
                out[a, b] = round(k)
    return out


def limited(sp, side, a, b, k):
    """True when only the serifs keep the pair from standing closer."""
    return k + side[a][1] + side[b][0] <= sp.clear(a, b) + 1


def punctuation(sp, side, a, b):
    """Letters against marks: compare with how the mark sits beside an upright letter."""
    small = is_small(a) or is_small(b)
    h = "h" if small else "H"
    if a in SYMBOLS:
        base = sp.gap(a, h) - side[a][1] - side[h][0]
    else:
        base = sp.gap(h, b) - side[h][1] - side[b][0]
    k = sp.gap(a, b) - side[a][1] - side[b][0] - base
    least = sp.clear(a, b, AIR) - side[a][1] - side[b][0]
    return max(k * 0.8, least)


def eye(style, a, b):
    t = KERN_BY_EYE
    return t["both"].get((a, b), 0) + t[style].get((a, b), 0)
