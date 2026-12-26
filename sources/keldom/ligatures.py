"""Ligatures and catchwords, put together from the letters' own strokes."""

from collections import namedtuple
from dataclasses import replace

import pathops

from geom import Path, as_skia, clip, cut, line_spine, poly, union, wrap
from letters import LETTERS, arm_mid, SMALL, SMALL_W, edge, gem, hollow, stroke, trace
from symbols import dart, move

Ligature = namedtuple("Ligature", "tag parts draw code")
LIGATURES = {}
MORE = {}  # added later, so that the first ones keep their places in the font


def ligature(tag, *names, code=None, book=LIGATURES):
    """Register a drawing under names such as T_H or w.the; parts come from the name."""

    def keep(fn):
        for n in names:
            parts = n.split("_")
            low = parts[-1].islower()
            book[n] = Ligature(
                tag, parts, lambda cap, small, f=fn, m=low: f(cap, small, small if m else cap), code
            )
        return fn

    return keep


class Set:
    """Letters gathered in place; ink and inlay are kept apart until the end."""

    def __init__(self):
        self.ink, self.cuts = [], []

    def put(self, ch, P, dx=0, dy=0, lo=None, hi=None, drop=None):
        """Add a letter, clipped to lo..hi, leaving out inlay centred inside `drop`."""
        body, marks = LETTERS[ch](P)
        body = move(as_skia(union(body)), dx, dy)
        if lo is not None or hi is not None:
            body = window(body, lo, hi)
        self.ink.append(body)
        for m in flat(marks):
            m = move(as_skia(m), dx, dy)
            b = m.bounds
            c = (b[0] + b[2]) / 2
            if not (drop and drop[0] <= c <= drop[1]):
                self.cuts.append(m)
        return self

    def add(self, *shapes):
        self.ink += shapes
        return self

    def level(self, P, x0, x1):
        """Trim the joined top to one flat line between x0 and x1."""
        y = P.H - P.cup
        self.ink = [cut(b, poly((x0, y), (x1, y), (x1, y + 60), (x0, y + 60))) for b in self.ink]
        return self

    def done(self, *carets):
        return union(*self.ink), self.cuts, list(carets)


def flat(marks):
    for m in marks:
        if isinstance(m, list):
            yield from flat(m)
        else:
            yield m


def window(body, lo=None, hi=None):
    lo = -3000 if lo is None else lo
    hi = 5000 if hi is None else hi
    return clip(body, poly((lo, -900), (hi, -900), (hi, 1500), (lo, 1500)))


def stem(P, ch):
    """Centre of a letter's first stem."""
    return P.width[ch] / 2 if ch == "T" else P.serif + P.stem / 2


def head(P, x0, x1):
    """Straight run of the top bar."""
    return poly((x0, P.H - P.thin), (x1, P.H - P.thin), (x1, P.H - P.cup), (x0, P.H - P.cup))


def foot(P, x0, x1):
    return poly((x0, P.cup), (x1, P.cup), (x1, P.thin), (x0, P.thin))


# ---- always on --------------------------------------------------------------


@ligature("dlig", "T_T", "t_t")
def TT(cap, small, P):
    c, h2 = P.width["T"] / 2, P.stem / 2
    d = P.H * 0.7
    s = Set().put("T", P, hi=c + h2).put("T", P, d, lo=c + d - h2)
    # the feet keep both serifs
    for x in (c, c + d):
        s.add(stroke(P, x, x, P.stem, y1=P.H * 0.6, bl=P.serif, br=P.serif))
    s.add(head(P, c + h2 - 2, c + d - h2 + 2))
    return s.done(c + d / 2)


@ligature("liga", "T_H", "t_h")
def TH(cap, small, P):
    c, h2 = P.width["T"] / 2, P.stem / 2
    d = c + P.H * 0.645 - stem(P, "H")
    x = d + stem(P, "H")
    s = Set().put("T", P, hi=c + h2).put("H", P, d, lo=x - h2)
    s.add(stroke(P, x, x, P.stem, y1=P.H * 0.6, bl=P.serif, br=P.serif))
    s.add(stroke(P, c, c, P.stem, y1=P.H * 0.6, bl=P.serif, br=P.serif))
    s.add(head(P, c + h2 - 2, d + stem(P, "H"))).level(P, c, x)
    return s.done(c + P.H * 0.3)


