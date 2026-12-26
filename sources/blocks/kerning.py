"""Kerning: the pairs already in the fonts, and the same rhythm in new weights.

At 400 every existing value is kept. For the other masters each pair is moved
until the white between the two letters, against the white in "nn" or "HH", is
what it is at 400.
"""

from collections import defaultdict

import numpy as np

from kit import WEIGHTS, crossings

ROWS = np.arange(-190, 760, 10) + 0.5
FAR = 210  # white further in than this does not count
LEAST = {100: 60, 400: 24, 900: 32}  # letters never stand closer
# Pairs moved by eye in the lightest weight.
BY_EYE = {
    "Kelblok": {"GG": -46, "EG": 14, "GS": 14},
    "Kelblop": {"To": -34, "Te": -34, "Tc": -34, "Ta": -30, "Ts": -26},
}
# Letters that ran into each other in the first files, and their new value.
MENDED = {"Kelblop": {("X", "Y"): 26}}
SLANTED = {*"AVWXYvwxyk", "seven"}
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def existing(font):
    """{(left, right): value} from a compiled font."""
    table, order, out = font["GPOS"].table, font.getGlyphOrder(), {}
    which = {
        i
        for r in table.FeatureList.FeatureRecord
        if r.FeatureTag == "kern"
        for i in r.Feature.LookupListIndex
    }
    for i in sorted(which):
        now = {}
        for s in table.LookupList.Lookup[i].SubTable:
            s = getattr(s, "ExtSubTable", s)
            if s.Format == 1:
                for g, pairs in zip(s.Coverage.glyphs, s.PairSet):
                    for r in pairs.PairValueRecord:
                        now.setdefault(
                            (g, r.SecondGlyph), getattr(r.Value1, "XAdvance", 0)
                        )
                continue
            left, right = s.ClassDef1.classDefs, s.ClassDef2.classDefs
            for g in s.Coverage.glyphs:
                row = s.Class1Record[left.get(g, 0)].Class2Record
                for h in order:
                    now.setdefault(
                        (g, h), getattr(row[right.get(h, 0)].Value1, "XAdvance", 0)
                    )
        for k, v in now.items():
            out[k] = out.get(k, 0) + v
    return {k: v for k, v in out.items() if v}


class Side:
    """How far the ink stands from both edges of the advance, row by row."""

    def __init__(self, glyph, w):
        self.left = np.full(len(ROWS), np.inf)
        self.right = np.full(len(ROWS), np.inf)
        contours, wide = glyph[w]
        for i, y in enumerate(ROWS):
            xs = crossings(contours, y)
            if xs:
                self.left[i], self.right[i] = min(xs), wide - max(xs)


def near(side):
    """A row also counts for the rows just above and below it."""
    out = side.copy()
    for k, more in ((1, 4), (2, 12), (3, 26)):
        for s in (np.roll(side, k), np.roll(side, -k)):
            out = np.minimum(out, s + more)
    return out


def white(a, b, zone):
    gap = a.right[zone] + b.left[zone]
    return lambda k: np.clip(gap + k, 0, FAR).mean()


def closest(a, b):
    return min((near(a.right) + b.left).min(), 400)


def solve(f, want):
    lo, hi = -220, 160
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < want else (lo, mid)
    return (lo + hi) / 2


