"""Every weight of a family, and its variable fonts, from the finished fonts of one weight.

    python files.py keldom
    python files.py keldal

The first weight is taken as it is. Two further drawings, the lightest and the heaviest,
are made from it by weights.py; every other weight is a mix of these three.
"""

import copy
import io
import re
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import freetype
import numpy as np
from fontTools.cu2qu import curves_to_quadratic
from fontTools.designspaceLib import (
    AxisDescriptor,
    DesignSpaceDocument,
    InstanceDescriptor,
    SourceDescriptor,
)
from fontTools.otlLib.builder import buildStatTable
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otBase import ValueRecord
from fontTools.varLib import build as merge

from weights import Change, points, reweigh

ROOT = Path(__file__).resolve().parent.parent.parent


@dataclass
class Family:
    name: str
    present: int  # the weight that was drawn
    names: dict  # weight -> name of its style
    heights: tuple  # of capitals and small letters
    small: float  # height of the raised figures
    scale: float  # units in a thousandth of the size
    error: float  # units a quadratic curve may stray
    grid: float  # what the points of the curves are rounded to
    light: Change  # the lightest weight
    heavy: Change  # and the heaviest

    @property
    def ends(self):
        return min(self.names), max(self.names)


FAMILIES = {
    "keldom": Family(
        "Keldom",
        400,
        {300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 900: "Black"},
        (1400, 1020),
        840,
        2,
        0.5,
        1,
        Change(up=-0.22, level=-0.17, wide=0.985, air=0.7),
        Change(up=0.44, level=0.36, wide=1.08, air=0.7),
    ),
    "keldal": Family(
        "Keldal",
        600,
        {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 900: "Black"},
        (760, 552),
        433,
        1,
        0.34,
        1 / 64,
        Change(up=-0.26, level=-0.2, wide=0.985, air=0.7),
        Change(up=0.33, level=0.28, wide=1.06, air=0.7),
    ),
}
STEM = 160  # of a capital, in thousandths; the sides follow it


# ---- outlines ---------------------------------------------------------------


def read(glyphs, name):
    """Contours of one glyph as lists of segments."""
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    out, c, p, first = [], None, None, None
    for op, a in pen.value:
        a = [np.array(q, float) for q in a]
        if op == "moveTo":
            c, p, first = [], a[0], a[0]
        elif op in ("lineTo", "curveTo"):
            if np.hypot(*(a[-1] - p)) > 0 or op == "curveTo":
                c.append(np.array([p, *a]))
            p = a[-1]
        elif op == "qCurveTo":
            # quadratic pieces with implied points between their handles
            for k, q in enumerate(a[:-1]):
                r = a[-1] if k == len(a) - 2 else (q + a[k + 1]) / 2
                c.append(np.array([p, p + (q - p) * 2 / 3, r + (q - r) * 2 / 3, r]))
                p = r
        elif c:
            if np.hypot(*(p - first)) > 1e-6:
                c.append(np.array([p, first]))
            out.append(c)
    return out


def flat(c, n=8):
    return np.vstack([points(s, np.linspace(0, 1, n + 1))[:-1] for s in c])


def area(c):
    p = flat(c)
    q = np.roll(p, -1, 0)
    return float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() / 2)


def width(c):
    """Of the narrowest strip that holds the contour."""
    p = flat(c)
    return min(np.ptp(p @ (np.cos(a), np.sin(a))) for a in np.linspace(0, np.pi, 36))


RAISED = {"uni00B9", "uni00B2", "uni00B3", *(f"uni{i:04X}" for i in range(0x2070, 0x207A))}
SMALL_PRINT = {"onehalf", "onequarter", "threequarters", "percent", "perthousand", "ordfeminine", "ordmasculine", "copyright", "registered", "trademark", "uni2116", "numero", "at", "at.case", "currency", "degree", "section"}  # fmt: skip
LETTER_SIGNS = {"uni2116", "numero", "trademark"}  # with the windows of their letters
FLARED = {"dagger", "daggerdbl", "paragraph", "plus", "plusminus", "multiply", "divide", "equal", "underscore", "numbersign", "currency", "Dcroat", "dcroat", "Eth", "eth", "Lslash", "lslash", "Hbar", "hbar", "Tbar", "tbar", "uni0166", "uni0167"}  # fmt: skip
CURVED = r"([Ss](acute|caron|cedilla|circumflex)?|uni021[89]|S_T|s_t|dollar)\b"
ORNAMENTS = {"crown", "dividerleft", "dividerright", "dividermiddle", "leaf", "star"}
ORNAMENTS |= {f"uniE00{i}" for i in range(6)}


def body(contours):
    return max(range(len(contours)), key=lambda k: area(contours[k]))


def raised(name):
    return name in RAISED or name.endswith((".sups", "superior"))


def within(small, large):
    return (large.min(0) < small.min(0)).all() and (large.max(0) > small.max(0)).all()


# signs with much ink in little room change less than the letters, as signs do
CALM = dict.fromkeys(["Euro", "dollar", "section", "sterling"], 0.7)
CALM |= {"at": 0.5, "currency": 0.6, "ampersand": 0.7}
CALM |= dict.fromkeys(
    [
        "guillemotleft",
        "guillemotright",
        "guilsinglleft",
        "guilsinglright",
        "copyright",
        "registered",
    ],
    0.4,
)
CALM |= dict.fromkeys(["germandbls", "Germandbls", "uni1E9E"], 0.55)
CALM |= dict.fromkeys(["L_a", "L_A"], 0.7)
CALM |= dict.fromkeys(["S_T", "s_t", "M_E", "m_e", "F_F", "f_f", "L_o", "L_O"], 0.8)
CALM |= dict.fromkeys(["O_O", "o_o", "joinOO", "joinoo"], 0.65)
CALM |= dict.fromkeys(["M.arch", "m.arch", "W.arch", "w.arch"], 0.85)
CALM |= dict.fromkeys(["braceleft", "braceright"], 0.25)
BRACE = 0.7  # of Keldal, whose braces are plainer
CALM |= dict.fromkeys(["four.sups", "four.dnom", "uni2074"], 0.75)
CALM |= dict.fromkeys(["one", "one.tnum", "seven", "four", "four.tnum", "seven.tnum"], 0.85)
CALM |= dict.fromkeys(["Oslash", "oslash", "Hbar", "hbar", "yen", "cent"], 0.8)