@ligature("liga", "F_F", "f_f")
def FF(cap, small, P):
    a, d = stem(P, "F"), P.H * 0.67
    s = Set().put("F", P, hi=a + P.stem / 2 + P.serif).put("F", P, d, lo=d + a - P.stem / 2)
    s.add(stroke(P, d + a, d + a, P.stem, y1=P.H * 0.6, bl=P.serif, br=P.serif))
    s.add(head(P, a, d + a)).level(P, (P.width["F"] - 10) / 2, d + (P.width["F"] - 10) / 2)
    # the first middle bar stops well short of the second stem
    s.ink[0] = window(s.ink[0], hi=a + P.stem / 2 + 1)
    s.add(stroke(P, a, a, P.stem, y1=P.H * 0.4, bl=P.serif, br=P.serif))
    s.add(arm_mid(P, a, d + a - P.stem / 2 - 58, P.H * 0.49))
    return s.done(a + d / 2 + P.stem / 4)


# ---- for titles -------------------------------------------------------------


@ligature("dlig", "H_E", "h_e")
def HE(cap, small, P):
    d = P.width["H"] - 2 * P.serif - P.stem
    x = d + stem(P, "E")
    return (
        Set()
        .put("H", P, hi=x)
        .put("E", P, d, drop=(x - 20, x + 20))
        .done(d + P.serif + P.stem * 0.5)
    )


@ligature("dlig", "N_E", "n_e")
def NE(cap, small, P):
    return on_n(P, "E")


@ligature("dlig", "N_D", "n_d")
def ND(cap, small, P):
    return on_n(P, "D")


def on_n(P, ch):
    """The heavy stem of the second letter closes the N; the diagonal gives up its last spear."""
    P = replace(P, width=P.width | {"N": P.width["N"] + P.H * 0.17})
    d = P.width["N"] - 2 * P.serif - P.hair
    s = Set().put("N", P, hi=d + P.serif + P.stem * 0.5)
    low = P.H * 0.3
    s.cuts = [m for m in s.cuts if (m.bounds[1] + m.bounds[3]) / 2 > low]
    s.ink = [
        clip(s.ink[0], poly((-50, P.cup * 0.7), (3000, P.cup * 0.7), (3000, 2000), (-50, 2000)))
    ]
    s.add(
        stroke(
            P,
            P.serif + P.hair / 2,
            P.serif + P.hair / 2,
            P.hair,
            y1=P.H * 0.5,
            bl=P.serif,
            br=P.serif,
        )
    )
    s.put(ch, P, d)
    # the diagonal lands where the serif would be
    x0, x1, y = d - 30, d + P.serif, P.H * 0.36
    s.ink[-1] = cut(s.ink[-1], poly((x0, -40), (x1, -40), (x1, y), (x0, y)))
    return s.done(d + P.serif + P.stem * 0.3)


@ligature("dlig", "M_E", "m_e")
def ME(cap, small, P):
    P = replace(P, width=P.width | {"M": P.width["M"] + P.H * 0.07})
    d = P.width["M"] - 2 * P.serif - P.stem
    x = d + stem(P, "E")
    s = Set().put("M", P, hi=x).put("E", P, d, drop=(x - 20, x + 20))
    left = x - P.stem / 2
    head = (left - P.serif, P.H), (left + 6, P.H), (left + 6, P.H - 14), (left - P.serif, P.H - 14)
    s.add(poly(*head))  # one level head over the joined stem
    return s.done(d + P.serif + P.stem * 0.5)


@ligature("dlig", "U_R", "u_r")
def UR(cap, small, P):
    d = P.width["U"] - 2 * P.serif - P.hair
    s = Set().put("U", P, hi=d + stem(P, "R")).put("R", P, d)
    x0, x1, y = d - 30, d + P.serif, P.H * 0.36
    s.ink[-1] = cut(s.ink[-1], poly((x0, -40), (x1, -40), (x1, y), (x0, y)))
    return s.done(d + P.serif + P.stem * 0.3)


def terminal_t(ch):
    def fn(cap, small, P):
        """The head of the first letter runs on as the bar of the T."""
        c, h2 = P.width["T"] / 2, P.stem / 2
        W = P.width[ch]
        d = W + P.H * (0.165 if ch == "C" else 0.135) - (c - h2)
        x, v, t, H = W * 0.54, P.over, P.thin, P.H
        s = Set().put(ch, P)
        s.ink[0] = cut(
            s.ink[0], poly((x, H * 0.72), (W + 60, H * 0.72), (W + 60, H + 60), (x, H + 60))
        )
        s.ink[0] = cut(
            s.ink[0], poly((W * 0.76, H * 0.6), (W + 60, H * 0.6), (W + 60, H), (W * 0.76, H))
        )
        s.put("T", P, d, lo=c + d - h2)
        s.add(stroke(P, c + d, c + d, P.stem, y1=H * 0.6, bl=P.serif, br=P.serif))
        bar = Path(x - 1, H + v - t - 3).curve(
            x + 90, H + v - t - 2, c + d - h2 - 90, H - t, c + d - h2 + 2, H - t
        )
        bar.line(c + d - h2 + 2, H - P.cup).curve(
            c + d - h2 - 90, H - P.cup, x + 90, H + v, x - 1, H + v
        )
        s.add(bar)
        return s.done(d + c - h2 - P.H * 0.03)

    return fn


