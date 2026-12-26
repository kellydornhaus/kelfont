"""All glyphs of a family: {name: Glyph}, codes, and what each is like."""

import json
from pathlib import Path

import accents
import letters
import source
from kit import Glyph
from signs import Signs

PLACES = json.loads((Path(__file__).parent / "places.json").read_text())
ALIAS = {"Kelblop": {"O": 0xD8, "o": 0xF8}}  # codes that pointed at plain letters


def spaced(signs, m):
    return signs.spaced(m, 0.7)


def load(family):
    raw = source.load(family)
    old, codes = letters.load(family)
    round_ = family == "Kelblop"
    for name, code in ALIAS.get(family, {}).items():
        codes[name] = [c for c in codes[name] if c != code]
    signs = Signs(old, round_)
    new = signs.draw()
    glyphs = {n: old[n] for n in old}
    for name, g in new.items():
        if name in glyphs:
            glyphs[name] = g
    marks = accents.marks(old, round_)
    byname = {n: c for c, n, _ in accents.MARKS}
    for name in accents.JOINING:
        glyphs[name] = marks[byname[name]].wide(0)
    for name, code in accents.TWICE.items():
        glyphs[name] = marks[code].wide(0)
    glyphs["uni0303"] = marks[0x303].wide(0)
    alone = {c: n for n, cs in codes.items() for c in cs}
    for code, name, single in accents.MARKS:
        if single:
            lift = 0 if code in accents.BELOW else 548
            m = marks[code].shift(0, lift)
            glyphs[alone[single]] = spaced(signs, m)
    built, like, spots, gap = accents.letters(glyphs, codes, marks, raw, PLACES[family])
    glyphs |= built
    if round_:
        glyphs["Oslash"], glyphs["oslash"] = new["Oslash"], new["oslash"]
        codes["Oslash"], codes["oslash"] = [0xD8], [0xF8]
    like |= {
        "AE": "A", "OE": "O", "oe": "o", "ae": "a", "Eth": "D", "Dcroat": "D", "Oslash": "O",
        "oslash": "o", "dotlessi": "i", "uni0237": "j", "Lslash": "L", "lslash": "l", "nbspace": "space",
    }  # fmt: skip
    out = Family(family, glyphs, codes, like, spots, gap, raw)
    out.fresh = set(new) | set(accents.JOINING)
    return out


class Family:
    def __init__(self, name, glyphs, codes, like, spots, gap, raw):
        self.name, self.glyphs, self.codes = name, glyphs, codes
        self.like, self.spots, self.gap, self.raw = like, spots, gap, raw
        self.fresh = set()  # redrawn glyphs
        self.extra = {}  # feature rules by tag
        self.loose = set()  # letters whose tilt opens holes between slanted sides
        self.beside = []  # sets of special letters that stand side by side

    def add(self, name, glyph: Glyph, like=None, code=None):
        assert name not in self.glyphs, name
        self.glyphs[name] = glyph
        self.codes[name] = [code] if code else []
        if like:
            self.like[name] = like
