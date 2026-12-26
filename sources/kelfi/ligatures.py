"""Joined letters: text ligatures (on) and title joins (off until asked for)."""

from glyphs import ess, extent, glyph, seat, w
from pen import rect, shift


def line_up(m, names, tight):
    """Letters one after the other; returns each drawing, where it stands,
    and the full advance. tight is taken off every gap."""
    x, out = 0, []
    for n in names:
        c, adv = seat(n, m)
        out.append((shift(c, x), x))
        x += adv - tight
    return out, x + tight


def crossbar(names, tight):
    """f and t run their crossbars into the next letter."""

    def f(m):
        parts, adv = line_up(m, names, tight())
        b, y, r = m.b, m.X, m.R * m.b
        c = []
        start = None
        for n, (d, x) in zip(names, parts):
            if n in "ft":
                x0 = x + w(28, 22)
                end = extent([d[1]])[1]
                start = x0 if start is None else start
                c.append(d[0])
            else:
                if n == "i" and start is not None:
                    c += d
                    left = extent([d[0]])[0]
                    c.append(rect(start, y - b, left + m.s * 0.6, y, bl=r))
                    start = None
                    continue
                c += d
                if start is not None:
                    c.append(rect(start, y - b, end, y, tr=r, bl=r))
                    start = None
        if start is not None:
            c.append(rect(start, y - b, end, y, tr=r, bl=r))
        return c, None, adv

    return f


def T_():
    return w(20, 14)


LIGA = {
    "f_i": ("fi", "ﬁ"),
    "f_f": ("ff", "ﬀ"),
    "f_f_i": ("ffi", "ﬃ"),
    "f_f_l": ("ffl", "ﬄ"),
    "t_t": ("tt", None),
    "f_t": ("ft", None),
}
for _n, (_s, _c) in LIGA.items():
    glyph(_n, _c)(crossbar(_s, T_))


@glyph("f_l", "ﬂ")
def _(m):
    parts, adv = line_up(m, "fl", 0)
    return parts[0][0] + parts[1][0], None, adv


# ---- title joins ---------------------------------------------------------------


@glyph("T_T")
def _(m):
    parts, adv = line_up(m, "TT", w(70, 66))
    (a, _), (b, _) = parts
    x0, x1 = extent(a)[0], extent(b)[1]
    B = m.B
    return [a[1], b[1], rect(x0, m.H - B, x1, m.H, bl=m.R * B, tr=m.R * B)], None, adv


@glyph("E_L")
def _(m):
    """One base under both, L rising straight out of it."""
    parts, adv = line_up(m, "EL", w(30, 22))
    (a, _), (b, _) = parts
    x0 = extent(a)[1]
    left = extent(b)[0]
    return (
        a + b + [rect(x0 - w(100, 130), 0, left + w(212, 250), m.B), rect(left, 0, left + m.V, m.H * 0.5)],
        None,
        adv,
    )


@glyph("S_T")
def _(m):
    """The top of S runs straight into the bar of T."""
    parts, adv = line_up(m, "ST", w(40, 34))
    (a, _), (b, _) = parts
    x0, x1 = extent(a)
    t0, t1 = extent(b)
    W, B = x1 - x0, m.B
    c = ess(m, W, m.H, m.V * 0.98, B, w(94, 142), -17, lead=t1 - x0)
    return shift([c], x0) + [b[1]], None, adv


@glyph("O_O")
def _(m):
    """Two rounds sharing one wall."""
    a, adv = seat("O", m)
    x0, x1 = extent(a)
    step = x1 - x0 - m.V * 1.03
    return a + shift(a, step), None, adv + step


@glyph("K_E_L_F_I")
def _(m):
    """The name as one drawing: E and L share a base, I stands clear of F."""
    out, x = [], 0
    for name, after in (("K", w(-26, -22)), ("E_L", w(-34, -28)), ("F", w(-12, -8)), ("I", 0)):
        c, adv = seat(name, m)
        out += shift(c, x)
        x += adv + after
    return out, None, x


TITLE = ["K_E_L_F_I", "T_T", "E_L", "S_T", "O_O"]
