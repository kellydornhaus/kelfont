"""Everything that is off until asked for: sets, joined letters, numbers."""

import hashlib
import math
import pickle
from itertools import product
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import carve
import shapes
import stones
import weights as W
from kit import LEVEL, UP, Glyph, crossings, polygon, tube
from signs import SOFT, corner

HERE = Path(__file__).parent
KEPT = Path("/tmp/kelfont-blocks")
CAPS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOW = CAPS.lower()
FIGURES = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
]
MORE = ["ampersand", "exclam", "question"]
PLAIN = [*CAPS, *LOW, *FIGURES, *MORE]
TURN = {
    "Kelblok": set("HINOSXZolsxz") | {"zero", "eight"},
    "Kelblop": set("HINSXZlsxz") | {"eight"},
}
NAMES = {
    "Kelblok": {
        "ss01": "Changing shapes", "ss02": "Cracked", "ss03": "Carved", "ss04": "Stacked stones",
        "ss06": "Capital I with serifs",
    },
    "Kelblop": {
        "ss01": "Changing shapes", "ss02": "Shine", "ss03": "Drips", "ss04": "Bouncing letters",
        "ss05": "Faces", "ss06": "Capital I with serifs",
    },
}  # fmt: skip


def dice(*key):
    """The same small choices every time: numbers from 0 to 1."""
    text = hashlib.sha256(repr(key).encode()).digest()
    return [b / 255 for b in text]


def one(job):
    name, family, glyph, how, args = job
    return getattr(Special(family, {name: glyph}), how)(name, *args)


def made(family, glyphs, plan):
    """{(set ending, letter): Glyph or None}, kept between runs."""
    text = b"".join(
        (HERE / f"{n}.py").read_bytes()
        for n in (
            "weights",
            "tuning",
            "source",
            "letters",
            "kit",
            "signs",
            "shapes",
            "carve",
            "stones",
            "special",
        )
    )
    kept = KEPT / f"{family}-special-{hashlib.sha256(text).hexdigest()[:16]}"
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    keys, jobs = [], []
    for _, end, names, how, *args in plan:
        for n in names:
            keys.append((end, n))
            jobs.append((n, family, glyphs[n], how, args))
    with Pool(6) as pool:
        out = dict(zip(keys, pool.map(one, jobs, chunksize=4)))
    kept.write_bytes(pickle.dumps(out))
    return out


def roomy(g, side):
    """A little more room on both sides."""
    return g.shift(side).wide(lambda w: g[w][1] + 2 * side[w])


