"""A cut line along the middle of every stroke, like letters carved in stone.

LINES holds the strokes of each letter in hundredths of its box. A + marks an
end that meets another stroke; "o" starts a closed loop. Each piece is moved to
the true middle of its stroke in every weight.
"""

from itertools import pairwise

import numpy as np

import weights as W
from kit import UP, Glyph, back, cross, offset, polygon
from shapes import depth, room

LINES = {
    "A": "10,0 38,90 60,92 88,0; 22,30+ 78,30+",
    "B": "9,0 9,100; 9,93+ 80,94 81,56+; 9,50+ 82,51+; 80,50+ 91,37 86,8 9,5+",
    "C": "95,80 60,92 10,75 10,25 60,6 95,24",
    "D": "8,0 8,100; 8,93+ 45,94 92,72 88,20 45,5 8,6+",
    "E": "8,0 8,100; 8,92+ 100,93; 8,50+ 90,50; 8,7+ 100,8",
    "F": "8,0 8,100; 8,92+ 100,94; 8,48+ 86,52",
    "G": "90,82 55,93 9,75 9,25 52,6 90,20 88,46 55,50",
    "H": "10,0 10,100; 88,0 88,100; 10,50+ 88,50+",
    "I": "50,0 50,100",
    "J": "78,100 86,30 50,8 5,26",
    "K": "10,0 10,100; 14,37+ 90,100; 42,52+ 92,0",
    "L": "9,100 9,7 100,8",
    "M": "8,0 14,100; 92,0 86,100; 14,88+ 50,22 86,88+",
    "N": "8,0 8,100; 92,0 92,100; 8,92+ 92,8+",
    "O": "o46,92 90,70 87,6 20,6 8,68",
    "P": "9,0 9,100; 9,93+ 80,93 90,50 9,38+",
    "Q": "o45,93 92,78 90,32 62,20 28,20 8,68; 64,18+ 78,2",
    "R": "9,0 9,100; 9,93+ 65,94 90,80 88,48 9,38+; 34,46+ 92,0",
    "S": "97,88 32,92 20,60 86,50 82,16 60,6 3,12",
    "T": "0,93 100,95; 50,93+ 50,0",
    "U": "8,100 10,8 82,12 90,100",
    "V": "10,100 40,6 58,6 90,100",
    "W": "6,100 25,6 53,74 80,6 94,100",
    "X": "8,0 50,50 92,100; 8,100 50,50+; 50,50+ 92,0",
    "Y": "8,100 50,44 50,0; 92,100 50,44+",
    "Z": "3,94 92,94 8,6 100,6",
    "ampersand": "64,80 64,93 26,90 18,70 34,53 13,34 22,12 45,7 82,12 86,43+; 34,53+ 99,43",
    "question": "4,80 50,94 92,75 45,45 45,28",
    "exclam": "50,30 50,100",
    "a": "5,92 65,94 90,60 90,0; 90,48+ 18,45 8,20 22,4 90,28+",
    "b": "8,0 8,100; 8,68+ 68,72 93,56 85,6 8,6+",
    "c": "98,87 46,93 9,79 9,15 46,6 98,9",
    "d": "92,0 92,100; 92,68+ 35,63 10,20 60,5 92,8+",
    "e": "8,48+ 78,37 92,60 72,92 40,93 8,48 32,6 97,6",
    "f": "98,94 55,92 42,70 42,0; 0,68 42,68+; 42,68+ 100,68",
    "g": "88,92 92,30 70,6 10,14; 88,92+ 30,92 8,60 20,36 90,38+",
    "h": "8,0 8,100; 8,66+ 62,68 90,50 90,0",
    "i": "50,0 50,72",
    "j": "80,78 82,20 60,5 5,8",
    "k": "8,0 8,100; 8,30+ 92,70; 40,42+ 92,0",
    "l": "50,0 50,100",
    "m": "6,0 6,100; 6,92+ 28,93 49,84 49,0; 49,84+ 78,93 93,84 93,0",
    "n": "8,0 8,100; 8,92+ 60,93 90,70 90,0",
    "o": "o42,92 62,92 91,63 76,8 24,8 9,62",
    "p": "8,0 8,100; 8,92+ 45,93 92,75 85,38 8,32+",
    "q": "92,0 92,100; 92,93+ 48,94 9,79 9,35 92,37+",
    "r": "10,0 10,100; 10,90+ 88,90 95,62",
    "s": "97,90 35,92 25,58 85,50 82,15 60,6 3,12",
    "t": "45,0 45,100; 0,68 45,68+; 45,68+ 100,68",
    "u": "8,100 8,10 50,5 90,12 90,100",
    "v": "10,100 40,6 58,6 90,100",
    "w": "6,100 22,6 52,72 78,6 94,100",
    "x": "8,0 92,100; 8,100 50,50+; 50,50+ 92,0",
    "y": "8,100 14,40 88,42+; 92,100 88,22 55,4 5,10",
    "z": "3,92 90,92 10,7 100,7",
    "zero": "o25,94 78,94 90,75 88,6 14,6 10,20",
    "one": "5,90 62,93 62,0",
    "two": "5,84 50,94 90,72 85,52 14,20 14,8 97,6",
    "three": "5,88 55,93 88,82 82,56 34,53; 84,54+ 92,22 52,6 5,12",
    "four": "30,100 8,36 97,42; 72,65 72,40+; 72,40+ 72,0",
    "five": "97,95 25,93 18,56 65,60 90,45 88,20 50,6 5,10",
    "six": "90,98 45,88 10,50 12,18 45,5 88,10 90,42 10,46+",
    "seven": "0,93 92,93 40,0",
    "eight": "o25,93 80,93 84,54 20,54; 22,54+ 10,30 14,6 88,6 90,32 82,54+",
    "nine": "88,45+ 14,44 10,88 70,94 92,75 88,45 27,4",
}  # fmt: skip
WIDE = {100: 19, 400: 40, 900: 44}
END = {100: 30, 400: 62, 900: 70}  # solid stone past an open end
NEED = {100: 36, 400: 58, 900: 66}  # stone on both sides of a corner
GAP = {100: 34, 400: 50, 900: 54}  # from the middle of the line it meets