# corners placed by eye, where no rule finds them: (x, y, dx, dy), None as the rule has it;
# the last part of the name is True for the heaviest drawing and False for the lightest
GAPS = {  # serifs side by side keep a little more room in the heavy weights
    "M": [(x, y, d, None) for x, d in ((326, -5), (342, 5), (588, -5), (604, 5)) for y in (0, 10)],
    "m": [(x, y, d, None) for x, d in ((241, -4), (256, 4), (444, -4), (458, 4)) for y in (0, 10)],
    "W": [(x, y, d, None) for x, d in ((326, -5), (355.5, 1), (574.5, -1), (604, 5)) for y in (750, 760)],
    "w": [(x, y, d, None) for x, d in ((241, -4), (256, 4), (444, -4), (458, 4)) for y in (542, 552)],
}  # fmt: skip
BY_HAND = {
    ("Keldom", "five", False): [(362, 739, -19, 6), (232, 616, 3, 0)],
    ("Keldom", "Q.sword", True): [(1258, 700, None, 45), (1226, 700, None, 45), (1178, 398, -58, 90)],
    ("Keldom", "H_E", False): [(1114, 1400, 26, 0), (1129, 1399, 26, 0), (1142, 1398, 20, 0), (1114, 0, 26, 0), (1129, 0, 26, 0), (1141, 2, 20, 0)],
    ("Keldom", "g", True): [(1121, 423, 30, 0), (1121, 459, 30, None), (810, 459, -24, None), (810, 423, -24, 0), (1137, 405, 30, 0), (1137, 459, 30, None), (814, 459, -24, None), (814, 405, -24, 0)],
    ("Keldom", "F_F", True): [(940, 539, -60, None), (988, 539, -48, None), (988, 833, -48, None), (940, 833, -60, None), (942, 539, -60, None), (974, 539, -50, None), (974, 833, -50, None), (942, 833, -60, None)],
    ("Keldom", "M_E", True): [(1612, 1064, -42, -120), (1614, 990, -38, -150), (1585, 1120, -48, -130), (1592, 990, -53, -95)],
    ("Keldom", "question", True): [(396, 378, None, 12), (592, 378, None, 12), (381, 378, None, 10), (607, 378, None, 10)],
    ("Keldal", "g", True): [(525, 249, 15, 0), (525, 259, 15, None), (318, 259, -10, None), (318, 196, -10, -4), (331, 196, -7, -4), (318, 178, -10, -4), (331, 178, -7, -4)],
    ("Keldal", "joinME", True): [(512, 744, -22, -4), (522, 16, -9, 4), (523, 744, -22, -4), (523, 16, -13, 4)],
    ("Keldom", "Z", True): [(1240, 1248, 45, None), (1240, 1284, 50, None), (1240, 1400, 48, 0), (4, 0, -48, 0), (4, 152, -45, None), (4, 116, -50, None)],
    ("Keldom", "z", True): [(924, 888, 32, None), (924, 920, 40, None), (924, 1020, 36, 0), (4, 0, -36, 0), (4, 132, -32, None), (4, 100, -40, None)],
    ("Keldom", "seven", True): [(1088, 1248, 60, None), (1088, 1284, 55, None), (1088, 1400, 57, 0)],
    ("Keldom", "J", True): [(359, 92, -62, None), (360, 128, -58, None)],
    ("Keldom", "j", True): [(270, 112, -44, None), (271, 80, -46, None)],
    ("Keldom", "k", True): [(410, 473, 38, 90), (410, 730, 38, 0), (469, 966, 38, None), (469, 1020, 38, 0), (386, 446, 38, 95), (386, 730, 38, 0), (442, 984, 38, None), (442, 1020, 38, 0)],
    ("Keldom", "r.sword", True): [(533, 408, 26, -23), (563, 413, 26, -23), (592, 408, 26, -23), (509, 408, 22, -18), (539, 413, 22, -18), (568, 408, 22, -18)],
    ("Keldom", "at", True): [(1058, 274, -30, 15), (1058, 236, -30, 0)],
    ("Keldal", "onehalf", False): [(538, 58, -3, -3), (654, 58, None, -3)],
    ("Keldom", "q.sword", True): [(934, 510, None, 35)],
    ("Keldal", "joinOO", True): [(x, y, None, d) for x in (570, 562) for y, d in ((119, -8), (108, -8), (641, 8), (652, 8))],
    ("Keldal", "joinLo", True): [(288, y, 9, None) for y in (341, 363)] + [(388, y, 24, None) for y in (341, 363)],
    ("Keldom", "L_o", True): [(576, 644, 12, None), (767, 644, 44, None)],
    ("Keldal", "K.tail", True): [(584, 6, 32, None)],
    ("Keldal", "k.tail", False): [(431, 4, 6, None)],
    ("Keldal", "joinoo", True): [(442, 81, None, -5), (442, 471, None, 5)],
    ("Keldom", "Oslash", True): [(482, 324, 24, 82), (1150, 1076, -24, -82), (485, 337, 18, 80), (1175, 1063, -18, -80)],
    ("Keldom", "oslash", True): [(899, 976, -16, 8), (911, 994, -15, 10), (980, 927, 24, 1), (988, 938, 16, -10), (900, 983, -20, 0), (1009, 917, 32, 1), (367, 243, 15, 66), (871, 777, -15, -66), (385, 272, 15, 73), (885, 748, -15, -73)],
    ("Keldal", "Oslash", True): [(210, 173, 5, 41), (442, 587, -5, -41), (213, 180, 4, 38), (439, 580, -4, -38)],
    ("Keldal", "oslash", True): [(347, 537, -5, 3), (164, 115, 1, 25), (351, 437, -1, -25), (167, 121, 1, 25), (348, 431, -1, -25)],
    ("Keldom", "three", True): [(841, 777, 62, 16)],
    ("Keldom", "U_R", True): [(1266, 155, None, -38), (1234, 120, None, -30)],
    ("Keldom", "u_r", True): [(946, 99, None, -25), (922, 71, None, -20)],
    ("Keldom", "Euro", True): [(x, y, -40, None) for x, ys in ((90, (883, 727, 673, 517, 929, 751, 649, 471)), (100, (805, 595, 840, 560))) for y in ys],
    ("Keldom", "S_T", True): [(1216, 367, 12, None), (1204, 367, 12, None)] + [(x, y, -46, None) for x, y in ((1301, 0), (1301, 60), (1293, 0), (1293, 40))],
    ("Keldom", "s_t", True): [(926, 267, 8, None)],
    ("Keldom", "section", True): [(901, 371, 22, 0), (903, 368, 22, 0), (954, 490, 22, None), (143, 959, -22, 0), (141, 962, -22, 0), (90, 840, -22, None), (695, 288, -20, -28)],
    ("Keldal", "s", False): [(145, 443, -14, -9), (437, 165, -17, -9), (38, 409, 16, 9), (327, 114, 14, 9)],
    ("Keldal", "S", False): [(163, 625, -16, -8), (572, 223, -21, -8), (40, 567, 19, 8), (437, 156, 17, 8)],
    ("Keldal", "Eng", False): [(x, -9, 2, None) for x in (480, 491, 507, 529)],
    ("Keldom", "Dcroat", True): [(512, y, 104, None) for y in (642, 758)],
    ("Keldom", "Eth", True): [(512, y, 104, None) for y in (642, 758)],
    ("Keldom", "Hbar", True): [(x, y, None, d) for x in (72, 1668) for y, d in ((1165, 8), (1057, -11), (949, -30))] + [(174, 1138, None, 14), (1566, 1138, None, 14)] + [(x, y, None, d) for x in (58,) for y, d in ((1140, 6), (1057, -8), (974, -22))] + [(160, 1116, None, 8)],
    ("Keldom", "hbar", True): [(80, 864, None, 6), (90, 770, None, -8), (162, 842, None, 10), (62, 841, None, 6), (72, 770, None, -8), (145, 821, None, 8)],
    ("Keldom", "quotesingle", True): [(80, 1295, -22, None), (248, 1295, 22, None)],
    ("Keldom", "paragraph", True): [(1210, 1284, 24, None), (1210, 1248, 28, None), (1210, 1400, 26, 0)],
    ("Keldom", "R.sword", True): [(655, 560, 35, None), (696, 567, 35, -27), (736, 560, 35, -27)],
    ("Keldom", "b", True): [(870, 558, 60, 8)],
    ("Keldom", "K", True): [(486, 623, 46, 110), (559, 1340, 46, None), (488, 597, 46, 110), (488, 990, 46, 0), (558, 1360, 46, None), (558, 1400, 46, 0)],
    ("Keldom", "m_e", True): [(1211, 739, None, -75), (1211, 730, None, -75)],
    ("Keldom", "ampersand", True): [(1274, 316, 2, 57), (100, 113, -48, -20), (268, 15, -30, -9), (1251, 333, 6, 60)],
    ("Keldom", "sterling", True): [(705, 1128, 46, None), (697, 1142, 46, None), (736, 1255, 24, -14), (1055, 1016, -5, None), (1037, 1013, -5, None), (125, 128, -16, None), (413, 558, -47, None)] + [(x, y, 47, None) for x, y in ((698, 558), (698, 540), (697, 674), (696, 692), (694, 415), (695, 439), (692, 971), (694, 887), (694, 896), (694, 940))] + [(414, 540, -44, None)],
    ("Keldom", "braceleft", True): [(132, y, -5, 0) for y in (697, 685, 615, 603)] + [(80, 650, -5, 0)],
    ("Keldom", "braceright", True): [(546, y, 5, 0) for y in (697, 685, 615, 603)] + [(598, 650, 5, 0)],
    ("Keldom", "a", True): [(270, 205, 54, None), (295, 189, 53, None)],
    ("Keldal", "k.tail", True): [(431, 4, 26, None), (187, 166, None, -8), (234, 199, -3, -6), (236, 202, -3, -6)],
    ("Keldal", "two", False): [(128, 123, 5, -4), (35, 56, 0, -16), (373, 123, None, -4)],
    ("Keldal", "R", True): [(592, 0, -24, 0), (431, 346, 8, 0), (668, 0, 8, 0), (668, 14, 8, 4)],
    ("Keldal", "four", True): [(111, 248, 6, None)],
    ("Keldal", "ampersand", True): [(592, 180, 14, 13), (545, 234, -8, 29), (567, 304, -6, 5), (572, 338, -9, 0), (521, 260, 11, 11), (443, 145, -15, -13.5)],
    ("Keldal", "sterling", True): [(267, 406, 19, 3), (273, 367, 18, None), (140, 305, -17.5, None), (159, 181, -14, 0)],
    ("Keldal", "sterling", False): [(273, 367, -13.5, None), (140, 305, 13, None)],
    ("Keldal", "F", True): [(360, 678, 0, -11.5), (388, 678, 0, -11.5), (411, 679, 0, -12.5)],
    ("Keldal", "F", False): [(360, 678, 0, 8.2), (388, 678, 0, 8.2), (411, 679, 0, 7.2)],
    ("Keldal", "five", True): [(299, 500, 0, 6), (125, 468, 15, 11)],
    ("Keldal", "eight", True): [(151, 517, 0, -10), (232, 669, -11, 0), (213, 594, 0, 10)],
    ("Keldal", "uni2078", True): [(163, 517, 0, -10), (244, 669, -11, 0), (225, 594, 0, 10)],
    ("Keldal", "h", True): [(x, y, None, v) for x in (187, 360) for y, v in ((237, -11), (326, 11))],
    ("Keldal", "H", True): [(x, y, v, None) for x, v in ((326, 9), (390, -9)) for y in (0, 10, 750, 760)],
    ("Keldal", "at", True): [(599, 209, 12, 0)],
    ("Keldal", "M.arch", True): GAPS["M"],
    ("Keldal", "m.arch", True): GAPS["m"],
    ("Keldal", "W.arch", True): GAPS["W"],
    ("Keldal", "w.arch", True): GAPS["w"],
    ("Keldal", "G", True): [(674, 347, 20, 3), (674, 357, 20, 13), (388, 357, -14, 13), (388, 253, -14, 0), (401, 253, -8, 0), (388, 281, -14, -6), (401, 281, -10, -6)],
    ("Keldom", "G", True): [(1503, 570, 36, 0), (1503, 630, 36, None), (1101, 630, -30, None), (1101, 570, -30, 0), (1492, 590, 34, 0), (1492, 630, 34, None), (1084, 630, -28, None), (1084, 590, -28, 0)],
}  # fmt: skip


