"""Letters A to Z, drawn once per weight and size from shared parameters."""

from dataclasses import dataclass, field, replace

from geom import Path, Spine, clip, cut, line_spine, mid, poly, union, wrap


TIP = 0.55  # outer serifs of the diagonals are shorter, so that two of them can stand close
TOP = 0.42  # and those of V, W and Y shorter still


@dataclass
class Style:
    H: float  # letter height
    stem: float  # heavy vertical
    round: float  # heavy curve at its widest
    thin: float  # bars and thin curves
    hair: float  # thin upright and thin diagonal, measured across
    over: float  # overshoot
    serif: float  # serif reach past the stem
    tip: float  # height of the serif's end
    flare: float  # height over which a stem opens into its serif
    cup: float  # hollow of heads and feet
    beak: float  # length of a hanging terminal
    inlay: str  # "full", "leaf" or "none"
    knop: bool  # swelling at the middle of a crossbar
    width: dict = field(default_factory=dict)
    leaf: tuple = (15, 62)  # half width and half height of the single leaf
    chan: float = 15  # half width of a spear
    jewel: tuple = (18, 72)  # half width and half height of the stone
    setting: tuple = (41, 118)  # half width and half height of the cut around it
    band: tuple = (26, 11.5)  # half length and half height of the collars
    collar: float = 17  # metal left between the parts of the inlay

    @property
    def ornate(self):
        return self.inlay == "full"


CAP_W = dict(
    A=790,
    B=655,
    C=690,
    D=700,
    E=560,
    F=540,
    G=735,
    H=790,
    I=268,
    J=440,
    K=760,
    L=545,
    M=940,
    N=790,
    O=770,
    P=650,
    Q=770,
    R=720,
    S=580,
    T=664,
    U=745,
    V=770,
    W=1066,
    X=760,
    Y=740,
    Z=640,
)
SMALL_W = dict(
    A=590,
    B=490,
    C=516,
    D=525,
    E=425,
    F=408,
    G=550,
    H=590,
    I=204,
    J=332,
    K=565,
    L=410,
    M=705,
    N=590,
    O=575,
    P=488,
    Q=575,
    R=540,
    S=436,
    T=498,
    U=560,
    V=577,
    W=800,
    X=570,
    Y=556,
    Z=482,
)
CAP = Style(
    H=700,
    stem=168,
    round=178,
    thin=58,
    hair=72,
    over=12,
    serif=50,
    tip=20,
    flare=205,
    cup=8,
    beak=168,
    inlay="full",
    knop=True,
    width=CAP_W,
)
SMALL = Style(
    H=510,
    stem=124,
    round=131,
    thin=50,
    hair=60,
    over=10,
    serif=40,
    tip=18,
    flare=145,
    cup=6,
    beak=122,
    inlay="leaf",
    knop=False,
    width=SMALL_W,
)
TEXT_CAP = replace(
    CAP,
    stem=160,
    round=168,
    thin=76,
    hair=90,
    serif=52,
    tip=30,
    beak=176,
    inlay="leaf",
    leaf=(16, 104),
)
TEXT_SMALL = replace(
    SMALL,
    stem=128,
    round=135,
    thin=66,
    hair=76,
    serif=42,
    tip=27,
    beak=130,
    inlay="leaf",
    leaf=(11.5, 46),
)


# ---- parts ------------------------------------------------------------------


def stroke(P, xb, xt, w, y0=0, y1=None, bl=0, br=0, tl=0, tr=0, w1=None):
    """Upright or leaning stroke. xb/xt: centre at bottom/top; bl.. serif reach at each corner."""
    y1 = P.H if y1 is None else y1
    h, F, T = w / 2, min(P.flare, y1 - y0), P.tip
    p = Path(-h - bl, y0)
    f = 0.3 * (h + (bl + br) / 2)
    if bl and br:
        c = P.cup
        m = (br - bl) / 2
        p.curve(-h - bl + f, y0 + c * 0.7, m - f, y0 + c, m, y0 + c)
        p.curve(m + f, y0 + c, h + br - f, y0 + c * 0.7, h + br, y0)
    else:
        p.line(h + br, y0)

    def corner(sx, y, up, reach, leaving):
        """Serif corner on side sx (+1 right); the side runs in the direction `up` from y."""
        a = (sx * (h + reach), y + up * T)
        c1 = (sx * (h + reach * 0.42), y + up * (T + F * 0.13))
        c2 = (sx * h, y + up * F * 0.5)
        b = (sx * h, y + up * F)
        if leaving:
            p.line(*a).curve(*c1, *c2, *b)
        else:
            p.line(*b).curve(*c2, *c1, *a).line(sx * (h + reach), y)

    if br:
        corner(1, y0, 1, br, True)
    if tr:
        corner(1, y1, -1, tr, False)
    else:
        p.line(h, y1)
    f = 0.3 * (h + (tl + tr) / 2)
    if tl and tr:
        c = P.cup
        m = (tr - tl) / 2
        p.curve(h + tr - f, y1 - c * 0.7, m + f, y1 - c, m, y1 - c)
        p.curve(m - f, y1 - c, -h - tl + f, y1 - c * 0.7, -h - tl, y1)
    else:
        p.line(-h - tl, y1)
    if tl:
        corner(-1, y1, -1, tl, True)
    if bl:
        corner(-1, y0, 1, bl, False)
    k = (xt - xb) / (y1 - y0)

    def lean(x, y):
        # serif ends stay upright: the slant starts above the tip
        v = (
            y0
            if abs(x) > h + 0.5 and y <= y0 + T + 0.01
            else y1
            if abs(x) > h + 0.5 and y >= y1 - T - 0.01
            else y
        )
        return (x + xb + (v - y0) * k, y)

    return p.map(lean)