class Special:
    def __init__(self, name, glyphs):
        self.name, self.g = name, glyphs
        self.round = name == "Kelblop"

    # --- sets ---

    def changing(self, n):
        g = self.g[n]
        r = dice(self.name, n, "lean")
        tilt = 2.6 if r[0] > 0.5 else -2.6
        if n in TURN[self.name]:
            return shapes.turned(g).rotate(tilt / 2, g.middle(400)[0], 300)
        a = -30 if r[0] > 0.5 else 30
        g = g.rotate(tilt, g.middle(400)[0], 0 if len(n) == 1 and n in "gpqy" else 200)
        k = [a, -a * (0.5 + r[1]), a * (0.4 + r[2] * 0.5), -a * (0.5 + r[3])]
        return shapes.lean(g, *k)

    def cracked(self, n):
        g = self.g[n]
        if n == "question":  # placed by hand, into its right shoulder
            deep = dict.fromkeys(CRACK, 0.75)
            return shapes.crack(g, 0, 4, 0.5, CRACK, deep, 1, 1)
        x0, y0, x1, y1 = g.box(400)
        least = 58
        spots = []
        for ci, i in shapes.straight(g, least):
            for t in (0.3, 0.42, 0.58, 0.7):
                e = shapes.edge(g, ci, i, t)
                if any(d < 62 or d > 420 for *_, d in e.values()):
                    continue
                p, _, normal, d = e[400]
                u, v = (p[0] - x0) / (x1 - x0), (p[1] - y0) / (y1 - y0)
                size = min(
                    np.hypot(*(g[w][0][ci][i][1] - g[w][0][ci][i][0])) for w in g
                )
                spots.append((u, v, ci, i, t, size, normal, d))
        if not spots:
            return None
        r = dice(n, "crack")
        high, low = 0.62 + 0.3 * r[1], 0.12 + 0.3 * r[2]
        aims = [((0.1, high), (0.95, low)), ((0.9, high), (0.05, low))]
        if r[0] > 0.5:
            aims.reverse()
        if n == "l":  # a crack high up would make it an i
            aims = [((0.9, 0.3), (0.1, 0.2))]
        if n in "MWVmwv":  # keep away from the joins in the middle
            spots = [s for s in spots if abs(s[0] - 0.5) > 0.27]
        out, first, more = g, None, 0
        for k, aim in enumerate(aims[0]):
            if k and (r[3] > 0.7 or n in ONCE):
                break

            def score(s, aim=aim):
                far = np.hypot(s[0] - aim[0], (s[1] - aim[1]) * 1.2)
                return far - min(s[5], 300) / 500 - min(s[7], 260) / 900

            for s, slim in product(sorted(spots, key=score), (1, 0.7)):
                ci, i = s[2:4]
                if first and np.hypot(s[0] - first[0], s[1] - first[1]) < 0.5:
                    continue
                if first and ci == first[2]:
                    if i == first[3]:
                        continue
                    i += more if i > first[3] else 0
                wide = {w: v * (0.8 if k else 1) for w, v in CRACK.items()}
                deep = {100: 0.8, 400: 0.8, 900: 0.8}
                if k:
                    deep = dict.fromkeys(wide, 0.68)
                wide[100] *= slim
                if n == "ampersand":  # a full crack would cut the end off
                    deep = {w: v * 0.7 for w, v in deep.items()}
                if k:  # the lightest weight has room for one crack only
                    wide[100], deep[100] = 3, 0.03
                new = None
                for way in (-1, 1) if s[1] > 0.5 else (1, -1):
                    way *= 1 if s[6][0] >= 0 else -1
                    new = new or shapes.crack(
                        out, ci, i, s[4], wide, deep, way, int(r[4 + k] * 3.99)
                    )
                if new:
                    more = len(new[400][0][ci]) - len(out[400][0][ci])
                    out, first = new, s
                    break
        return out if first else None

    def carved(self, n):
        return carve.carve(self.g[n], n)

    def stacked(self, n):
        if n not in stones.CUTS:
            return None
        way = 1 if dice(n, "stack")[0] > 0.5 else -1
        k = way * (0.45 if n in HOLES else 1)
        slip = {100: 13 * k, 400: 17 * k, 900: 18 * k}
        r = dice(n, "chips")

        def chips(k):
            """One big and one small chip at the cut edges, by turns."""
            big, small = (34 + 12 * r[k], 24 + 14 * r[k + 1]), (13, 11)
            pair = [(big, small), (small, big), (small, small), (big, small)]
            pair = pair[int(r[k + 2] * 3) :] + pair
            return {
                w: [[(x * z, y * z) for x, y in p] for p in pair]
                for w, z in {100: 0.5, 400: 1, 900: 1.1}.items()
            }

        both = [(chips(0), chips(1)), (chips(2), chips(3))]
        cuts = [dict(zip((100, 400, 900), at)) for at in stones.CUTS[n]]
        slant = SLANT.get(n, 1.5 * way)
        if n in "Ww":  # the peak in the middle would be a loose crumb
            a = math.radians(slant)
            out = shapes.armed(self.g[n], cuts[0], STONES, slip, a, chips(0))
        else:
            out = shapes.stacked(self.g[n], cuts, STONES, slip, slant, both)
        return roomy(out, {100: 9, 400: 11, 900: 12})

    def shiny(self, n):
        g = self.g[n]
        if n == "i":  # its foot stands over the tail of a j
            g = g.wide(lambda w: self.g[n][w][1] + {100: 0, 400: 24, 900: 8}[w])
        return shapes.shine(
            g, {100: 36, 400: 58, 900: 64}, {100: 17, 400: 34, 900: 38},
            {100: 130, 400: 130, 900: 130}, {100: 19, 400: 34, 900: 38},
SHINE.get(n), 0.9 if n in ("X", "Y", "x") else 0.35,
        )  # fmt: skip

    def dripping(self, n, way):
        r = dice(n, "drip")

        def want(feet, wide):
            """Where they hang: long and short by turns, never in a row."""
            if feet == 1:
                if wide > 13 and n not in "LZz":
                    size = (1.0, 0.42, 0.7) if r[0] > 0.5 else (0.6, 1.0, 0.36)
                    return [(0, k, v) for k, v in zip((0.04, 0.48, 0.95), size)]
                if wide > 6.4:
                    size = (1.0, 0.4) if r[0] > 0.5 else (0.5, 1.1)
                    return [(0, k, v) for k, v in zip((0.05, 0.95), size)]
                return [(0, 0.25 + 0.5 * r[0], 0.42 if n == "i" else 1.0)]
            size = (1.0, 0.45, 0.75) if r[2] > 0.5 else (0.5, 1.0, 0.65)
            return [(k, 0.2 + 0.6 * r[k], size[k]) for k in range(min(feet, 3))]

        if n in "Vv":
            want = lambda *_: [(0, 0.5, 1.0)]
        if n == "Q":  # from the middle of its tail
            want = lambda *_: [(0, 0.05, 0.72)]
        if n == "t":  # its foot has room for one
            want = lambda *_: [(0, 0.6, 1.0)]
        if n in "ij":  # these two stand close together
            want = lambda *_: [(0, 0.3, 0.42)] if n == "i" else [(0, 0.6, 1.0)]

        def other(feet, wide):
            """The same foot drips three ways, so that pp or nn never match."""
            drips = want(feet, wide)
            if way == 1:  # the other way round, and mostly shorter
                sizes = [s for *_, s in drips][::-1]
                sizes = [0.6 * s if len(drips) == 1 else s for s in sizes]
                return [(f, 1 - k, s) for (f, k, _), s in zip(drips, sizes)]
            if way == 2:
                size = {1: (1.32,), 2: (0.62, 1.4), 3: (0.75, 0.42, 1.25)}[len(drips)]
                size = (0.62,) if n == "i" else size
                return [
                    (f, 0.5 + (k - 0.5) * 0.7, s) for (f, k, _), s in zip(drips, size)
                ]
            return drips

        out = shapes.tongues(
            self.g[n],
            other,
            {100: 21, 400: 33, 900: 36},
            {100: 150, 400: 150, 900: 150},
            (20, 30, 40) if n in ("exclam", "question") else (46, 60, 34, 76, 20),
        )
        return roomy(out, dict.fromkeys(out, 19)) if out and n in "ij" else out

    def bounced(self, n, way):
        g = self.g[n]
        x = {w: g.middle(w)[0] for w in g}
        r = dice(n, "bounce", way)[0]
        g = g.rotate(way * (3.2 + 2.5 * r), x, 300).shift(0, 48 * way + 6)
        more = {"T": 3, "V": 3, "X": 3, "Y": 9, "Z": 12, "c": 20}.get(n, 0)
        return roomy(g, {100: 7 + more, 400: 8 + more, 900: 10 + more})

    def faced(self, n):
        g = self.g[n]

        def face(w):
            outer = max(g[w][0], key=W.area)
            lo, hi = W.box([outer])
            x, y = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
            wide, tall = hi[0] - lo[0], hi[1] - lo[1]
            if n == "Q":  # above the tail
                hole = W.box([min(g[w][0], key=W.area)])
                x, y = (hole[0] + hole[1]) / 2
                tall = wide * 1.02
            k = min(wide, tall * 0.86) / 600
            r = 47 * k
            up = y + tall * 0.1
            dx = wide * 0.17
            eye = lambda a: corner(
                [
                    (a + r, up, 90),
                    (a, up + r * 1.45, 180),
                    (a - r, up, -90),
                    (a, up - r * 1.45, 0),
                ],
                True,
            )
            m = wide * 0.235
            low = y - tall * 0.12
            t = 34 * k
            deep = tall * 0.125
            smile = corner(
                [
                    (x - m, low + t * 0.5, 158, -60),
                    (x, low - deep, 0),
                    (x + m, low + t * 0.5, 60, 202),
                    (x, low - deep + t * 1.25, 180),
                ],
                True,
            )
            return [outer, eye(x - dx), eye(x + dx), smile]

        return Glyph({w: (face(w), g[w][1]) for w in g})

    # --- letters and numbers ---

    def serifs(self, _):
        i = self.g["I"]

        def f(w):
            t, v = UP[w], {100: 80, 400: 142, 900: 158}[w]
            half = {100: 150, 400: 206, 900: 220}[w]
            soft = 0 if self.round else SOFT[w]
            x = half + {100: 48, 400: 26, 900: 22}[w]
            _, y0, _, y1 = i.box(w)
            foot = polygon(
                [
                    (x - half, y0),
                    (x + half - 6, y0 + 8),
                    (x + half, y0 + v),
                    (x - half + 6, y0 + v - 6),
                ],
                soft,
            )
            head = polygon(
                [
                    (x - half + 4, y1 - v),
                    (x + half, y1 - v + 6),
                    (x + half - 4, y1),
                    (x - half, y1 - 10),
                ],
                soft,
            )
            stem = polygon(
                [
                    (x - t / 2 - 2, y0 + 20),
                    (x + t / 2 - 2, y0 + 20),
                    (x + t / 2 + 3, y1 - 20),
                    (x - t / 2 + 3, y1 - 20),
                ],
                0,
            )
            return [stem, foot, head], 2 * x

        return Glyph({w: f(w) for w in i})

    def joined(self, a, b, over):
        """Two letters that touch and share a stroke."""
        p, q = self.g[a], self.g[b]
        out = Glyph()
        for w in p:
            dx = p.box(w)[2] - over[w] - q.box(w)[0]
            dy = 0
            if a in ("T", "L"):  # their long strokes slope: meet at one height
                x1, x0 = p.box(w)[2] - over[w] / 2, q.box(w)[0] + over[w] / 2
                side = max if a == "T" else min
                ends = []
                for g, x in ((p, x1), (q, x0)):
                    turned = [[s[:, ::-1] for s in c] for c in g[w][0]]
                    ends.append(side(crossings(turned, x)))
                dy = ends[0] - ends[1]
            out[w] = (
                p[w][0] + [[s + (dx, dy) for s in c] for c in q[w][0]],
                dx + q[w][1],
            )
        return out

    def slashed(self, g):
        def f(w):
            cs = list(g[w][0])
            k = min(range(len(cs)), key=lambda i: W.area(cs[i]))
            lo, hi = W.box([cs[k]])
            x = (lo[0] + hi[0]) / 2
            wider = {100: 0, 400: 44, 900: 74}[w]  # a wider hole for the slash

            def move(s):
                k = np.clip((s[:, 0] - x) / 30 + 0.5, 0, 1)
                return s + np.stack([k * wider, 0 * k], 1)

            cs = [[move(s) for s in c] for c in cs]
            lo, hi = W.box([cs[k]])
            t = {100: 58, 400: 74, 900: 78}[w]
            x0, x1 = lo[0] - t * 0.3, hi[0] + t * 0.3
            y0, y1 = lo[1] + (hi[1] - lo[1]) * 0.17, hi[1] - (hi[1] - lo[1]) * 0.17
            line = tube([(x0, y0), (x1, y1)], t, 0, False)
            return [*cs, line], g[w][1] + wider

        return Glyph({w: f(w) for w in g})

    def even(self, n):
        """A figure in the common width."""
        g = self.g[n]
        if n == "one":
            foot = lambda w: polygon(
                [
                    (g.edges(w, 90)[0] - FOOT[w], 0), (g.edges(w, 90)[-1] + FOOT[w], 6),
                    (g.edges(w, 90)[-1] + FOOT[w] - 4, LEVEL[w] * 0.92), (g.edges(w, 90)[0] - FOOT[w] + 3, LEVEL[w] * 0.92 - 5),
                ],
                0 if self.round else SOFT[w],
            )  # fmt: skip
            g = Glyph({w: ([*cs, foot(w)], a) for w, (cs, a) in g.items()})
        wide = {w: max(self.g[f][w][1] for f in FIGURES) for w in g}
        mid = {w: wide[w] / 2 - g.middle(w)[0] for w in g}
        return g.shift(mid).wide(wide)

    def small(self, n, y):
        g = self.g[n].heavier(0.36).scale(0.56)
        room = {100: 22, 400: 13, 900: 11}
        dx = {w: room[w] - g.box(w)[0] for w in g}
        return g.shift(dx, y).wide(lambda w: g.box(w)[2] - g.box(w)[0] + 2 * room[w])

    def fraction(self):
        def f(w):
            t = {100: 56, 400: 100, 900: 124}[w]
            line = tube(
                [(-150, -6), (150, 700)], t, 0 if self.round else SOFT[w], False
            )
            r = {100: 92, 400: 100, 900: 106}[w]
            return [[s + (r, 0) for s in line]], 2 * r

        return Glyph({w: f(w) for w in (100, 400, 900)})

    def row(self, *glyphs):
        out = Glyph()
        for w in (100, 400, 900):
            x, cs = 0, []
            for g in glyphs:
                cs += [[s + (x, 0) for s in c] for c in g[w][0]]
                x += g[w][1]
            out[w] = cs, x
        return out


