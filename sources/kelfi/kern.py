"""Class kerning, in units, Regular and Bold, and the other features."""

import latin
from glyphs import FIGURES, GLYPHS
from ligatures import LIGA, TITLE
from symbols import CASED

LEFT = {  # what the right side of a letter looks like
    "round": "b o p O D Q e zero zero.slash",
    "flat": "a d h i m n q u H I M N U J G g y",
    "vee": "v w",
    "Vee": "V W",
    "Y": "Y",
    "T": "T",
    "F": "F",
    "P": "P",
    "L": "L",
    "A": "A",
    "Kk": "K X k x",
    "R": "R",
    "r": "r",
    "f": "f",
    "t": "t",
    "l": "l",
    "C": "C c",
    "seven": "seven",
    "stop": "period comma",
    "quo": "quoteright quoteleft quotesingle quotedbl quotedblleft quotedblright",
    "dash": "hyphen",
    "open": "parenleft bracketleft braceleft",
    "E": "E Z",
    "fig": "one two three four five six eight nine",
}
RIGHT = {  # what the left side looks like
    "ro": "c d e g o q",
    "a": "a",
    "s": "s",
    "RO": "C G O Q",
    "st": "m n p r u y",
    "vee": "v w",
    "Vee": "V W",
    "Y": "Y",
    "T": "T",
    "A": "A",
    "J": "J",
    "x": "x z",
    "X": "X Z",
    "t": "t f",
    "stop": "period comma",
    "quo": "quoteright quoteleft quotesingle quotedbl quotedblleft quotedblright",
    "dash": "hyphen",
    "colon": "colon semicolon",
    "paren": "parenright bracketright braceright",
    "fig": "one two three four five six seven eight nine zero",
}
PAIRS = """
T ro -74 -62; T a -70 -58; T s -66 -54; T st -52 -42; T vee -44 -34; T x -46 -36; T A -48 -42
T stop -84 -72; T dash -60 -50; T J -60 -50; T colon -30 -20; T RO -14 -10; T Vee 12 10; T paren 30 34
Vee paren 26 24; Y paren 26 24; F paren 20 18; f paren 34 34; L A 10 10; t quo 10 12
Vee ro -34 -28; Vee a -34 -28; Vee s -28 -22; Vee st -18 -14; Vee A -60 -54; Vee stop -74 -64
Vee dash -28 -22; Vee RO -12 -8; Vee J -44 -36
Y ro -62 -54; Y a -58 -50; Y s -52 -44; Y st -40 -32; Y vee -28 -20; Y A -60 -54; Y stop -84 -72
Y dash -56 -46; Y RO -26 -20; Y J -56 -48; Y colon -26 -18; Y x -30 -22
F ro -22 -18; F a -28 -24; F A -48 -42; F stop -66 -56; F J -60 -50; F st -12 -10; F s -18 -14
P ro -14 -10; P a -14 -12; P A -52 -46; P stop -96 -84; P J -56 -48; P dash -14 -10; P s -8 -6
L Vee -56 -46; L Y -70 -60; L T -70 -60; L vee -34 -28; L RO -20 -14; L quo -80 -64; L dash -30 -20; L ro -8 -6
A Vee -60 -54; A Y -60 -54; A T -40 -34; A vee -22 -18; A RO -16 -12; A quo -56 -46; A ro -8 -6; A t -12 -8
Kk ro -24 -20; Kk RO -28 -22; Kk dash -34 -28; Kk a -8 -6; Kk s -8 -6; Kk vee -8 -6; Kk t -8 -6
R T -16 -12; R Vee -14 -10; R Y -24 -20; R ro -8 -6; R RO -8 -6
r ro -12 -8; r a -14 -10; r stop -66 -58; r dash -20 -16; r vee 8 6; r t 6 4; r s -4 -4
f ro -14 -10; f a -10 -8; f stop -40 -34; f dash -18 -14; f quo 24 24; f s -8 -6
vee ro -12 -10; vee a -12 -10; vee stop -52 -46; vee s -8 -6; vee dash -12 -8; vee A -20 -16
round Vee -16 -12; round Y -34 -28; round T -40 -34; round A -20 -16; round vee -10 -8; round x -10 -8; round X -18 -14
round stop -8 -6; round quo -14 -10
C ro -6 -4; C RO -8 -6; C T 0 10; quo T 10 22; T quo 12 22; open T 10 20; T T 2 8; E T 4 12
fig stop 0 8; stop fig 0 8; C Y -20 -14; C dash -10 -8
flat T -20 -16; flat Y -14 -10
l vee -24 -24; l t -14 -14; l ro -6 -6; l quo -30 -26
t vee -8 -8; t ro -6 -4; t dash -14 -10
seven paren 22 44; seven stop -80 -70; seven A -44 -38; seven dash -30 -24; seven ro -30 -24
dash T -60 -50; dash Y -56 -46; dash Vee -28 -22; dash A -14 -10; dash X -30 -24; dash x -12 -10
stop quo -60 -50; stop T -70 -60; stop Y -70 -60; stop Vee -60 -52
quo A -60 -50; quo ro -26 -20; quo stop -90 -80; quo J -60 -50; quo s -16 -12; quo a -20 -16
"""


def at_weight(r, b, t):
    """Pulls hold their strength in Black, pushes grow with the weight."""
    if t <= 1:
        return round(r + (b - r) * max(-0.6, t))
    black = r * 1.28 if r < 0 else b + (b - r) * 0.6
    return round(b + (black - b) * (t - 1))