def hollow(body, P, x0, x1, y, up=True, depth=None):
    """Scoop a shallow hollow out of a flat head (up) or foot between x0 and x1."""
    c = P.cup if depth is None else depth
    sg = 1 if up else -1
    m, f = (x0 + x1) / 2, 0.3 * (x1 - x0) / 2
    d = y - sg * c
    p = Path(x0, y).curve(x0 + f, y - sg * c * 0.7, m - f, d, m, d)
    p.curve(m + f, d, x1 - f, y - sg * c * 0.7, x1, y)
    return cut(body, p.line(x1, y + sg * 20).line(x0, y + sg * 20))


def dish(body, P, x1, y, up=True):
    """Let a flat head or foot rise only at the serif on its left; it is level again at x1."""
    sg = 1 if up else -1
    d = y - sg * P.cup * 0.7
    p = Path(0, y).curve(x1 * 0.25, y - sg * P.cup * 0.5, x1 * 0.55, d, x1, d)
    return cut(body, p.line(x1, y + sg * 20).line(0, y + sg * 20))


def edge(nodes, k=0.565):
    """Smooth edge through extremes. A node is (x, y, "h" or "v"[, k arriving, k leaving])."""
    out = []
    for a, b in zip(nodes, nodes[1:]):
        ka = a[4] if len(a) > 4 else k
        kb = b[3] if len(b) > 3 else k
        dx, dy = b[0] - a[0], b[1] - a[1]
        c1 = (a[0] + ka * dx, a[1]) if a[2] == "h" else (a[0], a[1] + ka * dy)
        c2 = (b[0] - kb * dx, b[1]) if b[2] == "h" else (b[0], b[1] - kb * dy)
        out.append([a[:2], c1, c2, b[:2]])
    return out


def trace(p, cubics):
    for c in cubics:
        p.curve(*c[1], *c[2], *c[3])
    return p


def back(p, cubics):
    for c in reversed(cubics):
        p.curve(*c[2], *c[1], *c[0])
    return p


def beak(P, p, sx, sy, cx, icx, y, tx, ey, rev=False, t=None, u=None):
    """Spurred wedge that ends a thin curve, from the outer extreme (cx, y) to the inner one.

    sx, sy: the way the curve runs and the side it bulges to. tx: outer face. ey: its end."""
    t = P.thin if t is None else t
    u = P.H if u is None else u
    d, e = abs(tx - cx), y - sy * t - ey
    pts = [
        (cx, y),
        (cx + sx * min(0.09 * u, d * 0.3), y),
        (tx - sx * min(0.13 * u, d * 0.45), y - sy * 0.019 * u),
        (tx - sx * 0.05 * u, y - sy * 0.067 * u),
        (tx, y - sy * 0.022 * u),
        (tx + sx * 0.009 * u, ey),
        (tx - sx * P.tip * 0.8, ey),
        (tx - sx * 0.055 * u, ey + 0.65 * e),
        (icx + sx * min(0.15 * u, abs(tx - icx) * 0.45), y - sy * t),
        (icx, y - sy * t),
    ]
    if rev:
        p.curve(*pts[8], *pts[7], *pts[6]).line(*pts[5]).line(*pts[4]).line(*pts[3])
        return p.curve(*pts[2], *pts[1], *pts[0])
    p.curve(*pts[1], *pts[2], *pts[3]).line(*pts[4]).line(*pts[5]).line(*pts[6])
    return p.curve(*pts[7], *pts[8], *pts[9])


def arm(P, x0, x1, top, reach, lean=10):
    """Bar from x0 to x1 whose end opens into a beak. top: +1 beak hangs from the top edge."""
    t, H = P.thin, P.H
    r = H * 0.21
    p = Path(x0, 0).line(x1, 0)
    p.line(x1 + lean, reach - 2).line(x1 + lean - P.tip * 0.9, reach)
    p.curve(x1 - 30, t + (reach - t) * 0.42, x1 - r * 0.42, t, x1 - r, t).line(x0, t)
    return p.map(lambda x, y: (x, H - y)) if top else p


def bar(P, x0, x1, y, knop=True):
    """Crossbar centred on y with a small stone-shaped swelling at its middle."""
    t = P.thin / 2
    if not knop:
        return poly((x0, y - t), (x1, y - t), (x1, y + t), (x0, y + t))
    m = (x0 + x1) / 2
    k, r = t * 1.95, t * 2.3
    p = Path(x0, y - t).line(m - r, y - t)
    p.curve(m - r * 0.45, y - t, m - r * 0.25, y - k * 0.8, m, y - k)
    p.curve(m + r * 0.25, y - k * 0.8, m + r * 0.45, y - t, m + r, y - t)
    p.line(x1, y - t).line(x1, y + t).line(m + r, y + t)
    p.curve(m + r * 0.45, y + t, m + r * 0.25, y + k * 0.8, m, y + k)
    p.curve(m - r * 0.25, y + k * 0.8, m - r * 0.45, y + t, m - r, y + t)
    return p.line(x0, y + t)


# ---- the inlay --------------------------------------------------------------


