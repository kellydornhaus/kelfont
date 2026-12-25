# Keldom

Broad capitals with a jewel set in each main stroke. Use Text below 40 px. Lowercase keys produce small capitals.

Run these commands here with Python 3.13 to draw Display and Text as OTF, TTF and WOFF2 in `dist/`.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install fonttools brotli skia-pathops pillow uharfbuzz numpy shapely
.venv/bin/python build.py
cp ../../ofl/keldom/OFL.txt dist/
```

Use normal letter spacing and enable `dlig` for title pairs and catchwords.
For aligned numbers use `tnum`. Enable `ornm` and type `^[-]•*` for ornaments.
See the [SIL Open Font License 1.1](../../ofl/keldom/OFL.txt).
