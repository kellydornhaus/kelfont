"""Optical fitting of Keldal. All dimensions in thousandths of an em."""

import ctypes
import io
import string
import unicodedata
from collections import defaultdict

import freetype as ft
import numpy as np
from fontTools.ttLib import TTFont


def labels(font, new=()):
    result = {
        v: chr(k)
        for k, v in font.getBestCmap().items()
        if not unicodedata.category(chr(k)).startswith(("M", "Z", "C"))
    }
    result.update(
        {
            g: g[4:]
            for g in font.getGlyphOrder()
            if g.startswith("join") and len(g) == 6 and g[4:] != "OF"
        }
    )
    return {g: s for g, s in result.items() if g not in new}


def profiles(font, glyphs=None):
    buf = io.BytesIO()
    font.save(buf)
    face = ft.Face(io.BytesIO(buf.getvalue()))
    face.set_pixel_sizes(0, 250)
    names = glyphs or labels(font)
    left = np.full((340, len(names)), 3000, dtype=np.int16)
    right = left.copy()
    for i, g in enumerate(names):
        face.load_glyph(font.getGlyphID(g), ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING)
        slot = face.glyph
        b = slot.bitmap
        pixels = (
            np.frombuffer(
                ctypes.string_at(b._FT_Bitmap.buffer, b.pitch * b.rows), np.uint8
            ).reshape(b.rows, b.pitch)[:, : b.width]
            > 0
        )
        mask = np.flatnonzero(pixels.any(axis=1))
        rows = mask + 270 - slot.bitmap_top
        left[rows, i] = (pixels[mask].argmax(axis=1) + slot.bitmap_left) * 4
        right[rows, i] = (
            font["hmtx"][g][0]
            + (pixels[mask, ::-1].argmax(axis=1) - slot.bitmap_left - b.width) * 4
        )
    return names, left, right


def gaps(left, right):
    # Conservative clearance includes neighboring scanlines, protecting tips on diagonals.
    result = np.full((left.shape[1], left.shape[1]), 3000, dtype=np.int16)
    near = np.minimum.reduce([np.roll(left, i, axis=0) + i * i for i in range(-5, 6)])
    for a, b in zip(right, near):
        np.minimum(result, a[:, None] + b, out=result)
    return result


def adjustments(font):
    names = labels(font)
    result = defaultdict(int)
    for l in font["GPOS"].table.LookupList.Lookup:
        for sub in l.SubTable:
            if getattr(sub, "ExtensionLookupType", l.LookupType) != 2:
                continue
            st = getattr(sub, "ExtSubTable", sub)
            for a in st.Coverage.glyphs:
                if a not in names:
                    continue
                rec = st.Class1Record[st.ClassDef1.classDefs.get(a, 0)]
                for b in st.ClassDef2.classDefs:
                    val = rec.Class2Record[st.ClassDef2.classDefs[b]].Value1
                    if val and val.XAdvance:
                        result[names[a], names[b]] = val.XAdvance
    return result


def clearance(path):
    f = TTFont(path)
    names, left, right = profiles(f)
    v = gaps(left, right)
    pairs = adjustments(f)
    index = {s: i for i, s in enumerate(names.values())}
    for (a, b), n in pairs.items():
        v[index[a], index[b]] += n
    a, b = np.unravel_index(v.argmin(), v.shape)
    return int(v[a, b]), (list(index)[a], list(index)[b])


def base(s):
    return unicodedata.normalize("NFD", s)[0]