def inlay(P, spine, lo, hi, stone=True):
    """Channel from arc length lo to hi, opening at 0 into a setting that holds a stone."""
    if not P.ornate:
        return [wrap(gem(*P.leaf), spine.eased(0.6))] if stone and P.inlay == "leaf" else []
    if not stone:
        m, r = (lo + hi) / 2, P.band[1]
        parts = [wrap(band(P, m), spine)]
        for sg, end in ((1, hi), (-1, lo)):
            parts.append(wrap(spear(P.chan, m + sg * (r + P.collar), end), spine))
        return parts
    w, z = P.jewel
    W, Z = P.setting
    still = spine.eased(0.45)
    marks = [cut(wrap(gem(W, Z), still), wrap(gem(w, z), still))]
    r = P.band[1]
    at = Z + P.collar + r
    for sg, end in ((1, hi), (-1, lo)):
        if r:
            marks.append(wrap(band(P, sg * at), spine))
        marks.append(wrap(spear(P.chan, sg * (at + r + P.collar), end), spine))
    return marks


def band(P, y):
    """Collar on the scepter: a small leaf lying across the stroke."""
    w, t = P.band
    p = Path(-w, y).curve(-w * 0.55, y - t * 0.8, -w * 0.3, y - t, 0, y - t)
    p.curve(w * 0.3, y - t, w * 0.55, y - t * 0.8, w, y)
    p.curve(w * 0.55, y + t * 0.8, w * 0.3, y + t, 0, y + t)
    return p.curve(-w * 0.3, y + t, -w * 0.55, y + t * 0.8, -w, y)


SMOOTH = 2.0  # the inlay may leave its exact path by this much to stay one curve a side


def spear(w, y0, y1):
    """Drop with a round head at y0 that runs out to a point at y1."""
    d = y1 - y0
    b = w * 1.25 * (1 if d > 0 else -1)
    e = d - b
    p = Path(0, y0).curve(w * 0.6, y0, w, y0 + b * 0.45, w, y0 + b)
    p.curve(w, y0 + b + e * 0.4, w * 0.45, y0 + b + e * 0.7, 0, y1)
    p.curve(-w * 0.45, y0 + b + e * 0.7, -w, y0 + b + e * 0.4, -w, y0 + b)
    p.curve(-w, y0 + b * 0.45, -w * 0.6, y0, 0, y0)
    p.tol = SMOOTH
    return p


def leaf(w, h):
    return gem(w, h)


def gem(w, h):
    """Long stone: two crisp points joined by one smooth curve on each side."""
    x, y = w * 4 / 3, h * 0.4
    p = Path(0, -h).curve(x, -y, x, y, 0, h).curve(-x, y, -x, -y, 0, -h)
    p.tol = SMOOTH
    return p


def upright(P, xb, xt, stone=True, margin=None, y0=0, y1=None):
    """Inlay for a straight stroke between y0 and y1."""
    y1 = P.H if y1 is None else y1
    m = P.H * 0.068 if margin is None else margin
    k = (xt - xb) / (y1 - y0)

    def x(y):
        return xb + (y - y0) * k

    sp = line_spine(x(y0 + m), y0 + m, x(y1 - m), y1 - m, (x(P.H / 2), P.H / 2) if stone else None)
    return inlay(P, sp, sp.lo, sp.hi, stone)


# ---- letters ----------------------------------------------------------------


def I(P):
    c = P.serif + P.stem / 2
    s = P.serif
    return stroke(P, c, c, P.stem, bl=s, br=s, tl=s, tr=s), [upright(P, c, c)]


def H(P):
    s = P.serif
    a = s + P.stem / 2
    b = P.width["H"] - a
    i = s * 0.86
    body = union(
        stroke(P, a, a, P.stem, bl=s, br=i, tl=s, tr=i),
        stroke(P, b, b, P.stem, bl=i, br=s, tl=i, tr=s),
        bar(P, a, b, P.H * 0.5, P.knop),
    )
    return body, [upright(P, a, a), upright(P, b, b)]


def E(P):
    s, W, h = P.serif, P.width["E"], P.H
    a = s + P.stem / 2
    x = a + P.stem / 2
    m = arm_mid(P, a, x + (W - x) * 0.66, h * 0.52)
    body = union(
        stroke(P, a, a, P.stem, bl=s, tl=s),
        arm(P, a, W - 26, True, P.beak),
        arm(P, a, W - 6, False, P.beak * 1.12, lean=14),
        m,
    )
    body = hollow(hollow(body, P, 0, W - 26, h), P, 0, W - 6, 0, False)
    return body, [upright(P, a, a)]


def arm_mid(P, x0, x1, y):
    t, r = P.thin / 2, P.H * 0.105
    p = Path(x0, y - t).line(x1 - r * 1.1, y - t)
    p.curve(x1 - r * 0.45, y - t, x1 - P.tip - 4, y - r * 0.55, x1 - P.tip * 0.8, y - r)
    p.line(x1, y - r).line(x1, y + r).line(x1 - P.tip * 0.8, y + r)
    p.curve(x1 - P.tip - 4, y + r * 0.55, x1 - r * 0.45, y + t, x1 - r * 1.1, y + t)
    return p.line(x0, y + t)


def bowl(P, x0, xa, W, y0, y1, heavy, k=0.6):
    """Right-hand bowl. Returns (ring, medial cubics bottom to top)."""
    t, m = P.thin, (y0 + y1) / 2
    hv = (y1 - y0) / 2

    def edge(xa, X, lo, hi):
        v = (hi - lo) / 2
        up = [(X, m), (X, m + v * k), (xa + (X - xa) * k, hi), (xa, hi)]
        dn = [(xa, lo), (xa + (X - xa) * k, lo), (X, m - v * k), (X, m)]
        return dn, up

    o = edge(xa, W, y0, y1)
    i = edge(xa, W - heavy, y0 + t, y1 - t)

    def closed(e, lo, hi):
        p = Path(x0, lo).line(*e[0][0]).curve(*e[0][1], *e[0][2], *e[0][3])
        return p.curve(*e[1][1], *e[1][2], *e[1][3]).line(x0, hi)

    ring = cut(closed(o, y0, y1), closed(i, y0 + t, y1 - t))
    assert hv > t
    return ring, [mid(o[0], i[0]), mid(o[1], i[1])]


