# Kelfi

A wide, smooth science fiction family that stays easy to read. Light, Regular, Medium, SemiBold, Bold and Black, plus one variable font from 300 to 900.

Run these commands here with Python 3.13 to draw every file in `build/`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools brotli skia-pathops uharfbuzz
.venv/bin/python build.py
```

Turn these on when you want them:

- `dlig` joins ST, TT, EL and OO in titles.
- `zero` puts a slash in 0. `ss01` gives capital I serifs.
- `tnum` gives every figure the same width. `frac` makes fractions. `sups` raises small figures.
- `case` lifts brackets and dashes to match capitals.

See the [SIL Open Font License 1.1](../../ofl/kelfi/OFL.txt).