SINGLE = [
    ("y", "j", 0, 16),
    ("g", "j", 0, 16),
    ("F", "question", 6, 12),
    ("parenright", "question", 12, 24),
    ("question", "question", 4, 12),
    ("y", "question", 4, 16),
    ("F", "j", 2, 20),
    ("L", "F", -12, -8),
    ("S", "t", 8, 12),
    ("A", "S", 4, 10),
    ("A", "Z", 4, 10),
    ("Z", "A", 4, 10),
    ("numbersign", "one", 14, 26),
    ("F", "L", 0, 10),
    ("comma", "quotedblright", 6, 20),
    ("exclam", "quotedblright", 0, 14),
    ("iogonek", "j", 30, 34),
    ("Iogonek", "j", 14, 24),
    ("question", "bracketright", 6, 16),
    ("T", "scircumflex", 0, -20),
    ("T", "ccircumflex", -40, -34),
    ("T", "thorn", 0, 0),
    ("plus", "one", 4, 16),
    ("L", "A", 4, 10),
    ("t", "a", 10, 26),
    ("r", "b", 2, 14),
    ("parenleft", "j", 80, 84),
    ("bracketleft", "j", 84, 92),
    ("braceleft", "j", 80, 90),
    ("Aogonek", "j", 80, 70),
    ("Eogonek", "j", 30, 24),
    ("bracketright", "j", 0, 24),
    ("eng", "j", 0, 22),
    ("q", "j", 24, 34),
    ("j", "j", 0, 14),
    ("bar", "j", 20, 20),
    ("f", "V", 16, 16),
    ("one", "slash", 14, 24),
    ("slash", "plus", -14, -14),
    ("three", "slash", 14, 16),
    ("slash", "six", 14, 16),
    ("slash", "eight", 8, 10),
    ("colon", "four", 10, 12),
    ("slash", "slash", -60, -50),
    ("one", "colon", -10, -8),
    ("f", "f", -8, -6),
    ("r", "n", 6, 10),
    ("x", "one", 0, 14),
    ("e", "a", 0, 7),
]


def family(word):
    """A letter with everything built on it."""
    out = [word]
    out += [g for g, b in latin.BASE.items() if b == word and g not in OWN]
    return out


# these end or begin differently from the letter they are filed under
OWN = {
    "oslash",
    "Oslash",
    "icircumflex",
    "idieresis",
    "itilde",
    "imacron",
    "ibreve",
    "AE",
    "OE",
    "oe",
    "ae",
    "Eth",
    "dcroat",
    "Tbar",
    "tbar",
    "Lslash",
    "lslash",
    "Thorn",
    "longs",
    "dcaron",
    "tcaron",
    "lcaron",
    "Lcaron",
}
EXTRA_LEFT = {"round": "Thorn oe ae", "flat": "napostrophe"}
EXTRA_RIGHT = {"A": "AE", "RO": "OE", "ro": "oe", "a": "ae", "t": "tbar"}


def members(table, extra):
    for k, v in table.items():
        names = [n for g in v.split() for n in (family(g) if len(g) == 1 else [g])]
        yield k, names + extra.get(k, "").split()


def feature(t):
    out = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    figs = FIGURES
    for k, v in members(LEFT, EXTRA_LEFT):
        out.append(f"@L_{k} = [{' '.join(v)}];")
    for k, v in members(RIGHT, EXTRA_RIGHT):
        out.append(f"@R_{k} = [{' '.join(v)}];")
    out.append(latin.mark_feature())
    out.append("feature kern {")
    # single pairs come before classes
    more = [(a, k, r, d) for a, b, r, d in SINGLE if b == "j" for k in ("dotlessj", "jcircumflex")]
    for a, b, r, d in SINGLE + more:
        out.append(f"  pos {a} {b} {at_weight(r, d, t)};")
    rows = [e.split() for line in PAIRS.strip().splitlines() for e in line.split(";") if e.strip()]
    for a, b, r, d in sorted(rows, key=lambda e: list(LEFT).index(e[0])):
        out.append(f"  pos @L_{a} @R_{b} {at_weight(int(r), int(d), t)};")
    out.append("} kern;")
    f = " ".join
    out.append(f"@letters = [{f(g for g in GLYPHS if len(g) == 1 or g in latin.BASE)}];")
    out.append(f"@fig = [{f(figs)}]; @tab = [{f(n + '.tf' for n in figs)}];")
    out.append(f"@numr = [{f(n + '.numr' for n in figs)}]; @dnom = [{f(n + '.dnom' for n in figs)}];")
    out.append("lookup dnoms { sub @numr by @dnom; } dnoms;")
    out.append("feature frac { lookup fracs { sub @fig by @numr; sub slash by fraction; } fracs;")
    out.append("lookup under { sub [fraction @dnom] @numr' lookup dnoms; } under; } frac;")
    out.append("feature sups { sub @fig by @numr; } sups;")
    out.append("feature case {")
    out += [f"  sub {n} by {n}.case;" for n in CASED]
    out.append("} case;")
    out.append("feature tnum { sub @fig by @tab; sub zero.slash by zero.slash.tf; } tnum;")
    out.append("feature zero { sub zero by zero.slash; sub zero.tf by zero.slash.tf; } zero;")
    out.append("feature ss01 { sub I by I.serif; } ss01;")
    out.append("feature calt { sub @letters zero' by zero.slash; sub zero' @letters by zero.slash;")
    out.append("sub @letters zero.tf' by zero.slash.tf; sub zero.tf' @letters by zero.slash.tf; } calt;")
    for tag, names in (("liga", LIGA), ("dlig", TITLE)):
        out.append(f"feature {tag} {{")
        for n in sorted(names, key=lambda n: -n.count("_")):
            out.append(f"  sub {n.replace('_', ' ')} by {n};")
        out.append(f"}} {tag};")
    return "\n".join(out)