def D(P):
    s, W, h = P.serif, P.width["D"], P.H
    a = s + P.stem / 2
    g = P.cup * 0.7
    ring, m = bowl(P, a, a + (W - a) * 0.36, W, g, h - g, P.round)
    body = union(stroke(P, a, a, P.stem, bl=s, tl=s), ring)
    x = a + P.stem / 2 + 1
    body = dish(dish(body, P, x, h), P, x, 0, False)
    sp = Spine(m, (W - P.round / 2, h / 2))
    r = h * 0.33
    return body, [upright(P, a, a), inlay(P, sp, -r, r, stone=False)]


def O(P):
    W, h, v = P.width["O"], P.H, P.over
    c, m = W / 2, h / 2

    def oval(rx, ry, kx, ky):
        q = [
            [(c, m - ry), (c + rx * kx, m - ry), (c + rx, m - ry * ky), (c + rx, m)],
            [(c + rx, m), (c + rx, m + ry * ky), (c + rx * kx, m + ry), (c, m + ry)],
            [(c, m + ry), (c - rx * kx, m + ry), (c - rx, m + ry * ky), (c - rx, m)],
            [(c - rx, m), (c - rx, m - ry * ky), (c - rx * kx, m - ry), (c, m - ry)],
        ]
        p = Path(*q[0][0])
        for s in q:
            p.curve(*s[1], *s[2], *s[3])
        return p, q

    o, oq = oval(c, m + v, 0.565, 0.565)
    i, iq = oval(c - P.round, m + v - P.thin, 0.57, 0.6)
    r = h * 0.445
    right = Spine([mid(oq[0], iq[0]), mid(oq[1], iq[1])], (W - P.round / 2, m))
    left = Spine([mid(oq[2], iq[2]), mid(oq[3], iq[3])], (P.round / 2, m))
    return cut(o, i), [inlay(P, right, -r, r), inlay(P, left, -r, r)]


def G(P):
    W, h, v, t, b = P.width["G"], P.H, P.over, P.thin, P.round
    m = h / 2
    st = P.stem * 0.75
    xr = W - P.serif * 0.8  # right side of the short stem
    xl = xr - st
    cx = W * 0.53
    tx = xr - 14  # upper terminal
    top, bot = h + v, -v
    o1 = [(cx, top), (cx * 0.44, top), (0, m + (m + v) * 0.55), (0, m)]
    o2 = [(0, m), (0, m - (m + v) * 0.55), (cx * 0.44, bot), (cx, bot)]
    icx = cx + b * 0.13
    i1 = [(icx, top - t), (b + (icx - b) * 0.42, top - t), (b, m + (m - t) * 0.6), (b, m)]
    i2 = [(b, m), (b, m - (m - t) * 0.6), (b + (icx - b) * 0.42, bot + t), (icx, bot + t)]
    p = Path(tx, h * 0.995)
    nx, ny = tx - h * 0.05, h * 0.95
    p.line(nx, ny).curve(nx - h * 0.09, h * 0.998, cx + h * 0.11, top, *o1[0])
    p.curve(*o1[1], *o1[2], *o1[3]).curve(*o2[1], *o2[2], *o2[3])
    p.curve(cx + h * 0.21, bot, xr, h * 0.02, xr, h * 0.2)
    p.line(xr, h * 0.3).line(xl, h * 0.3).line(xl, h * 0.2)
    p.curve(xl, h * 0.1, icx + h * 0.09, bot + t, *i2[3])
    p.curve(*i2[2], *i2[1], *i2[0]).curve(*i1[2], *i1[1], *i1[0])
    ey = h * 0.665
    p.curve(icx + h * 0.15, top - t, tx - h * 0.055, h * 0.84, tx - P.tip * 0.8, ey)
    p.line(tx + 6, ey)
    cxs = (xl + xr) / 2
    S = P.serif * 0.8
    post = stroke(P, cxs, cxs, st, y0=h * 0.2, y1=h * 0.45, tl=S * 1.15, tr=S * 0.8)
    sp = Spine([mid(o1, i1), mid(o2, i2)], (b / 2, m))
    r = h * 0.445
    marks = [inlay(P, sp, -r, r)]
    if P.ornate:
        q = line_spine(cxs, h * 0.08, cxs, h * 0.385)
        marks.append(wrap(spear(P.chan * 0.85, q.hi, q.lo), q))
    return union(p, post), marks


