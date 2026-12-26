"""OpenType layout: kerning, accents, ligatures, figures, language forms and ornaments."""

from collections import defaultdict

from charset import (
    BASE_OF,
    COMPOSITES,
    CROWN,
    DIGITS,
    DRAWN,
    PLAIN,
    SPECIAL,
    SUPERIOR,
    SWORD,
    TAGS,
    TITLES,
    UPPER,
)
from geom import GRID
from ligatures import LIGATURES, MORE
from marks import BELOW, COMBINING
from spacing import LEAST

LOWER = UPPER.lower()
PAIRED = LIGATURES | MORE


# a sword is not drawn before these, which reach below the line themselves
BELOW_LINE = set(
    "period ellipsis comma semicolon quotesinglbase quotedblbase parenleft parenright bracketleft bracketright "
    "braceleft braceright slash backslash bar brokenbar underscore Q q Q.jewel q.jewel Q.crown "
    "Q.plain q.plain parenright.case bracketright.case braceright.case".split()
)


ACCENTED = {n for n in BASE_OF if n not in SPECIAL and not n.endswith((".case", ".slash"))}


def members(face):
    """plain glyph -> itself and every glyph that kerns like it."""
    out = defaultdict(list)
    for n in face.glyphs:
        if n.startswith("i.dot") or n in BASE_OF:
            out[BASE_OF[n]].append(n)
        elif not n.endswith((".tnum", "comb", ".cap")):
            out[n].insert(0, n)
    return out


def exceptions(face, group):
    """Accents that would run into a neighbor under their base letter's kerning."""
    sp, out = face.sp, []
    p = sp.p

    def boxgap(a, b, ba, bb, k):
        """Units missing between the ink of a and b when set with kerning k."""
        # profiles are relative to each glyph's own ink box; bring back to its base's box
        da = p[a][5] - p[ba][5]
        db = p[bb][4] - p[b][4]
        # accents keep a little more air than serifs do
        least = 44 if {a, b} & ACCENTED else LEAST[sp.style]
        gap = face.side[ba][1] + face.side[bb][0] + k
        return sp.clear(a, b, least) - (gap - da - db)

    for (a, b), k in face.pairs(group):
        for x in group.get(a, [a]):
            for y in group.get(b, [b]):
                if x == a and y == b:
                    continue
                if BELOW_LINE & {x, y} and (x.endswith(SWORD) or y.endswith(SWORD)):
                    continue  # these never meet
                need = boxgap(x, y, a, b, k)
                if need > 1:
                    out.append((x, y, k + round(need)))
    return out


def feature_code(face):
    group = members(face)
    L = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    L += [f"languagesystem latn {t};" for t in ("TRK", "AZE", "CRT", "KAZ", "TAT", "ROM", "MOL")]
    caps = [
        n
        for n in face.glyphs
        if n not in SPECIAL and (n in UPPER or n in DRAWN or BASE_OF.get(n, "").isupper())
    ]
    tops = [n for n in COMBINING if n not in BELOW]
    allm = list(COMBINING)

    def cls(ns):
        return "[" + " ".join(ns) + "]"

    small = cls(f"{n}comb" for n in allm)
    big = cls(f"{n}comb.cap" for n in allm)
    high = [n for n in SPECIAL if n[0].isupper() and not n.endswith(CROWN)]
    L.append(f"@CAPS = {cls(caps + high)};\n@MARKS = {small};\n@MARKSCAP = {big};")
    L.append("""feature ccmp {
  lookup capmarks { sub [@CAPS @MARKSCAP] @MARKS' by @MARKSCAP; } capmarks;
} ccmp;""")
    turk = "".join(
        f"  language {t} exclude_dflt; sub i by i.dot;\n"
        for t in ("TRK", "AZE", "CRT", "KAZ", "TAT")
    )
    rom = "".join(
        f"  language {t} exclude_dflt; sub Scedilla by uni0218; sub scedilla by uni0219;"
        f" sub {NAMES_T[0]} by uni021A; sub {NAMES_T[1]} by uni021B;\n"
        for t in ("ROM", "MOL")
    )
    L.append(f"feature locl {{\n  script latn;\n{turk}{rom}}} locl;")
    L.append(ligature_code(face))
    # small figures and fractions come first, so that they never meet the wide figures
    L += small_code()
    subs = "".join(f"  sub {n} by {n}.tnum;\n" for n in DIGITS)
    L.append(f"feature tnum {{\n{subs}}} tnum;")
    back = "".join(f"  sub {n}.tnum by {n};\n" for n in DIGITS)
    L.append(f"feature pnum {{\n{back}}} pnum;")
    L.append(
        "feature ordn { sub [A a O o] by [ordfeminine ordfeminine ordmasculine ordmasculine]; } ordn;"
    )
    low = [c for c in caps if lower_of(c) in face.glyphs]
    L.append(f"feature c2sc {{ sub {cls(low)} by {cls(lower_of(c) for c in low)}; }} c2sc;")
    L.append("""feature ornm {
  sub [asciicircum bracketleft hyphen bracketright bullet asterisk]
    by [crown dividerleft dividermiddle dividerright leaf star];
} ornm;""")
    L += extra_code(face)
    L.append(kern_code(face, group))
    L.append(mark_code(face, group, tops))
    return "\n".join(L)


