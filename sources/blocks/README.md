# Kelblok and Kelblop

Two families with one skeleton. Kelblok is chiselled, with cut corners. Kelblop is round. Each comes in five weights, plus one variable font from 100 to 900.

| Menu name | Weight |
|---|---|
| Thin | 100 |
| ExtraLight | 200 |
| Light | 300 |
| Regular | 400 |
| Black | 900 |

Regular is the first, heavy weight of the family. It keeps its name and its file, so the lighter weights come before it in menus.

Run these commands here with Python 3.13 or later to draw every file in `../../ofl/`. The Regular letters are read from `../kelblok` and `../kelblop`; the other weights and the special letters are drawn from them.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools brotli skia-pathops uharfbuzz numpy scipy pillow
.venv/bin/python build.py
.venv/bin/python -m unittest
```

Turn these on when you want them:

| Tag | Kelblok | Kelblop |
|---|---|---|
| `ss01` | Doubled letters change shape | Doubled letters change shape |
| `ss02` | Cracked | Shine |
| `ss03` | Carved | Drips |
| `ss04` | Stacked stones | Bouncing letters |
| `ss05` | | Faces in O, o, Q and 0 |
| `ss06` | Capital I with serifs | Capital I with serifs |
| `dlig` | Joined OO, TT, LL, oo, tt and ff | Joined OO, TT, LL, oo, tt and ff |
| `zero` | Slashed 0 | Slashed 0 |
| `tnum` | Figures of equal width | Figures of equal width |
| `frac` | Fractions | Fractions |
| `sups`, `subs` | Small raised and lowered figures | Small raised and lowered figures |
| `case` | Brackets and dashes raised for capitals | Brackets and dashes raised for capitals |

Every special letter also has its own code, from U+E100 on, for programs without these switches.

Kelblok and Kelblop by Rida Bargoute, Kelly Dornhaus are released under the [CC0 1.0 Universal public domain dedication](https://creativecommons.org/publicdomain/zero/1.0/).