def K(P):
    s, W, h = P.serif, P.width["K"], P.H
    a = s + P.stem / 2
    x = a + P.stem / 2
    i = s * 0.7
    # thin arm rising to the right
    ay = h * 0.2
    top = W - s * 1.35 - P.hair * 0.7
    slope = (top - x) / (h * 0.64)
    ax = x - h * 0.16 * slope
    arm_ = stroke(P, ax, top, P.hair * 1.22, y0=ay, tr=s * 1.15)
    arm_ = clip(arm_, poly((a, 0), (W + 99, 0), (W + 99, h), (a, h)))
    # heavy leg from the arm to the foot
    ly = h * 0.74
    lx = ax + (ly - ay) * slope
    wl = P.stem * 1.12
    foot = W - s * 0.5 - wl / 2
    leg = stroke(P, foot, lx - wl * 0.35, wl, y1=ly, bl=s * 0.4, br=s * TIP)
    under = poly(
        (ax, ay),
        (top, h),
        (W + 200, h),
        (W + 200, -50),
        (x, -50),
        (x, ay),
    )
    leg = clip(leg, under)
    arm_ = hollow(
        arm_, P, top - P.hair * 0.61, top + P.hair * 0.61 + s * 1.15, h, depth=P.cup * 0.8
    )
    body = union(stroke(P, a, a, P.stem, bl=s, br=i, tl=s, tr=i), arm_, leg)
    marks = [upright(P, a, a)]
    if P.ornate:
        marks.append(slot(P, foot, 0, lx - wl * 0.35, ly, 0.09, 0.72))
    return body, marks


def slot(P, xb, yb, xt, yt, f0, f1):
    """Plain channel on a leaning stroke, between fractions f0 and f1 of its length."""
    a = (xb + (xt - xb) * f0, yb + (yt - yb) * f0)
    b = (xb + (xt - xb) * f1, yb + (yt - yb) * f1)
    sp = line_spine(*a, *b)
    return inlay(P, sp, sp.lo, sp.hi, stone=False)


def R(P):
    s, W, h = P.serif, P.width["R"], P.H
    a = s + P.stem / 2
    x = a + P.stem / 2
    yj = h * 0.44
    bw = W * 0.86
    ring, m = bowl(
        P, a, a + (bw - a) * 0.42, bw, yj, h - P.cup * 0.7, P.round * (0.9 if P.ornate else 0.97)
    )
    wl = P.stem * 1.14
    foot = W - s * 0.6 - wl / 2 - 4
    xt = x + (bw - x) * 0.42
    leg = stroke(P, foot, xt, wl, y1=yj + P.thin * 0.6, bl=s * 0.4, br=s * 0.4)
    body = union(stroke(P, a, a, P.stem, bl=s, br=s * 0.7, tl=s), ring, leg)
    body = dish(body, P, a + P.stem / 2 + 1, h)
    marks = [upright(P, a, a)]
    if P.ornate:
        sp = Spine(m, (bw - P.round * 0.48, (yj + h) / 2))
        marks.append(wrap(leaf(P.chan * 0.85, h * 0.15), sp))
        marks.append(slot(P, foot, 0, xt, yj, 0.14, 0.86))
    return body, marks


def A(P):
    s, W, h = P.serif, P.width["A"], P.H
    wr, wl = P.stem * 1.1, P.hair * 1.1
    top = h + P.over * 0.6
    xr, xl = W - s - wr / 2, s + wl / 2
    ar = W * 0.555  # right corner of the apex
    al = ar - max(P.stem * 0.5, wl)  # left corner
    right = stroke(P, xr, ar - wr / 2, wr, y1=top, bl=s * 0.55, br=s * TIP)
    left = stroke(P, xl, al + wl / 2, wl, y1=top, bl=s * TIP, br=s * 0.55)
    k = (al + wl / 2 - xl) / top
    right = clip(right, poly((xl, 0), (al + wl / 2, top), (W + 50, top), (W + 50, 0)))
    y = h * 0.25
    body = union(
        right,
        left,
        bar(
            P,
            xl + y * k - wl * 0.25,
            xr - y * (xr - ar + wr / 2) / top - (wr - wl) / 2 + wl * 0.25,
            y,
            P.knop,
        ),
    )
    body = hollow(body, P, al, ar, top, depth=P.cup * 0.6)
    if not P.ornate:
        y0, y1 = h * 0.38, h * 0.74
        lean = (ar - wr / 2 - xr) / top
        return body, inlay(P, line_spine(xr + y0 * lean, y0, xr + y1 * lean, y1), 0, 0)
    return body, [upright(P, xr, ar - wr / 2, y1=top, margin=h * 0.085)]


def N(P):
    s, W, h = P.serif, P.width["N"], P.H
    t = P.hair
    l, r = s + t / 2, W - s - t / 2
    wd = P.stem * 1.2
    v = P.over
    edge_ = r + t / 2
    x0, x1 = l - t / 2 + wd / 2, edge_ - t * 0.75 + wd / 2
    diag = stroke(P, x1, x0, wd, y0=-v)
    diag = clip(diag, poly((-50, -v), (edge_, -v), (edge_, h), (-50, h)))
    body = union(
        stroke(P, l, l, t, bl=s, br=s, tl=s),
        stroke(P, r, r, t, y0=h * 0.12, tl=s, tr=s),
        diag,
    )
    body = hollow(body, P, 0, l - t / 2 + wd, h)
    body = hollow(body, P, edge_ - t * 0.75, edge_, -v, False, P.cup * 0.5)
    return body, [upright(P, x1, x0, margin=h * 0.12)]


def M(P):
    s, W, h = P.serif, P.width["M"], P.H
    t, w = P.hair, P.stem
    l, r = s + t / 2, W - s - w / 2
    v = W * 0.485
    wd = w * 1.1
    x0 = l - t / 2 + wd / 2
    y0 = -P.over
    u0, u1 = v - wd / 2 + max(w * 0.42, t) - t / 2, r - w / 2 + t / 2
    diag = clip(stroke(P, v, x0, wd, y0=y0), poly((-50, y0), (u0, y0), (u1, h), (-50, h)))
    body = union(
        stroke(P, l, l, t, bl=s, br=s, tl=s),
        stroke(P, r, r, w, bl=s * 0.9, br=s, tr=s),
        diag,
        stroke(P, u0, u1, t, y0=y0),
    )
    body = hollow(body, P, 0, l - t / 2 + wd, h)
    body = hollow(body, P, u1 - t / 2, W, h)
    body = hollow(body, P, v - wd / 2, u0 + t / 2, y0, False, P.cup * 0.6)
    return body, [upright(P, v, x0, stone=False, margin=h * 0.11), upright(P, r, r)]