# how far a figure of equal width stands to the right of the plain one
SHIFT = {
    "Keldom": {"two": 52, "four": 10, "five": 52, "seven": 74, "eight": 12},
    "Keldal": {"two": 12, "four": 0, "five": 13, "seven": 13, "eight": 4},
}


# Points of the heaviest weight that are drawn anew: where a point was, where it goes
REDRAWN = {
    ("Keldom", "sterling"): {
        (697, 674): (834, 689), (694, 745): (834, 755), (694, 815): (834, 820), (694, 887): (834, 887),
        (694, 890): (834, 890), (694, 893): (834, 893), (694, 896): (834, 896), (694, 921): (834, 922),
        (693, 946): (834, 947), (692, 971): (834, 973), (690, 1028): (834, 1027), (688, 1086): (834, 1083),
        (697, 1142): (839, 1137), (702, 1181): (842.5, 1173), (714, 1222): (847, 1212), (736, 1255): (859, 1241),
        (733, 674): (834, 689), (698, 558): (834, 543), (733, 558): (834, 543), (698, 518): (834, 507),
        (696, 479): (834, 472), (695, 439): (834, 436), (694, 431): (834, 429), (694, 423): (834, 421),
        (694, 415): (834, 414), (1178, 1034): (1323, 1038), (1141, 1155): (1282, 1162), (1119, 1212): (1263, 1221),
    },
    ("Keldom", "germandbls"): {
        (386, 36): (456, 43), (386, 0): (456, 0), (332, 8): (402, 7), (367, 74): (440, 80), (354, 145): (430, 149),
        (354, 290): (430, 290), (354, 612): (430, 612), (354, 802): (430, 801), (403, 245): (498, 245),
        (410, -2): (508, -2), (451, 35): (553, 31), (514, -4): (614, -3), (439, 245): (538, 245), (455, 138): (554, 145),
        (414, 54): (486, 65), (414, 0): (486, 0), (358, 8): (430, 7), (394, 92): (468, 101), (380, 145): (458, 152),
        (380, 290): (458, 290), (380, 612): (458, 612), (380, 784): (458, 783), (429, 245): (526, 245),
        (436, -2): (536, -2), (477, 35): (579, 31), (535, -4): (634, -4), (479, 245): (580, 245), (481, 158): (582, 167),
    },
    ("Keldom", "Germandbls"): {
        (496, 0): (586, 0), (496, 40): (586, 48), (425, 11): (510, 11), (473, 93): (563, 100), (456, 205): (553, 209),
        (456, 410): (553, 410), (456, 840): (553, 840), (456, 1111): (553, 1110),
        (496, 60): (584, 72), (426, 11): (510, 11), (471, 113): (558, 123), (454, 205): (549, 212),
        (454, 410): (549, 410), (454, 840): (549, 840), (454, 1091): (549, 1090),
        (523, 336): (603, 336), (533, 1): (640, 1), (589, 51): (699, 46), (521, 336): (605, 336), (531, 1): (642, 1),
        (587, 51): (699, 46),
    },
    ("Keldom", "Lslash"): {(577, 833): (701, 878), (528, 808): (701, 878)},
    ("Keldom", "lslash"): {(425, 604): (559, 653), (414, 599): (559, 653)},
    ("Keldom", "yen"): {
        (525, 346): (550, 361), (526, 366): (550, 376), (832, 346): (994, 361), (831, 366): (994, 376),
        (524, 362): (548, 374), (524, 378): (548, 386), (829, 362): (991, 374), (829, 378): (991, 386),
    },
    ("Keldom", "oslash"): {
        (812, 857): (874, 850), (760, 910): (826, 899), (328, 314): (432, 361), (306, 405): (420, 437),
        (426, 163): (542, 170), (478, 110): (590, 121), (910, 706): (984, 659), (932, 615): (996, 583),
    },
}  # fmt: skip


