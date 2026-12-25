"""Accents. Each is drawn centred on x = 0 and resting on y = 0 (or hanging from it)."""

from geom import Path, brush, cut, union
from symbols import comma_, dart, dot, move, oval, rod


def accents(P, size):
    """size 1 for capitals, smaller for small capitals. Widths keep a sensible weight."""
    k = size
    w = (49 if P.thin < 65 else 55) * (0.55 + 0.45 * k)
    A = {}
    acute = dart(62 * k, 148 * k, -72 * k, 0, w)
    grave = acute.map(lambda x, y: (-x, y))
    A["acute"] = acute
    A["grave"] = grave
    A["hungarumlaut"] = [move(acute, -72 * k), move(acute, 78 * k)]
    r = (45 if P.thin < 65 else 50) * (0.4 + 0.6 * k)
    A["dieresis"] = [dot(-88 * k, r + 6, r), dot(88 * k, r + 6, r)]
    A["dotaccent"] = dot(0, r * 1.08 + 4, r * 1.08)

    def hat(up):
        e = w * (1.05 if k == 1 else 0.86)
        p = Path(0, 142 * k).curve(38 * k, 92 * k, 82 * k, 44 * k, 138 * k, 0)
        p.line(138 * k - e * 1.25, 0).curve(60 * k, 26 * k, 26 * k, 52 * k, 0, 142 * k - e * 1.75)
        p.curve(-26 * k, 52 * k, -60 * k, 26 * k, -138 * k + e * 1.25, 0).line(-138 * k, 0)
        p.curve(-82 * k, 44 * k, -38 * k, 92 * k, 0, 142 * k)
        return p if up else p.map(lambda x, y: (x, 142 * k - y))

    A["circumflex"] = hat(True)
    A["caron"] = hat(False)
    b = w * 1.35
    A["tilde"], _ = brush(
        [
            (-142 * k, 34 * k, 62, 20),
            (-74 * k, 92 * k, 0, b),
            (0, 66 * k, -33, b * 1.15),
            (74 * k, 40 * k, 0, b),
            (142 * k, 98 * k, 62, 20),
        ]
    )
    A["macron"] = rod(-128 * k, 40, 128 * k, 40, w * 1.3, 1.45, 4)
    A["breve"], _ = brush(
        [(-112 * k, 136 * k, -82, 24), (0, 32 * k, 0, w * 1.75), (112 * k, 136 * k, 82, 24)]
    )
    A["ring"] = oval(0, 80 * k, 80 * k, 80 * k, w * 0.82, w * 0.82)
    A["commabelow"] = move(comma_(0, 0, r * 0.98), 6, -r - 48 * k)
    A["cedilla"] = union(
        brush([(0, 12, -90, w * 0.9), (4, -58 * k, -60, w * 0.9)])[0],
        brush(
            [
                (-6, -48 * k, 10, w * 0.7),
                (72 * k, -112 * k, -90, w * 1.5),
                (-72 * k, -176 * k, 170, 18),
            ]
        )[0],
    )
    A["ogonek"], _ = brush(
        [(24 * k, 14, -140, w * 0.7), (-52 * k, -98 * k, -90, w * 1.55), (74 * k, -160 * k, 24, 18)]
    )
    return A


COMBINING = {
    "grave": 0x300,
    "acute": 0x301,
    "circumflex": 0x302,
    "tilde": 0x303,
    "macron": 0x304,
    "breve": 0x306,
    "dotaccent": 0x307,
    "dieresis": 0x308,
    "ring": 0x30A,
    "hungarumlaut": 0x30B,
    "caron": 0x30C,
    "commabelow": 0x326,
    "cedilla": 0x327,
    "ogonek": 0x328,
}
BELOW = {"commabelow", "cedilla", "ogonek"}
SPACING = {
    "grave": 0x60,
    "acute": 0xB4,
    "circumflex": 0x2C6,
    "tilde": 0x2DC,
    "macron": 0xAF,
    "breve": 0x2D8,
    "dotaccent": 0x2D9,
    "dieresis": 0xA8,
    "ring": 0x2DA,
    "hungarumlaut": 0x2DD,
    "caron": 0x2C7,
    "cedilla": 0xB8,
    "ogonek": 0x2DB,
}
assert cut
