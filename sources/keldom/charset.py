"""Which characters exist, what they are called and how accented letters are put together."""

import unicodedata

from fontTools.agl import UV2AGL

from marks import COMBINING, SPACING

UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
MARK_OF = {u: n for n, u in COMBINING.items()}
SYMBOLS = {
    "period": ".",
    "comma": ",",
    "colon": ":",
    "semicolon": ";",
    "exclam": "!",
    "question": "?",
    "ellipsis": "…",
    "periodcentered": "·",
    "bullet": "•",
    "exclamdown": "¡",
    "questiondown": "¿",
    "quoteright": "’",
    "quoteleft": "‘",
    "quotesinglbase": "‚",
    "quotedblright": "”",
    "quotedblleft": "“",
    "quotedblbase": "„",
    "quotesingle": "'",
    "quotedbl": '"',
    "minute": "′",
    "second": "″",
    "guilsinglleft": "‹",
    "guilsinglright": "›",
    "guillemotleft": "«",
    "guillemotright": "»",
    "hyphen": "-",
    "endash": "–",
    "emdash": "—",
    "underscore": "_",
    "parenleft": "(",
    "parenright": ")",
    "bracketleft": "[",
    "bracketright": "]",
    "braceleft": "{",
    "braceright": "}",
    "slash": "/",
    "backslash": "\\",
    "bar": "|",
    "brokenbar": "¦",
    "at": "@",
    "numbersign": "#",
    "percent": "%",
    "asterisk": "*",
    "plus": "+",
    "minus": "−",
    "multiply": "×",
    "divide": "÷",
    "equal": "=",
    "less": "<",
    "greater": ">",
    "plusminus": "±",
    "asciitilde": "~",
    "asciicircum": "^",
    "degree": "°",
    "logicalnot": "¬",
    "arrowleft": "←",
    "arrowup": "↑",
    "arrowright": "→",
    "arrowdown": "↓",
    "dollar": "$",
    "cent": "¢",
    "sterling": "£",
    "yen": "¥",
    "Euro": "€",
    "currency": "¤",
    "copyright": "©",
    "registered": "®",
    "trademark": "™",
    "section": "§",
    "paragraph": "¶",
    "numero": "№",
    "dagger": "†",
    "daggerdbl": "‡",
    "ordfeminine": "ª",
    "ordmasculine": "º",
    "mu": "µ",
    "onesuperior": "¹",
    "twosuperior": "²",
    "threesuperior": "³",
    "onequarter": "¼",
    "onehalf": "½",
    "threequarters": "¾",
}
DIGITS = "zero one two three four five six seven eight nine".split()
ORNAMENTS = {
    "crown": 0xE000,
    "dividerleft": 0xE001,
    "dividermiddle": 0xE002,
    "dividerright": 0xE003,
    "leaf": 0xE004,
    "star": 0xE005,
}
# letters with their own drawing: capital glyph, its character, the small capital's name
DRAWN = {
    "Eth": ("Ð", "eth"),
    "Dcroat": ("Đ", "dcroat"),
    "Hbar": ("Ħ", "hbar"),
    "Tbar": ("Ŧ", "tbar"),
    "Lslash": ("Ł", "lslash"),
    "Oslash": ("Ø", "oslash"),
    "AE": ("Æ", "ae"),
    "OE": ("Œ", "oe"),
    "Thorn": ("Þ", "thorn"),
    "Eng": ("Ŋ", "eng"),
    "Germandbls": ("ẞ", "germandbls"),
    "IJ": ("Ĳ", "ij"),
    "Ldot": ("Ŀ", "ldot"),
}


def composites():
    """name -> (character, base glyph, mark) for every accented letter."""
    out = {}
    for u in [*range(0xC0, 0x180), 0x218, 0x219, 0x21A, 0x21B]:
        ch = chr(u)
        d = unicodedata.normalize("NFD", ch)
        if len(d) != 2:
            continue
        base, mark = d[0], MARK_OF[ord(d[1])]
        if mark == "cedilla" and base.upper() in "GKLNR":
            mark = "commabelow"  # Latvian letters are drawn with the comma
        if mark == "caron" and base in "Ll":
            mark = "caronalt"
        name = UV2AGL.get(u, f"uni{u:04X}")
        out[name] = (ch, base, mark)
    return out