def middle(contours, a, b, m):
    """The true middle of the stroke between two rough points: (spot, way)."""
    u = W.unit(b - a)
    n = np.array([-u[1], u[0]])
    seen = []
    for t in np.linspace(0.15, 0.85, 11):
        p = a + (b - a) * t
        for step in (0, 20, -20, 40, -40, 60, -60, 80, -80):
            if room(contours, p + n * step) > 0:
                p = p + n * step
                break
        else:
            continue
        l, r = depth(contours, p, n), depth(contours, p, -n)
        seen.append((l + r, p + n * (l - r) / 2))
    if not seen:
        return a, u
    least = min(w for w, _ in seen)
    good = np.array([p for w, p in seen if w < least * 1.22 + 6])
    along = (good - a) @ u
    if len(good) > 2 and np.ptp(along) > 0.2 * np.hypot(*(b - a)):
        k, c = np.polyfit(along, (good - a) @ n, 1)
        if abs(k) < 0.35:
            return a + n * c, W.unit(u + n * k)
    return good.mean(0), u


def meet(p, u, q, v):
    k = cross(u, v)
    return p + u * cross(q - p, v) / k if abs(k) > 0.12 else None


def split(contours, x, a, b, w):
    """A corner cut across, so that enough stone stays all round the cut."""

    def back_to(end):
        u, far = W.unit(end - x), 0.47 * np.hypot(*(end - x))
        best = 0, x + u * 3
        for s in np.arange(3, min(far, 160), 4):
            now = min(room(contours, x + u * s), NEED[w])
            if now > best[0] + 0.5:
                best = now, x + u * s
        return best[1]

    return back_to(a), back_to(b)


def line(contours, points, ends, loop, w):
    """The corners of one cut and the ways its two ends run."""
    p = [np.array(q, float) for q in points]
    n = len(p)
    count = n if loop else n - 1
    axes = [middle(contours, p[i], p[(i + 1) % n], w) for i in range(count)]
    out = []
    for i in range(n):
        if loop or 0 < i < n - 1:
            x = meet(*axes[i - 1], *axes[i % count])
            x = p[i] if x is None or np.hypot(*(x - p[i])) > 130 else x
            out.append(x)
            continue
        s, u = axes[0] if i == 0 else axes[-1]
        u = -u if i == 0 else u
        at = s + u * ((p[i] - s) @ u)
        if ends[0 if i == 0 else 1]:
            out.append(at)
            continue
        inside = at - u * 90
        out.append(inside + u * (min(depth(contours, inside, u), 260) - END[w]))
    return out


