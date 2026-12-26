"""Class kerning. The Bold values are set by eye; Regular and Black get the values
that keep the same share of air between the letters."""

from gaps import Side, air, closest
from weights import MASTERS

LEFT = dict(
    q="q j y dotlessj eng mu", ls="lslash", dc="dcroat", one="one", four="four", z="z",
    Z="Z",
    A="A", roundL="D O Eth Oslash", C="C Euro", F="F", K="K", L="L Lslash", P="P", R="R",
    T="T Tbar", V="V", W="W", Y="Y yen", X="X", ro="b o p e oe oslash thorn ae", c="c cent",
    f="f f_f longs", k="k kgreenlandic", r="r", t="t t_t tbar", vwy="v w", x="x", s="s",
    a="a h i l m n u dotlessi f_i f_l f_f_i f_f_l hbar d",
    g="g", dot="period comma ellipsis quotesinglbase quotedblbase",
    quote="quoteright quotedblright quoteleft quotedblleft quotesingle quotedbl minute second",
    seven="seven", HN="H I M N Hbar Eng", Q="Q", fig="zero two three five six eight nine",
    E="E AE OE", slash="slash", hy="hyphen endash emdash", G="G", S="S dollar", B="B uni1E9E",
    U="U J", Th="Thorn", ss="germandbls", open="parenleft bracketleft braceleft",
    guil="guilsinglleft guillemotleft guilsinglright guillemotright", at="at", ld="eth", lamp="ampersand",
    lclose="parenright bracketright braceright", lpct="percent", hash="numbersign",
    stop="colon semicolon exclam", ask="question", math="plus minus equal multiply divide hyphen.case",
)  # fmt: skip
RIGHT = dict(
    bang="exclam", rask="question", rstop="colon semicolon", hash="numbersign",
    Ls="Lslash", ls="lslash", Hb="Hbar", hb="hbar", Eth="Eth", at="at", percent="percent",
    E="E", seven="seven", A="A AE", O="C G O Q OE Oslash", T="T Tbar", V="V", W="W", Y="Y yen",
    X="X", J="J", S="S dollar", stem="B D F H I K L M N P R Thorn Eng uni1E9E", U="U",
    ro="c d e o q oe oslash dcroat eth cent", a="a ae", g="g", s="s", vwy="v w", x="x", z="z",
    t="t t_t f f_f f_i f_l f_f_i f_f_l longs", nn="m n p r u dotlessi eng kgreenlandic mu",
    y="y", i="i", j="j dotlessj", asc="b h k l thorn germandbls",
    dot="period comma ellipsis quotesinglbase quotedblbase",
    quote="quoteright quotedblright quoteleft quotedblleft quotesingle quotedbl minute second",
    four="four", slash="slash", hy="hyphen endash emdash", Z="Z", three="three",
    fig="zero two five six eight nine", one="one", amp="ampersand",
    close="parenright bracketright braceright",
    guil="guilsinglleft guillemotleft guilsinglright guillemotright",
)  # fmt: skip
PAIRS = """
E stem -14  E E -14  E U -14  E g 22
K E 6  K O -34  K ro -28  K a -14  K g -14  K vwy -40  K y -14  K S -14  K t -20
K hy -40
HN ro 10  HN a 10  HN g 14  HN nn 10  HN y 10  HN asc 8  HN i 10  HN j 10
A T -46  A VW -54  A Y -64  A O -20  A vwy -34  A y -10  A quote -70  A t -14  A ro -8
A U -8  A V -94  V A -94
roundL T -22  roundL VW -16  roundL Y -42  roundL X -26  roundL A -20  roundL dot -26
roundL Z -14  roundL slash -14  roundL J -14
G O -8  G T -10  G Y -12  G VW -6  G X -14  G S -10  G Z -12  G J -10  G A -10  G x -12
G z -12  G vwy -8
Q A 26  Q T -16  Q Y -20  Q VW -14
C O -14  C ro -6  C vwy -10  C g -6
F A -50  F dot -110  F ro -34  F a -34  F g -34  F J -58  F nn -14  F y -14  F s -26
F vwy -14  F slash -46  F O -8  F S -12  F x -24  F z -24  F t -10
L stem -12  L E -18  L U -22  L T -76  L VW -50  L Y -74  L O -26  L quote -110
L vwy -44  L y -20  L ro -10  L t -20  L hy -30
P A -50  P dot -130  P J -58  P ro -18  P a -18  P g -18  P slash -50  P s -10  P X -18
P Z -16  P Y -8
R T -14  R VW -12  R Y -18  R O -10  R ro -12  R vwy -10
T A -54  T O -22  T ro -76  T a -74  T g -66  T s -70  T nn -58  T y -54  T vwy -58
T T 10  T x -56  T z -56  T dot -96  T hy -70  T J -56  T i -10  T j -10  T slash -60
T guil -60  T S -14
VW A -54  VW O -18  VW ro -44  VW a -42  VW g -42  VW s -38  VW nn -28  VW y -20
VW dot -92  VW hy -34  VW J -44  VW vwy -12  VW slash -44  VW guil -30  VW x -20
VW z -20  VW i -6  VW j -6
Y A -62  Y O -28  Y ro -66  Y a -62  Y g -56  Y s -56  Y nn -44  Y y -36  Y dot -100
Y hy -64  Y J -54  Y vwy -30  Y slash -56  Y guil -54  Y i -8  Y j -8  Y x -40  Y z -40
X O -28  X ro -26  X vwy -26  X hy -30
ro vwy -6  ro y -4  ro x -16  ro quote -28  ro z -8  ro T -84  ro Y -70  ro VW -40
ro dot -10
c ro -6  c t 10
f ro -14  f a -10  f g -10  f dot -46  f quote 24  f s -8  f hy -20  f x -10
k ro -24  k a -8  k g -10  k s -8  k hy -26
r ro -22  r a -20  r g -20  r dot -78  r s -8  r vwy 8  r y 8  r t 6  r hy -24
t ro -4  t a -4  t g -2
vwy ro -14  vwy a -12  vwy g -12  vwy dot -62  vwy s -6  vwy hy -14
x ro -18  x a -8  x g -8  x hy -20
s vwy -8  s y -6
q T -56  q Y -46  q VW -24  q quote -18  q vwy -6  q j 34  a T -66  a Y -56  a quote -36  a vwy -6  a VW -30  a j 26
g j 30  g T -60  g Y -50  g VW -26  g ro -8  g a -8
quote A -70  quote ro -30  quote a -26  quote g -26  quote s -26  quote O -14
quote dot -60
seven dot -90  seven slash -64  seven four -20  seven hy -30
slash four -30  slash ro -24  slash a -24  slash g -20  slash slash 40  slash seven 36
slash A -44
fig slash 36  A slash 20  fig one -10
hy T -70  hy Y -64  hy VW -34  hy X -30  hy A -10  hy one -44  hy fig -14  four hy 34  dot seven -30  dot one -20  math one -18  math fig -6  math three -30  hy three -24  slash one -16  hy seven -20
dot quote -60  dot T -90  dot VW -80  dot Y -96  dot O -20  dot vwy -56
open j 60  open O -10  open ro -10
guil T -60  guil Y -54  guil VW -30
U A -16  U J -14  U X -10
B T -14  B Y -16  B VW -12  B X -14  B A -10  B vwy -8
Z O -16
S T -8  S Y -10  S vwy -8
"""
LEAST = {400: 38, 700: 36, 900: 36}  # two letters never stand closer than this