def S(P):
    W, h, v, t = P.width["S"], P.H, P.over, P.thin
    b = P.round * 0.97
    m = h / 2
    # lower edge of the spine, from the upper left extreme to the lower inner extreme
    xl, xr = 14, W
    yu, yl = h * 0.735, h * 0.262
    ti, bi = xl + b * 0.96, xr - b * 1.02  # inner extremes of the two counters
    lo = [(xl, yu), (xl, yu - h * 0.365), (bi, yl + h * 0.195), (bi, yl)]
    hi = [(ti, yu), (ti, yu - h * 0.195), (xr, yl + h * 0.365), (xr, yl)]
    ct, cb = W * 0.47, W * 0.5
    top, bot = h + v, -v
    ot = [(ct, top), (ct * 0.42, top), (xl, yu + (top - yu) * 0.55), (xl, yu)]
    it = [
        (ct + 14, top - t),
        (ti + (ct - ti) * 0.45, top - t),
        (ti, yu + (top - t - yu) * 0.55),
        (ti, yu),
    ]
    ob = [(xr, yl), (xr, yl - (yl - bot) * 0.55), (xr - (xr - cb) * 0.42, bot), (cb, bot)]
    ib = [
        (bi, yl),
        (bi, yl - (yl - bot - t) * 0.55),
        (cb + (bi - cb) * 0.55, bot + t),
        (cb - 14, bot + t),
    ]
    tx, bx = W * 0.93, 0
    p = Path(tx, h * 0.995).line(tx - h * 0.05, h * 0.95)
    p.curve(tx - h * 0.13, h * 0.998, ct + h * 0.09, top, *ot[0]).curve(*ot[1], *ot[2], *ot[3])
    p.curve(*lo[1], *lo[2], *lo[3]).curve(*ib[1], *ib[2], *ib[3])
    p.curve(cb - h * 0.16, bot + t, bx + h * 0.055, h * 0.15, bx + P.tip * 0.8, h * 0.325)
    p.line(bx - 6, h * 0.325).line(bx, h * 0.005).line(bx + h * 0.05, h * 0.05)
    p.curve(bx + h * 0.13, h * 0.002, cb - h * 0.1, bot, *ob[3]).curve(*ob[2], *ob[1], *ob[0])
    p.curve(*hi[2], *hi[1], *hi[0]).curve(*it[2], *it[1], *it[0])
    p.curve(ct + h * 0.15, top - t, tx - h * 0.055, h * 0.85, tx - P.tip * 0.8, h * 0.69)
    p.line(tx + 6, h * 0.69)
    sp = Spine([mid(ot, it), mid(lo, hi), mid(ob, ib)], ((lo[0][0] + hi[3][0]) / 2, m))
    r = h * 0.57
    return union(p), [inlay(P, sp, -r, r)]


def B(P):
    s, W, h, t = P.serif, P.width["B"], P.H, P.thin
    a = s + P.stem / 2
    y = h * 0.535
    w2 = W * 0.92
    g, x = P.cup * 0.7, a + P.stem / 2 + 1
    f = a + (W - a) * 0.4
    up, m1 = bowl(
        P, a, a + (w2 - a) * 0.42, w2, y - t / 2, h - g, P.round * (0.87 if P.ornate else 0.94)
    )
    lo, m2 = bowl(P, a, f, W, g, y + t / 2, P.round * (0.93 if P.ornate else 1))
    body = union(stroke(P, a, a, P.stem, bl=s, tl=s), up, lo)
    body = dish(dish(body, P, x, h), P, x, 0, False)
    marks = [upright(P, a, a)]
    if P.ornate:
        for m, x, yy, q in ((m1, w2, (y + h) / 2, 0.115), (m2, W, y / 2, 0.14)):
            marks.append(wrap(leaf(P.chan * 0.85, h * q), Spine(m, (x - P.round * 0.48, yy))))
    return body, marks


def C(P):
    W, h, v, t, b = P.width["C"], P.H, P.over, P.thin, P.round
    m, cx = h / 2, W * 0.555
    ix = cx + b * 0.13
    o = edge([(cx, h + v, "h"), (0, m, "v"), (cx, -v, "h")])
    i = edge([(ix, h + v - t, "h"), (b, m, "v"), (ix, t - v, "h")], 0.59)
    p = trace(Path(cx, h + v), o)
    beak(P, p, 1, -1, cx, ix, -v, W, h * 0.3)
    back(p, i)
    beak(P, p, 1, 1, cx, ix, h + v, W - h * 0.018, h * 0.675, rev=True)
    sp = Spine([mid(a, c) for a, c in zip(o, i)], (b / 2, m))
    r = h * 0.445
    return union(p), [inlay(P, sp, -r, r)]


def F(P):
    s, W, h = P.serif, P.width["F"], P.H
    a = s + P.stem / 2
    x = a + P.stem / 2
    body = union(
        stroke(P, a, a, P.stem, bl=s, br=s, tl=s),
        arm(P, a, W - 10, True, P.beak * 1.08),
        arm_mid(P, a, x + (W - x) * 0.72, h * 0.49),
    )
    return hollow(body, P, 0, W - 10, h), [upright(P, a, a)]


