"""Corrections made by eye, added to the measured spacing."""

# glyph -> (left, right)
SIDES_BY_EYE = {"Display": {"Euro": (0, 10)}, "Text": {"Euro": (0, 18)}}


def table(text):
    """Lines of `first first / second second = units`."""
    out = {}
    for line in filter(None, map(str.strip, text.splitlines())):
        pair, v = line.split("=")
        a, b = pair.split("/")
        for x in a.split():
            for y in b.split():
                out[x, y] = out.get((x, y), 0) + int(v)
    return out


# (first, second) -> units
KERN_BY_EYE = {
    "both": table("""
        quoteright quotedblright quotesingle / A a = 20
        P F p f / period comma ellipsis = 20
        V W Y T v w y t / period comma ellipsis = 12
        R r / Y y = 14
        O o / X x = 14
        X x / O o = 8
        L l R r / T t T_T T_H t_t t_h = 12
        G g / A a = 12
        L l / Y y T t = 8
        L / quoteright = 14
        L l / V v = 10
        C c / O o = 10
        A a / quoteright quotedblright quotesingle = 12
        F / J = 32
        one / one = 8
        a / quoteright = 13
        quoteright / s = 18
        l / w = 20
        L / W = 12
        L / O R = 6
        four / five = 20
        o O / question = 14
        nine / seven = 8
        L l / C c G g Q q O o = 9
        Z z / O o = 8
        F_F f_f / I i E e = 10
        endash / zero two three five six eight nine = 22
        zero two three five six eight nine / endash = -14
        o / period comma question = 12
        y w v / exclam question = 12
        hyphen / W V = 14
        eight / four = 14
        bracketleft / Y W V = -24
        l / v y = 15
        seven / eight = 20
        seven / four = 15
        bracketleft / J j = 20
        Y / bracketright = -15
        A T V W Y / space = -15
        space / A T V W Y = -15
        A / T V W Y = 8
        T V W Y / A = 8
        a / t v w y = 5
        t v w y / a = 5
        L l / V v Y y = 6
        nine eight zero three five six two / seven = 18
        period comma / four = 12
        L / quoteright = 12
        quoteright / A = 10
        f F / j = 8
        period / J = 14
        X x K k R r / exclam question = 12
        R r / Y y = 6
        seven / five = 22
        four one / seven = 14
        P p / Y y = 12
        Y y / S s = 8
        ampersand / B D E F H I K L M N P R U = 20
        A B D E F H I K L M N P R U / ampersand = 14
        Q / ampersand = 8
        Euro A R K / four = 14
        Thorn thorn / O o C c G g Q q = 14
        L / quoteright = 20
        zero two three five six eight nine / period comma = 14
        zero / endash hyphen = -10
        f / j = 18
        B b / A a = 10
        D d U u / A a = 6
        L / quoteright = 10
        quoteright / A = 22
        four / period = 14
        period / seven = 14
        one seven four / one seven four = 18
        endash hyphen emdash / one = 46
        one / comma period = 10
        comma period / zero one two three four five six seven eight nine = 10
    """),
    "Display": table("""
        zero / zero = -6
        B b / A a = 6
    """),
    "Text": table(""),
}
