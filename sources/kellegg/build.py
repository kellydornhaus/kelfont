"""Build the Kellegg family: python build.py"""

import hashlib
import pickle
from pathlib import Path

import numpy as np
from fontTools.agl import AGL2UV
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen

import accents
import signs  # noqa: F401  (adds its drawings to G)
import weights
from geom import contours, crack, orient, path, tidy
from kerning import features, marking, measure
from letters import CAP, CRACKS, XH, G, S, draw
from weights import MASTERS, NAMES

ROUND, NOOK, LIP = 40, 14, 8
UNI = {n: AGL2UV[n] for n in G if n in AGL2UV} | dict(
    gravecomb=0x300, acutecomb=0x301, circumflexcomb=0x302, tildecomb=0x303,
    macroncomb=0x304, brevecomb=0x306, dotaccentcomb=0x307, dieresiscomb=0x308,
    ringcomb=0x30A, hungarumlautcomb=0x30B, caroncomb=0x30C, turnedcommacomb=0x312,
    commaaccentcomb=0x326, cedillacomb=0x327, ogonekcomb=0x328, uni1E9E=0x1E9E,
    minute=0x2032, second=0x2033, dotlessj=0x237, mu=0xB5, periodcentered=0xB7,
    macron=0xAF, fraction=0x2044,
)  # fmt: skip
SAME = {0xA0: "space",
    0x110: "Eth", 0x2009: "thinspace", 0x2D: "hyphen", 0x3BC: "mu", 0x2215: "fraction", 0x2219: "periodcentered", 0x2010: "hyphen", 0x2011: "hyphen"}  # fmt: skip
CRACK_CODES = 0xE100  # the first private code point of the cracked letters
TITLES = {n: 0xE120 + i for i, n in enumerate(("O.yolk", "O_O", "T_T", "L_L"))}  # fmt: skip
SOURCES = "accents build geom letters signs weights".split()
UP, DOWN, VERSION = 980, 300, "1.000"

# letters whose notches or ends are rounder than the rest
SOFT = {n: (ROUND, 30) for n in "abdhmnpqruy"}
SOFT |= {
    n: (54, NOOK) for n in ("C", "S", "c", "s", "two", "three", "five", "question")
}
SOFT |= {"g": (56, 44), "A": (ROUND, 24)}
SOFT |= {n + t: SOFT[n] for n in "aAuUcCsS" for t in ("ogonek", "cedilla") if n in SOFT}
SOFT |= {n: (ROUND, 30) for n in ("eng", "Eng", "dcroat", "hbar", "mu", "thorn")}

KINDS = dict(
    foot="period comma ellipsis quotesinglbase quotedblbase",
    low="colon semicolon exclamdown questiondown dotlessi dotlessj ae oe eth thorn "
    "germandbls eng kgreenlandic longs mu dcroat hbar lslash tbar oslash f_f f_i f_l "
    "f_f_i f_f_l t_t",
    head="quotesingle quotedbl quoteleft quoteright quotedblleft quotedblright minute "
    "second degree caronslit",
    free="hyphen hyphen.case plus minus equal plusminus divide multiply logicalnot less "
    "greater asciitilde periodcentered bullet endash emdash underscore guilsinglleft "
    "ordbar guilsinglright guillemotleft guillemotright arrowleft arrowup arrowright arrowdown",
)
KIND = {n: k for k, names in KINDS.items() for n in names.split()}


def char(name):
    return chr(UNI[name]) if name in UNI else name


def kind(name):
    if name.endswith((".cap", "comb")):
        return "mark"
    stem = name.removesuffix("cedilla").removesuffix("ogonek")
    low = len(stem) == 1 and stem.islower()
    return KIND.get(name, "low" if low else "cap")


def cracked(per, spec):
    """Cut the same crack into every master."""
    x, y, flip, size = spec
    out, raw = {}, None
    for w in sorted(per, key=lambda w: w != 700):
        m = MASTERS[w]
        k = (S + 2 * m["dx"]) / S
        shape = path(*per[w])
        x1 = shape.bounds[2] / path(*per[700]).bounds[2]
        cut = crack(
            shape, x * x1, y, flip, size * k**0.6, 46 * size * k**0.3, depth=k**0.65
        )
        cs = orient([tidy(c) for c in contours(cut)])
        if w != 700:
            cs = weights.align(cs, raw)
        else:
            raw = cs
        done = []
        for c, like in zip(cs, raw):
            ks = [
                i
                for i in range(len(like))
                if abs(weights.turn(like[i - 1], like[i])) > 0.42
            ]
            turns = [weights.turn(like[i - 1], like[i]) for i in ks]
            done.append(weights.rounded(list(c), ks, LIP, 0, turns))
        out[w] = done
    return out


