"""The family's own letters in every master weight."""

import hashlib
import pickle
from multiprocessing import Pool
from pathlib import Path

import source
import tuning
import weights as W
from kit import WEIGHTS, Glyph

HERE = Path(__file__).parent
KEPT = Path("/tmp/kelfont-blocks")


def one(job):
    family, name, w, contours, wide = job
    if not contours:
        return contours, wide
    strokes = tuning.STROKES[family].get(name)
    new = W.reweigh(contours, W.MASTERS[w], strokes)
    return W.fit(contours, new, wide, W.MASTERS[w])


def load(family):
    """{name: Glyph} and {name: codes}, in the order of the source."""
    glyphs = source.load(family)
    text = b"".join(
        (HERE / f"{n}.py").read_bytes()
        for n in ("weights", "tuning", "source", "letters")
    )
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