TOP = [(k, True, 0.8) for k in (1, 0.7, 0.5)]
ARM = [(k, False, h) for h in (0.6, 0.5, 0.42) for k in (0.7, 0.5, 0.35, 0.2, 0.05)]
ARM += [(k, True, 0.6) for k in (0.7, 0.4, 0.2)]
SHINE = {"two": TOP, "seven": TOP, "S": TOP, "X": ARM, "Y": ARM, "x": ARM}
HOLES = {*"ABDOPQRabdegopq", "zero", "four", "six", "eight", "nine", "ampersand"}
SLANT = {"l": 13, "four": -6, "c": -12}  # these need more than a level cut
STONES = {100: 24, 400: 40, 900: 43}
ONCE = (
    *"abdegopqsxz",
    "J",
    "question",
    "eight",
    "nine",
    "six",
    "three",
    "ampersand",
    "i",
    "l",
    "I",
    "exclam",
    "one",
    "j",
    "r",
    "t",
    "f",
)
CRACK = {100: 48, 400: 74, 900: 80}
FOOT = {100: 96, 400: 96, 900: 92}


def slip_(size, way):
    return {w: v * way for w, v in size.items()}


PLANS = {
    "Kelblok": [
        ("ss01", "alt", [*CAPS, *LOW, *FIGURES], "changing"),
        ("ss02", "crack", PLAIN, "cracked"),
        ("ss03", "carve", PLAIN, "carved"),
        ("ss04", "stack", PLAIN, "stacked"),
        ("ss06", "serif", ["I"], "serifs"),
    ],
    "Kelblop": [
        ("ss01", "alt", [*CAPS, *LOW, *FIGURES], "changing"),
        ("ss02", "shine", PLAIN, "shiny"),
        ("ss03", "drip", PLAIN, "dripping", 0),
        ("ss03b", "dripb", PLAIN, "dripping", 1),
        ("ss03c", "dripc", PLAIN, "dripping", 2),
        ("ss04", "up", PLAIN, "bounced", 1),
        ("ss04b", "down", PLAIN, "bounced", -1),
        ("ss05", "face", ["O", "o", "zero", "Q"], "faced"),
        ("ss06", "serif", ["I"], "serifs"),
    ],
}