def table():
    """The values as {(left, right): value}; VW stands for V and W alike."""
    t = PAIRS.split()
    both = lambda k: "V W".split() if k == "VW" else [k]
    rows = [(a, b, int(k)) for a, b, k in zip(t[::3], t[1::3], t[2::3])]
    out = {(p, q): k for a, b, k in rows for p in both(a) for q in both(b)}
    return out | {(a, b): k for a, b, k in rows if "VW" not in (a, b)}


def members(names, glyphs, like):
    """A class with its special and accented forms."""
    names = names.split()
    return [g for g in glyphs if (like.get(g) or g.split(".crack")[0]) in names]


def reach(glyphs, like, g):
    """Where the mark of an accented letter goes: "", "_up", "_down" or "_side"."""
    if g not in like:
        return ""
    ys, base = (
        [q[1] for c in glyphs[n][0][700] for s in c for q in s] for n in (g, like[g])
    )
    if max(ys) > max(base) + 4:
        return "_up"
    if min(ys) < min(base) - 4:
        return "_down"
    right = [
        max(q[0] for c in glyphs[n][0][700] for s in c for q in s) for n in (g, like[g])
    ]
    return "_side" if right[0] > right[1] + 4 else ""


def measure(glyphs, like):
    """Every kerning value in every master."""
    side = {
        w: {n: Side(p[w], wide[w]) for n, (p, wide, _) in glyphs.items() if p[w]}
        for w in MASTERS
    }
    low = lambda n: n[0].islower() and len(n) == 1
    out = {}
    for (a, b), bold in table().items():
        x, y = LEFT[a].split()[0], RIGHT[b].split()[0]
        zone = "low" if low(x) and low(y) else "cap"
        ref = "n" if zone == "low" else "H"
        share, out[a, b] = None, {}
        for w in (700, 400, 900):
            s = side[w]
            unit = air(s[ref], s[ref], zone, 110)
            if w == 700:
                share = (air(s[x], s[y], zone, 110) + bold) / unit
                out[a, b][w] = bold
            else:
                k = share * unit - air(s[x], s[y], zone, 110)
                out[a, b][w] = round(max(min(k, bold + 16), bold - 16))
    # letters with a mark are classes of their own; nothing comes too close
    groups = classes(glyphs, like)
    edge = {
        w: {
            k: Side.around([side[w][g] for g in v if g in side[w]])
            for k, v in groups.items()
        }
        for w in MASTERS
    }
    done = {}
    for a in (k for k in groups if k[0] == "L"):
        for b in (k for k in groups if k[0] == "R"):
            rule = out.get((a.split("_")[1], b.split("_")[1]), {})
            row = {}
            for w in MASTERS:
                near = closest(edge[w][a], edge[w][b])
                row[w] = round(max(rule.get(w, 0), LEAST[w] - near))
            if any(row.values()):
                done[a, b] = row
    return done


