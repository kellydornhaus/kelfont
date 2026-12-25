# Keldal

Tall capitals with twin lancet windows. Text leaves the windows out for small labels. Lowercase keys produce small capitals.

Run these commands here with Python 3.13 to draw Display and Text as OTF, TTF and WOFF2 in `dist/`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools brotli skia-pathops pillow uharfbuzz freetype-py numpy shapely
.venv/bin/python tracery.py
cp ../../ofl/keldal/OFL.txt dist/
```

Use normal letter spacing and enable `dlig` for title pairs and catchwords.
For aligned numbers use `tnum`. Enable `ornm` and type `123456` for ornaments.
See the [SIL Open Font License 1.1](../../ofl/keldal/OFL.txt).