def small_code():
    wide = " ".join(DIGITS)
    up, low = (" ".join(f"{n}.{t}" for n in DIGITS) for t in ("sups", "dnom"))
    return [
        f"@FIGURE = [{wide}];\n@UP = [{up}];\n@DOWN = [{low}];",
        "feature sups { sub @FIGURE by @UP; } sups;",
        """feature frac {
  lookup line { sub @FIGURE [slash fraction]' @FIGURE by fraction; } line;
  lookup above { rsub @FIGURE' [fraction @UP] by @UP; } above;
  lookup below { sub [fraction @DOWN] @FIGURE' by @DOWN; } below;
} frac;""",
        f"feature numr {{ sub @FIGURE by @UP; }} numr;\nfeature dnom {{ sub @FIGURE by @DOWN; }} dnom;",
    ]


def extra_code(face):
    """Slashed zero, raised punctuation and the sets of special letters."""
    out = ["feature zero { sub zero by zero.slash; sub zero.tnum by zero.slash.tnum; } zero;"]
    case = [n for n in face.glyphs if n.endswith(".case")]
    rows = "".join(f"  sub {n[:-5]} by {n};\n" for n in case)
    out.append(f"feature case {{\n{rows}}} case;")
    for kind, tag in TAGS.items():
        plain = {n: v[0] for n, v in SPECIAL.items() if v[1] == kind}
        turned = {b: n for n, b in plain.items()}
        rows = []
        if kind == SWORD:
            rows.append(f"    ignore sub [{' '.join(turned)}]' [{' '.join(sorted(BELOW_LINE))}];")
            rows += [f"    sub {b}' by {n};" for b, n in turned.items()]
        else:
            rows += [f"    sub {b} by {n};" for b, n in turned.items()]
        if kind == PLAIN:
            rows += [f"    sub {n}.tnum by {n}.{PLAIN}.tnum;" for n in DIGITS]
        body = f"  lookup {kind}s {{\n" + "\n".join(rows) + f"\n  }} {kind}s;\n"
        # an accented letter turns into its special letter and a mark
        if kind != CROWN:
            rows = [
                f"    sub {n} by {turned[b]} {m}comb{'.cap' if b.isupper() else ''};"
                for n, (_, b, m) in COMPOSITES.items()
                if b in turned and m != "caronalt"
            ]
            body += f"  lookup {kind}marks {{\n" + "\n".join(rows) + f"\n  }} {kind}marks;\n"
        name = f'  featureNames {{ name "{TITLES[kind]}"; }};\n'
        out.append(f"feature {tag} {{\n{name}{body}}} {tag};")
    assert SUPERIOR
    return out


NAMES_T = [n for n, v in COMPOSITES.items() if v[0] in "Ţţ"]


def lower_of(c):
    if c in UPPER:
        return c.lower()
    if c in DRAWN:
        return DRAWN[c][1]
    ch = COMPOSITES[c][0].lower()
    if c == "Idotaccent" or len(ch) > 1:
        return "i.dot"
    return next((n for n, v in COMPOSITES.items() if v[0] == ch), "?")


TRIPLES = [
    ("P p", "[period comma]", "T V W Y t v w y", 118),
    ("F f", "[period comma]", "T V W Y t v w y", 132),
    ("L l", "[quoteright quotesingle]", "A a", 30),
]