def trimmed(end, before, others, w):
    """An end pulled back from the cut it would run into."""
    u = W.unit(end - before)
    far = np.hypot(*(end - before)) + UP[w] * 0.9
    best, turn = far, 1
    for spots, loop in others:
        for a, b in pairwise([*spots, spots[0]] if loop else spots):
            d = b - a
            k = cross(u, d)
            if abs(k) < 0.15 * np.hypot(*d):
                continue
            t = cross(a - before, d) / k
            z = cross(a - before, u) / k
            slack = 40 / np.hypot(*d)
            if far - 1.9 * UP[w] < t < best and t > 20 and -slack <= z <= 1 + slack:
                best, turn = t, abs(k) / np.hypot(*d)
    if best == far:
        return end - u * GAP[w]
    return before + u * (best - GAP[w] / max(turn, 0.4))


def moved(x, a, b, power=5):
    """Where a point of one weight lies in another, from the outline round it."""
    p = np.concatenate([[s[0] for s in c] for c in a[0]])
    q = np.concatenate([[s[0] for s in c] for c in b[0]])
    k = 1 / (np.hypot(*(p - x).T) + 6) ** power
    return x + ((q - p) * k[:, None]).sum(0) / k.sum()


def drawn(g, name, w):
    """The cuts: [(corners, loop, which ends meet another cut)]."""
    cs = g[w][0]
    x0, y0, x1, y1 = g.box(w)
    lines = []
    for part in LINES[name].split(";"):
        loop = part.strip()[0] == "o"
        words = part.strip().lstrip("o").split()
        pts = [
            (x0 + float(a) / 100 * (x1 - x0), y0 + float(b) / 100 * (y1 - y0))
            for a, b in (q.rstrip("+").split(",") for q in words)
        ]
        ends = "+" in words[0], "+" in words[-1]
        lines.append((line(cs, pts, ends, loop, w), loop, ends))
    now = []
    for k, (spots, loop, ends) in enumerate(lines):
        others = [z[:2] for m, z in enumerate(lines) if m != k]
        spots = list(spots)
        if ends[0] and not loop:
            spots[0] = trimmed(spots[0], spots[1], others, w)
        if ends[1] and not loop:
            spots[-1] = trimmed(spots[-1], spots[-2], others, w)
        now.append((spots, loop, ends))
    return now


def reach(contours, end, before, w):
    """An open end, as far from the end of its stroke as the others."""
    u = W.unit(end - before)
    back_ = min(60, 0.5 * np.hypot(*(end - before)))
    inside = end - u * back_
    return inside + u * (min(depth(contours, inside, u), 260) - END[w])


def carve(g, name):
    """The letter with its lines cut out, or None when there is no plan for it."""
    if name not in LINES:
        return None
    out = Glyph()
    heavy = drawn(g, name, 400)
    for w in g:
        cs, cuts = g[w][0], []
        for spots, loop, ends in drawn(g, name, 100) if w == 100 else heavy:
            if w == 900:
                spots = [moved(x, g[400], g[w]) for x in spots]
                if not loop and not ends[0]:
                    spots[0] = reach(cs, spots[0], spots[1], w)
                if not loop and not ends[1]:
                    spots[-1] = reach(cs, spots[-1], spots[-2], w)
            ring = [spots[-1], *spots, spots[0]] if loop else spots
            inner = [
                p
                for a, x, b in zip(ring, ring[1:], ring[2:])
                for p in split(cs, x, a, b, w)
            ]
            if loop:
                left, right = offset([inner[-1], *inner, inner[0]], WIDE[w])
                a, b = polygon(left[1:-1]), polygon(right[1:-1])
                a, b = (a, b) if W.area(a) > W.area(b) else (b, a)
                cuts += [back(a), b]
            else:
                left, right = offset([spots[0], *inner, spots[-1]], WIDE[w])
                cuts.append(polygon(right + left[::-1], 0, True))
        out[w] = [*cs, *cuts], g[w][1]
    return out
