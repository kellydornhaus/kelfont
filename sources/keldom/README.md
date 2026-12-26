# Keldom

Broad capitals with a jewel set in each main stroke. Use Text below 40 px. Lowercase keys produce small capitals.

Display and Text each come in Light, Regular, Medium, SemiBold, Bold and Black, plus one variable font from 300 to 900. `Keldom-Display` and `Keldom-Text` are the Regular weight.

Run these commands here with Python 3.13. The first program draws the Regular weight, the second makes every other weight and the variable fonts from it. All files go to `dist/`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools==4.63.0 brotli skia-pathops pillow uharfbuzz freetype-py numpy shapely
.venv/bin/python build.py
.venv/bin/python ../shared/files.py keldom
```

Check a new build against the released one with `../shared/unchanged.py BEFORE AFTER`: names, widths, outlines and spacing of everything that was there must stay the same.

Use normal letter spacing. Special letters for large titles stay off until you turn them on:

- `ss01` sets a great cut jewel in C D G O Q. Use it from about 48 pixels up; below that the jewels fill in.
- `ss02` puts a crown on every capital without an accent.
- `ss03` gives K Q R a sword. A letter keeps its plain leg before a sign that would touch the sword.
- `ss04` takes the jewels out of letters and figures.
- `dlig` joins pairs such as OO, TT, TH, HE, LL and EA, and sets catchwords such as THE and OF.
- `ornm` turns `^[-]•*` into ornaments.

Figures: `tnum` equal widths, `zero` a slashed 0, `sups` raised, `frac` fractions such as 3/8. `case` lifts hyphens, brackets and quotes to the height of capitals. `c2sc` turns capitals into small capitals.

For programs without font features the special letters also have their own codes. Add the code of the plain letter to the start of its set:

- U+E100 jewels, so U+E14F is the jeweled O
- U+E200 crowns
- U+E300 swords
- U+E400 plain letters
- U+E500 to U+E505 are LL, small LL, TE, small TE, EA, small EA

See the [SIL Open Font License 1.1](../../ofl/keldom/OFL.txt).