def measure(fam, kept, extra=()):
    """{(left, right): {weight: value}} for plain glyphs."""
    names = {c: n for n, cs in fam.codes.items() for c in cs}
    letters = [names[ord(c)] for c in LETTERS]
    figures = [names[ord(c)] for c in "0123456789"]
    points = [names[ord(c)] for c in ".,:;!?-()'\"/&"] + [
        names[c] for c in (0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D)
    ]
    lefts = letters + figures + points + list(extra)
    side = {w: {n: Side(fam.glyphs[n], w) for n in lefts} for w in WEIGHTS}
    low = {n for n in letters if n.islower()}
    zones = {True: (ROWS > 0) & (ROWS < 520), False: (ROWS > 0) & (ROWS < 700)}
    out = {}
    for a in lefts:
        for b in lefts:
            if a in points and b in points and (a, b) not in kept:
                continue
            if a in extra or b in extra:
                continue
            small = a in low and b in low
            zone, ref = zones[small], "n" if small else "H"
            now = kept.get((a, b), 0)
            base = white(side[400][ref], side[400][ref], zone)(0)
            want = white(side[400][a], side[400][b], zone)(now) - base
            row = {400: now}
            for w in (100, 900):
                # a thin 1 stands alone more than the others: bring it closer
                closer = 14 if w == 100 and a == "one" and b in figures else 0
                x, y = side[w][a], side[w][b]
                level = white(side[w][ref], side[w][ref], zone)(0)
                k = solve(white(x, y, zone), want + level)
                # stay near the change that the weight itself asks for
                k = now + np.clip(k - now, -70 if w == 100 else -24, 34)
                k -= closer
                if w == 100 and len(a + b) == 2:
                    k += BY_EYE[fam.name].get(a + b, 0)
                k = max(k, LEAST[w] - closest(x, y)) if closest(x, y) < 400 else k
                row[w] = 0 if abs(k) < 5 else int(round(k / 2) * 2)
            if any(row.values()):
                out[a, b] = row
    out["space", "j"] = {100: 46, 400: 0, 900: 24}
    return out


def classes(fam, kept, pairs):
    """Glyphs that kern alike, and one value per pair of classes."""
    names = list(fam.glyphs)
    root = lambda n: fam.like.get(n, n)
    byleft, byright = defaultdict(dict), defaultdict(dict)
    for (a, b), v in kept.items():
        byleft[a][b] = v
        byright[b][a] = v
    used = ({a for a, _ in pairs}, {b for _, b in pairs})
    groups = []
    for k, rows in enumerate((byleft, byright)):
        out = defaultdict(list)
        for n in names:
            old = n in fam.raw
            key = tuple(sorted(rows[n].items())) if old and n in rows else None
            if key is None and not old:
                key = tuple(sorted(rows[root(n)].items())) if root(n) in rows else None
            if root(n) in used[k] or key:
                out[root(n), key].append(n)
        groups.append(list(out.values()))
    values = {}
    for i, left in enumerate(groups[0]):
        for j, right in enumerate(groups[1]):
            a, b = left[0], right[0]
            a0 = a if a in fam.raw else root(a)
            b0 = b if b in fam.raw else root(b)
            now = kept.get((a0, b0), 0)
            row = pairs.get((root(a), root(b)))
            if row:
                row = {w: v + (now - row[400]) for w, v in row.items()}
            elif now:
                row = dict.fromkeys(WEIGHTS, now)
            if row and any(row.values()):
                values[i, j] = row
    return groups, values


def apart(fam, sets, least=20):
    """More room for pairs of special letters that would come too close.

    sets: [({letter: glyph}, {letter: glyph})], each a left and a right set.
    """
    left = {n: i for i, g in enumerate(fam.groups[0]) for n in g}
    right = {n: j for j, g in enumerate(fam.groups[1]) for n in g}
    wide, back, out = {}, {}, {}
    for lefts, rights in sets:
        for n in {*lefts.values(), *rights.values()} - set(wide):
            both = {w: Side(fam.glyphs[n], w) for w in WEIGHTS}
            wide[n] = {w: near(s.right) for w, s in both.items()}
            back[n] = {w: s.left for w, s in both.items()}
        for a in lefts.values():
            for b in rights.values():
                now = fam.values.get((left.get(a), right.get(b)), {})
                row = {
                    w: least - min((wide[a][w] + back[b][w]).min(), 400) - now.get(w, 0)
                    for w in WEIGHTS
                }
                # a tilt can also open a hole between two slanted sides
                hole = {w: 0 for w in WEIGHTS}
                if a in fam.loose and fam.like[a] in SLANTED and fam.like[b] in SLANTED:
                    hole = {w: max(v + 26, -70) for w, v in row.items()}
                row = {w: max(min(hole[w], 0), int(np.ceil(v))) for w, v in row.items()}
                if any(row.values()):
                    out[a, b] = row
    return out