def drawings(parts=True):
    """name: (masters, {weight: advance width}, code point)"""
    out, extra = {}, {}
    code = CRACK_CODES
    for name, (_, l, r) in G.items():
        if name == "space":
            for n, k, u in (("space", 1, 32), ("thinspace", 0.5, 0x2009)):
                widths = {w: round(k * (r - 0.3 * MASTERS[w]["dx"])) for w in MASTERS}
                out[n] = ({w: [] for w in MASTERS}, widths, u)
            continue
        soft = SOFT.get(name, (ROUND, NOOK))
        per = weights.masters(lambda now: draw(name, now), kind(name), soft, name)
        versions = [(name, per, UNI.get(name) or TITLES.get(name))]
        for i, spec in enumerate(CRACKS.get(name, ()), 1):
            versions.append((f"{name}.crack{i}", cracked(per, spec), code))
            code += 1
        widths = {}
        for w, cs in per.items():
            m = weights.pen(w, kind(name), name)
            give = m["air"] * m["dx"]
            x1 = path(*cs).bounds[2]
            widths[w] = (round(l + give), round(l + x1 + r + 2 * give))
        for n, p, u in versions:
            p = {
                w: [[[q + (widths[w][0], 0) for q in s] for s in c] for c in cs]
                for w, cs in p.items()
            }
            p = weights.finish(p)
            assert weights.same(p), n
            wide = {w: 0 if n.endswith("comb") else widths[w][1] for w in widths}
            (extra if ".crack" in n else out)[n] = (p, wide, u)
    like = accents.compose(out) if parts else {}
    out |= extra
    for n in [n for n in out if n.endswith(".cap") or n == "caronslit"]:
        del out[n]
    return out, like


def charstring(cs, width):
    pen = T2CharStringPen(width, None)
    for c in cs:
        pen.moveTo(tuple(c[0][0]))
        for i, s in enumerate(c):
            if len(s) == 4:
                pen.curveTo(*(tuple(q) for q in s[1:]))
            elif i < len(c) - 1:
                pen.lineTo(tuple(s[1]))
        pen.closePath()
    return pen.getCharString()


def at(values, w):
    ks = sorted(values)
    return round(float(np.interp(w, ks, [values[k] for k in ks])))


def spots(glyphs, w):
    """Anchors of a weight between the masters."""
    per = {m: accents.anchors(glyphs, m) for m in MASTERS}
    mid = lambda *v: at(dict(zip(MASTERS, v)), w)
    base, above, below = {}, {}, {}
    for n in per[700][0]:
        a, b, c = (per[m][0][n] for m in MASTERS)
        base[n] = [[mid(a[i][k], b[i][k], c[i][k]) for k in (0, 1)] for i in (0, 1)]
    for i, out in ((1, above), (2, below)):
        for n in per[700][i]:
            a, b, c = (per[m][i][n] for m in MASTERS)
            out[n] = [mid(a[k], b[k], c[k]) for k in (0, 1)]
    return base, above, below


def text(font, w):
    """The feature code of one weight; every weight has the same rules."""
    glyphs, like, pairs = font
    rules = features(glyphs, like, pairs, lambda v: at(v, w))
    return "\n".join(rules + marking(*spots(glyphs, w)))