def redrawn(family, name, contours, done):
    """Put the points of a letter that no rule draws well where the eye wants them."""
    spots = REDRAWN.get((family, name.replace(".plain", "")), {})
    if not spots:
        return done
    return [
        [
            np.array([spots.get((round(p[0]), round(p[1])), q) for p, q in zip(s, t)], float)
            for s, t in zip(c, d)
        ]
        for c, d in zip(contours, done)
    ]


def by_hand(family, name, heavy):
    """A letter with a jewel, a crown or no windows follows the plain one."""
    name = name.replace(".plain", "")
    base = name.split(".")[0]
    rows = BY_HAND.get((family, name, heavy)) or BY_HAND.get((family, base, heavy), ())
    dx = SHIFT[family].get(base, 0) if name.endswith((".tnum", ".tab")) else 0
    return [(x + dx, *rest) for x, *rest in rows]


COMMA = re.compile(r"(comma|semicolon|quote(left|right|dblleft|dblright|singlbase|dblbase))(\.|$)")
WORDS = {"joinTHE", "joinOF", "joinAND", "joinOF_THE", "joinFROM"}
ROUND = {"at", "copyright", "registered", "currency", "degree"}


def dot(c, scale):
    """A period, or the dot of a letter: small and about as wide as high."""
    w, h = np.ptp(flat(c), axis=0)
    return max(w, h) < 200 * scale and 0.75 < w / h < 1.34 and area(c) > 0.55 * w * h


def wave(c, scale):
    """The wave of a tilde, low and wide, or a mark above a letter."""
    w, h = np.ptp(flat(c), axis=0)
    return h < 260 * scale and (w > 1.6 * h or flat(c)[:, 1].min() > 540 * scale)


def broader(c, change, share=0.8):
    """A slash gets broader along its whole length, with its flares, and keeps its height."""
    p = flat(c)
    y = p[:, 1]
    lo, hi = y.min(), y.max()
    ends = [p[y < lo + 0.1 * (hi - lo)].mean(0), p[y > hi - 0.1 * (hi - lo)].mean(0)]
    lean = (ends[1][0] - ends[0][0]) / (ends[1][1] - ends[0][1])
    out = []
    for s in c:
        x = ends[0][0] + (s[:, 1] - ends[0][1]) * lean
        out.append(
            np.stack([(x + (s[:, 0] - x) * (1 + share * change.up)) * change.wide, s[:, 1]], 1)
        )
    return out


def spread(contours, gap):
    """The letters of a catchword move apart, each with its stones and openings."""
    boxes = [(p.min(0), p.max(0)) for p in map(flat, contours)]
    tall = max(hi[1] - lo[1] for lo, hi in boxes)
    letters = [k for k, (lo, hi) in enumerate(boxes) if hi[1] - lo[1] > 0.8 * tall]
    letters = [k for k in letters if area(contours[k]) > 0]
    letters.sort(key=lambda k: boxes[k][0][0])
    if len({round(boxes[k][0][1] / tall * 5) for k in letters}) > 1:
        return contours  # set in two lines
    out = []
    for c, (lo, hi) in zip(contours, boxes):
        mid = (lo + hi) / 2
        mine = [
            i
            for i, k in enumerate(letters)
            if (boxes[k][0] <= mid).all() and (mid <= boxes[k][1]).all()
        ]
        dx = (mine[0] - (len(letters) - 1) / 2) * gap if mine else 0
        out.append([s + (dx, 0) for s in c])
    return out


def drops(cs, waves, change, family):
    """The two strokes of a double accent grow from their middles and move apart."""
    k = 1 + 0.4 * change.up
    boxes = {i: (flat(cs[i]).min(0), flat(cs[i]).max(0)) for i in waves}
    middle = np.mean([(lo[0] + hi[0]) / 2 for lo, hi in boxes.values()])
    out = {}
    for i, (lo, hi) in boxes.items():
        mid = np.array([(lo[0] + hi[0]) / 2, lo[1]])
        away = np.sign(mid[0] - middle) * (hi[0] - lo[0]) * (k - 1) / 2
        out[i] = [(s - mid) * k + (mid[0] * change.wide + away, lo[1]) for s in cs[i]]
    return out


def facing(contours, done, wide):
    """The left of a sign follows its right."""
    old = np.vstack([np.vstack(c) for c in contours])
    new = np.vstack([np.vstack(c) for c in done])
    middle = (old[:, 0].min() + old[:, 0].max()) / 2
    turn = np.array([-1, 1])

    def partner(p, q):
        k = np.hypot(*(old - (p * turn + (2 * middle, 0))).T).argmin()
        return new[k] * turn + (2 * middle * wide, 0) if p[0] < middle - 1 else q

    return [
        [np.array([partner(p, q) for p, q in zip(s, t)]) for s, t in zip(c, d)]
        for c, d in zip(contours, done)
    ]


def apart(name, contours, family, change):
    """The two halves of a double quote keep their gap."""
    if not name.startswith("quotedbl") or len(contours) != 2:
        return contours
    left = min((0, 1), key=lambda k: flat(contours[k])[:, 0].min())
    dx = max(change.up, 0) * 45 * family.scale
    return [[s + (-dx if k == left else dx, 0) for s in c] for k, c in enumerate(contours)]


def swollen(c, change, scale, share=0.55):
    """A dot grows evenly from its middle, or from the line it stands on."""
    p = flat(c)
    lo, hi = p.min(0), p.max(0)
    k = 1 + share * change.up
    foot = lo[1] if abs(lo[1]) < 30 * scale else (lo[1] + hi[1]) / 2
    mid = np.array([(lo[0] + hi[0]) / 2, foot])
    return [(s - mid) * k + (mid[0] * change.wide, foot) for s in c]


