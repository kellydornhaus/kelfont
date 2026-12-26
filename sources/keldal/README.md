# Keldal

Tall capitals with twin lancet windows. Text leaves the windows out for small labels. Lowercase keys produce small capitals.

Display and Text each come in Regular, Medium, SemiBold, Bold and Black, plus one variable font from 400 to 900. `Keldal-Display` and `Keldal-Text` are the SemiBold weight.

Run these commands here with Python 3.13. The first program draws the SemiBold weight, the second makes every other weight and the variable fonts from it. All files go to `dist/`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools==4.63.0 brotli skia-pathops pillow uharfbuzz freetype-py numpy shapely
.venv/bin/python tracery.py
.venv/bin/python ../shared/files.py keldal
```

Check a new build against the released one with `../shared/unchanged.py BEFORE AFTER`: names, widths, outlines and spacing of everything that was there must stay the same.

Use normal letter spacing. Special letters for large titles stay off until you turn them on:

- `ss01` sets a rose window in C D O Q. Use it from about 48 pixels up; below that the roses fill in.
- `ss02` builds A H M N U W from pointed arches.
- `ss03` gives K Q R a long tail. A letter keeps its plain leg before a sign that would touch the tail.
- `ss04` closes the windows in Display letters and figures.
- `dlig` joins pairs such as OO, TT, TH, LL and EA, and sets catchwords such as THE and OF.
- `ornm` turns `123456` into ornaments.

Figures: `tnum` equal widths, `zero` a slashed 0, `sups` raised, `frac` fractions such as 3/8. `case` lifts hyphens, brackets and quotes to the height of capitals. `c2sc` turns capitals into small capitals.

For programs without font features the special letters also have their own codes. Add the code of the plain letter to the start of its set:

- U+E100 rose windows, so U+E14F is the O with a rose window
- U+E200 pointed arches
- U+E300 long tails
- U+E400 plain letters, in Display
- U+E500 onwards are the joined pairs, in the order of `MORE` in `special.py`

See the [SIL Open Font License 1.1](../../ofl/keldal/OFL.txt).