def kern_code(face, group):
    pairs = face.kern
    firsts = sorted({a for a, _ in pairs})
    seconds = sorted({b for _, b in pairs})
    out = ["feature kern {", "  lookup pairs {", "  lookupflag IgnoreMarks;"]
    for x, y, k in exceptions(face, group):
        out.append(f"  pos {x} {y} {k * GRID};")

    def ref(n):
        m = group.get(n, [n])
        return "[" + " ".join(m) + "]"

    for a in firsts:
        for b in seconds:
            k = pairs.get((a, b))
            if k:
                out.append(f"  pos {ref(a)} {ref(b)} {k * GRID};")
    out.append("  } pairs;")
    # three signs in a row: the middle one is too small to keep its neighbors apart
    for i, (first, middle, last, k) in enumerate(TRIPLES):
        a, b = (" ".join(m for n in ns.split() for m in group.get(n, [n])) for ns in (first, last))
        out.append(f"  lookup apart{i} {{\n    pos [{a}] {middle}' {k * GRID} [{b}];")
        out.append(f"  }} apart{i};")
    out.append("} kern;")
    return "\n".join(out)


def mark_code(face, group, tops):
    out = []
    for n in COMBINING:
        for t in ("", ".cap"):
            c = "ogonek" if n == "ogonek" else ("bottom" if n in BELOW else "top")
            out.append(f"markClass {n}comb{t} <anchor 0 0> @{c};")
    out.append("feature mark {")
    for n, a in face.anchors.items():
        same = [m for m in group[n] if m == n or m in ("dotlessi", "longs", "kgreenlandic")]
        same += [m for m in group[n] if m in SPECIAL and not m.endswith(CROWN)]
        rows = " ".join(
            f"<anchor {round(x * GRID)} {round(y * GRID)}> mark @{k}" for k, (x, y) in a.items()
        )
        out.append(f"  pos base [{' '.join(same)}] {rows};")
    out.append("} mark;\nfeature mkmk {")
    from build_shape import bounds

    for n in tops:
        for t in ("", ".cap"):
            y = round(bounds(face.glyphs[f"{n}comb{t}"])[3]) + 34
            out.append(f"  pos mark {n}comb{t} <anchor 0 {y * GRID}> mark @top;")
    out.append("} mkmk;")
    bases = [n for n in face.glyphs if not n.endswith(("comb", ".cap")) and n not in PAIRED]
    marks = [n for n in face.glyphs if n.endswith(("comb", "comb.cap"))]
    ligs = list(PAIRED)
    out.append("table GDEF {")
    out.append(f"  GlyphClassDef [{' '.join(bases)}], [{' '.join(ligs)}], [{' '.join(marks)}], ;")
    for n, xs in face.carets.items():
        if xs:
            out.append(f"  LigatureCaretByPos {n} {' '.join(str(round(x * GRID)) for x in xs)};")
    out.append("} GDEF;")
    return "\n".join(out)


def ligature_code(face):
    """Titles first, then the pairs that are always on. A combining mark blocks both."""
    word = [n for n in face.glyphs if n.isalpha() and n not in PAIRED] + [
        *DIGITS,
        *(f"{n}comb" for n in COMBINING),
        *(f"{n}comb.cap" for n in COMBINING),
        "quoteright",
    ]
    letters = f"[{' '.join(dict.fromkeys(word))}]"
    out = [f"@LETTER = {letters};"]
    by = {t: [] for t in ("word", "dlig", "liga")}
    for n, v in PAIRED.items():
        by[v.tag].append((v.parts, n))
    out.append("feature dlig {")
    for parts, n in sorted(by["word"], key=lambda r: -len(r[0])):
        low = [p if p == "space" else p.lower() for p in parts]
        forms = [parts, low]
        if len(parts) > 1:
            forms.append([parts[0], *low[1:]])
        out.append(f"  lookup {n.replace('.', '_')} {{")
        for f in forms:
            marked = " ".join(f"{p}'" for p in f)
            out.append(f"    ignore sub @LETTER {marked}, {marked} @LETTER;")
            out.append(f"    sub {marked} by {n};")
        out.append(f"  }} {n.replace('.', '_')};")
    out += pair_code("titles", by["dlig"])
    out.append("} dlig;\nfeature liga {")
    out += pair_code("always", by["liga"])
    out.append("} liga;")
    return "\n".join(out)


def pair_code(name, rows):
    out = [f"  lookup {name} {{"]
    for parts, n in rows:
        marked = " ".join(f"{p}'" for p in parts)
        out.append(f"    ignore sub {marked} [@MARKS @MARKSCAP];")
        out.append(f"    sub {marked} by {n};")
    return [*out, f"  }} {name};"]