def inside(p, outline):
    a, b = outline, np.roll(outline, -1, 0)
    k = (a[:, 1] > p[1]) != (b[:, 1] > p[1])
    a, b = a[k], b[k]
    x = a[:, 0] + (p[1] - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
    return (x > p[0]).sum() % 2 == 1


def inlay(name, contours, scale):
    """What each contour is: "" for the letter, "in" for a stone or window, "own" for an ornament."""
    if name in ("uni00B3", "uni00B9") and len(contours) > 1:
        return ["" if area(c) == max(map(area, contours)) else "in" for c in contours]
    if name in ("onequarter", "onehalf", "threequarters"):
        # the bent window of the 2 and the opening of the 4 follow the edges
        return [
            "in"
            if area(c) < 0 and sum(len(s) == 2 for s in c) < 3 and width(c) < 27 * scale
            else ""
            for c in contours
        ]
    if (
        raised(name)
        or name in SMALL_PRINT - LETTER_SIGNS
        or name.endswith((".plain", ".plain.tnum", ".dnom"))
    ):
        return [""] * len(contours)
    out, flats = [], [flat(c) for c in contours]
    for c in contours:
        a, w = area(c), width(c)
        thin = w < 70 * scale if a < 0 else w < 56 * scale and a < 9000 * scale**2
        opening = a < 0 and max(map(len, c)) == 2 and sum(len(s) == 2 for s in c) == 3
        out.append("in" if thin and not opening else "")
    # the ring of a cut stone is wider than a plain window
    for k, c in enumerate(contours):
        if (
            not out[k]
            and area(c) < 0
            and width(c) < 115 * scale
            and any(
                area(d) > 0 and width(d) < 56 * scale and within(q, flats[k])
                for d, q in zip(contours, flats)
            )
        ):
            out[k] = "in"
    # a dot over a letter is not an inlay: it lies in no hole
    holes = [p for c, p, i in zip(contours, flats, out) if i and area(c) < 0]
    for k, c in enumerate(contours):
        if out[k] and area(c) > 0 and not any(within(flats[k], h) for h in holes):
            out[k] = ""
    kind = name.rsplit(".", 1)[-1]
    body = max(range(len(contours)), key=lambda k: area(contours[k]))
    for k, c in enumerate(contours):
        if kind not in ("rose", "jewel", "crown", "sword") or area(c) < 0 or k == body or out[k]:
            continue
        lo, hi = flats[k].min(0), flats[k].max(0)
        beam = kind == "sword" and lo[1] < -30 * scale
        top = kind == "crown" and lo[1] > max(flats[body][:, 1]) - 30 * scale
        middle = kind in ("rose", "jewel") and hi[0] - lo[0] < 300 * scale
        if beam or top or middle:
            for j, p in enumerate(flats):
                if j == k or within(p, flats[k]) and (not beam or inside(p.mean(0), flats[k])):
                    out[j] = "blade" if beam else "top" if top else "own"
    return out


def mirrored(old, new, kinds):
    """The stones on the right of a ring follow their partners on the left."""
    body = max(new, key=lambda k: area(old[k]))
    top = max(range(len(old[body])), key=lambda k: old[body][k][0][1])
    a, b = old[body][top][0][0], new[body][top][0][0]
    stones = [k for k in new if kinds[k] == "in"]
    boxes = {k: np.concatenate([flat(old[k]).min(0), flat(old[k]).max(0)]) for k in stones}
    out = dict(new)
    for k in stones:
        x0, y0, x1, y1 = boxes[k]
        if x0 < a:
            continue
        flip = np.array([2 * a - x1, y0, 2 * a - x0, y1])
        near = min(stones, key=lambda j: np.abs(boxes[j] - flip).max())
        if np.abs(boxes[near] - flip).max() > 12:
            continue
        # the change of the partner as one affine step, seen in the mirror
        p, q = np.vstack(old[near]), np.vstack(new[near])
        step = np.linalg.lstsq(np.c_[p, np.ones(len(p))], q, rcond=None)[0]
        side = np.array([-1, 1])
        out[k] = [
            (np.c_[s * side + (2 * a, 0), np.ones(len(s))] @ step) * side + (2 * b, 0)
            for s in old[k]
        ]
    return out


def unbarred(source, name):
    """The outline of a barred zero without its bar."""
    if ".slash" not in name:
        return None
    plain = name.replace(".slash", "")
    return source[plain if plain in source else plain.replace(".tnum", ".tab")][0]


def drawn(job):
    """One glyph in one weight: contours and advance."""
    family, name, contours, advance, change, ring = job
    if not contours:
        return [], advance * change.wide
    if name in ORNAMENTS:
        return contours, advance
    heights, dy = family.heights, 0
    calm = CALM.get(name.replace(".plain", "").replace(".case", ""), 1)
    if name.endswith(".word") or name in WORDS:
        calm = 0.7
        tall = [p for p in map(flat, contours) if np.ptp(p[:, 1]) > 200 * family.scale]
        dy = float(np.median([p[:, 1].min() for p in tall]))
        heights = (float(np.median([p[:, 1].max() for p in tall])) - dy,)
    if family.name == "Keldal" and name.startswith("brace"):
        calm = BRACE
    change = replace(change, up=change.up * calm, level=change.level * calm)
    if change.up > 0 and family.name == "Keldom" and re.match(CURVED, name):
        change = replace(change, stones=0.4)  # the row of jewels is tight on this bend
    elif name == "Euro" and family.name == "Keldal":
        change = replace(change, stones=0.3)
    elif change.up < 0 and family.name == "Keldal":
        change = replace(change, stones=1.4)  # or the walls beside them get too thin
    if family.name == "Keldom" and re.match(
        r"four(superior|\.sups|\.numr|\.dnom)|(one|three)quarters?$", name
    ):
        change = replace(change, level=change.level * 0.3)  # the foot stays clear of the bar
    if name in ("copyright", "registered", "degree", "currency"):
        change = replace(change, wide=1)  # a circle stays a circle
    if change.up < 0 and family.name == "Keldal" and re.match(r"(uni1E9E|[Gg]ermandbls)", name):
        change = replace(change, up=change.up / calm, level=change.level / calm)
    if change.up < 0 and family.name == "Keldal" and name == "k.tail":
        change = replace(change, stones=2)
    if family.name == "Keldom" and name == "section":
        change = replace(change, up=change.up * 0.75, level=change.level * 0.75)
    if family.name == "Keldom" and name.split(".")[0] in FLARED:
        change = replace(change, flares=True)
    if raised(name):
        dy = family.heights[0] - family.small
    if raised(name) or name.endswith(".dnom"):
        heights = (family.small,)
    side = change.up * STEM * family.scale / 2 * change.air if advance else 0
    if name.endswith((".tnum", ".tab")):
        # these are never kerned, and 44 must not touch
        side = max(side, 0) + 40 * abs(change.up) * family.scale
    cs = [[s - (0, dy) for s in c] for c in contours]
    if name == "asterisk":
        cs = [swollen(c, change, family.scale, 0.5) for c in contours]
        return [[s + (side, 0) for s in c] for c in cs], advance * change.wide + 2 * side
    if name.split(".")[0] in ("slash", "fraction", "backslash"):
        cs = [broader(c, change) for c in contours]
        return [[s + (side, 0) for s in c] for c in cs], advance * change.wide + 2 * side
    if family.name == "Keldom" and re.match(
        r"(hyphen|endash|emdash|uni00AD|uni2010|uni2011)\b", name
    ):
        out = []
        for c in contours:
            y = flat(c)[:, 1]
            mid = (y.min() + y.max()) / 2
            k = np.array([change.wide, 1 + 0.75 * change.up])
            out.append([(s - (0, mid)) * k + (side, mid) for s in c])
        return out, advance * change.wide + 2 * side
    if COMMA.match(name):
        cs = apart(name, [swollen(c, change, family.scale, 0.75) for c in contours], family, change)
        return [[s + (side, 0) for s in c] for c in cs], advance * change.wide + 2 * side
    if name in ROUND:
        heights = ()
    kinds = inlay(name, cs, family.scale)
    split = name in ("percent", "onequarter", "onehalf", "threequarters", "perthousand")
    if re.search("tilde|hungarumlaut", name.lower()):
        # these are too thin and close to change as much as a letter
        share = 1.1 if family.name == "Keldal" else 0.45
        waves = [k for k, c in enumerate(cs) if wave(c, family.scale)]
        if "hungarumlaut" in name.lower() and len(cs) == 2:
            waves = [0, 1]  # the accent alone
        less = replace(change, up=change.up * share, level=change.level * share)
        if "tilde" in name.lower():
            wavy = {k: reweigh([cs[k]], [""], less, (), family.scale)[0] for k in waves}
        else:
            wavy = drops(cs, waves, change, family)
    else:
        wavy = {}
    if split:
        tall = max(range(len(cs)), key=lambda k: np.ptp(flat(cs[k])[:, 1]))
        wavy = {tall: broader(cs[tall], change, 0.55)}
    dots = [not k and dot(c, family.scale) for c, k in zip(cs, kinds)]
    rest = [i for i, d in enumerate(dots) if not d and i not in wavy]
    if re.search("cedilla|ogonek|uni016[23]", name):
        quiet = (-2 * family.scale, 0.5 if family.name == "Keldal" else 0)
    elif family.name == "Keldom" and re.match(r"[Qq]\b", name) and not name.endswith(".sword"):
        quiet = (-30 * family.scale, 0.4)
    else:
        quiet = (-1e9, 0)
    rows = by_hand(family.name, name, change.up > 0)
    if family.name == "Keldal" and name[0] in "Ss" and change.up < 0 and any(kinds):
        rows = ()  # the walls beside the windows are thin already
    done = reweigh(
        [cs[i] for i in rest],
        [kinds[i] for i in rest],
        change,
        heights,
        family.scale,
        quiet,
        ring and [c for c, k in zip(ring, inlay(name, ring, family.scale)) if not k],
        rows,
    )
    done = dict(zip(rest, done)) | wavy
    if family.name == "Keldom" and re.match(r"[Qq]\.sword", name):
        done = mirrored(cs, done, kinds)  # the sword cuts the ring beside the stones
    if change.stones < 1 and name in ("S_T", "s_t"):
        # the T is as wide as any other T
        full = reweigh(cs, kinds, replace(change, stones=1), heights, family.scale)
        far = 0.55 * flat(cs[0])[:, 0].max()
        done |= {i: full[i] for i in rest if kinds[i] and flat(cs[i])[:, 0].min() > far}
    share = 0.35 if name.startswith("question") else 0.55
    cs = [
        done[i] if i in done else swollen(c, change, family.scale, share) for i, c in enumerate(cs)
    ]
    if name.endswith(".word") and change.up > 0:
        cs = spread(cs, 120 * change.up * family.scale / 2)
    cs = apart(name, cs, family, change)
    if family.name == "Keldom" and name in ("dagger", "daggerdbl"):
        cs = facing(contours, cs, change.wide)
    if family.name == "Keldal" and name in ("Aring", "aring"):
        # the ring keeps its hole and stays clear of the letter
        top = max(flat(c)[:, 1].min() for c in contours) - 60
        up = np.array([0, 14 * max(change.up, 0)])
        for k, c in enumerate(contours):
            if flat(c)[:, 1].min() > top:
                mid = (flat(cs[k]).min(0) + flat(cs[k]).max(0)) / 2
                grow = 1 if area(c) > 0 else 1.15 if change.up > 0 else 0.93
                cs[k] = [(q - mid) * grow + mid + up for q in cs[k]]
    if family.name == "Keldal" and name in ("k.tail", "R.tail") and change.up < 0:
        # the slit leaves a full strip on its right
        low = [flat(c)[:, 1].min() < -20 and area(c) < 0 for c in contours]
        cs = [[s - (7, 8) for s in c] if k else c for c, k in zip(cs, low)]
    if family.name == "Keldom" and re.match(CURVED, name) and len(cs) > 5 and change.up > 0:
        # the last drop stays clear of the leaf above it
        holes = [k for k, c in enumerate(contours) if area(c) < 0 and kinds[k]]
        far = flat(contours[body(contours)])[:, 0].min() + 1100
        last = min(
            (k for k in holes if flat(contours[k])[:, 0].min() < far),
            key=lambda k: flat(contours[k])[:, 1].min(),
        )
        cs[last] = [s + np.array([8, -16]) * change.up for s in cs[last]]
    if change.up > 0 and (family.name, name) in (("Keldal", "uni2116"), ("Keldom", "onehalf")):
        # the raised o keeps clear of the N, the 2 of the stroke
        boxes = [(flat(c).min(0), flat(c).max(0)) for c in contours]
        across = max(hi[0] for _, hi in boxes)
        dx = np.array([(50 if name == "uni2116" else 14) * change.up * family.scale, 0])
        advance += dx[0]
        cs = [[s + dx for s in c] if lo[0] > 0.52 * across else c for c, (lo, _) in zip(cs, boxes)]
    if name in ("R.sword", "r.sword") and change.up > 0:
        # the sword keeps clear of the foot
        dx = 40 * change.up * family.scale
        cs = [[s + (dx, 0) for s in c] if k == "blade" else c for c, k in zip(cs, kinds)]
    if name in ("L_a", "L_A") and change.up > 0:
        # the small A keeps clear of the stem and the foot of the L
        x = max(contours, key=area)[0][0][0] + 200 * family.scale
        off = 75 * change.up * family.scale
        cs = [
            [s + (off, 0.4 * off) for s in c] if flat(o)[:, 0].min() > x else c
            for c, o in zip(cs, contours)
        ]
    if raised(name) or name.endswith(".dnom"):
        side = side * 0.6 + max(change.up, 0) * 10 * family.scale
    cs = [[s + (side, dy) for s in c] for c in cs]
    if change.up > 0:
        cs = redrawn(family.name, name, contours, cs)
    return cs, advance * change.wide + 2 * side


def rounded(contours, grid):
    return [[np.round(s / grid) * grid for s in c] for c in contours]


# ---- one weight -------------------------------------------------------------


class Master:
    """Outlines, widths and spacing of one weight."""

    def __init__(self, family, glyphs, change=None):
        self.family, self.change = family, change
        self.contours = {n: rounded(c, family.grid) for n, (c, _) in glyphs.items()}
        self.advance = {n: round(a) for n, (_, a) in glyphs.items()}

    def x(self, x, name=None):
        """Where a mark or a caret goes."""
        if not self.change:
            return x
        side = self.change.up * STEM * self.family.scale / 2 * self.change.air
        return round(x * self.change.wide + (side if self.advance.get(name, 1) else 0))


def mix(a, b, t):
    """A master between two others."""
    out = copy.copy(a)
    grid = a.family.grid
    out.contours = {
        n: rounded([[p + (q - p) * t for p, q in zip(c, d)] for c, d in zip(a.contours[n], b.contours[n])], grid)
        for n in a.contours
    }  # fmt: skip
    out.advance = {n: round(a.advance[n] + (b.advance[n] - a.advance[n]) * t) for n in a.advance}
    out.values = [round(p + (q - p) * t) for p, q in zip(a.values, b.values)]
    return out


def cff(font, master):
    top = font["CFF "].cff.topDictIndex[0]
    sets = top.CharStrings
    private = top.Private
    default, nominal = private.defaultWidthX, private.nominalWidthX
    for n, cs in master.contours.items():
        w = master.advance[n]
        pen = T2CharStringPen(None if w == default else w - nominal, None, roundTolerance=0)
        for c in cs:
            pen.moveTo(tuple(c[0][0]))
            for s in c[:-1] if len(c[-1]) == 2 else c:
                (pen.lineTo if len(s) == 2 else pen.curveTo)(*map(tuple, s[1:]))
            pen.closePath()
        sets[n] = pen.getCharString(private, sets.globalSubrs)
    xs = [p for cs in master.contours.values() for c in cs for s in c for p in s]
    lo, hi = np.min(xs, 0), np.max(xs, 0)
    top.FontBBox = [int(np.floor(v)) for v in lo] + [int(np.ceil(v)) for v in hi]


def quadratics(per, error):
    """The same quadratic curves for a list of masters: name -> one list of contours each."""
    out = [{} for _ in per]
    for n in per[0].contours:
        rows = [[] for _ in per]
        for group in zip(*(m.contours[n] for m in per)):
            group = [[s[::-1] for s in c[::-1]] for c in group]
            # start after the longest piece, so that closing drops the same point everywhere
            size = [min(np.hypot(*(c[i][-1] - c[i][0])) for c in group) for i in range(len(group[0]))]  # fmt: skip
            k = int(np.argmax(size)) + 1
            group = [c[k:] + c[:k] for c in group]
            parts = [[c[0][0]] for c in group]
            for segs in zip(*group):
                if len(segs[0]) == 2:
                    new = [[s[1]] for s in segs]
                else:
                    new = curves_to_quadratic(
                        [[tuple(p) for p in s] for s in segs], [error] * len(segs), True
                    )
                    new = [[np.array(p) for p in s[1:]] for s in new]
                for part, s in zip(parts, new):
                    part.append(s)
            for row, part in zip(rows, parts):
                row.append(part)
        for o, row in zip(out, rows):
            o[n] = row
    return out


def truetype(font, master, curves):
    glyf = font["glyf"]
    whole = lambda p: tuple(int(np.floor(v + 0.5)) for v in p)
    for n, cs in curves.items():
        pen = TTGlyphPen(None)
        for c in cs:
            pen.moveTo(whole(c[0]))
            for i, pts in enumerate(c[1:], 1):
                if len(pts) > 1:
                    pen.qCurveTo(*map(whole, pts))
                elif i < len(c) - 1:
                    pen.lineTo(whole(pts[0]))
            pen.closePath()
        glyf[n] = pen.glyph(dropImpliedOnCurves=False)


# ---- spacing ----------------------------------------------------------------


def subtables(font, kind):
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for sub in lookup.SubTable:
            sub = getattr(sub, "ExtSubTable", sub)
            if sub.LookupType == kind:
                yield sub


def cells(font):
    """Every number of the kerning, in one fixed order: (record holding it, table, key)."""
    for sub in subtables(font, 2):
        if sub.Format == 1:
            for i, row in enumerate(sub.PairSet):
                for r in row.PairValueRecord:
                    yield r, sub, (i, r.SecondGlyph)
        else:
            for i, row in enumerate(sub.Class1Record):
                for j, r in enumerate(row.Class2Record):
                    yield r, sub, (i, j)


def kerning(font):
    return [(r.Value1.XAdvance if r.Value1 and hasattr(r.Value1, "XAdvance") else 0) for r, *_ in cells(font)]  # fmt: skip


def owners(font, glyphs):
    """glyph pair -> number of the cell that spaces it, as a matrix; -1 where there is none."""
    place = {n: i for i, n in enumerate(glyphs)}
    out = np.full((len(glyphs), len(glyphs)), -1, np.int32)
    done = np.zeros_like(out, bool)
    number = {}
    for k, (_, sub, key) in enumerate(cells(font)):
        number[id(sub), key] = k
    for sub in subtables(font, 2):
        for i, a in enumerate(sub.Coverage.glyphs):
            if a not in place:
                continue
            row = place[a]
            if sub.Format == 1:
                for r in sub.PairSet[i].PairValueRecord:
                    if (j := place.get(r.SecondGlyph)) is not None and not done[row, j]:
                        out[row, j] = number[id(sub), (i, r.SecondGlyph)]
                        done[row, j] = True
                continue
            one = sub.ClassDef1.classDefs.get(a, 0)
            for b, j in place.items():
                if not done[row, j] and (two := sub.ClassDef2.classDefs.get(b, 0)):
                    out[row, j] = number[id(sub), (one, two)]
            done[row] = True
    return out


def clearance(font, glyphs, scale):
    """Smallest distance between every two neighbors, before kerning, in units."""
    buf = io.BytesIO()
    font.save(buf)
    face = freetype.Face(io.BytesIO(buf.getvalue()))
    size = 320
    face.set_pixel_sizes(0, size)
    unit = 1000 * scale / size
    rows, base = round(size * 1.5), round(size * 1.12)
    left = np.full((rows, len(glyphs)), 4000, np.int16)
    right = left.copy()
    for i, n in enumerate(glyphs):
        face.load_glyph(font.getGlyphID(n), freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        b = face.glyph.bitmap
        if not b.rows:
            continue
        px = np.array(b.buffer, np.uint8).reshape(b.rows, b.pitch)[:, : b.width] > 60
        ink = np.flatnonzero(px.any(1))
        y = ink + base - face.glyph.bitmap_top
        left[y, i] = px[ink].argmax(1) + face.glyph.bitmap_left
        right[y, i] = (
            round(font["hmtx"][n][0] / unit)
            - face.glyph.bitmap_left
            - b.width
            + px[ink, ::-1].argmax(1)
        )
    near = np.minimum.reduce([np.roll(left, d, 0) + d * d // 2 for d in range(-6, 7)])
    out = np.full((len(glyphs), len(glyphs)), 4000, np.int16)
    for a, b in zip(right, near):
        np.minimum(out, a[:, None] + b, out=out)
    return out * unit


def spaced(font, before, owner, glyphs, values, scale):
    """Kerning of a new weight: the same, with room added where letters would now touch."""
    now = clearance(font, glyphs, scale)
    known = owner >= 0
    kern = np.where(known, np.array([*values, 0])[owner], 0)
    want = np.minimum(before + kern, 34 * scale)
    short = np.where(before + kern > 0, want - now - kern, 0)
    out = np.array(values)
    np.maximum.at(out, owner[known], (kern + np.ceil(short))[known].astype(int))
    loose = short[~known]
    return [int(v) for v in out], int((loose > 12 * scale).sum())


def fit(font, master, values):
    """Put widths, spacing, accents and carets of one weight into a font."""
    for n, a in master.advance.items():
        xs = [p[0] for c in master.contours[n] for p in flat(c)]
        font["hmtx"][n] = a, round(min(xs)) if xs else 0
    for (r, *_), v in zip(cells(font), values):
        r.Value1 = ValueRecord()
        r.Value1.XAdvance = v
    for sub in subtables(font, 2):
        sub.ValueFormat1 = 4


def places(font):
    """Every anchor and caret that moves with its letter: (holder, attribute, glyph)."""
    for sub in subtables(font, 4):
        for n, r in zip(sub.BaseCoverage.glyphs, sub.BaseArray.BaseRecord):
            for a in r.BaseAnchor:
                if a:
                    yield a, "XCoordinate", n
    for sub in subtables(font, 5):
        for n, r in zip(sub.LigatureCoverage.glyphs, sub.LigatureArray.LigatureAttach):
            for part in r.ComponentRecord:
                for a in part.LigatureAnchor:
                    if a:
                        yield a, "XCoordinate", n
    carets = getattr(font["GDEF"].table, "LigCaretList", None) if "GDEF" in font else None
    if carets:
        for n, g in zip(carets.Coverage.glyphs, carets.LigGlyph):
            for c in g.CaretValue:
                yield c, "Coordinate", n


# ---- files ------------------------------------------------------------------


def unique(font, ps):
    """The unique name of one file, with the version of the font it was made from."""
    version = font["name"].getDebugName(5).split()[1]
    return f"{version};{font['OS/2'].achVendID};{ps}"


def rename(font, family, style, w):
    """Names of one further weight."""
    weight = family.names[w]
    name = font["name"]
    full = f"{family.name} {style} {weight}"
    ps = f"{family.name}-{style}{weight}"
    for i, text in {
        1: full,
        2: "Regular",
        3: unique(font, ps),
        4: full,
        6: ps,
        16: family.name,
        17: f"{style} {weight}",
    }.items():
        for r in [r for r in name.names if r.nameID == i]:
            name.removeNames(i, r.platformID, r.platEncID, r.langID)
        name.setName(text, i, 3, 1, 0x409)
    font["OS/2"].usWeightClass = w
    if "CFF " in font:
        c = font["CFF "].cff
        c.fontNames = [ps]
        c.topDictIndex[0].FullName, c.topDictIndex[0].Weight = full, weight
        c.topDictIndex[0].FamilyName = family.name
    return ps


def save(font, path):
    font.recalcTimestamp = False
    font.save(path)


def web(path):
    f = TTFont(path, recalcTimestamp=False)
    f.flavor = "woff2"
    f.save(path.with_suffix(".woff2"))


def style_files(family, style, out, pool):
    base = out / f"{family.name}-{style}"
    otf = lambda: TTFont(base.with_suffix(".otf"))
    ttf = lambda: TTFont(base.with_suffix(".ttf"))
    first = otf()
    glyphs, metrics = first.getGlyphSet(), first["hmtx"]
    names = first.getGlyphOrder()
    source = {n: (read(glyphs, n), metrics[n][0]) for n in names}
    lo, hi = family.ends
    masters = {family.present: Master(family, source)}
    for w, change in ((lo, family.light), (hi, family.heavy)):
        jobs = [(family, n, c, a, change, unbarred(source, n)) for n, (c, a) in source.items()]
        new = dict(zip(names, pool.map(drawn, jobs, chunksize=24)))
        masters[w] = Master(family, new, change)

    marks = {n for n, (c, a) in source.items() if not a or not c}
    spaced_names = [n for n in names if n not in marks and not n.endswith((".sword", ".tail"))]
    now = kerning(first)
    masters[family.present].values = now
    owner = owners(first, spaced_names)
    before = clearance(first, spaced_names, family.scale)
    for w in (lo, hi):
        f = otf()
        cff(f, masters[w])
        fit(f, masters[w], now)
        masters[w].values, loose = spaced(f, before, owner, spaced_names, now, family.scale)
        more = sum(a != b for a, b in zip(now, masters[w].values))
        print(style, w, "pairs with more room:", more, "without kerning but close:", loose)

    spots = [(getattr(o, k), n) for o, k, n in places(first)]
    for m in masters.values():
        m.places = [m.x(x, n) for x, n in spots]

    def at(w):
        if w in masters:
            return masters[w]
        a, b = (lo, family.present) if w < family.present else (family.present, hi)
        t = (w - a) / (b - a)
        m = mix(masters[a], masters[b], t)
        m.places = [round(p + (q - p) * t) for p, q in zip(masters[a].places, masters[b].places)]
        return m

    def fill(font, m):
        fit(font, m, m.values)
        for (o, k, _), v in zip(places(font), m.places):
            setattr(o, k, v)
        return font

    for w in family.names:
        if w == family.present:
            continue
        m = at(w)
        f = fill(otf(), m)
        cff(f, m)
        ps = rename(f, family, style, w)
        save(f, out / f"{ps}.otf")
        f = fill(ttf(), m)
        truetype(f, m, quadratics([m], family.error)[0])
        rename(f, family, style, w)
        save(f, out / f"{ps}.ttf")
        web(out / f"{ps}.ttf")
        print(out / ps)

    # the variable font
    title = f"{family.name} {style} Variable"
    short = f"{family.name}{style}"
    ws = sorted(masters)
    curves = quadratics([masters[w] for w in ws], family.error)
    doc = DesignSpaceDocument()
    doc.addAxis(
        AxisDescriptor(name="Weight", tag="wght", minimum=lo, default=family.present, maximum=hi)
    )
    for w, c in zip(ws, curves):
        f = fill(ttf(), masters[w])
        truetype(f, masters[w], c)
        for i in (16, 17):
            f["name"].removeNames(i)
        for i, text in {
            1: title,
            2: "Regular",
            3: unique(f, f"{short}-Variable"),
            4: title,
            6: f"{short}-Variable",
        }.items():
            f["name"].setName(text, i, 3, 1, 0x409)
        f["OS/2"].usWeightClass = w
        doc.addSource(
            SourceDescriptor(name=str(w), font=f, location={"Weight": w}, familyName=title)
        )
    for w, n in family.names.items():
        doc.addInstance(
            InstanceDescriptor(
                name=n, familyName=title, styleName=n, postScriptFontName=f"{short}-{n}",
                location={"Weight": w},
            )
        )  # fmt: skip
    var, *_ = merge(doc)
    values = [
        {"value": w, "name": n, "flags": 2 if w == family.present else 0}
        for w, n in family.names.items()
    ]
    buildStatTable(var, [{"tag": "wght", "name": "Weight", "values": values}], macNames=False)
    var["name"].setName(short, 25, 3, 1, 0x409)
    path = out / f"{family.name}-{style}[wght].ttf"
    save(var, path)
    web(path)
    print(path)


def main(which):
    start = time.time()
    out = ROOT / "sources" / which / "dist"
    with ProcessPoolExecutor(2) as pool:
        for style in ("Display", "Text"):
            style_files(FAMILIES[which], style, out, pool)
    print(f"{time.time() - start:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1])