def classes(glyphs, like):
    """{class name: glyphs}; letters with marks above or below stand apart."""
    out = {}
    for tag, rows in (("L", LEFT), ("R", RIGHT)):
        for k, v in rows.items():
            for g in members(v, glyphs, like):
                name = f"{tag}_{k}{reach(glyphs, like, g)}"
                out.setdefault(name, []).append(g)
    return out


def features(glyphs, like, pairs, at):
    """Kerning is on; the special letters are only ever chosen by hand."""
    out = ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    out += [f"@{k} = [{' '.join(v)}];" for k, v in classes(glyphs, like).items()]
    out += lookups(list(glyphs))
    out.append("feature kern {")
    out += [f"  pos @{a} @{b} {at(v)};" for (a, b), v in pairs.items()]
    out.append("} kern;")
    return out


def lookups(names):
    """Substitutions: joins, figures, and the letters someone picks on purpose."""
    special = {}
    for g in names:
        if ".crack" in g:
            special.setdefault(g.split(".")[0], []).append(g)
    figs = [n[:-5] for n in names if n.endswith(".tnum")]
    out = [f"@FIG = [{' '.join(figs)}];", f"@TAB = [{' '.join(n + '.tnum' for n in figs)}];"]  # fmt: skip
    out.append("@BEFORE = [@FIG " + " ".join(n for n in names if len(n) == 1) + "];")
    out += [
        "feature calt {",  # a minus before a figure stands as high as the plus
        "  ignore sub @BEFORE hyphen' @FIG;",
        "  sub hyphen' @FIG by hyphen.case;",
        "} calt;",
        "feature case { sub hyphen by hyphen.case; } case;",
        "feature tnum { sub @FIG by @TAB; } tnum;",
        "feature liga {",
        "  sub f f i by f_f_i;",
        "  sub f f l by f_f_l;",
        "  sub f f by f_f;",
        "  sub f i by f_i;",
        "  sub f l by f_l;",
        "  sub t t by t_t;",
        "} liga;",
        "feature dlig {",
        *(f"  sub {a} {b} by {a}_{b};" for a, b in ("OO", "TT", "LL")),
        "} dlig;",
    ]
    for i, name in enumerate(("Cracked", "Cracked, second", "Cracked, third")):
        rows = [f"  sub {n} by {v[i]};" for n, v in special.items() if len(v) > i]
        label = f'  featureNames {{ name "{name}"; }};'
        out += [f"feature ss0{i + 2} {{", label, *rows, f"}} ss0{i + 2};"]
    out += [
        "feature ss05 {",
        '  featureNames { name "Yolk"; };',
        "  sub O by O.yolk;",
        "} ss05;",
        "feature aalt {",
        *(
            f"  sub {n} from [{' '.join(v + (['O.yolk'] if n == 'O' else []))}];"
            for n, v in special.items()
        ),  # fmt: skip
        "} aalt;",
    ]
    return out


def marking(base, above, below):
    """Loose marks find their letter, and a second mark stands on the first."""
    pt = lambda p: f"<anchor {round(p[0])} {round(p[1])}>"
    out = [f"markClass {n} {pt(p)} @UP;" for n, p in above.items()]
    out += [f"markClass {n} {pt(p)} @DOWN;" for n, p in below.items()]
    out.append("feature mark {")
    out += [f"  pos base {n} {pt(a)} mark @UP {pt(b)} mark @DOWN;" for n, (a, b) in base.items()]  # fmt: skip
    out += ["} mark;", "feature mkmk {"]
    out += [f"  pos mark {n} <anchor {p[0]} 206> mark @UP;" for n, p in above.items()]
    out.append("} mkmk;")
    return out