ligature("dlig", "S_T", "s_t")(terminal_t("S"))
ligature("dlig", "C_T", "c_t")(terminal_t("C"))


@ligature("dlig", "O_O", "o_o")
def OO(cap, small, P):
    """Two rings linked: the first passes over at the head, the second at the foot."""
    W, h, v, t = P.width["O"], P.H, P.over, P.thin
    d = W * 0.55
    slim = t * 1.75  # the inner sides are light, so that the link stays open
    x0, x1 = P.round, W - slim
    c = (x0 + x1) / 2
    hole = edge(
        [(c, t - v, "h"), (x1, h / 2, "v"), (c, h + v - t, "h"), (x0, h / 2, "v"), (c, t - v, "h")],
        0.58,
    )
    outer = edge(
        [(W / 2, -v, "h"), (W, h / 2, "v"), (W / 2, h + v, "h"), (0, h / 2, "v"), (W / 2, -v, "h")]
    )
    a = cut(trace(Path(W / 2, -v), outer), trace(Path(c, t - v), hole))
    b = a.transform(-1, 0, 0, 1, W + d, 0)
    gap = 20 if t < 60 else 24
    upper = poly((-50, h / 2), (3000, h / 2), (3000, 1500), (-50, 1500))
    lower = poly((-50, h / 2), (3000, h / 2), (3000, -500), (-50, -500))
    s = Set()
    s.add(cut(a, clip(grow(b, gap), lower)), cut(b, clip(grow(a, gap), upper)))
    for m in map(as_skia, flat(LETTERS["O"](P)[1])):
        left = m.bounds[2] < W / 2
        s.cuts.append(m if left else move(m, d))
    return s.done(round((W + d) / 2))