COMPOSITES = composites()
BELOW_SIDE = {"A": 0.1, "E": 0.14}  # ogonek distance from the right end of the foot, in heights


# glyphs that take the sides and kerning of a plain letter
BASE_OF = {n: v[1] for n, v in COMPOSITES.items()} | {
    "dotlessi": "i",
    "i.dot": "i",
    "longs": "s",
    "kgreenlandic": "k",
}


# ---- off until asked for ------------------------------------------------------

JEWEL, CROWN, SWORD, PLAIN = "jewel", "crown", "sword", "plain"
TAGS = {JEWEL: "ss01", CROWN: "ss02", SWORD: "ss03", PLAIN: "ss04"}
TITLES = {
    JEWEL: "Great jewels", CROWN: "Crowned capitals", SWORD: "Swords", PLAIN: "Plain letters",
}  # fmt: skip
SETS = {JEWEL: "OQDCGoqdcg", CROWN: UPPER, SWORD: "KQRkqr", PLAIN: UPPER + UPPER.lower() + "0123456789&"}  # fmt: skip
# each set has a block of private codes: its start plus the code of the plain character
BLOCKS = {JEWEL: 0xE100, CROWN: 0xE200, SWORD: 0xE300, PLAIN: 0xE400}
PAIRS = 0xE500
SUPERIOR = {n: n + "superior" for n in DIGITS}
RAISED = [  # and by how much of the capital height
    ("hyphen endash emdash guilsinglleft guilsinglright guillemotleft guillemotright", 0.14),
    ("periodcentered bullet", 0.11),
    ("parenleft parenright bracketleft bracketright braceleft braceright at", 0.036),
]


def glyph_of(ch):
    return DIGITS[int(ch)] if ch.isdigit() else "ampersand" if ch == "&" else ch


# name -> (plain glyph, set, private code)
SPECIAL = {
    f"{glyph_of(ch)}.{kind}": (glyph_of(ch), kind, BLOCKS[kind] + ord(ch))
    for kind, chars in SETS.items()
    for ch in chars
}
SPECIAL |= {f"{n}.{PLAIN}": (n, PLAIN, None) for c, (_, s) in DRAWN.items() for n in (c, s)}
BASE_OF |= {n: v[0] for n, v in SPECIAL.items()} | {"zero.slash": "zero"}
BASE_OF |= {f"{n}.case": n for names, _ in RAISED for n in names.split()}


def cmap(pairs=()):
    out = {ord(c): c for c in UPPER + UPPER.lower()}
    out |= {ord(str(i)): n for i, n in enumerate(DIGITS)}
    out |= {ord(c): n for n, c in SYMBOLS.items()}
    out |= {ord(v[0]): n for n, v in COMPOSITES.items()}
    out |= {u: n for n, u in ORNAMENTS.items()}
    out |= {u: f"{n}comb" for n, u in COMBINING.items()}
    out |= {u: n for n, u in SPACING.items()}
    for cap, (ch, small) in DRAWN.items():
        out[ord(ch)] = cap
        out[0xDF if ch == "ẞ" else ord(ch.lower())] = small
    out |= {
        0x26: "ampersand",
        0x20: "space",
        0xA0: "space",
        0x2009: "thinspace",
        0x202F: "thinspace",
        0xAD: "hyphen",
        0x2011: "hyphen",
        0x2010: "hyphen",
        0x131: "dotlessi",
        0x17F: "longs",
        0x138: "kgreenlandic",
        0x149: "napostrophe",
        0x2BC: "quoteright",
        0x3BC: "mu",
        0xE010: "T_H_E.word",
        0xE011: "O_F.word",
        0xE012: "A_N_D.word",
        0xE013: "O_F_space_T_H_E.word",
        0xE014: "F_R_O_M.word",
        0xE015: "A.word",
        0x2215: "slash",
        0x2219: "periodcentered",
        0x2002: "enspace",
        0x2003: "emspace",
    }
    out |= {code: n for n, (_, _, code) in SPECIAL.items() if code}
    out |= {PAIRS + i: n for i, n in enumerate(pairs)}
    out |= {0x2070: "zerosuperior", 0x2044: "fraction"}
    out |= {0x2070 + i: SUPERIOR[DIGITS[i]] for i in range(4, 10)}
    return out
