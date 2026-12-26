"""Read the family's own letters from its source folder."""

import math
import plistlib
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent


def contour(node):
    pts = [
        (np.array([float(p.get("x")), float(p.get("y"))]), p.get("type"))
        for p in node.iter("point")
    ]
    first = next(i for i, (_, t) in enumerate(pts) if t)
    pts = pts[first:] + pts[:first] + [pts[first]]
    out, now = [], [pts[0][0]]
    for p, t in pts[1:]:
        now.append(p)
        if t:
            if math.dist(now[0], p) > 0.01 or len(now) > 2:
                out.append(np.array(now))
            now = [p]
    return out


def load(family):
    folder = HERE.parent / family.lower() / f"{family}-Regular.ufo"
    order = plistlib.loads((folder / "lib.plist").read_bytes())["public.glyphOrder"]
    files = plistlib.loads((folder / "glyphs" / "contents.plist").read_bytes())
    out = {}
    for name in order:
        if name not in files:
            continue
        root = ET.parse(folder / "glyphs" / files[name]).getroot()
        wide = root.find("advance")
        codes = [int(u.get("hex"), 16) for u in root.iter("unicode")]
        shapes = [contour(c) for c in root.iter("contour")]
        out[name] = (
            shapes,
            float(wide.get("width", 0)) if wide is not None else 0,
            codes,
        )
    return out
