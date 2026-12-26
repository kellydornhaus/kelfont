"""Every outline of a style, drawn in parallel and kept until a drawing file changes."""

import hashlib
import os
import pickle
from concurrent.futures import ProcessPoolExecutor

import build_shape
from build_shape import bounds, moved, ring_paths
from charset import BELOW_SIDE, COMPOSITES, DIGITS, DRAWN, ORNAMENTS, PLAIN, SPECIAL, SYMBOLS, UPPER
from extras import EXTRA, ornaments
from figures import FIG, FIGURES, TEXT_FIG
from geom import cut, flatten, poly, union
from letters import CAP, LETTERS, SMALL, TEXT_CAP, TEXT_SMALL
from ligatures import LIGATURES, MORE
from marks import BELOW, SPACING, accents
from special import raised, slashed, small_figures, special
from symbols import comma_, rod, symbols

HERE = os.path.dirname(os.path.abspath(__file__))
STYLES = {"Display": (CAP, SMALL, FIG), "Text": (TEXT_CAP, TEXT_SMALL, TEXT_FIG)}
SOURCES = "geom build_shape letters figures symbols extras marks ligatures charset special outlines"
ACCENT = {"cap": 1.0, "small": 0.8}


def job(arg):
    style, kind = arg
    cap, small, fig = STYLES[style]
    out, carets, inlay = {}, {}, set()

    def finish(body, marks):
        """Final contours; those that the inlay added are remembered."""
        cs = build_shape.finish(body, marks)
        if marks:
            whole = [bounds([c]) for c in build_shape.finish(body, marks, plain=True)]
            inlay.update(
                key(c)
                for c in cs
                if all(max(abs(p - q) for p, q in zip(bounds([c]), b)) > 1.5 for b in whole)
            )
        return cs

    if kind == "letters":
        for c in UPPER:
            out[c] = finish(*LETTERS[c](cap))
            out[c.lower()] = finish(*LETTERS[c](small))
    elif kind == "extra":
        for n, (_, s) in DRAWN.items():
            out[n] = finish(*EXTRA[n](cap))
            out[s] = finish(*EXTRA[n](small))
    elif kind == "figures":
        for n in [*DIGITS, "ampersand"]:
            out[n] = finish(*FIGURES[n](fig))
    elif kind == "symbols":
        out |= {n: finish(*v) for n, v in symbols(cap).items()}
        out |= {n: finish(*v) for n, v in ornaments(cap).items()}
        assert set(SYMBOLS) | set(ORNAMENTS) == set(out), set(SYMBOLS) ^ set(out)
        box = cut(
            poly((0, 0), (420, 0), (420, 700), (0, 700)),
            poly((58, 58), (362, 58), (362, 642), (58, 642)),
        )
        out[".notdef"] = finish(box, [])
    elif kind == "marks":
        for size, tail in (("small", ""), ("cap", ".cap")):
            for n, v in accents(cap, ACCENT[size]).items():
                out[f"{n}comb{tail}"] = finish(v, [])
        r = 40 if style == "Display" else 44
        out["caronalt"] = finish(comma_(0, 0, r), [])
        out["caronalt.cap"] = finish(comma_(0, 0, r * 1.25), [])
    elif kind == "special":
        for size, P in (("cap", cap), ("small", small)):
            for name, letters in special(P, size == "cap").items():
                for c, v in letters.items():
                    out[f"{c if size == 'cap' else c.lower()}.{name}"] = finish(*v)
            for c in UPPER:
                body, marks = LETTERS[c](P)
                out[f"{c if size == 'cap' else c.lower()}.{PLAIN}"] = build_shape.finish(
                    body, marks, plain=True
                )
        for c, (_, s) in DRAWN.items():
            for n, P in ((c, cap), (s, small)):
                body, marks = EXTRA[c](P)
                out[f"{n}.{PLAIN}"] = build_shape.finish(body, marks, plain=True)
        for n in [*DIGITS, "ampersand"]:
            out[f"{n}.{PLAIN}"] = build_shape.finish(*FIGURES[n](fig), plain=True)
        out["zero.slash"] = finish(*slashed(fig))
        out |= {n: finish(*v) for n, v in small_figures(cap.H).items()}
        out |= {n: finish(*v) for n, v in raised(symbols(cap), cap).items()}
        out["fraction"] = finish(rod(0, -10, 270, cap.H + 10, cap.thin * 0.92), [])
    else:
        for n in kind:
            shape, marks, caret = (LIGATURES | MORE)[n].draw(cap, small)
            out[n] = finish(shape, marks)
            carets[n] = caret
    return out, carets, inlay