def names(w):
    style = NAMES[w]
    full = "Kellegg" + ("" if w == 400 else f" {style}")
    out = {
        "copyright": "Copyright 2026 Kelly Dornhaus",
        "familyName": "Kellegg" if w in (400, 700) else f"Kellegg {style}",
        "styleName": style if w in (400, 700) else "Regular",
        "uniqueFontIdentifier": f"{VERSION};KELL;Kellegg-{style}",
        "fullName": full,
        "version": f"Version {VERSION}",
        "psName": f"Kellegg-{style}",
        "manufacturer": "Kelly Dornhaus",
        "designer": "Kelly Dornhaus",
        "description": "A friendly display family built from one egg.",
        "licenseDescription": "This Font Software is licensed under the SIL Open Font "
        "License, Version 1.1. This license is available with a FAQ at: "
        "https://openfontlicense.org",
        "licenseInfoURL": "https://openfontlicense.org",
    }
    if w not in (400, 700):
        out |= {"typographicFamily": "Kellegg", "typographicSubfamily": style}
    return out


def assemble(font, w, quadratic=None, rules=True):
    """One weight as a font object: CFF, or TrueType from ready curves."""
    glyphs = font[0]
    box = [(60, 0), (440, 0), (440, 700), (60, 700)]
    hole = [(120, 60), (120, 640), (380, 640), (380, 60)]
    nd = [
        [[np.array(a), np.array(b)] for a, b in zip(k, k[1:] + k[:1])]
        for k in (box, hole)
    ]
    metrics, cmap, shapes = {".notdef": (500, 60)}, {}, {".notdef": nd}
    for n, (per, widths, u) in glyphs.items():
        shapes[n] = weights.blend(per, w)
        left = min((q[0] for c in shapes[n] for s in c for q in s), default=0)
        metrics[n] = (at(widths, w), round(left))
        if u:
            cmap[u] = n
    cmap |= {u: n for u, n in SAME.items() if n in glyphs}
    fb = FontBuilder(1000, isTTF=quadratic is not None)
    fb.setupGlyphOrder(list(shapes))
    fb.setupCharacterMap(cmap)
    style = NAMES[w]
    if quadratic is None:
        info = {
            "FullName": f"Kellegg {style}",
            "FamilyName": "Kellegg",
            "Weight": style,
        }
        strings = {n: charstring(cs, metrics[n][0]) for n, cs in shapes.items()}
        fb.setupCFF(f"Kellegg-{style}", info, strings, {})
    else:
        fb.setupGlyf(quadratic)
        metrics = {n: (metrics[n][0], getattr(g, "xMin", 0)) for n, g in quadratic.items()}  # fmt: skip
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=UP, descent=-DOWN)
    fb.setupNameTable(names(w), mac=False)
    fb.setupOS2(
        sTypoAscender=UP,
        sTypoDescender=-DOWN,
        sTypoLineGap=0,
        usWinAscent=UP,
        usWinDescent=DOWN,
        sxHeight=XH,
        sCapHeight=CAP,
        usWeightClass=w,
        fsType=0,
        achVendID="KELL",
        fsSelection=0x80 | {400: 0x40, 700: 0x20}.get(w, 0x40),
        version=4,
    )
    fb.setupPost(underlinePosition=-98, underlineThickness=104)
    fb.font["head"].macStyle = 1 if w == 700 else 0
    fb.font["head"].fontRevision = float(VERSION)
    if rules:
        addOpenTypeFeaturesFromString(fb.font, text(font, w))
    fb.font["OS/2"].recalcUnicodeRanges(fb.font)
    fb.font["OS/2"].recalcCodePageRanges(fb.font)
    fb.font["OS/2"].recalcAvgCharWidth(fb.font)
    return fb.font


def family():
    """The drawings and their kerning; drawings are kept until their code changes."""
    here = Path(__file__).parent
    code = b"".join((here / f"{n}.py").read_bytes() for n in SOURCES)
    kept = here / "shots" / f"drawings-{hashlib.sha256(code).hexdigest()[:12]}.pickle"
    if kept.exists():
        glyphs, like = pickle.loads(kept.read_bytes())
    else:
        for old in kept.parent.glob("drawings-*.pickle"):
            old.unlink()
        glyphs, like = drawings()
        kept.parent.mkdir(exist_ok=True)
        kept.write_bytes(pickle.dumps((glyphs, like)))
    return glyphs, like, measure(glyphs, like)


if __name__ == "__main__":
    font = family()
    out = Path("fonts/otf")
    out.mkdir(parents=True, exist_ok=True)
    for weight, label in NAMES.items():
        assemble(font, weight).save(out / f"Kellegg-{label}.otf")
    print("built", len(font[0]), "glyphs in", len(NAMES), "weights")