def add(fam):
    g = fam.glyphs
    s = Special(fam.name, g)
    s.sets, s.dropped, s.code = {}, {}, 0xE100
    plan = PLANS[fam.name]
    new = made(fam.name, g, plan)
    for tag, end, names, *_ in plan:
        done = s.sets.setdefault(tag, {})
        for n in names:
            if new[end, n] is None:
                s.dropped.setdefault(tag, []).append(n)
                continue
            done[n] = f"{n}.{end}"
            fam.add(done[n], new[end, n], fam.like.get(n, n), s.code)
            s.code += 1

    full = {100: 84, 400: 176, 900: 178}
    thin = {100: 66, 400: 60, 900: 60}
    hook = {100: 66, 400: 82, 900: 104}  # the hooks reach further than the bars
    foot = {100: 34, 400: 34, 900: 34}
    join = [
        ("O", full),
        ("o", full),
        ("T", thin),
        ("t", thin),
        ("f", hook),
        ("L", foot),
    ]
    joined = {}
    for n, over in join:
        name = f"{n}_{n}"
        fam.add(name, s.joined(n, n, over), None, s.code)
        s.code += 1
        joined[n] = name

    fam.add("zero.slash", s.slashed(g["zero"]), "zero", s.code)
    s.code += 1
    for n in FIGURES:
        fam.add(f"{n}.even", s.even(n))
    fam.add("zero.slash.even", s.slashed(g["zero.even"]))
    top, low = {}, {}
    codes = [0x2070, 0xB9, 0xB2, 0xB3, *range(0x2074, 0x207A)]
    for k, n in enumerate(FIGURES):
        top[n], low[n] = f"{n}.top", f"{n}.low"
        fam.add(top[n], s.small(n, 318), None, codes[k])
        fam.add(low[n], s.small(n, 0), None, 0x2080 + k)
    fam.add("fraction", s.fraction(), None, 0x2044)
    one = lambda a, b: s.row(g[f"{a}.top"], g["fraction"], g[f"{b}.low"])
    for name, code, a, b in (
        ("onehalf", 0xBD, "one", "two"), ("onequarter", 0xBC, "one", "four"), ("threequarters", 0xBE, "three", "four"),
        ("onethird", 0x2153, "one", "three"), ("twothirds", 0x2154, "two", "three"),
    ):  # fmt: skip
        fam.add(name, one(a, b), None, code)

    raised = {}
    for n in ("hyphenminus", "endash", "emdash", "bullet", "periodcentered", "colon", "semicolon", "at",
              "parenleft", "parenright", "bracketleft", "bracketright", "braceleft", "braceright",
              "guilsinglleft", "guilsinglright", "guillemotleft", "guillemotright",
              "exclamdown", "questiondown", "plus", "minus", "multiply", "divide", "equal", "less", "greater"):  # fmt: skip
        if n not in g:
            continue
        y0, y1 = (g[n].box(400)[k] for k in (1, 3))
        up = round(350 - (y0 + y1) / 2)
        if n in ("colon", "semicolon"):
            up = round(350 - (g["colon"].box(400)[1] + g["colon"].box(400)[3]) / 2)
        if n in ("exclamdown", "questiondown"):
            up = round(-y0)
        if up > 6:
            fam.add(f"{n}.case", g[n].shift(0, up), n)
            raised[n] = f"{n}.case"
    fam.extra["before"] = rules(fam, s, joined, top, low, raised)
    turns = [("ss02", "ss02")]
    if s.round:
        turns += [("ss03", "ss03b"), ("ss03b", "ss03c"), ("ss03c", "ss03")]
        turns += [("ss04", "ss04b"), ("ss04b", "ss04")]
        fam.loose = {*s.sets["ss04"].values(), *s.sets["ss04b"].values()}
    else:
        turns += [("ss03", "ss03"), ("ss04", "ss04")]
    fam.beside = [(s.sets[a], s.sets[b]) for a, b in turns]
    fam.dropped = s.dropped
    fam.sets = s.sets