def J(P):
    s, W, h, v, t = P.serif, P.width["J"], P.H, P.over, P.thin
    xr = W - s
    xl = xr - P.stem
    c = (xl + xr) / 2
    y, cx = h * 0.34, W * 0.42
    ix = cx - P.stem * 0.08
    o = edge([(xr, y, "v"), (cx, -v, "h")], 0.6)
    i = edge([(xl, y, "v"), (ix, t - v, "h")], 0.62)
    p = trace(Path(xr, y), o)
    beak(P, p, -1, -1, cx, ix, -v, 0, h * 0.27)
    back(p, i)
    body = union(stroke(P, c, c, P.stem, y0=y, tl=s, tr=s), p.line(xl, y + 2).line(xr, y + 2))
    head = [(c, h), (c, h - 90), (c, y + 90), (c, y)]
    sp = Spine([head, mid(o[0], i[0])], (c, h / 2))
    return body, [inlay(P, sp, -h * 0.42, h * 0.432)]


def L(P):
    s, W = P.serif, P.width["L"]
    a = s + P.stem / 2
    body = union(
        stroke(P, a, a, P.stem, bl=s, tl=s, tr=s), arm(P, a, W - 14, False, P.beak * 1.2, lean=14)
    )
    return hollow(body, P, 0, W - 14, 0, False), [upright(P, a, a)]


def P_(P):
    s, W, h = P.serif, P.width["P"], P.H
    a = s + P.stem / 2
    y = h * 0.4
    f = a + (W - a) * 0.42
    ring, m = bowl(P, a, f, W, y, h - P.cup * 0.7, P.round * (0.93 if P.ornate else 1))
    body = union(stroke(P, a, a, P.stem, bl=s, br=s, tl=s), ring)
    body = dish(body, P, a + P.stem / 2 + 1, h)
    marks = [upright(P, a, a)]
    if P.ornate:
        sp = Spine(m, (W - P.round * 0.5, (y + h) / 2))
        marks.append(wrap(leaf(P.chan * 0.85, h * 0.16), sp))
    return body, marks


def Q(P):
    body, marks = O(P)
    W, h = P.width["Q"], P.H
    g = P.thin / 58 * 0.5 + 0.5  # sturdier in the text style

    def pt(x, y):
        return (W * x, h * y)

    v = -P.over / h
    p = Path(*pt(0.5, v)).line(*pt(0.5, 0.06))
    p.curve(*pt(0.6, 0.06), *pt(0.69, -0.02), *pt(0.775, -0.085))
    p.curve(*pt(0.86, -0.15), *pt(0.95, -0.165), *pt(1.04, -0.12 + 0.01 * g))
    p.curve(*pt(0.985, -0.215), *pt(0.86, -0.264 * g), *pt(0.75, -0.2 * g))
    p.curve(*pt(0.655, -0.145 * g), *pt(0.6, v), *pt(0.5, v))
    return union(body, p), marks


def T(P):
    s, W, h = P.serif, P.width["T"], P.H
    c = W / 2
    right = arm(P, c, W - 8, True, P.beak * 0.86, lean=8)
    left = right.map(lambda x, y: (W - x, y))
    body = union(stroke(P, c, c, P.stem, bl=s, br=s), right, left)
    return hollow(body, P, 8, W - 8, h), [upright(P, c, c)]


def U(P):
    s, W, h, v, t = P.serif, P.width["U"], P.H, P.over, P.thin
    y = h * 0.38
    x0, x1 = s, W - s
    a, b = x0 + P.stem, x1 - P.hair
    cx = W * 0.515
    ix = cx + P.stem * 0.12
    o = edge([(x0, y, "v"), (cx, -v, "h"), (x1, y, "v")], 0.6)
    i = edge([(a, y, "v"), (ix, t * 1.12 - v, "h"), (b, y, "v")], 0.6)
    p = back(trace(Path(x0, y), o).line(b, y), i).line(x0, y)
    c = (x0 + a) / 2
    body = union(
        p,
        stroke(P, c, c, P.stem, y0=y - 1, tl=s, tr=s),
        stroke(P, (b + x1) / 2, (b + x1) / 2, P.hair, y0=y - 1, tl=s, tr=s),
    )
    head = [(c, h), (c, h - 90), (c, y + 90), (c, y)]
    sp = Spine([head, mid(o[0], i[0])], (c, h / 2))
    return body, [inlay(P, sp, -h * 0.432, h * 0.43)]


def V(P):
    s, W, h = P.serif, P.width["V"], P.H
    wl, wr = P.stem * 1.1, P.hair * 1.1
    bot = -P.over * 0.6
    f = max(P.stem * 0.48, wr)
    vl = W * 0.445
    x0, x1 = s + wl / 2, W - s - wr / 2
    u0 = vl + f - wr / 2
    heavy = stroke(P, vl + wl / 2, x0, wl, y0=bot, tl=s * TOP, tr=s * 0.85)
    heavy = clip(heavy, poly((-50, bot), (u0, bot), (x1, h), (-50, h)))
    body = union(heavy, stroke(P, u0, x1, wr, y0=bot, tl=s * 0.85, tr=s * TOP))
    body = hollow(body, P, vl, vl + f, bot, False, P.cup * 0.6)
    if not P.ornate:
        k = (vl + wl / 2 - x0) / (bot - h)
        ya, yb = h * 0.32, h * 0.68
        return body, [inlay(P, line_spine(x0 + (ya - h) * k, ya, x0 + (yb - h) * k, yb), 0, 0)]
    return body, [upright(P, vl + wl / 2, x0, y0=bot, margin=h * 0.085)]