def grow(shape, r):
    out = pathops.Path(shape)
    out.stroke(2 * r, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    out.convertConicsToQuads()
    return union(out, shape)


def mini(P, H, wide=1.0):
    """The small capitals drawn again at height H with strokes that keep their color."""
    text = P.thin > 60
    k = H / 510
    return replace(
        SMALL,
        H=H, stem=(108 if text else 100) * (0.35 + 0.65 * k), round=(114 if text else 105) * (0.35 + 0.65 * k),
        thin=56 if text else 47, hair=62 if text else 53, over=8, serif=34 * k, tip=18, flare=150 * k,
        cup=5, beak=128 * k, inlay="none", width={c: w * k * wide for c, w in SMALL_W.items()},
    )  # fmt: skip


def on_the_foot(ch):
    def fn(cap, small, P):
        """The second letter stands on the foot of the L."""
        H = 440
        M = mini(cap, H)
        x0 = cap.serif + cap.stem + (6 if ch == "A" else 44)
        w = M.width[ch]
        y = cap.thin + 44
        s = Set().put("L", cap, hi=cap.serif * 2 + cap.stem).put(ch, M, x0, y)
        a = cap.serif + cap.stem / 2
        x1 = x0 + w + 6
        end = poly((a, 0), (x1, 0), (x1, cap.thin), (a, cap.thin))
        s.add(hollow(end, cap, 0, x1, 0, False))
        tip = poly(
            (x1 - 40, cap.thin * 0.5),
            (x1, 0),
            (x1 + 6, cap.thin + 22),
            (x1 - 8, cap.thin + 22),
            (x1 - 40, cap.thin),
        )
        s.add(tip)
        return s.done(x0 - 16)

    return fn


ligature("dlig", "L_a", "L_A")(on_the_foot("A"))
ligature("dlig", "L_o", "L_O")(on_the_foot("O"))


# ---- more pairs -------------------------------------------------------------


@ligature("dlig", "L_L", "l_l", book=MORE)
def LL(cap, small, P):
    a, h2, d = stem(P, "L"), P.stem / 2, P.H * 0.6
    s = Set().put("L", P, hi=a + h2 + P.serif * 1.05).put("L", P, d, lo=d + a - h2)
    s.ink[0] = cut(
        s.ink[0], poly((a + h2, -50), (3000, -50), (3000, P.H * 0.5), (a + h2, P.H * 0.5))
    )
    s.add(stroke(P, d + a, d + a, P.stem, y0=P.H * 0.4, tl=P.serif, tr=P.serif))
    s.add(foot(P, a, d + a))
    low = poly((a, -60), (d + a, -60), (d + a, P.cup), (a, P.cup))
    s.ink = [cut(b, low) for b in s.ink]
    return s.done(a + d / 2 + h2)


@ligature("dlig", "T_E", "t_e", book=MORE)
def TE(cap, small, P):
    c, h2 = P.width["T"] / 2, P.stem / 2
    d = c + P.H * 0.645 - stem(P, "E")
    x = d + stem(P, "E")
    s = Set().put("T", P, hi=c + h2).put("E", P, d)
    s.ink[-1] = cut(
        s.ink[-1],
        poly((d - 99, P.H * 0.4), (x - h2, P.H * 0.4), (x - h2, P.H + 50), (d - 99, P.H + 50)),
    )
    s.add(stroke(P, c, c, P.stem, y1=P.H * 0.6, bl=P.serif, br=P.serif))
    s.add(head(P, c + h2 - 2, x)).level(P, c, x + P.width["E"] * 0.3)
    return s.done(c + P.H * 0.3)


@ligature("dlig", "E_A", "e_a", book=MORE)
def EA(cap, small, P):
    """The foot of the E runs on into the foot of the A."""
    W, H = P.width["E"], P.H
    d = W - H * 0.085
    s = Set().put("E", P).put("A", P, d)
    s.ink[0] = cut(
        s.ink[0], poly((W * 0.62, -20), (W + 60, -20), (W + 60, H * 0.36), (W * 0.62, H * 0.36))
    )
    x1 = d + P.serif + P.hair * 0.9
    s.add(poly((W * 0.6, P.cup * 0.9), (x1, P.cup * 0.9), (x1, P.thin), (W * 0.6, P.thin)))
    return s.done(W - H * 0.02)


# ---- catchwords -------------------------------------------------------------


def row(s, word, M, x, y, gap):
    for ch in word:
        s.put(ch, M, x, y)
        x += M.width[ch] + gap(ch)
    return x


def tight(ch):
    return {"A": 16, "F": 22, "R": 14, "T": 22}.get(ch, 32)


def rule(x0, x1, y, w):
    """Fine rule: two long spears point away from a leaf."""
    c = (x0 + x1) / 2
    g = 74
    return [
        wrap(gem(19, 50), line_spine(c - 100, y, c + 100, y)),
        dart(c - g, y, x0, y, w),
        dart(c + g, y, x1, y, w),
    ]


def plate(word):
    def fn(cap, small, P):
        """One small word between two fine rules."""
        H = 390
        M = mini(cap, H)
        s = Set()
        x1 = row(s, word, M, 0, 158, tight) - tight(word[-1])
        w = 17 if cap.thin < 60 else 22
        s.add(*rule(0, x1, 652, w), *rule(0, x1, 54, w))
        n = len(word)
        return s.done(*[x1 * i / n for i in range(1, n)])

    return fn


def stack(top, low):
    def fn(cap, small, P):
        """Two words, one over the other, parted by a rule."""
        M = mini(cap, 288)
        a, b = Set(), Set()
        w1 = row(a, top, M, 0, 0, tight) - tight(top[-1])
        w2 = row(b, low, M, 0, 0, tight) - tight(low[-1])
        s = Set()
        s.add(*[move(i, (w2 - w1) / 2, 412) for i in a.ink], *b.ink)
        s.add(*rule(0, w2, 350, 15 if cap.thin < 60 else 19))
        n = len(top) + len(low) + 1
        return s.done(*[w2 * i / n for i in range(1, n)])

    return fn


CATCH = {
    "T_H_E.word": (plate("THE"), 0xE010), "O_F.word": (plate("OF"), 0xE011),
    "A_N_D.word": (plate("AND"), 0xE012), "O_F_space_T_H_E.word": (stack("OF", "THE"), 0xE013),
    "F_R_O_M.word": (plate("FROM"), 0xE014), "A.word": (plate("A"), 0xE015),
}  # fmt: skip
for _n, (_f, _c) in CATCH.items():
    LIGATURES[_n] = Ligature(
        "word", _n.split(".")[0].split("_"), lambda cap, small, f=_f: f(cap, small, cap), _c
    )
