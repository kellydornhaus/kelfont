"""The family's own letters in every master weight."""

import hashlib
import pickle
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import source
import tuning
import weights as W
from kit import WEIGHTS, Glyph

HERE = Path(__file__).parent
KEPT = Path("/tmp/kelfont-blocks")


SMALLER = {"bullet": 0.76, "ellipsis": 0.72}  # solid dots in the lightest weight


# In the heaviest weight these only grow sideways, or their gaps would close.
SIDEWAYS = {
    *"aegsSGfijB",
    "ampersand",
    "at",
    "eight",
    "exclam",
    "question",
    "three",
}
FIXED = {"percent", "perthousand"}  # these are full already
HALF = {"numbersign"}
LITTLE = {
    "plus",
    "braceleft",
    "braceright",
    "asciitilde",
}  # these take a third of the growth

# The bar of & stands out as clearly as in Regular.
STUB = {"Kelblok": (680, 700, 18), "Kelblop": (645, 672, 20)}

# Room added across the counters of the heaviest weight: from, to, how much.
EVEN = {("Kelblop", "E"): (6, 9)}  # small pieces of one edge, made straight
OPEN = {
    "Kelblok": {"g": (180, 330, 26), "ampersand": (255, 385, 26), "euro": (12, 40, 22)},
    "Kelblop": {"euro": (22, 70, 22)},
}


def opened(contours, wide, band):
    lo, hi, more = band

    def move(s):
        return s + np.stack(
            [np.clip((s[:, 0] - lo) / (hi - lo), 0, 1) * more, 0 * s[:, 0]], 1
        )

    return [[move(s) for s in c] for c in contours], wide + more


def shrink(contours, k):
    """Every dot made smaller where it stands."""
    out = []
    for c in contours:
        lo, hi = W.box([c])
        middle = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2])
        if hi[1] < 300:
            middle[1] = lo[1]
        out.append([(s - middle) * k + middle for s in c])
    return out


def one(job):
    family, name, w, contours, wide = job
    if not contours:
        return contours, wide
    if w == 100 and name in SMALLER:
        return shrink(contours, SMALLER[name]), wide
    strokes = tuning.STROKES[family].get(name)
    if w == 900 and name in FIXED:
        w = 400
    new = W.reweigh(contours, W.MASTERS[w], strokes)
    if w == 900 and name in SIDEWAYS | HALF | LITTLE:
        k = np.array(
            [0.35, 0.35] if name in LITTLE else [0.4 if name in HALF else 1, 0]
        )
        old = W.reweigh(contours, W.MASTERS[400], strokes)
        new = [[a + (b - a) * k for a, b in zip(c, d)] for c, d in zip(old, new)]
    if w == 900 and (family, name) in EVEN:
        first, last = EVEN[family, name]
        a, b = new[0][first][0].copy(), new[0][last][-1].copy()
        for i in range(first, last + 1):
            s = new[0][i]
            s[:, 1] = a[1] + (b[1] - a[1]) * (s[:, 0] - a[0]) / (b[0] - a[0])
    new, wide = W.fit(contours, new, wide, W.MASTERS[w])
    if w == 900 and name in OPEN.get(family, {}):
        new, wide = opened(new, wide, OPEN[family][name])
    if w == 900 and name == "ampersand":
        new, wide = opened(new, wide, STUB[family])
    return new, wide


def load(family):
    """{name: Glyph} and {name: codes}, in the order of the source."""
    glyphs = source.load(family)
    text = b"".join(
        (HERE / f"{n}.py").read_bytes()
        for n in ("weights", "tuning", "source", "letters")
    )
    text += pickle.dumps(glyphs)
    kept = KEPT / f"{family}-{hashlib.sha256(text).hexdigest()[:16]}"
    if kept.exists():
        out = pickle.loads(kept.read_bytes())
    else:
        jobs = [
            (family, n, w, cs, wide)
            for n, (cs, wide, _) in glyphs.items()
            for w in WEIGHTS
        ]
        with Pool(8) as pool:
            done = pool.map(one, jobs, chunksize=1)
        out = {n: Glyph() for n in glyphs}
        for (_, n, w, *_), new in zip(jobs, done):
            out[n][w] = new
        KEPT.mkdir(exist_ok=True)
        kept.write_bytes(pickle.dumps(out))
    return out, {n: codes for n, (_, _, codes) in glyphs.items()}