def key(c):
    """A contour by its first point and its size."""
    return (*c[0], *bounds([c]))


def digest():
    h = hashlib.sha1()
    for n in SOURCES.split():
        h.update(open(os.path.join(HERE, n + ".py"), "rb").read())
    return h.hexdigest()


def load():
    """style -> (name -> contours, ligature carets, contours of the inlay)."""
    path = os.path.join(HERE, "build", "outlines.pickle")
    key = digest()
    if os.path.exists(path):
        with open(path, "rb") as f:
            k, data = pickle.load(f)
        if k == key:
            return data
    names = list(LIGATURES)
    kinds = ["letters", "extra", "figures", "symbols", "marks"]
    kinds += [names[i::4] for i in range(4) if names[i::4]]
    added = ["special", list(MORE)]
    jobs = [(s, k) for s in STYLES for k in [*kinds, *added]]
    data = {s: ({}, {}, set()) for s in STYLES}
    later = {s: {} for s in STYLES}
    with ProcessPoolExecutor(2) as pool:
        for (s, k), (o, c, i) in zip(jobs, pool.map(job, jobs)):
            (later[s] if k in added else data[s][0]).update(o)
            data[s][1].update(c)
            data[s][2].update(i)
    for s in STYLES:
        g = data[s][0]
        compose(g)
        # new glyphs follow the old ones, in the order of the character set
        first = [n for n in SPECIAL if n in later[s]]
        g |= {n: later[s][n] for n in [*first, *(n for n in later[s] if n not in SPECIAL)]}
        for n in DIGITS:
            g[f"{n}.{PLAIN}.tnum"] = g[f"{n}.{PLAIN}"]
        g["zero.slash.tnum"] = g["zero.slash"]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        pickle.dump((key, data), f)
    return data


def extent(cs, lo, hi):
    """Leftmost and rightmost ink between two heights."""
    xs = [p[0] for c in cs for p in flatten(c) if lo <= p[1] <= hi]
    return (min(xs), max(xs)) if xs else None


def anchors(name, cs):
    """Where accents sit on a plain letter: top, bottom, ogonek."""
    cap = name[0].isupper()
    h, gap = (700, 60) if cap else (510, 46)
    top = extent(cs, h - 45, h + 30)
    x = sum(top) / 2
    low = extent(cs, -30, 45)
    key = name.upper()
    bx = sum(low) / 2
    side = BELOW_SIDE.get(key)
    og = bx if side is None else low[1] - side * h
    return {"top": (round(x), h + gap), "bottom": (round(bx), 0), "ogonek": (round(og), 0)}


def compose(g):
    finish = build_shape.finish
    for name, (_, base, mark) in COMPOSITES.items():
        cap = base.isupper()
        a = anchors(base, g[base])
        tail = ".cap" if cap else ""
        if mark == "caronalt":
            m = g["caronalt" + tail]
            x1 = extent(g[base], 300 if cap else 220, 800)[1]
            at = (x1 + (62 if cap else 50), 640 if cap else 466)
        else:
            m = g[f"{mark}comb{tail}"]
            at = a[mark if mark == "ogonek" else ("bottom" if mark in BELOW else "top")]
        m = moved(m, *at)
        if mark in ("cedilla", "ogonek"):
            g[name] = finish(union(ring_paths(g[base]), ring_paths(m)), [])
        else:
            g[name] = g[base] + m
    for n in SPACING:
        m = g[f"{n}comb"]
        g[n] = moved(m, 0, 0 if n in BELOW else 550)
    g["dotlessi"] = g["i"]
    g["i.dot"] = g["i"] + moved(g["dotaccentcomb"], *anchors("i", g["i"])["top"])
    g["longs"] = g["s"]
    g["kgreenlandic"] = g["k"]
    q = g["quoteright"]
    g["napostrophe"] = moved(q, bounds(g["n"])[0] - bounds(q)[2] - 24, -190) + g["n"]
    for n in DIGITS:
        g[n + ".tnum"] = g[n]