def swap(pairs):
    return [f"  sub {a} by {b};" for a, b in pairs.items()]


def rules(fam, s, joined, top, low, raised):
    out = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    fig = " ".join(FIGURES)
    out += [
        f"@FIG = [{fig}];",
        f"@TOP = [{' '.join(top[n] for n in FIGURES)}];",
        f"@LOW = [{' '.join(low[n] for n in FIGURES)}];",
    ]

    def feature(tag, lines, name=None):
        out.append(f"feature {tag} {{")
        if name:
            out.append(f'  featureNames {{ name "{name}"; }};')
        out.extend(lines)
        out.append(f"}} {tag};")

    feature(
        "ccmp",
        [
            "  lookup dots {",
            "    sub i' [@above] by dotlessi;",
            "    sub j' [@above] by uni0237;",
            "  } dots;",
        ],
    )
    out[-6:-6] = [
        "@above = [gravecomb acutecomb circumflexcomb uni0303 macroncomb brevecomb dotaccentcomb dieresiscomb ringcomb hungarumlautcomb caroncomb];"
    ]
    names = NAMES[fam.name]
    alt = s.sets["ss01"]
    out.append("lookup other {")
    out += swap(alt)
    out.append("} other;")
    near = []
    for n in alt:
        near += [f"  sub {n} {n}' lookup other;", f"  sub {n} @ANY {n}' lookup other;"]
    out.insert(2, f"@ANY = [{' '.join([*CAPS, *LOW])}];")
    feature("ss01", near, names["ss01"])
    drips = [s.sets.get(tag, {}) for tag in ("ss03", "ss03b", "ss03c")]
    if s.round:  # three kinds of drips by turns
        kinds = [n for n in drips[0] if n in drips[1] and n in drips[2]]
        for mark, some in zip("XYZ", drips):
            out.append(f"@DRIP{mark} = [{' '.join(some[n] for n in kinds)}];")
        swaps = [
            "  lookup drips {",
            *swap(drips[0]),
            "  } drips;",
            "  lookup turns {",
            "    sub @DRIPX @DRIPX' by @DRIPY;",
            "    sub @DRIPY @DRIPX' by @DRIPZ;",
            "  } turns;",
        ]
        feature("ss03", swaps, names["ss03"])
    for tag in ("ss02", "ss03", "ss05", "ss06"):
        if tag in names and not (s.round and tag == "ss03"):
            feature(tag, swap(s.sets[tag]), names[tag])
    if s.round:
        up, down = s.sets["ss04"], s.sets["ss04b"]
        both = [n for n in up if n in down]
        out += [
            "lookup goup {",
            *swap(up),
            "} goup;",
            "lookup godown {",
            *swap(down),
            "} godown;",
        ]
        out.append(f"@BASE = [{' '.join(both)}];")
        out.append(f"@UP = [{' '.join(up[n] for n in both)}];")
        out.append(f"@DOWN = [{' '.join(down[n] for n in both)}];")
        feature(
            "ss04",
            ["  sub @UP @BASE' lookup godown;", "  sub @BASE' lookup goup;"],
            names["ss04"],
        )
    else:
        feature("ss04", swap(s.sets["ss04"]), names["ss04"])
    feature("frac", [
        "  lookup over {",  # only figures that stand before a slash
        *(f"    sub @FIG' {'@FIG ' * k}slash by @TOP;" for k in range(6)),
        "  } over;",
        "  lookup bar { sub @TOP slash' by fraction; } bar;",
        "  lookup under { sub [fraction @LOW] @FIG' by @LOW; } under;",
    ])  # fmt: skip
    feature("numr", ["  sub @FIG by @TOP;"])
    feature("dnom", ["  sub @FIG by @LOW;"])
    feature("sups", ["  sub @FIG by @TOP;"])
    feature("subs", ["  sub @FIG by @LOW;"])
    feature(
        "zero", ["  sub zero by zero.slash;", "  sub zero.even by zero.slash.even;"]
    )
    feature(
        "tnum",
        [
            *swap({n: f"{n}.even" for n in FIGURES}),
            "  sub zero.slash by zero.slash.even;",
        ],
    )
    feature("case", swap(raised))
    feature("dlig", [f"  sub {n} {n} by {j};" for n, j in joined.items()])
    return "\n".join(out)