def optical(a, b, left, right):
    top = 540 if a.islower() or b.islower() else 744
    values = (left + right)[270 - top // 4 : 270]
    values = values[values < 2500]
    if not len(values):
        return 320, 320
    return float(np.minimum(values, 325).mean()), int(values.min())


# Per-class corrections from the word proofs
TUNE = {
    "77": -10,
    "£3": 10,
    "TH": 0,
    "WY": -31,
    "YV": -31,
    "LY": -76,
    "TY": -36,
    "AY": -104,
    "VA": -117,
    "AV": -131,
    "RA": -21,
    "KA": -20,
    "XA": -24,
    "FJ": -101,
    "Fr": -57,
    "Th": -93,
    "Tr": -101,
    "'A": -30,
    '"A': -30,
    "T1": -20,
    "A4": -20,
    "LT": -92,
    "LA": -21,
    "TA": -143,
    "YA": -91,
    "AW": -126,
    "TT": 27,
    "tt": 21,
    "TO": -32,
    "FO": -18,
    "OY": -27,
    "oy": -18,
    "AT": -112,
    "at": -91,
    "OW": -21,
    "ly": -74,
    "ay": -100,
    "va": -105,
    "av": -107,
    "lt": -77,
    "ta": -119,
    "ya": -102,
    "Ty": -156,
    "To": -146,
    "Ti": -124,
    "Tl": -112,
    "Fi": -92,
    "Ta": -131,
    "Va": -114,
    "Wa": -107,
}


def fit(a, b, avg, close, text):
    if a + b in TUNE:
        return TUNE[a + b]
    if a + b == "Po":
        return -44 if text else -50
    if a in "FTPYVW" and b in string.ascii_lowercase and a + b not in TUNE:
        # Allow a little more air where the two sizes meet.
        target = 144 if a in "FTP" else 137
        return (
            round(max(-172, min(32, (target - 0.69 * avg - 0.31 * close) * 0.88)) / 2)
            * 2
        )
    if a in string.digits and b in string.digits:
        if a + b == "11":
            return -16
        if a + b == "17":
            return -37
        if a + b == "71":
            return -32
        return round(max(-54, min(12, (147 - 0.64 * avg - 0.36 * close) * 0.60)))
    if (a in string.digits and b in string.ascii_letters) or (
        a in string.ascii_letters and b in string.digits
    ):
        return round(max(-78, min(12, (152 - 0.68 * avg - 0.32 * close) * 0.56)))
    if b in ".,":
        if a in string.digits:
            return [-65, 1, -8, -26, -12, -40, -33, -121, -26, -83][int(a)] + (
                5 if b == "," else 0
            )
        if a in "VWTPFY":
            return {
                "V": -172,
                "W": -174,
                "T": -157,
                "P": -119,
                "F": -114,
                "Y": -79 if text else -72,
            }[a]
    if a in ".," and b in string.digits:
        return round(max(-68, min(0, 98 - close)))
    if a + b in [
        "HH",
        "HO",
        "OH",
        "OO",
        "NN",
        "NO",
        "ON",
        "hh",
        "ho",
        "oh",
        "oo",
        "nn",
        "no",
        "on",
    ]:
        return 0
    if a in string.ascii_letters and b in string.ascii_letters:
        target = 133 if a.islower() or b.islower() else 168
        delta = target - 0.69 * avg - 0.31 * close
        return round(max(-178, min(32, delta * 0.88)) / 2) * 2
    if a in ".," and b in "TYVW":
        return -186
    if a in "“‘«‹" or b in "”’»›.,:;!?":
        return round(max(-152, min(0, 78 - close)) * 0.88)
    return 0


def feature(font, text, alike=None):
    # glyphs that were added later follow the plain letters at their two ends
    alike = alike or {}
    names = labels(font, alike)
    _, left, right = profiles(font, names)
    floors = gaps(left, right)
    sets = [defaultdict(list), defaultdict(list)]
    identity = {s: i for i, s in enumerate(names.values())}
    for i, s in enumerate(names.values()):
        for side, c in enumerate((s[-1], s[0])):
            key = base(c)
            # Accents follow their bases. A subgroup changes only for physical clearance.
            if key != c and key.islower():
                key += "*"
            sets[side][key].append(i)
    values = {}
    for group, ia in sets[0].items():
        a = group[0]
        for other, ib in sets[1].items():
            b = other[0]
            avg, close = optical(
                a, b, left[:, identity.get(b, ib[0])], right[:, identity.get(a, ia[0])]
            )
            v = fit(a, b, avg, close, text)
            safe = (53 if text else 47) - int(floors[np.ix_(ia, ib)].min())
            if a + b in ("RA", "KA", "XA", "LA"):
                safe -= 17 if text else 15
            elif a + b in ("AX", "ax", "ra", "ka", "xa"):
                safe -= 7
            val = max(v, safe)
            if val and (abs(val) > 4 or safe > 0):
                values[group, other] = val
    lines = []
    keys = []
    for side, classes in enumerate(sets):
        ids = {}
        for i, (key, indices) in enumerate(classes.items()):
            name = f"@K{side}x{i}"
            ids[key] = name
            own = [list(names)[j] for j in indices]
            follow = [g for g, ends in alike.items() if ends and ends[side] == key]
            members = " ".join(own + follow)
            lines.append(f"{name} = [{members}];")
        keys.append(ids)
    print(len(values), "kern values,", len(sets[0]), "by", len(sets[1]), "classes")
    return "\n".join(
        [
            *lines,
            "feature kern {",
            "lookupflag IgnoreMarks;",
            *exceptions(font, values, sets, names, alike, 34 if text else 28),
            *(f"pos {keys[0][a]} {keys[1][b]} {v};" for (a, b), v in values.items()),
            "} kern;",
        ]
    )


def exceptions(font, values, sets, names, alike, least):
    """More room where a special letter would touch a neighbor that its plain form clears."""
    order = list(names)
    where = [{order[j]: k for k, js in s.items() for j in js} for s in sets]
    new = [g for g, ends in alike.items() if ends]
    for g in new:
        where[0][g], where[1][g] = alike[g]
    n, both = len(order), [*order, *new]
    _, left, right = profiles(font, both)
    floors = gaps(left, right)
    out = []
    for i, a in enumerate(both):
        for j, b in enumerate(both):
            if i < n and j < n or a not in where[0] or b not in where[1]:
                continue
            if any(g.endswith(".tail") for g in (a, b)) and floors[i, j] < -200:
                continue  # a tail is never set before a sign that reaches as low
            k = values.get((where[0][a], where[1][b]), 0)
            if floors[i, j] + k < least:
                out.append(f"enum pos {a} {b} {round(least - floors[i, j])};")
    return out


def report(path):
    font = TTFont(path)
    names, l, r = profiles(font)
    pairs = adjustments(font)
    scores = []
    for i, a in enumerate(names.values()):
        for j, b in enumerate(names.values()):
            if (
                len(a + b) != 2
                or a not in string.ascii_letters + string.digits + "$£¥€,.'"
                or b not in string.ascii_letters + string.digits + "$£¥€,.'"
                or (a.islower() and b.isupper())
            ):
                continue
            avg, close = optical(a, b, l[:, j], r[:, i])
            val = pairs[a, b]
            scores.append((round(avg + val), a + b, val, close + val))
    print("area pair adjustment nearest")
    for row in sorted(scores, reverse=True):
        print(*row)


if __name__ == "__main__":
    import sys

    report(sys.argv[1])