def W_(P):
    s, W, h = P.serif, P.width["W"], P.H
    wd, t = P.stem * 1.06, P.hair * 1.05
    f = max(P.stem * 0.44, t)
    bot, top = -P.over * 0.6, h + P.over * 0.4
    d = (W - 2 * s - 3 * f + t + wd) / 4
    b1 = s + d
    a1 = b1 + f - t + d
    b2 = a1 + f - wd + d
    r1, r0 = a1 + t / 2, b1 + f - t / 2
    q0, q1 = b2 + f - t / 2, W - s - t / 2
    big = 2 * W
    h1 = stroke(P, b1 + wd / 2, s + wd / 2, wd, y0=bot, tl=s * TOP, tr=s * 0.8)
    h1 = clip(h1, poly((-99, bot), (r0, bot), (r1, top), (-99, top)))
    h2 = stroke(P, b2 + wd / 2, a1 + f - wd / 2, wd, y0=bot, y1=top)
    h2 = clip(h2, poly((q0, bot), (q1, h), (q1, top), (r1, top), (r0, bot)))
    body = union(
        h1,
        stroke(P, r0, r1, t, y0=bot, y1=top),
        h2,
        stroke(P, q0, q1, t, y0=bot, tl=s * 0.85, tr=s * TOP),
    )
    assert big > 0
    for x in (b1, b2):
        body = hollow(body, P, x, x + f, bot, False, P.cup * 0.6)
    body = hollow(body, P, a1, a1 + f, top, True, P.cup * 0.6)
    m = h * 0.1
    return body, [
        upright(P, b1 + wd / 2, s + wd / 2, y0=bot, margin=m),
        upright(P, b2 + wd / 2, a1 + f - wd / 2, y0=bot, y1=top, margin=m),
    ]


def X(P):
    s, W, h = P.serif, P.width["X"], P.H
    wd, t = P.stem * 1.16, P.hair * 1.15
    e = W * 0.025  # the head is a little narrower than the foot
    x0, x1 = s * 0.8 + e + wd / 2, W - s * 0.9 - wd / 2
    u0, u1 = s + t / 2, W - s - e - t / 2
    body = union(
        stroke(P, x1, x0, wd, bl=s * 0.5, br=s * 0.65, tl=s * 0.6, tr=s * 0.8),
        stroke(P, u0, u1, t, bl=s * TIP, br=s * 0.85, tl=s * 0.85, tr=s * TIP),
    )
    return body, [upright(P, x1, x0, margin=h * 0.085)]


def Y(P):
    s, W, h = P.serif, P.width["Y"], P.H
    wd, t, st = P.stem * 1.12, P.hair * 1.1, P.stem
    c = W * 0.505
    y = h * 0.37
    x0, x1 = s + wd / 2, W - s - t / 2
    u = c + st / 2 - t / 2
    heavy = stroke(P, c - st / 2 + wd / 2, x0, wd, y0=y, tl=s * TOP, tr=s * 0.85)
    heavy = clip(heavy, poly((-50, y), (u, y), (x1, h), (-50, h)))
    body = union(
        heavy,
        stroke(P, u, x1, t, y0=y, tl=s * 0.85, tr=s * TOP),
        stroke(P, c, c, st, y1=y + 1, bl=s, br=s),
    )
    if not P.ornate:
        return body, [inlay(P, line_spine(c, h * 0.12, c, h * 0.4), 0, 0)]
    k = (x0 - (c - st / 2 + wd / 2)) / (h - y)
    r = P.band[1]
    y1 = h * 0.415
    ya = y1 + h * 0.055
    bx = c - st / 2 + wd / 2
    lean = line_spine(bx + (ya - y) * k, ya, x0 - k * h * 0.075, h * 0.925)
    foot = line_spine(c, y1 - r - P.collar, c, h * 0.068)
    mark = Spine([[(c, y1 - 90), (c, y1 - 30), (c, y1 + 30), (c, y1 + 90)]])
    return body, [
        wrap(spear(P.chan, lean.lo, lean.hi), lean),
        wrap(band(P, 0), mark),
        wrap(spear(P.chan, foot.lo, foot.hi), foot),
    ]


def Z(P):
    W, h = P.width["Z"], P.H
    wd = P.stem * 1.2
    head = arm(P, 60, W - 18, True, P.beak * 0.98).map(lambda x, y: (W - x, y))
    foot = arm(P, 60, W - 14, False, P.beak * 1.1, lean=14)
    x0, x1 = 6 + wd / 2, W - 16 - wd / 2
    diag = stroke(P, x0, x1, wd)
    body = union(head.map(lambda x, y: (x, y)), foot, diag)
    body = union(body, poly((W * 0.5, h - P.thin), (W - 16, h - P.thin), (W - 16, h), (W * 0.5, h)))
    body = union(body, poly((6, 0), (W * 0.5, 0), (W * 0.5, P.thin), (6, P.thin)))
    body = hollow(hollow(body, P, 18, W - 16, h), P, 6, W - 14, 0, False)
    return body, [upright(P, x0, x1, margin=h * 0.1)]


LETTERS = dict(
    A=A,
    B=B,
    C=C,
    D=D,
    E=E,
    F=F,
    G=G,
    H=H,
    I=I,
    J=J,
    K=K,
    L=L,
    M=M,
    N=N,
    O=O,
    P=P_,
    Q=Q,
    R=R,
    S=S,
    T=T,
    U=U,
    V=V,
    W=W_,
    X=X,
    Y=Y,
    Z=Z,
)
